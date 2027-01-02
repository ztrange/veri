"""In-process cases for veri/diff_step.py: a retire-pins step's caller-break rows and their runs (#6574, #6661)."""
import importlib
import json
import os

import pytest

from diff_step_support import (
    LEDGER,
    STEP_BASE,
    Fake,
    _short,
    make_diff,
)


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    return make_diff(monkeypatch, run_cli, tmp_path)


def test_6574_the_caller_breaks_run_in_slices_and_the_next_call_only_waits_on_them(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / ".tdd" / "develop-diff.out").write_text("CALLER_BREAK: app.py | a | b\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    answers = {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n"),
               ("detach-command.sh", "wait"): (3, "")}
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    second = diff(step=step, answers=answers)
    third = diff(step=step, answers=answers)

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (second, third)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1]) for c in second[3].calls if c[0] == "detach-command.sh"]
    assert started == [("start", "caller-breaks", "break-check.sh",
                        ".tdd/caller-breaks.jsonl", "tests/test_a.py", "--", "make", "unit"),
                       ("wait", "caller-breaks")]
    assert [(c[0], c[1][:2]) for c in third[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]
    assert (diff.wt / ".tdd" / "issue-12-diff-step-wait").exists()


def test_6661_the_second_caller_break_run_is_sliced_and_the_next_call_only_waits_on_it(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text(row + "\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    answered = diff.wt / ".tdd" / "caller-breaks.out"

    class Runs(Fake):
        """A started check has no output, and is still running until <answered> holds some."""

        def __call__(self, name, *args, **kw):
            result = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                answered.write_text("")
            if os.path.basename(name) == "detach-command.sh" and args[0] == "wait":
                return (1, "2\n", "") if answered.read_text() else (3, "", "")
            return result

    answers = {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n")}
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, fake=Runs(answers))
    answered.write_text(row + ": unpinned\n")

    third = diff(step=step, fake=Runs(answers))
    fourth = diff(step=step, fake=Runs(answers))

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (third, fourth)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1]) for c in third[3].calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert started == [("start", "caller-breaks", "break-check.sh",
                        ".tdd/caller-breaks.jsonl", "tests/test_slow_app.py", "--", "make", "unit")]
    assert [(c[0], c[1][:2]) for c in fourth[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]


@pytest.mark.parametrize("second_line", ["{row}: no-answer\n", ""], ids=["answered-no-answer", "not-answered"])
def test_6661_a_caller_break_row_the_second_run_leaves_without_an_answer_stops_the_step_with_exit_2_and_adds_no_step(
        diff, monkeypatch, second_line):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    ledger = "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step
    (diff.wt / ".tdd" / "issue-12.md").write_text(ledger)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    unnoticed, unanswered = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % (unnoticed, unanswered))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = ["%s: unpinned\n%s: unpinned\n" % (unnoticed, unanswered),
            "%s: unpinned\n" % unnoticed + second_line.format(row=unanswered)]

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (diff.wt / ".tdd" / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, fake=Runs({("git", "rev-list"): (0, STEP_BASE + "\n")}))

    assert (code, runs, fake.launched(), "step-tick.sh" in fake.names()) == (2, [], [], False), (out, err)
    assert (diff.wt / ".tdd" / "issue-12.md").read_text() == ledger


def test_6661_a_caller_break_row_the_second_run_leaves_unchecked_still_gets_its_pair_of_steps(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text(row + "\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = [row + ": unpinned\n", row + ": unchecked\n"]

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (diff.wt / ".tdd" / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, fake=Runs({("git", "rev-list"): (0, STEP_BASE + "\n")}))

    assert (code, runs, fake.launched()) == (0, [], ["verdict-diff"]), (out, err)
    ledger = (diff.wt / ".tdd" / "issue-12.md").read_text()
    added = [line for line in ledger.split(step + "\n", 1)[1].splitlines() if line.startswith("- [ ] ")]
    assert ["⟦diff-checked⟧" in line for line in added] == [True, False], ledger
    assert ["⟦replacement⟧" in line for line in added] == [False, True], ledger


@pytest.mark.parametrize("unpinned_too", [False, True], ids=["no-second-run", "another-row-starts-one"])
def test_6661_a_caller_break_row_the_first_run_leaves_unchecked_is_printed_and_gets_no_pair_of_steps(
        diff, monkeypatch, unpinned_too):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    unchecked, unpinned = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    rows = [unchecked, unpinned] if unpinned_too else [unchecked]
    (diff.wt / ".tdd" / "develop-diff.out").write_text("\n".join(rows) + "\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = ["%s: unchecked\n" % unchecked]
    if unpinned_too:
        runs = [runs[0] + "%s: unpinned\n" % unpinned, "%s: unpinned\n" % unpinned]

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (diff.wt / ".tdd" / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, fake=Runs({("git", "rev-list"): (0, STEP_BASE + "\n")}))

    assert (code, runs, fake.launched()) == (0, [], ["verdict-diff"]), (out, err)
    assert unchecked + ": unchecked" in out.splitlines()
    ledger = (diff.wt / ".tdd" / "issue-12.md").read_text()
    added = [line for line in ledger.split(step + "\n", 1)[1].splitlines() if line.startswith("- [ ] ")]
    about = [("strip(a)" in line, "strip(b)" in line) for line in added]
    assert about == ([(False, True)] * 2 if unpinned_too else []), ledger


def test_6574_a_caller_break_rows_escaped_pipe_reaches_break_check_as_a_pipe_unless_the_file_holds_it_escaped(
        diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("label = kind | flag\n")
    (diff.wt / "grep.py").write_text('PATTERN = r"a\\|b"\n')
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | kind \\| flag | kind \\| other\n"
        "CALLER_BREAK: grep.py | a\\|b | a\\|c\n"
        "SUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                    ("detach-command.sh", "wait"): (3, "")})[3]

    breaks = diff.wt / fake.call("detach-command.sh", "start")[1][3]
    rows = [json.loads(line) for line in breaks.read_text().splitlines()]
    assert [(row["file"], row["old"], row["new"]) for row in rows] == [
        ("app.py", "kind | flag", "kind | other"), ("grep.py", "a\\|b", "a\\|c")]


@pytest.mark.parametrize("row", [
    "CALLER_BREAK: app.py | strip(q) | strip(z)",
    "CALLER_BREAK: app.py | strip(b) | strip(z)",
    "CALLER_BREAK: app.py | strip(a) | strip(a)",
    "CALLER_BREAK: gone.py | strip(a) | strip(z)",
    "CALLER_BREAK: app.py | strip(a)",
], ids=["old-absent", "old-twice", "old-equals-new", "no-such-file", "not-three-fields"])
def test_6574_a_caller_break_row_that_cannot_be_applied_rejects_the_step_before_any_break_is_run(
        diff, monkeypatch, row):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\nthree = strip(b)\n")
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | strip(a) | strip(z)\n%s\nSUITE: make unit 1 passed\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (3, "")})

    reason = diff.wt / ".tdd" / "verify-diff.reason"
    named = reason.exists() and row in reason.read_text()
    rejected = (diff.wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, "detach-command.sh" in fake.names(), fake.launched(), named, rejected) == (
        1, False, [], True, True), (out, err)


def test_6574_the_rejection_lists_every_caller_break_row_that_cannot_be_applied(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    rows = ["CALLER_BREAK: app.py | strip(q) | strip(z)", "CALLER_BREAK: gone.py | strip(a) | strip(z)"]
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % tuple(rows))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, _ = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                 ("detach-command.sh", "wait"): (3, "")})

    reason = diff.wt / ".tdd" / "verify-diff.reason"
    listed = [row for row in rows if reason.exists() and row in reason.read_text()]
    assert (code, listed) == (1, rows), (out, err)


def test_6574_the_rejection_lists_every_file_that_owes_a_caller_break_row(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    files = ["app.py", "cli.py"]
    monkeypatch.setattr(caller_breaks, "owing", lambda *a: set(files))
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, _ = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                 ("detach-command.sh", "wait"): (3, "")})

    reason = diff.wt / ".tdd" / "verify-diff.reason"
    listed = [file for file in files if reason.exists() and file in reason.read_text()]
    assert (code, listed) == (1, files), (out, err)


