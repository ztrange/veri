"""Cases for veri/tests_frozen.py that run git in a real repository under tmp_path."""
import hashlib
import importlib
import json
import subprocess

import pytest

from repo_builder import new_repo


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def git(repo, *argv):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *argv], cwd=repo, check=True,
                   capture_output=True)


@pytest.mark.process("a real git repository under tmp_path, asked for HEAD and the work tree's content")
def test_check_earlier_pass_marker_differs_after_a_work_tree_edit_and_is_the_same_without_one_2230(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "tests/test_suite.py").write_text("def test_older_case():\n    assert True\n")
    (tmp_path / "lib.py").write_text("one\n")
    new_repo(tmp_path)
    git(tmp_path, "add", "tests", "lib.py")
    git(tmp_path, "commit", "-q", "-m", "base")
    earlier, current = "step one adds a case", "step two adds another"
    run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_suite.py"], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    argv = ["check-earlier", str(ledger), "--step", current]

    def marker():
        code = run_cli(tests_frozen, argv, cwd=tmp_path)[0]
        (path,) = (tmp_path / ".tdd").glob("check-earlier-*.pass")
        return code, path.read_text()

    first = marker()
    again = marker()
    (tmp_path / "lib.py").write_text("two\n")
    edited = marker()
    (tmp_path / "notes.txt").write_text("untracked\n")
    untracked = marker()

    assert [first[0], again[0], edited[0], untracked[0]] == [0, 0, 0, 0]
    assert first[1] == again[1]
    assert len({first[1], edited[1], untracked[1]}) == 3
    assert "step: %s\nhead: " % current in edited[1]


@pytest.mark.process("a real git repository under tmp_path holding a nested repository made by new_repo")
def test_check_earlier_exits_2_naming_the_work_tree_hash_and_writes_no_pass_marker_for_an_untracked_nested_repo_with_no_commits_2230(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "tests/test_suite.py").write_text("def test_older_case():\n    assert True\n")
    new_repo(tmp_path)
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "base")
    earlier, current = "step one adds a case", "step two adds another"
    run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_suite.py"], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / "nested").mkdir()
    new_repo(tmp_path / "nested")

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out, "work-tree hash" in err, list((tmp_path / ".tdd").glob("check-earlier-*.pass"))) == (
        2, "", True, [])


