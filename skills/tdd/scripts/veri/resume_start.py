"""resume-start.sh's computation, run in-process: RESUME.md sub-steps 1-4's fixed calls and the owed verify-plan
launch, made in one call (PRD 038.6)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import os
import sys

import fused
import fused_step
import github
import pr_finish
import run_dir
import run_start
import tunables

USAGE = "usage: resume-start.sh <n>"
SPEC = ".tdd/issue-%s-spec.md"
SUBSTEP_4 = "4"

# The $S/ scripts this call makes, a clean resume's in the order each is first made, then those only a carried rebase
# conflict makes (git and gh aside); unit/test_resume_start.py fails when one is a script RESUME.md and SKILL.md do not
# name (FC19).
NEXT_PENDING = "next-pending-refactor.sh"
CALLS = (NEXT_PENDING, "ledger-growth.sh", "next-unchecked.sh", "ledger-steps.sh", "event.sh",
         "comment.sh", "suite-red-resume.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh", "run-verdict.sh",
         "wait-leaf.sh", "build-develop-prompt.sh", "run-leaf.sh", "extract-result.sh", "rebase-onto-default.sh",
         "push-branch.sh", "tests-frozen.sh", "bail.sh")

Resume = collections.namedtuple("Resume", "n wt settled")
LedgerFile = collections.namedtuple("LedgerFile", "n wt path")


def inputs(n):
    """(preflight lines, run-start values) once every input file is readable; else None, each missing one named on
    stderr."""
    missing, lines, values = [], None, None
    try:
        with open(run_start.preflight_file(n)) as f:
            lines = f.read().splitlines()
    except OSError:
        missing.append(".tdd/issue-%s-preflight" % n)
    if lines is not None:
        wt = fused.read_lines(lines).get("worktree", "")
        if not os.path.exists(run_dir.ledger(wt, n)):
            missing.append(os.path.relpath(run_dir.ledger(".", n)))
        record = run_dir.issue_file(wt, n, "-run-start")
        record_name = ".tdd/issue-%s-run-start" % n
        try:
            values = fused.read_settled(record)
        except OSError:
            missing.append(record_name)
        else:
            if os.path.getmtime(record) < os.path.getmtime(run_start.preflight_file(n)):
                missing.append(record_name + " written since the preflight: run-start.sh has to run first")
            if values.get("verify_plan") not in ("owed", "skip"):
                missing.append(record_name + " verify_plan=owed or skip: run-start.sh on a resume")
    for name in missing:
        sys.stderr.write("resume-start.sh: no %s\n" % name)
    return None if missing else (lines, values)


def main(argv):
    return fused.entry(argv, "resume-start.sh", run)


def run(n):
    given = inputs(n)
    if given is None:
        return 2
    preflight, values = given
    settled = fused.read_lines(preflight)
    wt = settled["worktree"]
    waited = fused.load_wait(wt, n, OWNER)
    if waited is not None:
        return verdict(n, wt, waited[1])
    ledger = os.path.relpath(run_dir.ledger(".", n))
    with open(os.path.join(wt, ledger)) as f:
        text = f.read()
    resume = Resume(n, wt, settled)
    carried_rebase(resume, preflight, text)
    no_pending_refactor(wt, text)
    ledger_file = LedgerFile(n, wt, ledger)
    if not os.path.exists(os.path.join(wt, added(n))) and grown(ledger_file):
        record_existing(ledger_file)
    unserved(n, wt, text)
    step = fused.checked("3", fused.script("next-unchecked.sh"), cwd=wt, stdin=text, ok=(0, 3)).strip()
    resuming(resume, text, step, [line[len("stray="):] for line in preflight if line.startswith("stray=")])
    if os.path.exists(os.path.join(wt, SUITE_RED)):
        code = fused.call(fused.script("suite-red-resume.sh"), "insert", ledger, SUITE_RED, cwd=wt)[0]
        if code != 0:
            raise fused.Stop(SUBSTEP_4, "suite-red-resume.sh insert exit %d" % code, 1)
    lines = ["step=" + step, "pr_url=" + pr_url(wt)]
    if values["verify_plan"] == "owed":
        return verify_plan(resume, ledger, lines)
    return fused.settle(wt, n, "resume-start", lines + ["verify_plan=skip"])


def no_pending_refactor(wt, text):
    """Stops at sub-step 2 for a pending refactor."""
    code = fused.call(fused.script(NEXT_PENDING), cwd=wt, stdin=text)[0]
    if code != 3:
        raise fused.Stop("2", "%s exit %d" % (NEXT_PENDING, code), code)


LEAF = "verdict-plan"
OWNER = "resume-start"
REBASE_OWNER = "resume-rebase"
REBASED = ".tdd/issue-%s-resume-rebased"
BASE_RECORD = ".tdd/issue-%s-branch-base"
BASE_KEPT = ".tdd/issue-%s-resume-rebase-base"
REBASE_NOTE = ".tdd/resume-rebase-note.md"
REBASE_REASON = ".tdd/verify-rebase.reason"


def carried_rebase(resume, preflight, text):
    """The rebase conflict preflight carried (`pre_rebase_sha=`), settled before any sub-step reads the ledger, as the
    Draft PR step settles one: develop-rebase, then `--resolved <onto>` and a blind verify-rebase, a REJECT relaunched
    as revise-rebase while REVISE_BUDGET lasts. A PASS publishes the rebased tip and records it done in REBASED, so a
    later resume skips it; anything else resets to the pre-rebase tip and bails, never leaving the conflict for the
    Draft PR step. An exit-3 wait resumes the same leaf on the next call."""
    n, wt, settled = resume
    pre = settled.get("pre_rebase_sha")
    if not pre or _read(wt, REBASED % n) == pre:
        return
    kept = os.path.join(wt, BASE_KEPT % n)
    if not os.path.exists(kept):
        with open(kept, "w") as f:
            f.write((_read(wt, BASE_RECORD % n) or "") + "\n")
    waited = fused.load_wait(wt, n, REBASE_OWNER)
    state = waited[1] if waited is not None else _start_rebase(resume, preflight, text)
    cause = _rebase_leaves(resume, state)
    if cause is None:
        return _rebased(resume, state, pre)
    return _unresolved(resume, preflight, state, cause)


def _start_rebase(resume, preflight, text):
    """Launches develop-rebase on the carried conflict; the state its wait carries."""
    n, wt, settled = resume
    pre = settled["pre_rebase_sha"]
    step = fused.checked(SUBSTEP_4, fused.script("ledger-steps.sh"), "current-or-last-done", cwd=wt,
                         stdin=text).strip()
    done = fused.checked(SUBSTEP_4, fused.script("ledger-steps.sh"), "last-done", cwd=wt, stdin=text,
                         ok=(0, 3)).strip()
    onto = pr_finish.answered(SUBSTEP_4, "git", "rev-parse", "origin/" + settled["default_branch"], cwd=wt).strip()
    state = {"onto": onto, "step": step, "done": done, "rejected": 0, "leaf": "develop-rebase"}
    conflicting = "\n".join(line[len("conflict="):] for line in preflight if line.startswith("conflict="))
    prompt = ".tdd/develop-rebase.prompt"
    fused.checked(SUBSTEP_4, fused.script("build-develop-prompt.sh"), "rebase", SPEC % n, step, settled["fast_cmd"],
                  onto, pre, conflicting, cwd=wt, out=prompt)
    _develop(resume, state, "develop-rebase", prompt)
    return state


def _rebase_leaves(resume, state):
    """The rebase leaves waited on and relaunched until verify-rebase PASSes (None) or the bail cause is known."""
    n, wt, settled = resume
    while True:
        leaf = state["leaf"]
        code = fused.wait(wt, n, REBASE_OWNER, leaf)
        if leaf == "develop-rebase":
            verdict = fused.report(SUBSTEP_4, wt, ".tdd/develop-rebase.out", "REBASE")["REBASE"] or ""
            resolved = code == 0 and verdict.partition(" — ")[0] == "RESOLVED"
            if not resolved:
                return "rebase-unresolved"
            replaced = fused.call(fused.script("rebase-onto-default.sh"), "--resolved", state["onto"], cwd=wt)
            if replaced[0] != 0:
                return "no-verdict"
            state["replaced"] = replaced[1].strip()
        elif leaf == "revise-rebase":
            if code != 0:
                return "rebase-unresolved"
        elif code == 0:
            return None
        elif code == 1 and state["rejected"] < int(tunables.get("REVISE_BUDGET")):
            state["rejected"] += 1
            prompt = ".tdd/revise-rebase.prompt"
            fused.checked(SUBSTEP_4, fused.script("build-develop-prompt.sh"), "revise", "rebase", SPEC % n,
                          state["step"], settled["fast_cmd"], REBASE_REASON, cwd=wt, out=prompt,
                          env=tunables.with_values(VERI_ISSUE=n))
            _develop(resume, state, "revise-rebase", prompt)
            continue
        else:
            return "rebase-unresolved" if code == 1 else "no-verdict"
        _verify(resume, state)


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
                 *(["--step", state["done"]] if state.get("done") else []), "rebase", SPEC % n, state["onto"], pre,
                 env=fused.step_env(n, state["step"], VERI_TEST_CMD=settled["fast_cmd"]), out=REBASE_REASON,
                 err=".tdd/verify-rebase.err")
    fused.save_wait(wt, n, REBASE_OWNER, SUBSTEP_4, state)


def _rebased(resume, state, pre):
    """A verify-rebase PASS: the rebased tip published, its event marked, the frozen tests re-recorded, then REBASED."""
    n, wt = resume.n, resume.wt
    _end_step_diff(n, wt, pre)
    fused.checked(SUBSTEP_4, fused.script("push-branch.sh"), "--rebased-from=" + pre, cwd=wt)
    head = pr_finish.answered(SUBSTEP_4, "git", "rev-parse", "HEAD", cwd=wt).strip()
    fused.mark(SUBSTEP_4, wt, n, state["step"], "resume-rebase", "from=" + pre, "rebased=" + head)
    fused.checked(SUBSTEP_4, fused.script("tests-frozen.sh"), "rerecord-rebased",
                  os.path.relpath(run_dir.ledger(".", n)), pre, cwd=wt, ok=(0, 3))
    with open(os.path.join(wt, REBASED % n), "w") as f:
        f.write(pre + "\n")
    os.remove(os.path.join(wt, BASE_KEPT % n))


def _end_step_diff(n, wt, pre):
    """Commits the ledger over a rebase repair, so a next ⟦diff-checked⟧ step's base follows it; not while a refactor
    is pending. Step work the pre-rebase tip held after the ledger's last commit is taken out in that commit and put
    back in the next, so it stays in the step's diff."""
    import ledger as ledger_module
    ledger = os.path.relpath(run_dir.ledger(".", n))
    step = fused_step.first_step(wt, n, ledger_module.handed_out)
    if step is None or not ledger_module.has_kind(step, "⟦diff-checked⟧"):
        return
    with open(os.path.join(wt, ledger)) as f:
        if fused.call(fused.script(NEXT_PENDING), cwd=wt, stdin=f.read())[0] != 3:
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
            cause = "no-verdict"
            failed = ("\n`%s` could not be restored to %s: `%s` exit %d.\n"
                      % (BASE_RECORD % n, base, fused.shown(*restore), code))
    if base is not None:
        os.remove(os.path.join(wt, BASE_KEPT % n))
    files = [line[len("conflict="):] for line in preflight if line.startswith("conflict=")]
    with open(os.path.join(wt, REBASE_NOTE), "w") as f:
        f.write("The resume's rebase onto %s conflicted and was not settled (%s); the branch is back at %s.\n\n"
                "Conflicting files:\n\n%s%s" % (state["onto"], cause, pre, "".join("- `%s`\n" % p for p in files),
                                                  failed))
    fused.call(fused.script("bail.sh"), n, cause, "rebase", "--note-file", REBASE_NOTE, cwd=wt)
    raise fused.Stop(SUBSTEP_4, "bailed " + cause, 1 if cause == "rebase-unresolved" else 2)


