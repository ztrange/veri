"""In-process rerecord-earlier cases on a history committed through fed_commits (PRD 017.9)."""
import importlib
import json
import os
import sys
from pathlib import Path

import pytest


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


# Names, not literals, in calls: a literal suite path reads as a nested run.
SUITE = "tests/test_suite.py"
GO_SUITE = "suite_test.go"
LEDGER = ".tdd/ledger.md"
OLDER = "def test_older_case():\n    assert True\n"
PINNED = OLDER + "\n\ndef test_pinned_2199():\n    assert %s\n"
STEPS = "step one adds a case", "step two ⟦diff-checked⟧ ⟦criterion 1⟧", "step three adds another"


def _based(root, fed_commits, branch="main", also=()):
    """root holding tests/ and .tdd/, the suite holding OLDER committed as "base" with the files `also` names; returns
    the fed_commits log."""
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / ".tdd").mkdir()
    (root / SUITE).write_text(OLDER)
    repo = fed_commits(root=root, branch=branch)
    repo.add("tests", *also)
    repo.commit("base")
    return repo


def _diff_checked_repo(tmp_path, run_cli, tests_frozen, fed_commits, commit_ledger=True):
    """Step one records test_pinned_2199, the ledger ticks it and the diff-checked step two, which edits the case."""
    repo = _based(tmp_path, fed_commits)
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", STEPS[0], SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    if commit_ledger:
        repo.add(LEDGER)
        repo.commit("ledger")
    (tmp_path / SUITE).write_text(PINNED % "2 == 2")
    repo.add("tests")
    repo.commit("edit")
    return ledger, STEPS


def test_rerecord_earlier_derives_the_step_base_from_its_own_commits_so_a_later_plan_commit_neither_empties_the_diff_nor_blocks_the_rewrite_3468(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    pinned = OLDER + "\n\ndef test_pinned_3468():\n    assert %s\n"

    def build(name, edited):
        root = tmp_path / name
        (root / "notes.txt").parent.mkdir(parents=True)
        (root / "notes.txt").write_text("a\n")
        repo = _based(root, fed_commits, branch="tdd/9-x", also=["notes.txt"])
        (root / SUITE).write_text(pinned % "1 == 2")
        run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=root)
        ledger = root / ".tdd/issue-9.md"
        ledger.write_text("- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, edit, later))
        repo.add("tests", ".tdd/issue-9.md")
        repo.commit("red")
        if edited:
            (root / SUITE).write_text(pinned % "2 == 2")
        else:
            (root / "notes.txt").write_text("b\n")
        repo.add("tests", "notes.txt")
        repo.commit("edit")
        ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
        repo.add(".tdd/issue-9.md")
        repo.commit("tick")
        ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n- [ ] step four\n" % (earlier, edit, later))
        repo.add(".tdd/issue-9.md")
        repo.commit("plan: rewrite")
        record = root / run_cli(tests_frozen, ["path", earlier], cwd=root)[1].strip()
        return root, ledger, record

    results = []
    for name, edited in (("changed", True), ("unchanged", False)):
        root, ledger, record = build(name, edited)
        before = record.read_bytes()
        code = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=root,
                       env={"VERI_ISSUE": "9"})[0]
        held = [line for line in record.read_text().splitlines() if line.startswith(("case: ", "body: "))]
        results.append((code, record.read_bytes() != before, held))

    rewritten = "48248f046b3259915da6b80013776de97d209f60542d43e4bc2fd9c809f10b79"
    original = "727c9750ea98541e9276d9768e1b0a63f5853f1c14ddb3e0675bbac5ce39b175"

    assert results == [
        (0, True, ["case: test_pinned_3468", "body: %s\ttest_pinned_3468\t%s" % (SUITE, rewritten)]),
        (0, False, ["case: test_pinned_3468", "body: %s\ttest_pinned_3468\t%s" % (SUITE, original)])]