@pytest.mark.process("a real git repository under tmp_path whose .gitignore lists .tdd/")
def test_check_earlier_exits_0_and_writes_a_pass_marker_when_the_repository_gitignores_tdd_2230(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "tests/test_suite.py").write_text("def test_older_case():\n    assert True\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    new_repo(tmp_path)
    git(tmp_path, "add", "tests", ".gitignore")
    git(tmp_path, "commit", "-q", "-m", "base")
    earlier, current = "step one adds a case", "step two adds another"
    run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_suite.py"], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    code, _, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, len(list((tmp_path / ".tdd").glob("check-earlier-*.pass")))) == (0, 1), err


@pytest.mark.process("a real git repository under tmp_path, asked which test files differ from HEAD")
def test_rerecord_earlier_for_a_diff_checked_step_rewrites_the_changed_case_so_a_later_check_earlier_names_nothing_2199(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "tests/test_suite.py").write_text("def test_older_case():\n    assert True\n")
    new_repo(tmp_path)
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "base")
    earlier, edit, later = "step one adds a case", "step two ⟦diff-checked⟧ ⟦criterion 1⟧", "step three adds another"
    (tmp_path / "tests/test_suite.py").write_text(
        "def test_older_case():\n    assert True\n\n\ndef test_pinned_2199():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_suite.py"], cwd=tmp_path)
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "red")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    git(tmp_path, "add", ".tdd/ledger.md")
    git(tmp_path, "commit", "-q", "-m", "ledger")
    (tmp_path / "tests/test_suite.py").write_text(
        "def test_older_case():\n    assert True\n\n\ndef test_pinned_2199():\n    assert 2 == 2\n")
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "edit")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    head = dict(tests_frozen.cut_cases((tmp_path / "tests/test_suite.py").read_text()))["test_pinned_2199"]

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, code, out) == (0, 0, "")
    assert tests_frozen.body_line("tests/test_suite.py", "test_pinned_2199", head) in record.read_text().splitlines()


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_keeps_every_non_body_line_of_the_record_and_rewrites_only_the_body_line_2552(
        tmp_path, run_cli, tests_frozen):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    suite = repo / "tests/test_suite.py"
    case = "def test_config_2552():\n    assert f() == %d\n"
    suite.write_text(case % 1)
    new_repo(repo)
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    earlier, current = "step one pins the config", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    suite.write_text(case % 2)
    run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_suite.py"], cwd=repo)
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "step one")
    (repo / "lib.py").write_text("one\n")
    git(repo, "add", "lib.py")
    git(repo, "commit", "-q", "-m", "step two")
    (repo / ".tdd/ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    git(repo, "checkout", "-q", "main")
    for value in (2, 3):
        suite.write_text(case % value)
        git(repo, "commit", "-q", "-a", "-m", "upstream %d" % value)
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    git(repo, "rebase", "-q", "origin/main")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_text().splitlines()
    ledger = repo / ".tdd/ledger.md"

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    new = record.read_text().splitlines()

    assert code == 0
    assert [line for line in new if not line.startswith("body: ")] == [
        line for line in old if not line.startswith("body: ")]
    assert [line for line in new if line.startswith("body: ")] != [
        line for line in old if line.startswith("body: ")]
    assert any(line.startswith("case: ") for line in old)
    assert [line for line in new if line.startswith("body: ")] == [tests_frozen.body_line(
        "tests/test_suite.py", "test_config_2552", dict(tests_frozen.cut_cases(suite.read_text()))["test_config_2552"])]


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_rerecords_a_branch_only_case_the_rebase_edited_when_verify_rebase_passed_its_tree_6383(
        tmp_path, run_cli, tests_frozen):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    suite = repo / "tests/test_suite.py"
    older = "def test_older_case():\n    assert True\n"
    added = "\n\ndef test_sum_6383():\n    assert %s == 3\n"
    suite.write_text(older)
    (repo / "lib.py").write_text("def f(a, unused, b):\n    return a + b\n")
    new_repo(repo)
    git(repo, "add", "tests", "lib.py")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    def rev(name):
        return subprocess.run(["git", "rev-parse", name], cwd=repo, check=True, capture_output=True,
                              text=True).stdout.strip()

    earlier, current = "step one pins the sum", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    suite.write_text(older + added % "f(1, 0, 2)")
    run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_suite.py"], cwd=repo)
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "step one")
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    git(repo, "checkout", "-q", "main")
    (repo / "lib.py").write_text("def g(a, b):\n    return a + b\n")
    git(repo, "commit", "-q", "-a", "-m", "upstream replaces f with g")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = rev("HEAD")
    git(repo, "rebase", "-q", "origin/main")
    suite.write_text(older + added % "g(1, 2)")
    git(repo, "commit", "-q", "-a", "--amend", "--no-edit")
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": rev("HEAD^{tree}")}) + "\n")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=repo)[0]

    assert (code, out, checked) == (0, "", 0), err
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    assert [line for line in record.read_text().splitlines() if line.startswith(("case: ", "body: "))] == [
        "case: test_sum_6383", tests_frozen.body_line(
            "tests/test_suite.py", "test_sum_6383", "def test_sum_6383():\n    assert g(1, 2) == 3")]


