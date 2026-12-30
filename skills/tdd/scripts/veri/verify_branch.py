"""verify-branch.sh's computation: the blind whole-branch verifier stage of the Draft PR step (PRD 040.1)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import re
import sys
from typing import NamedTuple

import branch_review
import detect_test_command
import fused
import fused_step
import github
import github_queue
import ledger
import parse_verdict
import refactor_candidates
import run_dir
import run_records
import tunables

LEAF = "verdict-branch"
OWNER = "verify-branch"
REASON = ".tdd/verify-branch.reason"
USAGE = "usage: verify-branch.sh <n>"
SUBJECT = "plan: verify-branch repair step"


def list_prefix(label):
    return re.compile(r"^\s*(?:(?:[-*]|[0-9]+[.)])\s+)?(?=`?%s:)" % label, re.IGNORECASE | re.ASCII)


UNPINNED_RE = list_prefix("unpinned")
MOVED_GAP_RE = list_prefix("moved_gap")


class BranchRun(NamedTuple):
    n: str
    wt: str
    settled: dict


def main(argv):
    if not argv:
        sys.stderr.write(USAGE + "\n")
        return 2
    n = argv[0]
    got = fused_step.inputs(OWNER, n, ".tdd/issue-%s-spec.md")
    if got is None:
        return 2
    settled, wt = got
    if fused_step.verify_switched_off(wt, n, "branch"):
        fused_step.skip_verdict("1", fused_step.StepRun(n, wt, "", {}), "branch")
        return 0
    tip = fused.checked("1", "git", "rev-parse", "HEAD", cwd=wt).strip()
    marker = os.path.join(wt, ".tdd/issue-%s-branch-verified" % n)
    if os.path.exists(marker) and open(marker).read().strip() == tip:
        return 0
    tip, halted = reviewed_tip(BranchRun(n, wt, settled), tip)
    if halted is not None:
        return halted
    record_moved_gaps(n, wt)
    with open(marker, "w") as f:
        f.write(tip + "\n")
    return 0


def reviewed_tip(run, tip):
    """(the tip that passed review, None), or (None, the stage's exit)."""
    passed = os.path.join(run.wt, ".tdd/issue-%s-branch-passed" % run.n)
    if os.path.exists(passed) and open(passed).read().strip() == tip:
        return tip, None
    code, halted = launch_and_wait(run)
    if halted is not None:
        return None, halted
    if code == 1:
        return None, repair(run.n, run.wt)
    if code != 0:
        return None, code
    tip = fused.checked("1", "git", "rev-parse", "HEAD", cwd=run.wt).strip()
    with open(passed, "w") as f:
        f.write(tip + "\n")
    return tip, None


def launch_and_wait(run):
    """(the leaf's code, None), or (None, the stage's exit) on a Stop or a Waiting."""
    try:
        if fused.load_wait(run.wt, run.n, OWNER) is None:
            branch_review.start_reviewer(run, LEAF, REASON)
            fused.save_wait(run.wt, run.n, OWNER, "1", [])
        return fused.wait(run.wt, run.n, OWNER, LEAF), None
    except fused.Stop as stop:
        return None, fused.stopped(stop)
    except fused.Waiting as waiting:
        sys.stdout.write("waiting on %s\n" % waiting.name)
        return None, 3


def repairs_spent(wt, base):
    _, log, _ = fused.run_script("git", "log", "--format=%s", base + "..HEAD", cwd=wt)
    return log.split("\n").count(SUBJECT)


def read_reason(wt):
    try:
        with open(os.path.join(wt, REASON), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def record_moved_gaps(n, wt):
    gaps = [MOVED_GAP_RE.sub("", line) for line in read_reason(wt).split("\n") if MOVED_GAP_RE.match(line)]
    gaps = [gap for gap in gaps if gap.split(":", 1)[1].strip().lower() not in ("none", "none.")]
    path = os.path.join(wt, ".tdd/issue-%s-moved-gaps.md" % n)
    if not gaps and not os.path.exists(path):
        return
    lane = tunables.lane_of(tunables.get("VERI_LABEL")) or "main"
    labels = ("legacy", "candidate", "filed-by:" + lane)
    title = "Replace the untested code #%s moved" % n
    named = holders(gaps, title, n)
    left = [gap for gap, number in zip(gaps, named, strict=True) if number is None]
    body = moved_gaps_body(n, wt, left) if left else "No untested code that #%s moved is left to list.\n" % n
    existing = github_queue.open_titled(title)
    filed = None
    with refactor_candidates.queued_on_rate_limit(title, body, labels, wt):
        if existing:
            filed = str(existing[0]["number"])
            github_queue.replace_body(filed, body)
        elif left:
            for label in labels:
                github.gh_label_ensure(label)
            filed = re.findall(r"\d+", github.gh_issue_create(title, body, *labels))[-1]
        github_queue.drop_issue(github_queue.root(wt), title)
    if gaps:
        with open(path, "w") as f:
            f.write("".join("%s | %s\n" % (gap, "#%s" % (number or filed) if number or filed else "a queued issue")
                            for gap, number in zip(gaps, named, strict=True)))
    else:
        os.remove(path)


def holders(gaps, own_title, own_number):
    """Per gap, the number of the other open `legacy` issue that names it, or None."""
    listed = json.loads(github.gh_issue_list("--state", "open", "--search", "label:legacy",
                                             "--limit", "1000", "--json", "number,title,body"))
    others = [other for other in listed if other["title"] != own_title and str(other["number"]) != own_number]

    def holder(gap):
        fields = [field.strip() for field in gap.split(":", 1)[1].split("|")]
        if len(fields) > 2 and all(fields[:2]):
            for other in others:
                if all(re.search(r"(?<![\w/.-])" + re.escape(name) + r"(?![/.-]?\w)", other["body"] or "")
                       for name in fields[:2]):
                    return other["number"]
        return None

    return [holder(gap) for gap in gaps]


def moved_gaps_body(n, wt, gaps):
    text = ("## Untested code\n\n%s\n\n## Acceptance criteria\n\n"
            "- [ ] The listed code is replaced by a component built with TDD and deleted, and its pins are gone.\n"
            "\n## Blocked by\n\n- #%s\n" % ("\n".join(gaps), n))
    return run_records.redact_local(text + detect_test_command.issue_line(wt), wt)


def reject_branch(n, wt):
    code = fused.call(fused.script("bail.sh"), n, "branch-rejected", OWNER, "--note-file", REASON, cwd=wt)[0]
    return code or 1


def behaviour_key(behaviour):
    return ledger.flat(re.sub("(?i)unpinned:", "", behaviour).strip().strip("`"))


def repair(n, wt):
    base = fused_step.branch_base("1", wt, n)
    if repairs_spent(wt, base) >= int(tunables.get("VERI_BRANCH_REPAIRS")):
        return reject_branch(n, wt)
    reason = read_reason(wt)
    unpinned = [UNPINNED_RE.sub("", line) for line in reason.split("\n") if UNPINNED_RE.match(line)]
    held = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(wt, n)))
    repair_mark = "⟦branch-repair⟧"
    rejected = "what verify-branch rejected: "
    repaired = {behaviour_key(ledger.body(step.text).removesuffix(ledger.trailing_markers(step.text))
                              .partition(rejected)[2])
                for step in held if step.state != ledger.STATE_OPEN and ledger.has_kind(step.text, repair_mark)} - {""}
    plain = "\n".join(line for line in reason.split("\n") if not parse_verdict.BRANCH_RES[0].match(line))
    returned = [behaviour for behaviour in unpinned or [plain] if behaviour_key(behaviour) in repaired]
    if returned:
        with open(os.path.join(wt, REASON), "a") as f:
            f.write("Came back after its repair: %s\n" % "; ".join(returned))
        return reject_branch(n, wt)
    templates = ["fix " + rejected + "%s ⟦passes-at-base⟧ " + repair_mark]
    if any(ledger.has_kind(step.text, ledger.REPLACEMENT_MARK) for step in held):
        templates = ["remove the code of " + rejected + "%s ⟦diff-checked⟧ " + repair_mark,
                     "build again " + rejected + "%s ⟦replacement⟧ " + repair_mark]
    steps = [template % ledger.unmarked(behaviour) for behaviour in unpinned for template in templates] or [
        "fix " + rejected + "%s ⟦diff-checked⟧ %s" % (
            ledger.flat(plain) or "see .tdd/verify-branch.reason", repair_mark)]
    here = fused_step.StageRun("1", wt, n)
    code = fused_step.append_repair(here, steps, SUBJECT)
    return code or 1


def launch(run):
    base = fused_step.branch_base("1", run.wt, run.n)
    fused.launch("1", run.wt, LEAF, "run-verdict.sh", "--fast-cmd", run.settled["fast_cmd"], "--branch-base",
                 base, "branch", ".tdd/issue-%s-spec.md" % run.n,
                 env=tunables.with_values(VERI_TEST_CMD=run.settled["fast_cmd"], VERI_ISSUE=run.n),
                 out=REASON, err=".tdd/verify-branch.err")


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
