"""resume-start.sh: the verify-rebase verdict after a carried rebase, its waits, rejects and lost records."""
import os

import pytest
from resume_start_unit_support import BRANCH_BASE, ONTO, PRE, Rebase, _carry, _note, make_resume


@pytest.fixture
def resume(monkeypatch, run_cli, tmp_path):
    return make_resume(monkeypatch, run_cli, tmp_path)


class Recorded(Rebase):
    """A Rebase whose `rebase-onto-default.sh --resolved <base>` prints the branch base it replaces and records <base>."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) == "rebase-onto-default.sh" and args[:1] == ("--resolved",):
            self.calls.append(("rebase-onto-default.sh", args, cwd, env, kw))
            record = os.path.join(cwd, ".tdd", "issue-12-branch-base")
            with open(record) as f:
                replaced = f.read()
            with open(record, "w") as f:
                f.write(args[1] + "\n")
            return 0, replaced, ""
        return super().__call__(name, *args, cwd=cwd, env=env, **kw)


def test_5598_a_carried_rebase_that_lost_its_wait_record_and_ends_with_no_verdict_restores_the_base_before_the_conflict(
        resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Recorded(waits={"verdict-rebase": [1], "revise-rebase": [3]}))
    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-rebase")
    os.remove(resume.wt / ".tdd" / "issue-12-resume-rebase-wait")

    code, out, err, fake = resume(fake=Recorded(waits={"verdict-rebase": [2]}))

    assert ("git", ("reset", "--hard", PRE)) in [(c[0], c[1]) for c in fake.calls]
    assert (fake.bails(), code) == ([("12", "no-verdict", "rebase")], 2)
    assert (resume.wt / ".tdd" / "issue-12-branch-base").read_text().strip() == BRANCH_BASE


def test_5598_a_restoring_resolved_call_that_exits_2_bails_no_verdict_with_a_note_naming_the_record_base_and_call(
        resume):
    class Refusing(Recorded):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            if os.path.basename(name) == "rebase-onto-default.sh" and args == ("--resolved", BRANCH_BASE):
                self.calls.append(("rebase-onto-default.sh", args, cwd, env, kw))
                return 2, "", ""
            return super().__call__(name, *args, cwd=cwd, env=env, **kw)

    _carry(resume)
    code, out, err, fake = resume(fake=Refusing(waits={"verdict-rebase": [1], "revise-rebase": [1]}))

    assert (fake.bails(), code) == ([("12", "no-verdict", "rebase")], 2)
    note = _note(resume)
    assert ".tdd/issue-12-branch-base" in note and BRANCH_BASE in note and "rebase-onto-default.sh" in note


def test_5336_a_resolved_re_record_that_exits_2_bails_no_verdict_with_no_verify_rebase_and_no_next_step(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("rebase-onto-default.sh", "--resolved"): (2, "")}))

    assert (fake.bails(), fake.launched(), code) == ([("12", "no-verdict", "rebase")], ["develop-rebase"], 2)
    assert "next-unchecked.sh" not in fake.names()


def test_5336_an_exit_3_during_a_rebase_leaf_resumes_that_wait_when_called_again_never_the_verdict_plan_path(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"develop-rebase": [3]}), verify_plan="owed")
    assert (code, out.splitlines()[-1]) == (3, "waiting on develop-rebase")

    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [3]}), verify_plan="owed")
    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-rebase")
    assert [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"] == [("develop-rebase",), ("verdict-rebase",)]
    assert "build-develop-prompt.sh" not in fake.names()

    code, out, err, fake = resume(fake=Rebase(), verify_plan="owed")
    assert [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"] == [("verdict-rebase",), ("verdict-plan",)]
    assert (code, fake.launched()) == (0, ["verdict-plan"])


def test_5336_a_verify_rebase_pass_publishes_re_records_and_marks_the_rebased_tip_once(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase())

    calls = [(c[0], c[1]) for c in fake.calls]
    assert ("push-branch.sh", ("--rebased-from=" + PRE,)) in calls
    assert ("tests-frozen.sh", ("rerecord-rebased", ".tdd/issue-12.md", PRE)) in calls
    assert ("event.sh", ("resume-rebase", "from=" + PRE, "rebased=" + ONTO)) in calls
    assert (code, fake.bails()) == (0, [])

    code, out, err, fake = resume(fake=Rebase())
    assert (code, fake.launched(), "push-branch.sh" in fake.names()) == (0, [], False)


def test_5336_a_verify_rebase_reject_with_budget_left_relaunches_the_rebase_leaf_with_the_reason(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1, 0]}))

    revise = [c[1] for c in fake.calls if c[0] == "build-develop-prompt.sh" and c[1][:1] == ("revise",)]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "revise-rebase", "verdict-rebase"]
    assert [(r[1], r[-1]) for r in revise] == [("rebase", ".tdd/verify-rebase.reason")]
    assert ("git", "reset") not in [(c[0], c[1][:1][0] if c[1] else None) for c in fake.calls]
    assert (code, fake.bails()) == (0, [])


def test_5336_verify_rebase_rejects_past_the_budget_reset_re_record_the_replaced_base_and_bail_unresolved(
        resume, monkeypatch):
    monkeypatch.setenv("REVISE_BUDGET", "1")
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1]}))

    calls = [(c[0], c[1]) for c in fake.calls]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "revise-rebase", "verdict-rebase"]
    assert calls.index(("git", ("reset", "--hard", PRE))) < calls.index(
        ("rebase-onto-default.sh", ("--resolved", BRANCH_BASE)))
    assert (fake.bails(), code, "push-branch.sh" in fake.names()) == ([("12", "rebase-unresolved", "rebase")], 1,
                                                                        False)
    assert "a/one.py" in _note(resume) and "b/two.md" in _note(resume)


def test_5336_a_verify_rebase_with_no_answer_resets_re_records_and_bails_no_verdict(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [2]}))

    calls = [(c[0], c[1]) for c in fake.calls]
    assert ("git", ("reset", "--hard", PRE)) in calls
    assert ("rebase-onto-default.sh", ("--resolved", BRANCH_BASE)) in calls
    assert (fake.bails(), code) == ([("12", "no-verdict", "rebase")], 2)


def test_5336_a_revise_rebase_that_fails_resets_re_records_the_replaced_base_and_bails_unresolved(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1], "revise-rebase": [1]}))

    calls = [(c[0], c[1]) for c in fake.calls]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "revise-rebase"]
    assert ("git", ("reset", "--hard", PRE)) in calls
    assert ("rebase-onto-default.sh", ("--resolved", BRANCH_BASE)) in calls
    assert (fake.bails(), code, "push-branch.sh" in fake.names()) == ([("12", "rebase-unresolved", "rebase")], 1,
                                                                        False)


def test_5336_a_verify_rebase_pass_whose_frozen_tests_need_no_re_record_still_settles_the_rebased_tip(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (3, "")}))

    assert (code, fake.bails()) == (0, [])
    assert (resume.wt / ".tdd" / "issue-12-resume-rebased").read_text().strip() == PRE
