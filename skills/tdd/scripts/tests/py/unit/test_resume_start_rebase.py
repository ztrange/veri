"""resume-start.sh: a carried resume-rebase conflict launches the rebase leaf and resolves or bails."""
import os

import pytest
from resume_start_unit_support import LEDGER, ONTO, PRE, SPEC, Rebase, _carry, _note, make_resume


@pytest.fixture
def resume(monkeypatch, run_cli, tmp_path):
    return make_resume(monkeypatch, run_cli, tmp_path)


def test_5336_a_carried_resume_rebase_conflict_launches_develop_rebase_before_verify_plan(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(), verify_plan="owed")

    prompts = [c[1] for c in fake.calls if c[0] == "build-develop-prompt.sh"]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "verdict-plan"]
    assert os.path.basename(fake.call("detach-leaf.sh")[1][0]) == "supervise.sh"
    assert [(p[0], p[1], p[-3], p[-2], p[-1].split()) for p in prompts] == [
        ("rebase", ".tdd/issue-12-spec.md", ONTO, PRE, ["a/one.py", "b/two.md"])]


def test_5336_a_carried_resume_rebase_conflict_launches_develop_rebase_before_stopping_on_a_pending_refactor(resume):
    _carry(resume)
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER.replace("⟦criterion 1⟧", "⟦criterion 1⟧ ⟂ refactor pending"))

    code, out, err, fake = resume(fake=Rebase({("next-pending-refactor.sh", None): (0, "one ⟦criterion 1⟧\n")}))

    assert (fake.launched(), code, out.splitlines()[-1].split()[:3]) == (
        ["develop-rebase", "verdict-rebase"], 1, ["stopped", "at", "2"])


def test_5336_a_carried_resume_rebase_conflict_launches_develop_rebase_before_stopping_on_an_unserved_criterion(
        resume):
    _carry(resume)
    (resume.wt / ".tdd" / "issue-12-spec.md").write_text(SPEC + "- [ ] third\n")

    code, out, err, fake = resume(fake=Rebase())

    assert (fake.launched()[:1], code, out.splitlines()[-1]) == (
        ["develop-rebase"], 1, "stopped at 3 criterion 3 no ledger step serves")


def test_5336_a_resolved_rebase_re_records_the_branch_base_onto_the_default_branch_then_launches_verify_rebase(
        resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase())

    seq = [(c[0], c[1][:2]) for c in fake.calls if c[0] in ("rebase-onto-default.sh", "detach-leaf.sh")]
    assert seq[:3] == [("detach-leaf.sh", (fake.call("detach-leaf.sh")[1][0], "develop-rebase")),
                       ("rebase-onto-default.sh", ("--resolved", ONTO)),
                       ("detach-leaf.sh", (fake.call("detach-leaf.sh")[1][0], "verdict-rebase"))]


def test_5455_a_develop_rebase_report_with_a_note_after_the_verdict_still_resolves_the_rebase(resume):
    _carry(resume)
    note = "REBASE: RESOLVED \u2014 skills/tdd/GRADED conflicted; kept both rows, make unit green\n"
    code, out, err, fake = resume(fake=Rebase({("extract-result.sh", None): (0, note)}))

    assert ("rebase-onto-default.sh", ("--resolved", ONTO)) in [(c[0], c[1][:2]) for c in fake.calls]
    assert fake.bails() == [] and fake.launched()[:2] == ["develop-rebase", "verdict-rebase"]


@pytest.mark.parametrize("verdict", [
    "REBASE: UNRESOLVED — a/one.py still conflicts\n",
    "REBASE: RESOLVEDX\n",
    "REBASE: FAILED — could not get RESOLVED\n",
    "REBASE: RESOLVED kept both rows\n",
    "REBASE: RESOLVED  — x\n"])
def test_5455_a_verdict_word_that_only_contains_resolved_resets_and_bails_rebase_unresolved(resume, verdict):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("extract-result.sh", None): (0, verdict)}))

    assert ("git", ("reset", "--hard", PRE)) in [(c[0], c[1]) for c in fake.calls]
    assert (fake.bails(), fake.launched(), code) == ([("12", "rebase-unresolved", "rebase")], ["develop-rebase"], 1)


