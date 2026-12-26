"""green-half.sh's computation, run in-process: a step's Green half on the PASS path (SKILL.md *Green*, sub-steps
1-3), made in one call after a clean red-half.sh (PRD 027.5)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import shlex
import sys

import event_log
import fused
import fused_step
import github
import github_queue
import graded_file
import ledger
import pinned_scripts
import plan_publish
import replaces_case
import run_dir
import run_line
from ledger import handed_out

NAME = "green-half"
USAGE = "usage: green-half.sh <n>"
SPEC = ".tdd/issue-%s-spec.md"
LEDGER = run_dir.ledger("", "%s")
COPIED_CODE = "copied-code.sh"

# The $S/ scripts this call makes, in the order each is first made (git and gh aside); unit/test_green_half.py fails
# when one is a script SKILL.md's Green section does not name, save two it exempts by name (FC19).
CALLS = ("build-develop-prompt.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh", "run-leaf.sh",
         "wait-leaf.sh", "step-cost.sh", "step-budget.sh", "extract-result.sh", "suite-reported.sh",
         "tests-frozen.sh", COPIED_CODE, "event.sh", "timed-test-run.sh", "affected-suites.sh",
         "run-verdict.sh", "comment.sh", "graded-changed.sh", "grade-prose.sh", "tick-ledger.sh",
         "push-branch.sh", "pr-body.sh")


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER, SPEC)
    if given is None:
        return 2
    settled, wt = given
    step = fused_step.first_step(wt, n, handed_out)
    if step is None:
        sys.stderr.write("green-half.sh: no open step in %s\n" % (LEDGER % n))
        return 2
    here = fused_step.StageRun(NAME, wt, n)
    red = fused_step.record(here, step)
    if red is None:
        return 1
    if replaces_case.is_replaces_case_step(step) or ledger.has_kind(step, "⟦ci-repair⟧"):
        sys.stderr.write("green-half.sh: a step its prose runs: %s\n" % step)
        return 2
    values = {"test_path": red["test_path"], "target_test": red["target_test"]}
    resumed = fused.load_wait(wt, n, NAME, step)
    if resumed is not None and red_redone(wt, n, step):
        resumed = None
    ctx = fused_step.StepRun(n, wt, step, values)
    if resumed is None:
        at = develop(ctx, settled)
    else:
        at = resumed[0]
        values.update(resumed[1])  # a revise.sh re-save carries `revised` (PRD 038.9 RVS5)
    if at == "develop-green":
        waited(ctx, "1", "develop-green")
        at = verify(ctx, settled)
    if at == "verdict-green":
        waited(ctx, "2", "verdict-green")
    return finish(ctx, settled)


def red_redone(wt, n, step):
    """True when a red-setup of <step> was recorded after the green half's wait record was written."""
    written = os.path.getmtime(fused.wait_record(wt, n, NAME))
    return any(e.get("step") == step and e["ts"] > written
               for e in event_log.events(wt, "red-setup"))


def waited(ctx, where, name):
    """A leaf's wait, then the step's cost check (RH4); a leaf's 1 or 2 stops it at <where> before that check, which
    the conductor's prose then makes."""
    n, wt, step, _ = ctx
    code = fused.wait(wt, n, NAME, name, rejected_step=step)
    if code != 0:
        raise fused.Stop(where, "wait-leaf.sh %s exit %d" % (name, code), code)
    fused_step.cost_check(wt, step)


def develop(ctx, settled):
    """Green 1's launch (GH2): the green prompt from the Red values and the fast tier, no owed cases."""
    n, wt, step, values = ctx
    fast = settled["fast_cmd"]
    fused.checked("1", fused.script("build-develop-prompt.sh"), "green", SPEC % n, step, fast, values["test_path"],
                  values["target_test"], fast, cwd=wt, out=".tdd/develop-green.prompt")
    fused.launch("1", wt, "develop-green", "run-leaf.sh", ".tdd/develop-green.prompt", "--permission-mode",
                 "bypassPermissions", env=fused.step_env(n, step, VERI_TEST_CMD=fast), out=".tdd/develop-green.out",
                 err=".tdd/develop-green.err")
    fused.save_wait(wt, n, NAME, "develop-green", values)
    return "develop-green"


