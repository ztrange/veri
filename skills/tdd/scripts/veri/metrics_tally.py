"""The per-run tally the report folds an event log into."""
import collections
import re

from metrics_attempts import Attempts
from metrics_print import (
    CELL_MARKS,
    COST_COLUMNS,
    COSTS,
    COUNTS,
    FIRST_TURN,
    KIND,
    LAUNCH_COLUMNS,
    LEAVES,
    MONEY,
    PHASE_COLUMNS,
    STEP_COUNTS,
    TIMES,
    UNKNOWN,
    WALL,
)
from metrics_runs import span
from metrics_sessions import COST_KEY, DOLLARS
from metrics_verdict_figures import GreenRejects, first_try_figures
from metrics_verdicts import FIRST_TRY_KEYS as FIRST_TRY_KEYS
from metrics_verdicts import RefactorPasses, Verdicts

GREEN = "green"
PIN = "pin"
REFACTOR = "refactor"
STEP = "step"
PHASE = "phase"
ATTEMPT = "attempt"

SWITCHED_OFF_EVENTS = {"verify-%s-skipped" % phase: phase for phase in ("branch", "diff", GREEN, PIN, "red")}

STEP_COLUMNS = STEP_COUNTS + TIMES + COST_COLUMNS

ROLES = ("developer", "verifier", "adjudicator")

UNNAMED = "unnamed"

Subject = collections.namedtuple("Subject", "phase step line")


def reading(mark, clock, clocked):
    """The `clock` ("ts" or "awake") reading of an event mark; None when the mark is missing or, for
    "awake", when the log carries no awake clock (`clocked` is False)."""
    if mark is None or (clock == "awake" and not clocked):
        return None
    return mark.get(clock)


