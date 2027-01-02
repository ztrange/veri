"""In-process `check-earlier` cases for veri/tests_frozen.py: the pass marker under .tdd/ and a ledger that is not the run's."""
import importlib

import pytest
from tests_frozen_check_earlier_support import OLDER, SUITE, make_based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


@pytest.fixture
def based(tmp_path, fed_commits):
    return make_based(tmp_path, fed_commits)


def test_check_earlier_exit_0_writes_a_pass_marker_under_tdd_naming_the_step_and_the_head_it_checked_2206(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "a.txt").write_text("one\n")
    repo = fed_commits()
    repo.add("a.txt")
    repo.commit("first")
    head = repo.head
    step = "add the second case"
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] %s\n" % step)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", step], cwd=tmp_path)

    markers = [path for path in (tmp_path / ".tdd").rglob("*")
               if path.is_file() and step in path.read_text() and head in path.read_text()]
    assert (code, out, len(markers)) == (0, "", 1)


def test_check_earlier_exit_1_removes_the_pass_marker_of_that_step_and_leaves_another_steps_marker_2206(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current, other = "step one adds a case", "step two adds another", "step three adds more"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2206():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, current, other))
    passes = [run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", step], cwd=tmp_path)[0]
              for step in (current, other)]
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2206():\n    assert True\n")

    code, _, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    kept = [path.read_text() for path in (tmp_path / ".tdd").rglob("*")
            if path.is_file() and "head: " in path.read_text()]
    assert (passes, code, [("step: %s\n" % current in text, "step: %s\n" % other in text) for text in kept]) == (
        [0, 0], 1, [(False, True)])


def test_check_earlier_exit_2_for_an_unreadable_ledger_removes_the_pass_marker_of_that_step_and_leaves_another_steps_marker_2206(
        tmp_path, run_cli, tests_frozen, based):
    current, other = "step two adds another", "step three adds more"
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [ ] %s\n- [ ] %s\n" % (current, other))
    passes = [run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", step], cwd=tmp_path)[0]
              for step in (current, other)]

    code, _, _ = run_cli(tests_frozen, ["check-earlier", str(tmp_path / "missing.md"), "--step", current],
                         cwd=tmp_path)

    kept = [path.read_text() for path in (tmp_path / ".tdd").rglob("*")
            if path.is_file() and "head: " in path.read_text()]
    assert (passes, code, [("step: %s\n" % current in text, "step: %s\n" % other in text) for text in kept]) == (
        [0, 0], 2, [(False, True)])


def test_check_earlier_exit_2_outside_any_git_repository_removes_the_pass_marker_of_that_step_2206(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch):
    repo, plain = tmp_path / "repo", tmp_path / "plain"
    (repo / ".tdd").mkdir(parents=True)
    (plain / ".tdd").mkdir(parents=True)
    (repo / "a.txt").write_text("one\n")
    log = fed_commits(root=repo)
    log.add("a.txt")
    log.commit("first")
    step = "add the second case"
    ledger = repo / ".tdd/ledger.md"
    ledger.write_text("- [ ] %s\n" % step)
    passed = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", step], cwd=repo)[0]
    for marker in (repo / ".tdd").glob("check-earlier-*.pass"):
        (plain / ".tdd" / marker.name).write_text(marker.read_text())
    # Outside a repository `git rev-parse --show-toplevel` fails, and case_history.toplevel answers None.
    monkeypatch.setattr(importlib.import_module("case_history"), "toplevel", lambda: None)

    code, _, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", step], cwd=plain)

    assert (passed, code, list((plain / ".tdd").glob("check-earlier-*.pass"))) == (0, 2, [])


def test_check_earlier_exits_2_naming_both_ledgers_and_leaves_no_pass_marker_for_a_ledger_that_is_not_the_runs_4295(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "5")
    step = "step two adds another"
    (tmp_path / ".tdd/issue-5.md").write_text("- [ ] %s\n" % step)
    (tmp_path / ".tdd/plan-ledger.md").write_text("- [ ] %s\n" % step)

    code, _, err = run_cli(tests_frozen, ["check-earlier", ".tdd/plan-ledger.md", "--step", step], cwd=tmp_path)

    assert (code, ".tdd/plan-ledger.md" in err, ".tdd/issue-5.md" in err,
            list((tmp_path / ".tdd").glob("check-earlier-*.pass"))) == (2, True, True, [])


def test_check_earlier_on_a_tdd_branch_without_veri_issue_exits_2_for_a_ledger_that_is_not_the_branch_issues_4295(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / SUITE.split("/")[0]).mkdir()
    (tmp_path / SUITE).write_text(OLDER)
    repo = fed_commits(branch="tdd/5-x")
    repo.add("tests")
    repo.commit("base")
    step = "step two adds another"
    (tmp_path / ".tdd/issue-5.md").write_text("- [ ] %s\n" % step)
    (tmp_path / ".tdd/plan-ledger.md").write_text("- [ ] %s\n" % step)

    code, _, err = run_cli(tests_frozen, ["check-earlier", ".tdd/plan-ledger.md", "--step", step], cwd=tmp_path)

    assert (code, ".tdd/issue-5.md" in err, list((tmp_path / ".tdd").glob("check-earlier-*.pass"))) == (2, True, [])


def test_check_earlier_with_veri_issue_accepts_the_runs_own_ledger_by_its_absolute_path_and_writes_its_pass_marker_4295(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "5")
    step = "step two adds another"
    ledger = tmp_path / ".tdd/issue-5.md"
    ledger.write_text("- [ ] %s\n" % step)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", step], cwd=tmp_path / "tests")

    assert (code, out, len(list((tmp_path / ".tdd").glob("check-earlier-*.pass")))) == (0, "", 1)


def test_check_earlier_given_a_ledger_that_is_not_the_runs_removes_the_pass_marker_the_runs_ledger_left_for_that_step_4295(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "5")
    step = "step two adds another"
    (tmp_path / ".tdd/issue-5.md").write_text("- [ ] %s\n" % step)
    (tmp_path / ".tdd/plan-ledger.md").write_text("- [ ] %s\n" % step)
    passed = run_cli(tests_frozen, ["check-earlier", ".tdd/issue-5.md", "--step", step], cwd=tmp_path)[0]

    code = run_cli(tests_frozen, ["check-earlier", ".tdd/plan-ledger.md", "--step", step], cwd=tmp_path)[0]

    assert (passed, code, list((tmp_path / ".tdd").glob("check-earlier-*.pass"))) == (0, 2, [])
