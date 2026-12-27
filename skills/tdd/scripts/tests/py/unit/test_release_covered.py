"""In-process cases for veri/release_covered.py, the module release-covered.sh is a shim over (#4110)."""
import importlib
import json

import pytest

from conftest import started_for_real

COVERING = "repos/{owner}/{repo}/issues/77"
REFACTOR = "repos/{owner}/{repo}/issues/60"


@pytest.fixture
def world(tmp_path, monkeypatch, fake_processes):
    """release_covered with its two issue reads answered at the gh process boundary from <records> (a path → answer
    table: a dict is served as JSON, a tuple as (code, stdout, stderr)) and release-issue.sh's label writes faked;
    returns (module, records, writes)."""
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.release_covered")
    github = importlib.import_module("veri.github")
    records, writes = {}, []

    def read(line, **kwargs):
        path = line.split()[-1]
        if path.split("?")[0] == COVERING + "/timeline":
            return 0, "[]", ""
        answer = records.get(path, (1, "", "gh: Not Found (HTTP 404)\n"))
        return answer if isinstance(answer, tuple) else (0, json.dumps(answer), "")

    fake_processes.answers({"gh api repos/": read})
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "\n".join(
        label["name"] for label in records[REFACTOR]["labels"]))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", number, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: writes.append(("unlabel", number, label)))
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "delete", lambda issue, cwd: None)
    return module, records, writes


def issue(title, state="open", labels=()):
    return {"title": title, "state": state, "labels": [{"name": name} for name in labels]}


def test_4110_a_closed_coverage_issue_releases_its_bailed_refactor_issue_as_release_issue_does_and_prints_it(world, run_cli):
    module, records, writes = world
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = issue("Extract the parser", "open", ("refactor", "taken:main", "bailed"))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, writes) == (0, "released #60\n", [
        ("ensure", "ready-for-agent"), ("label", "60", "ready-for-agent"), ("unlabel", "60", "taken:main"),
        ("unlabel", "60", "parked"), ("unlabel", "60", "bailed")])


def test_6328_an_issue_titled_replace_the_untested_code_releases_the_bailed_issue_it_names_and_prints_it(world, run_cli):
    module, records, writes = world
    records[COVERING] = issue("Replace the untested code #60 changes", "closed")
    records[REFACTOR] = issue("Extract the parser", "open", ("refactor", "taken:main", "bailed"))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, writes) == (0, "released #60\n", [
        ("ensure", "ready-for-agent"), ("label", "60", "ready-for-agent"), ("unlabel", "60", "taken:main"),
        ("unlabel", "60", "parked"), ("unlabel", "60", "bailed")]), err


@pytest.mark.parametrize("covering, refactor", [
    (issue("Cover the behaviour of #60"), issue("x", "open", ("bailed", "taken:main"))),
    (issue("Cover the behaviour #60 refactors twice"), issue("x", "open", ("bailed", "taken:main"))),
    (issue("Cover the behaviour #60 refactors"), issue("x", "closed", ("bailed", "taken:main"))),
    (issue("Cover the behaviour #60 refactors"), issue("x", "open", ("parked", "taken:main"))),
], ids=["another shape", "a longer title", "refactor issue closed", "refactor issue not bailed"])
def test_4110_exits_3_writing_no_label_when_the_title_has_another_shape_or_the_refactor_issue_is_closed_or_not_bailed(
        world, run_cli, covering, refactor):
    module, records, writes = world
    records[COVERING], records[REFACTOR] = covering, refactor

    code, out, err = run_cli(module, ["77"])

    assert (code, out, writes) == (3, "", [])


@pytest.mark.parametrize("which", ["covering", "refactor"])
@pytest.mark.parametrize("answer", [(1, "", "HTTP 502 Bad Gateway\n"), (0, "not json", ""), (0, "[]", "")],
                         ids=["no answer", "not json", "not an object"])
def test_4110_exits_2_writing_no_label_when_gh_gives_no_answer_reading_either_issue(world, run_cli, which, answer):
    module, records, writes = world
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed")
    records[REFACTOR] = issue("x", "open", ("bailed", "taken:main"))
    records[COVERING if which == "covering" else REFACTOR] = answer

    code, out, err = run_cli(module, ["77"])

    assert (code, out, writes, "no answer" in err) == (2, "", [], True)