def test_5336_verify_rebase_is_launched_blind_through_supervise_before_the_next_unchecked_step_is_picked(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase())

    names = fake.names()
    verify = next(c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-rebase")
    assert os.path.basename(verify[0]) == "supervise.sh"
    assert [os.path.basename(verify[2])] + list(verify[3:]) == [
        "run-verdict.sh", "--branch-base", ONTO, "--step", "two ⟦criterion 2⟧", "rebase", ".tdd/issue-12-spec.md",
        ONTO, PRE]
    assert names.index("detach-leaf.sh") < names.index("next-unchecked.sh")
    assert code == 0


def test_5945_verify_rebase_carries_the_last_done_step_while_the_rebase_prompts_keep_the_current_one(resume):
    _carry(resume)
    fake = Rebase({("ledger-steps.sh", "last-done"): (0, "one ⟦criterion 1⟧\n"),
                   ("ledger-steps.sh", "current-or-last-done"): (0, "two ⟦criterion 2⟧\n")})
    code, out, err, fake = resume(fake=fake)

    verify = next(c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-rebase")
    prompt = fake.call("build-develop-prompt.sh", "rebase")[1]
    assert (verify[verify.index("--step") + 1], "two ⟦criterion 2⟧" in prompt, code) == (
        "one ⟦criterion 1⟧", True, 0)


def test_5945_verify_rebase_carries_no_step_when_no_step_is_done_while_the_rebase_prompts_keep_the_current_one(resume):
    _carry(resume)
    fake = Rebase({("ledger-steps.sh", "last-done"): (3, ""),
                   ("ledger-steps.sh", "current-or-last-done"): (0, "two ⟦criterion 2⟧\n")})
    code, out, err, fake = resume(fake=fake)

    verify = next(c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-rebase")
    prompt = fake.call("build-develop-prompt.sh", "rebase")[1]
    assert ("--step" in verify, "two ⟦criterion 2⟧" in prompt, code) == (False, True, 0)


def test_5945_the_revise_rebase_prompt_build_after_a_verify_rebase_reject_carries_veri_issue(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1, 0]}))

    env = fake.call("build-develop-prompt.sh", "revise")[3]
    assert str((env or {}).get("VERI_ISSUE")) == "12"
    assert "revise-rebase" in fake.launched()


@pytest.mark.parametrize("answers, waits", [
    ({("extract-result.sh", None): (0, "REBASE: FAILED\n")}, {}),
    ({}, {"develop-rebase": [1]}),
    ({}, {"develop-rebase": [2]}),
    ({("extract-result.sh", None): (0, "SUMMARY: done\n")}, {})])
def test_5336_a_develop_rebase_that_does_not_resolve_resets_and_bails_rebase_unresolved_naming_every_file(
        resume, answers, waits):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(answers, waits))

    assert ("git", ("reset", "--hard", PRE)) in [(c[0], c[1]) for c in fake.calls]
    assert ("rebase-onto-default.sh", "--resolved") not in [(c[0], c[1][:1][0] if c[1] else None) for c in fake.calls]
    assert (fake.bails(), fake.launched(), code) == ([("12", "rebase-unresolved", "rebase")], ["develop-rebase"], 1)
    assert "a/one.py" in _note(resume) and "b/two.md" in _note(resume)
    assert "next-unchecked.sh" not in fake.names()


@pytest.mark.parametrize("failing", [("git", "rev-parse"), ("ledger-steps.sh", "current-or-last-done"),
                                     ("build-develop-prompt.sh", "rebase")])
def test_5336_a_rebase_input_that_cannot_be_read_stops_exit_2_launching_no_rebase_leaf(resume, failing):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({failing: (2, "")}))

    assert (code, fake.launched(), fake.bails()) == (2, [], [])
    assert out.splitlines()[-1].startswith("stopped at 4 ")


def test_5945_a_last_done_call_that_exits_other_than_0_or_3_stops_exit_2_launching_no_rebase_leaf(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("ledger-steps.sh", "last-done"): (2, "")}))

    assert (code, fake.launched(), fake.bails()) == (2, [], [])
    assert out.splitlines()[-1].startswith("stopped at 4 ")
