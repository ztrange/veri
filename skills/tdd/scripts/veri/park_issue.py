"""park-issue.sh's work, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import subprocess
import sys
import tempfile

import blocked_by
import event
import github
import journal_files
import markdown_sections
import tunables

USAGE = ("usage: park-issue.sh <issue-number> <cause> <unblock> [<pr-number|PR-URL>] [--blocked-by <n>[,<n>…]]"
         " [--question-file <path>]\n")
QUESTION_HEADINGS = ("#### Question", "#### Options", "#### Found", "#### Recommendation")
COMMENT_LIMIT = 65536  # GitHub refuses an issue comment body longer than this many characters
BYTE_LIMIT = 120000  # the body goes to gh as one argument; Linux refuses a single argument over 131,072 bytes


# Room left under both limits: the body is redacted before it is cut, so what is measured is what github.bounded posts;
# redacting it again there replaces nothing more, and these 256 characters (and bytes) absorb any secret a cut join
# could still form, each replacement ([redacted], 10 characters) at most 2 longer than the shortest value it hides (8).
MARGIN = 256


def fits(body):
    return len(body) <= COMMENT_LIMIT - MARGIN and len(body.encode("utf-8")) <= BYTE_LIMIT - MARGIN


def cut_at(head, question, cut):
    """<head> + <question> with <cut> characters taken from the question's middle and a line in their place saying
    so."""
    marker = ("\n[%d characters of the question file cut here: a comment is kept within %d characters and %d bytes]\n"
              % (cut, COMMENT_LIMIT, BYTE_LIMIT))
    keep = (len(question) - cut) // 2
    return head + question[:keep] + marker + question[len(question) - (len(question) - cut - keep):]


def fit(head, question):
    """<head> + <question>, both as github.published posts them, the question cut in its middle, on a character
    boundary, by the fewest characters that keep the whole MARGIN within COMMENT_LIMIT characters and BYTE_LIMIT UTF-8
    bytes: its opening (the question) and its end (the recommendation) stay."""
    head, question = github.published(head), github.published(question)
    if fits(head + question):
        return head + question
    low, high = 1, len(question)
    while low < high:
        mid = (low + high) // 2
        low, high = (low, mid) if fits(cut_at(head, question, mid)) else (mid + 1, high)
    return cut_at(head, question, low)


def origin_slug():
    url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True).stdout
    return "/".join(re.split(r"[/:]", url.strip().removesuffix(".git"))[-2:])


def cut_flag(argv, flag):
    """(argv without `<flag> <value>`, <value> or None without the flag); None for argv when the flag has no value or is
    repeated."""
    if flag not in argv:
        return argv, None
    at = argv.index(flag)
    rest = argv[:at] + argv[at + 2:]
    if at + 1 >= len(argv) or flag in rest:
        return None, None
    return rest, argv[at + 1]


def split_blocker(argv):
    """(argv without `--blocked-by <n>`, <n> or None); None for argv when the flag is malformed or repeated."""
    rest, value = cut_flag(argv, "--blocked-by")
    if value is None:
        return rest, None
    if not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*", value):
        return None, None
    return rest, value.split(",")


def block_on(number, blockers):
    """List each of <blockers> under <number>'s `## Blocked by`, so selection waits on them and it inherits <number>'s
    band."""
    body = github.gh_issue_view(number, "body").rstrip("\n")
    new = [b for b in blockers if int(b) not in blocked_by.blockers(body, "")]
    if not new:
        return
    fd, tmp = tempfile.mkstemp()
    try:
        with os.fdopen(fd, "w") as f:
            for b in new:
                body = blocked_by.add(body, b)
            f.write(body + "\n")
        github.gh_issue_edit(number, tmp)
    finally:
        os.remove(tmp)


def read_question(argv):
    """(argv without `--question-file <path>`, "\\n" + the file's text, or "" without the flag); (None, why) when the
    flag has no path, is repeated, or names a file that cannot be read or lacks one of QUESTION_HEADINGS."""
    rest, path = cut_flag(argv, "--question-file")
    if rest is None:
        return None, "--question-file takes one path, once"
    if path is None:
        return rest, ""
    try:
        with open(path, encoding="utf-8") as f:
            question = "\n" + f.read()
    except OSError as e:
        return None, "cannot read the --question-file %s: %s" % (path, e.strerror or e)
    except UnicodeDecodeError as e:
        return None, ("cannot read the --question-file %s: not UTF-8 text (byte %d: %s)"
                      % (path, e.start, e.reason))
    unfenced = [line for line, f in zip(question.splitlines(), markdown_sections.fenced_lines(question), strict=True)
                if not f]
    missing = [h for h in QUESTION_HEADINGS if h not in unfenced]
    if missing:
        return None, "the question file lacks the heading %s" % ", ".join(missing)
    return rest, question


def parse_args(argv):
    """(the positional arguments, the question, the blockers or None), or None after saying on stderr which argument is
    bad."""
    argv, question = read_question(argv)
    if argv is None:
        sys.stderr.write("park-issue.sh: %s\n" % question)
        return None
    argv, blocker = split_blocker(argv)
    if argv is None:
        sys.stderr.write("park-issue.sh: --blocked-by takes a comma-separated list <n>[,<n>…]\n")
        sys.stderr.write(USAGE)
        return None
    if len(argv) not in (3, 4):
        sys.stderr.write("park-issue.sh: too many arguments\n" if len(argv) > 4 else "")
        sys.stderr.write(USAGE)
        return None
    number, cause, unblock = argv[:3]
    if not number.strip("0") or not number.isascii():
        sys.stderr.write("park-issue.sh: bad issue number %s\n" % number)
        return None
    for bad, name in ((not number.isdigit(), "issue number"), (not cause, "cause"), (not unblock, "unblock")):
        if bad:
            sys.stderr.write("park-issue.sh: bad %s\n" % name)
            return None
    pr_url = len(argv) == 4 and re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/pull/[1-9][0-9]*", argv[3])
    if len(argv) == 4 and not (pr_url and origin_slug() == pr_url.group(1) or re.fullmatch(r"[1-9][0-9]*", argv[3])):
        sys.stderr.write(USAGE)
        return None
    if number in (blocker or []):
        sys.stderr.write("park-issue.sh: an issue cannot be blocked by itself\n")
        return None
    return argv, question, blocker


def main(argv):
    parsed = parse_args(argv)
    if parsed is None:
        return 2
    argv, question, blocker = parsed
    number, cause, unblock = argv[:3]
    try:
        labelled = github.gh_label_exists("parked")
    except github.NoAnswer:
        sys.stderr.write("park-issue.sh: no answer from gh reading the parked label\n")
        return 2
    if not labelled:
        sys.stderr.write("park-issue.sh: the repository has no `parked` label: create it (ready-check.sh reports it)\n")
        return 2
    pr = "PR: %s\n" % argv[3] if len(argv) == 4 else ""
    writes = [("Blocked by write", lambda: block_on(number, blocker))] if blocker else []
    writes += [
        ("label", lambda: (github.gh_issue_add_label(number, "parked"),
                           github.gh_issue_remove_label(number, "bailed"))),
        ("comment", lambda: github.gh_issue_comment(number, github.published(fit(
            github.PARKED_HEADING + "\nCause: %s\n%sUnblock: %s\n%s"
            % (cause, pr, unblock, "Blocked by: %s\n" % ", ".join("#" + b for b in blocker) if blocker else ""),
            question)))),
    ]
    if len(argv) == 4:
        writes.append(("PR write", lambda: github.gh_issue_add_label(argv[3].rsplit("/", 1)[-1], "parked")))
    for name, write in writes:
        try:
            write()
        except github.NoAnswer:
            sys.stderr.write("park-issue.sh: no answer from gh to the %s%s\n"
                             % (name, "" if name.endswith("write") else " call"))
            return 2
    record_park(number, cause, blocker, question)
    return 0


def record_park(number, cause, blocker, question):
    """Append the `park` line to issue <number>'s journal (alone, from a main working tree); a line that cannot be
    written is one stderr line, never the park's exit code: the park on GitHub is done."""
    top = event.toplevel()
    if not (top and journal_files.journal_path(top, number)):
        sys.stderr.write("park-issue.sh: cannot write the park line: no journal for #%s, as %s has no origin remote\n"
                         % (number, top or "the working directory, outside a git repository,"))
        return
    event.mark_at(event.RunPlace(top, event.context(tunables.with_values(VERI_ISSUE=number)),
                                 journal_only_on_main=True),
                  "park",
                  ["cause=" + cause, "blocked_by=" + ",".join(blocker or []),
                   "question=" + ("yes" if question else "no")])


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
