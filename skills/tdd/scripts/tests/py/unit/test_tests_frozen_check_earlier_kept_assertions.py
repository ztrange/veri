"""In-process `check-earlier` cases for veri/tests_frozen.py: an earlier frozen case that keeps its assertions (PRD 059.4)."""
import importlib

import pytest
from tests_frozen_check_earlier_support import FIXTURE, OLDER, SUITE, make_based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


@pytest.fixture
def based(tmp_path, fed_commits):
    return make_based(tmp_path, fed_commits)


def test_check_earlier_exits_0_naming_on_stderr_an_earlier_frozen_case_that_keeps_its_assertions_once_the_step_has_its_own_record_059_4(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    earlier, current = "step one adds a case", "step two adds another"
    frozen = OLDER + "\n\ndef test_total_059_4():\n    items = [1, 2]\n    assert sum(items) == 3\n"
    monkeypatch.setenv("VERI_ISSUE", "5980")
    (tmp_path / SUITE).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/issue-5980.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / FIXTURE).write_text("def test_new_059_4():\n    assert False\n")
    run_cli(tests_frozen, ["record", "--step", current, FIXTURE], cwd=tmp_path)
    (tmp_path / SUITE).write_text(frozen.replace("[1, 2]", "[2, 1]"))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out, "test_total_059_4" in err) == (0, "", True), out + err


def test_check_earlier_exits_1_naming_an_earlier_frozen_case_whose_setup_changed_with_its_assertions_kept_when_the_step_has_no_record_059_4(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    earlier, current = "step one adds a case", "step two adds another"
    frozen = OLDER + "\n\ndef test_total_059_4():\n    items = [1, 2]\n    assert sum(items) == 3\n"
    monkeypatch.setenv("VERI_ISSUE", "5980")
    (tmp_path / SUITE).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/issue-5980.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(frozen.replace("[1, 2]", "[2, 1]"))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_total_059_4 (%s)\n" % earlier), out + err


def test_check_earlier_exits_1_naming_earlier_frozen_cases_whose_assertions_changed_or_were_removed_when_the_step_has_its_own_record_059_4(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    earlier, current = "step one adds two cases", "step two adds another"
    changed = "\n\ndef test_changed_059_4():\n    total = 3\n    assert total == 3\n"
    removed = "\n\ndef test_removed_059_4():\n    total = 3\n    assert total\n    assert total == 3\n"
    monkeypatch.setenv("VERI_ISSUE", "5980")
    (tmp_path / SUITE).write_text(OLDER + changed + removed)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/issue-5980.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / FIXTURE).write_text("def test_new_059_4():\n    assert False\n")
    run_cli(tests_frozen, ["record", "--step", current, FIXTURE], cwd=tmp_path)
    (tmp_path / SUITE).write_text(OLDER + changed.replace("== 3", "== 4") + removed.replace("    assert total\n", ""))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (
        1, ["test_changed_059_4 (%s)" % earlier, "test_removed_059_4 (%s)" % earlier]), out + err


def test_check_earlier_exits_1_naming_an_earlier_frozen_case_that_keeps_its_assertions_while_its_helpers_assertion_changed_when_the_step_has_its_own_record_059_4(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    earlier, current = "step one adds a case", "step two adds another"
    frozen = (OLDER + "\n\ndef check_total_059_4(items):\n    assert sum(items) == 3\n"
              "\n\ndef test_total_059_4():\n    items = [1, 2]\n    check_total_059_4(items)\n    assert items\n")
    monkeypatch.setenv("VERI_ISSUE", "5980")
    (tmp_path / SUITE).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/issue-5980.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / FIXTURE).write_text("def test_new_059_4():\n    assert False\n")
    run_cli(tests_frozen, ["record", "--step", current, FIXTURE], cwd=tmp_path)
    (tmp_path / SUITE).write_text(frozen.replace("[1, 2]", "[2, 1]").replace("== 3", "> 0"))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_total_059_4 (%s)\n" % earlier), out + err


def test_check_earlier_exits_1_naming_an_earlier_frozen_case_whose_setup_changed_with_its_assertions_kept_when_the_step_has_its_own_record_and_verify_green_is_skipped_059_4(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    earlier, current = "step one adds a case", "step two adds another"
    frozen = OLDER + "\n\ndef test_total_059_4():\n    items = [1, 2]\n    assert sum(items) == 3\n"
    monkeypatch.setenv("VERI_ISSUE", "5980")
    (tmp_path / SUITE).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/issue-5980.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / ".tdd/issue-5980-skip-verify").write_text("green\n")
    (tmp_path / FIXTURE).write_text("def test_new_059_4():\n    assert False\n")
    run_cli(tests_frozen, ["record", "--step", current, FIXTURE], cwd=tmp_path)
    (tmp_path / SUITE).write_text(frozen.replace("[1, 2]", "[2, 1]"))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_total_059_4 (%s)\n" % earlier), out + err


def test_check_earlier_exits_1_naming_an_earlier_frozen_case_whose_test_file_was_deleted_when_the_step_has_its_own_record_059_4(
        tmp_path, run_cli, tests_frozen, based, monkeypatch):
    earlier, current = "step one adds a case", "step two adds another"
    monkeypatch.setenv("VERI_ISSUE", "5980")
    (tmp_path / SUITE).write_text("def test_total_059_4():\n    assert sum([1, 2]) == 3\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/issue-5980.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / FIXTURE).write_text("def test_new_059_4():\n    assert False\n")
    run_cli(tests_frozen, ["record", "--step", current, FIXTURE], cwd=tmp_path)
    (tmp_path / SUITE).unlink()

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_total_059_4 (%s)\n" % earlier), out + err
