"""The verdict figures of the per-run tally."""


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
