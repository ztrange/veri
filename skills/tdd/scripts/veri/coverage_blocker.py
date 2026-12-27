"""coverage-blocker.sh's logic: file `Replace the untested code #<n> changes` and block refactor issue #<n> on it.
The issue has `## Problem` (a `COVERED: no` report's `MUTATION:` lines), `## Region`, one criterion (the region is
replaced by a component built with TDD and deleted, and its pins are gone), `## Blocked by` and, when one resolves,
`Test command:`. It is labelled `filed-by:<lane>`, plus the opt-in label when a break is listed; never `legacy`. An
oversize region's is filed with no Cover report, lists no break and is opted in. Exit 0 filed or reused and #<n>
blocked; 2 bad arguments, an unreadable report or ledger, no step to name, no answer from gh, or not blocked."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import sys
import tempfile

import run_dir
import tunables
from blocked_by import add as block
from blocked_by import blockers
from detect_test_command import resolved
from github import (
    NoAnswer,
    gh_issue_create,
    gh_issue_edit,
    gh_issue_view,
    gh_rest_list,
)
from json_documents import documents
from ledger import ledger_steps, oversize_region, read_ledger
from ledger_steps import current_or_last_done_record
from report import report_values
from suite_red_resume import read_text

USAGE = "usage: coverage-blocker.sh <refactor-issue-number>"
ISSUES = "repos/{owner}/{repo}/issues"


def existing(*titles):
    try:
        pages = documents(gh_rest_list(ISSUES + "?state=open&per_page=100"))
    except (NoAnswer, json.JSONDecodeError):
        return None
    if not all(isinstance(page, list) for page in pages):
        return None
    for item in (item for page in pages for item in page):
        if item.get("title") in titles:
            return item["html_url"]
    return None


def oversized(ledger):
    try:
        return oversize_region(ledger_steps(read_ledger(ledger)))
    except OSError:
        return None


def unreadable(path, error):
    print("coverage-blocker.sh: cannot read %s: %s" % (path, error.strerror), file=sys.stderr)
    return 2


def read_or_report(read, path, expected=()):
    """read(path), or None once its OSError is reported; an `expected` one is raised instead."""
    try:
        return read(path)
    except expected:
        raise
    except OSError as error:
        unreadable(path, error)
        return None


def issue_body(n, region, oversize, mutations):
    if oversize:
        text = ("## Problem\n\nRefactor #%s refused: the region needs more than four replacement steps. "
                "The region is replaced first, then #%s can be retaken." % (n, n))
    else:
        text = ("## Problem\n\nRefactor #%s refused: its Cover probe found the code it would move uncovered "
                "(`COVERED: no`). "
                "The untested code is replaced first, then #%s can be retaken." % (n, n))
        text += "\n\n" + "\n".join(mutations)
    text += "\n\n## Region\n\n" + region
    text += ("\n\n## Acceptance criteria\n\n"
             "- [ ] The region is replaced by a component built with TDD and deleted, and its pins are gone.\n")
    text += "\n## Blocked by\n\nNone.\n"
    command = resolved("all", "", ".")
    if command is not None:
        text += "\nTest command: %s\n" % command.decode()
    return text


def file_or_reuse(n, text, opt_in):
    title = "Replace the untested code #%s changes" % n
    url = existing(title, "Cover the behaviour #%s refactors" % n)
    if url is not None:
        return url
    label = tunables.get("VERI_LABEL")
    lane = label.rsplit(":", 1)[1] if ":" in label else "main"
    try:
        labels = ((label,) if opt_in else ()) + ("filed-by:" + lane,)
        return gh_issue_create(title, text, *labels).rstrip("\n")
    except NoAnswer:
        return None


def drafted(n, ledger):
    oversize = False
    try:
        report = read_or_report(read_text, ".tdd/develop-cover.out", FileNotFoundError)
        if report is None:
            return None
        uncovered = "no" in report_values(report, "COVERED", strip=True)
        mutations = (["MUTATION:" + m for m in report_values(report, "MUTATION", space="kept", strip=True)]
                     if uncovered else [])
    except FileNotFoundError as error:
        region = oversized(ledger)
        if region is None:
            unreadable(".tdd/develop-cover.out", error)
            return None
        oversize, mutations = True, []
    if not oversize:
        content = read_or_report(read_ledger, ledger)
        if content is None:
            return None
        step = current_or_last_done_record(ledger_steps(content))
        if step is None:
            print("coverage-blocker.sh: %s holds no step to name as the region" % ledger, file=sys.stderr)
            return None
        region = step.text
    return issue_body(n, region, oversize, mutations), bool(mutations) or oversize


def block_on(n, url):
    try:
        body = gh_issue_view(n, "body")
    except NoAnswer:
        return False
    new = url.rsplit("/", 1)[-1]
    blocked = block(body.rstrip("\n"), new)
    if not new.isdigit() or int(new) not in blockers(blocked, ""):
        print("coverage-blocker.sh: could not block issue %s on the new coverage issue" % n, file=sys.stderr)
        return False
    fd, tmp = tempfile.mkstemp()
    try:
        with os.fdopen(fd, "w") as f:
            f.write(blocked + "\n")
        gh_issue_edit(n, tmp)
    except NoAnswer:
        return False
    finally:
        os.remove(tmp)
    return True


def main(argv):
    if not argv or not argv[0]:
        print(USAGE, file=sys.stderr)
        return 2
    n = argv[0]
    draft = drafted(n, run_dir.ledger(".", n))
    if draft is None:
        return 2
    url = file_or_reuse(n, *draft)
    if url is None or not block_on(n, url):
        return 2
    print(url)
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