def _branch_case_rebased_over_a_rename(tmp_path, run_cli, tests_frozen, edited_before_rebase=None,
                                       older="def test_older_case():\n    assert True\n",
                                       added="\n\ndef test_sum_6383():\n    assert %s == 3\n", rebased_older=None,
                                       older_before_rebase=None, name="tests/test_suite.py", beside=None):
    """A branch-only frozen case calling f(1, 0, 2), rebased onto a main that replaced f with g and amended to call
    g(1, 2): (repo, ledger, pre-rebase sha, owning step).
    `edited_before_rebase` is a call the branch commits into the case after it is recorded.
    `older_before_rebase` is the suite above the case as the branch commits it after the record.
    `older` is the suite above the case, `rebased_older` what the settled rebase leaves there, and `added` the case.
    `name` is the suite's path, `beside` the {path: text} of other files the base commit holds."""
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    suite = repo / name
    suite.write_text(older)
    for path, text in (beside or {}).items():
        (repo / path).write_text(text)
    (repo / "lib.py").write_text("def f(a, unused, b):\n    return a + b\n")
    new_repo(repo)
    git(repo, "add", "tests", "lib.py")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    earlier, current = "step one pins the sum", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    suite.write_text(older + added % "f(1, 0, 2)")
    run_cli(tests_frozen, ["record", "--step", earlier, name], cwd=repo)
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "step one")
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    if edited_before_rebase:
        suite.write_text(older + added % edited_before_rebase)
        git(repo, "commit", "-q", "-a", "-m", "the branch edits the recorded case")
    if older_before_rebase:
        suite.write_text(older_before_rebase + added % "f(1, 0, 2)")
        git(repo, "commit", "-q", "-a", "-m", "the branch edits the suite above the recorded case")

    git(repo, "checkout", "-q", "main")
    (repo / "lib.py").write_text("def g(a, b):\n    return a + b\n")
    git(repo, "commit", "-q", "-a", "-m", "upstream replaces f with g")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    git(repo, "rebase", "-q", "origin/main")
    suite.write_text((rebased_older or older) + added % "g(1, 2)")
    git(repo, "commit", "-q", "-a", "--amend", "--no-edit")
    return repo, ledger, before, earlier


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_refuses_the_case_when_the_only_verdict_on_the_rebased_tree_is_a_refactor_pass_6383(
        tmp_path, run_cli, tests_frozen):
    repo, ledger, before, earlier = _branch_case_rebased_over_a_rename(tmp_path, run_cli, tests_frozen)
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "refactor", "verdict": "PASS", "tree": tree}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    recorded = record.read_bytes()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["test_sum_6383 (%s)" % earlier]), err
    assert record.read_bytes() == recorded


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_refuses_the_case_when_a_reject_follows_a_pass_on_the_rebased_tree_6383(
        tmp_path, run_cli, tests_frozen):
    repo, ledger, before, earlier = _branch_case_rebased_over_a_rename(tmp_path, run_cli, tests_frozen)
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": verdict, "tree": tree}) + "\n"
        for verdict in ("PASS", "REJECT")))
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    recorded = record.read_bytes()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["test_sum_6383 (%s)" % earlier]), err
    assert record.read_bytes() == recorded


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_refuses_the_case_when_verify_rebase_passed_another_tree_6383(
        tmp_path, run_cli, tests_frozen):
    repo, ledger, before, earlier = _branch_case_rebased_over_a_rename(tmp_path, run_cli, tests_frozen)
    judged = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    (repo / "lib.py").write_text("def g(a, b):\n    return b + a\n")
    git(repo, "commit", "-q", "-a", "-m", "changed after the verdict")
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": judged}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    recorded = record.read_bytes()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["test_sum_6383 (%s)" % earlier]), err
    assert record.read_bytes() == recorded


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_accepts_the_pass_when_head_differs_from_the_judged_tree_only_under_tdd_6383(
        tmp_path, run_cli, tests_frozen):
    repo, ledger, before, _ = _branch_case_rebased_over_a_rename(tmp_path, run_cli, tests_frozen)
    judged = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": judged}) + "\n")
    git(repo, "add", "-f", ".tdd/ledger.md")
    git(repo, "commit", "-q", "-m", "the resume commits the ledger")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step two adds another"], cwd=repo)[0]

    assert (code, out, checked) == (0, "", 0), err
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    locked = [line for line in record.read_text().splitlines() if line.startswith(("case: ", "body: "))]
    assert locked == ["case: test_sum_6383", tests_frozen.body_line(
        "tests/test_suite.py", "test_sum_6383", "def test_sum_6383():\n    assert g(1, 2) == 3")]


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_accepts_the_verifiers_own_tree_when_the_repository_tracks_an_ignored_file_6383(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    repo, ledger, before, _ = _branch_case_rebased_over_a_rename(tmp_path, run_cli, tests_frozen)
    (repo / ".gitignore").write_text("*.log\n")
    (repo / "kept.log").write_text("tracked although ignored\n")
    git(repo, "add", ".gitignore")
    git(repo, "add", "-f", "kept.log")
    git(repo, "commit", "-q", "-m", "track a file the ignore rules match")
    monkeypatch.chdir(repo)
    judged = importlib.import_module("veri.leaf_tree_guard").snapshot().tree
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": judged}) + "\n")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out) == (0, ""), err
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    locked = [line for line in record.read_text().splitlines() if line.startswith(("case: ", "body: "))]
    assert locked == ["case: test_sum_6383", tests_frozen.body_line(
        "tests/test_suite.py", "test_sum_6383", "def test_sum_6383():\n    assert g(1, 2) == 3")]


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_refuses_the_case_when_the_rebase_pass_carries_no_tree_6383(
        tmp_path, run_cli, tests_frozen):
    repo, ledger, before, earlier = _branch_case_rebased_over_a_rename(tmp_path, run_cli, tests_frozen)
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS"}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    recorded = record.read_bytes()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["test_sum_6383 (%s)" % earlier]), err
    assert "Traceback" not in err
    assert record.read_bytes() == recorded


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_refuses_a_case_the_branch_edited_before_the_rebase_although_verify_rebase_passed_6383(
        tmp_path, run_cli, tests_frozen):
    repo, ledger, before, earlier = _branch_case_rebased_over_a_rename(
        tmp_path, run_cli, tests_frozen, edited_before_rebase="f(2, 0, 1)")
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": tree}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    recorded = record.read_bytes()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["test_sum_6383 (%s)" % earlier]), err
    assert record.read_bytes() == recorded


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_rerecords_the_helpers_line_when_the_rebase_changed_a_helper_assertion_6383(
        tmp_path, run_cli, tests_frozen):
    older = "def test_older_case():\n    assert True\n\n\ndef check_sum(got):\n    assert got == 3\n"
    repo, ledger, before, _ = _branch_case_rebased_over_a_rename(
        tmp_path, run_cli, tests_frozen, older=older, added="\n\ndef test_sum_6383():\n    check_sum(%s)\n",
        rebased_older=older.replace("got == 3", "got == 3, got"))
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": tree}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")

    def helpers_line(text):
        return tests_frozen.frozen_record.helpers_line(
            "tests/test_suite.py", "test_sum_6383",
            tests_frozen._helper_digest(text, dict(tests_frozen.cut_cases(text))["test_sum_6383"]))

    recorded = subprocess.run(["git", "show", before + ":tests/test_suite.py"], cwd=repo, check=True,
                              capture_output=True, text=True).stdout
    record.write_text(record.read_text() + helpers_line(recorded) + "\n")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step two adds another"], cwd=repo)[0]

    assert (code, out, checked) == (0, "", 0), err
    lines = record.read_text().splitlines()
    assert [line for line in lines if line.startswith("body: ")] == [tests_frozen.body_line(
        "tests/test_suite.py", "test_sum_6383", "def test_sum_6383():\n    check_sum(g(1, 2))")]
    assert [line for line in lines if line.startswith("helpers: ")] == [
        helpers_line((repo / "tests/test_suite.py").read_text())]


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_refuses_a_case_whose_helper_the_branch_weakened_before_the_rebase_despite_a_pass_6383(
        tmp_path, run_cli, tests_frozen):
    older = "def test_older_case():\n    assert True\n\n\ndef check_sum(got):\n    assert got == 3\n"
    weakened = older.replace("got == 3", "got")
    added = "\n\ndef test_sum_6383():\n    check_sum(%s)\n"
    repo, ledger, before, earlier = _branch_case_rebased_over_a_rename(
        tmp_path, run_cli, tests_frozen, older=older, added=added, older_before_rebase=weakened,
        rebased_older=weakened)
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": tree}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    text = older + added % "f(1, 0, 2)"
    record.write_text(record.read_text() + tests_frozen.frozen_record.helpers_line(
        "tests/test_suite.py", "test_sum_6383",
        tests_frozen._helper_digest(text, dict(tests_frozen.cut_cases(text))["test_sum_6383"])) + "\n")
    recorded = record.read_bytes()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["test_sum_6383 (%s)" % earlier]), err
    assert record.read_bytes() == recorded


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_rerecords_the_helpers_line_of_an_unchanged_case_when_verify_rebase_passed_6383(
        tmp_path, run_cli, tests_frozen):
    older = "def test_older_case():\n    assert True\n\n\ndef check_sum():\n    assert f(1, 0, 2) == 3\n"
    repo, ledger, before, _ = _branch_case_rebased_over_a_rename(
        tmp_path, run_cli, tests_frozen, older=older, added="\n\ndef test_sum_6383():\n    check_sum()%.0s\n",
        rebased_older=older.replace("f(1, 0, 2)", "g(1, 2)"))
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": tree}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")

    def helpers_line(text):
        return tests_frozen.frozen_record.helpers_line(
            "tests/test_suite.py", "test_sum_6383",
            tests_frozen._helper_digest(text, dict(tests_frozen.cut_cases(text))["test_sum_6383"]))

    recorded = subprocess.run(["git", "show", before + ":tests/test_suite.py"], cwd=repo, check=True,
                              capture_output=True, text=True).stdout
    record.write_text(record.read_text() + helpers_line(recorded) + "\n")
    bodies = [line for line in record.read_text().splitlines() if line.startswith("body: ")]

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step two adds another"], cwd=repo)[0]

    assert (code, out, checked) == (0, "", 0), err
    lines = record.read_text().splitlines()
    assert [line for line in lines if line.startswith("body: ")] == bodies
    assert [line for line in lines if line.startswith("helpers: ")] == [
        helpers_line((repo / "tests/test_suite.py").read_text())]


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_journals_each_case_re_recorded_on_the_verify_rebase_pass_and_no_other_6383(
        tmp_path, run_cli, tests_frozen):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    suite, upstream_suite = repo / "tests/test_suite.py", repo / "tests/test_upstream.py"
    older = "def check_total():\n    assert f(2, 0, 2) == 4\n"
    added = "\n\ndef test_sum_6383():\n    assert %s == 3\n\n\ndef test_total_6383():\n    check_total()\n"
    config = "def test_config_6383():\n    assert config() == %d\n"
    suite.write_text(older)
    upstream_suite.write_text(config % 1)
    (repo / "lib.py").write_text("def f(a, unused, b):\n    return a + b\n")
    new_repo(repo)
    git(repo, "add", "tests", "lib.py")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    def rev(name):
        return subprocess.run(["git", "rev-parse", name], cwd=repo, check=True, capture_output=True,
                              text=True).stdout.strip()

    earlier, current = "step one pins the sums", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    suite.write_text(older + added % "f(1, 0, 2)")
    upstream_suite.write_text(config % 2)
    run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_upstream.py", "tests/test_suite.py"], cwd=repo)
    git(repo, "commit", "-q", "-m", "step one, the config", "tests/test_upstream.py")
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "step one, the sums")
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    text = suite.read_text()
    record.write_text(record.read_text() + tests_frozen.frozen_record.helpers_line(
        "tests/test_suite.py", "test_total_6383",
        tests_frozen._helper_digest(text, dict(tests_frozen.cut_cases(text))["test_total_6383"])) + "\n")

    git(repo, "checkout", "-q", "main")
    (repo / "lib.py").write_text("def g(a, b):\n    return a + b\n")
    git(repo, "commit", "-q", "-a", "-m", "upstream replaces f with g")
    for value in (2, 3):
        upstream_suite.write_text(config % value)
        git(repo, "commit", "-q", "-a", "-m", "upstream config %d" % value)
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = rev("HEAD")
    git(repo, "rebase", "-q", "origin/main")
    suite.write_text(older.replace("f(2, 0, 2)", "g(2, 2)") + added % "g(1, 2)")
    git(repo, "commit", "-q", "-a", "--amend", "--no-edit")
    journal = repo / ".tdd/events.jsonl"
    journal.write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": rev("HEAD^{tree}")}) + "\n")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=repo)[0]
    logged = sorted((e["case"], e["file"], e["commit"], e.get("reason"))
                    for e in map(json.loads, journal.read_text().splitlines())
                    if e["event"] == "tests-frozen-rerecorded")

    assert (code, out, checked) == (0, "", 0), err
    assert logged == [(case, "tests/test_suite.py", rev("HEAD"), "verify-rebase-pass")
                      for case in ("test_sum_6383", "test_total_6383")]


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_journals_a_case_with_the_default_branchs_body_whose_helpers_line_it_re_recorded_6383(
        tmp_path, run_cli, tests_frozen):
    suite_text = "def check_sum(got):\n    assert got == %s\n\n\ndef test_sum_6383():\n    check_sum(%s)\n"
    repo, ledger, before, _ = _branch_case_rebased_over_a_rename(
        tmp_path, run_cli, tests_frozen, older=suite_text.split("\n\n\ndef test_")[0] % "3" + "\n")
    suite = repo / "tests/test_suite.py"
    git(repo, "checkout", "-q", "main")
    suite.write_text(suite_text % ("3", "g(1, 2)"))
    git(repo, "commit", "-q", "-a", "-m", "upstream adds the same case calling g")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    git(repo, "reset", "-q", "--hard", "origin/main")
    suite.write_text(suite_text % ("3, got", "g(1, 2)"))
    git(repo, "commit", "-q", "-a", "-m", "the resolution changes the helper")
    head, tree = (subprocess.run(["git", "rev-parse", name], cwd=repo, check=True, capture_output=True,
                                 text=True).stdout.strip() for name in ("HEAD", "HEAD^{tree}"))
    journal = repo / ".tdd/events.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": tree}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    recorded = subprocess.run(["git", "show", before + ":tests/test_suite.py"], cwd=repo, check=True,
                              capture_output=True, text=True).stdout

    def helpers_line(text):
        return tests_frozen.frozen_record.helpers_line(
            "tests/test_suite.py", "test_sum_6383",
            tests_frozen._helper_digest(text, dict(tests_frozen.cut_cases(text))["test_sum_6383"]))

    record.write_text(record.read_text() + helpers_line(recorded) + "\n")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    logged = [(e["case"], e["file"], e["commit"], e.get("reason"))
              for e in map(json.loads, journal.read_text().splitlines()) if e["event"] == "tests-frozen-rerecorded"]

    assert (code, out) == (0, ""), err
    assert [line for line in record.read_text().splitlines() if line.startswith("helpers: ")] == [
        helpers_line(suite.read_text())]
    assert logged == [("test_sum_6383", "tests/test_suite.py", head, "verify-rebase-pass")]


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_rerecords_a_go_case_whose_own_file_helpers_digest_omits_a_sibling_helper_it_calls_6383(
        tmp_path, run_cli, tests_frozen):
    name = "tests/suite_test.go"
    check = "func %s(t *testing.T, x int) {\n\tif x != 3 {\n\t\tt.Fatalf(\"%s %%d\", x)\n\t}\n}\n"
    older, sibling = check % ("checkOwn", "own"), check % ("checkSibling", "sibling")
    added = "\nfunc TestSum6383(t *testing.T) {\n\tx := %s\n\tcheckOwn(t, x)\n\tcheckSibling(t, x)\n}\n"
    repo, ledger, before, _ = _branch_case_rebased_over_a_rename(
        tmp_path, run_cli, tests_frozen, older=older, added=added, name=name,
        beside={"tests/helpers_test.go": sibling})
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()
    (repo / ".tdd/events.jsonl").write_text(json.dumps(
        {"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": tree}) + "\n")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    text = older + added % "f(1, 0, 2)"
    record.write_text(record.read_text() + tests_frozen.frozen_record.helpers_line(
        name, "TestSum6383",
        tests_frozen._helper_digest(text, dict(tests_frozen.cut_cases(text))["TestSum6383"])) + "\n")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", "step two adds another"], cwd=repo)[0]

    assert (code, out, checked) == (0, "", 0), err
    head = dict(tests_frozen.cut_cases((repo / name).read_text()))["TestSum6383"]
    lines = record.read_text().splitlines()
    assert [line for line in lines if line.startswith(("case: ", "body: "))] == [
        "case: TestSum6383", tests_frozen.body_line(name, "TestSum6383", head)]
    assert [line.rsplit("\t", 1)[0] for line in lines if line.startswith("helpers: ")] == [
        "helpers: %s\tTestSum6383" % name]


