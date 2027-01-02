"""In-process cases for veri/refactor_candidates.py: a row another open refactor-owed issue already holds."""
import importlib

import pytest
from veri import github_issues


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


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
    monkeypatch.setattr(github_issues, "gh_issue_list", issue_list)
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
    monkeypatch.setattr(github_issues, "gh_issue_list",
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
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(held))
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
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))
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
    monkeypatch.setattr(github_issues, "gh_issue_list",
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
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(held))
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
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(held))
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
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(held))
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
    monkeypatch.setattr(github_issues, "gh_issue_list",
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
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))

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
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))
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
    monkeypatch.setattr(github_issues, "gh_issue_list",
                        lambda *args: json.dumps(listed if "label:refactor-owed" in args else []))
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    owed = tmp_path / "owed.md"
    owed.write_text(row + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, _ = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (0, [row])
