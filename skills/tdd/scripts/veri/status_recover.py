"""The `recover` readers behind `status.sh --recover`."""
import glob
import json
import os
import re
import subprocess
import sys

import github
import markdown_sections
import role_state
import run_dir
from journal_files import journals, run_name

RECOVER_HEADINGS = ["Runs", "Bailed", "PRs", "Merge lock", "State", "Pending decisions", "Pending messages",
                    "Questions", "Unasked questions", "Answered questions"]


def recover_runs():
    from pid_file import recorded_alive
    lines = []
    for run in glob.glob(os.path.join(run_dir.worktrees(run_dir.main_tree(missing="")), "*")):
        n = os.path.basename(run)
        try:
            with open(run_dir.ledger(run, n)) as f:
                heading = f.readline().rstrip("\n")
        except FileNotFoundError:
            continue
        title = heading.split(" — ", 1)[-1]
        lines.append("#%s %s %s" % (n, title, recorded_alive(run) or "dead"))
    return lines


def recover_bailed():
    from classify_bail import CATEGORIES
    lines = []
    for path, events in journals():
        events = [e for e in events if e.get("event") != "conductor-turn"]
        if events and events[-1].get("event") == "bail":
            cause = events[-1].get("cause", "")
            lines.append("%s %s" % (run_name(path), CATEGORIES.get(cause, cause)))
    return lines


def refused_read_check(answer, what):
    if answer.returncode != 0:
        raise OSError("status.sh --recover: GitHub refused the %s: %s" % (what, answer.stderr.strip()))


def recover_prs():
    answer = github.gh_probe("api", "repos/{owner}/{repo}/pulls?state=open")
    refused_read_check(answer, "open pull request read")
    lines = []
    for pr in json.loads(answer.stdout):
        closes = github.closed_issues(pr["body"], loose=True)
        state = "draft" if pr["draft"] else "ready"
        single = github.gh_probe("api", "repos/{owner}/{repo}/pulls/%d" % pr["number"])
        refused_read_check(single, "single pull request read for #%d" % pr["number"])
        try:
            mergeable = json.loads(single.stdout)["mergeable_state"] or "unknown"
        except (ValueError, KeyError) as error:
            raise OSError("status.sh --recover: GitHub returned an unreadable single pull request read for #%d"
                          % pr["number"]) from error
        lines.append("#%d %s %s %s" % (pr["number"], "#" + closes[0] if closes else "-", state, mergeable))
    return lines


def recover_lock():
    holder = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "merge-lock.sh")
    out = subprocess.run([holder, "holder"], capture_output=True, text=True).stdout.strip()
    if out.startswith("stale"):
        return ["stale"]
    return [out or "free"]


def recover_items(role, lane, *kinds):
    return role_state.State(role_state.read_lines(role, lane) or []).items(*kinds)


def recover_state(role, lane=None):
    lines = role_state.read_lines(role, lane)
    if lines is None:
        return ["no state file"]
    state = role_state.State(lines)
    return ["%s %s" % (key, state.field(key))
            for key in ("n", "lane", "auto") if state.field(key) is not None] + state.items("timed-n", "override")


ASKED_LINE = re.compile(r"## Asked \S+")


def question_state(path):
    """Which recovery section lists the question file <path>: "Answered questions" when it has an `## Answer` line,
    else "Questions" when it has an `## Asked <session-id>` line (asked, open) or cannot be read, else "Unasked
    questions" (written, never asked). The file is read once, and a line inside a code fence is no heading
    (`markdown_sections.unfenced`, the rule record-answer.sh reads the file by)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return "Questions"
    lines = [line.rstrip() for _, line in markdown_sections.unfenced(text)]
    if "## Answer" in lines:
        return "Answered questions"
    return "Questions" if any(ASKED_LINE.fullmatch(line) for line in lines) else "Unasked questions"


QUESTION_SECTIONS = ("Questions", "Unasked questions", "Answered questions")


def recover_questions(lane):
    """{section: paths}: the lane's question files sorted into recovery's three question sections, each file judged
    once by `question_state`, so it is in exactly one: each regular `.tdd/questions/<lane>-*.md` (`main-*` with no
    lane), by its `.tdd/questions/<name>` path, sorted by name. One bad entry never stops recovery: a directory or
    dangling link is skipped, and a file that cannot be read is listed under Questions."""
    directory = os.path.join(run_dir.main_tree(missing=""), ".tdd", "questions")
    sections = {section: [] for section in QUESTION_SECTIONS}
    for path in sorted(glob.glob(os.path.join(directory, "%s-*.md" % (lane or "main")))):
        if os.path.isfile(path):
            sections[question_state(path)].append(os.path.join(".tdd", "questions", os.path.basename(path)))
    return sections


def recover(role, lane=None):
    if role != "dev":
        print("usage: status.sh --recover dev [--lane <lane>]", file=sys.stderr)
        return 2
    questions = recover_questions(lane)
    bodies = {"Runs": recover_runs, "Bailed": recover_bailed, "PRs": recover_prs, "Merge lock": recover_lock,
              "State": lambda: recover_state(role, lane),
              "Pending decisions": lambda: recover_items(role, lane, "decision"),
              "Pending messages": lambda: recover_items(role, lane, "message"),
              **{section: lambda section=section: questions[section] for section in QUESTION_SECTIONS}}
    try:
        sections = [(heading, bodies[heading]()) for heading in RECOVER_HEADINGS]
    except OSError as refused:
        print(refused, file=sys.stderr)
        return 2
    for heading, lines in sections:
        print(heading)
        print("\n".join(lines) or "none")
    return 0
