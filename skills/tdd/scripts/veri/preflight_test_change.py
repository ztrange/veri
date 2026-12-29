"""preflight's judgement of the locked test cases a rebase changed: the test-change verdict and what it settles."""
import os
import re
from dataclasses import dataclass, replace
from functools import partial

import fused
import pinned_scripts
import run_dir
import run_pins
import run_records
import tunables
from frozen_record import body_record
from fused_step import plan_commit_commands
from ledger import flat, handed_out, ledger_steps, read_ledger
from preflight_support import Stop, call, checked, save_pending, script
from tests_frozen_check_earlier import put_back_keys
from tests_frozen_rerecord import earlier_records

SET_UP_STEP = 3
REBASED_FROM = "-rebased-from"
CASE_SEPARATOR = "::"


@dataclass(frozen=True)
class RefusedRerecord:
    """A rerecord-rebased run <n>'s worktree refused: its label, its exit code and the cases it named."""
    n: str
    wt: str
    what: str
    code: int
    cases: list


def ledger_path(n):
    """The run's ledger, relative to its worktree."""
    return os.path.relpath(run_dir.ledger(".", n))


def settle_test_change(refused):
    """Acts on the launched verdict: a PASS re-records the cases and posts the comment, a REJECT adds the put-back step
    and judges the cases it does not name again, any other stops as <refused>."""
    verdict = await_test_change(refused)
    if verdict == 1:
        def judge(unnamed):
            again = replace(refused, cases=unnamed)
            launch_test_change(again)
            settle_test_change(again)
        follow_reject(refused.n, refused.wt, refused.cases, SET_UP_STEP, Stop, checked, judge)
        return
    if verdict != 0:
        raise Stop(SET_UP_STEP, refused.what, refused.code)
    n, wt, cases = refused.n, refused.wt, refused.cases
    fused.approve_test_change(SET_UP_STEP, wt, n, cases, checked)
    os.remove(run_dir.issue_file(wt, n, REBASED_FROM))


def named_cases(reason, cases):
    """<cases> the REJECT's <reason> names, every one when it names none."""
    return [case for case in cases if re.search(re.escape(case) + r"(?!\w)", reason)] or cases


def follow_reject(n, wt, cases, where, stop, run, judge):
    """What follows a REJECT over <cases>: the put-back step for those it names, committed through <run>, then <judge>
    on the rest; a second REJECT of a case, or a failing call, raises <stop> at <where>."""
    named = named_cases(fused.test_change_reason(wt), cases)
    try:
        bail_if_put_back_before(RefusedRerecord(n, wt, "", 1, named))
        add_puts_back(n, wt, named, partial(run, where))
    except Stop as stopped:
        raise stop(where, stopped.what, stopped.code) from stopped
    unnamed = [case for case in cases if case not in named]
    if unnamed:
        judge(unnamed)


def add_puts_back(n, wt, cases, run):
    """Adds the put-back step for what the REJECT names, and commits it, each git call made through <run>."""
    path = insert_puts_back(n, wt, cases)
    for command in plan_commit_commands(path, "plan: put-back step for a rejected test change"):
        run(*command, cwd=wt)


def insert_puts_back(n, wt, cases):
    """Adds, before the next unchecked step, else after the last one, the step putting back what the REJECT names;
    the ledger's path."""
    path = ledger_path(n)
    reason = flat(fused.test_change_reason(wt))
    steps = ledger_steps(read_ledger(os.path.join(wt, path)))
    where, anchor = next((("before", step.text) for step in steps if handed_out(step)), ("after", steps[-1].text))
    texts = ["put back in %s the check the verifier's reason names: %s ⟦puts-back: %s⟧ ⟦diff-checked⟧"
             % (case, reason, case) for case in cases]
    locking = {name + CASE_SEPARATOR + case: step for name, case, step in locked_cases(wt, path)}
    first = next((step.criterion for step in steps if step.criterion), "1")
    batches = [([], texts)] if any(step.text == anchor and step.criterion for step in steps) else [
        (["--criterion", ledger_steps("- [x] " + locking[case])[0].criterion or first], [text])
        for case, text in zip(cases, texts, strict=True)]
    for tag, batch in batches:
        checked(SET_UP_STEP, script("add-ledger-step.sh"), *tag, path, where, anchor, *batch, cwd=wt)
    return path


