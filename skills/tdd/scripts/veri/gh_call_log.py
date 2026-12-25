"""The file of the gh calls veri made: one JSON line per call, a file per UTC date under veri's home."""
import contextlib
import json
import os
import sys
import time

import journal_files


def note(method, path, code):
    now = int(time.time())
    directory = os.path.join(journal_files.veri_home(), "gh-calls")
    with contextlib.suppress(OSError):
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, time.strftime("%Y-%m-%d.jsonl", time.gmtime(now))), "a") as handle:
            line = {"ts": now, "issue": os.environ.get("VERI_ISSUE", ""), "script": os.path.basename(sys.argv[0]),
                    "method": method, "path": path, "exit": code}
            handle.write(json.dumps(line) + "\n")