STEPS =["step Z adds an early case","step A adds the cases", "step B adds a later case"]
CASE = "def test_%s():\n    assert %d\n"


def _ledger(repo, **state):
    """The ledger in its real shapes: open, pending (ticked, ledger.PENDING_MARK appended) and done."""
    marks = {"open": "- [ ] %s", "pending": "- [x] %s ⟂ refactor pending", "done": "- [x] %s"}
    (repo / ".tdd/issue-9.md").write_text("".join(
        marks[state.get(name, "open")] % text + "\n" for name, text in zip("ZAB", STEPS, strict=True)))


def _commit(repo, message):
    git(repo, "commit", "-q", "-am", message)


def _plan_repo(repo, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "9")
    (repo / ".tdd").mkdir()
    (repo / "test_suite.py").write_text(CASE % ("base", 0))
    _ledger(repo)
    (repo / ".tdd/issue-8.md").write_text("- [x] %s\n" % STEPS[1])
    new_repo(repo)
    git(repo, "add", "test_suite.py", ".tdd/issue-9.md", ".tdd/issue-8.md")
    git(repo, "commit", "-q", "-m", "plan")


def _names(repo, tests_frozen, step):
    record = (repo / tests_frozen.record_path(step)).read_text()
    return sorted(line[6:] for line in record.splitlines() if line.startswith("case: "))


