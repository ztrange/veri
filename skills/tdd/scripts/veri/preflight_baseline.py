"""preflight's baseline suite tiers and the settled lines it prints once they pass."""
import json
import math
import os
import sys
import time
from dataclasses import dataclass

import github_outage
import journal_files
import restart_marker
import run_dir
import tunables
from ci_on_pr import WORKFLOWS, trigger_lines, workflow_files, workflow_reference
from preflight_support import (
    CARRIED,
    Job,
    call,
    carried_lines,
    checked,
    detached,
    drop_pending,
    issue_body,
    leased_push,
    save_pending,
    script,
    stopped,
    wait_on,
)

BASELINE_FULL_TIER = script("baseline-full-tier.sh")
FAST_JOB = "preflight-fast-"
FULL_JOB = "preflight-full-"
REV_PARSE = "rev-parse"
HEAD_TREE = "HEAD^{tree}"
TIER_FLAG = "--tier"
ISSUE_FLAG = "--issue"
ALL_TIER = "all"
ONE_FILE_TIER = "one test file"


@dataclass(frozen=True)
class Launch:
    """What one preflight hands its baseline; `fast` and `body_file` are None when it resumes a wait."""
    n: str
    wt: str
    fast: str
    body_file: str
    detect: str
    env: dict


@dataclass(frozen=True)
class Settled:
    """What a passed baseline settles for preflight's printed lines."""
    baseline: int
    full: str
    fast: str
    alone: str
    reused: int
    full_secs: int


@dataclass
class Tiers:
    """One preflight's baseline: what both tiers are run with, and what starting them found."""
    n: str
    wt: str
    env: dict
    detect: str
    fast: str
    full: str = None
    alone: str = None
    baseline: int = 0
    began: float = None
    reused: int = None
    code: int = None


def recorded_green(launch):
    """Whether this machine records a green baseline of the tree under test with these commands."""
    n, wt, fast, body_file, detect = launch.n, launch.wt, launch.fast, launch.body_file, launch.detect
    tree = call("git", REV_PARSE, HEAD_TREE, cwd=wt)[1].strip()
    full = checked(3, detect, TIER_FLAG, ALL_TIER, ISSUE_FLAG, body_file, wt, cwd=wt).strip()
    out = call(BASELINE_FULL_TIER, "--green", n, tree, fast, full, cwd=wt)[1]
    return out.strip() == "skip"


def push_workflow_name(wt):
    """The one workflow triggered on `push`, as `gh run list --workflow` names it; None when none or more than one is,
    since a green run of another workflow would not vouch for the tree's tests."""
    named = []
    for file in workflow_files(wt):
        with open(os.path.join(wt, WORKFLOWS, file)) as workflow:
            text = workflow.read()
        if any("push" in line for line in trigger_lines(text)):
            named.append(workflow_reference(text, file))
    return named[0] if len(named) == 1 else None


def ci_green(wt):
    """Whether CI's workflow triggered on `push` concluded `success` on a `push` of the commit under test. A
    `pull_request` run reports the PR head's sha but tests the merge commit with its base, so it never vouches for this
    tree, and while the main working tree's .tdd/github-outage names Actions no run is read."""
    if "Actions" in (github_outage.components_named(run_dir.main_tree_from_files(wt)) or []):
        return False
    sha = call("git", REV_PARSE, "HEAD", cwd=wt)[1].strip()
    workflow = push_workflow_name(wt)
    if workflow is None:
        return False
    code, out, _ = call("gh", "run", "list", "--workflow", workflow, "--event", "push", "--commit", sha, "--limit", "1",
                        "--json", "headSha,status,conclusion,event", cwd=wt)
    if code != 0:
        return False
    try:
        latest = json.loads(out)[0]
        return ((latest["headSha"], latest["status"], latest["conclusion"], latest["event"])
                == (sha, "completed", "success", "push"))
    except (ValueError, LookupError, TypeError):
        return False


def start_fast(launch):
    n, wt, fast, body_file, detect, env = (
        launch.n, launch.wt, launch.fast, launch.body_file, launch.detect, launch.env)
    alone = checked(3, detect, TIER_FLAG, ONE_FILE_TIER, ISSUE_FLAG, body_file, wt, cwd=wt).strip()
    fast_began = time.monotonic()
    code = detached(FAST_JOB + n, fast, Job(wt, env, alone), started=lambda: save_pending(wt, n, "fast", fast, alone))
    return fast_began, code, alone