def _read(wt, path):
    try:
        with open(os.path.join(wt, path)) as f:
            return f.read().strip()
    except OSError:
        return None


def verify_plan(resume, ledger, lines):
    """Step 2c's verify-plan, launched as plan-publish.sh launches it; 0 posts the verify-plan comment and settles
    <lines> with verify_plan=PASS."""
    n, wt, settled = resume
    fused.launch(SUBSTEP_4, wt, LEAF, "run-verdict.sh", "--branch-base", fused_step.branch_base(SUBSTEP_4, wt, n),
                 "plan", SPEC % n, ledger,
                 env=tunables.with_values(VERI_TEST_CMD=settled["fast_cmd"], VERI_ISSUE=n),
                 out=".tdd/verify-plan.reason", err=".tdd/verify-plan.err")
    fused.save_wait(wt, n, OWNER, SUBSTEP_4, lines)
    return verdict(n, wt, lines)


def verdict(n, wt, lines):
    code = fused.wait(wt, n, OWNER, LEAF)
    if code != 0:
        raise fused.Stop(SUBSTEP_4, "wait-leaf.sh %s exit %d" % (LEAF, code), code)
    fused.checked(SUBSTEP_4, fused.script("comment.sh"), n, "verify-plan", cwd=wt)
    return fused.settle(wt, n, "resume-start", lines + ["verify_plan=PASS"])


