"""metrics.sh's report, rendered in-process, in two stages.

    fold(issue, events_path, ledger_path) -> Fold    what the report says: reads the event log, the ledger,
                                                     the conductor stream log, the transcripts and the
                                                     environment; computes every number; prints nothing
    layout(fold)                                     how it is printed: reads only the Fold
    render(...) is layout(fold(...)); report() captures it as text, main() is the CLI.

A Fold holds plain data. Tables are {key: {column: number}} dicts (phases, by_model, lost, steps; `total` is
one such row), columns named by PHASE_COLUMNS, STEP_COLUMNS, LOST_COLUMNS, COST_COLUMNS. Fields:
  header     issue, clocked, issue_wall, asleep, steps_done, planned, ended, cause, ending, lane, flaked,
             pinned, model_knobs, models
  tables     phases, leaves, by_model (+ by_model_shown), lost, steps (+ step_marks, step_walls), tier_runs,
             adjudications, switched_off, switched_off_by, total, green_rejects (+ green_reject_routes,
             green_reject_checks), launch_costs (+ launch_cost_missing), gradings, first_tries, revise_green, runs,
             stages, reject_outcomes, former
  refactor   passes (one dict per pass), structural (+ structural_marked, structural_inconsistency),
             refactor_totals
  conductor  conductor_counted, sessions, turn_rows (+ .families, .session_contexts, .estimated),
             conductor_spend, conductor_turns, conductor_session_count, conductor_model, conductor_priced,
             conductor_some_priced, conductor_estimated, conductor_by_phase, operator_sessions
  raw        marks (the event log)
A number that cannot be known is None; layout prints it as "unknown" or "?"."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import dataclasses
import io
import json
import os
import sys
import tempfile

import run_dir
import run_pins
import run_ref
import tunables
from event_log import read_events
from journal_files import write_whole
from metrics_fields import (
    BESIDE,
    conductor_by_phase,
    ending_fields,
    fold_sources,
    green_reject_fields,
    journal_fields,
    operator_sessions_of,
    progress_fields,
    refactor_fields,
    tallied,
    tally_fields,
    timing_fields,
)
from metrics_fields import session_spend as session_spend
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
from metrics_runs import span as span
from metrics_runs import stages_of as stages_of
from metrics_runs import whole as whole
from metrics_sessions import COMMENT_FAMILIES as COMMENT_FAMILIES
from metrics_sessions import DOLLARS, read_conductor
from metrics_sessions import conductor_sessions as conductor_sessions
from metrics_tally import FIRST_TRY_KEYS as FIRST_TRY_KEYS
from metrics_tally import ROLES as ROLES
from metrics_tally import STEP_COLUMNS as STEP_COLUMNS
from metrics_tally import SWITCHED_OFF_EVENTS as SWITCHED_OFF_EVENTS
from metrics_tally import UNNAMED as UNNAMED
from metrics_tally import reading as reading
from prices import PRICES as PRICES
from prices import cache_write_tokens as cache_write_tokens
from prices import family as family

USAGE = "usage: metrics.sh <issue-number> [--json]"
JSON = "--json"
# the skip events counted on the "Verifiers switched off:" line beside refactor's own count


@dataclasses.dataclass
class Fold:
    """What the report says, as plain data; `layout` prints it and reads nothing else."""
    issue: str
    marks: list                 # every event of the log, each reworded step named by its latest text (reworded)
    clocked: bool               # whether every timed event carries an awake-clock reading
    models: dict                # (step, phase, attempt, actor) -> the model(s) that answered
    phases: dict                # phase -> {PHASE_COLUMNS: number}
    leaves: dict                # leaf kind (launch name less a trailing -<digits>, or "unnamed") ->
                                # {PHASE_COLUMNS: number}
    by_model: dict              # (role, model) -> {PHASE_COLUMNS: number}
    lost: dict                  # phase -> {LOST_COLUMNS: number}
    steps: dict                 # step -> {STEP_COLUMNS: number}
    step_marks: dict            # step -> the marks its events left (budgets, kind, start/done events)
    passes: list                # one dict per refactor pass: step, pass, mark, verdict, revise, wall, dollars
    tier_runs: dict             # test tier -> [seconds as text, in run order]
    adjudications: dict         # outcome -> count
    switched_off: int           # refactor verifiers switched off
    switched_off_by: dict       # phase -> verifiers switched off, every phase but refactor
    conductor_counted: bool     # whether the log carries the conductor's own usage event
    total: dict                 # {COST_COLUMNS: number}, leaves only until the conductor is added
    total_includes_conductor: bool   # the conductor's spend is in `total`: its usage event, or a priced session
    structural: object          # the structural-pass event, else {"stopped": "not marked"} for a landed run, else None
    by_model_shown: bool        # a model answered, or a launch named one
    ended: bool                 # whether the run is over (run_end's answer)
    cause: object               # why it ended without an ending mark: "usage-limit", "killed" or None
    ending: object              # the mark that ended the run (done, stop or bail event), or None
    bails: list                 # every bail event in log order, as {cause, classification, phase, step}; a key the
                                # event lacks is None
    bails_and_switches: list    # (label, ts, cause or mode) of every bail and vish-takeover event in log order
    issue_wall: object          # seconds summed over the launches, or None while the run has no ending
    asleep: object              # seconds of that span the machine was not running, or None
    steps_done: object          # steps recovered plus ticked full-suite lines, or the ledger's done steps when
                                # more, or None when zero
    planned: object             # steps the ledger plans, or None
    lane: str                   # the label the run was opted in by
    flaked: list                # files named by suite-flake events
    pinned: str                 # the phases whose verifiers the run skipped (VERI_SKIP_VERIFY, pinned)
    model_knobs: dict           # VERI_MODEL* knob -> its value, and VERI_EFFORT_VERIFIER -> the launch events'
                                # efforts; falsy when unset
    sessions: list              # the stream log's sessions (result records, a trailing open one); [] when the stream
                                # log is missing
    turn_rows: list             # the conductor's turns as [number, dollars text, context text], with .estimated,
                                # .session_contexts (tokens per turn, per session) and .families (comment family
                                # -> [turns, output tokens, dollars])
    conductor_spend: float      # dollars over every usage line and unmatched session, already added into `total`
    conductor_turns: int
    conductor_session_count: int     # the conductor's usage lines plus the `sessions` none of them matches
    conductor_starts: list      # per conductor usage line, its first-turn cache read and write tokens
    conductor_model: str        # the conductor model the launcher recorded, "" when none
    conductor_priced: bool      # every session carries a price
    conductor_some_priced: bool
    conductor_estimated: bool   # some session has no result record yet
    operator_sessions: list     # (label, turns, cache tokens read, dollars) per dev transcript found
    step_walls: dict            # step -> seconds between its start and done marks, or None
    structural_marked: bool     # the structural-pass event carries a stopped
    structural_inconsistency: object   # what contradicts itself in the structural mark, or None
    refactor_totals: list       # refactor_total rows: each step with a pass, then the issue
    green_rejects: list         # (step, attempt, route, check, reason) per green REJECT verdict, in log order
    green_reject_routes: list   # (route, count) over green_rejects, by count descending, then route
    green_reject_checks: list   # (check, count) over green_rejects, by check ascending, then ("unnamed", count)
    launch_costs: dict          # (actor, model) -> {LAUNCH_COLUMNS: tokens}, leaf usage events with first-turn fields
    launch_cost_missing: int    # leaf usage events without the first-turn fields
    gradings: dict              # the grading events: count, PASS, REJECT, $ (summed cost_usd), efforts (a set)
    first_tries: dict           # phase -> {FIRST_TRY_KEYS: count}: steps with a PASS or REJECT verdict of the phase,
                                # those whose first such verdict was PASS, and the phase's revise events
    revise_green: dict          # answering model -> {leaves, PASS, REJECT}: revise-green leaves, and the first green
                                # verdict of the same step after each
    runs: list                  # one dict per run of the issue, in order: index, ended, cause, wall_seconds,
                                # awake_seconds, sessions, leaves, cost_usd (runs_of)
    stages: dict                # stage -> {STAGE_KEYS: number}, for each stage the journal marked (stages_of)
    conductor_by_phase: object  # window -> {BY_PHASE_KEYS}, the conductor's turns per phase; None when no session
                                # was read
    reject_outcomes: list       # (phase, step, outcome) per REJECT verdict, in log order (reject_outcomes)
    former: dict                # step's latest text -> its earlier texts in order, for each reworded step (reworded)


def fold(issue, path, ledger, run=BESIDE, cut=False):
    """Read the journal at `path` (and the ledger and files beside it) into a `Fold`; prints nothing. `run` is the run
    directory whose end, conductor stream log and pins are read: by default the one whose `.tdd/` holds `path`; None
    reads the journal alone (the ledger too may be None), whose run has ended only when a mark ends it (else `ended`
    is None: not known) and whose conductor spend is not known. `cut` reads a standing `metrics-cut` line as the
    run's `done` (cut_as_done): the markdown report takes it, the JSON figures never do."""
    run, beside, roots = fold_sources(path, run)
    marks, former = reworded(read_events(path))
    marks, cut = cut_as_done(marks) if cut else (marks, None)
    models, clocked, tally = tallied(marks)
    ends = ending_fields(marks, run, cut)
    pinned = (run_pins.skip_verify(issue, *roots) or "") if run is not None else ""
    conductor = read_conductor(issue, beside, roots, tally)
    return Fold(issue=issue, marks=marks, former=former, clocked=clocked, models=models, pinned=pinned,
                lane=tunables.get("VERI_LABEL", unless_empty=True), operator_sessions=operator_sessions_of(marks),
                total_includes_conductor=bool(tally.conductor_lines) or conductor["conductor_some_priced"],
                conductor_by_phase=conductor_by_phase(marks, conductor["turn_rows"].turns)
                if conductor["sessions"] else None,
                **ends, **conductor, **timing_fields(marks, tally, ends["ending"], clocked),
                **progress_fields(tally, ledger), **refactor_fields(tally, ends["ending"]),
                **green_reject_fields(tally), **tally_fields(tally), **journal_fields(marks, models))


