"""The verdict figures of the per-run tally."""


class GreenRejects:
    """The green REJECTs, one row each: (step, attempt, route, check, reason)."""

    def __init__(self):
        self.rows = []

    def add(self, step, line):
        self.rows.append((step, line.get("attempt", ""), None, line.get("check", ""), line.get("reason")))

    def settle(self, event, step, line):
        self.rows = [(row[0], row[1], event, row[3], row[4])
                     if event == "bail" or (event == "revise" and row[0] == step) else row for row in self.rows]
