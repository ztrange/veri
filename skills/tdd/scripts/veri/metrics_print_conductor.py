"""The report's printing of the conductor's own spending."""
from metrics_sessions import DOLLAR_FIGURE, DOLLARS, UNPRICED
from metrics_table import RIGHT, UNKNOWN, row, table_head


def print_conductor_spending(f):
    """The sentences about the conductor's own spending."""
    sessions, turn_rows = f.sessions, f.turn_rows
    if sessions or f.conductor_estimated:
        priced = f.conductor_priced
        print("Cost is every leaf of the run, and the conductor own spending." if priced else
              "Cost is every leaf of the run; the total row includes the priced sessions' conductor spending and "
              "leaves out the unpriced ones."
              if f.conductor_some_priced else
              "Cost is every leaf of the run; the total row excludes the conductor own spending, which is "
              "unpriced.")
        print("Conductor own spending: %s over %d turns, in %d sessions%s%s."
              % (DOLLAR_FIGURE % f.conductor_spend if priced else UNPRICED,
                 f.conductor_turns, f.conductor_session_count,
                 ", on %s" % f.conductor_model if f.conductor_model else "",
                 " (estimate)" if f.conductor_estimated else ""))
        if f.conductor_estimated:
            print("The Conductor own spending figure is estimated: the output tokens of a session without a "
                  "result record are not yet known.")
        for contexts in turn_rows.session_contexts:
            print("Conductor context: first turn %d tokens, largest %d tokens" % (contexts[0], max(contexts)))
    else:
        print("Cost is every leaf of the run, and the conductor own %s."
              % ("closing accounting with them, which this log carries"
                 if f.conductor_counted else
                 "spending is not in it: this log carries no usage record of the conductor own"))

def print_conductor_tables(f):
    """The tables of the conductor's spending, per turn, comment family, phase and kind."""
    turn_rows = f.turn_rows
    if turn_rows:
        if turn_rows.estimated:
            print("The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the "
                  "result record's remaining cost.")
        table_head("#### Conductor per turn", "turn", ["dollars", "context"], [RIGHT, RIGHT])
        for turn_row in turn_rows:
            row(turn_row)
    if turn_rows:
        table_head("#### Conductor comments, by family", "family", ["turns", "output tokens", "dollars"],
                   [RIGHT, RIGHT, RIGHT])
        for name, (turns, tokens, dollars) in turn_rows.families.items():
            row([name, str(turns), str(tokens), DOLLAR_FIGURE % dollars])
    if f.conductor_by_phase:
        table_head("#### Conductor by phase (estimated: each turn placed by its timestamp)", "phase",
                   ["turns", DOLLARS], [RIGHT, RIGHT])
        for window, entry in f.conductor_by_phase.items():
            cost = entry["cost_usd"]
            row([window, "%d" % entry["turns"], UNKNOWN if cost is None else "%.2f" % cost])
    if f.conductor_by_kind:
        table_head("#### Conductor by kind of turn (estimated)", "kind", ["turns", "output tokens", DOLLARS],
                   [RIGHT, RIGHT, RIGHT])
        for kind, entry in f.conductor_by_kind.items():
            cost = entry["cost_usd"]
            row([kind, "%d" % entry["turns"], "%d" % entry["output_tokens"],
                 UNKNOWN if cost is None else "%.2f" % cost])
        print()  # a line straight after a table would read as one more row of it

def print_conductor(f):
    """The sentences and tables about the conductor's own spending."""
    print_conductor_spending(f)
    print_conductor_tables(f)