def test_rerecord_earlier_derives_the_step_base_from_its_own_commits_when_an_earlier_plan_commit_introduced_the_step_line_3468(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    pinned = OLDER + "\n\ndef test_pinned_3468():\n    assert %s\n"

    def build(name, edited):
        root = tmp_path / name
        (root / "notes.txt").parent.mkdir(parents=True)
        (root / "notes.txt").write_text("a\n")
        repo = _based(root, fed_commits, branch="tdd/9-x", also=["notes.txt"])
        ledger = root / ".tdd/issue-9.md"
        ledger.write_text("- [ ] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, edit, later))
        repo.add(".tdd/issue-9.md")
        repo.commit("plan: scope")
        (root / SUITE).write_text(pinned % "1 == 2")
        run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=root)
        repo.add("tests")
        repo.commit("red")
        if edited:
            (root / SUITE).write_text(pinned % "2 == 2")
        else:
            (root / "notes.txt").write_text("b\n")
        repo.add("tests", "notes.txt")
        repo.commit("edit")
        ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
        repo.add(".tdd/issue-9.md")
        repo.commit("plan: drop step two")
        ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
        repo.add(".tdd/issue-9.md")
        repo.commit("plan: re-add step two")
        ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n- [ ] step four\n" % (earlier, edit, later))
        repo.add(".tdd/issue-9.md")
        repo.commit("plan: rewrite")
        record = root / run_cli(tests_frozen, ["path", earlier], cwd=root)[1].strip()
        return root, ledger, record

    results = []
    for name, edited in (("changed", True), ("unchanged", False)):
        root, ledger, record = build(name, edited)
        before = record.read_bytes()
        code = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=root,
                       env={"VERI_ISSUE": "9"})[0]
        held = [line for line in record.read_text().splitlines() if line.startswith(("case: ", "body: "))]
        results.append((code, record.read_bytes() != before, held))

    after_readd = "48248f046b3259915da6b80013776de97d209f60542d43e4bc2fd9c809f10b79"
    untouched = "727c9750ea98541e9276d9768e1b0a63f5853f1c14ddb3e0675bbac5ce39b175"

    assert results == [
        (0, True, ["case: test_pinned_3468", "body: %s\ttest_pinned_3468\t%s" % (SUITE, after_readd)]),
        (0, False, ["case: test_pinned_3468", "body: %s\ttest_pinned_3468\t%s" % (SUITE, untouched)])]


def test_rerecord_earlier_keeps_the_record_of_a_case_edited_in_a_commit_before_the_step_base_and_check_earlier_names_it_2199(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _based(tmp_path, fed_commits)
    earlier, edit, later = STEPS
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    (tmp_path / SUITE).write_text(PINNED % "2 == 2")
    repo.add("tests")
    repo.commit("edit before the step base")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (code, "test_pinned_2199 (%s)" % earlier in out, rerecorded) == (1, True, 0)


def test_rerecord_earlier_leaves_the_ticked_steps_own_record_byte_for_byte_and_rewrites_the_earlier_steps_2199(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _based(tmp_path, fed_commits)
    earlier, edit = STEPS[:2]
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    paths = [Path(run_cli(tests_frozen, ["path", step], cwd=tmp_path)[1].strip()) for step in (earlier, edit)]
    paths = [p if p.is_absolute() else tmp_path / p for p in paths]
    paths[1].write_text(paths[0].read_text())
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n" % (earlier, edit))
    repo.add(".tdd")
    repo.commit("ledger")
    (tmp_path / SUITE).write_text(PINNED % "2 == 2")
    repo.add("tests")
    repo.commit("edit")
    own_before, earlier_before = paths[1].read_bytes(), paths[0].read_text()

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]

    pinned = "body: %s\ttest_pinned_2199\t" % SUITE
    expected = [pinned + "87c395e5e0ae4886daf9679c58f2e65d38a85b946d6c89be56b7e038b7a9a87e" if line.startswith(pinned) else line for line in earlier_before.splitlines()]
    assert (rerecorded, paths[1].read_bytes() == own_before, paths[0].read_text().splitlines()) == (0, True, expected)


def test_rerecord_earlier_keeps_the_record_of_a_frozen_case_edited_only_in_the_working_tree_2199(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _based(tmp_path, fed_commits)
    earlier, edit, later = "step one adds a case", "step two ⟦diff-checked⟧ ⟦criterion 6⟧", "step three adds another"
    (tmp_path / SUITE).write_text(PINNED % "1 == 2")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / SUITE).write_text(PINNED % "2 == 2")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (code, rerecorded, "test_pinned_2199 (%s)" % earlier in out) == (1, 0, True)


def test_rerecord_earlier_run_from_a_subdirectory_with_a_relative_ledger_path_rewrites_the_changed_case_2199(
        tmp_path, run_cli, tests_frozen, fed_commits):
    ledger, (_, edit, later) = _diff_checked_repo(tmp_path, run_cli, tests_frozen, fed_commits)

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", "../" + LEDGER, "--step", edit],
                         cwd=tmp_path / "tests")[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, code, out) == (0, 0, "")


