"""In-process cases for veri/refactor_candidates.py, the module refactor-candidates.sh is a shim over."""
import importlib
import subprocess
import sys

import pytest

OWED = (
    "### step 1\n"
    "- out-of-bounds | rename helper in lib/util.py\n"
    "- test-only | tidy the fixture in tests/a.py\n"
    "applied | abc1234 | extract-function\tsubject\n"
    "not-done | budget-spent | split parse() in src/parse.py\n"
)


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_files_one_issue_with_both_labels_and_every_out_of_bounds_and_not_done_row(
        tmp_path, monkeypatch, github, run_cli):
    created, labelled = [], []

    def create(title, body):
        created.append((title, body))
        return "https://github.com/o/r/issues/77\n"

    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labelled.append((number, label)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_rest_list", lambda *args, **kwargs: "[]")
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)])

    assert (code, out.strip()) == (0, "https://github.com/o/r/issues/77")
    assert [title for title, _ in created] == ["Refactor candidates left by #42"]
    body = created[0][1]
    assert any("rename helper in lib/util.py" in line for line in body.split("\n"))
    assert any("budget-spent" in line and "split parse() in src/parse.py" in line for line in body.split("\n"))
    assert "tidy the fixture" not in body and "extract-function" not in body
    assert sorted(labelled) == [("77", "refactor"), ("77", "refactor-owed")]


@pytest.mark.parametrize("argv", [[], ["42"], ["42", "owed.md", "extra"]])
def test_a_wrong_argument_count_prints_usage_on_stderr_and_exits_2_filing_nothing(
        argv, monkeypatch, github, run_cli):
    created = []
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: created.append(title) or "")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, argv)

    assert (code, out, created) == (2, "", [])
    assert err.startswith("usage:") and "refactor-candidates.sh" in err


def test_body_groups_rows_under_their_module_else_unsorted(tmp_path, monkeypatch, github, run_cli):
    created = []
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: created.append(body) or "https://github.com/o/r/issues/5\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_rest_list", lambda *args, **kwargs: "[]")
    owed = tmp_path / "owed.md"
    owed.write_text(
        "- out-of-bounds | rename helper in lib/util.py\n"
        "not-done | budget-spent | split parse() in src/parse.py\n"
        "- out-of-bounds | drop dead branch in lib/other.py\n"
        "not-done | no-predicate | simplify the naming overall\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)])

    assert code == 0
    heading_of = {}
    heading = None
    for line in created[0].split("\n"):
        if not line.strip():
            continue
        if line.startswith("- "):
            heading_of[line] = heading
        else:
            heading = line
    expected = {"util.py": "lib", "other.py": "lib", "parse.py": "src", "naming": "unsorted"}
    for needle, module in expected.items():
        (row,) = [r for r in heading_of if needle in r]
        assert heading_of[row] is not None and module in heading_of[row], (row, heading_of[row])


def test_never_labels_with_the_opt_in_label_or_ready_for_agent(tmp_path, monkeypatch, github, run_cli):
    labelled, ensured = [], []
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: "https://github.com/o/r/issues/9\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labelled.append(label))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: ensured.append(label))
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_rest_list", lambda *args, **kwargs: "[]")
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], env={"VERI_LABEL": "ready-for-agent"})

    assert code == 0
    assert sorted(labelled) == ["refactor", "refactor-owed"]
    assert "ready-for-agent" not in labelled + ensured


@pytest.mark.parametrize("content", [
    "- test-only | tidy the fixture in tests/a.py\napplied | abc1234 | extract-function\tsubject\n",
    None,
    "",
], ids=["applied-and-test-only", "missing", "empty"])
def test_an_owed_file_with_nothing_out_of_bounds_or_not_done_files_nothing_and_exits_3(
        content, tmp_path, monkeypatch, github, run_cli):
    writes = []
    for name in ("gh_issue_create", "gh_issue_add_label", "gh_label_ensure", "gh_issue_edit"):
        monkeypatch.setattr(github, name, lambda *args, **kwargs: writes.append(args) or "", raising=False)
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_rest_list", lambda *args, **kwargs: "[]")
    owed = tmp_path / "owed.md"
    if content is not None:
        owed.write_text(content)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)])

    assert (code, out, writes) == (3, "", [])


