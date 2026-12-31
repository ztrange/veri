"""The report's printing: a Fold laid out as markdown, and the tables' figures and words."""
from typing import NamedTuple

from metrics_runs import REJECT_OUTCOMES, STAGE_KEYS, rejects_json
from metrics_sessions import COST_KEY, DOLLAR_FIGURE, DOLLARS, UNPRICED

COUNTS = ["attempts", "PASS", "REJECT", "kills"]

STEP_COUNTS = COUNTS + ["retries", "no-verdict"]

BUDGETS = ["revise", "refactor", "stopped"]

CROSSED = "crossed at"

SPLIT = "split"

CELL_MARKS = {"step-over-budget": (CROSSED, "spent"), "step-split": (SPLIT, "at")}

MARK_COLUMNS = [column for column, _ in CELL_MARKS.values()]

KIND = "kind"

TIMES = ["wall s", "API s"]
WALL, API = TIMES

COSTS = [("turns", "num_turns"),
         ("input", "input_tokens"),
         ("output", "output_tokens"),
         ("cache read", "cache_read_input_tokens"),
         ("cache creation", "cache_creation_input_tokens"),
         ("$", COST_KEY)]

COST_COLUMNS = [heading for heading, _ in COSTS]

FIRST_TURN = [("first-turn cache creation", "first_turn_cache_creation_input_tokens"),
              ("first-turn cache read", "first_turn_cache_read_input_tokens"),
              ("first-turn input", "first_turn_input_tokens")]

LEAVES = "leaves"

LAUNCH_COLUMNS = [LEAVES] + [heading for heading, _ in FIRST_TURN]

REWORK_WALL, REWORK_COST = "rework wall s", "rework $"

WASTE_WALL, WASTE_COST = "waste wall s", "waste $"

LOST_COLUMNS = [REWORK_WALL, REWORK_COST, WASTE_WALL, WASTE_COST]

MONEY = {DOLLARS, REWORK_COST, WASTE_COST}

PHASE_COLUMNS = COUNTS + TIMES + COST_COLUMNS

UNKNOWN = "unknown"

MISSING = "?"

RIGHT = "---:"

NOT_APPLICABLE = "n/a"

UNBUDGETED_PHASES = {"cover", "transform", "diff"}


def known(number):
    """`number` as text, or "unknown" when it is None."""
    return UNKNOWN if number is None else "%d" % number

def row(cells):
    print("| " + " | ".join(cells) + " |")

def figure(column, value):
    return "%.2f" % value if column in MONEY else "%d" % value

def figures(row_counts, columns):
    return [figure(c, row_counts[c]) for c in columns]

def refactor_spent(mark):
    """"transforms/budget" of a refactor mark, "?" for a part it lacks."""
    return "%s/%s" % (mark.get("transforms", MISSING), mark.get("budget", MISSING))

def budget_cells(mark):
    """The revise, refactor and stopped cells of a step's row, from the budget marks its events left."""
    phases = mark.get("revise phases", {})
    leaf_phases = mark.get("leaf phases")
    if leaf_phases and leaf_phases <= UNBUDGETED_PHASES and not phases and not mark.get("refactor"):
        return [NOT_APPLICABLE] * len(BUDGETS)
    named = len(phases) > 1
    revise = ", ".join(("%s " % phase if named else "") + "%d/%s" % (count, budget or MISSING)
                       for phase, (count, budget) in phases.items()) or UNKNOWN
    if mark.get("refactor"):
        refactor = "%s/%s" % (mark.get("transforms") or MISSING, mark["refactor"])
    else:
        refactor = UNKNOWN
    return [revise, refactor, mark.get("stopped") or UNKNOWN]

def step_cells(f, step):
    """The text cells after the counts in a step's row: wall, budgets, crossing and split marks, kind."""
    mark = f.step_marks.get(step, {})
    return ([known(f.step_walls[step])] + budget_cells(mark) + [mark.get(column, "") for column in MARK_COLUMNS]
            + [mark.get(KIND, "full")])

