"""In-process `check-earlier` cases for veri/tests_frozen.py, on a history committed through fed_commits (PRD 017.6)."""
import importlib
from pathlib import Path

import pytest
from tests_frozen_check_earlier_support import OLDER, SUITE, make_based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


@pytest.fixture
def based(tmp_path, fed_commits):
    return make_based(tmp_path, fed_commits)


def test_check_earlier_exits_1_naming_the_case_an_earlier_step_recorded_and_the_step_when_a_later_leaf_weakened_it_2125(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two adds another"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2125():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2125():\n    assert True\n")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert code == 1
    assert "test_pinned_2125" in out and earlier in out


def test_check_earlier_exits_1_naming_the_case_and_its_step_when_the_case_or_its_whole_file_was_deleted_2125(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two adds another"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2125():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.commit("step one", all=True)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    argv = ["check-earlier", str(ledger), "--step", current]

    (tmp_path / SUITE).write_text(OLDER)
    case_removed = run_cli(tests_frozen, argv, cwd=tmp_path)
    (tmp_path / SUITE).unlink()
    file_deleted = run_cli(tests_frozen, argv, cwd=tmp_path)

    expected = "test_pinned_2125 (%s)\n" % earlier
    assert [case_removed[:2], file_deleted[:2]] == [(1, expected), (1, expected)]


def test_check_earlier_exits_0_printing_nothing_when_the_current_step_only_adds_cases_and_skips_a_step_with_no_record_2125(
        tmp_path, run_cli, tests_frozen, based):
    earlier, unrecorded, current = "step one adds a case", "step two ⟦diff-checked⟧ ⟦criterion 1⟧", "step three adds another"
    recorded = OLDER + "\n\ndef test_pinned_2125():\n    assert 1 == 2\n"
    (tmp_path / SUITE).write_text(recorded)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, unrecorded, current))
    (tmp_path / SUITE).write_text(recorded + "\n\ndef test_added_now():\n    assert True\n")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_prints_usage_naming_check_earlier_and_exits_2_without_a_ledger_or_step_or_with_an_unreadable_ledger_2125(
        tmp_path, run_cli, tests_frozen, fed_commits):
    fed_commits()
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [ ] step\n")

    results = [run_cli(tests_frozen, argv, cwd=tmp_path)[::2] for argv in (
        ["check-earlier"],
        ["check-earlier", str(ledger)],
        ["check-earlier", str(tmp_path / "missing.md"), "--step", "step"])]

    assert [code for code, _ in results] == [2, 2, 2]
    assert all("usage:" in err and "check-earlier" in err for _, err in results)
    scripts = Path(__file__).resolve().parents[3]
    header = (scripts / "tests-frozen.sh").read_text().split("\nexec ")[0]
    assert "tests-frozen.sh check-earlier" in header
    assert "check-earlier" in (scripts.parent / "SCRIPTS.md").read_text()


def _test_a_based(root, fed_commits):
    """root holding tests/ and .tdd/, the suite holding test_a committed as "base"; returns the suite's path."""
    (root / "tests").mkdir(parents=True)
    (root / ".tdd").mkdir()
    (root / SUITE).write_text("def test_a():\n    assert 0\n")
    repo = fed_commits(root=root)
    repo.add("tests")
    repo.commit("base")
    return root / SUITE


def test_check_earlier_exits_0_printing_nothing_when_a_later_step_re_recorded_a_case_and_a_still_later_step_left_it_alone_2125(
        tmp_path, run_cli, tests_frozen, fed_commits):
    suite = _test_a_based(tmp_path, fed_commits)
    one, two, three = "step one", "step two", "step three"
    suite.write_text("def test_a():\n    assert 1\n")
    run_cli(tests_frozen, ["record", "--step", one, SUITE], cwd=tmp_path)
    suite.write_text("def test_a():\n    assert 2\n")
    run_cli(tests_frozen, ["record", "--step", two, SUITE], cwd=tmp_path)
    suite.write_text("def test_a():\n    assert 2\n\n\ndef test_c():\n    assert 3\n")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (one, two, three))

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", three], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_exits_0_printing_nothing_for_a_later_step_that_leaves_alone_a_case_each_re_recording_route_edited_2125(
        tmp_path, run_cli, tests_frozen, fed_commits):
    routes = {
        "red-contradicted": "step two red-contradicted re-edits test_a",
        "red-supersede": "step two red-supersede re-edits test_a",
        "repair": "step two red-repair re-edits test_a, a case its green report superseded",
        "replaces-case": "⟦replaces-case⟧ replaces 'test_a' in %s.test.sh" % SUITE,
        "fixture-repair": "repairs the fixture 'f' in %s, reproduced by a case ⟦fixture-repair⟧" % SUITE}
    results = {}
    for route, two in routes.items():
        repo = tmp_path / route
        suite = _test_a_based(repo, fed_commits)
        one, three = "step one", "step three adds test_c"
        suite.write_text("def test_a():\n    assert 1\n")
        run_cli(tests_frozen, ["record", "--step", one, SUITE], cwd=repo)
        suite.write_text("def test_a():\n    assert 2\n")
        run_cli(tests_frozen, ["record", "--step", two, SUITE], cwd=repo)
        suite.write_text("def test_a():\n    assert 2\n\n\ndef test_c():\n    assert 3\n")
        ledger = repo / ".tdd/ledger.md"
        ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (one, two, three))
        results[route] = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", three], cwd=repo)[:2]

    assert results == {route: (0, "") for route in routes}


def test_check_earlier_exits_2_never_1_printing_usage_on_stderr_for_an_empty_step_an_empty_except_an_odd_except_count_and_outside_a_repository_2125(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch):
    fed_commits()
    # Outside a repository `git rev-parse --show-toplevel` fails, and case_history.toplevel answers None.
    monkeypatch.setattr(importlib.import_module("case_history"), "toplevel", lambda: None)
    (tmp_path / ".tdd").mkdir()
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [ ] step one\n")
    base = ["check-earlier", str(ledger)]
    runs = [run_cli(tests_frozen, base + argv, cwd=tmp_path) for argv in (
        ["--step", ""],
        ["--step", "step one", "--except", ""],
        ["--step", "step one", "--except"],
        ["--step", "step one"])]

    assert [(code, out, "usage" in err) for code, out, err in runs] == [(2, "", True)] * 4


def test_check_earlier_exits_0_printing_nothing_for_a_case_the_current_step_recorded_and_has_since_changed_2125(
        tmp_path, run_cli, tests_frozen, based):
    current = "step one adds a case"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_own_2125():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", current, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [ ] %s\n" % current)
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_own_2125():\n    assert True\n")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_a_changed_frozen_case_of_a_step_not_diff_checked_is_not_rerecorded_and_check_earlier_names_it_2199(
        tmp_path, run_cli, tests_frozen, based):
    tick_ledger = importlib.import_module("veri.tick_ledger")
    earlier, edit, later = "step one adds a case", "step two edits it", "step three adds another"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2199():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("red")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, edit, later))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2199():\n    assert 2 == 2\n")

    ticked = run_cli(tick_ledger, [str(ledger), "step two"], cwd=tmp_path)[0]
    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (ticked, rerecorded, code, "test_pinned_2199 (%s)" % earlier in out) == (0, 3, 1, True)