def test_a_second_run_replaces_the_open_issues_body_found_by_its_exact_title_instead_of_creating(
        tmp_path, monkeypatch, github, run_cli):
    created, edited = [], []
    existing = [
        {"number": 11, "title": "Refactor candidates left by #4"},
        {"number": 12, "title": "Refactor candidates left by #42 and more"},
        {"number": 13, "title": "Refactor candidates left by #42"},
    ]
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: __import__("json").dumps(existing))
    monkeypatch.setattr(github, "gh_rest_list", lambda *args, **kwargs: __import__("json").dumps(existing))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: created.append(title) or "https://github.com/o/r/issues/99\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)

    def edit(number, body_file):
        with open(body_file) as handle:
            edited.append((str(number), handle.read()))

    monkeypatch.setattr(github, "gh_issue_edit", edit)
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)])

    assert code == 0
    assert created == []
    assert [number for number, _ in edited] == ["13"]
    assert "rename helper in lib/util.py" in edited[0][1]
    assert out.strip().endswith("/issues/13")


def test_a_closed_issue_with_the_same_title_is_not_found_so_a_new_one_is_created_not_edited(
        tmp_path, monkeypatch, github, run_cli):
    created, edited = [], []
    closed = [{"number": 13, "title": "Refactor candidates left by #42", "url": "https://github.com/o/r/issues/13"}]

    def issue_list(*args):
        wanted = args[args.index("--state") + 1] if "--state" in args else "all"
        return __import__("json").dumps([] if wanted == "open" else closed)

    monkeypatch.setattr(github, "gh_issue_list", issue_list)
    monkeypatch.setattr(github, "gh_rest_list", lambda *args, **kwargs: "[]")
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: created.append(title) or "https://github.com/o/r/issues/99\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edited.append(number))
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)])

    assert (code, edited) == (0, [])
    assert created == ["Refactor candidates left by #42"]
    assert out.strip().endswith("/issues/99")


def test_a_replace_prints_the_url_github_returned_for_the_existing_issue(
        tmp_path, monkeypatch, github, run_cli):
    url = "https://github.example/acme/widgets/issues/13"
    existing = [{"number": 13, "title": "Refactor candidates left by #42", "url": url}]
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: __import__("json").dumps(existing))
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: None)
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)])

    assert code == 0
    assert out.strip() == url


def test_a_github_failure_exits_2_and_files_nothing(tmp_path, monkeypatch, github, run_cli):
    writes = []

    def fail(*args, **kwargs):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_list", fail)
    monkeypatch.setattr(github, "gh_rest_list", fail)
    for name in ("gh_issue_create", "gh_issue_add_label", "gh_label_ensure", "gh_issue_edit"):
        monkeypatch.setattr(github, name, lambda *args, **kwargs: writes.append(args) or "", raising=False)
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)])

    assert (code, out, writes) == (2, "", [])


@pytest.mark.parametrize("issue", ["abc", "4x", "#42", ""])
def test_a_non_numeric_issue_number_prints_usage_and_exits_2_making_no_github_call(
        issue, tmp_path, monkeypatch, github, run_cli):
    calls = []
    for name in ("gh_issue_list", "gh_rest_list", "gh_issue_create", "gh_issue_add_label",
                 "gh_label_ensure", "gh_issue_edit"):
        monkeypatch.setattr(github, name, lambda *args, **kwargs: calls.append(args) or "[]", raising=False)
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, [issue, str(owed)])

    assert (code, out, calls) == (2, "", [])
    assert err.startswith("usage:") and "refactor-candidates.sh" in err


@pytest.mark.parametrize("existing", [False, True])
def test_the_body_it_files_or_edits_carries_no_local_path_of_the_run_or_the_home_directory_4117(
        tmp_path, monkeypatch, github, run_cli, existing):
    import json
    import os
    bodies = []
    home = os.path.expanduser("~")
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: bodies.append(open(body_file).read()))
    listed = [{"number": 5, "title": "Refactor candidates left by #42", "url": "https://x/issues/5"}] if existing else []
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | rename helper in %s/lib/util.py\n"
                    "not-done | budget-spent | split parse() in %s/src/parse.py\n" % (tmp_path, home))
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, len(bodies), any(str(tmp_path) in b or home in b for b in bodies),
            "rename helper in" in "".join(bodies)) == (0, 1, False, True)


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_a_rerun_finds_and_replaces_the_open_issue_through_the_rest_search_issue_4663(
        tmp_path, monkeypatch, fake_processes, run_cli, driver):
    import re
    from urllib.parse import unquote_plus
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    url = "https://github.example/acme/widgets/issues/13"
    items = [{"number": 12, "title": "Refactor candidates left by #42 and more", "html_url": "https://github.example/acme/widgets/issues/12"},
             {"number": 13, "title": "Refactor candidates left by #42", "html_url": url}]
    searches, edited = [], []

    def gh(line, **kwargs):
        patch = re.match(r"gh api -X PATCH (\S+) -F body=@(.+)$", line)
        if patch:
            with open(patch.group(2)) as handle:
                edited.append((patch.group(1), handle.read()))
        if line.startswith("gh api graphql") or line.startswith("gh issue list"):
            return (1, "", "HTTP 403: GraphQL refused")
        if line.startswith("gh api search/issues"):
            if "repo:{owner}/{repo}" not in line:
                return (1, "", "gh: Validation Failed (HTTP 422)")  # gh substitutes only a literal placeholder
            searches.append(unquote_plus(line))
            page = int(re.search(r"[?&]page=(\d+)", line).group(1))
            return (0, __import__("json").dumps({"items": items if page == 1 else []}), "")
        return (0, "{}", "")

    fake_processes.answers({"gh": gh})
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)])

    assert (code, out.strip()) == (0, url)
    assert all("repo:{owner}/{repo} is:issue" in s and "state:open" in s and "Refactor candidates left by #42" in s
               for s in searches) and searches
    assert [(path, "rename helper in lib/util.py" in body) for path, body in edited] == [("repos/{owner}/{repo}/issues/13", True)]


