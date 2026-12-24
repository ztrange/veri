"""The builders of `metrics.fold`'s `Fold` fields, read off the journal, the ledger and the files beside them."""
import collections
import json
import os
import re

import run_dir
import run_end
import tunables
from event_fields import launch_sums
from ledger import decode_ledger, ledger_steps
from metrics_pricing import priced_turns
from metrics_print import WALL
from metrics_runs import reject_outcomes, runs_of, span, stages_of
from metrics_sessions import DOLLARS
from metrics_tally import UNNAMED, Tally, reading


def pin_roots(run="."):
    """Where a run's pin files may sit: the run's own `.tdd/`, then the main working tree's."""
    main = run_dir.main_of_worktree(os.path.abspath(run))
    return (run,) if main is None else (run, main)


def leaf_and_stage_windows(marks):
    """(start, end, key) per ended window of the journal (PRD 035.6, D10): a leaf's `launch` to its `exit`, paired by
    the leaf's `name`, or by step, phase, attempt and actor when the exit names none, keyed by leaf kind; a stage's
    `stage-start` to its `stage-end`, keyed by stage. A window with no end (a killed leaf or stage) is none."""
    windows, leaves, stages = [], [], {}
    for line in marks:
        event, at = line.get("event"), line.get("ts")
        if not isinstance(at, (int, float)):
            continue
        context = tuple(line.get(key, "") for key in ("step", "phase", "attempt", "actor"))
        if event == "launch":
            leaves.append((at, line.get("name") or "", context))
        elif event == "exit":
            name = line.get("name") or ""
            match = next((opened for opened in reversed(leaves)
                          if (opened[1] == name if name else opened[2] == context)), None)
            if match is not None:
                leaves.remove(match)
                windows.append((match[0], at, re.sub(r"-[0-9]+$", "", match[1]) if match[1] else UNNAMED))
        elif event == "stage-start" and line.get("stage"):
            stages[line["stage"]] = at
        elif event == "stage-end" and line.get("stage") in stages:
            windows.append((stages.pop(line["stage"]), at, line["stage"]))
    return windows


BY_PHASE_KEYS = ("turns", "output_tokens", "cost_usd")


def conductor_by_phase(marks, turns):
    """The conductor's turns per window (D10): each timed turn under the innermost window holding its time (the
    latest to start), else `between`; an untimed one under `untimed`. An entry's cost is None when any of its turns
    carries no price."""
    windows = leaf_and_stage_windows(marks)
    by_phase = {}
    for at, output, dollars in turns:
        holding = [window for window in windows if at is not None and window[0] <= at <= window[1]]
        key = "untimed" if at is None else max(holding, key=lambda w: (w[0], -w[1]))[2] if holding else "between"
        entry = by_phase.setdefault(key, {"turns": 0, "output_tokens": 0, "cost_usd": 0.0})
        entry["turns"] += 1
        entry["output_tokens"] += output
        entry["cost_usd"] = None if dollars is None or entry["cost_usd"] is None else entry["cost_usd"] + dollars
    return by_phase


def counted(total):
    """`total`, or None when it is zero: a count of nothing is unknown, not 0."""
    return total or None


def wall_and_awake_spans(start, end, clocked):
    """(wall seconds, awake seconds) between two event marks, each None when it cannot be read."""
    return (span(reading(start, "ts", clocked), reading(end, "ts", clocked)),
            span(reading(start, "awake", clocked), reading(end, "awake", clocked)))


def awake_span_or_wall(start, end, clocked):
    """Seconds between two event marks on the awake clock, or on the wall clock when that is shorter
    or the awake clock is unreadable; None when neither can be read."""
    wall, awake = wall_and_awake_spans(start, end, clocked)
    return wall if awake is None or wall < awake else awake


def planned_steps(path):
    """(number of steps the ledger at `path` plans, or None; number of ticked full-suite lines; number of done steps not
    still refactor pending)."""
    try:
        with open(path, "rb") as f:
            text = decode_ledger(f.read())
    except OSError:
        return None, 0, 0
    steps = ledger_steps(text)
    records = "".join("\t".join(record) + "\n" for record in steps)
    full_suite = sum(1 for record in steps if record.state == "done" and record.kind == "full-suite")
    done = sum(1 for record in steps if record.state == "done" and record.pending == "0")
    return counted(len(records.splitlines())), full_suite, done


def structural_inconsistency(structural):
    """What is self-contradictory in the structural-pass mark (a dict), or None when nothing is."""
    if "stopped" not in structural:
        return "the mark carries no stopped"
    if "transforms" in structural:
        if "budget" not in structural:
            return "transforms=%s without a budget" % structural["transforms"]
        if structural["stopped"] == "budget-spent" and int(structural["transforms"]) < int(structural["budget"]):
            return ("stopped=budget-spent, but transforms=%s is below budget=%s"
                    % (structural["transforms"], structural["budget"]))
        if structural["stopped"] not in ("candidates-done", "budget-spent", "nothing-structural"):
            return ("stopped=%s is not one of candidates-done, budget-spent, nothing-structural"
                    % structural["stopped"])
    return None


