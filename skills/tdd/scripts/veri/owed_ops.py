"""owed-ops.sh's work, run in-process: replays the operations a cloud session recorded owed."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import json
import os
import re
import sys
import time

import entry
import git
import github
import run_dir
import run_records
import tunables

USAGE = "usage: owed-ops.sh drain | prune | record <issue> <operation> [<message-file>]\n"
LABEL = "veri-owed"
REMOTE = "origin"
BOT = "github-actions[bot]"
DONE = "veri-owed-done: "
TAG = "tag"
DONE_TAG = "done_tag"
OWED_TAG = re.compile(r"veri-owed: tag (\S+) (\S+)$")


def _replay_tag(name, sha, message):
    """True once origin holds tag <name> on <sha>: held there already, or tagged here and pushed. False (left owed)
    when origin holds it elsewhere, ls-remote or the push fails, or a local <name> points at another commit."""
    listed = git.network("ls-remote", REMOTE, "refs/tags/%s" % name, "refs/tags/%s^{}" % name)
    if listed.returncode:
        return False
    refs = dict(reversed(line.split("\t", 1)) for line in listed.stdout.splitlines() if "\t" in line)
    held = refs.get("refs/tags/%s^{}" % name) or refs.get("refs/tags/%s" % name)
    if held:
        return held == sha
    if git.git("tag", "-m", message, name, sha, capture_output=True, text=True).returncode:
        local = git.git("rev-parse", "--verify", "-q", "refs/tags/%s^{commit}" % name, capture_output=True, text=True)
        if local.returncode or local.stdout.strip() != sha:
            return False
    return not git.network("push", REMOTE, "refs/tags/%s" % name).returncode


def _replay(number, operation, replay, issue):
    refused = replay(issue, ".")
    if refused:
        sys.stderr.write("owed-ops.sh: #%s %s not replayed: %s\n" % (number, operation, refused))
        return False
    github.gh_comment_post(number, github.published(DONE + operation))
    return True


def _replay_ref(number, ref):
    if ref.startswith("refs/heads/"):
        run = git.network("push", REMOTE, "--delete", ref)
        if run.returncode and "remote ref does not exist" not in (run.stderr or ""):
            sys.stderr.write("owed-ops.sh: #%s delete %s not replayed: %s\n"
                             % (number, ref, (run.stderr or "").strip() or "exit %d" % run.returncode))
            return False
        github.gh_comment_post(number, github.published("%sdelete %s" % (DONE, ref)))
        return True
    return _replay(number, "delete %s" % ref, run_records.delete_ref, ref.rsplit("/", 1)[1])


def _owed_line(body):
    line = body.split("\n")[0]
    owed = re.match(r"veri-owed: delete (refs/veri/runs/\d+|refs/heads/\S+)$", line)
    move = re.match(r"veri-owed: (move refs/heads/veri-runs/(\d+) refs/veri/runs/\d+)$", line)
    branch = re.match(r"veri-owed: (delete refs/heads/veri-runs/(\d+))$", line)
    tag = OWED_TAG.match(line)
    if tag:
        return TAG, (tag.group(1), tag.group(2), body.partition("\n")[2])
    if branch:
        return "branch", (branch.group(1), branch.group(2))
    if move:
        return "move", (move.group(1), move.group(2))
    if owed:
        return "owed", owed.group(1)
    return None, None


def _classify(comment):
    body = comment.get("body") or ""
    line = body.split("\n")[0]
    answered = re.match(DONE + r"delete (refs/veri/runs/\d+|refs/heads/\S+)$", line)
    done_tag = re.match(DONE + r"tag (\S+) (\S+)$", line)
    done_move = re.match(DONE + r"(move refs/heads/veri-runs/\d+ refs/veri/runs/\d+)$", line)
    bot = (comment.get("user") or {}).get("login") == BOT
    kind, value = _owed_line(body)
    if kind and not bot and github.trusted_comment(comment):
        return kind, value
    if done_tag and (bot or github.trusted_comment(comment)):
        return DONE_TAG, done_tag.groups()
    if done_move and (bot or github.trusted_comment(comment)):
        return "done_move", done_move.group(1)
    if answered and (bot or github.trusted_comment(comment)):
        return "answered", answered.group(1)
    return None, None


def _unanswered(number):
    pending, moves, deletes, tags = [], [], [], []
    for comment in github.issue_comments(number):
        kind, value = _classify(comment)
        if kind == TAG:
            tags.append(value)
        elif kind == "branch":
            deletes.append(value)
        elif kind == "move":
            moves.append(value)
        elif kind == "owed":
            pending.append(value)
        elif kind == DONE_TAG:
            tags = [t for t in tags if t[:2] != value]
        elif kind == "done_move":
            moves = [m for m in moves if m[0] != value]
        elif kind == "answered":
            pending = [ref for ref in pending if ref != value]
            deletes = [d for d in deletes if d[0] != "delete " + value]
    return pending, moves, deletes, tags


def _drain(number, mover):
    pending, moves, deletes, tags = _unanswered(number)
    results = [_replay_ref(number, ref) for ref in pending]
    results += [_replay(number, operation, mover, issue) for operation, issue in moves]
    results += [_replay(number, operation, run_records.delete_branch, issue) for operation, issue in deletes]
    for name, sha, message in tags:
        if _replay_tag(name, sha, message):
            github.gh_comment_post(number, github.published("%stag %s %s" % (DONE, name, sha)))
        else:
            sys.stderr.write("owed-ops.sh: #%s tag %s %s not replayed: origin holds it elsewhere, refused it or "
                             "gave no answer, or a local tag of that name is on another commit\n" % (number, name, sha))
            results.append(False)
    failed = not all(results)
    if not failed:
        github.gh_issue_remove_label(number, LABEL)
        owed = True
        try:
            owed = any(_unanswered(number))
        finally:
            if owed:
                github.gh_issue_add_label(number, LABEL)
    return failed


def _held(issue, operation):
    held = False
    for comment in github.issue_comments(issue):
        line = (comment.get("body") or "").split("\n")[0]
        bot = (comment.get("user") or {}).get("login") == BOT
        if line == "veri-owed: %s" % operation and not bot and github.trusted_comment(comment):
            held = True
        elif line == DONE + operation and (bot or github.trusted_comment(comment)):
            held = False
    return held


def _label(issue):
    github.gh_label_ensure(LABEL)
    github.gh_issue_add_label(issue, LABEL)


def _owed_tags_file(start=None):
    return run_dir.main_file(run_dir.main_tree_from_files(start), "owed-tags")


def _tag_answered(issue, tag):
    kinds = [kind for kind, value in map(_classify, github.issue_comments(issue))
             if kind in (TAG, DONE_TAG) and value[:2] == tag]
    return kinds[-1:] == [DONE_TAG]


def kept_tags(start):
    """The names of the tags kept owed in the main working tree above <start> that no later `veri-owed-done:` comment on
    their issue answers."""
    try:
        with open(_owed_tags_file(start)) as handle:
            kept = [line.split() for line in handle]
    except FileNotFoundError:
        return []
    return [name for issue, name, sha in kept if not _tag_answered(issue, (name, sha))]


def _keep_owed_tag(issue, operation):
    kind, _, tag = operation.partition(" ")
    if kind == TAG:
        path = _owed_tags_file()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as handle:
            handle.write("%s %s\n" % (issue, tag))


def record(issue, operation, message=""):
    if not re.match(r"(tag \S+ \S+|delete (refs/veri/runs/\d+|refs/heads/\S+))$", operation):
        sys.stderr.write("owed-ops.sh: malformed operation: %s\n" % operation)
        return 2
    if not _held(issue, operation):
        _keep_owed_tag(issue, operation)
        with contextlib.suppress(github.NoAnswer):
            _label(issue)
        github.gh_comment_post(issue, github.published("veri-owed: %s\n%s" % (operation, message)))
    try:
        _label(issue)
    except github.NoAnswer:
        sys.stderr.write("owed-ops.sh: the operation on #%s is recorded, unlabelled: no answer from GitHub\n" % issue)
        return 2
    return 0


def _stale_sessions(sessions):
    if not sessions:
        return []
    raw = tunables.get("VERI_SESSION_RECORD_DAYS", unless_empty=True)
    days = entry.whole_number(raw, 0)
    if days is None:
        sys.stderr.write("owed-ops.sh: session refs kept: VERI_SESSION_RECORD_DAYS=%r is not a whole number\n" % raw)
        return []
    cutoff = time.time() - days * 86400
    if git.network("fetch", REMOTE, *[ref for _, ref in sessions]).returncode:
        sys.stderr.write("owed-ops.sh: fetching origin's session refs failed: no answer from origin\n")
        return None
    stale = []
    for sha, ref in sessions:
        said = git.git("log", "-1", "--format=%ct", sha, capture_output=True, text=True)
        if not said.returncode and said.stdout.strip().isdigit() and int(said.stdout) < cutoff:
            stale.append(ref)
    return stale


def _prunable_refs():
    listed = git.network("ls-remote", REMOTE)
    if listed.returncode:
        sys.stderr.write("owed-ops.sh: listing origin's refs failed: no answer from origin\n")
        return None
    listing = [line.split("\t", 1) for line in listed.stdout.splitlines()]
    refs = [ref for _, ref in listing if re.match(r"refs/veri/(runs|attempts)/", ref)]
    stale = _stale_sessions([(sha, ref) for sha, ref in listing if re.match(r"refs/(veri/|heads/veri-)sessions/", ref)])
    if stale is None:
        return None
    states, unread = {}, set()
    for number in {ref.split("/")[3] for ref in refs}:
        try:
            states[number] = github.gh_issue_view(number, "state").strip().lower() == "closed"
        except github.NoAnswer:
            unread.add(number)
            sys.stderr.write("owed-ops.sh: state of #%s unreadable: its refs are kept\n" % number)
    return [ref for ref in refs if states.get(ref.split("/")[3])] + stale, unread


def _prune():
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        sys.stderr.write("owed-ops.sh: prune refused in a cloud session: .github/workflows/owed-ops.yml deletes refs\n")
        return 2
    prunable = _prunable_refs()
    if prunable is None:
        return 2
    refs, unread = prunable
    if not refs:
        return 2 if unread else 3
    if git.network("push", REMOTE, "--delete", *refs).returncode:
        sys.stderr.write("owed-ops.sh: delete of %d refs failed: origin refused or gave no answer\n" % len(refs))
        return 2
    for ref in refs:
        sys.stdout.write("pruned %s\n" % ref)
    return 2 if unread else 0


def _record_command(argv):
    if not re.fullmatch(r"\d+", argv[1], re.ASCII):
        sys.stderr.write(USAGE)
        return 2
    words = {"tag": 3, "delete": 2}.get(argv[2], 1)
    operation, rest = " ".join(argv[2:2 + words]), argv[2 + words:]
    if rest:
        try:
            with open(rest[0]) as handle:
                message = handle.read()
        except OSError:
            sys.stderr.write(USAGE)
            return 2
        return record(int(argv[1]), operation, message)
    return record(int(argv[1]), operation)


def main(argv):
    if argv == ["prune"]:
        return _prune()
    if len(argv) >= 3 and argv[0] == "record":
        return _record_command(argv)
    if argv != ["drain"]:
        sys.stderr.write(USAGE)
        return 2
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        sys.stderr.write("owed-ops.sh: refused in a cloud session: its GitHub proxy would refuse every replay\n")
        return 2
    listed = json.loads(github.gh_issue_list("--label", LABEL, "--state", "all", "--json", "number,state"))
    failed = [
        _drain(issue["number"], run_records.move_closed if issue.get("state") == "CLOSED" else run_records.move)
        for issue in listed
    ]
    return 1 if any(failed) else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
