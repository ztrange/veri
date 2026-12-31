"""The verdict and refactor-pass bookkeeping of the per-run tally."""
import collections

from metrics_print import WALL
from metrics_sessions import DOLLARS

FIRST_TRY_KEYS = ("verified_steps", "first_try_pass", "revise_cycles")


class Verdicts:
    """Each step's first verdict per phase, the revise cycles and the route of each green REJECT."""

    def __init__(self):
        self.first_verdicts = {}
        self.revise_cycles = collections.Counter()
        self.green_rejects = []

    def record_first(self, phase, step, word):
        if phase and step and word in ("PASS", "REJECT"):
            self.first_verdicts.setdefault((phase, step), word)

    def reject_green(self, step, line):
        self.green_rejects.append(
            [step, line.get("attempt", ""), None, line.get("check", ""), line.get("reason")])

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