NOTE = ".tdd/resume-note.md"
SUITE_RED = ".tdd/resume-suite-red"


def quiet(where, *args, wt):
    """One git call printed as its line and exit, never its output; its stdout, or a Stop at <where> with exit 2: a
    failing git call gave no answer."""
    code, out, _ = fused.run_script("git", *args, cwd=wt)
    sys.stdout.write(fused.shown("git", *args) + " exit %d\n" % code)
    if code != 0:
        raise fused.Stop(where, fused.shown("git", *args) + " exit %d" % code, 2)
    return out


def added(n):
    return os.path.relpath(run_dir.issue_file(".", n, "-added.md"))


def grown(ledger_file):
    """Whether the ledger holds step lines its newest plan commit did not."""
    import ledger as ledger_module
    n, wt, ledger = ledger_file
    log = quiet("1", "log", "-E", "--grep=^plan: (scope|rewrite)", "--format=%H %s", wt=wt)
    sha = fused.checked("1", fused.script("ledger-growth.sh"), "plan-sha", str(n), cwd=wt, stdin=log).strip()

    def texts(text):
        return [ledger_module.body(step.text) for step in ledger_module.ledger_steps(text)]
    planned = set(texts(quiet("1", "show", "%s:%s" % (sha, ledger), wt=wt)))
    with open(os.path.join(wt, ledger)) as f:
        return any(step not in planned for step in texts(f.read()))