def test_rerecord_earlier_with_a_ledger_no_commit_touched_is_exit_2_and_rewrites_no_record_2199(
        tmp_path, run_cli, tests_frozen, fed_commits):
    ledger, (earlier, edit, _) = _diff_checked_repo(tmp_path, run_cli, tests_frozen, fed_commits, commit_ledger=False)
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)

    assert (code, record.read_bytes() == before, "ledger" in err) == (2, True, True)


def test_rerecord_earlier_when_git_show_fails_on_a_recorded_file_is_exit_2_not_read_as_no_cases_2199(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch):
    ledger, (earlier, edit, _) = _diff_checked_repo(tmp_path, run_cli, tests_frozen, fed_commits)
    history = tests_frozen.case_history
    readable = history.cases_at

    def corrupted_at_head(rev, path):
        """As git show fails on HEAD's corrupted blob of the suite, at every revision naming HEAD's commit:
        case_history raises, naming rev and path."""
        if path == SUITE and history.commit_of(rev) == history.commit_of("HEAD"):
            raise OSError("git show %s:%s failed: error: inflate: data stream error" % (rev, path))
        return readable(rev, path)

    monkeypatch.setattr(history, "cases_at", corrupted_at_head)
    record = tmp_path / run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)

    assert (code, record.read_bytes() == before, SUITE in err) == (2, True, True)


def test_rerecord_earlier_returns_2_naming_the_record_when_writing_it_raises_2199(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch, capfd):
    ledger, (earlier, edit, _) = _diff_checked_repo(tmp_path, run_cli, tests_frozen, fed_commits)
    record = run_cli(tests_frozen, ["path", earlier], cwd=tmp_path)[1].strip()

    def refusing_open(name, mode="r", *rest, **kwargs):
        if "w" in mode and str(name).endswith(record):
            raise OSError(28, "No space left on device", str(name))
        return open(name, mode, *rest, **kwargs)

    monkeypatch.setattr(tests_frozen.tests_frozen_rerecord, "open", refusing_open, raising=False)
    monkeypatch.chdir(tmp_path)

    code = tests_frozen.rerecord_earlier(str(ledger), edit)

    assert (code, record in capfd.readouterr().err) == (2, True)


