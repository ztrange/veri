"""preflight.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys
from dataclasses import dataclass, replace
from functools import partial

import conductor_launch
import event
import fused
import git
import github_outage
import leaf_launch_env
import pinned_scripts
import preflight_support
import run_dir
import run_pins
import run_records
import stack_branch
import tunables
from frozen_record import body_record
from fused_step import plan_commit_commands
from ledger import flat, handed_out, ledger_steps, read_ledger
from preflight_baseline import Launch, Settled, baseline_suite, finish
from preflight_readiness import check_environment, check_readiness
from preflight_support import (
    CARRIED,
    Stop,
    call,
    checked,
    issue_body,
    label,
    load_pending,
    save_pending,
    script,
    stopped,
)
from tests_frozen_check_earlier import put_back_keys
from tests_frozen_rerecord import earlier_records

USAGE = "usage: preflight.sh <n> <slug>"
SET_UP_STEP = 3
WORKTREE_SETUP = "worktree-setup.sh"
REBASED_FROM = "-rebased-from"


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


def handed_back(n, wt, ledger):
    """PREFLIGHT.md step 3's block for a worktree issue-worktree.sh handed back: discard a killed leaf's leftovers,
    rebase onto the default branch and, when that moved the branch, mark it, re-record the frozen tests (RP4) and run
    worktree-setup.sh again."""
    stray = checked(SET_UP_STEP, script("resume-clean.sh"), cwd=wt)
    CARRIED["stray"] = [line[3:] for line in stray.splitlines() if line.strip()]
    if os.path.exists(run_dir.run_file(wt, "restart-pending")):
        return
    code, out, _ = call(script("rebase-onto-default.sh"), "--graded-only", cwd=wt)
    if code not in (0, 1, 3):
        raise Stop(SET_UP_STEP, "rebase-onto-default.sh", code)
    if code == 1:
        CARRIED["conflict"] = [line.strip() for line in out.splitlines() if line.strip()]
        CARRIED["pre_rebase_sha"] = checked(SET_UP_STEP, "git", "rev-parse", "HEAD", cwd=wt).strip()
    if code != 0:
        return
    pre = out.split("\n", 1)[0].strip()
    CARRIED["rebased_from"] = pre
    lease = run_dir.run_file(wt, run_dir.REBASE_LEASE)
    if pre and not os.path.exists(lease):
        with open(lease, "w") as f:
            f.write(pre)
    head = checked(SET_UP_STEP, "git", "rev-parse", "HEAD", cwd=wt).strip()
    checked(SET_UP_STEP, script("event.sh"), "resume-rebase", "from=" + pre, "rebased=" + head, cwd=wt,
            env=tunables.with_values(VERI_ISSUE=n, VERI_ACTOR="conductor"))
    rerecord_or_judge(n, wt, ledger, pre)
    checked(SET_UP_STEP, script(WORKTREE_SETUP), n, cwd=wt, ok=(0, 3))


def rerecord_or_judge(n, wt, ledger, pre):
    """Re-records the frozen tests the rebase from <pre> moved; the cases refused go to the test-change verdict."""
    rerecord = (script("tests-frozen.sh"), "rerecord-rebased", ledger, pre)
    code, out, _ = call(*rerecord, cwd=wt)
    if code not in (0, 3):
        cases = refused_cases(wt, ledger, out)
        if not cases:
            raise Stop(SET_UP_STEP, label(*rerecord), code)
        with open(run_dir.issue_file(wt, n, REBASED_FROM), "a") as f:
            f.write(pre + "\n")
        unjudged = without_put_back(wt, ledger, cases)
        if unjudged:
            refused = RefusedRerecord(n, wt, label(*rerecord), code, unjudged)
            launch_test_change(refused)
            settle_test_change(refused)


def settle_test_change(refused):
    """Acts on the launched verdict: a PASS re-records the cases and posts the comment, a REJECT adds the put-back step
    and judges the cases it does not name again, any other stops as <refused>."""
    verdict = await_test_change(refused)
    if verdict == 1:
        reason = test_change_reason(refused.wt)
        named = named_cases(reason, refused.cases)
        bail_if_put_back_before(replace(refused, cases=named))
        add_puts_back(refused.n, refused.wt, named, partial(checked, SET_UP_STEP))
        unnamed = [case for case in refused.cases if case not in named]
        if unnamed:
            refused = replace(refused, cases=unnamed)
            launch_test_change(refused)
            settle_test_change(refused)
        return
    if verdict != 0:
        raise Stop(SET_UP_STEP, refused.what, refused.code)
    n, wt, cases = refused.n, refused.wt, refused.cases
    reason = test_change_reason(wt)
    checked(SET_UP_STEP, script("tests-frozen.sh"), "rerecord-approved", ledger_path(n), "--approval", reason, *cases,
            cwd=wt)
    checked(SET_UP_STEP, script("comment.sh"), n, "test-change", *cases, cwd=wt)
    os.remove(run_dir.issue_file(wt, n, REBASED_FROM))


def named_cases(reason, cases):
    """<cases> the REJECT's <reason> names, every one when it names none."""
    return [case for case in cases if re.search(re.escape(case) + r"(?!\w)", reason)] or cases


