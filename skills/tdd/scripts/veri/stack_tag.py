"""stack-tag.sh's logic, run in-process: cuts the tags of a landed slice, one per issue that changed behaviour (PRD
034.4c)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import re
import subprocess
import sys
from typing import NamedTuple

import author_trust
import entry
import git
import github
import owed_ops
import stack_fix
import stack_green
import version_tag

PREFIX = "stack-tag: "
USAGE = "usage: stack-tag.sh <slice-pr-url> [--message <n>=<text>]..."
TAGGED = ("feat", "fix")  # a commit type that changes behaviour: its issue owes a tag
UNTAGGED = ("docs", "test", "refactor", "chore", "plan")  # a commit type that changes no behaviour
_TYPE = re.compile(r"(\w+)(?:\([^()]*\))?!?:")


def arguments(argv):
    """(<slice-pr-url>, {issue number: message}) from <argv>; None when it is not one url followed by `--message
    <n>=<text>` pairs."""
    if not argv or argv[0].startswith("-") or len(argv) % 2 != 1:
        return None
    messages = {}
    for flag, value in zip(argv[1::2], argv[2::2], strict=True):
        pair = re.fullmatch(r"(\d+)=(.+)", value, re.S)
        if flag != "--message" or not pair:
            return None
        messages[pair[1]] = pair[2]
    return argv[0], messages


class _Unanswered(Exception):
    """A read got no answer; the message names the read."""


def _json(path, what):
    """GitHub's JSON answer on <path>; _Unanswered naming <what> when gh fails or the answer is not JSON."""
    run = github.gh_api(path, stderr=subprocess.PIPE)
    try:
        if run.returncode:
            raise ValueError(" ".join((run.stderr or "").split()))
        return json.loads(run.stdout)
    except ValueError as error:
        raise _Unanswered("%s got no answer: %s" % (what, error)) from None


class _NotMerged(Exception):
    """A pull request not merged into the default branch; the message says which it is."""


class UnknownType(Exception):
    """A commit of an issue whose type is neither TAGGED nor UNTAGGED; the message is its subject."""


def owing(subjects):
    """The issues <subjects> name (stack_green.named's rule), in the order of their last commit, that owe a tag: any of
    their commits has a type in TAGGED. UnknownType naming the first commit of an issue whose type is in neither
    TAGGED nor UNTAGGED, or that has none."""
    last, owes = {}, set()
    for at, subject in enumerate(subjects):
        kind = _TYPE.match(subject)
        if stack_green.named(subject) and not (kind and kind[1] in TAGGED + UNTAGGED):
            raise UnknownType(subject)
        for issue in stack_green.named(subject):
            last[issue] = at
            if kind and kind[1] in TAGGED:
                owes.add(issue)
    return [issue for issue in sorted(last, key=last.get) if issue in owes]


class _PullRequest(NamedTuple):
    """A pull request's url, its <owner>/<repo> and its number."""

    url: str
    repo: str
    number: str


def _pull_request(url):
    """The _PullRequest <url> names."""
    return _PullRequest(url, *url.removeprefix("https://github.com/").rsplit("/pull/", 1))


def _subjects(pr):
    """The subjects of <pr>'s commits, oldest first, every page read."""
    subjects, page = [], 1
    while True:
        listed = _json("repos/%s/pulls/%s/commits?per_page=100&page=%d" % (pr.repo, pr.number, page),
                       "reading the commits of pull request %s" % pr.number)
        if not listed:
            return subjects
        subjects += [commit["commit"]["message"].split("\n", 1)[0] for commit in listed]
        page += 1


def _merged_pull(pr, default):
    """(GitHub's record of <pr>, its commits' subjects); _NotMerged when it is not merged into <default>,
    _Unanswered when a read gets no answer."""
    pull = _json("repos/%s/pulls/%s" % (pr.repo, pr.number), "reading pull request " + pr.url)
    base = (pull.get("base") or {}).get("ref")
    if pull.get("merged") is not True or base != default:
        raise _NotMerged("%s is %s" % (
            pr.url, "not merged" if pull.get("merged") is not True else "merged into %s, not %s" % (base, default)))
    return pull, _subjects(pr)


def _titles(repo, issues, messages):
    """{issue: its <messages> text, else its title} for <issues>; _Unanswered when a title's read gets no answer."""
    return {issue: messages.get(issue) or _json("repos/%s/issues/%s" % (repo, issue), "reading issue #%s" % issue)
            ["title"] for issue in issues}


def _read_slice(pr, messages):
    """The _Slice of <pr>; None when no issue of it owes a tag. _NotMerged, _Unanswered or UnknownType as _merged_pull,
    _titles and owing raise them."""
    pull, subjects = _merged_pull(pr, git.default_branch(cwd="."))
    owed = owing(subjects)
    if not owed:
        return None
    return _Slice(pull["merge_commit_sha"], subjects, owed, _titles(pr.repo, owed, messages))