def test_rerecord_earlier_leaves_one_helpers_line_from_head_for_a_go_case_whose_record_held_two_stale_ones_so_check_earlier_exits_0_2998(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / GO_SUITE
    asserts = "".join("\tif x != %d {\n\t\tt.Fatal(\"bad %d\")\n\t}\n" % (n, n) for n in (1, 2, 3))
    repo = fed_commits()
    (tmp_path / "base.txt").write_text("base\n")
    repo.add("base.txt")
    repo.commit("base")
    earlier, edit, later = STEPS
    suite.write_text("func TestX(t *testing.T) {\n\tx := 1\n" + asserts + "}\n")
    run_cli(tests_frozen, ["record", "--step", earlier, GO_SUITE], cwd=tmp_path)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    stale = "".join("helpers: suite_test.go\tTestX\t%s\n" % (digit * 64) for digit in "67")
    record.write_text("".join(
        line + stale if line.startswith("body: ") else line for line in record.read_text().splitlines(keepends=True)))
    repo.add(GO_SUITE)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    suite.write_text("func requireAll(t *testing.T, x int) {\n" + asserts + "}\n\n"
                     "func TestX(t *testing.T) {\n\tx := 1\n\trequireAll(t, x)\n}\n")
    repo.add(GO_SUITE)
    repo.commit("edit moves the assertions into a helper")
    held = "89c6098cd66d9e23a99b94b50087662a42583a955cea3d9c9824516183c31467"

    run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]

    assert ([line for line in record.read_text().splitlines() if line.startswith("helpers: ")], checked) == (
        ["helpers: suite_test.go\tTestX\t%s" % held], (0, ""))


def test_rerecord_earlier_rewrites_body_and_helpers_lines_together_from_head_when_a_diff_checked_step_makes_a_case_call_a_new_helper_3052(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _based(tmp_path, fed_commits)
    suite = tmp_path / SUITE
    earlier, edit, later = STEPS
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef check_old(x):\n    assert x == 1\n\n\n"
                     "def test_pinned_3052():\n    check_old(1)\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef check_new(x):\n    assert x == 1\n    assert x < 2\n\n\n"
                     "def test_pinned_3052():\n    check_new(1)\n")
    repo.add("tests")
    repo.commit("edit makes the case call a new helper")
    text = suite.read_text()
    head = importlib.import_module("case_identity").helper_digest(text, importlib.import_module("case_identity").bodies_of(text, "test_pinned_3052")[0])

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    held = [line.split("\t")[-1] for line in record.read_text().splitlines() if line.startswith("helpers: ")]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, held, code, out) == (0, [head], 0, "")


def test_rerecord_earlier_leaves_no_helpers_line_for_a_case_that_calls_no_helper_at_head_3052(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _based(tmp_path, fed_commits)
    suite = tmp_path / SUITE
    earlier, edit, later = STEPS
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef check_old(x):\n    assert x == 1\n\n\n"
                     "def test_pinned_3052():\n    check_old(1)\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    identity, text = importlib.import_module("case_identity"), suite.read_text()
    stale = importlib.import_module("frozen_record").helpers_line(
        SUITE, "test_pinned_3052", identity.helper_digest(text, identity.bodies_of(text, "test_pinned_3052")[0])) + "\n"
    record.write_text("".join(
        line + stale if line.startswith("body: ") else line for line in record.read_text().splitlines(keepends=True)))
    assert stale in record.read_text()
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef test_pinned_3052():\n    assert 1 == 1\n")
    repo.add("tests")
    repo.commit("edit makes the case call no helper")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    held = [line for line in record.read_text().splitlines() if line.startswith(("body: ", "helpers: "))]

    assert (rerecorded, held) == (0, ["body: %s\ttest_pinned_3052\t" % SUITE + "3a958402a1ad1657cd57dce24295890403c63e887579509604bafe1893cdc00c"])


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


def test_rerecord_earlier_keeps_the_helpers_digest_of_a_case_whose_helper_moved_unchanged_to_an_imported_file_so_check_earlier_exits_0_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    check, case = "def check(x):\n    assert x == 1\n", "def test_h():\n    check(1)\n"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / calc).write_text(check + "\n\n" + case)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    held = "helpers: tests/test_calc.py\ttest_h\t4956b0839803de815cde5ed0c13a9ea98632a14ac6191cb333213b977c4141b8"
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(check)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + case)
    repo.add("tests")
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    lines = [line for line in record.read_text().splitlines() if line.startswith("helpers: ")]

    assert (rerecorded, lines, code, out) == (0, [held], 0, "")


