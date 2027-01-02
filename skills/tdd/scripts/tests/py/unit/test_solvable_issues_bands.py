"""In-process cases for veri/solvable_issues.py: the order of the printed issues by priority and bug band."""
import importlib
import json

import pytest
from solvable_issues_support import (
    blocked_by,
    cli_fixtures,
    fake_git_answering_nothing,
    labelled,
    no_ambient_tunables,  # noqa: F401
    opted_in,
)


@pytest.fixture
def solvable_issues():
    return importlib.import_module("veri.solvable_issues")


def test_main_sorts_survivors_by_priority_then_bug_band_then_number_never_widening_the_pool_and_returns_3_when_none_survive(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([
        opted_in(1), labelled(2, "ready-for-agent", "bug"), labelled(3, "ready-for-agent", "priority"),
        labelled(4, "priority", "bug"), dict(blocked_by(5, "#10"), labels=[{"name": "ready-for-agent"}, {"name": "priority"}]),
        labelled(6, "ready-for-agent", "bug"), dict(labelled(7, "ready-for-agent", "priority"), state="CLOSED"),
        labelled(8, "ready-for-agent", "bug", "priority"), labelled(9, "ready-for-agent", "urgent"), labelled(10, "urgent")]))
    (tmp_path / "prs.json").write_text(json.dumps([{"isCrossRepository": False, "state": "OPEN", "body": "Closes #6"}]))

    observed = []
    for tunables in ({}, {"VERI_PRIORITY_LABEL": "urgent"}):
        for name, value in tunables.items():
            monkeypatch.setenv(name, value)
        code = solvable_issues.main([])
        out, err = capsys.readouterr()
        observed.append((code, out))
    monkeypatch.delenv("VERI_PRIORITY_LABEL")
    (tmp_path / "issues.json").write_text(json.dumps([
        labelled(4, "priority", "bug"), dict(labelled(7, "ready-for-agent", "priority"), state="CLOSED")]))
    code = solvable_issues.main([])
    out, err = capsys.readouterr()
    observed.append((code, out))

    assert observed == [(0, "8\n3\n2\n1\n9\n"), (0, "9\n2\n8\n1\n3\n"), (3, "")]


def test_cli_prints_a_bug_labelled_issue_ahead_of_a_lower_numbered_plain_one_each_band_ascending(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        opted_in(201), labelled(205, "ready-for-agent", "bug"), opted_in(202), labelled(203, "ready-for-agent", "bug")])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "203\n205\n201\n202\n", "")


def test_cli_prints_a_priority_bug_ahead_of_a_lower_numbered_priority_issue_and_that_ahead_of_a_lower_numbered_bug(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        labelled(120, "ready-for-agent", "bug"), labelled(160, "bug", "ready-for-agent", "priority"),
        labelled(150, "priority", "ready-for-agent"), labelled(170, "bug", "ready-for-agent", "priority")])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "160\n170\n150\n120\n", "")


