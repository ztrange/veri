"""resume-start.sh's carried rebase conflict: develop-rebase and verify-rebase, then the tip published or reset."""
import os
import sys
from collections import namedtuple
from functools import partial

import fused
import fused_step
import pr_finish
import run_dir
import tunables

SPEC = run_dir.issue_file("", "%s", fused.SPEC_SUFFIX)
SUBSTEP_4 = "4"
NEXT_PENDING = "next-pending-refactor.sh"
REBASE_OWNER = "resume-rebase"
REBASED = ".tdd/issue-%s-resume-rebased"
BASE_RECORD = ".tdd/issue-%s-branch-base"
BASE_KEPT = ".tdd/issue-%s-resume-rebase-base"
REBASE_NOTE = ".tdd/resume-rebase-note.md"
REBASE_REASON = ".tdd/verify-rebase.reason"
UNRESOLVED = "rebase-unresolved"
NO_VERDICT = "no-verdict"
CONFLICT_LINE = "conflict="
DEVELOP_REBASE = "develop-rebase"
REBASE_PHASE = "rebase"
VerifiedRebase = namedtuple("VerifiedRebase", "n wt pre")


def carried_rebase(resume, preflight, text):
    """The rebase conflict preflight carried (`pre_rebase_sha=`), settled before any sub-step reads the ledger, as the
    Draft PR step settles one: develop-rebase, then `--resolved <onto>` and a blind verify-rebase, a REJECT relaunched
    as revise-rebase while REVISE_BUDGET lasts. A PASS publishes the rebased tip and records it done in REBASED, so a
    later resume skips it; anything else resets to the pre-rebase tip and bails, never leaving the conflict for the
    Draft PR step. An exit-3 wait resumes the same leaf on the next call."""
    n, wt, settled = resume
    pre = settled.get("pre_rebase_sha")
    if not pre:
        return _left_rebased_from(resume)
    if _read(wt, REBASED % n) == pre:
        return
    kept = os.path.join(wt, BASE_KEPT % n)
    if not os.path.exists(kept):
        with open(kept, "w") as f:
            f.write((_read(wt, BASE_RECORD % n) or "") + "\n")
    waited = fused.load_wait(wt, n, REBASE_OWNER)
    state = waited[1] if waited is not None else _start_rebase(resume, preflight, text)
    if "cases" in state:
        _settle_test_change(resume, state)
    else:
        cause = _rebase_leaves(resume, state)
        if cause is not None:
            return _unresolved(resume, preflight, state, cause)
        _rebased(resume, state, pre)
    with open(os.path.join(wt, REBASED % n), "w") as f:
        f.write(pre + "\n")
    os.remove(os.path.join(wt, BASE_KEPT % n))


def _left_rebased_from(resume):
    """A rebased-from file an earlier launch left: the frozen tests re-recorded against its last sha."""
    import preflight_test_change
    waited = fused.load_wait(resume.wt, resume.n, REBASE_OWNER)
    if waited is not None:
        _settle_test_change(resume, waited[1])
    else:
        shas = (_read(resume.wt, run_dir.issue_file(".", resume.n, preflight_test_change.REBASED_FROM)) or "").split()
        if shas and _rerecord(resume, {}, shas[-1]):
            os.remove(run_dir.issue_file(resume.wt, resume.n, preflight_test_change.REBASED_FROM))