def test_check_earlier_names_a_case_whose_helper_moved_to_an_imported_file_with_a_changed_non_assertion_line_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    check, case = "def check(x):\n    assert x == 1\n", "def test_h():\n    check(1)\n"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / calc).write_text(check + "\n\n" + case)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(check + "\n\n" + case, case))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(check.replace("    assert", "    x = 1\n    assert"))
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + case)
    repo.add("tests")
    repo.commit("move the helper, changing a line that is no assertion")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, code, "test_h (%s)" % earlier in out) == (0, 1, True)


def test_check_earlier_names_a_case_whose_moved_helper_changed_while_other_files_hold_a_copy_of_the_original_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    copies = "tests/test_other.py", "support/old_checks.py"
    check, case = "def check(x):\n    assert x == 1\n", "def test_h():\n    check(1)\n"
    for copy in copies:
        (tmp_path / copy).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / copy).write_text(check)
    repo = _based(tmp_path, fed_commits, also=copies)
    (tmp_path / calc).write_text(check + "\n\n" + case)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    held = "helpers: tests/test_calc.py\ttest_h\t4956b0839803de815cde5ed0c13a9ea98632a14ac6191cb333213b977c4141b8"
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(check.replace("assert x == 1", "assert True"))
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + case)
    repo.add("tests")
    repo.commit("move the helper, changing its body")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    (tmp_path / helpers).write_text(check)
    repo.add(helpers)
    repo.commit("give the moved helper its original body")
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]

    assert (rerecorded, code, "test_h (%s)" % earlier in out, unchanged) == (0, 1, True, (0, ""))


PY_CHECK = "def check(x):\n    assert x == 1\n"
PY_CASE = "def test_h():\n    check(1)\n"
JS_CHECK = "function check(x) {\n  expect(x).toBe(1);\n}\n"
JS_CASE = 'test("h", () => {\n  check(1);\n});\n'
GO_CHECK = 'func check(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("not one")\n\t}\n}\n'
GO_CASE = "func TestH(t *testing.T) {\n\tcheck(t, 1)\n}\n"
GO_HEAD = 'package calc\n\nimport "testing"\n\n'
# (test file, its head, helper, case name, case, new home, the home's text, the test file's head after, assertion edit)
MOVED_HELPERS = {
    "python-import-module": (
        "tests/test_calc.py", "", PY_CHECK, "test_h", PY_CASE, "tests/helpers.py", PY_CHECK,
        "import helpers\n\ncheck = helpers.check\n\n\n", ("== 1", "== 2")),
    "python-other-directory": (
        "tests/test_calc.py", "", PY_CHECK, "test_h", PY_CASE, "support/checks.py", PY_CHECK,
        "from support.checks import check\n\n\n", ("== 1", "== 2")),
    "javascript-alias-export": (
        "tests/calc.test.js", "", JS_CHECK, "h", JS_CASE, "src/testing/check.js", "export " + JS_CHECK,
        'import { check } from "@testing/check";\n\n', ("toBe(1)", "toBe(2)")),
    "go-non-test-file": (
        "calc_test.go", GO_HEAD, GO_CHECK, "TestH", GO_CASE, "checks.go", GO_HEAD + GO_CHECK,
        GO_HEAD, ("x != 1", "x != 2")),
}


@pytest.mark.parametrize("moved", MOVED_HELPERS.values(), ids=MOVED_HELPERS.keys())
def test_check_earlier_accepts_a_case_whose_helper_moved_unchanged_to_any_file_of_the_repository_6813(
        tmp_path, run_cli, tests_frozen, fed_commits, moved):
    source, head, check, name, case, home, home_text, new_head, edit_assertion = moved
    earlier, edit, later = STEPS
    (tmp_path / "jsconfig.json").write_text('{"compilerOptions": {"paths": {"@testing/*": ["./src/testing/*"]}}}\n')
    repo = _based(tmp_path, fed_commits, also=("jsconfig.json",))
    text = head + check + "\n" + case
    (tmp_path / source).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\t%s\t%s" % (source, name, identity.helper_digest(text, identity.bodies_of(text, name)[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(source)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / home).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / home).write_text(home_text)
    (tmp_path / source).write_text(new_head + case)
    repo.add(source, home)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    (tmp_path / home).write_text(home_text.replace(*edit_assertion))
    repo.add(home)
    repo.commit("change the moved helper's assertion")
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, unchanged, code, "%s (%s)" % (name, earlier) in out) == (0, (0, ""), 1, True)


