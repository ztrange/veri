"""verify-branch.sh's computation: the blind whole-branch verifier stage of the Draft PR step (PRD 040.1)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import fused
import fused_step
import ledger
import run_dir
import tunables

LEAF = "verdict-branch"
OWNER = "verify-branch"
REASON = ".tdd/verify-branch.reason"
USAGE = "usage: verify-branch.sh <n>"
SUBJECT = "plan: verify-branch repair step"
# parse_verdict's leniency (leading whitespace, any case; ASCII \s is its SPACE set) plus a list bullet and an
# opening backtick.
UNPINNED_RE = re.compile(r"^\s*(?:[-*]\s+)?`?unpinned:", re.IGNORECASE | re.ASCII)


def main(argv):
    if not argv:
        sys.stderr.write(USAGE + "\n")
        return 2
    n = argv[0]
    got = fused_step.inputs("verify-branch", n, ".tdd/issue-%s-spec.md")
    if got is None:
        return 2
    settled, wt = got
    if fused_step.verify_switched_off(wt, n, "branch"):
        fused.mark("1", wt, n, "", "verify-branch-skipped", "reason=switched-off")
        with open(os.path.join(wt, ".tdd/verdict-branch.exit"), "w") as f:
            f.write("skipped\n")
        return 0
    tip = fused.checked("1", "git", "rev-parse", "HEAD", cwd=wt).strip()
    marker = os.path.join(wt, ".tdd/issue-%s-branch-verified" % n)
    if os.path.exists(marker) and open(marker).read().strip() == tip:
        return 0
    code, halted = launch_and_wait(n, wt, settled)
    if halted is not None:
        return halted
    if code == 1:
        return repair(n, wt)
    if code != 0:
        return code
    tip = fused.checked("1", "git", "rev-parse", "HEAD", cwd=wt).strip()
    with open(marker, "w") as f:
        f.write(tip + "\n")
    return 0


def launch_and_wait(n, wt, settled):
    """(the leaf's code, None), or (None, the stage's exit) on a Stop or a Waiting."""
    try:
        if fused.load_wait(wt, n, OWNER) is None:
            launch(n, wt, settled)
            fused.save_wait(wt, n, OWNER, "1", [])
        return fused.wait(wt, n, OWNER, LEAF), None
    except fused.Stop as stop:
        return None, fused.stopped(stop)
    except fused.Waiting as waiting:
        sys.stdout.write("waiting on %s\n" % waiting.name)
        return None, 3


def repairs_spent(wt, base):
    _, log, _ = fused.run_script("git", "log", "--format=%s", base + "..HEAD", cwd=wt)
    return log.split("\n").count(SUBJECT)


def repair(n, wt):
    base = fused_step.branch_base("1", wt, n)
    if repairs_spent(wt, base) >= int(tunables.get("VERI_BRANCH_REPAIRS")):
        fused.call(fused.script("bail.sh"), n, "branch-rejected", "verify-branch", "--note-file",
                   REASON, cwd=wt)
        return 1
    try:
        with open(os.path.join(wt, REASON), encoding="utf-8", errors="replace") as f:
            reason = f.read()
    except OSError:
        reason = ""
    unpinned = [line for line in reason.split("\n") if UNPINNED_RE.match(line)]
    held = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(wt, n)))
    repair_mark = "⟦branch-repair⟧"
    templates = ["fix what verify-branch rejected: %s ⟦passes-at-base⟧ " + repair_mark]
    if any(ledger.has_kind(step.text, ledger.REPLACEMENT_MARK) for step in held):
        templates = ["remove the code of what verify-branch rejected: %s ⟦diff-checked⟧ " + repair_mark,
                     "build again what verify-branch rejected: %s ⟦replacement⟧ " + repair_mark]
    steps = [template % unmarked(behaviour) for behaviour in unpinned for template in templates] or [
        "fix what verify-branch rejected: %s ⟦diff-checked⟧ %s" % (
            flat(reason) or "see .tdd/verify-branch.reason", repair_mark)]
    here = fused_step.StageRun("1", wt, n)
    code = fused_step.append_repair(here, steps, SUBJECT)
    return code or 1


def unmarked(text):
    return text.replace("⟦", "[").replace("⟧", "]").replace("⟂", "")


def flat(text):
    return " ".join(unmarked(text).split())


def launch(n, wt, settled):
    base = fused_step.branch_base("1", wt, n)
    fused.launch("1", wt, LEAF, "run-verdict.sh", "--fast-cmd", settled["fast_cmd"], "--branch-base",
                 base, "branch", ".tdd/issue-%s-spec.md" % n,
                 env=tunables.with_values(VERI_TEST_CMD=settled["fast_cmd"], VERI_ISSUE=n),
                 out=REASON, err=".tdd/verify-branch.err")


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