def _start_rebase(resume, preflight, text):
    """Launches develop-rebase on the carried conflict; the state its wait carries."""
    n, wt, settled = resume
    pre = settled["pre_rebase_sha"]
    step = fused.checked(SUBSTEP_4, fused.script("ledger-steps.sh"), "current-or-last-done", cwd=wt,
                         stdin=text).strip()
    done = fused.checked(SUBSTEP_4, fused.script("ledger-steps.sh"), "last-done", cwd=wt, stdin=text,
                         ok=(0, 3)).strip()
    onto = pr_finish.answered(SUBSTEP_4, "git", "rev-parse", "origin/" + settled["default_branch"], cwd=wt).strip()
    state = {"onto": onto, "step": step, "done": done, "rejected": 0, "leaf": DEVELOP_REBASE}
    conflicting = "\n".join(line[len(CONFLICT_LINE):] for line in preflight if line.startswith(CONFLICT_LINE))
    prompt = ".tdd/%s.prompt" % DEVELOP_REBASE
    fused.checked(SUBSTEP_4, fused.script("build-develop-prompt.sh"), REBASE_PHASE, SPEC % n, step, settled["fast_cmd"],
                  onto, pre, conflicting, cwd=wt, out=prompt)
    _develop(resume, state, DEVELOP_REBASE, prompt)
    return state


def _rebase_leaves(resume, state):
    """The rebase leaves waited on and relaunched until verify-rebase PASSes (None) or the bail cause is known."""
    n, wt = resume.n, resume.wt
    while True:
        leaf = state["leaf"]
        code = fused.wait(wt, n, REBASE_OWNER, leaf)
        if leaf == DEVELOP_REBASE:
            cause = _settle_develop(wt, state, code)
            if cause is not None:
                return cause
        elif leaf == "revise-rebase":
            if code != 0:
                return UNRESOLVED
            _commit_repair(n, wt)
        elif code == 0:
            return None
        elif code == 1 and state["rejected"] < int(tunables.get("REVISE_BUDGET")):
            _revise(resume, state)
            continue
        else:
            return UNRESOLVED if code == 1 else NO_VERDICT
        _verify(resume, state)


def _settle_develop(wt, state, code):
    """A finished develop-rebase: `--resolved <onto>` run on a RESOLVED report; the bail cause, else None."""
    verdict = fused.report(SUBSTEP_4, wt, ".tdd/%s.out" % DEVELOP_REBASE, "REBASE")["REBASE"] or ""
    resolved = code == 0 and verdict.partition(" — ")[0] == "RESOLVED"
    if not resolved:
        return UNRESOLVED
    replaced = fused.call(fused.script("rebase-onto-default.sh"), "--resolved", state["onto"], cwd=wt)
    if replaced[0] != 0:
        return NO_VERDICT
    state["replaced"] = replaced[1].strip()
    return None


def _revise(resume, state):
    """Counts a REJECT against the rebase and launches revise-rebase on its reason."""
    n, wt, settled = resume
    state["rejected"] += 1
    prompt = ".tdd/revise-rebase.prompt"
    fused.checked(SUBSTEP_4, fused.script("build-develop-prompt.sh"), "revise", REBASE_PHASE, SPEC % n, state["step"],
                  settled["fast_cmd"], REBASE_REASON, cwd=wt, out=prompt, env=tunables.with_values(VERI_ISSUE=n))
    _develop(resume, state, "revise-rebase", prompt)


def _commit_repair(n, wt):
    """Commits the tracked files a revise-rebase leaf left modified, if any."""
    if not pr_finish.answered(SUBSTEP_4, "git", "status", "--porcelain", "--untracked-files=no", cwd=wt):
        return
    try:
        pr_finish.answered(SUBSTEP_4, "git", "commit", "-a", "-m", "fix: repair the rebase (#%s)" % n, cwd=wt)
    except fused.Stop as stop:
        sys.stderr.write("resume-start.sh: %s\n" % stop.what)
        raise


def _develop(resume, state, leaf, prompt):
    """Launches the rebase leaf <leaf> on <prompt>, as the Draft PR step launches it, and records the wait."""
    n, wt, settled = resume
    state["leaf"] = leaf
    fused.launch(SUBSTEP_4, wt, leaf, "run-leaf.sh", prompt, "--permission-mode", "bypassPermissions",
                 env=fused.step_env(n, state["step"], VERI_TEST_CMD=settled["fast_cmd"]), out=".tdd/%s.out" % leaf,
                 err=".tdd/%s.err" % leaf)
    fused.save_wait(wt, n, REBASE_OWNER, SUBSTEP_4, state)