def main(argv):
    parsed = arguments(argv)
    if parsed is None:
        return entry.refuse(usage=USAGE)
    url, messages = parsed
    pr = _pull_request(url)
    try:
        slice_ = _read_slice(pr, messages)
    except (_NotMerged, _Unanswered) as refused:
        return entry.refuse("%s; nothing tagged" % refused, prefix=PREFIX)
    except UnknownType as unknown:
        return entry.refuse("the commit '%s' of %s has a type that is neither %s nor %s; nothing tagged"
                            % (unknown, pr.url, ", ".join(TAGGED), ", ".join(UNTAGGED)), prefix=PREFIX)
    if slice_ is None:
        print("%sno issue of %s owes a tag: none has a commit of type %s" % (PREFIX, pr.url, " or ".join(TAGGED)),
              file=sys.stderr)
        return 3
    code, _ = stack_fix.script("merge-lock.sh", "take", "--pid", str(os.getpid()))
    if code:
        return entry.refuse("merge-lock.sh take exits %d: nothing fetched or tagged" % code, prefix=PREFIX)
    try:
        return _tag(slice_, undrained_tags(pr.repo) + owed_ops.kept_tags("."))
    finally:
        stack_fix.script("merge-lock.sh", "release", "--pid", str(os.getpid()))


def undrained_tags(repo):
    """The names of the tags recorded owed on issues labelled veri-owed that no later `veri-owed-done:` comment
    answers."""
    names, page = [], 1
    while True:
        listed = _json("repos/%s/issues?labels=%s&state=all&per_page=100&page=%d" % (repo, owed_ops.LABEL, page),
                       "reading the issues labelled " + owed_ops.LABEL)
        if not listed:
            return names
        for issue in listed:
            pending = []
            for comment in github.issue_comments(issue["number"]):
                if not author_trust.trusted_comment(comment):
                    continue
                line = (comment.get("body") or "").split("\n")[0]
                tag = owed_ops.OWED_TAG.match(line)
                if tag:
                    pending.append((tag[1], tag[2]))
                elif line.startswith("veri-owed-done: tag "):
                    pending = [pair for pair in pending if "tag %s %s" % pair != line[len("veri-owed-done: "):]]
            names += [name for name, _ in pending]
        if len(listed) < 100:
            return names
        page += 1


class _Slice(NamedTuple):
    """A merged pull request: its merge commit, its commits' subjects, the issues owing a tag, {issue: tag message}."""

    merge: str
    subjects: list
    owed: list
    titles: dict


def _landed(slice_):
    """The `<sha> <subject>` lines, oldest first, of as many commits ending at <slice_>'s merge as it has subjects."""
    return git.out("log", "--format=%H %s", "-n", str(len(slice_.subjects)), slice_.merge, cwd=".").splitlines()[::-1]


def _untagged(landed, owed):
    """{issue: its last commit of the <landed> lines} for the <owed> issues, in order, whose commit carries no tag,
    each other one reported skipped."""
    commit = {}
    for line in landed:
        sha, subject = line.split(" ", 1)
        for issue in stack_green.named(subject):
            commit[issue] = sha
    untagged = {issue: commit[issue] for issue in owed if not git.out("tag", "--points-at", commit[issue], cwd=".")}
    for issue in [issue for issue in owed if issue not in untagged]:
        print("%s#%s skipped: its commit %s already carries a tag" % (PREFIX, issue, commit[issue]), file=sys.stderr)
    return untagged


def _tag(slice_, owed_names):
    """Under the merge lock: fetch tags, then cut and push one tag per owed issue of <slice_> that _untagged lists."""
    fetched = git.network("fetch", "--tags", "origin", cwd=".")
    if fetched.returncode:
        return entry.refuse("git fetch --tags origin failed (exit %d): %s; nothing tagged"
                            % (fetched.returncode, " ".join(fetched.stderr.split())), prefix=PREFIX)
    landed = _landed(slice_)
    if [line.split(" ", 1)[-1] for line in landed] != slice_.subjects:
        return entry.refuse("the %d commits ending at the merge commit %s are not the pull request's %d subjects in"
                            " order; nothing tagged" % (len(landed), slice_.merge, len(slice_.subjects)),
                            prefix=PREFIX)
    commit = _untagged(landed, slice_.owed)
    if not commit:
        print(PREFIX + "every owed tag is already there; nothing tagged", file=sys.stderr)
        return 3
    for issue in commit:
        code = _tag_issue(issue, commit[issue], slice_.titles[issue], owed_names)
        if code:
            return code
    return 0


def _tag_issue(issue, sha, message, owed_names):
    """Cut the next tag on <sha> for #<issue> and push it, or record it owed where a cloud session's push fails; 0, or
    the refusal's exit code."""
    name = version_tag.next_tag(sorted(git.out("tag", "--sort=-v:refname", cwd=".").split() + owed_names,
                                       reverse=True, key=version_tag.version_key))
    if name is None:
        return entry.refuse("the repository has no vN.M tag to bump from; #%s and after not tagged" % issue,
                            prefix=PREFIX)
    git.out("tag", "-a", name, "-m", message, sha, cwd=".")
    pushed = git.network("push", "origin", "refs/tags/" + name, cwd=".")
    if pushed.returncode and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        owed_ops.record(int(issue), "tag %s %s" % (name, sha), message)
        return 0
    if pushed.returncode:
        git.out("tag", "-d", name, cwd=".")
        return entry.refuse("the push of tag %s for #%s failed (exit %d): %s; that local tag deleted, the tags"
                            " pushed before it kept"
                            % (name, issue, pushed.returncode, " ".join(pushed.stderr.split())),
                            prefix=PREFIX)
    print("%s #%s %s" % (name, issue, sha))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
