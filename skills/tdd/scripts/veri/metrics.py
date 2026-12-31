"""metrics.sh's report, rendered in-process, in two stages.

    metrics_fold.fold(Journal(issue, events_path, ledger_path)) -> Fold   what the report says, as plain data
    layout(fold)                                                  how it is printed: reads only the Fold
    render(...) is layout(metrics_fold.fold(...)); report() captures it as text, main() is the CLI.

as_json(fold) is the same figures as one JSON object, which print_json() prints and publish() writes."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import io
import json
import os
import sys
import tempfile

import event_table
import metrics_fold
import run_dir
import run_ref
from event_log import read_events
from journal_files import write_whole
from metrics_fold import Journal as Journal
from metrics_pricing import priced_turns as priced_turns
from metrics_print import API as API
from metrics_print import BUDGETS as BUDGETS
from metrics_print import CELL_MARKS as CELL_MARKS
from metrics_print import COST_COLUMNS as COST_COLUMNS
from metrics_print import COSTS as COSTS
from metrics_print import COUNTS as COUNTS
from metrics_print import CROSSED as CROSSED
from metrics_print import FIRST_TURN as FIRST_TURN
from metrics_print import KIND as KIND
from metrics_print import LAUNCH_COLUMNS as LAUNCH_COLUMNS
from metrics_print import LEAVES as LEAVES
from metrics_print import LOST_COLUMNS as LOST_COLUMNS
from metrics_print import MARK_COLUMNS as MARK_COLUMNS
from metrics_print import MONEY as MONEY
from metrics_print import NOT_APPLICABLE as NOT_APPLICABLE
from metrics_print import PHASE_COLUMNS as PHASE_COLUMNS
from metrics_print import REWORK_COST as REWORK_COST
from metrics_print import REWORK_WALL as REWORK_WALL
from metrics_print import SPLIT as SPLIT
from metrics_print import STAGE_HEADINGS as STAGE_HEADINGS
from metrics_print import STEP_COUNTS as STEP_COUNTS
from metrics_print import TIMES as TIMES
from metrics_print import UNBUDGETED_PHASES as UNBUDGETED_PHASES
from metrics_print import UNKNOWN as UNKNOWN
from metrics_print import WALL as WALL
from metrics_print import WASTE_COST as WASTE_COST
from metrics_print import WASTE_WALL as WASTE_WALL
from metrics_print import layout as layout
from metrics_print import outcome as outcome
from metrics_print import rework_figures as rework_figures
from metrics_runs import CUT as CUT
from metrics_runs import REJECT_OUTCOMES as REJECT_OUTCOMES
from metrics_runs import RUN_ENDINGS as RUN_ENDINGS
from metrics_runs import STAGE_ENDS as STAGE_ENDS
from metrics_runs import STAGE_KEYS as STAGE_KEYS
from metrics_runs import cut_as_done as cut_as_done
from metrics_runs import reject_outcome as reject_outcome
from metrics_runs import reject_outcomes as reject_outcomes
from metrics_runs import rejects_json as rejects_json
from metrics_runs import reworded as reworded
from metrics_runs import runs_of as runs_of
from metrics_runs import stages_of as stages_of
from metrics_runs import whole as whole
from metrics_sessions import COMMENT_FAMILIES as COMMENT_FAMILIES
from metrics_sessions import DOLLARS
from metrics_sessions import conductor_sessions as conductor_sessions
from metrics_tally import FIRST_TRY_KEYS as FIRST_TRY_KEYS
from metrics_tally import ROLES as ROLES
from metrics_tally import STEP_COLUMNS as STEP_COLUMNS
from metrics_tally import SWITCHED_OFF_EVENTS as SWITCHED_OFF_EVENTS
from metrics_tally import UNNAMED as UNNAMED
from prices import PRICES as PRICES
from prices import cache_write_tokens as cache_write_tokens
from prices import family as family

USAGE = "usage: metrics.sh <issue-number> [--json]"
JSON = "--json"
WORKDIR = "."


def render(issue, path, ledger):
    """Print the report of `issue`: the journal at `path` and the ledger at `ledger`, folded then laid out, a standing
    `metrics-cut` line read as the run's end (#4332)."""
    layout(metrics_fold.fold(metrics_fold.Journal(issue, path, ledger), cut=True))


def report(issue, events_path, ledger_path, stream=None):
    out = io.StringIO() if stream is None else stream
    with contextlib.redirect_stdout(out):
        render(issue, events_path, ledger_path)
    return out.getvalue() if stream is None else None


def rendered(issue):
    """The report of `issue` read from the working directory's `.tdd`; answer `(code, stdout, stderr)` as text.

    Code 0 with the report on stdout, or code 2 with the usage line on stderr when `issue` is
    empty. Prints nothing; a missing or unreadable file raises as `report` does. Built on `report`.
    """
    if not issue:
        return 2, "", USAGE + "\n"
    return 0, report(issue, ".tdd/events.jsonl", run_dir.ledger(WORKDIR, issue)), ""