def test_4110_exits_2_when_release_issue_exits_2(world, run_cli, monkeypatch):
    module, records, writes = world
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed")
    records[REFACTOR] = issue("x", "open", ("bailed", "taken:other"))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, writes, "another lane's claim" in err) == (2, "", [], True)


@pytest.mark.parametrize("argv", [[], ["77", "78"], ["x77"], ["0"], [""]])
def test_4110_bad_arguments_exit_2_with_the_usage_line_and_no_gh_call(world, run_cli, argv):
    module, records, writes = world

    code, out, err = run_cli(module, argv)

    assert (code, out, err, writes) == (2, "", "usage: release-covered.sh <issue-number>\n", [])


def test_5934_releasing_amends_the_refactor_issues_test_command_to_run_each_test_file_the_coverage_pr_added(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    [(number, body)] = edits
    before, marker, after = body.partition("Test command: ")
    assert (code, out, number, before, marker) == (
        0, "amended #60 test command: tests/characterization/a.test.ts\nreleased #60\n",
        "60", "Extract.\n\n", "Test command: ")
    line = after.splitlines()[0]
    assert line.startswith("make unit && ")
    assert 'make test TESTS="$1"' in line and "tests/characterization/a.test.ts" in line


def test_5934_a_coverage_pr_adding_only_test_files_the_test_command_already_names_leaves_the_body_unedited_and_releases(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\n\nTest command: make test TESTS=tests/characterization/a.test.ts\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"},
             {"filename": "docs/notes.md", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, edits) == (0, "released #60\n", [])


def test_5934_added_test_files_with_no_declared_one_test_file_command_exit_2_naming_them_writing_no_label_and_no_edit(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"},
             {"filename": "tests/characterization/b.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    assert code == 2
    assert "tests/characterization/a.test.ts" in err and "tests/characterization/b.test.ts" in err
    assert (out, writes, edits) == ("", [], [])


@pytest.mark.process("sh running the Test command: line release-covered.sh wrote")
def test_6011_the_amended_test_command_passes_without_running_the_one_file_command_once_the_added_test_file_is_deleted(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `echo first "$1" >> ran.log && echo second "$1" >> ran.log`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\n\nTest command: true\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))
    run_cli(module, ["77"])
    [(number, body)] = edits
    line = body.partition("Test command: ")[2].splitlines()[0]

    ran = started_for_real(["sh", "-c", line], cwd=tmp_path, capture_output=True, text=True)

    log = tmp_path / "ran.log"
    assert (ran.returncode, log.read_text() if log.exists() else "") == (0, ""), ran.stderr


@pytest.mark.process("sh running the Test command: line release-covered.sh wrote")
def test_6011_the_amended_test_command_runs_the_added_test_file_while_it_exists_and_its_red_is_the_commands_red(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `sh "$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\n\nTest command: true\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))
    run_cli(module, ["77"])
    [(number, body)] = edits
    line = body.partition("Test command: ")[2].splitlines()[0]
    added = tmp_path / "tests" / "characterization" / "a.test.ts"
    added.parent.mkdir(parents=True)
    added.write_text("echo ran >> ran.log\nexit 7\n")

    ran = started_for_real(["sh", "-c", line], cwd=tmp_path, capture_output=True, text=True)

    log = tmp_path / "ran.log"
    assert (ran.returncode, log.read_text() if log.exists() else "") == (7, "ran\n"), ran.stderr


def test_6011_releasing_adds_one_unchecked_criterion_to_delete_the_added_test_files_at_the_end_of_the_criteria(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    kept = ["Extract.", "", "## Acceptance criteria", "", "- [x] The parser is its own module.",
            "- [ ] The callers use it.",
            "- [ ] The characterization test files #55 added are deleted once every refactoring step is done: "
            "tests/characterization/old.test.ts"]
    rest = ["", "## Blocked by", "", "None.", ""]
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="\n".join(kept + rest + ["Test command: make unit", ""]))
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    added = ["tests/characterization/a.test.ts", "tests/characterization/b.test.ts"]
    files = [{"filename": name, "status": "added"} for name in added]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    monkeypatch.setattr(github, "gh_issue_edit",
                        lambda number, body_file: records[REFACTOR].update(body=open(body_file).read()))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    lines = records[REFACTOR]["body"].split("\n")
    new = lines[len(kept)]
    assert (code, new[:6]) == (0, "- [ ] "), err
    assert all(part in new for part in ["#77", "deleted once every refactoring step is done", *added])
    assert "old.test.ts" not in new
    assert lines[:len(kept)] == kept
    assert lines[len(kept) + 1:-2] == rest
    assert lines[-2].startswith("Test command: make unit && ") and lines[-1] == ""


def test_6011_the_deletion_criterion_follows_the_last_continuation_line_of_a_wrapped_last_criterion(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    kept = ["Extract.", "", "## Acceptance criteria", "", "- [ ] The parser is its own module.",
            "- [ ] The callers use it,",
            "  every one of them,",
            "  the scripts included."]
    rest = ["", "## Blocked by", "", "None.", ""]
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="\n".join(kept + rest + ["Test command: make unit", ""]))
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    monkeypatch.setattr(github, "gh_issue_edit",
                        lambda number, body_file: records[REFACTOR].update(body=open(body_file).read()))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    lines = records[REFACTOR]["body"].split("\n")
    added = [i for i, line in enumerate(lines) if line.startswith("- [ ] The characterization test files #77 added")]
    assert (code, added) == (0, [len(kept)]), err
    assert lines[:len(kept)] == kept
    assert lines[len(kept) + 1:-2] == rest


def test_6011_a_coverage_pr_adding_no_test_file_leaves_a_body_with_acceptance_criteria_unedited_and_releases(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\n\n## Acceptance criteria\n\n- [ ] The parser is its own module.\n\n"
                                  "Test command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "docs/notes.md", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, edits) == (0, "released #60\n", []), err


@pytest.mark.parametrize("command", [["Test command: make test TESTS=tests/characterization/a.test.ts", ""], []],
                         ids=["command already names the file", "no command line"])
def test_6011_the_deletion_criterion_is_added_when_the_test_command_needs_no_change(
        world, run_cli, fake_processes, monkeypatch, tmp_path, command):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    kept = ["Extract.", "", "## Acceptance criteria", "", "- [ ] The parser is its own module."]
    rest = ["", "## Blocked by", "", "None.", "", *command]
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="\n".join(kept + rest))
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    monkeypatch.setattr(github, "gh_issue_edit",
                        lambda number, body_file: records[REFACTOR].update(body=open(body_file).read()))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    lines = records[REFACTOR]["body"].split("\n")
    new = lines[len(kept)]
    assert (code, new[:6]) == (0, "- [ ] "), err
    assert all(part in new for part in ["#77", "delet", "tests/characterization/a.test.ts"])
    assert lines[:len(kept)] + lines[len(kept) + 1:] == kept + rest


@pytest.mark.parametrize("mark", ["- [ ] ", "- [x] "], ids=["unchecked", "checked"])
def test_6011_a_second_release_does_not_add_again_a_deletion_criterion_already_there_for_the_same_files(
        world, run_cli, fake_processes, monkeypatch, tmp_path, mark):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\n\n## Acceptance criteria\n\n- [ ] The parser is its own module.\n\n"
                                  "Test command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"},
             {"filename": "tests/characterization/b.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    monkeypatch.setattr(github, "gh_issue_edit",
                        lambda number, body_file: records[REFACTOR].update(body=open(body_file).read()))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))
    run_cli(module, ["77"])
    fed = records[REFACTOR]["body"].replace("- [ ] The characterization", mark + "The characterization")
    assert fed.count(mark + "The characterization test files #77 added") == 1
    records[REFACTOR]["body"] = fed

    code, out, err = run_cli(module, ["77"])

    assert (code, out, records[REFACTOR]["body"].split("\n")) == (0, "released #60\n", fed.split("\n")), err


def test_6011_a_deletion_criterion_already_there_for_the_same_files_in_a_crlf_body_is_not_added_again(
        world, run_cli, fake_processes, monkeypatch):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    body = "\r\n".join(["Extract.", "", "## Acceptance criteria", "", "- [ ] The parser is its own module.",
                        "- [ ] The characterization test files #77 added are deleted once every refactoring step is "
                        "done: tests/characterization/a.test.ts", ""])
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")), body=body)
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/characterization/a.test.ts", "status": "added"}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append(open(body_file).read()))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, edits) == (0, "released #60\n", []), err


def test_6011_in_a_crlf_body_the_runs_of_the_added_test_files_go_before_the_cr_ending_the_test_command_line(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="Extract.\r\n\r\nTest command: make unit\r\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    added = ["tests/characterization/a.test.ts", "tests/characterization/b.test.ts"]
    files = [{"filename": name, "status": "added"} for name in added]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit",
                        lambda number, body_file: edits.append(open(body_file, newline="").read()))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    [body] = edits
    before, marker, line = body.partition("Test command: ")
    assert (code, line.count("\r"), line[-2:]) == (0, 1, "\r\n"), err
    assert (before, marker) == ("Extract.\r\n\r\n", "Test command: ")
    assert line.startswith("make unit && ") and all(name in line for name in added)


def test_6112_each_existing_test_file_the_coverage_pr_added_cases_to_gets_a_criterion_naming_them_in_patch_order(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="## Acceptance criteria\n\n- [ ] Extracted.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/unit/test_stack.py", "status": "modified", "patch": (
                 "@@ -1,2 +1,10 @@\n"
                 " def test_already_there():\n"
                 "     assert True\n"
                 "+\n"
                 "+\n"
                 "+def test_push_keeps_order():\n"
                 "+    assert True\n"
                 "+\n"
                 "+\n"
                 "+def test_pop_of_empty_raises():\n"
                 "+    assert True")},
             {"filename": "tests/unit/test_queue.py", "status": "modified", "patch": (
                 "@@ -4,0 +5,4 @@\n"
                 "+\n"
                 "+\n"
                 "+def test_drain_empties():\n"
                 "+    assert True")}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    criteria = [(number, line) for number, body in edits
                for _, line in importlib.import_module("veri.issue_body").criteria(body)]
    deletion = "- [ ] The characterization cases #77 added to `%s` are deleted once every refactoring step is done: %s"
    assert (code, sorted(criteria)) == (0, sorted([
        ("60", "- [ ] Extracted."),
        ("60", deletion % ("tests/unit/test_stack.py", "test_push_keeps_order, test_pop_of_empty_raises")),
        ("60", deletion % ("tests/unit/test_queue.py", "test_drain_empties"))])), err


def test_6112_a_coverage_pr_changing_only_the_head_line_of_an_existing_case_leaves_the_body_unedited_and_releases(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="## Acceptance criteria\n\n- [ ] Extracted.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/unit/test_stack.py", "status": "modified", "patch": (
        "@@ -1,2 +1,2 @@\n"
        "-def test_push_keeps_order():\n"
        "+def test_push_keeps_order(tmp_path):\n"
        "     assert True")}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, edits) == (0, "released #60\n", []), err


def test_6112_the_amended_test_command_runs_an_existing_test_file_the_coverage_pr_added_cases_to_and_names_it(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="## Acceptance criteria\n\n- [ ] Extracted.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/unit/test_stack.py", "status": "modified", "patch": (
        "@@ -1,2 +1,6 @@\n"
        " def test_already_there():\n"
        "     assert True\n"
        "+\n"
        "+\n"
        "+def test_push_keeps_order():\n"
        "+    assert True")}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    commands = [line for _, body in edits for line in body.splitlines() if line.startswith("Test command:")]
    assert (code, out, commands) == (
        0, "amended #60 test command: tests/unit/test_stack.py\nreleased #60\n",
        ["Test command: make unit && { test ! -f tests/unit/test_stack.py || "
         "sh -c 'make test TESTS=\"$1\"' _ tests/unit/test_stack.py; }"]), err


def test_6112_an_added_test_file_keeps_its_own_criterion_naming_only_it_beside_the_criterion_for_added_cases(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="## Acceptance criteria\n\n- [ ] Extracted.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/unit/test_stack.py", "status": "modified", "patch": (
                 "@@ -1,2 +1,6 @@\n"
                 " def test_already_there():\n"
                 "     assert True\n"
                 "+\n"
                 "+\n"
                 "+def test_push_keeps_order():\n"
                 "+    assert True")},
             {"filename": "tests/unit/test_new.py", "status": "added", "patch": (
                 "@@ -0,0 +1,2 @@\n"
                 "+def test_brand_new():\n"
                 "+    assert True")}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    criteria = [(number, line) for number, body in edits
                for _, line in importlib.import_module("veri.issue_body").criteria(body)]
    assert (code, sorted(criteria)) == (0, sorted([
        ("60", "- [ ] Extracted."),
        ("60", "- [ ] The characterization test files #77 added are deleted once every refactoring step is done: "
               "tests/unit/test_new.py"),
        ("60", "- [ ] The characterization cases #77 added to `tests/unit/test_stack.py` are deleted once every "
               "refactoring step is done: test_push_keeps_order")])), err


def test_6112_a_second_release_after_a_whole_added_file_and_added_cases_leaves_the_body_as_the_first_wrote_it(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Cover the behaviour #60 refactors", "closed", ("legacy",))
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="## Acceptance criteria\n\n- [ ] Extracted.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/unit/test_stack.py", "status": "modified", "patch": (
                 "@@ -1,2 +1,6 @@\n"
                 " def test_already_there():\n"
                 "     assert True\n"
                 "+\n"
                 "+\n"
                 "+def test_push_keeps_order():\n"
                 "+    assert True")},
             {"filename": "tests/unit/test_new.py", "status": "added", "patch": (
                 "@@ -0,0 +1,2 @@\n"
                 "+def test_brand_new():\n"
                 "+    assert True")}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    monkeypatch.setattr(github, "gh_issue_edit",
                        lambda number, body_file: records[REFACTOR].update(body=open(body_file).read()))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))
    run_cli(module, ["77"])
    first = records[REFACTOR]["body"]
    assert (first.count("The characterization test files #77 added"),
            first.count("The characterization cases #77 added")) == (1, 1)

    code, out, err = run_cli(module, ["77"])

    assert (code, out, records[REFACTOR]["body"]) == (0, "released #60\n", first), err


def test_6328_releasing_on_replace_the_untested_code_leaves_the_refactor_issues_body_unedited_and_prints_no_amended_line(
        world, run_cli, fake_processes, monkeypatch, tmp_path):
    module, records, writes = world
    github = importlib.import_module("veri.github")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `make test TESTS="$1"`\n')
    records[COVERING] = issue("Replace the untested code #60 changes", "closed")
    records[REFACTOR] = dict(issue("Extract the parser", "open", ("refactor", "taken:main", "bailed")),
                             body="## Acceptance criteria\n\n- [ ] Extracted.\n\nTest command: make unit\n")
    pull = {"number": 9, "body": "Closes #77", "merged_at": "2026-01-01T00:00:00Z"}
    events = [{"event": "cross-referenced", "source": {"issue": dict(pull, pull_request={"merged_at": pull["merged_at"]})}}]
    files = [{"filename": "tests/unit/test_new.py", "status": "added"},
             {"filename": "tests/unit/test_stack.py", "status": "modified", "patch": (
                 "@@ -1,2 +1,6 @@\n"
                 " def test_already_there():\n"
                 "     assert True\n"
                 "+\n"
                 "+\n"
                 "+def test_push_keeps_order():\n"
                 "+    assert True")}]
    fake_processes.answers({
        "gh api repos/": lambda line, **kwargs: (0, json.dumps(records[line.split()[-1]]), ""),
        "gh api repos/{owner}/{repo}/issues/77/timeline": (0, json.dumps(events), ""),
        "gh api repos/{owner}/{repo}/pulls/9/files": (0, json.dumps(files), "")})
    edits = []
    monkeypatch.setattr(github, "gh_issue_edit", lambda number, body_file: edits.append((number, open(body_file).read())))
    viewed = github.gh_issue_view
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: records[REFACTOR]["body"] if field == "body" else viewed(number, field))

    code, out, err = run_cli(module, ["77"])

    assert (code, out, edits) == (0, "released #60\n", []), err
