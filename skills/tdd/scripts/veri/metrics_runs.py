"""The report's run splitting, stage counts and REJECT outcomes, read off the event journal."""
import event_table
import run_end
from metrics_sessions import COST_KEY

STAGE_KEYS = ("runs", "ok", "failed", "no_answer", "nothing", "unended", "wall_seconds")

def span(start, end):
    """Seconds from `start` to `end`; None when either is missing."""
    return None if start is None or end is None else end - start


def whole(text):
    """A mark's whole-number value as an int; None when the mark lacks it or it is not a whole number."""
    return int(text) if isinstance(text, str) and text.isdigit() else None


def codebase_health(marks):
    """The figures of the last `codebase-health` event in the event table's key order, or None with no such event."""
    event = event_table.CODEBASE_HEALTH
    last = next((mark for mark in reversed(marks) if mark.get("event") == event), None)
    if last is None:
        return None
    return {key: whole(last[key]) if event_table.format(event, key)[0] == "whole" else last[key]
            for key in event_table.keys(event) if key in last}


RUN_ENDINGS = ("done", "bail", "stop")
CUT = "metrics-cut"


def cut_as_done(marks):
    """(the journal, None), or, when a `metrics-cut` line stands (no later done, bail, stop, preflight-refused, resume
    or step-added line follows it), (the journal with that line read as a `done` line, that line) (#4332): the report
    committed before the PR is readied ends where the cut was written, while the `done` mark waits for CI's green
    verdict."""
    cut = run_end.standing_mark(marks, (*run_end.MARKS, CUT))
    if cut.get("event") != CUT:
        return marks, None
    done = dict(cut, event="done")
    return [done if line is cut else line for line in marks], done


def runs_of(marks):
    """The journal split into runs (PRD 035.4b, D11): the first line opens run 1, a `done`, `bail` or `stop` line ends
    the run it is in and the next line opens the next, so a restart's `conductor-start` continues its run. Per run: its
    ending line's event and a bail's cause, its first-to-ending wall and awake seconds (None while open, or when a clock
    reading is missing), its `conductor-start` lines, and the `launch` and `usage` lines naming a phase, the ones the
    leaf tables count, so the runs sum to the issue's leaf totals."""
    runs, current = [], None
    for line in marks:
        if current is None:
            current = {"first": line, "ending": None, "sessions": 0, "leaves": 0, "cost_usd": 0.0}
            runs.append(current)
        event, phase = line.get("event"), line.get("phase")
        current["sessions"] += event == "conductor-start"
        current["leaves"] += bool(event == "launch" and phase)
        if event == "usage" and phase:
            current["cost_usd"] += float(line.get(COST_KEY) or 0)
        if event in RUN_ENDINGS:
            current["ending"] = line
            current = None
    shaped = []
    for index, run in enumerate(runs, 1):
        first, ending = run["first"], run["ending"] or {}
        shaped.append({"index": index, "ended": ending.get("event"),
                       "cause": ending.get("cause") if ending.get("event") == "bail" else None,
                       "wall_seconds": span(first.get("ts"), ending.get("ts")),
                       "awake_seconds": span(first.get("awake"), ending.get("awake")),
                       "sessions": run["sessions"], "leaves": run["leaves"], "cost_usd": run["cost_usd"]})
    return shaped


STAGE_ENDS = {"0": "ok", "1": "failed", "2": "no_answer", "3": "nothing"}


def baseline_window(line, window, baselines):
    """The preflight window after `line`: opened by a preflight `stage-start`, noted `skipped` or `ran` by the baseline
    lines inside it, and closed by the preflight `stage-end`, which tallies it into `baselines`."""
    event, name = line.get("event"), line.get("stage")
    if event == "baseline-skipped" and window is not None:
        window["skipped"] = True
    if event == "stage-start" and name == "baseline" and window is not None:
        window["ran"] = True
    if event == "stage-start" and name == "preflight":
        window = {}
    if event == "stage-end" and name == "preflight" and window is not None:
        baselines["baseline_skipped"] += "skipped" in window
        baselines["baseline_ran"] += "ran" in window
        window = None
    return window