def render(issue, path, ledger):
    """Print the report of `issue`: the journal at `path` and the ledger at `ledger`, folded then laid out, a standing
    `metrics-cut` line read as the run's end (#4332)."""
    layout(fold(issue, path, ledger, cut=True))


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
    return 0, report(issue, ".tdd/events.jsonl", run_dir.ledger(".", issue)), ""


JSON_KEYS = {"attempts": "attempts", "PASS": "pass", "REJECT": "reject", "kills": "kills", WALL: "wall_seconds",
             API: "api_seconds", "retries": "retries", "no-verdict": "no_verdict",
             **{heading: field for heading, field in COSTS}, "turns": "turns", DOLLARS: "cost_usd"}


def json_row(row_counts, columns):
    """A table row's `columns` under their JSON key names."""
    return {JSON_KEYS[column]: row_counts[column] for column in columns}


def as_json(f):
    """The run's figures as one JSON-ready object, read off a `Fold` alone (PRD 035.1)."""
    done = f.ending if f.ending is not None and f.ending.get("event") == "done" else {}
    return {"run": {"issue": f.issue, "outcome": outcome(f), "wall_seconds": whole(done.get("wall_seconds")),
                    "awake_seconds": whole(done.get("awake_seconds")), "bails": f.bails},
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
            "total": dict(json_row(f.total, COST_COLUMNS), includes_conductor=f.total_includes_conductor)}


