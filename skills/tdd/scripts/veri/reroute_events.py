"""The events-log readers wrong-test-route.sh routes on: the reroutes and green revises of a step."""
import event_log


def _step_events(step, name):
    try:
        events = event_log.read_events(".tdd/events.jsonl", skip_unreadable=True)
    except OSError:
        return []
    latest_resume = max((i for i, e in enumerate(events) if e.get("event") == "resume"), default=-1)
    return [e for i, e in enumerate(events)
            if i > latest_resume and e.get("event") == name and e.get("step") == step]


def reroutes(step):
    return _step_events(step, "reroute")


def green_revised(step):
    return any(e.get("phase") == "green" for e in _step_events(step, "revise"))


def rerouted(step):
    # A test-text reroute (#4885) sends a verify-green REJECT of frozen test text to a red revise; it is
    # not the step's one free reroute, so it leaves the red, repair, supersede and fixture routes free.
    return any(e.get("kind") != "test-text" for e in reroutes(step))


def missing_reroutes(step):
    """The `reroute` events of kind `missing` naming <step> since the last `resume`, in `.tdd/events.jsonl` of the
    cwd."""
    return sum(1 for e in reroutes(step) if e.get("kind") == "missing")
