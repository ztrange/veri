"""The file of the gh calls veri made: one JSON line per call, a file per UTC date under veri's home."""
import collections
import contextlib
import glob
import json
import os
import re
import sys
import time

import journal_files
import tunables


def _shape(endpoint):
    path, mark, query = endpoint.partition("?")
    path = re.sub(r"repos/[^/]+/[^/]+", "repos/{owner}/{repo}", path)
    path = re.sub(r"(?<=/)\d+(?![^/])", "{n}", path)
    path = re.sub(r"[0-9a-f]{7,}", "{sha}", path)
    return path + mark + re.sub(r"=[^&]*", "={v}", query)


def _directory():
    return os.path.join(journal_files.veri_home(), "gh-calls")


def _count(line, start, kinds, scripts):
    with contextlib.suppress(ValueError, KeyError, TypeError):
        call = json.loads(line)
        if call["ts"] >= start:
            kinds[(call["method"] + " " + call["path"]).lstrip()] += 1
            scripts[call["script"]] += 1


def counts_since(start):
    kinds, scripts = collections.Counter(), collections.Counter()
    for name in glob.glob(os.path.join(_directory(), "*.jsonl")):
        with open(name) as handle:
            for line in handle:
                _count(line, start, kinds, scripts)
    return kinds, scripts


def note(method, path, code):
    now = int(time.time())
    directory = _directory()
    with contextlib.suppress(OSError):
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, time.strftime("%Y-%m-%d.jsonl", time.gmtime(now))), "a") as handle:
            issue = tunables.read("VERI_ISSUE") or tunables.read("VERI_STATE_LABEL_ISSUE")
            line = {"ts": now, "issue": issue, "script": os.path.basename(sys.argv[0]),
                    "method": method, "path": _shape(path), "exit": code}
            handle.write(json.dumps(line) + "\n")