# The report lines that route a Green elsewhere (GH4): the conductor's routes, never this call's.
ROUTES = ("WRONG_TEST", "SUPERSEDED", "SPLIT", "TIDY_FIRST")


def verify(ctx, settled):
    """Green 1's checks, then Green 2's verifier (GH3-GH6): the route lines first, since a split or wrong-test report
    carries no SUITE: line by design, then suite-reported.sh and the two frozen-test checks, then verdict-green, or its
    recorded skip with `green` switched off. The leaf it launched, or None."""
    n, wt, step, values = ctx
    got = fused.report("1", wt, ".tdd/develop-green.out", *ROUTES)
    for key in ROUTES:
        if got[key] is not None:
            raise fused.Stop("1", "%s: %s" % (key, got[key]), 1)
    fused.checked("1", fused.script("suite-reported.sh"), "develop-green", cwd=wt, err=".tdd/suite-reported.err")
    fused.checked("1", fused.script("tests-frozen.sh"), "check", "--step", step, cwd=wt)
    excepted = [arg for case in rerouted_cases(wt, step) for arg in ("--except", case)]
    fused.checked("1", fused.script("tests-frozen.sh"), "check-earlier", LEDGER % n, "--step", step, *excepted, cwd=wt)
    if ledger.has_kind(step, ledger.REPLACEMENT_MARK):
        refuse_copied(n, wt, step, values)
    if fused_step.verify_switched_off(wt, n, "green"):
        fused.mark("2", wt, n, step, "verify-green-skipped", "reason=switched-off")
        with open(os.path.join(wt, ".tdd", "verdict-green.exit"), "w") as f:
            f.write("skipped\n")
        return None
    launch_verdict("2", ctx, settled)
    fused.save_wait(wt, n, NAME, "verdict-green", values)
    return "verdict-green"


def refuse_copied(n, wt, step, values):
    """copied-code.sh's exit 1 as verify-green's REJECT, left with a rejected record at `copied-code.sh`."""
    args = (fused.script(COPIED_CODE), n)
    code, copied, _ = fused.call(*args, cwd=wt)
    if code == 2:
        raise fused.Stop("2", fused.shown(*args) + " exit 2", code)
    if code != 1:
        return
    leave_reject(wt, copied)
    fused.save_wait(wt, n, NAME + "-rejected", COPIED_CODE, values, step=step)
    raise fused.Stop("2", COPIED_CODE + " exit 1", 1)


def leave_reject(wt, reason):
    """A REJECT left as verify-green's: `.tdd/verdict-green.exit` holding 1, <reason> in `.tdd/verify-green.reason`."""
    with open(os.path.join(wt, ".tdd", "verdict-green.exit"), "w") as f:
        f.write("1\n")
    with open(os.path.join(wt, ".tdd", "verify-green.reason"), "w") as f:
        f.write(reason)


def rerouted_cases(wt, step):
    """The cases the step's reroute events name, once each, in journal order. An event's `case` is the route's
    cases joined by spaces, each shell-quoted (reroute.py writes `case=<rest>`), so each is split into its cases:
    tests-frozen.sh matches each `--except` exactly, and one `--except "a b"` exempts neither."""
    named = [e.get("case") or "" for e in event_log.events(wt, "reroute", skip_unreadable=True)
             if e.get("step") == step]
    return list(dict.fromkeys(case for field in named for case in shlex.split(field)))


