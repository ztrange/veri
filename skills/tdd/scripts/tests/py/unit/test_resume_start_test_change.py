"""resume-start.sh: a carried rebase whose re-record names cases launches verdict-test-change and settles a PASS."""
import importlib
import os

import pytest
from resume_start_unit_support import BRANCH_BASE, LEDGER, PR_URL, PRE, Rebase, _carry, make_resume


@pytest.fixture
def resume(monkeypatch, run_cli, tmp_path):
    return make_resume(monkeypatch, run_cli, tmp_path)


def test_6484_a_carried_rebase_whose_re_record_exits_1_launches_verdict_test_change_over_the_named_cases(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text(
        "".join("body: tests/t.py\t%s\t0\n" % case for case in ("test_a", "test_b", "test_c")))
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    launches = [c[1][c[1].index("test-change"):] for c in fake.calls
                if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    assert launches == [("test-change", ".tdd/issue-12-spec.md", "tests/t.py::test_a", "tests/t.py::test_c")]


def test_6484_the_test_change_verdict_leaf_resume_start_launches_is_handed_the_runs_issue_number(resume, monkeypatch):
    _carry(resume)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [3]}))

    handed = [(env or {}).get("VERI_ISSUE") for script, args, _, env, _ in fake.calls
              if script == "detach-leaf.sh" and args[1:2] == ("verdict-test-change",)]
    assert handed == ["12"]


def test_6484_the_test_change_verdict_resume_start_launches_is_given_the_runs_recorded_branch_base(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [3]}))

    bases = [c[1][c[1].index("--branch-base") + 1] for c in fake.calls
             if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    assert bases == [BRANCH_BASE]


def test_6484_a_carried_rebase_whose_re_record_exits_1_naming_no_recorded_case_stops_launching_no_test_change(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    refused = "test_ghost (%s)\n" % step

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    assert (code, out.splitlines()[-1].split()[:3], fake.launched()) == (
        1, ["stopped", "at", "4"], ["develop-rebase", "verdict-rebase"])


@pytest.mark.parametrize("rerecorded", [2, 4])
def test_6484_a_carried_rebase_whose_re_record_exits_other_than_0_1_or_3_stops_launching_no_test_change(
        resume, rerecorded):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    refused = "test_a (%s)\n" % step

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (rerecorded, refused)}))

    assert (fake.launched(), code, out.splitlines()[-1].split()[:3]) == (
        ["develop-rebase", "verdict-rebase"], rerecorded, ["stopped", "at", "4"])


