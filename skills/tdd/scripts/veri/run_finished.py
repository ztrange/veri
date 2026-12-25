"""run-finished.sh's checks, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import functools
import json
import os
import sys

import event_log
import github
import pid_file
import run_dir as layout
import status
from ledger import OPEN_STEP, is_human_owed, ledger_steps
from run_end import MARKS, handback_may_stand, standing_mark

json_document = functools.partial(status.json_document, read_states=False)

USAGE = "usage: run-finished.sh <issue>\n"


def pr_body(pr):
    number = pr.rstrip("/").rsplit("/", 1)[-1]
    page = github.gh_json_page("pr.json", "repos/{owner}/{repo}/pulls/" + number,
                               "pr", "view", pr, "--json", "body")
    try:
        return json.loads(page)["body"]
    except (ValueError, KeyError) as error:
        raise github.NoAnswer("no PR body") from error


def unmet_lines(run_dir, ledger, pr):
    with open(ledger, encoding="utf-8") as f:
        steps = ledger_steps(f.read())
    unmet = [("unchecked", r.text) for r in steps if r.state == "open"]
    unmet += [("refactor-pending", r.text) for r in steps if r.pending == "1"]
    body = pr_body(pr)
    open_line = OPEN_STEP + " "
    star_line = "* " + OPEN_STEP[2:] + " "
    texts = [ln.lstrip()[len(open_line):] for ln in body.splitlines()
             if ln.lstrip().startswith((open_line, star_line))]
    unmet += [("human-owed", t) for t in texts
              if is_human_owed(t)]
    if not unmet and (conductor := pid_file.live_conductor(run_dir)) and int(conductor) not in pid_file.ancestors():
        unmet = [("conductor-live", conductor)]
    return unmet


def main(argv):
    if len(argv) != 1:
        sys.stderr.write(USAGE)
        return 2
    issue = argv[0]
    run_dir = layout.worktree(layout.main_tree(missing=""), issue)
    if not os.path.isdir(run_dir):
        sys.stderr.write("run-finished.sh: no run for issue %s\n" % issue)
        return 2
    runs = json.loads(json_document()[1])["runs"]
    run = next((r for r in runs if r["issue"] == issue), None)
    ledger = layout.ledger(run_dir, issue)
    if run is None and not os.path.isfile(ledger):
        sys.stderr.write("run-finished.sh: cannot read %s\n" % ledger)
        return 2
    run = run or {}
    state = run.get("state", "")
    events = event_log.events(run_dir)
    last_end = standing_mark(events, (*MARKS, "vish-handback"))
    handed_back = (handback_may_stand(state, events) and last_end.get("event") == "vish-handback"
                   and last_end.get("outcome") == "pr-ready")
    if state != "done" and not handed_back:
        print("not-done %s" % state)
        return 1
    pr = run.get("pr", "") or (last_end.get("pr", "") if handed_back else "")
    if not pr:
        sys.stderr.write("run-finished.sh: no PR is recorded for issue %s\n" % issue)
        return 2
    try:
        unmet = unmet_lines(run_dir, ledger, pr)
    except github.NoAnswer:
        sys.stderr.write("run-finished.sh: the PR body could not be read\n")
        return 2
    for name, step in unmet:
        print("%s %s" % (name, step))
    return 1 if unmet else 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