def refused_wait(code, env):
    if code == 1 and "NODE_OPTIONS" in os.environ and "NODE_OPTIONS" not in env:
        sys.stderr.write("preflight: the baseline is red and leaves are not given NODE_OPTIONS; if the suite needs it,"
                         " name it in VERI_LEAF_ENV\n")
    return stopped(3, "detach-command.sh wait", code)


def start_full(tiers, body_file, fast_began, code):
    """`tiers` with its full tier started or its time reused, else the exit code preflight stops with."""
    n, wt = tiers.n, tiers.wt
    if code == 3:
        sys.stdout.write("waiting on %s%s\n" % (FAST_JOB, n))
        return 3
    drop_pending(wt, n)
    if code != 0:
        return refused_wait(code, tiers.env)
    tiers.baseline = 0 if fast_began is None else math.ceil(time.monotonic() - fast_began)
    if CARRIED.get("rebased_from"):
        leased_push(wt, CARRIED["rebased_from"])
    if body_file is None:
        body_file = issue_body(n, wt)
    tiers.full = checked(3, tiers.detect, TIER_FLAG, ALL_TIER, ISSUE_FLAG, body_file, wt, cwd=wt).strip()
    verdict = checked(3, BASELINE_FULL_TIER, n, tiers.full, cwd=wt)
    if tiers.alone is None:
        tiers.alone = checked(3, tiers.detect, TIER_FLAG, ONE_FILE_TIER, ISSUE_FLAG, body_file, wt, cwd=wt).strip()
    tiers.began = time.monotonic()
    if verdict.split()[:1] == ["reuse"]:
        tiers.reused = int(verdict.split()[1])
    else:
        tiers.code = detached(FULL_JOB + n, tiers.full, Job(wt, tiers.env, tiers.alone), started=lambda: save_pending(
            wt, n, "full", str(tiers.baseline), tiers.full, tiers.fast, tiers.alone))
    return tiers


def full_result(tiers):
    """(0, the full tier's seconds) once it passed or its time was reused; else (the exit code preflight stops with,
    None)."""
    if tiers.reused is not None:
        return 0, tiers.reused
    if tiers.code == 3:
        sys.stdout.write("waiting on %s%s\n" % (FULL_JOB, tiers.n))
        return 3, None
    drop_pending(tiers.wt, tiers.n)
    if tiers.code != 0:
        return refused_wait(tiers.code, tiers.env), None
    checked(3, script("full-tier-time.sh"), "--record", str(int(time.monotonic() - tiers.began)), tiers.full,
            cwd=tiers.wt)
    return 0, math.ceil(time.monotonic() - tiers.began)


def checked_models(wt):
    """Steps 5 and 6: the tunables and budgets checked, then the leaf models; the exit code preflight stops with, else
    the models of develop-red, revise-green and verify-green."""
    for args in (("0",), ("--issue", "0")):
        checked(5, script("refactor-budget.sh"), *args, cwd=wt, ok=(0, 3))
    if "plan" in tunables.read("VERI_SKIP_VERIFY").replace(",", " ").split():
        return stopped(5, "VERI_SKIP_VERIFY", 2)
    effort = tunables.get("VERI_EFFORT_VERIFIER")
    if effort and not tunables.parses("VERI_EFFORT_VERIFIER", effort):
        return stopped(5, "VERI_EFFORT_VERIFIER", 2)
    if not tunables.get("VERI_QUALITY_REPAIRS").isdigit():
        return stopped(5, "VERI_QUALITY_REPAIRS", 2)
    checked(5, script("step-budget.sh"), cwd=wt)
    checked(5, script("adjudicate.sh"), "--check-budget", cwd=wt)
    return [checked(6, script("leaf-model.sh"), leaf, cwd=wt).strip()
            for leaf in ("develop-red", "revise-green", "verify-green")]


def finish(n, wt, settled):
    baseline, full, fast, alone, reused, full_secs = (
        settled.baseline, settled.full, settled.fast, settled.alone, settled.reused, settled.full_secs)
    branch = checked(4, "gh", "api", "repos/{owner}/{repo}", "-q", ".default_branch", cwd=wt)
    models = checked_models(wt)
    if isinstance(models, int):
        return models
    timeout = checked(7, script("leaf-timeout.sh"), str(baseline), "--full", str(full_secs),
                      *(("--reused",) if reused is not None else ()), cwd=wt)
    lines = ["worktree=" + wt, "fast_cmd=" + fast, "full_cmd=" + full, "alone_cmd=" + alone,
             "baseline=%d" % baseline, "full=%d" % full_secs,
             "full_tier_mode=" + ("reuse" if reused is not None else "run"),
             "default_branch=" + branch.strip(), "model_develop_red=" + models[0],
             "model_revise_green=" + models[1], "model_verify_green=" + models[2], "timeout=" + timeout.strip(),
             "run=" + CARRIED["run"], *carried_lines()]
    text = "\n".join(lines) + "\n"
    with open(run_dir.issue_file(wt, n, run_dir.PREFLIGHT_SUFFIX), "w") as f:
        f.write(text)
    sys.stdout.write(text)
    return 0


