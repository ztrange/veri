"""verify-branch.sh's computation: the blind whole-branch verifier stage of the Draft PR step (PRD 040.1)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import fused
import fused_step
import tunables

LEAF = "verdict-branch"
OWNER = "verify-branch"
REASON = ".tdd/verify-branch.reason"
USAGE = "usage: verify-branch.sh <n>"
SUBJECT = "plan: verify-branch repair step"
# parse_verdict's leniency (leading whitespace, any case; ASCII \s is its SPACE set) plus a list bullet and an
# opening backtick.
MISSING_TEST_RE = re.compile(r"^\s*(?:[-*]\s+)?`?(?:missing_test|unpinned):", re.IGNORECASE | re.ASCII)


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
    try:
        if fused.load_wait(wt, n, OWNER) is None:
            launch(n, wt, settled)
            fused.save_wait(wt, n, OWNER, "1", [])
        code = fused.wait(wt, n, OWNER, LEAF)
    except fused.Stop as stop:
        return fused.stopped(stop)
    except fused.Waiting as waiting:
        sys.stdout.write("waiting on %s\n" % waiting.name)
        return 3
    if code == 1:
        return repair(n, wt)
    if code != 0:
        return code
    tip = fused.checked("1", "git", "rev-parse", "HEAD", cwd=wt).strip()
    with open(marker, "w") as f:
        f.write(tip + "\n")
    return 0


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
    missing = [line for line in reason.split("\n") if MISSING_TEST_RE.match(line)]
    steps = ["fix what verify-branch rejected: %s ⟦branch-repair⟧" % behaviour for behaviour in missing] or [
        "fix what verify-branch rejected: %s ⟦diff-checked⟧ ⟦branch-repair⟧" % (
            flat(reason) or "see .tdd/verify-branch.reason")]
    here = fused_step.StageRun("1", wt, n)
    code = fused_step.append_repair(here, steps, SUBJECT)
    return code or 1


def flat(text):
    return " ".join(text.replace("⟦", "[").replace("⟧", "]").replace("⟂", "").split())


def launch(n, wt, settled):
    base = fused_step.branch_base("1", wt, n)
    fused.launch("1", wt, LEAF, "run-verdict.sh", "--fast-cmd", settled["fast_cmd"], "--branch-base",
                 base, "branch", ".tdd/issue-%s-spec.md" % n,
                 env=tunables.with_values(VERI_TEST_CMD=settled["fast_cmd"], VERI_ISSUE=n),
                 out=REASON, err=".tdd/verify-branch.err")


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
