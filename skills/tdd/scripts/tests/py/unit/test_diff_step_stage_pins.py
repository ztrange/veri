"""Characterization pins: the last line and exit code of each veri/diff_step.py call that stops at `verify` (#6794)."""
import importlib

import pytest

from diff_step_support import (
    BRANCH_BASE,
    LEDGER,
    STEP,
    STEP_BASE,
    Fake,
    make_diff,
)


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    return make_diff(monkeypatch, run_cli, tmp_path)


REPAIR = "fix what verify-branch rejected: the file is too big ⟦diff-checked⟧ ⟦branch-repair⟧"
OWED = ("apply the refactoring the structural pass left: Duplicated Code: the sum is written twice; behaviour stays "
        "unchanged ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦criterion 2⟧")
CANDIDATE = "Duplicated Code: the sum is written twice"
UNIT = "skills/tdd/PLAN.md"
OWES = {("prose-owed.sh", None): (1, UNIT + "\n"), ("git", "diff"): (0, UNIT + "\n")}


def _second(diff, step=STEP, **kw):
    """The call after the one that launched develop-diff and left it waiting."""
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    return diff(step=step, **kw)


def _ended(result):
    code, out, err, _ = result
    return code, out.splitlines()[-1] if out else err


def _extra_code_step(*behaviours):
    return importlib.import_module("veri.extra_code").step(list(behaviours))


@pytest.mark.parametrize("exit_code", [1, 2])
def test_6794_a_failed_verdict_diff_wait_stops_at_verify_with_its_exit_code(diff, exit_code):
    _second(diff, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    result = diff(answers={("wait-leaf.sh", "verdict-diff"): (exit_code, "")})

    assert _ended(result) == (exit_code, "stopped at verify wait-leaf.sh verdict-diff exit %d" % exit_code)


class SecondReportUnread(Fake):
    """extract-result.sh answers the NEEDS_VALUE read, then exits 1 on the read of the judgement lines."""

    def __call__(self, name, *args, **kw):
        answered = super().__call__(name, *args, **kw)
        if self.names().count("extract-result.sh") > 1 and self.names()[-1] == "extract-result.sh":
            return 1, "", ""
        return answered


def test_6794_an_unread_judgement_report_stops_at_verify(diff):
    result = _second(diff, step=_extra_code_step("a cam lifts"), fake=SecondReportUnread())

    assert _ended(result) == (1, "stopped at verify extract-result.sh < .tdd/develop-diff.out exit 1")


def test_6794_an_unjudged_behaviour_is_rejected_at_verify(diff):
    result = _second(diff, step=_extra_code_step("a cam lifts"))

    assert _ended(result) == (
        1, "stopped at verify not exactly one NEEDED: or NOT_NEEDED: line with a reason for: a cam lifts")


def test_6794_a_stop_request_ahead_of_the_verdict_diff_launch_stops_at_verify(diff):
    result = _second(diff, answers={("stop-requested.sh", None): (0, "now\n")})

    assert _ended(result) == (1, "stopped at verify stop-requested.sh exit 0 now")


def test_6794_a_refused_verdict_diff_launch_stops_at_verify(diff):
    scripts = importlib.import_module("veri.fused").SCRIPTS

    result = _second(diff, answers={("detach-leaf.sh", None): (2, "")})

    assert _ended(result) == (2, (
        "stopped at verify detach-leaf.sh %s/supervise.sh verdict-diff %s/run-verdict.sh --step %s --fast-cmd make unit "
        "--branch-base %s diff .tdd/issue-12-spec.md %s > .tdd/verify-diff.reason 2> .tdd/verify-diff.err exit 2"
        % (scripts, scripts, STEP, BRANCH_BASE, STEP_BASE)))


def test_6794_a_failed_mark_of_the_switched_off_verdict_stops_at_verify(diff):
    diff(skip="diff", answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    result = diff(skip="diff", answers={("event.sh", None): (1, "")})

    assert _ended(result) == (1, "stopped at verify event.sh verify-diff-skipped reason=switched-off exit 1")


def test_6794_a_failed_naming_of_the_owed_candidate_stops_at_verify(diff):
    (diff.wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)

    result = _second(diff, step=OWED, answers={("git", "diff"): (0, "app.py\n"),
                                               ("refactor-owed.sh", "step"): (2, "")})

    assert _ended(result) == (2, "stopped at verify refactor-owed.sh step %s exit 2" % CANDIDATE)


def test_6794_refused_regrade_steps_stop_at_verify(diff):
    (diff.wt / ".tdd" / "issue-12.md").write_text(
        LEDGER % REPAIR + "- [ ] three, tagged twice ⟦criterion 1⟧ ⟦criterion 2⟧\n")

    result = _second(diff, step=REPAIR, answers=OWES)

    assert _ended(result) == (2, "stopped at verify add-ledger-step.sh refused the regrade steps")


@pytest.mark.parametrize("command, shown", [
    ("add", "git add --"),
    ("commit", "git commit -q -m plan: regrade the prose the repair left owing --"),
])
def test_6794_a_failed_git_call_of_the_regrade_commit_stops_at_verify(diff, command, shown):
    result = _second(diff, step=REPAIR, answers={**OWES, ("git", command): (1, "")})

    records = "%s/issue-12.md %s/issue-12-added.md" % (diff.wt / ".tdd", diff.wt / ".tdd")
    assert _ended(result) == (1, "stopped at verify %s %s exit 1" % (shown, records))
