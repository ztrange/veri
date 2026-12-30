"""The attempts a run's event log spent, and which of them were lost."""
from metrics_print import LOST_COLUMNS, REWORK_COST, REWORK_WALL, WALL, WASTE_COST, WASTE_WALL
from metrics_sessions import DOLLARS


class Attempts:
    """Each attempt's wall seconds and dollars, per launch of the conductor."""

    def __init__(self):
        self.attempts_spent = {}
        self.thrown_away = set()
        self.unsettled = set()
        self.earlier_launches = []
        self.rejected = {}

    def attempt_in(self, phase, step, attempt):
        if not phase or not step:
            return None
        return self.attempts_spent.setdefault((step, phase, attempt), {WALL: 0, DOLLARS: 0.0})

    def open(self, key):
        self.unsettled.add(key)

    def settle(self, step):
        self.unsettled = {key for key in self.unsettled if key[0] != step}

    def reject(self, phase, attempt):
        self.rejected[id(attempt)] = (phase, attempt)

    def take_launch_end(self):
        self.thrown_away.update(self.unsettled)

    def take_launch_start(self):
        self.take_launch_end()
        self.earlier_launches.append((self.attempts_spent, self.thrown_away))
        self.attempts_spent, self.thrown_away = {}, set()

    def take_clean_end(self):
        self.unsettled.clear()

    def lost(self, phases):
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
