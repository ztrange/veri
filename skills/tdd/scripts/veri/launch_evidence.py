"""What the run's journal shows of a step's red leaf."""
import event_log


def red_unpassed(step):
    try:
        launches = event_log.events(".", "launch", skip_unreadable=True)
    except OSError:
        return False
    return any(str(rec.get("step")) == step and rec.get("phase") == "red" for rec in launches)