def await_test_change(refused):
    """The launched verdict's exit code; a wait that runs out is recorded for a second call."""
    n, wt = refused.n, refused.wt
    verdict = call(script("wait-leaf.sh"), fused.TEST_CHANGE_LEAF, cwd=wt)[0]
    if verdict == 3:
        save_pending(wt, n, fused.TEST_CHANGE_LEAF, refused.what, refused.code, refused.cases)
        raise fused.Waiting(fused.TEST_CHANGE_LEAF)
    if verdict == 2:
        fused.stop_on_no_test_change_verdict(SET_UP_STEP, wt, n, call, Stop, call)
    return verdict


def bail_if_put_back_before(refused):
    """Bails revise-exhausted when a ledger step's ⟦puts-back: …⟧ mark names a case of <refused>, which holds none an
    unticked step names."""
    steps = ledger_steps(read_ledger(os.path.join(refused.wt, ledger_path(refused.n))))
    put_back = set(map(CASE_SEPARATOR.join, put_back_keys("- [ ] " + step.text for step in steps)))
    again = [case for case in refused.cases if case in put_back]
    if again:
        with open(run_dir.run_file(refused.wt, fused.TEST_CHANGE_REASON), "a") as note:
            note.write("rejected again after its put-back step: %s\n" % ", ".join(again))
        fused.bail_test_change(refused.wt, refused.n, "revise-exhausted", call)
        raise Stop(SET_UP_STEP, "bailed revise-exhausted", 1)


def refused_cases(wt, ledger, refused):
    """`<file>::<case>` of each `<case> (<owning step>)` line of <refused>, from that step's frozen record."""
    owned = {"%s (%s)" % (case, step): name + CASE_SEPARATOR + case for name, case, step in locked_cases(wt, ledger)}
    return list(filter(None, map(owned.get, refused.splitlines())))


def without_put_back(wt, ledger, cases):
    """<cases> less those an unticked step's ⟦puts-back: …⟧ mark names."""
    put_back = set(map(CASE_SEPARATOR.join, put_back_keys(read_ledger(os.path.join(wt, ledger)).splitlines())))
    return [case for case in cases if case not in put_back]


def locked_cases(wt, ledger):
    """(file, case, locking step) of each case frozen by a done step of <wt>'s ledger."""
    os.chdir(wt)
    with open(ledger, encoding="utf-8") as f:
        steps = f.read().splitlines()
    return [(name, case, step)
            for step, _, records in earlier_records(steps, "")
            for name, case, _ in filter(None, map(body_record, records))]


def launch_test_change(refused):
    n, wt = refused.n, refused.wt
    base = recorded_base(n, wt, run_dir.main_tree_from_files(wt))
    if not os.path.exists(run_dir.issue_file(wt, n, fused.SPEC_SUFFIX)):
        fused.checked(SET_UP_STEP, script("capture-spec.sh"), n, cwd=wt,
                      out=run_dir.issue_file("", n, fused.SPEC_SUFFIX))
    pinned_scripts.hand_to_leaf_user(wt)
    fused.start_test_change(SET_UP_STEP, wt, n, base, refused.cases, tunables.with_values(VERI_ISSUE=n))


def recorded_base(n, wt, main):
    """The branch base a fresh launch recorded under <main>, else, with no local record, the copy origin's
    refs/veri/runs/<n> carries, written back to the record; a base missing, unreadable, not a hex commit name or not an
    ancestor of HEAD in <wt> (a git that cannot tell included) stops step 3 with exit 2 naming the record."""
    path = run_dir.issue_file(main, n, run_pins.BRANCH_BASE)
    carried = False
    try:
        base = run_pins.branch_base(n, main)
    except FileNotFoundError:
        base, carried = (run_records.read(n, os.path.basename(path), wt) or "").strip(), True
    except OSError:
        base = None
    if (base is None or not re.fullmatch(r"[0-9a-f]{7,40}", base)
            or call("git", "merge-base", "--is-ancestor", base, "HEAD", cwd=wt)[0] != 0):
        raise Stop(SET_UP_STEP, "branch-base record " + path, 2)
    if carried:
        run_pins.write_branch_base(main, n, base)
    return base
