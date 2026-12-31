"""merge-lock.sh's verbs, run in-process. It reads ps itself rather than through pid_file:
queued_merge releases the lock from a release copy holding only RELEASE_FILES."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import fcntl
import glob
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from time import monotonic as _clock

import run_dir
import tunables

VERBS = ("take", "release", "holder", "gate")
PID_FLAG = "--pid"
FORCE_FLAG = "--force"
PR_FIELD = "pr="
RECORD_NAME = "holder"


def _caller_pid(args):
    pid = _value(args, PID_FLAG)
    return pid if pid is not None else str(os.getppid())


USAGE = ("usage: merge-lock.sh take --pid <pid> [--owner <token>] | release --pid <pid> [--owner <token>] "
         "| release --force | holder | gate [--keep] --pid <pid> [--owner <token>] -- <cmd>")


class _Usage(Exception):
    pass


def _usage_guarded(handler):
    def guarded(lock, record, args):
        try:
            return handler(lock, record, args)
        except _Usage:
            print(USAGE, file=sys.stderr)
            return 2
    return guarded


def _value(args, flag):
    if flag not in args:
        return None
    i = args.index(flag) + 1
    if i >= len(args) or args[i].startswith("--"):
        raise _Usage
    return args[i]


def _owner(args):
    return _value(args, "--owner")


def _lstart(pid, env=None):
    out = subprocess.run(["ps", "-o", "lstart=", "-p", pid], stdout=subprocess.PIPE, text=True, env=env).stdout
    return "_".join(out.split())


def _start_time(pid):
    """<pid>'s start time as ps prints it under LC_ALL=C TZ=UTC, so a record reads the same in any caller's locale
    and time zone."""
    return _lstart(pid, {**os.environ, "LC_ALL": "C", "TZ": "UTC"})


def _read(record):
    with open(record) as f:
        return f.read()


def _read_pid(record):
    text = _read(record)
    return text, int(text.split()[0])


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def _reused(text, pid):
    """Whether the record <text> names a pid that is dead, or alive under another start time. A record written before
    the start time was pinned holds the writer's local form; one that matches it as this caller reads it is live."""
    if not _alive(pid):
        return True
    recorded = text.split()[2:3]
    return recorded != [_start_time(str(pid))] and recorded != [_lstart(str(pid))]


def _gone(text, pid):
    """Whether the stale holder <pid> of the record <text> is observed gone: dead, or alive under a start time ps did
    read that is not the recorded one. A start time ps could not read is no observation, so nothing of that holder is
    removed on it."""
    if not _alive(pid):
        return True
    pinned = _start_time(str(pid))
    return bool(pinned) and text.split()[2:3] != [pinned]


def rebasing(worktree):
    """True when <worktree> holds a rebase stopped mid-way (git's rebase-merge or rebase-apply directory exists);
    None, also falsy, when git did not answer."""
    unanswered = False
    for name in ("rebase-merge", "rebase-apply"):
        found = subprocess.run(["git", "-C", worktree, "rev-parse", "--git-path", name], capture_output=True, text=True)
        where = found.stdout.strip()
        if not found.returncode and where and os.path.isdir(os.path.join(worktree, where)):
            return True
        unanswered = unanswered or bool(found.returncode)
    return None if unanswered else False


def _left_by(text, pr):
    """Whether the record <text> was written on this host by a take for <pr>."""
    fields = text.split()
    return fields[1:2] == [socket.gethostname()] and f"{PR_FIELD}{pr}" in fields


def _replace_unchanged(lock, record, text, staged_record):
    """Moves <staged_record> over <record> if it still reads <text>; no other take can do so in between."""
    try:
        guard = os.open(lock, os.O_RDONLY)
        try:
            fcntl.flock(guard, fcntl.LOCK_EX)
            if _read(record) != text:
                return False
            os.replace(staged_record, record)
            return True
        finally:
            os.close(guard)
    except FileNotFoundError:
        return False


def _owner_fields(fields):
    return [f for f in fields[3:4] if not f.startswith(PR_FIELD)]


def _needs_pid(args, force_ok):
    if PID_FLAG in args or (force_ok and FORCE_FLAG in args):
        return False
    print("merge-lock.sh: --pid <pid> is required", file=sys.stderr)
    return True


def _poll_wait():
    time.sleep(float(tunables.get("VERI_MERGE_LOCK_POLL")))


