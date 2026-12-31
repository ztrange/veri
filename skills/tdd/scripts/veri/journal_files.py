"""Where the run journals live, how they are read, and the append that writes one with its identity file."""
import glob
import json
import os
import sys
import tempfile

import run_dir
import tunables
from event_fields import read_bytes

DOT_GIT = ".git"
HOME_SETTING = "VERI_HOME"


def common_dir(clone):
    """The git directory holding the config of the checkout at `clone`: `.git`, or the one a `.git` file names,
    followed through its `commondir` when it has one."""
    git = os.path.join(clone, DOT_GIT)
    if os.path.isdir(git):
        return git
    with open(git, "rb") as handle:
        admin = os.path.join(clone, handle.read().decode().partition("gitdir:")[2].strip())
    commondir = os.path.join(admin, "commondir")
    if not os.path.exists(commondir):
        return admin
    with open(commondir, "rb") as handle:
        return os.path.normpath(os.path.join(admin, handle.read().decode().strip()))


def origin_slug(clone):
    """(owner, repo) of the clone's origin remote, read from its git config; None when it names none."""
    try:
        with open(os.path.join(common_dir(run_dir.worktree_root_from_files(clone)), "config"), "rb") as handle:
            config = handle.read().decode()
    except OSError:
        return None
    url = ""
    section = ""
    for text in config.splitlines():
        text = text.strip()
        if text.startswith("["):
            section = text
        elif section == '[remote "origin"]' and text.startswith("url") and "=" in text:
            url = text.partition("=")[2].strip()
            break
    url = url.replace(":", "/")
    owner, repo = url.removesuffix(".git").split("/")[-2:] if url.count("/") >= 2 else ("", "")
    return (owner, repo) if owner and repo else None


def veri_home():
    """veri's shared home, `$VERI_HOME` (`~/.veri` when unset or empty); the one place that resolves it."""
    return tunables.read(HOME_SETTING) or os.path.expanduser("~/.veri")


def journal_path(clone, issue):
    slug = origin_slug(clone)
    if not (slug and issue):
        return None
    return os.path.join(veri_home(), "runs", "-".join(slug), issue + ".jsonl")


def journals(who="status.sh"):
    """(path, events) of every shared journal beside the main tree's (journal_path's directory), sorted by path; a
    torn line is skipped and said on stderr as `<who>: skipped torn line <path>:<n>`."""
    sample = journal_path(run_dir.main_tree(missing=""), "0")
    for path in sorted(glob.glob(os.path.join(os.path.dirname(sample), "*.jsonl"))) if sample else []:
        events = []
        with open(path) as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    events.append(json.loads(line))
                except ValueError:
                    print(f"{who}: skipped torn line {path}:{n}", file=sys.stderr)
        yield path, events


def run_name(path):
    """The run a shared journal's path names, `#<n>`."""
    return "#" + os.path.basename(path)[:-len(".jsonl")]


def append_once(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)
    try:
        written = os.write(fd, data)
    finally:
        os.close(fd)
    if written != len(data):
        sys.stderr.write("event: short write to journal " + str(path) + "\n")
        sys.exit(2)


def write_whole(target, text):
    """Write `text` to `target` by renaming a temporary file beside it; the temporary file is removed when anything
    fails, and the error raised."""
    descriptor, temporary = tempfile.mkstemp(dir=os.path.dirname(target), prefix="." + os.path.basename(target) + ".")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(temporary, target)
    except BaseException:
        os.remove(temporary)
        raise


def write_identity(top, directory):
    """Leave `identity.json` in the journal directory, written whole by renaming a temporary file; no clone is added
    where git's files name no main working tree."""
    target = os.path.join(directory, "identity.json")
    try:
        main = run_dir.main_tree_from_files(top)
        clone = main if os.path.isdir(os.path.join(top, DOT_GIT)) else os.path.realpath(main)
    except FileNotFoundError:
        clone = None
    repo = "/".join(origin_slug(top))
    clones = []
    try:
        found = json.loads(read_bytes(target).decode())
        if found["repo"] != repo:
            sys.stderr.write("event: %s names repo %s, not %s\n" % (target, found["repo"], repo))
            return
        clones = found["clones"]
        if not isinstance(clones, list):
            clones = []
    except (ValueError, KeyError, TypeError):
        clones = []
    if clone and clone not in clones:
        clones.append(clone)
    held = {"repo": repo, "clones": clones}
    try:
        write_whole(target, json.dumps(held))
    except OSError:
        pass


def write_journal(top, context, text):
    """Append `text` to the issue's journal; the journal's path when it was written, else None."""
    journal = journal_path(top, os.fsdecode(context.get(b"issue", b"")))
    if journal:
        try:
            os.makedirs(os.path.dirname(journal), exist_ok=True)
            append_once(journal, text)
            write_identity(top, os.path.dirname(journal))
            return journal
        except OSError:
            sys.stderr.write("event: cannot write journal " + journal + "\n")
    return None
