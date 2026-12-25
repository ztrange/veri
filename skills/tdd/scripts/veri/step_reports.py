"""comment.sh's file reads: a note file, and a developer's `KEY: value` report."""
import os
import sys

from report import report_values


def read_or_empty(path):
    try:
        with open(path) as f:
            return f.read()
    except FileNotFoundError:
        return ""


def with_note(body, note_file):
    if note_file:
        with open(note_file) as f:
            body += f"\n{f.read()}"
    return body


def read_report(path, keys):
    """{key: value} of each key's last `KEY: value` line; a key with none is absent."""
    text = read_or_empty(path)
    found = {key: report_values(text, key, occurrence="last", splitlines=True) for key in keys}
    return {key: value for key, value in found.items() if value is not None}


def missing_line(path, key):
    print(f"comment.sh: {path} has no {key}: line", file=sys.stderr)
    return 2


def missing_file(path):
    print(f"comment.sh: {path} is missing", file=sys.stderr)
    return 2


def load_report(path, keys, optional=()):
    if not os.path.exists(path):
        return None, missing_file(path)
    report = read_report(path, keys + optional)
    for key in keys:
        if key not in report:
            return None, missing_line(path, key)
    return report, 0