def stages_of(marks):
    """Per stage a journal marked (PRD 035.5a, D13): its `stage-start` lines (`runs`), its `stage-end` lines by exit
    code (`ok`, `failed`, `no_answer`, `nothing` for 0 to 3, any other status `no_answer`), its starts with no end of
    that stage before its next start or the journal's end (`unended`: killed), and its ends' seconds summed. A stage no
    line names is absent, never zero; a line naming no stage is skipped."""
    stages, open_starts = {}, {}
    window, baselines = None, {"baseline_skipped": 0, "baseline_ran": 0}
    for line in marks:
        event, name = line.get("event"), line.get("stage")
        window = baseline_window(line, window, baselines)
        if event not in ("stage-start", "stage-end") or not isinstance(name, str) or not name:
            continue
        counts = stages.setdefault(name, dict.fromkeys(STAGE_KEYS, 0))
        if event == "stage-start":
            counts["runs"] += 1
            counts["unended"] += open_starts.get(name, False)
            open_starts[name] = True
            continue
        open_starts[name] = False
        # a status outside the four exit codes (a line written before event.stage folded it) is no answer, as 2 is
        counts[STAGE_ENDS.get(line.get("status"), "no_answer")] += 1
        counts["wall_seconds"] += whole(line.get("secs")) or 0
    for name, unended in open_starts.items():
        stages[name]["unended"] += unended
    if baselines["baseline_skipped"]:
        stages["preflight"].update(baselines)
    return stages


def reworded(marks):
    """The journal with every step a `step-reworded` line renamed, transitively, named by its latest text (PRD 035.4c,
    MS3), and {latest text: [its earlier texts, in order]}; a journal with no such line comes back as it is, with {}.
    A rewording back to an earlier text makes that text the latest again, never one of its own former texts; two steps
    reworded to one text are one step from then on, its former texts the target's then the source's."""
    chains = {}
    for line in marks:
        if line.get("event") == "step-reworded" and line.get("from") and line.get("to"):
            chain, target = chains.get(line["from"]) or [line["from"]], chains.get(line["to"])
            if target is not None and target is not chain:
                chain = [text for text in target if text != line["to"]] + [text for text in chain if text not in target]
            elif line["to"] in chain:
                chain.remove(line["to"])
            chain.append(line["to"])
            for text in chain:
                chains[text] = chain
    if not chains:
        return marks, {}
    renamed = [dict(line, step=chains[line["step"]][-1]) if line.get("step") in chains else line for line in marks]
    return renamed, {chain[-1]: chain[:-1] for chain in chains.values()}




def reject_outcome(reject, later):
    """What one REJECT `verdict` line led to (PRD 035.3a, D12), read off the lines after it: overturned when a
    `revise-impossible` bail of its step comes before its paired PASS (the first later PASS of its step and phase);
    else caught, flipped or untracked by the paired PASS's `tree`; else unresolved when any bail follows, pending
    when none does."""
    step, phase, bailed = reject.get("step", ""), reject.get("phase", ""), False
    for line in later:
        event = line.get("event")
        if event == "bail":
            if line.get("cause") == "revise-impossible" and line.get("step", "") == step:
                return "overturned"
            bailed = True
        elif (event == "verdict" and line.get("verdict") == "PASS" and line.get("step", "") == step
              and line.get("phase", "") == phase):
            if not reject.get("tree") or not line.get("tree"):
                return "untracked"
            return "flipped" if line["tree"] == reject["tree"] else "caught"
    return "unresolved" if bailed else "pending"


def reject_outcomes(marks):
    """(phase, step, outcome) per REJECT `verdict` line, in journal order; a `malformed` verdict is not one."""
    return [(line.get("phase", ""), line.get("step", ""), reject_outcome(line, marks[at + 1:]))
            for at, line in enumerate(marks) if line.get("event") == "verdict" and line.get("verdict") == "REJECT"]


REJECT_OUTCOMES = ("caught", "flipped", "overturned", "unresolved", "pending", "untracked")

def rejects_json(outcomes, wanted):
    """The six outcome counts over `outcomes` whose (phase, step) `wanted` accepts."""
    counts = dict.fromkeys(REJECT_OUTCOMES, 0)
    for phase, step, said in outcomes:
        if wanted(phase, step):
            counts[said] += 1
    return counts