def heading_block(heading):
    print()
    print(heading)
    print()

def table_head(heading, key_column, columns, aligns):
    heading_block(heading)
    row([key_column] + columns)
    row(["---"] + aligns)

class Section(NamedTuple):
    """A table of `columns` per key; `text` is ((extra headings), cells_for(key)); `estimate` marks the dollars."""
    heading: str
    key_column: str
    columns: list
    table: dict
    text: tuple = None
    estimate: bool = False

def section(spec):
    heading, key_column, columns, table, text, estimate = spec
    headings, cells_for = text or ((), None)
    headings = list(headings)
    table_head(heading, key_column, columns + headings,
               [RIGHT] * len(columns) + ["---"] * len(headings))
    for key, row_counts in table.items():
        cells = [key] + figures(row_counts, columns)
        if estimate:
            at = columns.index(DOLLARS) + 1
            cells[at] += " (estimate)"
        row(cells + (cells_for(key) if cells_for else []))

def tier_section(heading, key_column, tier_runs):
    width = max([len(runs) for runs in tier_runs.values()] or [0])
    table_head(heading, key_column,
               ["run %d s" % (i + 1) for i in range(width)], [RIGHT] * width)
    for tier, runs in tier_runs.items():
        row([tier] + runs + [""] * (width - len(runs)))

def print_outcome_sentence(f):
    """The Outcome sentence: how the run ended."""
    ending = f.ending
    said = outcome(f)
    if said == "running":
        print("Outcome: none yet — the run is still going.")
    elif said == "usage-limit":
        print("Outcome: the run hit a usage limit.")
    elif said == "killed":
        print("Outcome: the run was killed — its conductor's latest launch left no result.")
    elif said == UNKNOWN:
        print("Outcome: %s — the log carries no mark ending the run." % UNKNOWN)
    elif said == "landed":
        print("Outcome: the run landed — its draft PR is %s."
              % (ending.get("pr") or UNKNOWN))
    elif said == "stopped":
        print("Outcome: the run was stopped — mode %s, at %s."
              % (ending.get("mode") or UNKNOWN, ending.get("at") or UNKNOWN))
    else:
        print("Outcome: the run bailed — %s, a %s failure."
              % (ending.get("cause") or UNKNOWN, ending.get("classification") or UNKNOWN))

def rework_figures(f):
    """The figures of the `Rework:` line by key, in its order."""
    spent = dict(f.rework)
    if f.conductor_priced:
        leaves_cost = sum(row[DOLLARS] for row in f.leaves.values())
        share = sum(f.rework.values()) / leaves_cost if leaves_cost else 0
        spent.update(conductor=f.conductor_spend * share, total=f.total[DOLLARS])
    return spent

def print_outcome(f):
    """The sentences that open the report: wall time, steps done, the outcome, the lane, flakes."""
    print("### 📊 Metrics — issue %s" % f.issue)
    print()
    print("Wall time for the issue: %s s, summed over the run's launches, without the time between them."
          % known(f.issue_wall))
    if f.asleep is not None:
        print("Seconds the machine was not running inside that span: %s s, excluded from it."
              % f.asleep)
    if not f.clocked:
        print("Every figure in this report is wall-clock: the log carries no awake-clock reading, "
              "so time the machine spent asleep is counted in them.")
    print("Steps done: %s of %s planned."
          % (known(f.steps_done), known(f.planned)))
    largest = sorted(f.github_calls.items(), key=lambda item: (-item[1], item[0]))[:3]
    print("GitHub calls: %d; largest kinds: %s"
          % (sum(f.github_calls.values()), ", ".join("%s %d" % item for item in largest))
          if largest else "GitHub calls: unknown")
    print_outcome_sentence(f)
    print("Lane: %s" % f.lane)
    for label, at, what in f.bails_and_switches:
        print("%s: %s %s" % (label, at, what or UNKNOWN))
    if f.leaves:
        print("Rework: " + " ".join("%s=%.2f" % item for item in rework_figures(f).items()))
    if f.caused_by:
        print("Caused by: #%s" % f.caused_by)
    if f.flaked:
        print("Suite flakes: %s." % ", ".join(f.flaked))