def test_check_earlier_recognises_a_const_let_or_var_arrow_function_as_the_definition_of_a_moved_helper_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    source, home, other = "tests/calc.test.js", "tests/helpers.js", "tests/other.js"
    check = "const check = (x) => {\n  expect(x).toBe(1);\n};\n"
    repo = _based(tmp_path, fed_commits)
    text = check + "\n" + JS_CASE
    (tmp_path / source).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\th\t%s" % (source, identity.helper_digest(text, identity.bodies_of(text, "h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(source)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / home).write_text("export " + check)
    (tmp_path / source).write_text('import { check } from "./helpers";\n\n' + JS_CASE)
    repo.add(source, home)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    beside = {}
    for keyword in ("let", "var"):
        (tmp_path / other).write_text(check.replace("const", keyword).replace("toBe(1)", "toBe(2)"))
        repo.add(other)
        repo.commit("define check differently with %s" % keyword)
        beside[keyword] = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0]

    assert (rerecorded, unchanged, beside) == (0, (0, ""), {"let": 1, "var": 1})


def test_check_earlier_accepts_a_moved_helper_beside_a_different_definition_that_existed_when_the_case_was_frozen_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers, other = "tests/test_calc.py", "tests/helpers.py", "tests/test_other.py"
    (tmp_path / "tests").mkdir()
    (tmp_path / other).write_text(PY_CHECK.replace("== 1", "== 2"))
    repo = _based(tmp_path, fed_commits, also=(other,))
    text = PY_CHECK + "\n\n" + PY_CASE
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(calc)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + PY_CASE)
    repo.add(calc, helpers)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    (tmp_path / other).write_text(PY_CHECK.replace("== 1", "== 3"))
    repo.add(other)
    repo.commit("define check differently again")
    code = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0]

    assert (rerecorded, unchanged, code) == (0, (0, ""), 1)


def test_check_earlier_writes_nothing_on_stderr_accepting_a_helper_moved_to_a_file_new_since_the_freeze_6813(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    repo = _based(tmp_path, fed_commits)
    text = PY_CHECK + "\n\n" + PY_CASE
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(calc)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + PY_CASE)
    repo.add(calc, helpers)
    repo.commit("move the helper, unchanged")
    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    history = importlib.import_module("case_history")
    shown = history.text_at

    def text_at_as_git_show(rev, path, quiet=False):
        if not quiet and path not in history.paths_at(rev, os.path.dirname(path)):
            sys.stderr.write("fatal: path '%s' exists on disk, but not in '%s'\n" % (path, rev))
        return shown(rev, path, quiet)

    monkeypatch.setattr(history, "text_at", text_at_as_git_show)

    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, checked) == (0, (0, "", ""))


def test_check_earlier_accepts_a_moved_helper_beside_a_different_definition_in_a_file_renamed_since_the_freeze_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    other, renamed = "tests/test_other.py", "tests/test_renamed.py"
    (tmp_path / "tests").mkdir()
    (tmp_path / other).write_text(PY_CHECK.replace("== 1", "== 2"))
    repo = _based(tmp_path, fed_commits, also=(other,))
    text = PY_CHECK + "\n\n" + PY_CASE
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(calc)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + PY_CASE)
    repo.add(calc, helpers)
    repo.mv(other, renamed)
    repo.commit("move the helper, unchanged, and rename the other definition's file")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    (tmp_path / renamed).write_text(PY_CHECK.replace("== 1", "== 3"))
    repo.add(renamed)
    repo.commit("define check differently in the renamed file")
    code = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0]

    assert (rerecorded, unchanged, code) == (0, (0, ""), 1)


