"""The verdict figures of the per-run tally."""


class GreenRejects:
    """The green REJECTs, one row each: (step, attempt, route, check, reason)."""

    def __init__(self):
        self.rows = []

    def add(self, step, line):
        self.rows.append((step, line.get("attempt", ""), None, line.get("check", ""), line.get("reason")))