def test_a_row_whose_smell_and_tracked_path_another_open_refactor_owed_issue_holds_is_left_out_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    held = [{"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7",
             "body": "## cmd\n- budget-spent | Large Module: extract the server from cmd/main.go\n"}]

    def issue_list(*args):
        flags = dict(zip(args, args[1:], strict=False))
        asked = (flags.get("--state") == "open" and "label:refactor-owed" in flags.get("--search", "").split()
                 and int(flags.get("--limit", 30)) > 30 and "body" in flags.get("--json", "").split(","))
        return json.dumps(held if asked else [])

    def git(line, **kwargs):
        end = "\0" if "-z" in line.split() else "\n"
        return (0, "cmd/main.go" + end + "src/parse.py" + end, "")

    bodies = []
    fake_processes.answers({"git": git})
    monkeypatch.setattr(github, "gh_issue_list", issue_list)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | Large Module: split cmd/main.go\n"
                    "- out-of-bounds | Long Function: shorten run() in cmd/main.go\n"
                    "- out-of-bounds | Large Module: split src/parse.py\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (0, [
        "- out-of-bounds | Long Function: shorten run() in cmd/main.go",
        "- out-of-bounds | Large Module: split src/parse.py"])


def test_a_path_that_ends_a_sentence_still_names_its_file_so_the_held_row_is_left_out_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    held = [{"body": "## cmd\n- budget-spent | Large Module: extract the server from cmd/main.go.\n"}]
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0src/parse.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list",
                        lambda *args: json.dumps(held if "label:refactor-owed" in args else []))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | Large Module: split cmd/main.go.\n"
                    "- out-of-bounds | Large Module: split src/parse.py\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (
        0, ["- out-of-bounds | Large Module: split src/parse.py"])


