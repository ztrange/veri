"""The verdict and refactor-pass bookkeeping of the per-run tally."""
import collections

from metrics_print import WALL
from metrics_sessions import DOLLARS

FIRST_TRY_KEYS = ("verified_steps", "first_try_pass", "revise_cycles")


class Verdicts:
    """Each step's first verdict per phase and the revise cycles."""

    def __init__(self):
        self.first_verdicts = {}
        self.revise_cycles = collections.Counter()

    def record_first(self, phase, step, word):
        if phase and step and word in ("PASS", "REJECT"):
            self.first_verdicts.setdefault((phase, step), word)


class RefactorPasses:
    """Each step's open refactor pass and the passes its `refactor` events marked."""

    def __init__(self):
        self.passes = {}
        self.open_passes = {}

    def open_pass(self, step):
        return self.open_passes.setdefault(step, {"verdict": "", "revise": 0, WALL: 0, DOLLARS: 0.0})

    def settle_pass(self, step, current):
        if current["verdict"] == "PASS" and current.get("marked"):
            self.open_passes.pop(step)

    def judge(self, step, verdict):
        current = self.open_pass(step)
        current["verdict"] = verdict
        self.settle_pass(step, current)

    def mark(self, step, line):
        current = self.open_pass(step)
        self.passes[(step, line.get("pass", ""))] = (line, current)
        current["marked"] = True
        self.settle_pass(step, current)
