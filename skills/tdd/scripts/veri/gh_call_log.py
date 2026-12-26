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

_SHORT_METHOD_OPTION = "-X"
_LONG_METHOD_OPTION = "--method"


def _method(argv):
    body_option = re.compile(r"-[fF].*|--(?:field|raw-field|input)(?:=.*)?")
    for before, word in zip(argv, argv[1:], strict=False):
        if before in (_SHORT_METHOD_OPTION, _LONG_METHOD_OPTION):
            return word
        glued = re.fullmatch(r"(?:%s|%s=)(.+)" % (_SHORT_METHOD_OPTION, _LONG_METHOD_OPTION), word)
        if glued:
            return glued[1]
    return "POST" if any(body_option.fullmatch(word) for word in argv) else "GET"


def _endpoint(argv):
    value_options = (_SHORT_METHOD_OPTION, _LONG_METHOD_OPTION, "-H", "-q", "--jq", "-f", "-F", "--field", "--input",
                     "--raw-field", "--header", "--hostname", "--cache", "-t", "--template", "-p", "--preview")
    return next(word for before, word in zip(argv[1:], argv[2:], strict=False)
                if not word.startswith("-") and before not in value_options)


def _shape(endpoint):
    path, mark, query = endpoint.partition("?")
    path = re.sub(r"repos/[^/]+/[^/]+", "repos/{owner}/{repo}", path)
    path = re.sub(r"(?<=/)\d+(?![^/])", "{n}", path)
    path = re.sub(r"[0-9a-f]{7,}", "{sha}", path)
    return path + mark + re.sub(r"=[^&]*", "={v}", query)


def _directory():
    return os.path.join(journal_files.veri_home(), "gh-calls")


def _count(line, start, issue, kinds, scripts):
    with contextlib.suppress(ValueError, KeyError, TypeError):
        call = json.loads(line)
        if call["ts"] >= start and (issue is None or call["issue"] == issue):
            kinds[(call["method"] + " " + call["path"]).lstrip()] += 1
            scripts[call["script"]] += 1


def counts_since(start, issue=None):
    kinds, scripts = collections.Counter(), collections.Counter()
    for name in glob.glob(os.path.join(_directory(), "*.jsonl")):
        with open(name) as handle:
            for line in handle:
                _count(line, start, issue, kinds, scripts)
    return kinds, scripts


def note(argv, code):
    api = argv[1] == "api"
    method, path = (_method(argv), _endpoint(argv)) if api else ("", " ".join(argv[1:3]))
    now = int(time.time())
    directory = _directory()
    with contextlib.suppress(OSError):
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, time.strftime("%Y-%m-%d.jsonl", time.gmtime(now))), "a") as handle:
            issue = tunables.read("VERI_ISSUE") or tunables.read("VERI_STATE_LABEL_ISSUE")
            line = {"ts": now, "issue": issue, "script": os.path.basename(sys.argv[0]),
                    "method": method, "path": _shape(path), "exit": code}
            handle.write(json.dumps(line) + "\n")
