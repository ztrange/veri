"""Context growth of a session, measured from its transcript records."""


def growth(records, baseline=None):
    context = None
    first = None
    seen = set()
    session = None
    for record in records:
        if record.get("type") == "system" and record.get("subtype") == "init":
            if record.get("session_id") is None or record["session_id"] != session:
                first = None
            session = record.get("session_id")
        message = record.get("message")
        usage = message.get("usage") if isinstance(message, dict) else None
        if usage:
            msg_id = message.get("id")
            if msg_id in seen:
                continue
            seen.add(msg_id)
            context = (
                usage["input_tokens"]
                + usage["cache_read_input_tokens"]
                + usage["cache_creation_input_tokens"]
            )
            if first is None:
                first = context
    if first is None:
        return None
    return context - (first if baseline is None else baseline)