def _verify(resume, state):
    """Launches verify-rebase on the rebased tip and records the wait."""
    n, wt, settled = resume
    state["leaf"] = "verdict-rebase"
    pre = settled["pre_rebase_sha"]
    fused.launch(SUBSTEP_4, wt, "verdict-rebase", "run-verdict.sh", "--branch-base", state["onto"],
                 *(["--step", state["done"]] if state.get("done") else []), REBASE_PHASE, SPEC % n, state["onto"], pre,
                 env=fused.step_env(n, state["step"], VERI_TEST_CMD=settled["fast_cmd"]), out=REBASE_REASON,
                 err=".tdd/verify-rebase.err")
    fused.save_wait(wt, n, REBASE_OWNER, SUBSTEP_4, state)


def _rebased(resume, state, pre):
    """A verify-rebase PASS: the rebased tip published, its event marked, the frozen tests re-recorded."""
    n, wt = resume.n, resume.wt
    verified = VerifiedRebase(n, wt, pre)
    _move_repair_before_green(verified)
    _end_step_diff(verified)
    fused.checked(SUBSTEP_4, fused.script("push-branch.sh"), "--rebased-from=" + pre, cwd=wt)
    head = pr_finish.answered(SUBSTEP_4, "git", "rev-parse", "HEAD", cwd=wt).strip()
    fused.mark(SUBSTEP_4, wt, n, state["step"], "resume-rebase", "from=" + pre, "rebased=" + head)
    _rerecord(resume, state, pre)


def _rerecord(resume, state, pre):
    """The frozen tests re-recorded on the rebased tip; a refusal launches verdict-test-change over the cases it names
    that no unticked put-back step names, and re-records them on its PASS; one that names no case stops. True when
    there was nothing to refuse."""
    n, wt = resume.n, resume.wt
    ledger = os.path.relpath(run_dir.ledger(".", n))
    rerecord = (fused.script("tests-frozen.sh"), "rerecord-rebased", ledger, pre)
    code, out, _ = fused.call(*rerecord, cwd=wt)
    if code in (0, 3):
        return True
    import preflight_test_change
    cases = preflight_test_change.refused_cases(wt, ledger, out)
    if code == 1 and cases:
        with open(run_dir.issue_file(wt, n, preflight_test_change.REBASED_FROM), "a") as f:
            f.write(pre + "\n")
        _judge_and_settle(resume, state, preflight_test_change.without_put_back(wt, ledger, cases))
        return
    raise fused.Stop(SUBSTEP_4, fused.shown(*rerecord) + " exit %d" % code, code)


def _judge_and_settle(resume, state, cases):
    """Judges <cases> and settles the verdict, when there is any case."""
    if cases:
        _judge(resume, state, cases)
        _settle_test_change(resume, state)


def _judge(resume, state, cases):
    """Launches verdict-test-change over <cases> and records the wait."""
    n, wt = resume.n, resume.wt
    base = fused_step.branch_base(SUBSTEP_4, wt, n)
    fused.start_test_change(SUBSTEP_4, wt, n, base, cases, tunables.with_values(VERI_ISSUE=n))
    state.update(leaf=fused.TEST_CHANGE_LEAF, cases=cases)
    fused.save_wait(wt, n, REBASE_OWNER, SUBSTEP_4, state)