def test_check_earlier_reads_revisions_back_to_the_oldest_one_whose_helpers_match_the_recorded_digest_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    other, other_helpers = "tests/test_other.py", "tests/other_helpers.py"
    prepare = "def prepare(x):\n    assert x > 0\n    return x\n"
    build = "def build(x):\n    return x\n"
    verify = "def verify(x):\n    assert x == 2\n"
    case, other_case = "def test_h():\n    check(prepare(1))\n", "def test_g():\n    verify(build(2))\n"
    repo = _based(tmp_path, fed_commits)
    text, other_text = (PY_CHECK + "\n\n" + prepare + "\n\n" + case,
                        verify + "\n\n" + build + "\n\n" + other_case)
    (tmp_path / calc).write_text(text)
    (tmp_path / other).write_text(other_text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc, other], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held, other_held = ("helpers: %s\t%s\t%s" % (name, test, identity.helper_digest(
        source, identity.bodies_of(source, test)[0]))
        for name, test, source in ((calc, "test_h", text), (other, "test_g", other_text)))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    lines = record.read_text()
    record.write_text(lines + held + "\n" + other_held + "\n")
    repo.add(calc, other)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text("def prepare(x):\n    return x\n")
    text = "from helpers import prepare\n\n\n" + PY_CHECK + "\n\n" + case
    (tmp_path / calc).write_text(text)
    (tmp_path / other_helpers).write_text(build.replace("return x", "return x + 1"))
    (tmp_path / other).write_text("from other_helpers import build\n\n\n" + verify + "\n\n" + other_case)
    rerecord = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    record.write_text(lines + rerecord + "\n" + other_held + "\n")
    repo.add(calc, helpers, other, other_helpers)
    repo.commit("change the other helpers, re-recording the digest that changes")
    (tmp_path / helpers).write_text("def prepare(x):\n    return x\n\n\n" + PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check, prepare\n\n\n" + case)
    (tmp_path / other_helpers).write_text(build.replace("return x", "return x + 1") + "\n\n" + verify)
    (tmp_path / other).write_text("from other_helpers import build, verify\n\n\n" + other_case)
    repo.add(calc, helpers, other, other_helpers)
    repo.commit("move the remaining helpers, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]

    assert (rerecorded, checked) == (0, (1, "test_g (%s)\n" % earlier))


def test_check_earlier_counts_a_const_let_or_var_line_as_a_helper_definition_only_when_it_assigns_a_function_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    source, home, other = "tests/calc.test.js", "tests/check.js", "tests/other.js"
    repo = _based(tmp_path, fed_commits)
    text = JS_CHECK + "\n" + JS_CASE
    (tmp_path / source).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\th\t%s" % (source, identity.helper_digest(text, identity.bodies_of(text, "h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(source)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / home).write_text(JS_CHECK + "module.exports = check;\n")
    (tmp_path / source).write_text('const check = require("./check");\n\n' + JS_CASE)
    repo.add(source, home)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    required = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    beside = []
    for line in ('const check = (1 + 2) * 3;', "var check = function (x) {};",
                 "let check = async (x) => {};", "const check = async function (x) {};",
                 "const check = async x => x;"):
        (tmp_path / other).write_text(line + "\n")
        repo.add(other)
        repo.commit(line)
        beside.append(run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0])

    assert (rerecorded, required, beside) == (0, (0, "", ""), [0, 1, 1, 1, 1])