def verified_relaunch(n, wt):
    """The marked sha when it is HEAD and the journal holds a verify-green PASS on HEAD's tree, else None."""
    marked = restart_marker.sha(wt)
    if not marked or call("git", REV_PARSE, "HEAD", cwd=wt)[1].strip() != marked:
        return None
    tree = call("git", REV_PARSE, HEAD_TREE, cwd=wt)[1].strip()
    journal = journal_files.journal_path(run_dir.main_tree_from_files(wt), n)
    try:
        with open(journal) as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    for line in lines:
        seen = json.loads(line)
        if (seen.get("event"), seen.get("verdict"), seen.get("name"), seen.get("tree")) == (
                "verdict", "PASS", "verify-green", tree):
            return marked
    return None


def baseline_suite(launch, saved, got):
    """Stage `baseline`: the fast tier, then the full tier (or its reused time), from wherever a waiting preflight left
    them; 0 with `got` filled once both passed, else the exit code preflight stops with (3: still waiting)."""
    n, wt, detect = launch.n, launch.wt, launch.detect
    marked = verified_relaunch(n, wt) if saved is None else None
    if marked:
        sys.stdout.write("baseline: skip (relaunch at %s)\n" % marked)
        checked(3, script("event.sh"), "baseline-skipped", "sha=" + marked, cwd=wt,
                env=tunables.with_values(VERI_ISSUE=n, VERI_ACTOR="conductor"))
        body_file = launch.body_file or issue_body(n, wt)
        full = checked(3, detect, TIER_FLAG, ALL_TIER, ISSUE_FLAG, body_file, wt, cwd=wt).strip()
        alone = checked(3, detect, TIER_FLAG, ONE_FILE_TIER, ISSUE_FLAG, body_file, wt, cwd=wt).strip()
        got.update(baseline=0, full=full, fast=launch.fast, alone=alone, reused=None, full_secs=0)
        return 0
    if saved is not None:
        tiers = resumed_tiers(launch, saved)
    else:
        tiers = fresh_tiers(launch)
    if isinstance(tiers, int):
        return tiers
    code, full_secs = full_result(tiers)
    got.update(baseline=tiers.baseline, full=tiers.full, fast=tiers.fast, alone=tiers.alone, reused=tiers.reused,
               full_secs=full_secs)
    # Only a baseline whose fast tier ran green, in this call or one a wait carried over, is recorded: one skipped on
    # CI's word or the record's never is, even once its full tier is waited on to green.
    if code == 0 and CARRIED.get("fast_ran"):
        tree = call("git", REV_PARSE, HEAD_TREE, cwd=wt)[1].strip()
        call(BASELINE_FULL_TIER, "--record-green", n, tree, tiers.fast, tiers.full, cwd=wt)
    return code


def resumed_tiers(launch, saved):
    """The tiers a waiting preflight saved: its full tier waited on, or its fast tier waited on and the full tier
    started after it; a `Tiers`, else the exit code preflight stops with."""
    n, wt, detect, env = launch.n, launch.wt, launch.detect, launch.env
    if saved[0] == "full":
        baseline, full, fast, alone = int(saved[1]), saved[2], saved[3], saved[4]
        began = time.monotonic()
        return Tiers(n, wt, env, detect, fast, full, alone, baseline, began,
                     code=wait_on(FULL_JOB + n, wt, env, alone))
    fast = saved[1]
    fast_began = time.monotonic()
    alone = saved[2]
    code = wait_on(FAST_JOB + n, wt, env, alone)
    CARRIED["fast_ran"] = code == 0
    return start_full(Tiers(n, wt, env, detect, fast), None, fast_began, code)


def fresh_tiers(launch):
    """A fresh launch's tiers: the fast tier skipped on a recorded green or CI's word, else started, then the full tier
    started after it; a `Tiers`, else the exit code preflight stops with."""
    n, wt, fast, body_file, detect, env = (
        launch.n, launch.wt, launch.fast, launch.body_file, launch.detect, launch.env)
    if recorded_green(launch) or ci_green(wt):
        fast_began, code, alone = None, 0, None
    else:
        fast_began, code, alone = start_fast(launch)
        CARRIED["fast_ran"] = code == 0
    return start_full(Tiers(n, wt, env, detect, fast, alone=alone), body_file, fast_began, code)
