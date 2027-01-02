"""In-process rerecord-earlier cases (PRD 017.9): a case the diff-checked step renamed, and same-titled twins."""
import importlib

import pytest
from tests_frozen_rerecord_earlier_support import LEDGER, PINNED, STEPS, SUITE, _based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def test_rerecord_earlier_rewrites_the_record_to_the_new_title_when_the_diff_checked_step_renamed_the_case_with_its_body_unchanged_5534(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, _ = STEPS
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).write_text((PINNED % "1 == 2").replace("test_pinned_2199", "test_renamed_5534"))
    repo.add("tests")
    repo.commit("rename")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    renamed = (PINNED % "1 == 2").replace("test_pinned_2199", "test_renamed_5534")
    head_lines = [importlib.import_module("frozen_record").body_line(
        SUITE, "test_renamed_5534", "\n".join(importlib.import_module("case_identity").bodies_of(renamed, "test_renamed_5534")))]

    code = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    lines = record.read_text().splitlines()
    held = [line for line in lines if line.startswith("body: ") and "test_" in line]
    cases = [line for line in lines if line.startswith("case: ")]

    assert (code, held, "case: test_renamed_5534" in cases, any("test_pinned_2199" in line for line in cases)) == (
        0, head_lines, True, False)


def test_rerecord_earlier_rewrites_the_record_to_the_new_title_when_the_diff_checked_step_renamed_the_case_and_edited_its_body_so_check_earlier_exits_0_5534(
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
    (tmp_path / SUITE).write_text((PINNED % "2 == 2").replace("test_pinned_2199", "test_renamed_5534"))
    repo.add("tests")
    repo.commit("rename and edit")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    held = [line for line in record.read_text().splitlines() if line.startswith(("case: ", "body: "))]
    edited = "6a444171afe2c55c32ab4ca2710929656fa6c8b1284992b20e5f327c5bcb9386"

    assert (rerecorded, held, code, out) == (
        0, ["case: test_renamed_5534", "body: %s\ttest_renamed_5534\t%s" % (SUITE, edited)], 0, "")


TWINS_FILE = "tests/dup.test.ts"


TWINS = ('describe("a", () => {\n  it("dup", () => {\n    expect(1 + 1).toBe(2);\n  });\n});\n\n'
         'describe("b", () => {\n  it("dup", () => {\n    expect(%s).toBe(%s);\n  });\n});\n')


def test_rerecord_earlier_re_records_same_titled_twins_by_order_when_the_step_edits_only_the_second_so_check_earlier_exits_0_5525(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    repo = _based(tmp_path, fed_commits)
    (tmp_path / TWINS_FILE).write_text(TWINS % ("2 + 2", "4"))
    run_cli(tests_frozen, ["record", "--step", earlier, TWINS_FILE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / TWINS_FILE).write_text(TWINS % ("3 + 3", "6"))
    repo.add("tests")
    repo.commit("edit the second twin")
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    first = "9b73fea6b5c0e799a1fb2f43a2327db424f17c007efe3c6c439f40e942d4ae41"
    second = "b33d7cafb1d8c323774bce86268d301010de1b2b3c0bd0cc6c753e55644e0539"

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    held = [line.split("\t")[-1] for line in record.read_text().splitlines()
            if line.startswith("body: ") and "\tdup\t" in line]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, held, code, out) == (0, [first, second], 0, "")
