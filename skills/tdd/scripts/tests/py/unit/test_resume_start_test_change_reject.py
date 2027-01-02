"""resume-start.sh: a test-change REJECT after a carried rebase puts the named cases back as a ledger step."""
import importlib
import os

import pytest
from resume_start_unit_support import LEDGER, Rebase, _carry, make_resume


@pytest.fixture
def resume(monkeypatch, run_cli, tmp_path):
    return make_resume(monkeypatch, run_cli, tmp_path)


def test_6484_after_a_reject_of_a_carried_rebase_the_added_step_is_the_one_picked_and_settled(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: tests/t.py::test_a lost its check")

    class Rejected(Rebase):
        """add-ledger-step.sh inserts before its anchor, and next-unchecked.sh picks from the ledger it is fed."""

        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "add-ledger-step.sh":
                path, _, anchor, text = args
                ledger = resume.wt / path
                added = "- [ ] %s ⟦criterion 2⟧\n" % text
                ledger.write_text("".join(added + line if anchor in line else line
                                          for line in ledger.read_text().splitlines(True)))
                (resume.wt / ".tdd" / "issue-12-added.md").write_text(added)
            if os.path.basename(name) == "next-unchecked.sh":
                unchecked = [line[len("- [ ] "):] for line in kw["stdin"].splitlines() if line.startswith("- [ ] ")]
                return 0, unchecked[0] + "\n", ""
            return answer

    code, out, err, fake = resume(fake=Rejected({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                                waits={"verdict-test-change": [1]}))

    picked = [line for line in out.splitlines() if line.startswith("step=")]
    assert (code, ["⟦puts-back: tests/t.py::test_a⟧" in line for line in picked]) == (0, [True])
    assert picked[0] + "\n" in (resume.wt / ".tdd" / "issue-12-resume-start").read_text()


def test_6484_after_a_carried_rebase_a_reject_naming_some_cases_puts_back_those_and_judges_the_rest(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("".join("body: tests/t.py\t%s\t0\n" % c for c in ("test_a", "test_c")))
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)
    reasons = ["REJECT: tests/t.py::test_a lost its check", "PASS: main moved the check"]

    class Judged(Rebase):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-leaf.sh" and args[1] == "verdict-test-change":
                (resume.wt / ".tdd" / "verify-test-change.reason").write_text(reasons.pop(0))
            return super().__call__(name, *args, **kw)

    fake = Judged({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}, waits={"verdict-test-change": [1, 0]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    resume(fake=fake)

    put_back = [arg.split("⟦puts-back: ")[1].split("⟧")[0]
                for c in fake.calls if c[0] == "add-ledger-step.sh" for arg in c[1] if "⟦puts-back: " in arg]
    judged = [c[1][c[1].index("test-change") + 2:] for c in fake.calls
              if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    assert (put_back, judged) == (
        ["tests/t.py::test_a"], [("tests/t.py::test_a", "tests/t.py::test_c"), ("tests/t.py::test_c",)])
    approved_after_reject = [c[1][4:] for c in fake.calls
                             if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert approved_after_reject == [("tests/t.py::test_c",)]


def test_6484_after_a_carried_rebase_a_reject_of_a_case_a_ticked_puts_back_step_names_bails_revise_exhausted(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    case = "tests/t.py::test_a"
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER.replace(
        "- [ ] two", "- [x] put it back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n- [ ] two" % case))
    reason = "the merge dropped the assert on the total"
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\nVERDICT: REJECT\n")
    notes = []

    class ReadsTheBailNote(Rebase):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            if os.path.basename(name) == "bail.sh" and "--note-file" in args:
                with open(os.path.join(cwd, args[args.index("--note-file") + 1])) as note:
                    notes.append(note.read())
            return super().__call__(name, *args, cwd=cwd, env=env, **kw)

    fake = ReadsTheBailNote({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                            waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    added = [c[1] for c in fake.calls if c[0] == "add-ledger-step.sh"]
    assert (code, out.splitlines()[-1], fake.bails(), len(added),
            [(case in note, reason in note) for note in notes]) == (
        1, "stopped at 4 bailed revise-exhausted", [("12", "revise-exhausted", "test-change")], 0, [(True, True)])


def test_6565_a_failing_bail_sh_after_a_second_reject_still_stops_resume_start_bailed_revise_exhausted(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER.replace(
        "- [ ] two",
        "- [x] put it back ⟦puts-back: tests/t.py::test_a⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n- [ ] two"))
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), ("bail.sh", None): (7, "")},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    assert (code, out.splitlines()[-1], fake.bails()) == (
        1, "stopped at 4 bailed revise-exhausted", [("12", "revise-exhausted", "test-change")])


def test_6484_after_a_carried_rebase_a_failing_add_ledger_step_after_a_reject_stops_at_4(resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step),
                   ("add-ledger-step.sh", None): (2, "")}, waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    assert (code, out.splitlines()[-1].startswith("stopped at 4 "), "add-ledger-step.sh" in fake.names()) == (
        2, True, True)


@pytest.mark.parametrize("verb", ["add", "commit"])
def test_6484_after_a_carried_rebase_a_failing_git_add_or_commit_of_the_put_back_step_stops_at_4(
        resume, monkeypatch, verb):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), ("git", verb): (1, "")},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 4 git %s " % verb), "next-unchecked.sh" in fake.names()) == (
        2, True, False)


def test_6484_after_a_carried_rebase_a_reject_leaving_unnamed_a_case_with_a_ticked_puts_back_step_does_not_bail(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("".join("body: tests/t.py\t%s\t0\n" % c for c in ("test_a", "test_c")))
    (resume.wt / ".tdd" / "issue-12.md").write_text(
        LEDGER + "- [x] put it back ⟦puts-back: tests/t.py::test_c⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n")
    reason = resume.wt / ".tdd" / "verify-test-change.reason"
    reason.write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")

    class PassesTheSecondJudgement(Rebase):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "wait-leaf.sh" and args[0] == "verdict-test-change" and answer[0] == 0:
                reason.write_text("VERDICT: PASS\n")
            return answer

    fake = PassesTheSecondJudgement({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\ntest_c (%s)\n"
                                                                              % (step, step))},
                                    waits={"verdict-test-change": [1, 0]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, _, _, _ = resume(fake=fake)

    approved = [arg for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][0] == "rerecord-approved"
                for arg in c[1] if arg.startswith("tests/t.py::")]
    assert (code, fake.bails(), approved) == (0, [], ["tests/t.py::test_c"])