def test_6574_an_unchecked_caller_break_row_is_printed_and_the_step_goes_on_to_the_verdict_diff(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    caught, unchecked = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % (caught, unchecked))
    (diff.wt / ".tdd" / "caller-breaks.out").write_text("%s: caught\n%s: unchecked\n" % (caught, unchecked))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (1, "2\n"),
                                                    ("wait-leaf.sh", "verdict-diff"): (3, "")})

    named = [line for line in out.splitlines() if unchecked in line and line.endswith("unchecked")]
    launched = [args[1] for name, args, *_ in fake.calls if name == "detach-leaf.sh"]
    assert (len(named), launched, code) == (1, ["verdict-diff"], 3), (out, err)


def test_6661_a_retire_pins_step_with_no_caller_break_to_run_is_ticked_and_adds_no_step(diff, monkeypatch):
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("CALLER_BREAK: app.py | none\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})

    code, out, err, fake = diff(step=step)

    assert code == 0, out + err
    assert not (diff.wt / ".tdd" / "caller-breaks.out").exists()
    assert "step-tick.sh" in fake.names()
    assert (diff.wt / ".tdd" / "issue-12.md").read_text() == LEDGER % step
    assert [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)] == []


@pytest.mark.parametrize("answered", [
    "CALLER_BREAK: app.py | strip(a) | strip(z): no-answer\n",
    "break-check.sh: the command is red with no break applied\n",
], ids=["a-row-answered-no-answer", "no-row-answered-command-red-unbroken"])
def test_6574_a_caller_break_row_with_no_answer_stops_the_step_with_exit_2_and_no_verdict_diff(
        diff, monkeypatch, answered):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | strip(a) | strip(z)\nSUITE: make unit 1 passed\n")
    (diff.wt / ".tdd" / "caller-breaks.out").write_text(answered)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (1, "2\n")})

    launched = [args[1] for name, args, *_ in fake.calls if name == "detach-leaf.sh"]
    rejected = (diff.wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, "step-tick.sh" in fake.names(), rejected) == (2, [], False, False), (out, err)