def print_conductor_spending(f):
    """The sentences about the conductor's own spending."""
    sessions, turn_rows = f.sessions, f.turn_rows
    if sessions or f.conductor_estimated:
        priced = f.conductor_priced
        print("Cost is every leaf of the run, and the conductor own spending." if priced else
              "Cost is every leaf of the run; the total row includes the priced sessions' conductor spending and "
              "leaves out the unpriced ones."
              if f.conductor_some_priced else
              "Cost is every leaf of the run; the total row excludes the conductor own spending, which is "
              "unpriced.")
        print("Conductor own spending: %s over %d turns, in %d sessions%s%s."
              % (DOLLAR_FIGURE % f.conductor_spend if priced else UNPRICED,
                 f.conductor_turns, f.conductor_session_count,
                 ", on %s" % f.conductor_model if f.conductor_model else "",
                 " (estimate)" if f.conductor_estimated else ""))
        if f.conductor_estimated:
            print("The Conductor own spending figure is estimated: the output tokens of a session without a "
                  "result record are not yet known.")
        for contexts in turn_rows.session_contexts:
            print("Conductor context: first turn %d tokens, largest %d tokens" % (contexts[0], max(contexts)))
    else:
        print("Cost is every leaf of the run, and the conductor own %s."
              % ("closing accounting with them, which this log carries"
                 if f.conductor_counted else
                 "spending is not in it: this log carries no usage record of the conductor own"))

def print_conductor_tables(f):
    """The tables of the conductor's spending, per turn, comment family and phase."""
    turn_rows = f.turn_rows
    if turn_rows:
        if turn_rows.estimated:
            print("The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the "
                  "result record's remaining cost.")
        table_head("#### Conductor per turn", "turn", ["dollars", "context"], [RIGHT, RIGHT])
        for turn_row in turn_rows:
            row(turn_row)
    if turn_rows:
        table_head("#### Conductor comments, by family", "family", ["turns", "output tokens", "dollars"],
                   [RIGHT, RIGHT, RIGHT])
        for name, (turns, tokens, dollars) in turn_rows.families.items():
            row([name, str(turns), str(tokens), DOLLAR_FIGURE % dollars])
    if f.conductor_by_phase:
        table_head("#### Conductor by phase (estimated: each turn placed by its timestamp)", "phase",
                   ["turns", DOLLARS], [RIGHT, RIGHT])
        for window, entry in f.conductor_by_phase.items():
            cost = entry["cost_usd"]
            row([window, "%d" % entry["turns"], UNKNOWN if cost is None else "%.2f" % cost])
        print()  # a line straight after a table would read as one more row of it

def print_conductor(f):
    """The sentences and tables about the conductor's own spending."""
    print_conductor_spending(f)
    print_conductor_tables(f)

def print_reject_outcomes(f):
    """What each phase's REJECTs led to (PRD 035.7a, MD1): one row per phase with a REJECT, the figures `as_json` gives
    its `rejects`; nothing when the run has none."""
    rejected = [(phase, rejects_json(f.reject_outcomes, lambda of, _step, phase=phase: of == phase))
                for phase in f.phases]
    rejected = [(phase, counts) for phase, counts in rejected if any(counts.values())]
    if not rejected:
        return
    table_head("#### REJECT outcomes", "phase", ["REJECT", *REJECT_OUTCOMES], [RIGHT] * (1 + len(REJECT_OUTCOMES)))
    for phase, counts in rejected:
        row([phase, "%d" % sum(counts.values())] + ["%d" % counts[said] for said in REJECT_OUTCOMES])

