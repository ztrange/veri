"""The records of a conductor log."""
import json


def each_record(lines, take):
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        take(record)