def refactor_total(label, marks):
    """(label, passes, transforms landed or None, passes that landed nothing or None, [(stop reason, passes)])
    over refactor marks; the two counts are None when a mark's transforms is not a number."""
    moved = [mark.get("transforms", "") for mark in marks]
    reasons = {}
    for mark in marks:
        reasons[mark["stopped"]] = reasons.get(mark["stopped"], 0) + 1
    numeric = all(count.isdigit() for count in moved)
    return (label, len(marks), sum(map(int, moved)) if numeric else None,
            moved.count("0") if numeric else None, sorted(reasons.items()))


def refactor_totals(passes, structural, structural_marked):
    """One `refactor_total` per step that had a refactor pass, then one for the issue (the structural pass
    counted when it was marked); [] when no pass and no structural mark exists."""
    if not (passes or structural_marked):
        return []
    by_step = {}
    for each in passes:
        by_step.setdefault(each["step"], []).append(each["mark"])
    every = [mark for marks in by_step.values() for mark in marks]
    rows = [refactor_total(step, marks) for step, marks in by_step.items()]
    if structural_marked:
        every = every + [dict(structural, transforms=structural.get("transforms", ""))]
    return rows + [refactor_total("issue", every)]


def is_revise_green(name):
    return name == "revise-green" or name.startswith("revise-green-")


def revise_green_outcomes(marks, models):
    """Per model that answered a revise-green leaf: its leaves, and the PASS and REJECT counts of the first green
    `verdict` event of the same step after each."""
    outcomes = {}
    for at, mark in enumerate(marks):
        if mark.get("event") != "launch" or not is_revise_green(str(mark.get("name", ""))):
            continue
        key = (mark.get("step", ""), mark.get("phase", ""), mark.get("attempt", ""), mark.get("actor"))
        counts = outcomes.setdefault(models.get(key) or "not recorded", {"leaves": 0, "PASS": 0, "REJECT": 0})
        counts["leaves"] += 1
        verdict = next((later.get("verdict") for later in marks[at + 1:] if later.get("event") == "verdict"
                        and later.get("phase") == "green" and later.get("step", "") == key[0]), None)
        if verdict in ("PASS", "REJECT"):
            counts[verdict] += 1
    return outcomes


def launched_efforts(marks):
    """The efforts the run's verifier leaves were launched at, as their `launch` events record them: sorted, joined by
    commas, empty when none carries one; an effort that is not a string is skipped."""
    return ",".join(sorted({mark["effort"] for mark in marks if mark.get("event") == "launch"
                            and isinstance(mark.get("effort"), str) and mark["effort"]}))


BESIDE = "the run whose .tdd/ holds the journal"


def fold_sources(path, run):
    """(run directory or None, the file the conductor's records sit beside or None, pin roots or None), as `fold`
    takes `run`."""
    if run is BESIDE:
        return os.path.dirname(os.path.dirname(os.path.abspath(path))), path, pin_roots()
    if run is not None:
        return run, run_dir.run_file(run, "events.jsonl"), pin_roots(run)
    return None, None, None


def tallied(marks):
    """(models, clocked, the `Tally` that has taken every mark)."""
    clocked = bool(marks) and all("awake" in mark for mark in marks if "ts" in mark)
    models = {(mark.get("step", ""), mark.get("phase", ""), mark.get("attempt", ""), mark.get("actor")):
              mark["model"] for mark in marks if mark.get("event") == "usage" and "model" in mark}
    tally = Tally(models, clocked)
    for line in marks:
        tally.take(line)
    return models, clocked, tally


def ending_fields(marks, run, cut):
    """The `Fold` fields `ended`, `cause` and `ending`; `cut` is the standing cut's mark, or None."""
    if run is None:
        ending = run_end.standing_mark(marks)
        ended, cause = (True, run_end.MARKS[ending["event"]]) if ending else (None, None)
    else:
        ended, cause, ending = run_end.run_end(run)
        if cut is not None and not ending:  # the run's own end is read off its events file, which a cut never ends
            ended, cause, ending = True, run_end.MARKS["done"], cut
    return {"ended": ended, "cause": cause, "ending": ending or None}


def timing_fields(marks, tally, ending, clocked):
    wall_span, awake_span = wall_and_awake_spans(tally.opening, ending, clocked)
    return {"step_walls": {step: awake_span_or_wall(tally.spent.get(step, {}).get("step-start"),
                                                    tally.spent.get(step, {}).get("step-done"), clocked)
                           for step in tally.steps},
            "issue_wall": None if ending is None else launch_sums(marks)[0],
            "asleep": None if awake_span is None or wall_span is None else max(0, wall_span - awake_span)}