def _settle_test_change(resume, state):
    """Waits on the launched verdict-test-change; a PASS re-records its cases, a REJECT adds the put-back step for the
    cases it names and judges the rest again, anything else stops."""
    import preflight_test_change
    n, wt = resume.n, resume.wt
    verdict = fused.wait(wt, n, REBASE_OWNER, state["leaf"])
    if verdict == 2:
        fused.stop_on_no_test_change_verdict(SUBSTEP_4, wt, n, fused.call, fused.Stop,
                                             partial(fused.checked, SUBSTEP_4))
    if verdict == 1:
        preflight_test_change.follow_reject(n, wt, state["cases"], SUBSTEP_4, fused.Stop, pr_finish.answered,
                                            partial(_judge_and_settle, resume, state))
        return
    if verdict:
        wait = (fused.script("wait-leaf.sh"), state["leaf"])
        raise fused.Stop(SUBSTEP_4, fused.shown(*wait) + " exit %d" % verdict, verdict)
    fused.approve_test_change(SUBSTEP_4, wt, n, state["cases"])
    os.remove(run_dir.issue_file(wt, n, preflight_test_change.REBASED_FROM))


def _move_repair_before_green(verified):
    """While a refactor is pending, moves the commits over the ledger's last commit and the refactor's replayed ones to
    right before that commit. What they changed of its own lines goes into it, over a replayed refactor commit's change
    to the same lines."""
    n, wt, pre = verified
    ledger = os.path.relpath(run_dir.ledger(".", n))
    if not _refactor_is_pending(wt, ledger):
        return

    def git(*args):
        return pr_finish.answered(SUBSTEP_4, "git", *args, cwd=wt)
    tick = _last_tick(wt, ledger, "HEAD")
    head = git("rev-parse", "HEAD").strip()
    last = _last_replayed(wt, ledger, tick, pre)
    if last == head:
        return
    if _removed_conflicts(wt, "rebase", "--onto", tick + "~1", last):
        while fused.call("git", "-c", "core.editor=true", "rebase", "--continue", cwd=wt)[0] != 0:
            _remove_unmerged(wt)
    repair = git("commit-tree", head + "^{tree}", "-p", last, "-m", "repair").strip()
    if _removed_conflicts(wt, "cherry-pick", tick):
        git("commit", "-C", tick)
    _removed_conflicts(wt, "cherry-pick", "-n", repair, side="theirs")
    git("commit", "--amend", "--no-edit")
    for sha in git("rev-list", "--reverse", tick + ".." + last).split():
        if _removed_conflicts(wt, "cherry-pick", "--keep-redundant-commits", sha):
            git("commit", "--allow-empty", "-C", sha)
    git("read-tree", "-m", "-u", "HEAD", head)
    git("commit", "--amend", "--no-edit", "--allow-empty")


def _removed_conflicts(wt, command, *args, side="ours"):
    """Runs git <command> -X <side>; when it stops on conflicts, removes the unmerged files and answers True."""
    if fused.call("git", command, "-X", side, *args, cwd=wt)[0] == 0:
        return False
    _remove_unmerged(wt)
    return True


def _remove_unmerged(wt):
    unmerged = pr_finish.answered(SUBSTEP_4, "git", "diff", "--name-only", "-z", cwd=wt).split("\0")[:-1]
    pr_finish.answered(SUBSTEP_4, "git", "rm", "--", *unmerged, cwd=wt)


def _last_replayed(wt, ledger, tick, pre):
    """The last commit over <tick> that <pre> already held over its own tick, else <tick>."""
    def log(*args):
        return pr_finish.answered(SUBSTEP_4, "git", "log", "--reverse", *args, cwd=wt).splitlines()
    held = log("--format=%s", _last_tick(wt, ledger, pre) + ".." + pre)
    last = tick
    for line in log("--format=%H %s", tick + "..HEAD"):
        sha, _, subject = line.partition(" ")
        if subject in held:
            last = sha
    return last


def _refactor_is_pending(wt, ledger):
    with open(os.path.join(wt, ledger)) as f:
        return fused.call(fused.script(NEXT_PENDING), cwd=wt, stdin=f.read())[0] != 3


