"""plan-publish.sh's computation, run in-process: SKILL.md step 2's fixed tail once the plan is written (sub-steps 2-4,
step 2b, and step 2c up to its PASS branch), made in one call (PRD 027.3)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import contextlib
import json
import math
import os
import sys
import time

import fused
import fused_step
import github
import github_outage
import ledger as ledgers
import pr_body
import run_dir
import run_start
import tunables

USAGE = "usage: plan-publish.sh <n> <title-file>"

# The $S/ scripts this call makes, in the order each is first made (git and gh aside); unit/test_plan_publish.py fails
# when one is a script SKILL.md steps 2, 2b and 2c do not name, save two it exempts by name (FC19).
CALLS = ("scope-check.sh", "ledger-steps.sh", "push-branch.sh", "stack-branch.sh", "event.sh", "comment.sh",
         "refresh-spec.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh", "run-verdict.sh", "wait-leaf.sh")
Here = collections.namedtuple("Here", "n wt settled")
DraftPr = collections.namedtuple("DraftPr", "title k branch")
LEDGER_STEP, PR_STEP, VERDICT_STEP = "2.2", "2.3", "2c"


def inputs(n, title_file):
    """(settled preflight values, title) once every input file is readable; else None, each missing one named on
    stderr."""
    missing = []
    try:
        settled = fused.read_settled(run_start.preflight_file(n))
    except OSError:
        settled = None
        missing.append(".tdd/issue-%s-preflight" % n)
    if settled is not None and not os.path.exists(run_dir.ledger(settled.get("worktree", ""), n)):
        missing.append(os.path.relpath(run_dir.ledger(".", n)))
    try:
        with open(title_file) as f:
            title = f.read().strip()
    except OSError:
        title = None
        missing.append(title_file)
    for name in missing:
        sys.stderr.write("plan-publish.sh: no %s\n" % name)
    return None if missing else (settled, title)


def main(argv):
    if len(argv) != 2 or not argv[0].isdigit():
        sys.stderr.write(USAGE + "\n")
        return 2
    n, title_file = argv
    given = inputs(n, title_file)
    if given is None:
        return 2
    settled, title = given
    return fused.entry([n], "plan-publish.sh", lambda number: run(number, settled, title))


def gh_call(*args, wt):
    """One gh call, printed, bounded by VERI_GH_TIMEOUT and redacted as every gh call of veri's is: (code, stdout,
    stderr, the call's label)."""
    code, out, err = fused.call("gh", *args, cwd=wt, run=github.bounded)
    return code, out, err, fused.label("gh", *args)


def gh(where, *args, wt):
    """gh_call, raising a Stop at <where> on any exit but 0; its stdout otherwise."""
    code, out, err, shown = gh_call(*args, wt=wt)
    if code != 0:
        raise fused.Stop(where, shown + " exit %d" % code, code, err)
    return out


def event(wt, n, *fields):
    where = LEDGER_STEP if "stage=plan" in fields else PR_STEP
    fused.checked(where, fused.script("event.sh"), *fields, cwd=wt, env=tunables.with_values(VERI_ISSUE=n))


def run(n, settled, title):
    wt = settled["worktree"]
    here = Here(n, wt, settled)
    waited = load_wait(wt, n)
    if waited is not None:
        lines, leaf = waited
        if leaf == LEGACY_LOOK:
            return legacy_outcome(here, lines)
        return verdict(n, wt, lines) if leaf == LEAF else legacy_look(here, lines)
    ledger = os.path.relpath(run_dir.ledger(".", n))
    plan_sha, k, texts = commit_plan(n, wt, ledger)
    fused.checked(PR_STEP, fused.script("push-branch.sh"), cwd=wt)
    branch = fused.checked(PR_STEP, "git", "branch", "--show-current", cwd=wt).strip()
    pr_url = draft_pr(here, DraftPr(title, k, branch))
    fused.checked("2.4", fused.script("comment.sh"), n, "plan", cwd=wt)
    gh("2b", "api", "repos/{owner}/{repo}/issues/%s/comments" % n,
       "-f", "body=" + github.published(start_comment(n, k, branch)), wt=wt)
    refresh_spec(n, wt)
    lines = ["plan_sha=" + plan_sha, "steps=%d" % k, "pr_url=" + pr_url,
             "pr_number=" + pr_url.rstrip("/").rsplit("/", 1)[-1]]
    if not os.path.exists(run_dir.issue_file(wt, n, "-legacy")) and not all(
            ledgers.has_kind(text, ledgers.DIFF_CHECKED_MARK) or ledgers.is_skill_edit(text)
            or ledgers.is_go_red(text) for text in texts):
        launch_develop_legacy(here, ledger)
        save_wait(wt, n, LEGACY_LEAF, lines)
        return legacy_look(here, lines)
    return verify_plan(here, lines)


