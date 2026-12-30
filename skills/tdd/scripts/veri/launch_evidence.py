"""What the run's journal shows of a step's red leaf."""
import event_log


def red_unpassed(step):
    try:
        records = event_log.events(".", "launch", "verdict", skip_unreadable=True)
    except OSError:
        return False
    unpassed = None
    for rec in records:
        if str(rec.get("step")) != step:
            continue
        if rec.get("event") == "launch" and rec.get("phase") == "red":
            unpassed = True
        elif rec.get("event") == "verdict" and rec.get("phase") in ("red", "pin") and unpassed is not None:
            unpassed = rec.get("verdict") != "PASS"
    return unpassed is True
