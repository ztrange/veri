"""owed-ops.sh's work, run in-process: replays the operations a cloud session recorded owed."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import re
import sys

import github
import run_records

USAGE = "usage: owed-ops.sh drain\n"
LABEL = "veri-owed"
OWED = re.compile(r"veri-owed: delete refs/veri/runs/(\d+)$")
DONE = re.compile(r"veri-owed-done: delete refs/veri/runs/(\d+)$")


def _drain(number):
    lines = [(comment.get("body") or "").split("\n")[0] for comment in github.issue_comments(number)]
    done = {answered.group(1) for answered in map(DONE.match, lines) if answered}
    for owed in map(OWED.match, lines):
        if owed and owed.group(1) not in done:
            ref = run_records.ref(owed.group(1))
            run_records.delete(owed.group(1), ".")
            github.gh_comment_post(number, github.published("veri-owed-done: delete %s" % ref))
    github.gh_issue_remove_label(number, LABEL)


def main(argv):
    if argv != ["drain"]:
        sys.stderr.write(USAGE)
        return 2
    for issue in json.loads(github.gh_issue_list("--label", LABEL, "--state", "all", "--json", "number")):
        _drain(issue["number"])
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
