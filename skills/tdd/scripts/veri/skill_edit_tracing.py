"""The verify-trace-rows leaf of a skill-edit step: its prompt, its launch and the settling of its answers."""
import collections
import os
import re
import sys

import event
import event_table
import fused
import skill_edit_reword
import skill_edit_trace
import tunables
from paths import SCRIPTS

TDD_DIR = ".tdd"
TRACE_LEAF = "verify-trace-rows"
TraceRequest = collections.namedtuple("TraceRequest", "unit rows sentences")


class IssueRows(list):
    """The (id, text) rows a step took from the issue-body file `issue`."""

    def __init__(self, rows, issue):
        super().__init__(rows)
        self.issue = issue


def _answer_text():
    with open(TDD_DIR + "/" + TRACE_LEAF + ".log", encoding="utf-8", errors="replace") as f:
        return f.read()


def _trace_misses(rows, sentences, settled):
    misses = skill_edit_trace.trace_misses(rows, sentences, _answer_text())
    return [[i for i in ids if i not in settled] for ids in misses]


def _trace_prompt(request):
    claims = list(request.rows) + [("S%d" % k, s) for k, s in enumerate(request.sentences, 1)]
    with open(os.path.join(SCRIPTS, "prompts", "trace-rows.md")) as f:
        template = f.read().replace("{{UNIT}}", request.unit)
    return template.replace("{{CLAIMS}}", "".join("CLAIM %s %s\n" % claim for claim in claims).rstrip("\n"))


def _trace(request, settled, misses=((), ())):
    stem = TDD_DIR + "/" + TRACE_LEAF
    prompt = stem + ".prompt"
    os.makedirs(TDD_DIR, exist_ok=True)
    with open(prompt, "w") as f:
        f.write(_trace_prompt(request))
        repeated, missing = misses
        for claim_id in repeated:
            f.write("\n\nYour last answer gave claim %s more than one line: answer it in exactly one line." % claim_id)
        for claim_id in missing:
            f.write("\n\nYour last answer gave claim %s no line: answer it in exactly one line." % claim_id)
    fused.launch("trace", ".", TRACE_LEAF, "run-leaf.sh", prompt, env=None, out=stem + ".out", err=stem + ".err")
    fused.call(fused.script("wait-leaf.sh"), TRACE_LEAF)
    lines = skill_edit_trace.trace_lines(_answer_text())
    wanted = skill_edit_trace.wanted_claims(request.rows, request.sentences)
    first = {}
    for line in lines:
        words = line.split()
        if words[1:2] and words[1] in wanted and skill_edit_trace.well_formed(words):
            first.setdefault((words[1], words[0]), line)
    verdicts = collections.Counter(claim_id for claim_id, _ in first)
    settled.update({claim_id: line for (claim_id, _), line in first.items()
                    if verdicts[claim_id] == 1 and claim_id not in settled})
    if not settled.keys() >= set(wanted):
        return None
    return [line for line in settled.values() if line.split()[0] == skill_edit_trace.UNTRACED]


def _settle_untraced(request, answer):
    """traced's result for `answer`, the trace's UNTRACED lines, once each untraced row is corrected."""
    untraced_rows = [line for line in answer if not re.fullmatch(r"S\d+", line.split()[1])]
    corrections = []
    for line in untraced_rows:
        proposal = skill_edit_reword.propose_and_verify(request, line)
        if proposal is None:
            print("skill-edit-step.sh: row-untraced: the %s leaf traced no code for a row\n" % TRACE_LEAF
                  + "\n".join(untraced_rows), file=sys.stderr)
            return 1, []
        if isinstance(proposal, int):
            return proposal, []
        corrections.append(proposal)
    stop = skill_edit_reword.correct(request, corrections)
    if stop:
        return stop, []
    return None, [line for line in answer if line not in untraced_rows]


def traced(request):
    """(None, the UNTRACED sentence lines) when the trace lets the step go on, else (the exit code that ends it,
    [])."""
    if not request.rows and not request.sentences:
        return None, []
    settled = {}
    answer = _trace(request, settled)
    for _ in range(tunables.tokens(tunables.get("VERI_NO_VERDICT_RETRIES", unless_empty=True))):
        if answer is not None:
            break
        event.mark_at(event.RunPlace("", event.context(os.environ)), "relaunch", [event_table.NO_VERDICT_CAUSE])
        answer = _trace(request, settled, _trace_misses(request.rows, request.sentences, settled))
    if answer is None:
        kinds = ("answered with two verdicts", "no line")
        named = "".join("; %s: %s" % (kind, " ".join(ids))
                        for kind, ids in zip(kinds, _trace_misses(request.rows, request.sentences, settled),
                                             strict=True) if ids)
        print("skill-edit-step.sh: no-verdict: the %s leaf's answer is not one line per claim" % TRACE_LEAF
              + named, file=sys.stderr)
        return 2, []
    return _settle_untraced(request, answer)
