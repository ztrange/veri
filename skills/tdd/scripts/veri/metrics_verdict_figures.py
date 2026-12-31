"""The verdict figures of the per-run tally."""
from metrics_verdicts import FIRST_TRY_KEYS


class GreenRejects:
    """The green REJECTs, one row each: (step, attempt, route, check, reason)."""

    def __init__(self):
        self.rows = []

    def add(self, step, line):
        self.rows.append((step, line.get("attempt", ""), None, line.get("check", ""), line.get("reason")))

    def settle(self, event, step, line):
        route = line.get("kind", "") if event == "reroute" else event
        self.rows = [(row[0], row[1], route, row[3], row[4])
                     if row[2] is None and (event == "bail" or (event in ("revise", "reroute") and row[0] == step))
                     else row
                     for row in self.rows]


def first_try_figures(first_verdicts, revise_cycles):
    tries = {}
    for (phase, _step), word in first_verdicts.items():
        counts = tries.setdefault(phase, dict.fromkeys(FIRST_TRY_KEYS, 0))
        counts["verified_steps"] += 1
        counts["first_try_pass"] += word == "PASS"
    for phase, cycles in revise_cycles.items():
        tries.setdefault(phase, dict.fromkeys(FIRST_TRY_KEYS, 0))["revise_cycles"] = cycles
    return tries