STAGE_HEADINGS = {"runs": "runs", "ok": "ok", "failed": "failed", "no_answer": "no answer", "nothing": "nothing",
                  "unended": "unended", "wall_seconds": WALL}

def print_stages(f):
    """Each stage the journal marked (PRD 035.7b, MD4), whatever its name: the figures `as_json` gives its `stages`
    entry; nothing when no stage is marked."""
    if not f.stages:
        return
    table_head("#### Stages", "stage", [STAGE_HEADINGS[key] for key in STAGE_KEYS], [RIGHT] * len(STAGE_KEYS))
    for name, counts in f.stages.items():
        row([name] + ["%d" % counts[key] for key in STAGE_KEYS])

def print_run_notes(f):
    """The lines on models, unverified phases, switched-off verifiers and operator sessions."""
    if f.models:
        print("Models requested: %s; models that answered: %s."
              % (", ".join("%s %s" % (knob, value or "unset") for knob, value in f.model_knobs.items()),
                 ", ".join(sorted({m for answered in f.models.values() for m in answered.split(",") if m}))))
    if f.pinned:
        print("⚠️ Unverified phases: %s" % f.pinned)
    switched_off = sorted((phase, n) for phase, n in [*f.switched_off_by.items(), ("refactor", f.switched_off)] if n)
    if switched_off:
        print("Verifiers switched off: %s" % ", ".join("%s %d" % pair for pair in switched_off))
    for label, turns, cache_read, dollars in f.operator_sessions:
        print("%s session: %d turns, %d cache tokens read, %s"
              % (label, turns, cache_read, UNPRICED if dollars is None else DOLLAR_FIGURE % dollars))

def print_phase_tables(f):
    """The tables by phase, model and step, and the adjudications."""
    section(Section("#### By phase", "phase", PHASE_COLUMNS, f.phases))
    print_reject_outcomes(f)
    if f.by_model_shown:
        table_head("#### By model", "role", ["model"] + PHASE_COLUMNS, ["---"] + [RIGHT] * len(PHASE_COLUMNS))
        for (role, model), row_counts in f.by_model.items():
            row([role, model or "not recorded"] + figures(row_counts, PHASE_COLUMNS))
    if f.revise_green:
        table_head("#### Revise-green, by model", "model", ["leaves", "PASS", "REJECT"], [RIGHT] * 3)
        for model, counts in sorted(f.revise_green.items()):
            row([model] + ["%d" % counts[column] for column in ("leaves", "PASS", "REJECT")])
    section(Section("#### Rework and waste, by phase", "phase", LOST_COLUMNS, f.lost))
    section(Section("#### By step", "step", STEP_COUNTS + [API] + COST_COLUMNS, f.steps,
                    ([WALL] + BUDGETS + MARK_COLUMNS + [KIND], lambda step: step_cells(f, step))))
    if f.adjudications:
        print()
        print("Adjudications: " + ", ".join("%s %d" % (outcome, f.adjudications.get(outcome, 0))
                                         for outcome in ("retry", "bail", "route", "unparsed")))

def print_refactor_tables(f):
    """The tables of the refactor passes, the structural pass and the refactor totals."""
    if f.passes:
        table_head("#### By refactor pass", "step", ["pass", "refactor", "stopped", "verdict", "revise", WALL, DOLLARS],
                   [RIGHT, RIGHT, "---", "---", RIGHT, RIGHT, RIGHT])
        for each in f.passes:
            mark = each["mark"]
            row([each["step"], each["pass"], refactor_spent(mark), mark["stopped"],
                 each["verdict"], str(each["revise"])] + ["%d" % each["wall"], "%.2f" % each["dollars"]])
    structural = f.structural
    if structural is not None:
        stopped = structural.get("stopped", MISSING)
        if "transforms" not in structural:
            heading_block("#### Structural pass")
            print("Stopped: %s" % stopped)
        else:
            table_head("#### Structural pass", "pass", ["refactor", "stopped"], [RIGHT, "---"])
            row(["issue", refactor_spent(structural), stopped])
        if f.structural_inconsistency is not None:
            print()
            print("Inconsistent mark: %s" % f.structural_inconsistency)
    if f.refactor_totals:
        table_head("#### Refactor totals", "step", ["passes", "transforms", "landed nothing", "stopped"],
                   [RIGHT, RIGHT, RIGHT, "---"])
        for label, passed, transforms, nothing, reasons in f.refactor_totals:
            row([label, str(passed), MISSING if transforms is None else str(transforms),
                 MISSING if nothing is None else str(nothing), ", ".join("%s %d" % item for item in reasons)])

