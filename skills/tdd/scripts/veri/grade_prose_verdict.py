"""The grader's launches for one grading and the verdict their replies come to."""
import os
import re
import shutil
import sys
import tempfile

# grader_leaf is imported inside the functions that use it, as in grade_prose.
import leaf
from extract_result import extract

SAFEGUARD_MARKERS = ("safeguards stopped the response above", "stopped by a safety classifier",
                     "reasoning_extraction")



def safeguard_stopped(raw):
    """Whether the grader's stream says a model safeguard stopped it; a relaunch is stopped again."""
    return any(marker in raw for marker in SAFEGUARD_MARKERS)


def stopped_short(raw):
    """Whether a safeguard stopped the grader before any GRADES block; a follow-up then stops, never relaunched."""
    return "BEGIN GRADES" not in extract(raw) and safeguard_stopped(raw)


def safeguard_stop():
    import grader_leaf
    print("grade-prose.sh: safeguard stop: a model safeguard stopped the grader's reply", file=sys.stderr)
    return grader_leaf.Grading(2)


def follow_up_fault(raw):
    """A follow-up launch's end of grading: no verdict when it exited non-zero (None), a safeguard stop when one
    stopped it short; None when its reply is to be read."""
    import grader_leaf
    if raw is None:
        return grader_leaf.no_verdict("the grader leaf exited non-zero")
    return safeguard_stop() if stopped_short(raw) else None


class GraderLaunches:
    """One grading's grader launches, each one's stream kept under .tdd under its own name."""

    def __init__(self, unit, shown, claims, model, effort):
        import grader_leaf
        self.unit, self.shown, self.claims = unit, shown, claims
        self.effort_args = () if effort is None else ("--effort", effort)
        self.env = grader_leaf.grader_env(model)
        self.counts = {}

    def launch(self, path, retry=""):
        """Run the grader leaf on the prompt file `path`: its stream, None when it exited non-zero."""
        self.counts[retry] = self.counts.get(retry, 0) + 1
        retry += "" if self.counts[retry] == 1 else ".%d" % self.counts[retry]
        ran = leaf.launch("grade-prose", path, *self.effort_args, env=self.env)
        live = os.path.join(".tdd", "grade-prose.log")
        try:
            with open(live, encoding="utf-8") as log:
                text = log.read()
        except FileNotFoundError:
            text = ""
        # A safeguard-stopped grader exits non-zero (#5387's did); its stream, not its exit, names the stop.
        if ran.returncode and not safeguard_stopped(text):
            return None
        shutil.copyfile(live, os.path.join(
            ".tdd", "grade-prose-" + re.sub(r"[^A-Za-z0-9._-]", "_", self.unit) + retry + ".log"))
        return text

    def launch_rows(self, ids):
        """`launch` on a prompt holding only the claims rows `ids` names."""
        import grader_leaf
        rows = "".join(r + "\n" for r in self.claims.splitlines() if r.split("\t", 1)[0] in ids)
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as g:
            g.write(grader_leaf.prompt(self.unit, self.shown, rows))
        try:
            return self.launch(g.name, ".rows")
        finally:
            os.unlink(g.name)


def first_reply(launches, prompt, wanted, retries):
    """Launch the grader on the full-list prompt file `prompt`, relaunching a reply that breaks the protocol, and
    remove the file: `(None, stream, reply)`, or `(the ending Grading, None, None)` when the leaf exited non-zero."""
    import grader_leaf
    try:
        for _ in range(retries + 1):
            raw = launches.launch(prompt)
            if raw is None:
                return grader_leaf.no_verdict("the grader leaf exited non-zero"), None, None
            reply = extract(raw)
            if "BEGIN GRADES" in reply and grader_leaf.keeps_protocol(reply, wanted):
                break
            if "BEGIN GRADES" not in reply and safeguard_stopped(raw):
                break
    finally:
        os.unlink(prompt)
    return None, raw, reply


def with_missing_rows(launches, reply, wanted):
    """Ask once for the rows of `wanted` a well-formed `reply` left out and merge the answer into it:
    `(None, reply)`, or `(the ending Grading, None)` when the follow-up gives no verdict or leaves a row out."""
    import grader_leaf
    seen = grader_leaf.graded_ids(reply)
    missing = [i for i in wanted if i not in seen]
    if not (missing and "END GRADES" in reply and grader_leaf.keeps_protocol(reply, wanted)):
        return None, reply
    more = launches.launch_rows(set(missing))
    if (ended := follow_up_fault(more)) is not None:
        return ended, None
    follow = extract(more)
    if "BEGIN GRADES" in follow:
        follow = follow[follow.rindex("BEGIN GRADES"):].partition("END GRADES")[0]
        added = grader_leaf.drop_off_list(
            [line for line in follow.splitlines()[1:] if not line.startswith("VERDICT")], missing)
        kept = [line for line in reply.partition("END GRADES")[0].splitlines() if not line.startswith("VERDICT")]
        lines = kept + added
        verdict = "REJECT" if any(": FAIL" in line for line in lines) else "PASS"
        reply = "\n".join(lines + ["VERDICT: " + verdict, "END GRADES"])
    still = [i for i in missing if i not in grader_leaf.graded_ids(reply)]
    if still:
        return grader_leaf.no_verdict("GRADES block is missing requirement IDs %s; the follow-up for them was tried"
                                      % ", ".join(still)), None
    return None, reply


def confirmed_failures(launches, failed, retries):
    """Re-grade the `failed` lines' rows twice, keeping a line only when its row fails every time:
    `(None, lines)`, or `(the ending Grading, None)` when a re-grade gives no verdict on the rows asked about."""
    import grader_leaf
    asked = {line.split(":")[0] for line in failed}
    counted = set(asked)
    for _ in range(2):
        for _try in range(retries + 1):
            more = launches.launch_rows(asked)
            if (ended := follow_up_fault(more)) is not None:
                return ended, None
            again = extract(more)
            if "BEGIN GRADES" in again and grader_leaf.keeps_protocol(again, asked):
                break
        if not asked <= set(grader_leaf.graded_ids(again)):
            return grader_leaf.no_verdict("the re-grade has no GRADES block for the rows it was asked about"), None
        counted &= set(re.findall(r"^(?!VERDICT)(\S+): FAIL\b", again, re.M))
    return None, [line for line in failed if line.split(":")[0] in counted]


def confirmed_verdict(launches, raw, reply, wanted, retries):
    """What the first `reply` of the stream `raw` comes to, missing rows asked for and failed rows re-graded:
    `(None, failed rows, verdict lines)`, or `(the ending Grading, None, None)` when there is no verdict."""
    import grader_leaf
    if "BEGIN GRADES" not in reply:
        if safeguard_stopped(raw):
            return safeguard_stop(), None, None
        return grader_leaf.no_verdict("the reply has no BEGIN GRADES block"), None, None
    reply = "\n".join(grader_leaf.drop_off_list(reply[reply.rindex("BEGIN GRADES"):].split("\n"), wanted))
    ended, reply = with_missing_rows(launches, reply, wanted)
    if ended is not None:
        return ended, None, None
    fault, failed, said = grader_leaf.read_block(reply, wanted)
    if fault:
        return grader_leaf.no_verdict(fault), None, None
    if failed:
        ended, failed = confirmed_failures(launches, failed, retries)
        if ended is not None:
            return ended, None, None
        if not failed:
            said = ["PASS"]
    return None, failed, said
