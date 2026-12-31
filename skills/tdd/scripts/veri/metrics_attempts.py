"""The attempts a run's event log spent, and which of them were lost."""
import re

from ledger import trailing_markers
from metrics_print import LOST_COLUMNS, REWORK_COST, REWORK_WALL, WALL, WASTE_COST, WASTE_WALL
from metrics_sessions import DOLLARS


def is_repair(step):
    """True when step's trailing marks make it one the run added to mend its own work."""
    marks = re.findall("⟦([^⟦⟧]*)⟧", trailing_markers(step))
    return any(mark in ("test-quality", "redundant-case")
               or mark.endswith("-repair") and (mark != "fixture-repair" or "added" in marks)
               for mark in marks)


class Attempts:
    """Each attempt's wall seconds and dollars, per launch of the conductor."""

    def __init__(self):
        self.attempts_spent = {}
        self.thrown_away = set()
        self.unsettled = set()
        self.earlier_launches = []
        self.rejected = {}
        self.rejected_without_step = []

    def attempt_in(self, phase, step, attempt):
        if not phase:
            return None
        return self.attempts_spent.setdefault((step, phase, attempt), {WALL: 0, DOLLARS: 0.0})

    def open(self, key):
        self.unsettled.add(key)

    def settle(self, step):
        self.unsettled = {key for key in self.unsettled if key[0] != step}

    def close(self, key):
        if not key[0]:
            self.attempts_spent.pop(key, None)

    def reject(self, key, attempt):
        step, phase, _attempt_no = key
        if step:
            self.rejected[id(attempt)] = (phase, attempt)
        else:
            self.rejected_without_step.append(self.attempts_spent.pop(key))

    def take_launch_end(self):
        self.thrown_away.update(self.unsettled)

    def take_launch_start(self):
        self.take_launch_end()
        self.earlier_launches.append((self.attempts_spent, self.thrown_away))
        self.attempts_spent, self.thrown_away = {}, set()

    def take_clean_end(self):
        self.unsettled.clear()

    def launches(self):
        return self.earlier_launches + [(self.attempts_spent, self.thrown_away)]

    def rework(self):
        """The dollars of every attempt of a repair step, and of the other steps' rejected and lost ones."""
        repairs = {id(attempt): attempt[DOLLARS] for attempts, _thrown_away in self.launches()
                   for (step, _phase, _attempt_no), attempt in attempts.items() if is_repair(step)}
        rows = self.lost((), excluded=repairs).values()
        without_step = sum(attempt[DOLLARS] for attempt in self.rejected_without_step)
        return {"rejected": sum(row[REWORK_COST] for row in rows) + without_step, "repairs": sum(repairs.values()),
                "lost": sum(row[WASTE_COST] for row in rows)}

    def lost(self, phases, excluded=()):
        """Per phase, the wall seconds and dollars of rejected attempts not thrown away (rework)
        and of every attempt a stop, a bail or the next conductor start ended before a pass (waste)."""
        lost = {}

        def row_for(phase):
            return lost.setdefault(phase, dict.fromkeys(LOST_COLUMNS, 0))

        for phase in phases:
            row_for(phase)

        def lose(phase, attempt, wall_column, cost_column):
            row_of = row_for(phase)
            row_of[wall_column] += attempt[WALL]
            row_of[cost_column] += attempt[DOLLARS]

        counted = set(excluded)
        for attempts, thrown_away in self.launches():
            for key, attempt in attempts.items():
                _step, phase, _attempt_no = key
                if key in thrown_away and id(attempt) not in counted:
                    counted.add(id(attempt))
                    lose(phase, attempt, WASTE_WALL, WASTE_COST)
        for phase, attempt in self.rejected.values():
            if id(attempt) not in counted:
                lose(phase, attempt, REWORK_WALL, REWORK_COST)
        return lost