def _token_files(lock):
    git_dir = os.path.join(os.path.dirname(os.path.dirname(lock)), ".git")
    return glob.glob(os.path.join(git_dir, "veri-merge-*.token"))


def _remove_tokens_of(lock, owner):
    """Removes each veri-merge-*.token in the git common dir that holds <owner>."""
    for path in _token_files(lock):
        if _read(path).strip() == owner:
            os.remove(path)


def _stage_record(staged, pid, args):
    """Writes <pid>'s holder record into <staged> and returns the --pr it names, or None."""
    with open(os.path.join(staged, RECORD_NAME), "w") as f:
        owner = _owner(args)
        pr = _value(args, "--pr")
        f.write(f"{pid} {socket.gethostname()} {_start_time(pid)}" + (f" {owner}" if owner else "")
                + (f" {PR_FIELD}{pr}" if pr else "") + "\n")
    return pr


def _poll_unreadable_record(record, err, missing, wait):
    """Waits one poll on the holder <record> that <err> left unread and returns the new count of polls that found a
    lock without one, or None, with the refusal printed, when the take is over. <wait> is (started, limit)."""
    lock = os.path.dirname(record)
    started, limit = wait
    # release unlinks the record before the directory, so a take can read in that gap;
    # a directory that keeps no record past this many polls is not a release in progress.
    missing_record_grace = 5
    no_lock = not os.path.isdir(lock)
    if no_lock and _clock() - started >= limit:
        found = "a regular file" if os.path.isfile(lock) else "no lock directory it could take"
        print(f"merge-lock.sh: {lock} is {found} after VERI_MERGE_LOCK_WAIT={limit} seconds; not taken",
              file=sys.stderr)
        return None
    absent = isinstance(err, FileNotFoundError)
    missing += absent and not no_lock
    if no_lock or (absent and missing <= missing_record_grace):
        _poll_wait()
        return missing
    print(f"merge-lock.sh: missing, unreadable or malformed holder record {record}", file=sys.stderr)
    return None


def _take_stale_lock(record, text, staged_record, retry):
    """Answers the take that found <record>'s holder stale: 0 taken over, 2 refused with the refusal printed, or None
    when the record changed under it. <retry> is (worktree, pr)."""
    lock = os.path.dirname(record)
    holder = int(text.split()[0])
    worktree, pr = retry
    if _gone(text, holder):
        for dead_owner in text.split()[3:4]:
            _remove_tokens_of(lock, dead_owner)
        if (worktree and _left_by(text, pr) and (not _alive(holder) or text.split(" ")[2])
                and rebasing(worktree) is False):
            if not _replace_unchanged(lock, record, text, staged_record):
                return None
            print(f"merge-lock.sh: took over the lock left by {text.strip()}", file=sys.stderr)
            return 0
    print(f"stale lock: {text.strip()}; clear it with merge-lock.sh release --force", file=sys.stderr)
    return 2


def _claim(staged, lock):
    """Renames <staged> to <lock> when no lock stands there: 0 taken, 2 with the refusal printed when <staged> is gone,
    or None."""
    if not os.path.isdir(lock):
        try:
            os.rename(staged, lock)
            return 0
        except OSError:
            if not os.path.isdir(staged):
                print(f"merge-lock.sh: staged lock dir {staged} is gone", file=sys.stderr)
                return 2
    return None


def _wait_for_lock(record, claimant, retry, wait):
    """Polls until the take is over and returns its exit code. <claimant> is (staged, pid), <retry> is
    (worktree, pr) and <wait> is (started, limit)."""
    staged, pid = claimant
    started, limit = wait
    missing = 0
    while True:
        if not _alive(int(pid)):
            print(f"merge-lock.sh: pid {pid} is no longer alive", file=sys.stderr)
            return 2
        code = _claim(staged, os.path.dirname(record))
        if code is not None:
            return code
        try:
            text, holder = _read_pid(record)
        except (OSError, ValueError, IndexError) as err:
            missing = _poll_unreadable_record(record, err, missing, wait)
            if missing is None:
                return 2
            continue
        missing = 0
        if _reused(text, holder):
            code = _take_stale_lock(record, text, os.path.join(staged, RECORD_NAME), retry)
            if code is None:
                continue
            return code
        if _clock() - started >= limit:
            print(f"merge-lock.sh: lock still held by {text.strip()} after VERI_MERGE_LOCK_WAIT={limit} seconds; "
                  "not taken", file=sys.stderr)
            return 2
        _poll_wait()


