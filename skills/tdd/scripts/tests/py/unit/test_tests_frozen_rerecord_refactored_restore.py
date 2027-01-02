"""In-process rerecord-refactored cases on restoring the frozen records when the closing check-earlier or a write fails (PRD 017.11)."""
import importlib

import pytest
from tests_frozen_rerecord_refactored_support import (
    BODY,
    CASE,
    JS_SUITE,
    PLAN_LEDGER,
    ROOT_SUITE,
    STEPS,
    VERDICT,
    _ledger,
    _plan_repo,
    _records,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def _tidied_and_stale(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    """Step A's record over test_one, which the refactor tidies, and test_two, stale at green: returns the green."""
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    suite.write_text(suite.read_text().replace("x = 2\n    assert x\n", "x = 3\n    assert x\n"))
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")
    return green


def test_rerecord_refactored_whose_closing_check_earlier_exits_1_leaves_every_frozen_record_byte_identical_4554(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    green = _tidied_and_stale(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    records = _records(tmp_path)
    before = [r.read_bytes() for r in records]

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, len(records), [r.read_bytes() for r in records]) == (1, 1, before)


def test_rerecord_refactored_whose_closing_check_earlier_exits_2_leaves_every_frozen_record_byte_identical_4554(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / JS_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("it('one', () => {\n  const x = 1;\n  expect(x).toBe(1);\n});\n")
    repo.add(JS_SUITE)
    run_cli(tests_frozen, ["record", "--step", step, JS_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text("it('one', () => {\n  const x = 1;\n  expect(x).toBe(1);\n")
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")
    records = _records(tmp_path)
    before = [r.read_bytes() for r in records]

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, len(records), [r.read_bytes() for r in records]) == (2, 1, before)


def test_rerecord_refactored_whose_closing_check_earlier_fails_restores_two_earlier_steps_records_byte_identical_4554(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, zed = tmp_path / ROOT_SUITE, tmp_path / "test_zed.py"
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    zed.write_text(BODY % ("zero", 5))
    run_cli(tests_frozen, ["record", "--step", STEPS[0], zed.name], cwd=tmp_path)
    repo.add(zed.name)
    repo.commit("Z red", all=True)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    suite.write_text(suite.read_text().replace("x = 2\n    assert x\n", "x = 3\n    assert x\n"))
    _ledger(tmp_path, Z="done", A="done")
    green = repo.commit("A green", all=True)
    zed.write_text(zed.read_text().replace("x = 5\n", "x = 6 - 1\n"))
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")
    records = _records(tmp_path)
    before = [r.read_bytes() for r in records]

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, len(records), [r.read_bytes() for r in records]) == (1, 2, before)


def test_rerecord_refactored_exits_2_when_a_restored_record_cannot_be_written_4554(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    green = _tidied_and_stale(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    (record,) = _records(tmp_path)
    writes = []

    def second_write_refused(name, mode="r", *rest, **kwargs):
        if "w" in mode and str(name).endswith(record.name):
            writes.append(name)
            if len(writes) > 1:
                raise OSError(28, "No space left on device", str(name))
        return open(name, mode, *rest, **kwargs)

    monkeypatch.setattr(tests_frozen.tests_frozen_rerecord, "open", second_write_refused, raising=False)

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, len(writes)) == (2, 2)


def test_rerecord_refactored_whose_second_record_cannot_be_written_exits_2_and_restores_the_first_byte_identical_6483(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, zed = tmp_path / ROOT_SUITE, tmp_path / "test_zed.py"
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    zed.write_text(BODY % ("zero", 5))
    run_cli(tests_frozen, ["record", "--step", STEPS[0], zed.name], cwd=tmp_path)
    repo.add(zed.name)
    repo.commit("Z red", all=True)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, Z="done", A="done")
    green = repo.commit("A green", all=True)
    zed.write_text(zed.read_text().replace("x = 5\n", "x = 6 - 1\n"))
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")
    first, second = (tmp_path / tests_frozen.record_path(step) for step in STEPS[:2])
    before = (first.read_bytes(), second.read_bytes())

    def refusing_open(name, mode="r", *rest, **kwargs):
        if "w" in mode and str(name).endswith(second.name):
            raise OSError(28, "No space left on device", str(name))
        return open(name, mode, *rest, **kwargs)

    monkeypatch.setattr(tests_frozen.tests_frozen_rerecord, "open", refusing_open, raising=False)

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, first.read_bytes() == before[0], second.read_bytes() == before[1]) == (2, True, True)


def test_rerecord_refactored_whose_first_write_back_fails_exits_2_and_still_restores_the_second_record_byte_identical_6483(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, zed = tmp_path / ROOT_SUITE, tmp_path / "test_zed.py"
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    zed.write_text(BODY % ("zero", 5))
    run_cli(tests_frozen, ["record", "--step", STEPS[0], zed.name], cwd=tmp_path)
    repo.add(zed.name)
    repo.commit("Z red", all=True)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    suite.write_text(suite.read_text().replace("x = 2\n    assert x\n", "x = 3\n    assert x\n"))
    _ledger(tmp_path, Z="done", A="done")
    green = repo.commit("A green", all=True)
    zed.write_text(zed.read_text().replace("x = 5\n", "x = 6 - 1\n"))
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")
    first, second = (tmp_path / tests_frozen.record_path(step) for step in STEPS[:2])
    before = (first.read_bytes(), second.read_bytes())
    writes = []

    def first_write_back_refused(name, mode="r", *rest, **kwargs):
        if "w" in mode and str(name).endswith(first.name):
            writes.append(name)
            if len(writes) > 1:
                raise OSError(28, "No space left on device", str(name))
        return open(name, mode, *rest, **kwargs)

    monkeypatch.setattr(tests_frozen.tests_frozen_rerecord, "open", first_write_back_refused, raising=False)

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, first.read_bytes() == before[0], second.read_bytes() == before[1]) == (2, False, True)