def test_change_reason(wt):
    with open(run_dir.run_file(wt, fused.TEST_CHANGE_REASON)) as f:
        return f.read()


def add_puts_back(n, wt, cases, run):
    """Adds the put-back step for what the REJECT names, and commits it, each git call made through <run>."""
    path = insert_puts_back(n, wt, cases)
    for command in plan_commit_commands(path, "plan: put-back step for a rejected test change"):
        run(*command, cwd=wt)


def insert_puts_back(n, wt, cases):
    """Adds, before the next unchecked step, else after the last one, the step putting back what the REJECT names;
    the ledger's path."""
    path = ledger_path(n)
    reason = flat(test_change_reason(wt))
    steps = ledger_steps(read_ledger(os.path.join(wt, path)))
    where, anchor = next((("before", step.text) for step in steps if handed_out(step)), ("after", steps[-1].text))
    texts = ["put back in %s the check the verifier's reason names: %s ⟦puts-back: %s⟧ ⟦diff-checked⟧"
             % (case, reason, case) for case in cases]
    locking = {name + "::" + case: step for name, case, step in locked_cases(wt, path)}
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
        if call(script("stop-requested.sh"), cwd=wt)[1].strip() == "now":
            raise Stop(SET_UP_STEP, "stop-requested.sh exit 0 now", 2)
        bail_test_change(refused, "no-verdict", 2)
    return verdict


def bail_test_change(refused, cause, code):
    call(script("bail.sh"), refused.n, cause, "test-change", "--note-file",
         run_dir.run_file("", fused.TEST_CHANGE_REASON), cwd=refused.wt)
    raise Stop(SET_UP_STEP, "bailed " + cause, code)


def bail_if_put_back_before(refused):
    """Bails revise-exhausted when a ledger step's ⟦puts-back: …⟧ mark names a case of <refused>, which holds none an
    unticked step names."""
    steps = ledger_steps(read_ledger(os.path.join(refused.wt, ledger_path(refused.n))))
    put_back = set(map("::".join, put_back_keys("- [ ] " + step.text for step in steps)))
    again = [case for case in refused.cases if case in put_back]
    if again:
        with open(run_dir.run_file(refused.wt, fused.TEST_CHANGE_REASON), "a") as note:
            note.write("rejected again after its put-back step: %s\n" % ", ".join(again))
        bail_test_change(refused, "revise-exhausted", 1)


def refused_cases(wt, ledger, refused):
    """`<file>::<case>` of each `<case> (<owning step>)` line of <refused>, from that step's frozen record."""
    owned = {"%s (%s)" % (case, step): name + "::" + case for name, case, step in locked_cases(wt, ledger)}
    return list(filter(None, map(owned.get, refused.splitlines())))


def without_put_back(wt, ledger, cases):
    """<cases> less those an unticked step's ⟦puts-back: …⟧ mark names."""
    put_back = set(map("::".join, put_back_keys(read_ledger(os.path.join(wt, ledger)).splitlines())))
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
    args, files = fused.test_change_launch(n, base, refused.cases)
    if not os.path.exists(run_dir.issue_file(wt, n, fused.SPEC_SUFFIX)):
        fused.checked(SET_UP_STEP, script("capture-spec.sh"), n, cwd=wt,
                      out=run_dir.issue_file("", n, fused.SPEC_SUFFIX))
    pinned_scripts.hand_to_leaf_user(wt)
    fused.launch(SET_UP_STEP, wt, fused.TEST_CHANGE_LEAF, *args, env=tunables.with_values(VERI_ISSUE=n), **files)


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