def conductor_json(f):
    """The conductor's own spending over its sessions; `cost_usd` and `turns` are None when no session was counted, and
    `cost_usd` also when none carries a price (a partial figure is the priced sessions' sum, `priced` "partial")."""
    priced = True if f.conductor_priced else "partial" if f.conductor_some_priced else False
    return {"cost_usd": f.conductor_spend if priced else None,
            "turns": f.conductor_turns if f.conductor_session_count else None,
            "sessions": f.conductor_session_count, "starts": f.conductor_starts, "model": f.conductor_model or None,
            "estimated": f.conductor_estimated, "priced": priced, "by_phase": f.conductor_by_phase}


def print_json(issue, path, ledger):
    """Print `as_json` of the journal at `path` as one JSON object, nothing before it is whole."""
    sys.stdout.write(json.dumps(as_json(fold(issue, path, ledger)), indent=2) + "\n")


def publish(target, issue, journal, ledger, run):
    """Write `as_json` of the journal at `journal` (the ledger and run directory as `fold` takes them) to `target`:
    a temporary file beside it renamed over it, so a reader sees the old file or the new one, never part of one; the
    temporary file is removed when anything fails, and the error raised."""
    write_whole(target, json.dumps(as_json(fold(issue, journal, ledger, run=run)), indent=2) + "\n")


def main(argv):
    if not argv or argv[0] in ("", JSON) or argv[1:] not in ([], [JSON]):
        sys.stderr.write(USAGE + "\n")
        return 2
    issue = argv[0]
    write = print_json if argv[1:] == [JSON] else (lambda *where: report(*where, stream=sys.stdout))
    events = ".tdd/events.jsonl"
    carried = None if has_events(events, issue) else run_ref.read(issue, "events.jsonl", ".")
    if not carried:
        write(issue, events, run_dir.ledger(".", issue))
        return 0
    with tempfile.TemporaryDirectory() as elsewhere:
        os.mkdir(os.path.join(elsewhere, ".tdd"))
        fetched = os.path.join(elsewhere, events)
        with open(fetched, "w", encoding="utf-8") as f:
            f.write(carried)
        write(issue, fetched, run_dir.ledger(".", issue))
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
