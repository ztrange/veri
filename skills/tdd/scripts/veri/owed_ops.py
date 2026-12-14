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
    pending = []
    for comment in github.issue_comments(number):
        line = (comment.get("body") or "").split("\n")[0]
        owed, answered = OWED.match(line), DONE.match(line)
        if owed:
            pending.append(owed.group(1))
        elif answered:
            pending = [issue for issue in pending if issue != answered.group(1)]
    for issue in pending:
        run_records.delete(issue, ".")
        github.gh_comment_post(number, github.published("veri-owed-done: delete %s" % run_records.ref(issue)))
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