@pytest.mark.process("a real git repository under tmp_path holding a committed Go test file")
def test_check_earlier_6402_accepts_an_unchanged_go_file_whose_record_holds_the_samples_as_cases(
        tmp_path, run_cli, tests_frozen):
    name = "tests/suite_test.go"
    source = (
        'package p\n\nimport "testing"\n\n'
        "func TestReal(t *testing.T) {\n"
        "\ta := `package q\n\nfunc TestMain(m *testing.M)  {}\n`\n"
        "\tb := `package q\n\nfunc TestMain(m *testing.M) {}\n`\n"
        "\t_, _ = a, b\n}\n\n"
        "func TestShape(t *testing.T) {\n"
        "\twant := `type T struct {\n\tN int\n}\n`\n"
        '\tif got := shape(); got != want {\n\t\tt.Fatalf("shape %q", got)\n\t}\n}\n')
    recorded = [
        ("TestReal", "func TestReal(t *testing.T) {\n\ta := `package q"),
        ("TestMain", "func TestMain(m *testing.M)  {}\n`\n\tb := `package q"),
        ("TestMain", "func TestMain(m *testing.M) {}\n`\n\t_, _ = a, b\n}"),
        ("TestShape", "func TestShape(t *testing.T) {\n\twant := `type T struct {\n\tN int\n}"),
    ]
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / name).write_text(source)
    new_repo(tmp_path)
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "base")
    earlier, current = "step one adds the cases", "step two adds another"
    (tmp_path / tests_frozen.record_path(earlier)).write_text(
        "%s  %s\nformat: 2\n" % (hashlib.sha256(source.encode()).hexdigest(), name)
        + "".join("case: %s\nbody: %s\t%s\t%s\n" % (case, name, case, hashlib.sha256(body.encode()).hexdigest())
                  for case, body in recorded))
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, ""), err


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_6402_exits_0_on_a_record_of_an_unchanged_go_file_holding_backquoted_samples(
        tmp_path, run_cli, tests_frozen):
    go_name, other_name = "tests/suite_test.go", "tests/test_suite.py"
    go_source = (
        'package p\n\nimport "testing"\n\n'
        "func TestReal(t *testing.T) {\n"
        "\ta := `package q\n\nfunc TestMain(m *testing.M)  {}\n`\n"
        "\tb := `package q\n\nfunc TestMain(m *testing.M) {}\n`\n"
        "\t_, _ = a, b\n}\n")
    case = "def test_config_6402():\n    assert f() == %d\n"
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    other = repo / other_name
    other.write_text(case % 1)
    new_repo(repo)
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    earlier, current = "step one adds the cases", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    (repo / go_name).write_text(go_source)
    other.write_text(case % 2)
    run_cli(tests_frozen, ["record", "--step", earlier, go_name, other_name], cwd=repo)
    git(repo, "add", other_name)
    git(repo, "commit", "-q", "-m", "step one config")
    git(repo, "add", go_name)
    git(repo, "commit", "-q", "-m", "step one go")
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    git(repo, "checkout", "-q", "main")
    for value in (2, 3):
        other.write_text(case % value)
        git(repo, "commit", "-q", "-a", "-m", "upstream %d" % value)
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    git(repo, "rebase", "-q", "origin/main")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out) == (0, ""), err


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_6402_names_only_the_edited_go_case_of_a_record_holding_the_samples_as_cases(
        tmp_path, run_cli, tests_frozen):
    name = "tests/suite_test.go"
    source = (
        'package p\n\nimport "testing"\n\n'
        "func TestReal(t *testing.T) {\n"
        '\tt.Log("one")\n'
        "\ta := `package q\n\nfunc TestMain(m *testing.M)  {}\n`\n"
        "\tb := `package q\n\nfunc TestMain(m *testing.M) {}\n`\n"
        "\t_, _ = a, b\n}\n")
    recorded = [
        ("TestReal", 'func TestReal(t *testing.T) {\n\tt.Log("one")\n\ta := `package q'),
        ("TestMain", "func TestMain(m *testing.M)  {}\n`\n\tb := `package q"),
        ("TestMain", "func TestMain(m *testing.M) {}\n`\n\t_, _ = a, b\n}"),
    ]
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    (repo / "lib.go").write_text("package p\n")
    new_repo(repo)
    git(repo, "add", "lib.go")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    earlier, current = "step one adds the cases", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    (repo / name).write_text(source)
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", "step one")
    (repo / tests_frozen.record_path(earlier)).write_text(
        "%s  %s\nformat: 2\n" % (hashlib.sha256(source.encode()).hexdigest(), name)
        + "".join("case: %s\nbody: %s\t%s\t%s\n" % (case, name, case, hashlib.sha256(body.encode()).hexdigest())
                  for case, body in recorded))
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (repo / name).write_text(source.replace('t.Log("one")', 't.Log("two")'))
    git(repo, "commit", "-q", "-a", "-m", "edit above the samples")

    git(repo, "checkout", "-q", "main")
    (repo / "lib.go").write_text("package p\n\nvar N = 1\n")
    git(repo, "commit", "-q", "-a", "-m", "upstream")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    git(repo, "rebase", "-q", "origin/main")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["TestReal (%s)" % earlier]), err