def wait_record(wt, n):
    return run_dir.issue_file(wt, n, "-plan-publish-wait")


def save_wait(wt, n, leaf, lines):
    """Record the launched <leaf>'s wait: the conductor it runs under (FC7) and the lines settled so far, so a second
    call only waits again (FC6)."""
    with open(wait_record(wt, n), "w") as f:
        json.dump({"conductor": fused.conductor(wt), "leaf": leaf, "lines": lines}, f)


def load_wait(wt, n):
    """(settled lines, waited leaf) as a first call recorded them before its wait ran out; None when there is no
    usable record. A record another conductor wrote is removed: its leaf is a dead run's (FC7)."""
    try:
        with open(wait_record(wt, n)) as f:
            record = json.load(f)
        lines, leaf, theirs = record["lines"], record["leaf"], record.get("conductor")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if theirs != fused.conductor(wt):
        os.remove(wait_record(wt, n))
        return None
    return lines, leaf


SPEC = ".tdd/issue-%s-spec.md"
LEAF = "verdict-plan"
LEGACY_LEAF = "develop-legacy"
LEGACY_LOOK = "legacy-functions"


def refresh_spec(n, wt):
    """Step 2c's refresh before the launch: 0, 2 and 3 go on; 1, a changed criteria count, stops it (PT6)."""
    fused.checked(VERDICT_STEP, fused.script("refresh-spec.sh"), n, SPEC % n, cwd=wt, ok=(0, 2, 3))


def launch(wt, leaf, *command, **kw):
    """One leaf under *Launching a leaf* (FC8): the stop check, the completion files cleared, then the detached
    supervise.sh running <command>."""
    code, out, _ = fused.call(fused.script("stop-requested.sh"), cwd=wt)
    mode = out.strip()
    if code not in (0, 3) or (code == 0 and mode != "at-ledger"):
        raise fused.Stop(VERDICT_STEP, "stop-requested.sh exit %d%s" % (code, " " + mode if mode else ""), code)
    for name in (leaf + ".exit", leaf + ".pid"):
        with contextlib.suppress(FileNotFoundError):
            os.remove(run_dir.run_file(wt, name))
    fused.checked(VERDICT_STEP, fused.script("detach-leaf.sh"), fused.script("supervise.sh"), leaf, *command,
                  cwd=wt, **kw)


def launch_develop_legacy(here, ledger):
    """The develop-legacy leaf, its prompt built with the all-tier command."""
    n, wt, settled = here
    prompt = ".tdd/%s.prompt" % LEGACY_LEAF
    fused.checked(VERDICT_STEP, fused.script("build-develop-prompt.sh"), "legacy", SPEC % n,
                  settled.get("full_cmd", ""), ledger, cwd=wt, out=prompt)
    launch(wt, LEGACY_LEAF, fused.script("run-leaf.sh"), prompt,
           env=tunables.with_values(VERI_ISSUE=n), out=".tdd/%s.out" % LEGACY_LEAF)


def legacy_look(here, lines):
    """Wait for develop-legacy, then start legacy-functions.sh detached, record its wait, and wait on it."""
    n, wt, _ = here
    wait_passed(wt, n, LEGACY_LEAF)
    fused.checked(VERDICT_STEP, fused.script("detach-command.sh"), "start", LEGACY_LOOK,
                  fused.script(LEGACY_LOOK + ".sh"), n, cwd=wt)
    save_wait(wt, n, LEGACY_LOOK, lines)
    return legacy_outcome(here, lines)


def legacy_outcome(here, lines):
    """Wait on the detached legacy-functions.sh: only its exit 3, no legacy function, goes on to verify-plan."""
    n, wt, _ = here
    name = LEGACY_LOOK + ".sh"
    code, out, _ = fused.call(fused.script("detach-command.sh"), "wait", LEGACY_LOOK, cwd=wt)
    fused.wait_over(code, LEGACY_LOOK, wait_record(wt, n))
    if code == 0:
        raise fused.Stop(VERDICT_STEP, name + " exit 0", code)
    answer = out.strip() or str(code)
    if code in (1, 2) and answer != "3":
        raise fused.Stop(VERDICT_STEP, name + " exit " + answer, 2)
    if code != 1:
        raise fused.Stop(VERDICT_STEP, "detach-command.sh wait %s exit %d" % (LEGACY_LOOK, code), code)
    return verify_plan(here, lines)


def verify_plan(here, lines):
    """Launch verdict-plan, record its wait, and wait on it."""
    n, wt, _ = here
    launch_verdict_plan(here)
    save_wait(wt, n, LEAF, lines)
    return verdict(n, wt, lines)


