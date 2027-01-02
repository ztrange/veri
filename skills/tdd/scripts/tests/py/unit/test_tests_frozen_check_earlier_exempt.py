"""In-process `check-earlier` cases for veri/tests_frozen.py: what `--except` or a step's marker exempts."""
import importlib

import pytest
from tests_frozen_check_earlier_support import FIXTURE, OLDER, SUITE, make_based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


@pytest.fixture
def based(tmp_path, fed_commits):
    return make_based(tmp_path, fed_commits)


def test_check_earlier_except_exempts_each_case_named_and_still_exits_1_for_a_changed_case_not_named_2125(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds cases", "step two adds another"
    (tmp_path / SUITE).write_text(
        OLDER + "\n\n"
        "def test_named_a_2125():\n    assert 1 == 2\n\n\n"
        "def test_named_b_2125():\n    assert 1 == 3\n\n\n"
        "def test_unnamed_2125():\n    assert 1 == 4\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(
        OLDER + "\n\n"
        "def test_named_a_2125():\n    assert True\n\n\n"
        "def test_named_b_2125():\n    assert True\n\n\n"
        "def test_unnamed_2125():\n    assert 1 == 4\n")
    argv = ["check-earlier", str(ledger), "--step", current,
            "--except", "test_named_a_2125", "--except", "test_named_b_2125"]

    named_only = run_cli(tests_frozen, argv, cwd=tmp_path)
    (tmp_path / SUITE).write_text(
        OLDER + "\n\n"
        "def test_named_a_2125():\n    assert True\n\n\n"
        "def test_named_b_2125():\n    assert True\n\n\n"
        "def test_unnamed_2125():\n    assert True\n")
    unnamed_too = run_cli(tests_frozen, argv, cwd=tmp_path)

    assert [named_only[:2], unnamed_too[:2]] == [
        (0, ""), (1, "test_unnamed_2125 (%s)\n" % earlier)]


def test_check_earlier_without_except_exempts_the_cases_a_replaces_case_step_names_and_the_fixture_file_a_fixture_repair_step_names_2125(
        tmp_path, run_cli, tests_frozen, based):
    earlier = "step one adds cases"
    (tmp_path / SUITE).write_text(
        OLDER + "\n\n"
        "def test_named_2125():\n    assert 1 == 2\n\n\n"
        "def test_unnamed_2125():\n    assert 1 == 3\n")
    (tmp_path / FIXTURE).write_text("def test_in_fixture_file_2125():\n    assert 1 == 4\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE, FIXTURE], cwd=tmp_path)
    (tmp_path / SUITE).write_text(
        OLDER + "\n\n"
        "def test_named_2125():\n    assert True\n\n\n"
        "def test_unnamed_2125():\n    assert True\n")
    (tmp_path / FIXTURE).write_text("def test_in_fixture_file_2125():\n    assert True\n")
    replaces = "⟦replaces-case⟧ replaces 'test_named_2125' in %s.test.sh" % SUITE
    repair = "repairs the fixture 'f' in %s, reproduced by a case ⟦fixture-repair⟧" % FIXTURE
    results = []
    for current in (replaces, repair):
        ledger = tmp_path / ".tdd/ledger.md"
        ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
        results.append(run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)[:2])

    assert results == [
        (1, "test_unnamed_2125 (%s)\ntest_in_fixture_file_2125 (%s)\n" % (earlier, earlier)),
        (1, "test_named_2125 (%s)\ntest_unnamed_2125 (%s)\n" % (earlier, earlier))]


def test_3434_check_earlier_exits_0_with_except_for_a_rewritten_rerouted_case_and_1_without_it(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / SUITE).write_text("def test_base():\n    assert True\n")
    repo = fed_commits()
    repo.add("tests")
    repo.commit("base")
    earlier, current = "step one adds cases", "step two adds another"
    (tmp_path / SUITE).write_text(
        "def test_base():\n    assert True\n\n\n"
        "def test_rerouted_3434():\n    assert 1 == 2\n\n\n"
        "def test_other_3434():\n    assert 1 == 3\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(
        "def test_base():\n    assert True\n\n\n"
        "def test_rerouted_3434():\n    assert True\n\n\n"
        "def test_other_3434():\n    assert 1 == 3\n")
    argv = ["check-earlier", str(ledger), "--step", current]

    with_except = run_cli(tests_frozen, argv + ["--except", "test_rerouted_3434"], cwd=tmp_path)
    without_except = run_cli(tests_frozen, argv, cwd=tmp_path)
    (tmp_path / SUITE).write_text(
        "def test_base():\n    assert True\n\n\n"
        "def test_rerouted_3434():\n    assert True\n\n\n"
        "def test_other_3434():\n    assert True\n")
    other_edited = run_cli(tests_frozen, argv + ["--except", "test_rerouted_3434"], cwd=tmp_path)

    assert [with_except[:2], without_except[:2], other_edited[:2]] == [
        (0, ""), (1, "test_rerouted_3434 (%s)\n" % earlier), (1, "test_other_3434 (%s)\n" % earlier)]


def test_check_earlier_exits_1_naming_an_edited_case_a_replaces_case_marker_naming_another_case_of_the_same_pytest_file_does_not_3624(
        tmp_path, run_cli, tests_frozen, based):
    earlier = "step one adds cases"
    (tmp_path / SUITE).write_text(
        OLDER + "\n\n"
        "def test_named_3624():\n    assert 1 == 2\n\n\n"
        "def test_unnamed_3624():\n    assert 1 == 3\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    (tmp_path / SUITE).write_text(
        OLDER + "\n\n"
        "def test_named_3624():\n    assert 1 == 2\n\n\n"
        "def test_unnamed_3624():\n    assert True\n")
    current = "reverses it, replaces 'test_named_3624' in %s ⟦replaces-case⟧" % SUITE
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_unnamed_3624 (%s)\n" % earlier)


def test_check_earlier_exits_0_printing_nothing_for_a_changed_case_an_unticked_puts_back_step_names_6484(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two adds another"
    repair = "put the check back ⟦puts-back: %s::test_pinned_6484⟧ ⟦diff-checked⟧" % SUITE
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_6484():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, repair, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_6484():\n    assert True\n")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_exits_1_naming_a_changed_case_whose_puts_back_step_is_ticked_6484(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two adds another"
    repair = "put the check back ⟦puts-back: %s::test_pinned_6484⟧ ⟦diff-checked⟧" % SUITE
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_6484():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, repair, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_6484():\n    assert True\n")

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_pinned_6484 (%s)\n" % earlier), out + err


def test_check_earlier_exits_1_naming_a_changed_case_whose_puts_back_mark_is_not_trailing_6484(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two adds another"
    mention = "read the ⟦puts-back: %s::test_pinned_6484⟧ mark of a step ⟦diff-checked⟧" % SUITE
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_6484():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, mention, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_6484():\n    assert True\n")

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_pinned_6484 (%s)\n" % earlier), out + err