def launch_verdict(where, ctx, settled):
    """verdict-green's launch, stopping at <where>: the one set of run-verdict.sh arguments green-half.sh and
    revise.sh's re-verify share (PRD 038.9 RVS13)."""
    n, wt, step, values = ctx
    fast = settled["fast_cmd"]
    branch_base = fused_step.branch_base(where, wt, n)
    run_ahead(ctx, settled, branch_base)
    fused.launch(where, wt, "verdict-green", "run-verdict.sh", "--step", step, "--fast-cmd", fast,
                 "--branch-base", branch_base, "green", SPEC % n,
                 values["test_path"], values["target_test"], env=fused.step_env(n, step, VERI_TEST_CMD=fast),
                 out=".tdd/verify-green.reason", err=".tdd/verify-green.err")


def run_ahead(ctx, settled, branch_base):
    """verify-green's fast and `changed` runs made first, on the worktree, outside any leaf (#4860), so the
    verifier's identical runs find timed-test-run.sh's green record instead of rerunning: develop-green's own records
    are dropped when it exits, since no record a developer leaf leaves is trusted. Each is a best effort, its output
    in a `.tdd/` file: a non-zero exit, a failed affected-suites.sh or a command it cannot build only leaves the
    verifier to make the run itself, so none stops the half."""
    n, wt, step, _ = ctx
    fast = settled["fast_cmd"]
    env = fused.step_env(n, step, VERI_TEST_CMD=fast)
    _quietly(wt, env, ".tdd/green-pre-run-fast.out", ("timed-test-run.sh", "fast", "", *run_line.argv(fast)))
    code, out = _quietly(wt, env, ".tdd/green-pre-run-affected.out", ("affected-suites.sh", "HEAD"))
    paths = [line for line in out.splitlines() if line.strip()] if code == 0 else []
    command = changed_command(wt, branch_base, paths) if paths else None
    if command:
        _quietly(wt, env, ".tdd/green-pre-run-changed.out", ("timed-test-run.sh", "changed", " ".join(paths), *command))
    pinned_scripts.hand_to_leaf_user(wt)


def changed_command(wt, branch_base, paths):
    """The argv a leaf's `changed` run over <paths> is, from the run line its prompt is given (run_line.run_lines),
    or None when the project declares no test command or the branch base does not resolve."""
    try:
        line, _ = run_line.run_lines(wt, branch_base)
    except run_line.BaseUnresolved:
        return None
    if line == run_line.UNDECLARED:
        return None
    joined = " ".join(paths) if line in run_line.OWN else shlex.join(paths)
    return run_line.argv(os.fsdecode(line).replace("<those paths>", joined))


def _quietly(wt, env, out, command):
    """(code, the file's text) of one best-effort call whose stdout goes to <out> under <wt>; (2, "") when it
    cannot start."""
    name, *args = command
    try:
        code, _, _ = fused.call(fused.script(name), *args, cwd=wt, env=env, out=out)
    except OSError:
        return 2, ""
    try:
        with open(os.path.join(wt, out), errors="surrogateescape") as f:
            return code, f.read()
    except OSError:
        return code, ""


def finish(ctx, settled):
    """Green 3 on a PASS (GH7-GH12): both comments, the graded check, the frozen tests once more, the atomic
    tick-and-commit (ADR-0007), the push, the PR body, the stop ask, and the settled file."""
    n, wt, step, values = ctx
    fused.checked("3", fused.script("comment.sh"), n, "green", cwd=wt)
    if not values.get("revised"):  # revise.sh posted verify-revised in its place
        fused.checked("3", fused.script("comment.sh"), n, "verify-green", cwd=wt)
    base = fused.checked("3", "git", "log", "-1", "--format=%H", "--", LEDGER % n, cwd=wt).strip()
    twin = graded_twin(step)
    code, printed, _ = fused.call(fused.script("graded-changed.sh"), base, cwd=wt)
    if code == 1 and twin and printed.splitlines() == [twin]:
        grade(wt, twin)
    elif code != 0:
        raise fused.Stop("3", "graded-changed.sh %s exit %d" % (base, code), code)
    fused.checked("3", fused.script("tests-frozen.sh"), "check", "--step", step, cwd=wt)
    fused.checked("3", fused.script("tick-ledger.sh"), "--refactor-pending", LEDGER % n, step, cwd=wt)
    fused.checked("3", "git", "add", "-A", cwd=wt)
    fused.checked("3", "git", "commit", "-m", "%s: %s (#%s)" % (kind(wt, n), fused_step.summary(step), n), cwd=wt)
    green_sha = fused.checked("3", "git", "rev-parse", "HEAD", cwd=wt).strip()
    fused.record_green("3", n, wt, settled["fast_cmd"], settled.get("full_cmd", ""))
    fused.checked("3", fused.script("push-branch.sh"), cwd=wt)
    pr_body(n, wt, step)
    code, said, _ = fused.call(fused.script("stop-requested.sh"), cwd=wt)
    if code != 3:
        raise fused.Stop("3", "stop-requested.sh exit %d%s" % (code, " " + said.strip() if said.strip() else ""), code)
    return fused.settle(wt, n, NAME, ["step=" + step, "green_sha=" + green_sha, "test_path=" + values["test_path"]])