def fresh_base(wt, main):
    """The merge base of HEAD and the branch the run was cut from: origin/<stack> when its cut recorded a stack, as
    rebase-onto-default.sh re-records it, else origin/HEAD (origin/<default> as the remote names it when that ref is
    absent); the local <stack>, or the local default branch read from
    refs/remotes/origin/HEAD, when <main>'s .tdd/github-outage names Git Operations. Exit 2 when it cannot be told,
    never an empty record."""
    try:
        # run_base checks the cut's record against the named stack; with no record it would ask git for the default.
        if stack_branch.recorded_base(wt):
            down = github_outage.git_operations_down(main)
            stack = stack_branch.run_base(wt, remote=not down)[0]
            ref = stack if down else "origin/" + stack
        elif github_outage.git_operations_down(main):
            ref = git.default_branch(cwd=wt, remote=False)
            if ref is None:
                raise Stop(SET_UP_STEP, "branch base: no refs/remotes/origin/HEAD names the local default branch", 2)
        elif git.default_branch(cwd=wt, remote=False) is not None:
            ref = "origin/HEAD"
        else:
            name = git.default_branch(cwd=wt)
            if name is None:
                raise Stop(SET_UP_STEP,
                           "branch base: no refs/remotes/origin/HEAD, and the remote names no default branch", 2)
            ref = "origin/" + name
    except stack_branch.Refused as refused:
        raise Stop(SET_UP_STEP, "branch base: " + str(refused), 2) from refused
    # git merge-base exits 1 when there is no common ancestor, so a 0 always printed one.
    code, out, _ = call("git", "merge-base", "HEAD", ref, cwd=wt)
    if code != 0:
        raise Stop(SET_UP_STEP, "git merge-base HEAD %s exit %d" % (ref, code), 2)
    return out.strip()


def refuse_unreachable(wt):
    if not pinned_scripts.cloud_root():
        return
    snapshot = os.path.dirname(preflight_support.SCRIPTS)
    for need, path, bits in (("write the worktree", wt, 0o3), ("read the skill snapshot", snapshot, 0o5),
                             ("read $VERI_VENV", tunables.venv_dir(), 0o5)):
        blocked = pinned_scripts.leaf_user_blocked_at(path, bits)
        if blocked:
            sys.stderr.write("preflight.sh: setup-failed: uid 1000 cannot %s %s: %s is owned by uid %d\n"
                             % (need, path, blocked, os.stat(blocked).st_uid))
            raise Stop(SET_UP_STEP, "setup-failed", 2)


def set_up(n, slug, detect):
    """The run's worktree, made ready for its baseline suite: (worktree, fast tier command, issue body file)."""
    wt = checked(SET_UP_STEP, script("issue-worktree.sh"), n, slug).strip()
    checked(SET_UP_STEP, script("stop-requested.sh"), "--clear", cwd=wt, ok=(0, 3))
    marker = run_dir.run_file(wt, "ci-conflict-rebased")
    if os.path.exists(marker):
        os.remove(marker)
    ledger = ledger_path(n)
    resume = os.path.exists(os.path.join(wt, ledger))
    CARRIED["run"] = "resume" if resume else "fresh"
    if not resume:
        checked(SET_UP_STEP, script("unlabel-issue.sh"), n, cwd=wt)
    checked(SET_UP_STEP, script(WORKTREE_SETUP), n, cwd=wt, ok=(0, 3))
    refuse_unreachable(wt)
    if os.path.exists(run_dir.run_file(wt, "handed-back")):
        handed_back(n, wt, ledger)
    return prepared(wt, detect, *(resumed_inputs(n, wt) if resume else fresh_inputs(n, wt)))


def resumed_inputs(n, wt):
    """A resumed run's (issue body file, branch base), the base the one its fresh launch recorded."""
    body_file = issue_body(n, wt)
    checked(SET_UP_STEP, script("requirements-preflight.sh"), body_file, ledger_path(n), cwd=wt)
    return body_file, recorded_base(n, wt, run_dir.main_tree_from_files(wt))


