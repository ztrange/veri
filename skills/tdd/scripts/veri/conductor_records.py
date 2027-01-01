"""The records of a conductor log."""
import contextlib
import json


def each_record(lines, take):
    for line in lines:
        with contextlib.suppress(ValueError):
            record = json.loads(line)
            if isinstance(record, dict):
                take(record)