@pytest.mark.process("a real git repository under tmp_path holding a committed Go test file")
def test_check_earlier_6402_refuses_a_changed_assertion_of_a_go_case_below_its_backquoted_samples(
        tmp_path, run_cli, tests_frozen):
    name = "tests/suite_test.go"
    source = (
        'package p\n\nimport "testing"\n\n'
        "func TestReal(t *testing.T) {\n"
        "\ta := `package q\n\nfunc TestMain(m *testing.M)  {}\n`\n"
        "\tb := `package q\n\nfunc TestMain(m *testing.M) {}\n`\n"
        '\tif a == b {\n\t\tt.Fatal("same")\n\t}\n}\n')
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "tests/older_test.go").write_text("package p\n")
    new_repo(tmp_path)
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "base")
    earlier, current = "step one adds a case", "step two adds another"
    (tmp_path / name).write_text(source)
    run_cli(tests_frozen, ["record", "--step", earlier, name], cwd=tmp_path)
    git(tmp_path, "add", "tests")
    git(tmp_path, "commit", "-q", "-m", "red")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / name).write_text(source.replace("if a == b {", "if a != b {"))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out.splitlines()) == (1, ["TestReal (%s)" % earlier]), err


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_6402_names_the_go_case_whose_assertion_below_the_samples_the_rebased_commit_changed(
        tmp_path, run_cli, tests_frozen):
    name = "tests/suite_test.go"
    source = (
        'package p\n\nimport "testing"\n\n'
        "func TestReal(t *testing.T) {\n"
        "\ta := `package q\n\nfunc TestMain(m *testing.M)  {}\n`\n"
        "\tb := `package q\n\nfunc TestMain(m *testing.M) {}\n`\n"
        '\tif a == b {\n\t\tt.Fatal("same")\n\t}\n}\n')
    recorded = [
        ("TestReal", "func TestReal(t *testing.T) {\n\ta := `package q"),
        ("TestMain", "func TestMain(m *testing.M)  {}\n`\n\tb := `package q"),
        ("TestMain", 'func TestMain(m *testing.M) {}\n`\n\tif a == b {\n\t\tt.Fatal("same")\n\t}\n}'),
    ]
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    (repo / "lib.go").write_text("package p\n")
    new_repo(repo)
    git(repo, "add", "lib.go")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    earlier, current = "step one adds the cases", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    (repo / name).write_text(source)
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", "step one")
    (repo / tests_frozen.record_path(earlier)).write_text(
        "%s  %s\nformat: 2\n" % (hashlib.sha256(source.encode()).hexdigest(), name)
        + "".join("case: %s\nbody: %s\t%s\t%s\n" % (case, name, case, hashlib.sha256(body.encode()).hexdigest())
                  for case, body in recorded))
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    git(repo, "checkout", "-q", "main")
    (repo / "lib.go").write_text("package p\n\nvar N = 1\n")
    git(repo, "commit", "-q", "-a", "-m", "upstream")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    git(repo, "rebase", "-q", "origin/main")
    (repo / name).write_text(source.replace("if a == b {", "if a != b {"))
    git(repo, "commit", "-q", "-a", "--amend", "--no-edit")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["TestReal (%s)" % earlier]), err