def test_6661_one_unpinned_and_one_no_answer_caller_break_row_stop_the_step_with_exit_2_and_add_no_step(
        diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    ledger = "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step
    (diff.wt / ".tdd" / "issue-12.md").write_text(ledger)
    (diff.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    unpinned, unanswered = "CALLER_BREAK: app.py | strip(a) | strip(z)", "CALLER_BREAK: app.py | strip(b) | strip(z)"
    (diff.wt / ".tdd" / "develop-diff.out").write_text("%s\n%s\nSUITE: make unit 1 passed\n" % (unpinned, unanswered))
    (diff.wt / ".tdd" / "caller-breaks.out").write_text("%s: unpinned\n%s: no-answer\n" % (unpinned, unanswered))
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (1, "2\n")})

    after = (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert (code, fake.launched(), after) == (2, [], ledger), (out, err)


def test_6574_a_kept_pin_or_caller_break_marker_counts_only_at_the_start_of_a_report_line(diff, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (diff.wt / "app.py").write_text("one = strip(a)\n")
    (diff.wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | strip(a) | strip(z)\n"
        "I dropped CALLER_BREAK: app.py | one | two\n"
        "SUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})

    code, out, err, fake = diff(step=step, answers={("git", "rev-list"): (0, STEP_BASE + "\n"),
                                                    ("detach-command.sh", "wait"): (3, "")})

    breaks = diff.wt / fake.call("detach-command.sh", "start")[1][3]
    rows = [json.loads(line) for line in breaks.read_text().splitlines()]
    assert (code, [(row["file"], row["old"], row["new"]) for row in rows]) == (
        3, [("app.py", "strip(a)", "strip(z)")]), (out, err)
