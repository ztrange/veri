"""The per-run tally the report folds an event log into."""
import collections
import re

from metrics_print import (
    CELL_MARKS,
    COST_COLUMNS,
    COSTS,
    COUNTS,
    FIRST_TURN,
    KIND,
    LAUNCH_COLUMNS,
    LEAVES,
    LOST_COLUMNS,
    MONEY,
    PHASE_COLUMNS,
    REWORK_COST,
    REWORK_WALL,
    STEP_COUNTS,
    TIMES,
    UNKNOWN,
    WALL,
    WASTE_COST,
    WASTE_WALL,
)
from metrics_runs import span
from metrics_sessions import COST_KEY, DOLLARS

GREEN = "green"

SWITCHED_OFF_EVENTS = {"verify-%s-skipped" % phase: phase for phase in ("branch", "diff", GREEN, "pin", "red")}

STEP_COLUMNS = STEP_COUNTS + TIMES + COST_COLUMNS

ROLES = ("developer", "verifier", "adjudicator")

FIRST_TRY_KEYS = ("verified_steps", "first_try_pass", "revise_cycles")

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
        self.passes = {}
        self.open_passes = {}
        self.init_lost_attempts()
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
        self.green_rejects = []
        self.launch_costs = {}
        self.launch_cost_missing = 0
        self.gradings = {"count": 0, "PASS": 0, "REJECT": 0, DOLLARS: 0.0, "efforts": set()}
        self.first_verdicts = {}
        self.leaves = {}
        self.launch_names = {}
        self.revise_cycles = collections.Counter()

    def init_lost_attempts(self):
        self.attempts_spent = {}
        self.thrown_away = set()
        self.unsettled = set()
        self.earlier_launches = []
        self.rejected = {}

    def step_mark(self, step):
        return self.spent.setdefault(step, {})

    def open_pass(self, step):
        return self.open_passes.setdefault(step, {"verdict": "", "revise": 0, WALL: 0, DOLLARS: 0.0})

    def settle_pass(self, step, current):
        if current["verdict"] == "PASS" and current.get("marked"):
            self.open_passes.pop(step)

    @staticmethod
    def row_in(table, key, columns):
        return table.setdefault(key, dict.fromkeys(columns, 0))

    def tally(self, table, key, columns, count):
        self.row_in(table, key, columns)[count] += 1

    def model_row(self, line):
        actor = line.get("actor")
        if actor not in ROLES:
            return None
        attempt = (line.get("step", ""), line.get("phase", ""), line.get("attempt", ""), actor)
        return self.row_in(self.by_model, (actor, self.models.get(attempt, "")), PHASE_COLUMNS)

    def leaf_kind(self, line):
        """The kind of the leaf a line is about: its own `name`, else the name of the `launch` sharing its step, phase,
        attempt and actor, less a trailing -<digits>; "unnamed" when neither names one."""
        name = line.get("name") or self.launch_names.get(
            (line.get("step", ""), line.get("phase", ""), line.get("attempt", ""), line.get("actor")))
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

    def attempt_in(self, phase, step, attempt):
        if not phase or not step:
            return None
        return self.attempts_spent.setdefault((step, phase, attempt), {WALL: 0, DOLLARS: 0.0})

    def add_cost(self, subject):
        rows = self.rows_for(subject) + [self.total]
        line = subject.line
        for heading, field in COSTS:
            reported = line.get(field) or 0
            amount = float(reported) if heading in MONEY else int(reported)
            for row_of in rows:
                row_of[heading] += amount

    def route_green_rejects(self, event, step, line):
        """Give each green REJECT still without a route the one this event is: a `reroute` of its step
        (its kind), a `revise` of its step, or any `bail`."""
        for each in self.green_rejects:
            if each[2] is not None:
                continue
            if event == "reroute" and step == each[0]:
                each[2] = line.get("kind", "")
            elif event == "revise" and step == each[0]:
                each[2] = "revise"
            elif event == "bail":
                each[2] = "bail"

    def take(self, line):
        """Fold one event of the log into the tables."""
        event = line.get("event", "")
        step = line.get("step", "")
        phase = line.get("phase", "")
        self.route_green_rejects(event, step, line)
        if event in ("step-start", "step-done") and step:
            self.take_step_bound(line)
            return
        if event == "test-run":
            self.take_test_run(line)
            return
        attempt = self.attempt_in(phase, step, line.get("attempt", ""))
        taker = self.TAKERS.get(event)
        if taker is not None and taker(self, line, attempt):
            return
        self.count_event(event, step, phase, line)

    def take_step_bound(self, line):
        step = line["step"]
        self.step_mark(step)[line["event"]] = line
        if line["event"] == "step-done":
            self.recovered.add(step)

    def take_test_run(self, line):
        seconds = line.get("seconds")
        if seconds not in (None, ""):
            self.tier_runs.setdefault(line.get("tier") or UNKNOWN, []).append(str(seconds))

    def take_launch_end(self, line, attempt):
        self.thrown_away.update(self.unsettled)

    def take_launch_start(self, line, attempt):
        self.take_launch_end(line, attempt)
        self.earlier_launches.append((self.attempts_spent, self.thrown_away))
        self.attempts_spent, self.thrown_away = {}, set()

    def take_clean_end(self, line, attempt):
        self.unsettled.clear()

    def take_structural_pass(self, line, attempt):
        self.structural = line

    def take_pin(self, line, attempt):
        step = line.get("step", "")
        if step:
            self.recovered.add(step)
            self.step_mark(step)[KIND] = "pin"

    def take_launch(self, line, attempt):
        step = line.get("step", "")
        phase = line.get("phase", "")
        attempt_no = line.get("attempt", "")
        self.launched[(step, phase, attempt_no)] = line
        if phase in ("red", "pin", GREEN) or phase.startswith("red-"):
            self.unsettled.add((step, phase, attempt_no))
        self.launch_names[(step, phase, attempt_no, line.get("actor"))] = line.get("name", "")
        self.step_mark(step).setdefault("leaf phases", set()).add(phase)

    def take_exit(self, line, attempt):
        step = line.get("step", "")
        phase = line.get("phase", "")
        launch = self.launched.get((step, phase, line.get("attempt", "")))
        awake = span(reading(launch, "awake", self.clocked), reading(line, "awake", self.clocked))
        seconds = int(awake if awake is not None else (line.get("secs") or 0))
        self.add_seconds(Subject(phase, step, line), "wall s", seconds)
        if attempt is not None:
            attempt[WALL] += seconds
        if phase == "refactor":
            self.open_pass(step)[WALL] += seconds

    def take_usage(self, line, attempt):
        self.count_usage(Subject(line.get("phase", ""), line.get("step", ""), line), attempt)

    def take_conductor_turn(self, line, attempt):
        self.last_turn_lines[line["session"]] = line

    def take_verdict(self, line, attempt):
        step = line.get("step", "")
        phase = line.get("phase", "")
        word = line.get("verdict")
        if phase and step and word in ("PASS", "REJECT"):
            self.first_verdicts.setdefault((phase, step), word)
        if phase == "pin" and word == "PASS" and step:
            self.step_mark(step).setdefault(KIND, "already-satisfied")
        if word == "REJECT" and attempt is not None:
            self.rejected[id(attempt)] = (phase, attempt)
        if phase in (GREEN, "pin") and word == "PASS":
            self.settle(step)
        if phase == GREEN and word == "REJECT":
            self.green_rejects.append(
                [step, line.get("attempt", ""), None, line.get("check", ""), line.get("reason")])
        if phase == "refactor":
            current = self.open_pass(step)
            current["verdict"] = line.get("verdict", "")
            self.settle_pass(step, current)

    def take_refactor_skipped(self, line, attempt):
        step = line.get("step", "")
        if step:
            self.open_pass(step)["verdict"] = "skipped"
            if line.get("reason") == "switched-off":
                self.switched_off += 1

    def take_switched_off(self, line, attempt):
        skipped = SWITCHED_OFF_EVENTS[line["event"]]
        if line.get("reason") == "switched-off":
            self.switched_off_by[skipped] = self.switched_off_by.get(skipped, 0) + 1

    def take_settling_skip(self, line, attempt):
        self.settle(line.get("step"))
        self.take_switched_off(line, attempt)

    def settle(self, step):
        self.unsettled = {key for key in self.unsettled if key[0] != step}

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
        step = line.get("step", "")
        phase = line.get("phase", "")
        if phase:
            self.revise_cycles[phase] += 1
        if not step:
            return False
        per_phase = self.step_mark(step).setdefault("revise phases", {})
        per_phase[phase] = (per_phase.get(phase, (0, ""))[0] + 1, line.get("budget", ""))
        if phase == "refactor":
            self.open_pass(step)["revise"] += 1
        return True

    def take_reroute(self, line, attempt):
        step = line.get("step", "")
        if step and line.get("kind") == "repair":
            phases = self.step_mark(step).setdefault("revise phases", {})
            phases.setdefault(line.get("phase", ""), (0, line.get("budget", "")))

    def take_refactor(self, line, attempt):
        """True when the event names a step: it is then not counted."""
        step = line.get("step", "")
        if not step:
            return False
        mark = self.step_mark(step)
        mark["transforms"] = line.get("transforms", "")
        mark["refactor"] = line.get("budget", "")
        mark["stopped"] = line.get("stopped", "")
        current = self.open_pass(step)
        self.passes[(step, line.get("pass", ""))] = (line, current)
        current["marked"] = True
        self.settle_pass(step, current)
        return True

    def take_cell_mark(self, line, attempt):
        """True when the event names a step: it is then not counted."""
        step = line.get("step", "")
        if not step:
            return False
        column, attribute = CELL_MARKS[line["event"]]
        self.step_mark(step)[column] = line.get(attribute, "")
        return True

    TAKERS = {
        "structural-pass": take_structural_pass,
        "pin": take_pin,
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
        "stop": take_launch_end,
        "bail": take_launch_end,
        **dict.fromkeys(("preflight-refused", "done"), take_clean_end),
        "refactor": take_refactor,
        **dict.fromkeys(CELL_MARKS, take_cell_mark),
    }

    def count_usage(self, subject, attempt):
        phase, step, line = subject
        self.add_seconds(subject, "API s", int(line.get("duration_api_ms") or 0) // 1000)
        self.add_cost(subject)
        dollars = float(line.get(COST_KEY) or 0)
        if attempt is not None:
            attempt[DOLLARS] += dollars
        if phase == "refactor":
            self.open_pass(step)[DOLLARS] += dollars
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
        """Per phase: the steps with a PASS or REJECT verdict of it, those whose first such verdict was PASS, and its
        `revise` events."""
        tries = {}
        for (phase, _step), word in self.first_verdicts.items():
            counts = tries.setdefault(phase, dict.fromkeys(FIRST_TRY_KEYS, 0))
            counts["verified_steps"] += 1
            counts["first_try_pass"] += word == "PASS"
        for phase, cycles in self.revise_cycles.items():
            tries.setdefault(phase, dict.fromkeys(FIRST_TRY_KEYS, 0))["revise_cycles"] = cycles
        return tries

    def lost(self):
        """Per phase, the wall seconds and dollars of rejected attempts not thrown away (rework)
        and of every attempt a stop, a bail or the next conductor start ended before a pass (waste)."""
        lost = {}
        for phase in self.counts:
            self.row_in(lost, phase, LOST_COLUMNS)

        def lose(phase, attempt, wall_column, cost_column):
            row_of = self.row_in(lost, phase, LOST_COLUMNS)
            row_of[wall_column] += attempt[WALL]
            row_of[cost_column] += attempt[DOLLARS]

        thrown = set()
        for attempts, thrown_away in self.earlier_launches + [(self.attempts_spent, self.thrown_away)]:
            for key, attempt in attempts.items():
                _step, phase, _attempt_no = key
                if key in thrown_away:
                    thrown.add(id(attempt))
                    lose(phase, attempt, WASTE_WALL, WASTE_COST)
        for phase, attempt in self.rejected.values():
            if id(attempt) not in thrown:
                lose(phase, attempt, REWORK_WALL, REWORK_COST)
        return lost