@pytest.mark.parametrize("row", [
    "- out-of-bounds | Long Function: shorten run() in cmd/main.go",
    "- out-of-bounds | Large Module: split src/parse.py",
    "- out-of-bounds | Large Module: split cmd/main.go and src/parse.py",
], ids=["same-file-other-smell", "same-smell-other-file", "same-smell-a-second-file-not-held"])
def test_a_row_another_open_refactor_owed_issue_does_not_hold_is_still_filed_6103(
        row, tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    held = [{"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7",
             "body": "## cmd\n- budget-spent | Large Module: extract the server from cmd/main.go\n"}]
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0src/parse.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(held))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text(row + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (0, [row])


@pytest.mark.parametrize("state,labels", [
    ("closed", ["refactor", "refactor-owed"]),
    ("open", ["refactor"]),
], ids=["closed", "open-without-the-label"])
def test_a_row_held_only_by_a_closed_or_an_unlabelled_issue_is_still_filed_6103(
        state, labels, tmp_path, monkeypatch, fake_processes, run_cli):
    import json
    from urllib.parse import unquote_plus
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    row = "- out-of-bounds | Large Module: split cmd/main.go"
    held = {"number": 7, "title": "Refactor candidates left by #7", "html_url": "https://x/issues/7",
            "state": state, "labels": [{"name": name} for name in labels],
            "body": "## cmd\n- budget-spent | Large Module: extract the server from cmd/main.go\n"}
    bodies = []

    def met(query):
        for qualifier, _, value in (word.partition(":") for word in query.split()):
            if (qualifier == "state" or (qualifier == "is" and value in ("open", "closed"))) and value != state:
                return False
            if qualifier == "label" and value not in labels:
                return False
        return True

    def gh(line, **kwargs):
        if line.startswith("gh api search/issues"):
            path = line.split()[2]
            items = [held] if path.endswith("&page=1") and met(unquote_plus(path.split("?q=")[1].split("&")[0])) else []
            return (0, json.dumps({"items": items}), "")
        if "title=Refactor candidates left by #42" in line:
            bodies.append(line.partition("body=")[2])
            return (0, "https://x/issues/77\n", "")
        return (0, "{}", "")

    fake_processes.answers({"gh": gh, "git": lambda line, **kwargs: (0, "cmd/main.go\0", "")})
    owed = tmp_path / "owed.md"
    owed.write_text(row + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (0, [row])


def test_a_row_held_by_the_runs_own_open_candidates_issue_stays_in_the_body_that_replaces_it_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    kept = "- out-of-bounds | Large Module: split cmd/main.go"
    held_elsewhere = "- out-of-bounds | Large Module: split src/parse.py"
    listed = [{"number": 5, "title": "Refactor candidates left by #42", "url": "https://x/issues/5",
               "body": "## cmd\n" + kept + "\n"},
              {"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7",
               "body": "## src\n" + held_elsewhere + "\n"}]
    created, edited = [], []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0src/parse.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: created.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)

    def edit(number, body_file):
        with open(body_file) as handle:
            edited.append((str(number), [line for line in handle.read().split("\n") if line.startswith("- ")]))

    monkeypatch.setattr(github, "gh_issue_edit", edit)
    owed = tmp_path / "owed.md"
    owed.write_text(kept + "\n" + held_elsewhere + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, created, edited) == (0, [], [("5", [kept])])


@pytest.mark.parametrize("run_file,held_file", [
    ("main.go", "cmd/main.go"),
    ("cmd/main.go", "main.go"),
], ids=["run-row-has-the-bare-name", "held-row-has-the-bare-name"])
def test_a_bare_name_only_one_tracked_file_has_names_the_same_file_as_its_path_6103(
        run_file, held_file, tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    held = [{"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7",
             "body": "## cmd\n- budget-spent | Large Module: extract the server from %s\n" % held_file}]
    other = "- out-of-bounds | Large Module: split src/parse.py"
    bodies = []

    def git(line, **kwargs):
        end = "\0" if "-z" in line.split() else "\n"
        return (0, "cmd/main.go" + end + "src/parse.py" + end, "")

    fake_processes.answers({"git": git})
    monkeypatch.setattr(github, "gh_issue_list",
                        lambda *args: json.dumps(held if "label:refactor-owed" in args else []))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | Large Module: split %s\n%s\n" % (run_file, other))
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (0, [other])


@pytest.mark.parametrize("row", [
    "- out-of-bounds | Large Module: split the server",
    "- out-of-bounds | tidy the naming in src/parse.py",
    "- out-of-bounds | Large Module: split main.go",
], ids=["no-file", "no-catalogue-smell", "bare-name-two-tracked-files-have"])
def test_a_row_naming_no_one_file_or_no_smell_is_filed_even_when_another_issue_holds_it_6103(
        row, tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    held = [{"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7",
             "body": "## cmd\n%s\n" % row}]
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0tool/main.go\0src/parse.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(held))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    other = "- out-of-bounds | Large Module: split src/parse.py"
    owed.write_text("%s\n%s\n" % (row, other))
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (0, [row, other])


def test_each_row_left_out_is_named_on_stderr_with_the_number_of_the_issue_holding_it_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    import re
    held = [{"number": 731, "title": "Refactor candidates left by #7", "url": "https://x/issues/731",
             "body": "## cmd\n- budget-spent | Large Module: extract the server from cmd/main.go\n"},
            {"number": 852, "title": "Refactor candidates left by #8", "url": "https://x/issues/852",
             "body": "## src\n- budget-spent | Long Function: shorten parse() in src/parse.py\n"}]
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0src/parse.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(held))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    left_out = {"- out-of-bounds | Large Module: split cmd/main.go": "731",
                "- out-of-bounds | Long Function: split parse() in src/parse.py": "852"}
    owed = tmp_path / "owed.md"
    owed.write_text("".join(row + "\n" for row in left_out)
                    + "- out-of-bounds | Large Module: split src/parse.py\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    named = {row: [number for line in err.split("\n") if row in line
                   for number in re.findall(r"\b(?:731|852)\b", line)] for row in left_out}
    assert (code, named) == (0, {row: [number] for row, number in left_out.items()})


def test_a_filed_row_is_not_named_on_stderr_though_another_issue_holds_its_file_under_another_smell_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    held = [{"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7",
             "body": "## cmd\n- budget-spent | Large Module: extract the server from cmd/main.go\n"}]
    filed = "- out-of-bounds | Long Function: shorten run() in cmd/main.go"
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(held))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | Large Module: split cmd/main.go\n" + filed + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")],
            filed in err) == (0, [filed], False)