def test_cli_lets_a_blocker_inherit_priority_bug_through_an_unlabelled_unopted_middle_issue_ahead_of_a_lower_numbered_priority_issue(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    middle = {"number": 40, "title": "issue 40", "state": "OPEN", "labels": [], "body": "## Blocked by\n\n- #30\n"}
    held = dict(labelled(50, "bug", "priority", "ready-for-agent"), body="## Blocked by\n\n- #40\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [labelled(10, "priority", "ready-for-agent"), opted_in(30), middle, held])

    code, out, _ = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert (code, out) == (0, "30\n10\n")


def test_cli_lets_an_opted_in_blocker_of_an_unopted_priority_bug_print_ahead_of_a_lower_numbered_priority_issue_and_a_bug(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    held = dict(labelled(50, "bug", "priority"), body="## Blocked by\n\n- #30\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        labelled(10, "priority", "ready-for-agent"), labelled(20, "bug", "ready-for-agent"), opted_in(30), held])

    code, out, _ = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert (code, out) == (0, "30\n10\n20\n")


def test_cli_lets_an_opted_in_blocker_of_only_a_priority_issue_print_after_a_higher_numbered_priority_bug_and_before_a_lower_numbered_bug(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    held = dict(labelled(50, "priority"), body="## Blocked by\n\n- #30\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        labelled(20, "bug", "ready-for-agent"), opted_in(30), labelled(40, "bug", "priority", "ready-for-agent"), held])

    code, out, _ = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert (code, out) == (0, "40\n30\n20\n")


def test_cli_keeps_an_opted_in_blocker_of_only_a_plain_bug_in_its_own_band_after_a_higher_numbered_bug(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    held = dict(labelled(50, "bug"), body="## Blocked by\n\n- #30\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [opted_in(30), labelled(40, "bug", "ready-for-agent"), held])

    code, out, _ = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert (code, out) == (0, "40\n30\n")


def test_cli_terminates_on_a_blocked_by_cycle_among_open_issues_printing_each_solvable_number_once(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    loop_a = dict(labelled(60, "bug", "priority", "ready-for-agent"), body="## Blocked by\n\n- #61\n")
    loop_b = dict(labelled(61, "ready-for-agent"), body="## Blocked by\n\n- #60\n- #70\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [labelled(50, "ready-for-agent", "bug"), opted_in(70), loop_a, loop_b])

    code, out, _ = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert (code, out) == (0, "70\n50\n")


def test_cli_leaves_a_low_risk_bug_to_its_number_among_the_plain_issues_ahead_of_it_only_a_priority_and_other_bugs(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        opted_in(210), labelled(215, "ready-for-agent", "bug", "low-risk"), opted_in(220), labelled(225, "ready-for-agent", "bug"),
        labelled(230, "ready-for-agent", "bug", "low-risk", "priority"), labelled(205, "ready-for-agent", "low-risk")])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "230\n225\n205\n210\n215\n220\n", "")


def test_cli_still_withholds_a_priority_or_bug_issue_that_is_blocked_claimed_or_closed(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        labelled(189), dict(blocked_by(190, "#189"), labels=[{"name": "ready-for-agent"}, {"name": "priority"}]),
        labelled(191, "ready-for-agent", "bug"), dict(labelled(192, "ready-for-agent", "priority"), state="CLOSED"),
        opted_in(195)])
    (fixtures / "prs.json").write_text(json.dumps([{"isCrossRepository": False, "state": "OPEN", "body": "Closes #191\n"}]))

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "195\n", "")


def test_cli_with_no_issue_carrying_a_band_label_prints_the_solvable_issues_ascending(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        opted_in(210), opted_in(208), opted_in(207), blocked_by(209, "#212"), labelled(211), labelled(212),
        dict(opted_in(213), state="CLOSED")])
    (fixtures / "prs.json").write_text(json.dumps([{"isCrossRepository": False, "state": "OPEN", "body": "Closes #207\n"}]))

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "208\n210\n", "")


def test_cli_names_on_stderr_one_line_per_inherited_band_blocker_and_none_for_an_issue_in_its_own_band(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    held = dict(labelled(50, "bug", "priority"), body="## Blocked by\n\n- #30\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [labelled(10, "priority", "ready-for-agent"), opted_in(30), held])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "30\n10\n", "#30 inherits priority bug from #50\n")


def test_cli_does_not_lift_a_blocker_of_a_closed_priority_bug_and_names_no_inheritance_on_stderr(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    closed = dict(labelled(21, "bug", "priority"), state="CLOSED", body="## Blocked by\n\n- #20\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [labelled(10, "priority", "ready-for-agent"), opted_in(20), closed])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "10\n20\n", "")


def test_cli_names_on_stderr_the_priority_band_for_a_blocker_of_only_a_priority_non_bug(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    held = dict(labelled(50, "priority"), body="## Blocked by\n\n- #30\n")
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [opted_in(30), held])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "30\n", "#30 inherits priority from #50\n")