@pytest.mark.process("a real git repository with an origin remote under tmp_path, rebased onto its default branch")
def test_rerecord_rebased_6402_rerecords_a_record_of_the_earlier_cutter_when_the_go_file_is_unchanged(
        tmp_path, run_cli, tests_frozen):
    name = "tests/suite_test.go"
    real = (
        "func TestReal(t *testing.T) {\n"
        "\ta := `package q\n\nfunc TestMain(m *testing.M)  {}\n`\n"
        "\tb := `package q\n\nfunc TestMain(m *testing.M) {}\n`\n"
        "\t_, _ = a, b\n}")
    shape = (
        "func TestShape(t *testing.T) {\n"
        "\twant := `type T struct {\n\tN int\n}\n`\n"
        '\tif got := shape(); got != want {\n\t\tt.Fatalf("shape %q", got)\n\t}\n}')
    source = 'package p\n\nimport "testing"\n\n%s\n\n%s\n' % (real, shape)
    recorded = [
        ("TestReal", "func TestReal(t *testing.T) {\n\ta := `package q"),
        ("TestMain", "func TestMain(m *testing.M)  {}\n`\n\tb := `package q"),
        ("TestMain", "func TestMain(m *testing.M) {}\n`\n\t_, _ = a, b\n}"),
        ("TestShape", "func TestShape(t *testing.T) {\n\twant := `type T struct {\n\tN int\n}"),
    ]
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    (repo / "lib.go").write_text("package p\n")
    new_repo(repo)
    git(repo, "add", "lib.go")
    git(repo, "commit", "-q", "-m", "base")
    git(tmp_path, "clone", "-q", "--bare", str(repo), "origin.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "origin.git"))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "main")

    earlier, current = "step one adds the cases", "step two adds another"
    git(repo, "checkout", "-q", "-b", "work")
    (repo / name).write_text(source)
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", "step one")
    record = repo / tests_frozen.record_path(earlier)
    record.write_text(
        "%s  %s\nformat: 2\n" % (hashlib.sha256(source.encode()).hexdigest(), name)
        + "".join("case: %s\nbody: %s\t%s\t%s\n" % (case, name, case, hashlib.sha256(body.encode()).hexdigest())
                  for case, body in recorded))
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    git(repo, "checkout", "-q", "main")
    (repo / "lib.go").write_text("package p\n\nvar N = 1\n")
    git(repo, "commit", "-q", "-a", "-m", "upstream")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "work")
    before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True,
                            text=True).stdout.strip()
    git(repo, "rebase", "-q", "origin/main")

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out) == (0, ""), err
    assert [line for line in record.read_text().splitlines() if line.startswith(("case: ", "body: "))] == [
        "case: TestReal", tests_frozen.body_line(name, "TestReal", real),
        "case: TestShape", tests_frozen.body_line(name, "TestShape", shape)]
    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=repo)
    assert (code, out) == (0, ""), err
