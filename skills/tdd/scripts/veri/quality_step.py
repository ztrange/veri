"""A ⟦test-quality⟧ step's POSSIBLE-BUG: route and its flip, for diff_step."""
import os

import fused
import fused_step
import run_dir
import tunables
from ledger import STEP_RE, has_kind, read_ledger

REPORT = ".tdd/%s.out"


def possible_bug(wt, leaf):
    """The last `POSSIBLE-BUG:` line of <leaf>'s report, or None: a strengthened case the leaf found red, reverted and
    left uncommitted (SG2), so no verdict-diff judges the step."""
    return fused.report("develop", wt, REPORT % leaf, "POSSIBLE-BUG")["POSSIBLE-BUG"]


def route_possible_bug(n, wt, found):
    """A POSSIBLE-BUG: value's route (SG5): a ⟦quality-repair⟧ step while the ledger holds fewer than
    VERI_QUALITY_REPAIRS of them, else a not-fixed line in the test-quality record."""
    steps = [line for line in read_ledger(run_dir.ledger(wt, n)).split("\n") if STEP_RE.fullmatch(line)]
    if sum(has_kind(line, "⟦quality-repair⟧") for line in steps) < int(tunables.get("VERI_QUALITY_REPAIRS")):
        quality_repair(n, wt, found)
    else:
        unrepaired(n, wt, found)


def quality_repair(n, wt, found):
    """The ⟦diff-checked⟧ ⟦quality-repair⟧ step a POSSIBLE-BUG: line causes (SG4), appended after the ledger's last
    step and committed as a plan: commit; add-ledger-step.sh refusing it is no answer, exit 2 before the tick."""
    text = "fix the bug a strengthened test found: POSSIBLE-BUG: %s ⟦diff-checked⟧ ⟦quality-repair⟧" % " ".join(
        found.replace("⟦", "[").replace("⟧", "]").split())
    here = fused_step.StageRun("tick", wt, n)
    code = fused_step.append_repair(here, [text], "plan: quality-repair step")
    if code != 0:
        raise fused.Stop("tick", "add-ledger-step.sh exit %d" % code, 2)


def unrepaired(n, wt, found):
    """A POSSIBLE-BUG: value `<file>::<case> <expects X, code yields Y>` past VERI_QUALITY_REPAIRS (SG5), appended to
    .tdd/issue-<n>-test-quality as the `<kind> | <file>::<case> | <why>` line the PR body's ### Test quality renders."""
    case, _, why = " ".join(found.split()).partition(" ")
    with open(os.path.join(wt, ".tdd", "issue-%s-test-quality" % n), "a", encoding="utf-8") as record:
        record.write("possible-bug | %s | %s; not fixed: past VERI_QUALITY_REPAIRS\n" % (case, why))


def flip(step_run, reject):
    """The flip of a ⟦test-quality⟧ step (DST3): the last `FLIP: <test file> '<old>→<new>'` line of the report of the
    leaf that made the step's last commit, probed with the `veri: one test file:` command on that file, else the
    all-tier one. The probe's 0 goes on; its 1, or no readable FLIP: line, is a verify-diff REJECT; its 2, or a
    detect-test-command.sh 2, no answer. The FLIP: line is read here, never handed to a verifier (DST12)."""
    wt = step_run.wt
    path, old, new = checked_flip(step_run, reject)
    code, alone, _= fused.call(fused.script("detect-test-command.sh"), "--tier", "one test file", cwd=wt)
    if code == 0:
        command = ("sh", "-c", alone.strip(), "sh", path)
    elif code == 3:
        command = ("sh", "-c", fused.checked("flip", fused.script("detect-test-command.sh"), "--tier", "all",
                                             cwd=wt).strip())
    else:
        raise fused.Stop("flip", "detect-test-command.sh --tier one test file exit %d" % code, 2)
    code, _, probe_err = fused.call(fused.script("mutation-probe.sh"), path, old, new, "--", *command, cwd=wt,
                                    out=".tdd/flip-probe.out")
    if code == 1:
        reject(step_run, "flip", "REJECT: flipping %s→%s in %s left %s green\n" % (old, new, path, path))
    if code == 2 and "the mutated file failed to load" in probe_err:
        reject(step_run, "flip", "REJECT: flipping %s→%s in %s left the test file unloadable\n"
               "Make <old> and <new> differ only in the text meant to change.\n" % (old, new, path))
    if code != 0:
        raise fused.Stop("flip", "mutation-probe.sh exit %d" % code, 2)


def checked_flip(step_run, reject):
    """(test file, old, new) of the leaf's FLIP: line, <old> occurring once in the file; else a verify-diff
    REJECT."""
    wt, leaf = step_run.wt, step_run.values["leaf"]
    said = fused.report("flip", wt, REPORT % leaf, "FLIP")["FLIP"]
    parsed = parse_flip(said or "")
    if parsed is None:
        reject(step_run, "flip", "REJECT: the report of %s carries no FLIP: line\n" % leaf)
    path, old, new = parsed
    with open(os.path.join(wt, path), encoding="utf-8") as f:
        count = f.read().count(old)
    if count != 1:
        reject(step_run, "flip", "REJECT: the FLIP: line's <old> `%s` occurs %d times in %s, not once\n"
               "Widen <old> with text from its own line until it occurs once.\n" % (old, count, path))
    return path, old, new


def parse_flip(value):
    """(test file, old, new) of a FLIP: value `<test file> '<old>→<new>'`; None when it is not one."""
    path, _, rest = value.strip().partition(" ")
    rest = rest.strip()
    if not path or len(rest) < 2 or rest[0] != "'" or rest[-1] != "'" or "→" not in rest:
        return None
    old, _, new = rest[1:-1].partition("→")
    return path, old, new