def progress_fields(tally, ledger):
    planned, full_suite, ledger_done = planned_steps(ledger) if ledger is not None else (None, 0, 0)
    return {"planned": planned, "steps_done": counted(max(len(tally.recovered) + full_suite, ledger_done))}


def operator_sessions_of(marks):
    """(label, turns, cache tokens read, dollars) per dev transcript found."""
    transcripts = tunables.get("VERI_SESSION_TRANSCRIPTS")
    first_event = min((mark["ts"] for mark in marks if "ts" in mark), default=None)
    done_at = max((mark["ts"] for mark in marks if mark.get("event") == "done" and "ts" in mark), default=None)
    operator_sessions = []
    for label, command in (("Dev", "/vdev"),):
        found = session_spend(transcripts, command, first_event, done_at) if transcripts else None
        if found:
            operator_sessions.append((label,) + found)
    return operator_sessions


def refactor_fields(tally, ending):
    passes = [{"step": step, "pass": index, "mark": mark, "verdict": spent_by["verdict"],
               "revise": spent_by["revise"], "wall": spent_by[WALL], "dollars": spent_by[DOLLARS]}
              for (step, index), (mark, spent_by) in tally.passes.items()]
    structural = tally.structural
    structural_marked = structural is not None and "stopped" in structural
    if structural is None and ending is not None and ending.get("event") == "done":
        structural = {"stopped": "not marked"}
    return {"passes": passes, "structural": structural, "structural_marked": structural_marked,
            "structural_inconsistency": None if structural is None else structural_inconsistency(structural),
            "refactor_totals": refactor_totals(passes, structural, structural_marked)}


def green_reject_fields(tally):
    green_rejects = [(step, attempt, "none" if route is None else route, check, reason)
                     for step, attempt, route, check, reason in tally.green_rejects]
    routes = collections.Counter(route for _step, _attempt, route, _check, _reason in green_rejects)
    checks = collections.Counter(check for _step, _attempt, _route, check, _reason in green_rejects)
    return {"green_rejects": green_rejects,
            "green_reject_routes": sorted(routes.items(), key=lambda item: (-item[1], item[0])),
            "green_reject_checks": sorted(item for item in checks.items() if item[0]) + [("unnamed", checks[""])]}


def tally_fields(tally):
    """The `Fold` fields read straight off the tally."""
    return {"phases": tally.counts, "leaves": tally.leaves, "by_model": tally.by_model, "lost": tally.lost(),
            "steps": tally.steps, "step_marks": tally.spent, "tier_runs": tally.tier_runs,
            "adjudications": tally.adjudications, "switched_off": tally.switched_off,
            "switched_off_by": tally.switched_off_by, "conductor_counted": bool(tally.conductor_lines),
            "total": tally.total, "launch_costs": tally.launch_costs,
            "launch_cost_missing": tally.launch_cost_missing, "gradings": tally.gradings,
            "first_tries": tally.first_tries()}


LANE_EVENTS = {"bail": ("Bail", "cause"), "vish-takeover": ("Switch to vish", "mode")}


def journal_fields(marks, models):
    """The `Fold` fields read off the marks and the models that answered them."""
    return {"by_model_shown": bool(models) or any(mark.get("event") == "launch" and "model" in mark
                                                  for mark in marks),
            "bails": [{key: mark.get(key) for key in ("cause", "classification", "phase", "step")}
                      for mark in marks if mark.get("event") == "bail"],
            "bails_and_switches": [(label, mark.get("ts"), mark.get(key)) for mark in marks
                                   for event, (label, key) in LANE_EVENTS.items()
                                   if mark.get("event") == event and "ts" in mark],
            "flaked": [name for mark in marks if mark.get("event") == "suite-flake"
                       for name in str(mark.get("files", "")).split(",")],
            "model_knobs": dict({knob: tunables.read(knob) for knob in
                                 ["VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE",
                                  "VERI_MODEL_REVISE_GREEN"]},
                                VERI_EFFORT_VERIFIER=launched_efforts(marks)),
            "revise_green": revise_green_outcomes(marks, models),
            "runs": runs_of(marks), "stages": stages_of(marks), "reject_outcomes": reject_outcomes(marks)}


def session_spend(directory, command, since, until=None):
    for name in sorted(os.listdir(directory)):
        with open(os.path.join(directory, name)) as lines:
            rows = [json.loads(line) for line in lines]
        if not rows[0]["message"]["content"].startswith(command):
            continue
        return priced_turns(rows, since, until)
    return None