def test_when_every_row_is_left_out_and_the_run_has_no_candidates_issue_it_files_none_and_exits_3_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    held = [{"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7",
             "body": "## cmd\n- budget-spent | Large Module: extract the server from cmd/main.go\n"}]
    created = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0", "")})
    monkeypatch.setattr(github, "gh_issue_list",
                        lambda *args: json.dumps(held if "label:refactor-owed" in args else []))
    monkeypatch.setattr(github, "gh_issue_create",
                        lambda title, body: created.append(title) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | Large Module: split cmd/main.go\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out, created) == (3, "", [])


def test_when_every_row_is_left_out_the_runs_own_issue_body_becomes_one_line_naming_the_holders_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    import re
    first = "- out-of-bounds | Large Module: split cmd/main.go"
    second = "- out-of-bounds | Long Function: split parse() in src/parse.py"
    listed = [{"number": 5, "title": "Refactor candidates left by #42", "url": "https://x/issues/5",
               "body": "## cmd\n%s\n\n## src\n%s\n" % (first, second)},
              {"number": 731, "title": "Refactor candidates left by #7", "url": "https://x/issues/731",
               "body": "## cmd\n%s\n" % first},
              {"number": 852, "title": "Refactor candidates left by #8", "url": "https://x/issues/852",
               "body": "## src\n%s\n" % second}]
    edited = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0src/parse.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))

    def edit(number, body_file):
        with open(body_file) as handle:
            edited.append((str(number), [line for line in handle.read().split("\n") if line.strip()]))

    monkeypatch.setattr(github, "gh_issue_edit", edit)
    owed = tmp_path / "owed.md"
    owed.write_text(first + "\n" + second + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert [(number, len(lines)) for number, lines in edited] == [("5", 1)]
    line = edited[0][1][0]
    assert sorted(re.findall(r"\b(?:731|852)\b", line)) == ["731", "852"]
    assert "cmd/main.go" not in line and "src/parse.py" not in line


def test_when_every_row_is_left_out_replacing_the_runs_own_issue_body_exits_3_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    row = "- out-of-bounds | Large Module: split cmd/main.go"
    listed = [{"number": 5, "title": "Refactor candidates left by #42", "url": "https://x/issues/5",
               "body": "## cmd\n%s\n" % row},
              {"number": 731, "title": "Refactor candidates left by #7", "url": "https://x/issues/731",
               "body": "## cmd\n%s\n" % row}]
    edited = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edited.append(str(number)))
    owed = tmp_path / "owed.md"
    owed.write_text(row + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (edited, code) == (["5"], 3)


def test_another_open_refactor_owed_issue_with_no_body_holds_no_row_and_the_rows_are_filed_6103(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    row = "- out-of-bounds | Large Module: split cmd/main.go"
    listed = [{"number": 7, "title": "Refactor candidates left by #7", "url": "https://x/issues/7", "body": None}]
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "cmd/main.go\0", "")})
    monkeypatch.setattr(github, "gh_issue_list",
                        lambda *args: json.dumps(listed if "label:refactor-owed" in args else []))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text(row + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (0, [row])


@pytest.mark.parametrize("kind,filed_as", [
    ("not-done | no-progress | ", "- no-progress | "),
    ("- out-of-bounds | ", "- out-of-bounds | "),
], ids=["not-done", "out-of-bounds"])
def test_6235_a_leftover_row_of_an_idea_recorded_applied_in_other_words_is_not_filed_and_another_is(
        kind, filed_as, tmp_path, monkeypatch, github, fake_processes, run_cli):
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "src/a.py\0src/b.py\0src/c.py\0src/e.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    other = "Duplicated Code: `src/c.py` and `src/e.py` — `read_fields` is written twice"
    owed = tmp_path / "owed.md"
    owed.write_text(
        "applied | abc1234 | Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"
        "\trefactor: extract parse_header\n"
        + kind + "Duplicated Code: `a.py` and `b.py` — both hold `parse_header`\n"
        + kind + other + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (
        0, [filed_as + other]), err


def test_6235_a_leftover_row_of_an_idea_recorded_step_failed_is_not_filed_and_the_step_failed_row_is(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "src/a.py\0src/b.py\0src/c.py\0src/e.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    failed = "Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"
    other = "Duplicated Code: `src/c.py` and `src/e.py` — `read_fields` is written twice"
    owed = tmp_path / "owed.md"
    owed.write_text(
        "not-done | no-progress | Duplicated Code: `src/a.py` and `src/b.py` — both hold `parse_header`\n"
        "not-done | step-failed | " + failed + "\n"
        "- out-of-bounds | Duplicated Code: `src/b.py` and `src/a.py` — merge the two `parse_header`\n"
        "- out-of-bounds | " + other + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (
        0, ["- step-failed | " + failed, "- out-of-bounds | " + other]), err


def test_6235_when_every_row_is_an_applied_idea_the_runs_own_issue_body_becomes_one_line_saying_so(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    listed = [{"number": 5, "title": "Refactor candidates left by #42", "url": "https://x/issues/5",
               "body": "## src\n- no-progress | Duplicated Code: `a.py` and `b.py` — both hold `parse_header`\n"}]
    edited = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "src/a.py\0src/b.py\0", "")})
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))

    def edit(number, body_file):
        with open(body_file) as handle:
            edited.append((str(number), [line for line in handle.read().split("\n") if line.strip()]))

    monkeypatch.setattr(github, "gh_issue_edit", edit)
    owed = tmp_path / "owed.md"
    owed.write_text(
        "applied | abc1234 | Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"
        "\trefactor: extract parse_header\n"
        "not-done | no-progress | Duplicated Code: `a.py` and `b.py` — both hold `parse_header`\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [(number, len(lines)) for number, lines in edited]) == (3, [("5", 1)]), err
    line = edited[0][1][0]
    assert "applied" in line and "listed in" not in line and not line.startswith("- ")


def test_6236_follow_up_prints_the_url_of_the_runs_open_candidates_issue_with_a_row_left_and_writes_nothing(
        monkeypatch, github, run_cli):
    import json
    url = "https://github.example/acme/widgets/issues/13"
    listed = [{"number": 12, "title": "Refactor candidates left by #42 and more",
               "url": "https://github.example/acme/widgets/issues/12",
               "body": "## lib\n- budget-spent | rename helper in lib/util.py\n"},
              {"number": 13, "title": "Refactor candidates left by #42", "url": url,
               "body": "## src\n- step-failed | split parse() in src/parse.py\n"
                       "\n## lib\n- budget-spent | rename helper in lib/util.py\n"}]
    writes = []
    for name in ("gh_issue_create", "gh_issue_edit", "gh_issue_add_label", "gh_issue_remove_label",
                 "gh_issue_comment", "gh_label_ensure"):
        monkeypatch.setattr(github, name, lambda *args, **kwargs: writes.append(args) or "", raising=False)
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: {("42", "labels"): "enhancement\nrefactor-owed\n"}[str(number), field])
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out.strip(), writes) == (0, url, []), err


