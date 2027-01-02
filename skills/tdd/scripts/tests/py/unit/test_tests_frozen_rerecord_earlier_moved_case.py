"""In-process rerecord-earlier cases (PRD 017.9): a case moved to another file."""
import importlib
import json

import pytest
from tests_frozen_rerecord_earlier_support import LEDGER, OLDER, PINNED, STEPS, SUITE, _based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def test_rerecord_earlier_leaves_a_case_moved_to_another_file_with_changed_assertions_recorded_at_the_deleted_file_and_check_earlier_names_it_5990(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    moved = "tests/test_moved.py"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).unlink()
    (tmp_path / moved).write_text(PINNED % "2 == 2")
    repo.add("tests")
    repo.commit("move with a changed assertion")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    before = record.read_bytes()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, record.read_bytes() == before, code, "test_pinned_2199" in out) == (0, True, 1, True)


def test_rerecord_earlier_leaves_a_case_moved_into_two_other_files_recorded_at_the_deleted_file_and_check_earlier_names_it_5990(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).unlink()
    for name in ("tests/test_moved_a.py", "tests/test_moved_b.py"):
        (tmp_path / name).write_text((PINNED % "1 == 2").replace("    assert 1", "    unused = 0\n    assert 1"))
    repo.add("tests")
    repo.commit("move the case into two files")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    before = record.read_bytes()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, record.read_bytes() == before, code, "test_pinned_2199" in out) == (0, True, 1, True)


def test_rerecord_earlier_follows_a_case_moved_with_its_assertions_unchanged_to_another_file_so_check_earlier_exits_0_5990(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    moved = "tests/test_moved.py"
    repo = _based(tmp_path, fed_commits)
    helper = "def check_5990(x):\n    assert x\n\n\ndef test_pinned_2199():\n    check_5990(%s)\n"
    (tmp_path / SUITE).write_text(OLDER + "\n\n" + helper % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).unlink()
    moved_text = (OLDER + "\n\n" + helper % "1 == 2").replace("    check_5990(1", "    unused = 0\n    check_5990(1")
    (tmp_path / moved).write_text(moved_text)
    repo.add("tests")
    head = repo.commit("move the case, assertions unchanged")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    lines = record.read_text().splitlines()
    bodies = [line for line in lines if line.startswith("body: ") and "test_pinned_2199" in line]
    helpers = [line for line in lines if line.startswith("helpers: ") and "test_pinned_2199" in line]
    identity = importlib.import_module("case_identity")
    digest = identity.helper_digest(moved_text, identity.bodies_of(moved_text, "test_pinned_2199")[0])
    events = [json.loads(line) for line in (tmp_path / ".tdd/events.jsonl").read_text().splitlines() if line.strip()]
    logged = [(e["case"], e["file"], e["commit"]) for e in events if e["event"] == "tests-frozen-rerecorded"]

    assert (rerecorded, [moved in line for line in bodies], helpers, logged, code, out) == (
        0, [True], ["helpers: %s\ttest_pinned_2199\t%s" % (moved, digest)], [("test_pinned_2199", moved, head)], 0, "")


def test_rerecord_earlier_follows_a_moved_js_case_whose_source_escapes_a_quote_in_its_title_so_check_earlier_exits_0_6299(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    source, moved = "tests/greet.test.js", "tests/moved.test.js"
    text = 'it("says \\"hi\\"", () => {\n  expect(1 + 1).toBe(2);\n});\n'
    repo = _based(tmp_path, fed_commits)
    (tmp_path / source).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / source).unlink()
    (tmp_path / moved).write_text(text)
    repo.add("tests")
    repo.commit("move the case, unchanged")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    bodies = [line.split("\t")[:2] for line in record.read_text().splitlines() if line.startswith("body: ")]

    assert (rerecorded, bodies, code, out) == (0, [["body: %s" % moved, 'says "hi"']], 0, "")


def test_rerecord_earlier_follows_a_moved_case_when_a_dot_directory_file_holds_the_same_case_6299(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, _ = STEPS
    moved, copy = "tests/test_moved.py", ".hidden/test_copy.py"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).unlink()
    (tmp_path / ".hidden").mkdir()
    for name in (moved, copy):
        (tmp_path / name).write_text(PINNED % "1 == 2")
    repo.add("tests", ".hidden")
    repo.commit("move the case, a copy in a dot directory")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    held = [line.split("\t")[0] for line in record.read_text().splitlines()
            if line.startswith("body: ") and "\ttest_pinned_2199\t" in line]

    assert (rerecorded, held) == (0, ["body: %s" % moved])


def test_rerecord_earlier_follows_a_case_an_earlier_step_moved_when_the_diff_checked_step_then_edits_it_6509(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    move, moved = "step that moves the suite", "tests/test_moved.py"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, move, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).unlink()
    (tmp_path / moved).write_text(PINNED % "1 == 2")
    repo.add("tests")
    repo.commit("move the case unchanged")
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, move, edit, later))
    repo.add(LEDGER)
    repo.commit("add the diff-checked step")
    (tmp_path / moved).write_text((PINNED % "1 == 2").replace("    assert 1", "    unused = 0\n    assert 1"))
    repo.add("tests")
    repo.commit("edit the moved case, assertions unchanged")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    held = [line.split("\t")[0] for line in record.read_text().splitlines()
            if line.startswith("body: ") and "\ttest_pinned_2199\t" in line]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, held, code, out) == (0, ["body: %s" % moved], 0, "")


def test_check_earlier_names_a_case_an_earlier_step_moved_when_the_diff_checked_step_changes_its_assertion_6509(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    move, moved = "step that moves the suite", "tests/test_moved.py"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, move, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).unlink()
    (tmp_path / moved).write_text(PINNED % "1 == 2")
    repo.add("tests")
    repo.commit("move the case unchanged")
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, move, edit, later))
    repo.add(LEDGER)
    repo.commit("add the diff-checked step")
    (tmp_path / moved).write_text(PINNED % "2 == 2")
    repo.add("tests")
    repo.commit("change an assertion of the moved case")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, code, "test_pinned_2199 (%s)" % earlier in out) == (0, 1, True)


def test_rerecord_earlier_keeps_the_record_of_a_moved_case_the_one_holding_file_defines_twice_6509(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    move, moved = "step that moves the suite", "tests/test_moved.py"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, move, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).unlink()
    (tmp_path / moved).write_text(PINNED % "1 == 2")
    repo.add("tests")
    repo.commit("move the case unchanged")
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, move, edit, later))
    repo.add(LEDGER)
    repo.commit("add the diff-checked step")
    twin = (PINNED % "1 == 2").replace("    assert 1", "    unused = 0\n    assert 1")
    (tmp_path / moved).write_text(twin + "\n\n" + twin[len(OLDER):].lstrip())
    repo.add("tests")
    repo.commit("define the moved case twice")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    before = record.read_bytes()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]

    assert (rerecorded, record.read_bytes() == before) == (0, True)