@_usage_guarded
def _take(lock, record, args):
    if _needs_pid(args, False):
        return 2
    pid = _caller_pid(args)
    _owner(args)
    raw = tunables.get("VERI_MERGE_LOCK_WAIT")
    try:
        limit = tunables.tokens(raw)
    except ValueError:
        print(f"merge-lock.sh: VERI_MERGE_LOCK_WAIT is '{raw}': expected a non-negative whole number of seconds",
              file=sys.stderr)
        return 2
    started = _clock()
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    staged = tempfile.mkdtemp(prefix=".merge.lock.", dir=os.path.dirname(lock))
    try:
        pr = _stage_record(staged, pid, args)
        worktree = _value(args, "--worktree")
        return _wait_for_lock(record, (staged, pid), (worktree, pr), (started, limit))
    finally:
        shutil.rmtree(staged, ignore_errors=True)


@_usage_guarded
def _release(lock, record, args):
    if _needs_pid(args, True):
        return 2
    forced = FORCE_FLAG in args
    pid = _caller_pid([a for a in args if a != FORCE_FLAG])
    owner = _owner(args)
    if not os.path.isdir(lock):
        return 3
    if not forced:
        fields = _read(record).split()
        if fields[0] != pid:
            return 1
        if _owner_fields(fields) != ([owner] if owner else []):
            return 1
    if os.path.isfile(record):
        owner = (_read(record).split()[3:4] or [""])[0]
    shutil.rmtree(lock)
    _remove_tokens_of(lock, owner)
    return 0


def _holder(lock, record, args):
    if not os.path.isdir(lock):
        return 3
    text, pid = _read_pid(record)
    if _reused(text, pid):
        print("stale lock: " + text, end="")
        return 1
    print(text, end="")
    return 0


def _refused_holder(record, value, owner, program):
    """True, with the refusal printed, unless the holder record names the pid in <value> and <owner>."""
    try:
        text = _read(record)
    except OSError:
        text = ""
    fields = text.split()
    if fields[:1] == value and _owner_fields(fields) == ([owner] if owner else []):
        return False
    print(f"merge-lock.sh: gate refused: the lock is held by {text.strip() or 'an unreadable holder record'}, "
          f"not --pid {value[0]}" + (f" --owner {owner}" if owner else "") + f"; {program} not run",
          file=sys.stderr)
    return True


@_usage_guarded
def _gate(lock, record, args):
    head = args[:args.index("--")] if "--" in args else args
    value = head[head.index(PID_FLAG) + 1:][:1] if PID_FLAG in head else []
    if (not (value and value[0].isdigit() and int(value[0]) > 0) or "--" not in args
            or args.index("--") == len(args) - 1):
        print("usage: merge-lock.sh gate [--keep] --pid <pid> [--owner <token>] -- <cmd>", file=sys.stderr)
        return 2
    owner = _owner(head)
    command = args[args.index("--") + 1:]
    if not os.path.isdir(lock):
        print(f"merge-lock.sh: gate refused: no merge lock is held; {command[0]} not run", file=sys.stderr)
        return 2
    if _refused_holder(record, value, owner, command[0]):
        return 2
    code = subprocess.run(command).returncode
    if code in (0, 3):
        return code
    if "--keep" in args:
        print(f"merge-lock.sh: command exited {code}; lock kept, clear it with merge-lock.sh release --force",
              file=sys.stderr)
        return code
    _release(lock, record, head)
    return code


_HANDLERS = {"take": _take, "release": _release, "holder": _holder, "gate": _gate}


def main(argv):
    if not argv or argv[0] not in VERBS:
        print(USAGE, file=sys.stderr)
        return 2
    common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            stdout=subprocess.PIPE, text=True, check=True).stdout.strip()
    plain = os.path.basename(common) == ".git" and not os.path.isfile(
        os.path.join(run_dir.worktree_root_from_files(), ".git"))
    main_tree = os.path.dirname(common) if plain else run_dir.main_tree()
    lock = run_dir.main_file(main_tree, "merge.lock")
    return _HANDLERS[argv[0]](lock, os.path.join(lock, RECORD_NAME), argv[1:])


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