@pytest.mark.parametrize("listed", [
    [],
    [{"number": 12, "title": "Refactor candidates left by #42 and more",
      "url": "https://github.example/acme/widgets/issues/12"}],
], ids=["no-issue", "longer-title-only"])
def test_6236_follow_up_with_no_open_issue_of_the_exact_title_exits_3_and_prints_nothing(
        listed, monkeypatch, github, run_cli):
    import json
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out) == (3, ""), err


@pytest.mark.parametrize("body", [
    "## src\n- step-failed | split parse() in src/parse.py\n\n## lib\n- step-failed | rename helper in lib/util.py\n",
    "The run applied every candidate.\n",
    None,
], ids=["only-step-failed", "every-candidate-applied", "no-body"])
def test_6236_follow_up_with_no_row_but_step_failed_ones_exits_3_and_prints_nothing(
        body, monkeypatch, github, run_cli):
    import json
    listed = [{"number": 13, "title": "Refactor candidates left by #42",
               "url": "https://github.example/acme/widgets/issues/13", "body": body}]
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: {("42", "labels"): "enhancement\n"}[str(number), field])
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out) == (3, ""), err


def test_6236_follow_up_of_a_run_whose_issue_is_labelled_refactor_exits_3_and_prints_nothing(
        monkeypatch, github, run_cli):
    import json
    listed = [{"number": 13, "title": "Refactor candidates left by #42",
               "url": "https://github.example/acme/widgets/issues/13",
               "body": "## lib\n- budget-spent | rename helper in lib/util.py\n"}]
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: {("42", "labels"): "enhancement\nrefactor\n"}[str(number), field])
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out) == (3, ""), err


@pytest.mark.parametrize("refused", ["list", "labels"], ids=["issue-list-refused", "labels-read-refused"])
def test_6236_follow_up_when_github_refuses_a_read_exits_2_prints_nothing_and_carries_the_refusal(
        refused, monkeypatch, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    refusal = "gh: Resource not accessible by integration (HTTP 403)"
    listed = {"number": 13, "title": "Refactor candidates left by #42", "url": "https://x/issues/13",
              "html_url": "https://x/issues/13", "body": "## lib\n- budget-spent | rename helper in lib/util.py\n"}

    def gh(line, **kwargs):
        search = line.startswith("gh api search/issues")
        if search or line.startswith("gh issue list"):
            if refused == "list":
                return (1, "", refusal)
            return (0, json.dumps({"items": [listed] if line.split()[2].endswith("&page=1") else []}
                                  if search else [listed]), "")
        return (1, "", refusal)

    fake_processes.answers({"gh": gh})
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out, refusal in err, "usage:" in err) == (2, "", True, False), err