def json_row(row_counts, columns):
    """A table row's `columns` under their JSON key names."""
    json_keys = {"attempts": "attempts", "PASS": "pass", "REJECT": "reject", "kills": "kills", WALL: "wall_seconds",
                 API: "api_seconds", "retries": "retries", "no-verdict": "no_verdict",
                 **{heading: field for heading, field in COSTS}, "turns": "turns", DOLLARS: "cost_usd"}
    return {json_keys[column]: row_counts[column] for column in columns}


def as_json(f):
    """The run's figures as one JSON-ready object, read off a `Fold` alone (PRD 035.1)."""
    done = f.ending if f.ending is not None and f.ending.get("event") == "done" else {}
    rework = rework_figures(f)
    return {"run": {"issue": f.issue, "outcome": outcome(f), "wall_seconds": whole(done.get("wall_seconds")),
                    "awake_seconds": whole(done.get("awake_seconds")), "bails": f.bails,
                    "github_calls": sum(f.github_calls.values()) or None, "caused_by": f.caused_by},
            "runs": f.runs,
            "stages": f.stages,
            "phases": {phase: dict(json_row(row_counts, PHASE_COLUMNS),
                                   **f.first_tries.get(phase, dict.fromkeys(FIRST_TRY_KEYS, 0)),
                                   rejects=rejects_json(f.reject_outcomes, lambda of, _step, phase=phase: of == phase))
                       for phase, row_counts in f.phases.items()},
            "leaves": {kind: json_row(row_counts, PHASE_COLUMNS) for kind, row_counts in f.leaves.items()},
            # a step's wall is the markdown's: its start-to-done span, not its leaves' summed seconds
            "steps": [dict(json_row(row_counts, STEP_COLUMNS), text=step, wall_seconds=f.step_walls[step],
                           rejects=rejects_json(f.reject_outcomes, lambda _phase, of, step=step: of == step),
                           former=list(f.former.get(step, [])))
                      for step, row_counts in f.steps.items()],
            "conductor": conductor_json(f),
            "rework": {**rework, "conductor": rework.get("conductor"), "total": rework.get("total")}
                      if f.leaves else None,
            "codebase_health": codebase_health(f.marks),
            "total": dict(json_row(f.total, COST_COLUMNS), includes_conductor=f.total_includes_conductor)}


def codebase_health(marks):
    """The figures of the last `codebase-health` event in the event table's key order, or None with no such event."""
    last = next((mark for mark in reversed(marks) if mark.get("event") == "codebase-health"), None)
    if last is None:
        return None
    return {key: whole(last[key]) if event_table.format("codebase-health", key)[0] == "whole" else last[key]
            for key in event_table.keys("codebase-health") if key in last}


def conductor_json(f):
    """The conductor's own spending over its sessions; `cost_usd` and `turns` are None when no session was counted, and
    `cost_usd` also when none carries a price (a partial figure is the priced sessions' sum, `priced` "partial")."""
    priced = True if f.conductor_priced else "partial" if f.conductor_some_priced else False
    return {"cost_usd": f.conductor_spend if priced else None,
            "turns": f.conductor_turns if f.conductor_session_count else None,
            "sessions": f.conductor_session_count, "starts": f.conductor_starts, "model": f.conductor_model or None,
            "estimated": f.conductor_estimated, "priced": priced, "by_phase": f.conductor_by_phase,
            "by_kind": f.conductor_by_kind}


def print_json(issue, path, ledger):
    """Print `as_json` of the journal at `path` as one JSON object, nothing before it is whole."""
    sys.stdout.write(json.dumps(as_json(metrics_fold.fold(metrics_fold.Journal(issue, path, ledger))), indent=2) + "\n")


def publish(target, journal):
    """Write `as_json` of `journal`, a `metrics_fold.Journal`, to `target`: a temporary file beside it renamed over it,
    so a reader sees the old file or the new one, never part of one; the temporary file is removed when anything fails,
    and the error raised."""
    write_whole(target, json.dumps(as_json(metrics_fold.fold(journal)), indent=2) + "\n")


def main(argv):
    if not argv or argv[0] in ("", JSON) or argv[1:] not in ([], [JSON]):
        sys.stderr.write(USAGE + "\n")
        return 2
    issue = argv[0]
    write = print_json if argv[1:] == [JSON] else (lambda *where: report(*where, stream=sys.stdout))
    events = ".tdd/events.jsonl"
    carried = None if has_events(events, issue) else run_ref.read(issue, "events.jsonl", WORKDIR)
    if not carried:
        write(issue, events, run_dir.ledger(WORKDIR, issue))
        return 0
    with tempfile.TemporaryDirectory() as elsewhere:
        os.mkdir(os.path.join(elsewhere, ".tdd"))
        fetched = os.path.join(elsewhere, events)
        with open(fetched, "w", encoding="utf-8") as f:
            f.write(carried)
        write(issue, fetched, run_dir.ledger(WORKDIR, issue))
    return 0


def has_events(path, issue):
    """Whether the journal at <path> holds an event of <issue>, or one naming no issue (an event written with no run
    context belongs to the run whose journal holds it); False when it is missing."""
    try:
        return any(str(mark.get("issue") or issue) == issue for mark in read_events(path, skip_unreadable=True))
    except FileNotFoundError:
        return False


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
