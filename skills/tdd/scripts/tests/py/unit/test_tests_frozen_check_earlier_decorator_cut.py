"""In-process `check-earlier` cases for veri/tests_frozen.py: a case's decorators and an old-cut record."""
import hashlib
import importlib

import pytest
from tests_frozen_check_earlier_support import OLDER, SUITE, make_based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


@pytest.fixture
def based(tmp_path, fed_commits):
    return make_based(tmp_path, fed_commits)


def test_check_earlier_exits_1_naming_the_case_and_its_step_when_a_decorator_is_added_above_a_recorded_case_followed_by_an_undecorated_case_2177(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a first case", "step two adds a second case"
    first = "def test_first_2177():\n    assert 1 == 2\n"
    second = "def test_second_2177():\n    assert True\n"
    (tmp_path / SUITE).write_text(OLDER + "\n\n" + first + "\n\n" + second)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\n@pytest.mark.skip\n" + first + "\n\n" + second)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_first_2177 (%s)\n" % earlier)


def test_check_earlier_exits_1_naming_the_case_and_its_step_when_a_decorator_is_added_above_a_recorded_case_last_in_its_file_2177(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a last case", "step two adds another"
    body = "def test_last_2177():\n    assert 1 == 2\n"
    (tmp_path / SUITE).write_text(OLDER + "\n\n" + body)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\n@pytest.mark.skip\n" + body)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_last_2177 (%s)\n" % earlier)


# test_first_2177's body as the old cut took it: up to the next case's start, its decorator included.
OLD_CUT_BODY = "def test_first_2177():\n    assert 1 == 2\n\n\n@pytest.mark.timeout(60)"


def _old_cut_record(tmp_path, run_cli, tests_frozen, step):
    """Writes `step`'s record as the old cut did: test_first_2177 against OLD_CUT_BODY's digest, no format line."""
    _, record, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record.strip()).write_text("case: test_first_2177\nbody: %s\ttest_first_2177\t%s\n"
                                           % (SUITE, hashlib.sha256(OLD_CUT_BODY.encode()).hexdigest()))


def test_check_earlier_exits_0_printing_nothing_for_a_record_written_with_the_old_cut_against_an_unchanged_file_2177(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    fed_commits()
    earlier, current = "step one adds a case", "step two adds a decorated case"
    (tmp_path / SUITE).write_text(
        "def test_first_2177():\n    assert 1 == 2\n\n\n@pytest.mark.timeout(60)\n"
        "def test_second_2177():\n    assert True\n")
    _old_cut_record(tmp_path, run_cli, tests_frozen, earlier)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_exits_1_naming_a_case_changed_since_a_record_written_with_the_old_cut_2177(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    fed_commits()
    earlier, current = "step one adds a case", "step two adds a decorated case"
    _old_cut_record(tmp_path, run_cli, tests_frozen, earlier)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(
        "def test_first_2177():\n    assert 1 == 3\n\n\n@pytest.mark.timeout(60)\n"
        "def test_second_2177():\n    assert True\n")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_first_2177 (%s)\n" % earlier)


def test_check_earlier_exits_1_naming_the_case_and_its_step_when_only_the_recorded_cases_own_decorator_is_edited_2177(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a decorated case", "step two adds another"
    body = "def test_decorated_2177():\n    assert 1 == 2\n"
    (tmp_path / SUITE).write_text(OLDER + "\n\n@pytest.mark.timeout(5)\n" + body)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\n@pytest.mark.timeout(60)\n" + body)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_decorated_2177 (%s)\n" % earlier)


def test_check_earlier_exits_0_printing_nothing_when_a_later_step_appends_a_decorated_case_after_an_earlier_recorded_one_2177(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two adds a decorated case"
    recorded = OLDER + "\n\ndef test_first_2177():\n    assert 1 == 2\n"
    (tmp_path / SUITE).write_text(recorded)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(
        recorded + '\n\n@pytest.mark.process("a real process")\n@pytest.mark.timeout(60)\n'
        "def test_second_2177():\n    assert True\n")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")
