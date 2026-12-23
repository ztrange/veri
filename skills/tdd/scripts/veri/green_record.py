"""timed-test-run.sh's record of green runs: one JSON file per worktree, under the main working tree's
`.tdd/test-records/`, outside the worktree's tree, so it is never in the key, never committed.

    {"tree": <sha>, "records": {json [tier, command, lock]: {"exit": 0, "text": <printed text>}}}

The tree is `git write-tree` of a temporary index, copied from the worktree's own (left unchanged), staging every
tracked and every untracked, not-ignored file; the lock the sha256 of the main checkout's `requirements-dev.txt`, None
when it has none. A record holds the exit code and the printed text only, so it carries no rationale. No record a leaf
leaves is trusted: `supervise.sh` drops the file whenever a leaf not named `verify-*` exits (drop())."""
import hashlib
import json
import os
import shutil
import tempfile
from typing import NamedTuple

import git
import pinned_scripts
import run_dir

DIRECTORY = os.path.join(".tdd", "test-records")


def path(top):
    """The record file of the worktree `top`: `<main>/.tdd/test-records/<worktree directory name>.json`."""
    main = run_dir.main_tree_from_files(top)
    return os.path.join(main, DIRECTORY, os.path.basename(os.path.normpath(top)) + ".json")


def lock(top):
    """The sha256 of the main checkout's `requirements-dev.txt`, or None when it has none."""
    try:
        with open(os.path.join(run_dir.main_tree_from_files(top), "requirements-dev.txt"), "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except FileNotFoundError:
        return None


def _run_git(top, env, *args):
    answer = git.git(*args, cwd=top, env=env, capture_output=True, text=True)
    if answer.returncode != 0:
        raise OSError(f"git {args[0]} exited {answer.returncode}")
    return answer.stdout.strip()


def tree(top):
    """The worktree's tree, uncommitted and untracked, not-ignored files included, through a temporary copy of its
    index, so its own index is untouched; None when any git call fails."""
    try:
        with tempfile.TemporaryDirectory() as scratch:
            index = os.path.join(scratch, "index")
            own = os.path.join(top, _run_git(top, None, "rev-parse", "--git-path", "index"))
            if os.path.exists(own):
                shutil.copyfile(own, index)
            env = dict(os.environ, GIT_INDEX_FILE=index)
            _run_git(top, env, "add", "-A")
            return _run_git(top, env, "write-tree") or None
    except OSError:
        return None


def only_adds(top, before, after):
    """True when the tree `after` differs from `before`, and only by files added."""
    changes = _run_git(top, None, "diff", "--name-status", before, after).splitlines()
    return bool(changes) and all(change.startswith("A\t") for change in changes)


class RunKey(NamedTuple):
    tier: str
    command: tuple
    digest: str | None


def _key(key):
    return json.dumps([key.tier, list(key.command), key.digest])


def _read(file):
    """The file's {"tree", "records"}; {} when it is absent or not that shape (fail closed: nothing is reused)."""
    try:
        with open(file) as f:
            held = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(held, dict) or not isinstance(held.get("records"), dict):
        return {}
    return held


def find(top, key, sha):
    """The text recorded for this run key and tree, or None."""
    held = _read(path(top))
    record = held.get("records", {}).get(_key(key)) if held.get("tree") == sha else None
    if isinstance(record, dict) and record.get("exit") == 0 and isinstance(record.get("text"), str):
        return record["text"]
    return None


def held_green(top, command, digest):
    """True when some tier's record holds `command` green on the worktree's current tree and this lock hash; False on
    any doubt (no record, an unreadable one, no tree). The tree is computed only when a record names the command."""
    held = _read(path(top))
    tiers = set()
    for key in held.get("records", {}):
        try:
            tier, recorded, _ = json.loads(key)
        except (ValueError, TypeError):
            continue
        if isinstance(tier, str) and recorded == list(command):
            tiers.add(tier)
    if not tiers:
        return False
    sha = tree(top)
    return bool(sha) and any(find(top, RunKey(tier, command, digest), sha) is not None for tier in tiers)


def write(top, key, sha, text, before=None):
    """Records a green run begun on the tree `before` and ended on `sha`: keeps both trees' other tiers and commands,
    drops every other tree's records."""
    file = path(top)
    held = _read(file)
    records = held.get("records", {}) if held.get("tree") in (before, sha) else {}
    records[_key(key)] = {"exit": 0, "text": text}
    os.makedirs(os.path.dirname(file), exist_ok=True)
    partial = f"{file}.{os.getpid()}.tmp"
    with open(partial, "w") as f:
        json.dump({"tree": sha, "records": records}, f)
    if pinned_scripts.cloud_root():
        for made in (os.path.dirname(file), partial):
            os.chown(made, pinned_scripts.CLOUD_UID, pinned_scripts.CLOUD_UID)
    os.replace(partial, file)


def drop(top):
    """Deletes the worktree's record file; its path when one existed, else None."""
    file = path(top)
    try:
        os.remove(file)
    except FileNotFoundError:
        return None
    return file