def record_existing(ledger_file):
    """Sub-step 1's record of the steps the ledger grew before records existed, committed alone. Made only once
    sub-step 2 found no pending refactor: a commit between a step's green commit and its refactor would stop the
    refactor half (`subject chore: …`) and put the record in verify-refactor's diff."""
    n, wt, ledger = ledger_file
    fused.checked("1", fused.script("ledger-growth.sh"), "record-existing", ledger, cwd=wt)
    pr_finish.answered("1", "git", "add", added(n), cwd=wt)
    pr_finish.answered("1", "git", "commit", "-m",
                       "chore: record the steps the ledger grew before its record (#%s)" % n, cwd=wt)


def resuming(resume, text, step, stray):
    """Sub-step 4's mark and comment: the resume event, then, only when preflight's reset discarded stray work, the
    Resuming comment, its note naming the step and that work."""
    n, wt = resume.n, resume.wt
    current = fused.checked(SUBSTEP_4, fused.script("ledger-steps.sh"), "current-or-last-done", cwd=wt,
                            stdin=text).strip()
    fused.mark(SUBSTEP_4, wt, n, current, "resume")
    if not stray:
        return
    note = "Resuming at: %s\n" % step if step else "Resuming: every step is checked.\n"
    note += ("\nThe reset discarded this stray work, seen by no verifier and now gone: %s\n"
             % ", ".join("`%s`" % path for path in stray))
    with open(os.path.join(wt, NOTE), "w") as f:
        f.write(note)
    fused.checked(SUBSTEP_4, fused.script("comment.sh"), n, "resuming", "--note-file", NOTE, cwd=wt)


def unserved(n, wt, text):
    """Sub-step 3's judgement: an acceptance criterion unticked in the spec that no ledger step's ⟦criterion k⟧
    serves stops it, since planning it is the conductor's."""
    import issue_body
    import ledger as ledger_module
    try:
        with open(os.path.join(wt, SPEC % n)) as f:
            spec = f.read()
    except OSError as error:
        raise fused.Stop("3", "no " + SPEC % n, 2) from error
    served = {step.criterion for step in ledger_module.ledger_steps(text)}
    for k, (_, line) in enumerate(issue_body.criteria(spec), 1):
        if ledger_module.STEP_RE.fullmatch(line).group(2) == " " and str(k) not in served:
            raise fused.Stop("3", "criterion %d no ledger step serves" % k, 1)


def pr_url(wt):
    """The open PR the branch already has, read off the branch, never remembered."""
    branch = pr_finish.answered(SUBSTEP_4, "git", "branch", "--show-current", cwd=wt).strip()
    url = pr_finish.gh_answered(SUBSTEP_4, "api", github.head_pulls_path(branch), "-q", github.FIRST_PULL_URL,
                                wt=wt).strip()
    if not url:
        raise fused.Stop(SUBSTEP_4, "no open PR for " + branch, 1)
    return url


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
