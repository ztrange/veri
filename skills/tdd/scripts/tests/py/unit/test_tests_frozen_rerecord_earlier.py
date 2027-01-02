"""In-process rerecord-earlier cases on a history committed through fed_commits (PRD 017.9)."""
import importlib
from pathlib import Path

import pytest
from tests_frozen_rerecord_earlier_support import LEDGER, OLDER, PINNED, STEPS, SUITE, _based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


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