def fresh_inputs(n, wt):
    """A fresh run's (issue body file, branch base), the base recorded in the main working tree."""
    body_file = issue_body(n, wt)
    checked(SET_UP_STEP, script("requirements-preflight.sh"), body_file, cwd=wt)
    main = run_dir.main_tree_from_files(wt)
    base = fresh_base(wt, main)
    run_pins.write_branch_base(main, n, base)
    return body_file, base


def prepared(wt, detect, body_file, base):
    """set_up's answer for a worktree that is set up: (worktree, fast tier command, issue body file)."""
    # The fast command every leaf and verifier is handed is read at the branch base, the merge base of HEAD and
    # origin/HEAD (origin/<stack> on a stacked run) a verifier reads its run lines at, so a CLAUDE.md a leaf committed
    # on a resumed branch never sets it; with no base, detect-test-command.sh refuses (exit 2), never reading the
    # working tree (#4263). A fresh run records it in the main working tree once the branch is cut, and a resume reads
    # it back from there, never recomputing it from refs a leaf can rewrite (#4374).
    fast = checked(SET_UP_STEP, detect, "--tier", "fast", "--issue", body_file, "--at", base, wt, cwd=wt).strip()
    return wt, fast, body_file


def main(argv):
    if len(argv) != 2:
        sys.stderr.write(USAGE + "\n")
        return 2
    n = argv[0]
    CARRIED.clear()
    wt = os.path.abspath(run_dir.worktree("", n))
    if not os.path.isdir(os.path.join(wt, ".tdd")):
        # Unmarked: the stage's lines would create the worktree's directory, which a stop before step 3 must not leave.
        # A conductor's launch has made it (its pid file) before preflight runs, so every launched preflight is marked.
        return stopping(run, argv, wt)
    return event.stage("preflight", lambda: stopping(run, argv, wt),
                       event.RunPlace(wt, event.context(tunables.with_values(VERI_ISSUE=n))))


def stopping(step, *args):
    """`step(*args)`, a `Stop` it raises turned into its exit code, a `Waiting` into the `waiting on` line and 3."""
    try:
        return step(*args)
    except Stop as s:
        return stopped(s.step, s.what, s.code)
    except fused.Waiting as waiting:
        sys.stdout.write("waiting on %s\n" % waiting.name)
        return 3


def fresh_setup(n, slug, detect):
    """A launch with no waiting preflight to resume: the environment and readiness checks, then the worktree's set-up;
    the exit code preflight stops with, else (worktree, fast tier command, issue body file)."""
    answered = {}
    stop = check_environment(answered)
    if stop is not None:
        return stop
    stop = check_readiness(answered.get("user", ""))
    if stop is not None:
        return stop
    return set_up(n, slug, detect)


def run(argv, wt):
    n, slug = argv
    env = tunables.with_values(VERI_ISSUE=n)
    detect = script("detect-test-command.sh")
    saved = load_pending(wt, n)
    fast = body_file = None
    if saved and saved[0] == fused.TEST_CHANGE_LEAF:
        settle_test_change(RefusedRerecord(n, wt, *saved[1:]))
        checked(SET_UP_STEP, script(WORKTREE_SETUP), n, cwd=wt, ok=(0, 3))
        wt, fast, body_file = prepared(wt, detect, *resumed_inputs(n, wt))
        saved = None
    elif saved is None:
        ready = fresh_setup(n, slug, detect)
        if isinstance(ready, int):
            return ready
        wt, fast, body_file = ready
    got = {}
    leaf_env = leaf_launch_env.leaf_environment(env)
    pinned_scripts.trust(leaf_env, pinned_scripts.safe_directories(env))
    if conductor_launch.BASELINE_TMPDIR in env:
        leaf_env["TMPDIR"] = env[conductor_launch.BASELINE_TMPDIR]
    launch = Launch(n, wt, fast, body_file, detect, leaf_env)
    code = event.stage("baseline",
                       lambda: stopping(baseline_suite, launch, saved, got),
                       event.RunPlace(wt, event.context(env)))
    if code != 0:
        return code
    pinned_scripts.hand_to_leaf_user(wt)
    return stopping(finish, n, wt, Settled(**got))


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