def launch_verdict_plan(here):
    """The verdict-plan leaf: step 2c's arguments, no --step, VERI_TEST_CMD the fast tier (PT7, FC9)."""
    n, wt, settled = here
    launch(wt, LEAF, fused.script("run-verdict.sh"), "--branch-base", fused_step.branch_base(VERDICT_STEP, wt, n),
           "plan", SPEC % n, os.path.relpath(run_dir.ledger(".", n)),
           env=tunables.with_values(VERI_TEST_CMD=settled["fast_cmd"], VERI_ISSUE=n),
           out=".tdd/verify-plan.reason", err=".tdd/verify-plan.err")


def wait_passed(wt, n, leaf):
    """fused.wait on <leaf>, stopping at 2c on any exit but 0."""
    code = fused.wait(wt, n, "plan-publish", leaf)
    if code != 0:
        raise fused.Stop(VERDICT_STEP, "wait-leaf.sh %s exit %d" % (leaf, code), code)


def verdict(n, wt, lines):
    """Wait for verdict-plan: 0 posts the verify-plan comment and settles <lines> with verify_plan=PASS; 1 or 2
    stops it before that comment."""
    wait_passed(wt, n, LEAF)
    fused.checked(VERDICT_STEP, fused.script("comment.sh"), n, "verify-plan", cwd=wt)
    return fused.settle(wt, n, "plan-publish", lines + ["verify_plan=PASS"])


def commit_plan(n, wt, ledger):
    """Step 2.2: the scope check, then the ledger, if changed, committed alone from a tree listing nothing
    else (PT1, PT2, PT8); (plan sha, step count, step texts)."""
    fused.checked(LEDGER_STEP, fused.script("scope-check.sh"), ledger, ".", cwd=wt)
    with open(os.path.join(wt, ledger)) as f:
        steps = fused.checked(LEDGER_STEP, fused.script("ledger-steps.sh"), cwd=wt, stdin=f.read())
    texts = [line.split("\t")[-1] for line in steps.splitlines() if line.strip()]
    k = len(texts)
    listed = fused.checked(LEDGER_STEP, "git", "status", "--porcelain", "--untracked-files=all",
                           cwd=wt).splitlines()
    if [line for line in listed if line[3:] != ledger]:
        raise fused.Stop(LEDGER_STEP, "tree-check", 1)
    if listed:
        fused.checked(LEDGER_STEP, "git", "add", ledger, cwd=wt)
        fused.checked(LEDGER_STEP, "git", "commit", "-m", "plan: scope #%s into %d steps (#%s)" % (n, k, n), cwd=wt)
    plan_sha = fused.checked(LEDGER_STEP, "git", "rev-parse", "HEAD", cwd=wt).strip()
    began = os.path.join(wt, ".tdd", "stage-plan.t")
    if os.path.exists(began):
        with open(began) as f:
            secs = int(time.time()) - int(f.read().strip() or 0)
        event(wt, n, "stage-end", "stage=plan", "status=0", "secs=%d" % secs)
        os.remove(began)
    return plan_sha, k, texts


def draft_pr(here, draft):
    """Step 2.3's draft PR, opened only when <draft>'s branch has none (PT4); its url."""
    n, wt, settled = here
    if github_outage.pull_requests_down(wt):
        return "issue#%s" % n
    found = gh(PR_STEP, "api", github.head_pulls_path(draft.branch), "-q", github.FIRST_PULL_URL, wt=wt).strip()
    if found:
        return found
    code, out, _ = fused.call(fused.script("stack-branch.sh"), cwd=wt)
    if code not in (0, 3):
        raise fused.Stop(PR_STEP, "stack-branch.sh exit %d" % code, code)
    base = out.strip() if code == 0 else settled["default_branch"]
    event(wt, n, "stage-start", "stage=draft-pr")
    began = time.monotonic()
    body = pr_body.draft_body(n, draft.k)
    code, out, _, shown = gh_call(*pr_body.draft_args(base, draft.branch, draft.title, body), wt=wt)
    event(wt, n, "stage-end", "stage=draft-pr", "status=%d" % code, "secs=%d" % math.ceil(time.monotonic() - began))
    if code != 0:
        raise fused.Stop(PR_STEP, shown + " exit %d" % code, code)
    return out.strip()


def start_comment(n, k, branch):
    """Step 2b's comment: the branch, the worktree (as `.tdd/wt/<n>`, never a local absolute path), the step count, and
    that each phase will be blind-verified."""
    return ("veri started on branch `%s`, worktree `.tdd/wt/%s`: %d steps planned. Each phase will be "
            "blind-verified." % (branch, n, k))


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