def grade(wt, twin):
    """grade-prose.sh on a graded-twin step's unit: its REJECT (exit 1) is left as verify-green's,
    `.tdd/verdict-green.exit` holding 1 and the grader's output in `.tdd/verify-green.reason`, so the step goes round
    the revise loop; any other exit but 0 stops at 3 with it."""
    args = (fused.script("grade-prose.sh"), graded_file.requirements_beside(twin), twin)
    code, out, _ = fused.call(*args, cwd=wt)
    if code == 1:
        leave_reject(wt, out)
    if code != 0:
        raise fused.Stop("3", fused.shown(*args, cwd=wt) + " exit " + str(code), code)


def graded_twin(step):
    """The unit a step's `⟦graded-twin: <unit>⟧` mark names, or None."""
    found = re.search(r"⟦graded-twin: ([^⟧]+)⟧", step)
    return found.group(1).strip() if found else None


def kind(wt, n):
    """`fix` when the spec holds the `## Bug` section capture-spec.sh writes for a bug issue, else `feat` (GH9)."""
    with open(os.path.join(wt, SPEC % n), encoding="utf-8", errors="replace") as f:
        return "fix" if "## Bug" in f.read().splitlines() else "feat"


def pr_body(n, wt, step):
    """Green 3's PR body, unless GitHub is down (#4803): asked up front (`.tdd/github-outage` in the main working tree,
    else github-status.sh's read), a down GitHub skips the PR read and the body outright, and a read or write that
    gets no answer during an incident begun after that is skipped too; either marks `pr-body-deferred`, and the next
    answered refresh rewrites the whole body, since it is counted afresh."""
    top = github_queue.root(wt)
    if top is not None and github_queue.down(top):
        return fused.mark("3", wt, n, step, "pr-body-deferred")
    try:
        refresh(n, wt)
    except fused.Stop as stop:
        if stop.code != 2 or top is None or not github_queue.incident():
            raise
        fused.mark("3", wt, n, step, "pr-body-deferred")


def refresh(n, wt):
    """Green 3's PR body, `<done> of <total>` counted from the ticked ledger, on the PR read from the branch as
    RESUME.md sub-step 4 reads it (GH10)."""
    branch = fused.checked("3", "git", "branch", "--show-current", cwd=wt).strip()
    url = plan_publish.gh("3", "api", github.head_pulls_path(branch), "-q", github.FIRST_PULL_URL, wt=wt).strip()
    if not url:
        raise fused.Stop("3", "no PR for " + branch, 2)
    with open(os.path.join(wt, LEDGER % n), encoding="utf-8", errors="surrogateescape") as f:
        records = ledger.ledger_steps(f.read())
    body = ".tdd/green-half-pr-body.md"
    with open(os.path.join(wt, body), "w") as f:
        f.write("Closes #%s — work in progress: %d of %d steps done. The ledger %s is the source of truth.\n"
                % (n, len([r for r in records if r.state == "done"]), len(records), LEDGER % n))
    fused.checked("3", fused.script("pr-body.sh"), url.rstrip("/").rsplit("/", 1)[-1], body, cwd=wt)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
