"""refactor-candidates.sh's one candidates issue per run, filed in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import json
import os
import re
import sys

import entry
import github
import github_issues
import github_queue
import refactor_touched
import run_records
import tidy_first
from refactor_owed import NOT_DONE_MARK, applied_records, not_done_records, repeats

USAGE = "usage: refactor-candidates.sh <issue> <owed-file> | --follow-up <issue>\n"
OUT_OF_BOUNDS_MARK = "- out-of-bounds | "
TITLE = "Refactor candidates left by #"
NOTHING_TO_DO = 3
STEP_FAILED = "step-failed"


def rows(owed):
    lines = owed.split("\n")
    applied = list(applied_records(lines))
    failed = [text for reason, _, text in not_done_records(lines) if reason == STEP_FAILED]
    for line in lines:
        reason = None
        if line.startswith(OUT_OF_BOUNDS_MARK):
            row, candidate = line, line.removeprefix(OUT_OF_BOUNDS_MARK)
        elif line.startswith(NOT_DONE_MARK):
            _, reason, candidate = line.split(" | ", 2)
            row = "- %s | %s" % (reason, candidate)
        else:
            continue
        if not repeats(candidate, applied if reason == STEP_FAILED else applied + failed):
            yield row


def module_of(row):
    path = re.search(r"[\w.-]+/[\w./-]+", row)
    return path.group(0).split("/")[0] if path else "unsorted"


def unheld(run_rows, own_title):
    """`run_rows` less each row other open refactor-owed issues name by smell and file, and those issues' numbers."""
    smells = [smell for smell, _ in tidy_first.catalogue()]

    def claims(line):
        named = [smell for smell in smells if smell in line]
        files = refactor_touched.named_files(re.sub(r"\.+(?![\w./-])", "", line)) if named else []
        return {(smell, file) for smell in named for file in files}

    mine = [claims(row) for row in run_rows]
    if not any(mine):
        return run_rows, []
    listed = json.loads(github_issues.gh_issue_list("--state", "open", "--search", "label:refactor-owed",
                                             "--limit", "1000", "--json", "number,title,body"))
    others = [other for other in listed if other.get("title") != own_title]
    held = {claim: other.get("number") for other in others for line in (other["body"] or "").split("\n")
            for claim in claims(line)}
    kept, holding = [], set()
    for row, claimed in zip(run_rows, mine, strict=True):
        if claimed and claimed <= held.keys():
            numbers = {held[claim] for claim in claimed}
            holding |= numbers
            holders = ", ".join("#%s" % number for number in numbers)
            sys.stderr.write("refactor-candidates: left out, held by %s: %s\n" % (holders, row))
        else:
            kept.append(row)
    return kept, holding


def grouped(run_rows):
    modules = {}
    for row in run_rows:
        modules.setdefault(module_of(row), []).append(row)
    return "\n\n".join("## %s\n%s" % (name, "\n".join(group)) for name, group in modules.items())


@contextlib.contextmanager
def queued_on_rate_limit(title, body, labels, start=None):
    """A post in the block that the secondary rate limit refuses queues the issue and ends the block."""
    try:
        yield
    except github.NoAnswer as refused:
        if "secondary rate limit" not in (refused.detail or str(refused.answer)):
            raise
        github_queue.queue_issue(github_queue.root(start), title, body, labels)


def replace_or_create(title, body, emptied):
    """The url of issue `title`, replaced (`emptied` with no body) or, if none is open, created, else None."""
    labels = ("refactor", "refactor-owed")
    existing = github_queue.open_titled(title)
    with queued_on_rate_limit(title, body, labels):
        if existing:
            number = str(existing[0]["number"])
            body = body if body.strip() else emptied
            github_queue.replace_body(number, body)
            github_queue.drop_issue(github_queue.root(), title)
            url = existing[0].get("url") or "/issues/" + number
        elif not body.strip():
            return None
        else:
            url = github.gh_issue_create(title, body)
            github_queue.drop_issue(github_queue.root(), title)
            number = re.search(r"([0-9]+)\s*$", url).group(1)
            for label in labels:
                github.gh_issue_add_label(number, label)
        return url
    sys.stderr.write("refactor-candidates: GitHub refused the post; queued the issue %s\n" % title)
    return None


def follow_up(issue):
    found = github_queue.open_titled(TITLE + issue)
    lines = (found[0]["body"] or "").split("\n") if found else []
    if not any(line.startswith("- ") and not line.startswith("- %s | " % STEP_FAILED) for line in lines):
        return NOTHING_TO_DO
    if "refactor" in github.gh_issue_view(issue, "labels").split("\n"):
        return NOTHING_TO_DO
    sys.stdout.write(found[0]["url"])
    return 0


def main(argv):
    if argv[:1] == ["--follow-up"] and len(argv) == 2 and entry.whole_number(argv[1], 0) is not None:
        return follow_up(argv[1])
    if len(argv) != 2 or entry.whole_number(argv[0], 0) is None:
        sys.stderr.write(USAGE)
        return 2
    issue, owed_file = argv
    try:
        with open(owed_file) as handle:
            owed = handle.read()
    except FileNotFoundError:
        return NOTHING_TO_DO
    if not any(line.startswith((OUT_OF_BOUNDS_MARK, NOT_DONE_MARK)) for line in owed.split("\n")):
        return NOTHING_TO_DO
    # The rows are leaves' own words: no local path, host or account name reaches the issue (as pr-body.sh, #4122).
    title = TITLE + issue
    kept, holders = unheld(list(rows(owed)), title)
    body = run_records.redact_local(grouped(kept), os.getcwd()) + "\n"
    emptied = "Every candidate of this run is already listed in %s.\n" % ", ".join("#%s" % number for number in holders)
    if not holders:
        emptied = "The run applied every candidate.\n"
    url = replace_or_create(title, body, emptied)
    if not kept or url is None:
        return NOTHING_TO_DO
    sys.stdout.write(url)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