def _end_step_diff(verified):
    """Commits the ledger over a rebase repair, so a next ⟦diff-checked⟧ step's base follows it; not while a refactor
    is pending. Step work the pre-rebase tip held after the ledger's last commit is taken out in that commit and put
    back in the next, so it stays in the step's diff."""
    import ledger as ledger_module
    n, wt, pre = verified
    ledger = os.path.relpath(run_dir.ledger(".", n))
    step = fused_step.first_step(wt, n, ledger_module.handed_out)
    if step is None or not ledger_module.has_kind(step, ledger_module.DIFF_CHECKED_MARK):
        return
    if _refactor_is_pending(wt, ledger):
        return

    def changed(tip):
        return pr_finish.answered(SUBSTEP_4, "git", "diff", "--name-only", "--no-renames", "-z",
                                  _last_tick(wt, ledger, tip), tip, "--", ":(exclude).tdd", cwd=wt).split("\0")[:-1]
    attempt = changed(pre)
    if not set(changed("HEAD")) - set(attempt):
        return
    _commit_repair_end(n, wt, ledger, attempt)


def _last_tick(wt, ledger, tip):
    return pr_finish.answered(SUBSTEP_4, "git", "log", "-1", "--format=%H", tip, "--", ledger, cwd=wt).strip()


def _commit_repair_end(n, wt, ledger, attempt):
    """The ledger commit over the repair, <attempt>'s paths left out of it and put back in a commit of their own."""
    def commit(subject):
        pr_finish.answered(SUBSTEP_4, "git", "commit", "-m", "chore: %s (#%s)" % (subject, n), cwd=wt)
    with open(os.path.join(wt, ledger), "a") as f:
        f.write("\nRebase repair verified.\n")
    pr_finish.answered(SUBSTEP_4, "git", "update-index", "--", ledger, cwd=wt)
    if attempt:
        pr_finish.answered(SUBSTEP_4, "git", "reset", _last_tick(wt, ledger, "HEAD"), "--", *attempt, cwd=wt)
    commit("end the rebase repair before the next step")
    if attempt:
        pr_finish.answered(SUBSTEP_4, "git", "reset", "HEAD~1", "--", *attempt, cwd=wt)
        commit("put the step's own work back after the rebase repair")


def _unresolved(resume, preflight, state, cause):
    """The tip reset to the pre-rebase sha, the branch base re-recorded to the one `--resolved` replaced, and a bail
    under <cause> naming every conflicting file: exit 1 for rebase-unresolved, 2 for no-verdict."""
    n, wt = resume.n, resume.wt
    pre = fused.read_lines(preflight)["pre_rebase_sha"]
    pr_finish.answered(SUBSTEP_4, "git", "reset", "--hard", pre, cwd=wt)
    base = _read(wt, BASE_KEPT % n)
    failed = ""
    if base and (state.get("replaced") or base != _read(wt, BASE_RECORD % n)):
        restore = (fused.script("rebase-onto-default.sh"), "--resolved", base)
        code = fused.call(*restore, cwd=wt)[0]
        if code != 0:
            cause = NO_VERDICT
            failed = ("\n`%s` could not be restored to %s: `%s` exit %d.\n"
                      % (BASE_RECORD % n, base, fused.shown(*restore), code))
    if base is not None:
        os.remove(os.path.join(wt, BASE_KEPT % n))
    files = [line[len(CONFLICT_LINE):] for line in preflight if line.startswith(CONFLICT_LINE)]
    with open(os.path.join(wt, REBASE_NOTE), "w") as f:
        f.write("The resume's rebase onto %s conflicted and was not settled (%s); the branch is back at %s.\n\n"
                "Conflicting files:\n\n%s%s" % (state["onto"], cause, pre, "".join("- `%s`\n" % p for p in files),
                                                  failed))
    fused.call(fused.script("bail.sh"), n, cause, REBASE_PHASE, "--note-file", REBASE_NOTE, cwd=wt)
    raise fused.Stop(SUBSTEP_4, "bailed " + cause, 1 if cause == UNRESOLVED else 2)


def _read(wt, path):
    try:
        with open(os.path.join(wt, path)) as f:
            return f.read().strip()
    except OSError:
        return None