class Tally:
    """The event log's tables, accumulated one event at a time by `take`; `fold` reads them off."""

    def __init__(self, models, clocked):
        self.models = models
        self.clocked = clocked
        self.counts = {}
        self.steps = {}
        self.by_model = {}
        self.spent = {}
        self.refactor_passes = RefactorPasses()
        self.passes = self.refactor_passes.passes
        self.open_passes = self.refactor_passes.open_passes
        self.attempts = Attempts()
        self.recovered = set()
        self.tier_runs = {}
        self.total = dict.fromkeys(COST_COLUMNS, 0)
        self.conductor_lines = []
        self.last_turn_lines = {}
        self.switched_off = 0
        self.switched_off_by = {}
        self.adjudications = {}
        self.structural = None
        self.launched = {}
        self.launch_costs = {}
        self.launch_cost_missing = 0
        self.gradings = {"count": 0, "PASS": 0, "REJECT": 0, DOLLARS: 0.0, "efforts": set()}
        self.verdicts = Verdicts()
        self.first_verdicts = self.verdicts.first_verdicts
        self.revise_cycles = self.verdicts.revise_cycles
        self.rejects = GreenRejects()
        self.leaves = {}
        self.launch_names = {}

    @property
    def green_rejects(self):
        return self.rejects.rows

    def step_mark(self, step):
        return self.spent.setdefault(step, {})

    @staticmethod
    def row_in(table, key, columns):
        return table.setdefault(key, dict.fromkeys(columns, 0))

    def tally(self, table, key, columns, count):
        self.row_in(table, key, columns)[count] += 1

    def model_row(self, line):
        actor = line.get("actor")
        if actor not in ROLES:
            return None
        attempt = (line.get(STEP, ""), line.get(PHASE, ""), line.get(ATTEMPT, ""), actor)
        return self.row_in(self.by_model, (actor, self.models.get(attempt, "")), PHASE_COLUMNS)

    def leaf_kind(self, line):
        """The kind of the leaf a line is about: its own `name`, else the name of the `launch` sharing its step, phase,
        attempt and actor, less a trailing -<digits>; "unnamed" when neither names one."""
        name = line.get("name") or self.launch_names.get(
            (line.get(STEP, ""), line.get(PHASE, ""), line.get(ATTEMPT, ""), line.get("actor")))
        return re.sub(r"-[0-9]+$", "", name) if name else UNNAMED

    def rows_for(self, subject):
        phase, step, line = subject
        rows = [r for r in [self.model_row(line)] if r is not None]
        if phase:
            rows.append(self.row_in(self.counts, phase, PHASE_COLUMNS))
            rows.append(self.row_in(self.leaves, self.leaf_kind(line), PHASE_COLUMNS))
        if step:
            rows.append(self.row_in(self.steps, step, STEP_COLUMNS))
        return rows

    def add_seconds(self, subject, column, seconds):
        for row_of in self.rows_for(subject):
            row_of[column] += seconds

    def add_cost(self, subject):
        rows = self.rows_for(subject) + [self.total]
        line = subject.line
        for heading, field in COSTS:
            reported = line.get(field) or 0
            amount = float(reported) if heading in MONEY else int(reported)
            for row_of in rows:
                row_of[heading] += amount

    def take(self, line):
        """Fold one event of the log into the tables."""
        event = line.get("event", "")
        step = line.get(STEP, "")
        phase = line.get(PHASE, "")
        self.rejects.settle(event, step, line)
        if event in ("step-start", "step-done") and step:
            self.take_step_bound(line)
            return
        if event == "test-run":
            self.take_test_run(line)
            return
        attempt = self.attempts.attempt_in(phase, step, line.get(ATTEMPT, ""))
        taker = self.TAKERS.get(event)
        if taker is not None and taker(self, line, attempt):
            return
        self.count_event(event, step, phase, line)

    def take_step_bound(self, line):
        step = line[STEP]
        self.step_mark(step)[line["event"]] = line
        if line["event"] == "step-done":
            self.recovered.add(step)

    def take_test_run(self, line):
        seconds = line.get("seconds")
        if seconds not in (None, ""):
            self.tier_runs.setdefault(line.get("tier") or UNKNOWN, []).append(str(seconds))

    def take_run_end(self, line, attempt):
        self.attempts.take_launch_end()

    def take_launch_start(self, line, attempt):
        self.attempts.take_launch_start()

    def take_clean_end(self, line, attempt):
        self.attempts.take_clean_end()

    def take_structural_pass(self, line, attempt):
        self.structural = line

    def take_pin(self, line, attempt):
        step = line.get(STEP, "")
        if step:
            self.recovered.add(step)
            self.step_mark(step)[KIND] = PIN

    def take_launch(self, line, attempt):
        step = line.get(STEP, "")
        phase = line.get(PHASE, "")
        attempt_no = line.get(ATTEMPT, "")
        self.launched[(step, phase, attempt_no)] = line
        if phase in ("red", PIN, GREEN) or phase.startswith("red-"):
            self.attempts.open((step, phase, attempt_no))
        self.launch_names[(step, phase, attempt_no, line.get("actor"))] = line.get("name", "")
        self.step_mark(step).setdefault("leaf phases", set()).add(phase)

    def take_exit(self, line, attempt):
        step = line.get(STEP, "")
        phase = line.get(PHASE, "")
        launch = self.launched.get((step, phase, line.get(ATTEMPT, "")))
        awake = span(reading(launch, "awake", self.clocked), reading(line, "awake", self.clocked))
        seconds = int(awake if awake is not None else (line.get("secs") or 0))
        self.add_seconds(Subject(phase, step, line), "wall s", seconds)
        if attempt is not None:
            attempt[WALL] += seconds
        if phase == REFACTOR:
            self.refactor_passes.open_pass(step)[WALL] += seconds

    def take_usage(self, line, attempt):
        self.count_usage(Subject(line.get(PHASE, ""), line.get(STEP, ""), line), attempt)

    def take_conductor_turn(self, line, attempt):
        self.last_turn_lines[line["session"]] = line

    def take_verdict(self, line, attempt):
        step = line.get(STEP, "")
        phase = line.get(PHASE, "")
        word = line.get("verdict")
        self.verdicts.record_first(phase, step, word)
        if phase == PIN and word == "PASS" and step:
            self.step_mark(step).setdefault(KIND, "already-satisfied")
        if word == "REJECT" and attempt is not None:
            self.attempts.reject((step, phase, line.get(ATTEMPT, "")), attempt)
        self.attempts.close((step, phase, line.get(ATTEMPT, "")))
        if phase in (GREEN, PIN) and word == "PASS":
            self.attempts.settle(step)
        if phase == GREEN and word == "REJECT":
            self.rejects.add(step, line)
        if phase == REFACTOR:
            self.refactor_passes.judge(step, line.get("verdict", ""))

    def take_refactor_skipped(self, line, attempt):
        step = line.get(STEP, "")
        if step:
            self.refactor_passes.open_pass(step)["verdict"] = "skipped"
            if line.get("reason") == "switched-off":
                self.switched_off += 1

    def take_switched_off(self, line, attempt):
        skipped = SWITCHED_OFF_EVENTS[line["event"]]
        if line.get("reason") == "switched-off":
            self.switched_off_by[skipped] = self.switched_off_by.get(skipped, 0) + 1

    def take_settling_skip(self, line, attempt):
        self.attempts.settle(line.get(STEP))
        self.take_switched_off(line, attempt)

    def take_grading(self, line, attempt):
        gradings = self.gradings
        gradings["count"] += 1
        if line.get("verdict") in ("PASS", "REJECT"):
            gradings[line["verdict"]] += 1
        gradings[DOLLARS] += float(line.get("cost_usd") or 0)
        if line.get("effort"):
            gradings["efforts"].add(line["effort"])

    def take_adjudicated(self, line, attempt):
        outcome = line.get("outcome")
        self.adjudications[outcome] = self.adjudications.get(outcome, 0) + 1

    def take_revise(self, line, attempt):
        """True when the event names a step: it is then not counted."""
        step = line.get(STEP, "")
        phase = line.get(PHASE, "")
        if phase:
            self.revise_cycles[phase] += 1
        if not step:
            return False
        per_phase = self.step_mark(step).setdefault("revise phases", {})
        per_phase[phase] = (per_phase.get(phase, (0, ""))[0] + 1, line.get("budget", ""))
        if phase == REFACTOR:
            self.refactor_passes.open_pass(step)["revise"] += 1
        return True

    def take_reroute(self, line, attempt):
        step = line.get(STEP, "")
        if step and line.get("kind") == "repair":
            phases = self.step_mark(step).setdefault("revise phases", {})
            phases.setdefault(line.get(PHASE, ""), (0, line.get("budget", "")))

    def take_refactor(self, line, attempt):
        """True when the event names a step: it is then not counted."""
        step = line.get(STEP, "")
        if not step:
            return False
        mark = self.step_mark(step)
        mark["transforms"] = line.get("transforms", "")
        mark[REFACTOR] = line.get("budget", "")
        mark["stopped"] = line.get("stopped", "")
        self.refactor_passes.mark(step, line)
        return True

    def take_cell_mark(self, line, attempt):
        """True when the event names a step: it is then not counted."""
        step = line.get(STEP, "")
        if not step:
            return False
        column, attribute = CELL_MARKS[line["event"]]
        self.step_mark(step)[column] = line.get(attribute, "")
        return True

    TAKERS = {
        "structural-pass": take_structural_pass,
        PIN: take_pin,
        "launch": take_launch,
        "exit": take_exit,
        "usage": take_usage,
        "conductor-turn": take_conductor_turn,
        "verdict": take_verdict,
        "verify-refactor-skipped": take_refactor_skipped,
        **dict.fromkeys(SWITCHED_OFF_EVENTS, take_switched_off),
        **dict.fromkeys(("verify-green-skipped", "verify-pin-skipped"), take_settling_skip),
        "grading": take_grading,
        "adjudicated": take_adjudicated,
        "revise": take_revise,
        "reroute": take_reroute,
        "conductor-start": take_launch_start,
        "stop": take_run_end,
        "bail": take_run_end,
        **dict.fromkeys(("preflight-refused", "done"), take_clean_end),
        REFACTOR: take_refactor,
        **dict.fromkeys(CELL_MARKS, take_cell_mark),
    }

    def count_usage(self, subject, attempt):
        phase, step, line = subject
        self.add_seconds(subject, "API s", int(line.get("duration_api_ms") or 0) // 1000)
        self.add_cost(subject)
        dollars = float(line.get(COST_KEY) or 0)
        if attempt is not None:
            attempt[DOLLARS] += dollars
        if phase == REFACTOR:
            self.refactor_passes.open_pass(step)[DOLLARS] += dollars
        if line.get("actor") == "conductor":
            self.conductor_lines.append({**line, COST_KEY: dollars})
            self.last_turn_lines.pop(line.get("session"), None)
        elif all(field in line for _, field in FIRST_TURN):
            launch = self.row_in(self.launch_costs, (line.get("actor", ""), line.get("model", "")), LAUNCH_COLUMNS)
            launch[LEAVES] += 1
            for heading, field in FIRST_TURN:
                launch[heading] += int(line[field])
        else:
            self.launch_cost_missing += 1

    def count_event(self, event, step, phase, line):
        if event == "launch":
            count = "attempts"
        elif event == "verdict" and line.get("verdict") in ("PASS", "REJECT"):
            count = line["verdict"]
        elif event == "exit" and line.get("status") == "2":
            count = "kills"
        elif event == "retry":
            count = "retries"
        elif event == "relaunch" and line.get("cause") == "no-verdict":
            count = "no-verdict"
        else:
            return
        if phase and count in COUNTS:
            self.tally(self.counts, phase, PHASE_COLUMNS, count)
            self.tally(self.leaves, self.leaf_kind(line), PHASE_COLUMNS, count)
        model = self.model_row(line) if count in COUNTS else None
        if model is not None:
            model[count] += 1
        if step:
            self.tally(self.steps, step, STEP_COLUMNS, count)

    def first_tries(self):
        return first_try_figures(self.first_verdicts, self.revise_cycles)

    def lost(self):
        return self.attempts.lost(self.counts)

    def rework(self):
        return self.attempts.rework()
