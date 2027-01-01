"""pr-body.sh's body write, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import re
import sys

import extra_code
import github
import run_dir
import run_records

BEGIN, END = "<!-- veri:run-body -->", "<!-- /veri:run-body -->"
USAGE = "usage: pr-body.sh <pr-number> <body-file>"
UNCHECKED_PREFIX = re.compile(r"^\s*(?:(?:[-*]|[0-9]+[.)])\s+)?(?=`?unchecked:)", re.IGNORECASE | re.ASCII)


def draft_body(n, k):
    """Step 2.3's draft PR body for issue <n> with <k> steps planned."""
    return ("%s\nCloses #%s — work in progress: %d steps planned. The ledger %s is the source of truth.\n%s"
            % (BEGIN, n, k, os.path.relpath(run_dir.ledger(".", n)), END))


def draft_args(base, branch, title, body):
    """The `gh` arguments opening <branch>'s draft PR onto <base>, printing its url."""
    return ("api", "repos/{owner}/{repo}/pulls", "-F", "draft=true", "-f", "base=" + base, "-f", "head=" + branch,
            "-f", "title=" + title, "-f", "body=" + body, "-q", ".html_url")


def issue_file(body_file, text, suffix):
    issue = re.search(r"Closes #(\d+)", text)
    path = issue and os.path.join(os.path.dirname(body_file), "issue-%s%s" % (issue[1], suffix))
    if not path or not os.path.exists(path):
        return None
    with open(path) as f:
        return f.read()


def record_section(body_file, text, suffix, heading):
    record = issue_file(body_file, text, suffix)
    if record is None:
        return ""
    return "\n%s\n\n" % heading + "".join("- %s\n" % line for line in record.splitlines())


def length_section(body_file, text):
    return record_section(body_file, text, "-file-length", "### File length")


def moved_section(body_file, text):
    return record_section(body_file, text, "-moved-gaps.md", "## Untested code this run only moved")


def unchecked_section(body_file):
    path = os.path.join(os.path.dirname(body_file), "verify-branch.reason")
    if not os.path.exists(path):
        return ""
    with open(path) as f:
        lines = [UNCHECKED_PREFIX.sub("", line) for line in f.read().split("\n") if UNCHECKED_PREFIX.match(line)]
    bullets = ["- %s\n" % line for line in lines
               if line.split(":", 1)[1].strip().lower() not in ("none", "none.")]
    return "\n## Behaviours the last review could not check\n\n" + "".join(bullets) if bullets else ""


def removed_section(body_file, text):
    ledger = issue_file(body_file, text, ".md") or ""
    _, heading, bullets = ledger.partition(extra_code.REMOVED_HEADING)
    return heading + bullets


def main(argv):
    if len(argv) != 2:
        print(USAGE, file=sys.stderr)
        return 2
    path = "repos/{owner}/{repo}/pulls/%s" % argv[0]
    read = github.gh_api(path)
    if read.returncode != 0:
        print("pr-body.sh: cannot read the body of PR #%s" % argv[0], file=sys.stderr)
        return 2
    current = json.loads(read.stdout)["body"] or ""
    with open(argv[1]) as f:
        text = f.read()
    sections = (length_section(argv[1], text) + moved_section(argv[1], text) + unchecked_section(argv[1])
                + removed_section(argv[1], text))
    mine = BEGIN + "\n" + text + sections + "\n" + END
    pattern = re.compile(re.escape(BEGIN) + ".*?" + re.escape(END), re.S)
    body, replaced = pattern.subn(lambda _: mine, current)
    if not replaced:
        body = mine
    body = run_records.redact_local(body, os.getcwd())
    write = github.run_gh("api", "-X", "PATCH", path, "-f", "body=" + body)
    if write.returncode != 0:
        print("pr-body.sh: cannot write the body of PR #%s" % argv[0], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
