"""The records of a conductor log."""
import json


def each_record(lines, take):
    for line in lines:
        take(json.loads(line))