def test_6484_a_carried_rebase_whose_re_record_exits_1_adds_the_pre_rebase_sha_to_rebased_from_before_the_launch(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    earlier = "d" * 40
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text(earlier + "\n")
    held_at_launch = []

    class Spy(Rebase):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-leaf.sh" and args[1] == "verdict-test-change":
                held_at_launch.append(record.read_text().split())
            return super().__call__(name, *args, **kw)

    resume(fake=Spy({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    assert held_at_launch == [[earlier, PRE]]


def test_6484_on_a_test_change_pass_after_a_carried_rebase_the_named_cases_are_re_recorded_with_the_reason(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text(
        "".join("body: tests/t.py\t%s\t0\n" % case for case in ("test_a", "test_b", "test_c")))
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)
    reason = "PASS: main moved the check, and test_b still makes it"

    class Judged(Rebase):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-leaf.sh" and args[1] == "verdict-test-change":
                (resume.wt / ".tdd" / "verify-test-change.reason").write_text(reason)
            return super().__call__(name, *args, **kw)

    code, out, err, fake = resume(fake=Judged({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert approvals == [("rerecord-approved", ".tdd/issue-12.md", "--approval", reason,
                          "tests/t.py::test_a", "tests/t.py::test_c")]


def test_6484_on_a_test_change_pass_after_a_carried_rebase_the_comment_follows_the_re_record_with_the_judged_ids(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text(
        "".join("body: tests/t.py\t%s\t0\n" % case for case in ("test_a", "test_b", "test_c")))
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    acted = [(c[0], c[1][:2]) if c[0] == "tests-frozen.sh" else (c[0], c[1])
             for c in fake.calls
             if (c[0], c[1][:1]) == ("tests-frozen.sh", ("rerecord-approved",))
             or (c[0], c[1][1:2]) == ("comment.sh", ("test-change",))]
    assert acted == [("tests-frozen.sh", ("rerecord-approved", ".tdd/issue-12.md")),
                     ("comment.sh", ("12", "test-change", "tests/t.py::test_a", "tests/t.py::test_c"))]


def test_6484_on_a_test_change_pass_after_a_carried_rebase_the_same_call_settles_the_next_step_and_the_pr(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    settled = "step=two ⟦criterion 2⟧\npr_url=%s\nverify_plan=skip\n" % PR_URL
    assert (code, out.endswith(settled)) == (0, True)
    assert (resume.wt / ".tdd" / "issue-12-resume-start").read_text() == settled


def test_6484_once_every_case_of_a_carried_rebase_is_settled_rebased_from_is_removed(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    assert (code, (resume.wt / ".tdd" / "issue-12-rebased-from").exists()) == (0, False)


@pytest.mark.parametrize("verdict", [1, 2])
def test_6484_on_a_test_change_verdict_other_than_0_after_a_carried_rebase_nothing_is_re_recorded(resume, verdict):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: test_a lost its check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [verdict]}))

    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert (fake.launched()[-1], approvals) == ("verdict-test-change", [])


@pytest.mark.parametrize("verdict", [1, 2])
def test_6484_on_a_test_change_verdict_other_than_0_after_a_carried_rebase_no_test_change_comment_is_posted(
        resume, verdict):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: test_a lost its check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [verdict]}))

    comments = [c[1] for c in fake.calls if c[0] == "comment.sh" and c[1][1:2] == ("test-change",)]
    assert (fake.launched()[-1], comments) == ("verdict-test-change", [])


@pytest.mark.parametrize("put_back, judged, added", [
    (("test_a",), [("tests/t.py::test_c",)], ["tests/t.py::test_c"]),
    (("test_a", "test_c"), [], []),
], ids=["one-left", "none-left"])
def test_6484_after_a_carried_rebase_a_case_an_unticked_puts_back_step_names_is_left_out_of_the_judgement(
        resume, monkeypatch, put_back, judged, added):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("".join("body: tests/t.py\t%s\t0\n" % c for c in ("test_a", "test_c")))
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: a check was lost")
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER + "".join(
        "- [ ] put it back ⟦puts-back: tests/t.py::%s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n" % c for c in put_back))
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\ntest_c (%s)\n" % (step, step))},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    launches = [c[1][c[1].index("test-change") + 2:] for c in fake.calls
                if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    steps = [arg.split("⟦puts-back: ")[1].split("⟧")[0]
             for c in fake.calls if c[0] == "add-ledger-step.sh" for arg in c[1] if "⟦puts-back: " in arg]
    assert (launches, steps) == (judged, added)
    assert ("tests-frozen.sh", ("rerecord-rebased", ".tdd/issue-12.md", PRE)) in [(c[0], c[1]) for c in fake.calls]
    settled = "step=two ⟦criterion 2⟧\npr_url=%s\nverify_plan=skip\n" % PR_URL
    assert (code, out.endswith(settled)) == (0, True)


def test_6484_after_a_carried_rebase_cases_all_named_by_unticked_puts_back_steps_still_add_the_pre_rebase_sha(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12.md").write_text(
        LEDGER + "- [ ] put it back ⟦puts-back: tests/t.py::test_a⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n")
    earlier = "d" * 40
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text(earlier + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    assert (code, "verdict-test-change" in fake.launched(), record.read_text().split()) == (0, False, [earlier, PRE])
