"""Which skill snapshot a run executes: the pin mode a launch resumes in, and the snapshot git and the record decide."""
import collections
import os
import re
import subprocess
import sys

import conductor_common
import event
import github_outage
import pinned_scripts
import run_dir
import run_pins
import run_records
import tree_digest
import tunables

Snapshot = collections.namedtuple("Snapshot", "kind commit why message code")
PinTarget = collections.namedtuple("PinTarget", "base head_rev record git_down")
NEW_SKILL = "VERI_NEW_SKILL"
FIRST = "first"
RESUME = "resume"


def pin_mode(record, released):
    """Whether a launch resumes its pinned skill or takes the current one, from the run's files and env.

    | record readable | VERI_NEW_SKILL   | released marker | mode       |
    |-----------------|------------------|-----------------|------------|
    | no              | any              | any             | "first"    |
    | yes             | "1"              | any             | "env"      |
    | yes             | "0"              | any             | "resume"   |
    | yes             | neither "1", "0" | exists          | "released" |
    | yes             | neither "1", "0" | absent          | "env"      |
    """
    if not os.access(record, os.R_OK):
        return FIRST
    if tunables.get(NEW_SKILL) == "0":
        return RESUME
    return "released" if tunables.get(NEW_SKILL) != "1" and os.path.exists(released) else "env"


def skill_snapshot(base, head_rev, record, mode):
    """Which skill snapshot this run executes, decided from `mode` (see pin_mode) and git; no side effect.

    Answers Snapshot(kind, commit, why, message, code), after `git rev-parse head_rev` in `base`:

    | rev-parse | mode             | recorded commit        | kind       | commit        | why      | effects the     |
    |           |                  | in `base`              |            |               |          | caller performs |
    |-----------|------------------|------------------------|------------|---------------|----------|-----------------|
    | fails     | any              | not looked up          | "unpinned" | None          | ""       | message, launch |
    |           |                  |                        |            |               |          | unpinned        |
    | ok        | "resume"         | resolves (cat-file -e) | "kept"     | the recorded  | ""       | seed            |
    |           |                  |                        |            |               |          | .tdd/.gitignore |
    | ok        | "resume"         | does not resolve       | "refused"  | None          | ""       | seed; message   |
    |           |                  |                        |            |               |          | on stderr,      |
    |           |                  |                        |            |               |          | code 2          |
    | ok        | "first"          | not looked up          | "first"    | resolved head | "first"  | seed, write     |
    |           |                  |                        |            |               |          | pin, consume    |
    |           |                  |                        |            |               |          | marker, other   |
    |           |                  |                        |            |               |          | pins            |
    | ok        | "env"/"released" | not looked up          | "repin"    | resolved head | the mode | as "first",     |
    |           |                  |                        |            |               |          | then the        |
    |           |                  |                        |            |               |          | skill-repin     |
    |           |                  |                        |            |               |          | event           |

    An unreadable recorded file reads as "" (which does not resolve). `message` is the exact stderr text.
    """
    resolved = conductor_common.git(base, "rev-parse", head_rev,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if resolved.returncode != 0:
        return Snapshot("unpinned", None, "", "", 0)
    commit = resolved.stdout.strip()
    if mode != RESUME:
        return Snapshot(FIRST if mode == FIRST else "repin", commit, mode, "", 0)
    try:
        with open(record) as recorded_file:
            recorded = recorded_file.read().rstrip("\n")
    except OSError:
        recorded = ""
    if conductor_common.git(base, "cat-file", "-e", recorded + "^{commit}",
                            stderr=subprocess.DEVNULL).returncode != 0:
        return Snapshot("refused", None, "",
                        "run-conductor: recorded skill commit '%s' is not in '%s' — refusing to re-pin; "
                        "%s=0 keeps the recorded commit, a launch without it takes the newest skill\n"
                        % (recorded, base, NEW_SKILL), 2)
    return Snapshot("kept", recorded, "", "", 0)


def carried_pin(issue):
    """The skill commit origin's refs/veri/runs/<issue> carries, when it carries a commit name; None otherwise."""
    carried = (carried_record(issue, "issue-%s-skill-commit" % issue) or "").strip()
    return carried if re.fullmatch(r"[0-9a-f]{7,40}", carried) else None


def carried_record(issue, name):
    """run_records.read from the main tree, the local ref read unfetched while git cannot reach origin."""
    root = event.toplevel() or "."
    return run_records.read(issue, name, root, fetch=not github_outage.git_operations_down(root))


def adopt_carried_pin(issue, target, carried, restore_timeout):
    """The launch's mode once the <carried> pin is judged. An ancestor of target.head_rev (the skill clone's origin
    default) in target.base has its carried timeout restored (through <restore_timeout>), then is "env", or with
    VERI_NEW_SKILL=0 or target.git_down "resume" with target.record written; else "first", with one stderr line
    naming it. refs/veri/* lies outside the default branch's protection, so a pin anyone pushed there is honoured
    only when reviewed code already holds it."""
    base, head_rev, record, git_down = target
    if conductor_common.git(base, "merge-base", "--is-ancestor", carried, head_rev,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        sys.stderr.write("run-conductor: the carried skill pin %s is not an ancestor of %s in '%s' — ignored,"
                         " pinning fresh\n" % (carried, head_rev, base))
        return FIRST
    # The timeout travels with the pin it was settled under:
    # a rejected carry is a fresh launch in every respect.
    restore_timeout(issue)
    if tunables.get(NEW_SKILL) != "0" and not git_down:
        return "env"
    os.makedirs(os.path.dirname(record), exist_ok=True)
    with open(record, "w") as out:
        out.write(carried + "\n")
    return RESUME


def snapshot_change(snapshot, issue, extracted):
    """What changed since extraction, against the digest <extracted> held in memory since then (never re-read from
    disk, where a leaf can write): the first entry of <snapshot> that differs, relative to it, `.` when the snapshot
    cannot be read (fail closed); else the digest file's path when that file no longer holds <extracted> (a leaf
    tampered with what supervise.sh trusts); None when nothing changed."""
    try:
        changed = tree_digest.first_change(extracted, snapshot)
    except OSError:
        changed = snapshot
    if changed is not None:
        return os.path.relpath(changed, snapshot)
    try:
        recorded = run_pins.snapshot_digest(issue, event.toplevel())
    except (OSError, ValueError):
        recorded = None
    if recorded != tree_digest.digest_text(extracted):
        return os.path.abspath(run_dir.issue_file(event.toplevel(), issue, run_pins.SNAPSHOT_DIGEST))
    return None


def keep_pinned_scripts(snapshot, worktree, registered):
    kept = run_dir.run_file(worktree, "pinned-scripts")
    if registered and os.path.isdir(os.path.join(snapshot, "scripts")):
        if os.path.lexists(kept):
            pinned_scripts.remove_tree(kept)
        pinned_scripts.copy_writable(os.path.join(snapshot, "scripts"), kept)
        with open(os.path.join(kept, ".gitignore"), "w") as ignore:
            ignore.write("*\n")
        with open(os.path.join(kept, ".snapshot-dir"), "w") as where:
            where.write(snapshot)
