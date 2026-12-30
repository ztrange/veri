"""The conductor's stream relay: the child's stdout to the terminal, and into the result collectors."""
import json
import os

from leaf_log import result_records, result_text
from redaction import redact_listed


def relay(stream, terminal, collectors):
    for raw in stream:
        try:
            os.write(terminal, redact_listed(raw))
        except OSError:
            collectors.unread.append(True)
        text = result_text(raw)
        if text is not None:
            collectors.results.append(text)
        collectors.records.extend(result_records([raw.decode(errors="replace")]))

        usage = assistant_usage(raw)
        if usage is not None:
            if not collectors.first_turn:
                collectors.first_turn.append(usage)
            getattr(collectors, "take_turn", lambda record: None)(json.loads(raw))


def assistant_usage(raw):
    try:
        obj = json.loads(raw)
    except ValueError:
        return None
    if isinstance(obj, dict) and obj.get("type") == "assistant":
        usage = (obj.get("message") or {}).get("usage")
        if isinstance(usage, dict):
            return usage
    return None