def test_check_earlier_refuses_a_case_as_unheld_only_when_every_candidate_caller_body_finds_the_helper_unheld_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    reader, identity = (importlib.import_module(name) for name in ("case_reader", "case_identity"))
    record_format = importlib.import_module("frozen_record")
    go_tail = "func tail(t *testing.T, x int) {\n\t_ = x + 2\n}\n"
    go_case = "func TestH(t *testing.T) {\n\tcheck(t, 1)\n\t_ = `\n}\n`\n\ttail(t, 2)\n}\n"
    py_tail = "def tail(x):\n    return x + 2\n"
    py_case = PY_CASE + "\n\nRESULT = tail(2)\n"
    go_both = go_case.replace("\t_ = `", "\ttail(t, 2)\n\t_ = `")
    py_both = py_case.replace("\n\n\nRESULT", "\n    tail(2)\n\n\nRESULT")
    go = (GO_SUITE, "TestH", GO_HEAD, GO_CHECK, go_tail)
    go_move = ("checks.go", GO_HEAD, GO_HEAD, lambda text: reader.brace_cut_go(text[text.index("func TestH("):]))
    py = ("tests/test_calc.py", "test_h", "", PY_CHECK, py_tail)
    py_move = ("tests/helpers.py", "", "from helpers import tail\n\n\n",
               lambda text: dict(reader.old_cut_cases_all(text))["test_h"])
    shapes = {
        "only the whole body calls the moved helper": (*go, go_case, *go_move),
        "only the earlier cut calls the moved helper": (*py, py_case, *py_move),
        "both Go bodies call the moved helper": (*go, go_both, *go_move),
        "both Python bodies call the moved helper": (*py, py_both, *py_move),
    }
    checked = {}
    for shape, (source, name, head, kept, moved, case, home, home_head, new_head, cut) in shapes.items():
        root = tmp_path / str(len(checked))
        root.mkdir()
        repo = _based(root, fed_commits)
        text = head + kept + "\n\n" + moved + "\n\n" + case
        (root / source).write_text(text)
        run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=root)
        recorded = cut(text)
        (record,) = (root / ".tdd").glob("tests-frozen-*.record")
        lines = [record_format.body_line(source, name, recorded) if line.startswith("body: %s\t%s\t" % (source, name))
                 else line for line in record.read_text().splitlines() if line != "format: 2"]
        lines.append("helpers: %s\t%s\t%s" % (source, name, identity.helper_digest(kept, kept)))
        record.write_text("\n".join(lines) + "\n")
        repo.add(source)
        repo.commit("red")
        ledger = root / LEDGER
        ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
        repo.add(LEDGER)
        repo.commit("ledger")
        (root / home).write_text(home_head + moved.replace("+ 2", "+ 3"))
        (root / source).write_text(new_head + kept + "\n\n" + case)
        repo.add(source, home)
        repo.commit("move one helper, changing it")
        checked[shape] = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=root)[:2]

    assert checked == {
        "only the whole body calls the moved helper": (0, ""),
        "only the earlier cut calls the moved helper": (0, ""),
        "both Go bodies call the moved helper": (1, "TestH (%s)\n" % earlier),
        "both Python bodies call the moved helper": (1, "test_h (%s)\n" % earlier)}


def test_rerecord_earlier_drops_the_helpers_line_of_a_case_that_calls_no_helper_any_more_so_check_earlier_exits_0_6833(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc = "tests/test_calc.py"
    check = "def check(x):\n    assert x == 1\n"
    calls, direct, kept = ("def test_h():\n    check(1)\n", "def test_h():\n    assert 1 == 1\n",
                           "def test_kept():\n    check(1)\n")
    text = "\n\n".join((check, calls, kept))
    identity = importlib.import_module("case_identity")
    held = {name: "helpers: %s\t%s\t%s" % (calc, name, identity.helper_digest(text, identity.bodies_of(text, name)[0]))
            for name in ("test_h", "test_kept")}
    repo = _based(tmp_path, fed_commits)
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    lines = []
    for line in record.read_text().splitlines():
        lines.append(line)
        if line.startswith("body: "):
            lines.append(held[line.split("\t")[1]])
    record.write_text("\n".join(lines) + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / calc).write_text("\n\n".join((check, direct, kept)))
    repo.add("tests")
    repo.commit("edit makes the case call no helper")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    left = [line for line in record.read_text().splitlines() if line.startswith("helpers: ")]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, left, code, out) == (0, [held["test_kept"]], 0, "")