def print_green_rejects(f):
    """The green rejects: their table, and their counts by route and check."""
    if f.green_rejects:
        table_head("#### Green rejects", "step", ["attempt", "route", "check", "reason"],
                   [RIGHT, "---", RIGHT, "---"])
        for step, attempt, route, check, reason in f.green_rejects:
            row([step, attempt, route, check, UNKNOWN if reason is None else reason.replace("|", "\\|")])
    print()
    print("Green rejects by route: " + (", ".join("%s %d" % item for item in f.green_reject_routes) or "none"))
    if f.green_rejects:
        print("Green rejects by check: " + ", ".join("%s %d" % item for item in f.green_reject_checks))

def print_launch_costs(f):
    """The launch cost table, by role, and the leaves it leaves out."""
    if f.launch_costs:
        table_head("#### Launch cost, by role", "role", ["model"] + LAUNCH_COLUMNS,
                   ["---"] + [RIGHT] * len(LAUNCH_COLUMNS))
        for (role, model), tokens in f.launch_costs.items():
            row([role, model] + figures(tokens, LAUNCH_COLUMNS))
        if f.launch_cost_missing:
            print()
            print("Leaf usage events without first-turn figures, not in the table: %d" % f.launch_cost_missing)

def print_gradings(f):
    """The gradings sentence; nothing when there are none."""
    gradings = f.gradings
    if gradings["count"]:
        print()
        print("Gradings: %d, PASS %d, REJECT %d, cost $%.2f, efforts %s"
              % (gradings["count"], gradings["PASS"], gradings["REJECT"], gradings[DOLLARS],
                 ", ".join(sorted(gradings["efforts"])) or UNKNOWN))

def print_comparability(_f):
    """The sentence on which figures compare across runs."""
    print()
    print("The figure comparable across runs is turns, the same measurement on any model; dollars "
          "are not comparable, the same measurement only at the same VERI_MODEL, "
          "VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.")

def print_test_seconds(f):
    """The test-command seconds, by tier."""
    tier_section("#### Test-command seconds, by tier", "tier", f.tier_runs)

def print_total(f):
    """The run's total row, and what it does not count."""
    section(Section("#### Total", "run", COST_COLUMNS, {"total": f.total}, estimate=f.conductor_estimated))
    print()
    print("Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.")

REPORT_PARTS = (print_outcome, print_conductor, print_run_notes, print_phase_tables, print_comparability,
                print_refactor_tables, print_test_seconds, print_stages, print_total,
                print_green_rejects, print_launch_costs, print_gradings)

def layout(f):
    """Print the report for a `Fold`; reads nothing else."""
    for print_part in REPORT_PARTS:
        print_part(f)

def outcome(f):
    """How the run ended, in the word the report's Outcome sentence says it: running, usage-limit, killed, unknown,
    landed, stopped or bailed."""
    if f.ended is None:
        return None
    if not f.ended:
        return "running"
    if f.ending is None:
        return f.cause if f.cause in ("usage-limit", "killed") else UNKNOWN
    return {"done": "landed", "stop": "stopped"}.get(f.ending.get("event"), "bailed")
