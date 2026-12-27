"""release-covered.sh's work, run in-process: put back on the queue the refactor issue #<m> blocked on an issue titled
`Replace the untested code #<m> changes`, amending nothing, or the old `Cover the behaviour #<m> refactors`, first
amending #<m>'s `Test command:` line and criteria."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile

import case_reader
import detect_test_command
import github
import issue_body
import release_issue

USAGE = "usage: release-covered.sh <issue-number>\n"
# The titles of a coverage issue: the refactor issue is read from it, never from the
# `## Blocked by` of every open issue, which would also release an issue a human blocked on this one (PRD 031, D6).
TITLE = re.compile(r"Cover the behaviour #([1-9][0-9]*) refactors|Replace the untested code #([1-9][0-9]*) changes")


def issue(number):
    """Issue <number>'s REST record; None once gh has given no answer, or one that is not a JSON object (stderr
    written)."""
    run = github.gh_api("repos/{owner}/{repo}/issues/%s" % number, stderr=subprocess.PIPE)
    try:
        record = json.loads(run.stdout) if run.returncode == 0 else None
    except json.JSONDecodeError:
        record = None
    if not isinstance(record, dict):
        sys.stderr.write("release-covered.sh: no answer from gh reading #%s\n" % number)
        return None
    return record


def case_heads(patch, sign):
    """The case names on the <patch> lines that start with <sign>, in patch order."""
    matches = (case_reader.CASE_HEAD.match(line[1:]) for line in patch if line.startswith(sign))
    return [match.group(match.lastindex) for match in matches if match]


def added_cases(patch):
    """The case names <patch> adds and does not also remove, in patch order."""
    lines = patch.split("\n")
    removed = set(case_heads(lines, "-"))
    return [case for case in case_heads(lines, "+") if case not in removed]


def coverage_test_files(covering):
    """The test files the merged pull request that closed coverage issue <covering> added, and the cases it added to
    each other test file, in patch order."""
    run = github.gh_api("repos/{owner}/{repo}/issues/%s/timeline?per_page=100" % covering)
    events = json.loads(run.stdout) if run.returncode == 0 else []
    found, extended = [], {}
    for event in events:
        pull = (event.get("source") or {}).get("issue") or {}
        if event.get("event") != "cross-referenced" or not (pull.get("pull_request") or {}).get("merged_at"):
            continue
        if not re.search(r"\bCloses #%s\b" % covering, pull.get("body") or ""):
            continue
        files = github.gh_api("repos/{owner}/{repo}/pulls/%s/files?per_page=100" % pull.get("number"))
        for entry in json.loads(files.stdout) if files.returncode == 0 else []:
            name = entry.get("filename") or ""
            if not case_reader.is_test_path(name):
                continue
            if entry.get("status") == "added":
                found.append(name)
                continue
            cases = added_cases(entry.get("patch", ""))
            if cases:
                extended.setdefault(name, []).extend(cases)
    return found, extended


def add_criterion(lines, criterion):
    """Insert <criterion> unchecked into the issue body <lines>; False when the body has no criteria or already has
    it."""
    criteria = issue_body.criteria("\n".join(lines))
    if not criteria or any(line.rstrip().endswith(criterion) for _, line in criteria):
        return False
    at = criteria[-1][0] + 1
    at += len(list(itertools.takewhile(lambda line: line.startswith(" "), lines[at:])))
    lines.insert(at, "- [ ] " + criterion)
    return True


def deletion_criteria(covering, added, extended):
    """The criteria that delete what coverage issue <covering> wrote: its <added> files, then its <extended> cases."""
    deletions = ["The characterization cases #%s added to `%s` are deleted once every refactoring step is done: %s"
                 % (covering, name, ", ".join(cases)) for name, cases in extended.items()]
    if added:
        deletions.insert(0, "The characterization test files #%s added are deleted once every refactoring step is "
                            "done: %s" % (covering, ", ".join(added)))
    return deletions


def amend_refactor_issue(covering, refactor):
    """Append a one-file run of each test file coverage issue <covering> added, or added cases to, to #<refactor>'s
    last `Test command:` line, and to its acceptance criteria the criteria to delete those files and cases; the files
    appended, None when no one-file command resolves."""
    lines = github.gh_issue_view(refactor, "body").split("\n")
    at = max((i for i, line in enumerate(lines) if line.startswith("Test command:")), default=None)
    added, extended = coverage_test_files(covering)
    missing = [] if at is None else [name for name in [*added, *extended] if name not in lines[at]]
    if missing:
        one = detect_test_command.resolved("one test file", None, ".")
        if one is None:
            sys.stderr.write("release-covered.sh: no `veri: one test file:` command to run the added test files: %s\n"
                             % " ".join(missing))
            return None
        command = lines[at].rstrip("\r")
        end = lines[at][len(command):]
        for name in missing:
            command += " && { test ! -f %s || sh -c '%s' _ %s; }" % (name, os.fsdecode(one), name)
        lines[at] = command + end
    inserted = [add_criterion(lines, deletion) for deletion in deletion_criteria(covering, added, extended)]
    if not any(inserted) and not missing:
        return []
    with tempfile.TemporaryDirectory() as scratch:
        path = os.path.join(scratch, "body.md")
        with open(path, "w") as out:
            out.write("\n".join(lines))
        github.gh_issue_edit(refactor, path)
    return missing


def main(argv):
    if len(argv) != 1 or not re.fullmatch(r"[1-9][0-9]*", argv[0]):
        sys.stderr.write(USAGE)
        return 2
    covering = issue(argv[0])
    if covering is None:
        return 2
    match = TITLE.fullmatch(covering.get("title") or "")
    if not match:
        sys.stderr.write("release-covered.sh: #%s is not a coverage issue a refactor run filed; nothing to release\n"
                         % argv[0])
        return 3
    refactor = match.group(match.lastindex)
    record = issue(refactor)
    if record is None:
        return 2
    labels = [label.get("name") for label in record.get("labels") or [] if isinstance(label, dict)]
    if record.get("state") != "open" or "bailed" not in labels:
        sys.stderr.write("release-covered.sh: #%s is not an open bailed issue; nothing to release\n" % refactor)
        return 3
    amended = amend_refactor_issue(argv[0], refactor) if match.group(1) else []
    if amended is None:
        return 2
    if amended:
        print("amended #%s test command: %s" % (refactor, " ".join(amended)))
    code = release_issue.released(refactor)
    if code == 0:
        print("released #%s" % refactor)
    return code


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