@pytest.mark.parametrize("argv", [["--follow-up"], ["--follow-up", "abc"], ["--follow-up", "42", "extra"]],
                         ids=["no-number", "non-numeric", "extra-argument"])
def test_6236_follow_up_with_a_bad_argument_list_prints_usage_and_exits_2_making_no_github_call(
        argv, monkeypatch, github, run_cli):
    calls = []
    for name, answer in (("gh_issue_list", "[]"), ("gh_issue_view", ""), ("gh_issue_create", ""),
                         ("gh_issue_edit", ""), ("gh_issue_add_label", "")):
        monkeypatch.setattr(github, name,
                            lambda *args, name=name, answer=answer: calls.append((name, args)) or answer)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, argv)

    assert (code, out, calls) == (2, "", []), err
    assert err.startswith("usage:") and "<issue> <owed-file>" in err and "--follow-up <issue>" in err, err


@pytest.mark.parametrize("refusal", ["HTTP 403: Resource not accessible", "API rate limit exceeded"],
                         ids=["not-accessible", "primary-rate-limit"])
@pytest.mark.parametrize("found, write", [
    ([], "gh api repos/{owner}/{repo}/issues -f "),
    ([{"number": 13, "title": "Refactor candidates left by #42"}],
     "gh api -X PATCH repos/{owner}/{repo}/issues/13 "),
], ids=["create", "edit"])
def test_6345_a_create_or_edit_refused_for_another_reason_than_a_secondary_rate_limit_exits_2_queueing_nothing(
        found, write, refusal, tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "0")
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(found))
    said = "gh: %s\n" % refusal

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({write: refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert not (tmp_path / ".tdd" / "github-queue").exists()
    assert said in err


@pytest.mark.parametrize("found, write", [
    ([], "gh api repos/{owner}/{repo}/issues -f "),
    ([{"number": 13, "title": "Refactor candidates left by #42"}],
     "gh api -X PATCH repos/{owner}/{repo}/issues/13 "),
], ids=["create", "edit"])
def test_6345_a_create_or_edit_refused_by_a_secondary_rate_limit_queues_the_issue_and_exits_3(
        found, write, tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(found))
    said = "gh: You have exceeded a secondary rate limit and have been temporarily blocked (HTTP 403)\n"

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({write: refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | rename helper in %s/lib/util.py\n" % tmp_path)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (3, ""), err
    [entry] = [json.loads(line) for line in (tmp_path / ".tdd" / "github-queue").read_text().splitlines()]
    assert (entry["type"], entry["title"]) == ("issue", "Refactor candidates left by #42")
    assert "rename helper in " in entry["body"] and "lib/util.py" in entry["body"]
    assert str(tmp_path) not in entry["body"]
    assert sorted(entry["labels"]) == ["refactor", "refactor-owed"]
    assert "queued" in err


def test_6345_an_issue_whose_label_add_a_secondary_rate_limit_refused_carries_both_labels_after_the_replay(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    import re
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    said = "gh: You have exceeded a secondary rate limit and have been temporarily blocked (HTTP 403)\n"
    issues, blocked = [], [True]
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps(
        [{key: issue[key] for key in ("number", "title", "url", "body")} for issue in issues]))

    def gh(line, **kwargs):
        if blocked[0] and "/issues/77/labels" in line:
            if kwargs.get("stderr") == subprocess.PIPE:
                return 1, "", said
            sys.stderr.write(said)
            return 1, "", ""
        if line.startswith("gh api repos/{owner}/{repo}/issues -f "):
            issues.append({"number": 77, "title": "Refactor candidates left by #42", "url": "https://x/issues/77",
                           "body": "", "labels": set(re.findall(r"labels\[\]=(\S+)", line))})
            return 0, "https://x/issues/77\n", ""
        if "repos/{owner}/{repo}/issues/77" in line:
            issues[0]["labels"].update(re.findall(r"labels\[\]=(\S+)", line))
        return 0, "{}", ""

    fake_processes.answers({"gh": gh})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (3, ""), err
    blocked[0] = False
    code, out, err = run_cli(importlib.import_module("veri.github_queue"), ["replay"], cwd=tmp_path)
    assert code == 0, err
    assert [sorted(issue["labels"]) for issue in issues] == [["refactor", "refactor-owed"]]


def test_6345_a_second_refusal_on_a_resume_leaves_one_queued_entry_of_the_title_with_the_newer_body(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    github_queue = importlib.import_module("veri.github_queue")
    monkeypatch.setattr(github_queue, "incident", lambda: False)
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: "[]")
    said = "gh: You have exceeded a secondary rate limit and have been temporarily blocked (HTTP 403)\n"

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues -f ": refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    queue = tmp_path / ".tdd" / "github-queue"

    def queued():
        return [json.loads(line) for line in queue.read_text().splitlines()]

    github_queue.queue_comment(str(tmp_path), github_queue.QueuedComment(42, "note", "before"))
    owed.write_text("- out-of-bounds | rename helper in lib/util.py\n")
    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)
    assert (code, out) == (3, ""), err
    github_queue.queue_issue(str(tmp_path), "Refactor candidates left by #420", "another run's\n", ["refactor"])
    github_queue.queue_tick(str(tmp_path), 42, 1)
    others = [entry for entry in queued() if entry.get("title") != "Refactor candidates left by #42"]
    owed.write_text("- out-of-bounds | split parse() in src/parse.py\n")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (3, ""), err
    assert [entry["body"] for entry in queued() if entry.get("title") == "Refactor candidates left by #42"] == [
        "## src\n- out-of-bounds | split parse() in src/parse.py\n"]
    assert [entry for entry in queued() if entry.get("title") != "Refactor candidates left by #42"] == others


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_later_runs_direct_write_of_the_candidates_issue_drops_the_rate_limit_queued_entry_so_a_replay_keeps_its_body(
        tmp_path, monkeypatch, github, run_cli, already_open):
    import json
    github_queue = importlib.import_module("veri.github_queue")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    (tmp_path / ".git").mkdir()
    issues = [{"number": 77, "title": "Refactor candidates left by #42", "url": "/issues/77",
               "body": "## old\n"}] if already_open else []
    limited = [True]

    def refuse_while_limited():
        if limited[0]:
            raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    def create(title, body, *labels):
        refuse_while_limited()
        issues.append({"number": 77, "title": title, "url": "/issues/77", "body": body})
        return "/issues/77"

    def edit(number, body_file):
        refuse_while_limited()
        with open(body_file) as handle:
            issues[0]["body"] = handle.read()

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: json.dumps(issues))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    owed = tmp_path / "owed.md"

    def run(row):
        owed.write_text("- out-of-bounds | %s\n" % row)
        return run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)[0]

    first = run("rename helper in lib/util.py")
    limited[0] = False
    second = run("split parse() in src/parse.py")
    github_queue.replay(str(tmp_path))
    assert (first, second, [("lib/util.py" in issue["body"], "src/parse.py" in issue["body"])
                            for issue in issues]) == (3, 0, [(False, True)])


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_direct_write_refused_for_another_reason_than_a_secondary_rate_limit_keeps_the_queued_entry(
        tmp_path, monkeypatch, github, run_cli, already_open):
    import json
    github_queue = importlib.import_module("veri.github_queue")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    (tmp_path / ".git").mkdir()
    title = "Refactor candidates left by #42"
    found = [{"number": 77, "title": title, "url": "/issues/77", "body": "## old\n"}] if already_open else []

    def refused(*args, **kwargs):
        raise github.NoAnswer("", "gh: Validation Failed (HTTP 422)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: json.dumps(found))
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github, "gh_issue_edit", refused)
    github_queue.queue_issue(str(tmp_path), title, "## queued\n", ["refactor", "refactor-owed"])
    queue = tmp_path / ".tdd" / "github-queue"
    before = queue.read_text()
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | split parse() in src/parse.py\n")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out, queue.read_text() if queue.exists() else None) == (2, "", before), err


def test_6594_a_direct_create_github_accepts_drops_the_queued_entry_even_when_a_following_label_post_fails(
        tmp_path, monkeypatch, github, run_cli):
    import json
    github_queue = importlib.import_module("veri.github_queue")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    (tmp_path / ".git").mkdir()
    title = "Refactor candidates left by #42"
    created = []

    def create(title, body, *labels):
        created.append(body)
        return "/issues/77"

    def refused(number, label):
        raise github.NoAnswer("", "gh: Validation Failed (HTTP 422)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github, "gh_issue_add_label", refused)
    github_queue.queue_issue(str(tmp_path), title, "## queued\n", ["refactor", "refactor-owed"])
    queue = tmp_path / ".tdd" / "github-queue"
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | split parse() in src/parse.py\n")

    run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    queued = [json.loads(line)["body"] for line in queue.read_text().splitlines()] if queue.exists() else []
    assert (created, queued) == (["## src\n- out-of-bounds | split parse() in src/parse.py\n"], [])
