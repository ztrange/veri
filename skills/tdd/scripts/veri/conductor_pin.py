"""The fetch, pin and snapshot stages: the skill commit a launch pins and the snapshot it launches from."""
# hazard: run-conductor's python3 may be one it refuses, so nothing here may need more than Python 3.9.
import contextlib
import fcntl
import os
import subprocess
import sys
import time

import conductor_common
import conductor_launch
import event
import pinned_scripts
import run_pins
import skill_pin
import tree_digest
import tunables
from git import symref_default
from issue_thread import run_worktree
from skill_pin import snapshot_change

HELD_REF_LOCK = ("cannot lock ref", "reference already exists")
SNAPSHOT_WAIT_SECONDS = 60
UNREACHABLE = "unreachable"
HEAD = "HEAD"


def fetch_stage(base, git_down, has_pin=False):
    """(head_rev, None) naming the revision of <base> a fresh pin takes, origin fetched first when it has one and git
    can reach it; (None, status) when the launch ends here; (None, None) when a run with a recorded or carried commit
    had its fetch fail on no ref lock."""
    if git_down or conductor_common.git(base, "remote", "get-url", "origin",
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        return HEAD, None
    status = fetch_origin(base)
    if status == UNREACHABLE:
        if has_pin:
            return None, None
        status = refuse_stale(base)
    if status is not None:
        return None, status
    head_rev = "refs/remotes/origin/HEAD"
    if verifies(base, head_rev):
        return head_rev, None
    answer = conductor_common.git(base, "ls-remote", "--symref", "origin", HEAD,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if answer.returncode != 0:
        return None, 2
    default = symref_default(answer.stdout)
    if not default:
        return None, refuse_unpinned(base, "origin names no default branch")
    head_rev = "refs/remotes/origin/" + default
    if not verifies(base, head_rev):
        return None, refuse_unpinned(base, "origin's default branch '%s' has no %s" % (default, head_rev))
    return head_rev, None


def fetch_origin(base):
    """None once origin is fetched into <base>, a held ref lock retried; UNREACHABLE when it failed on no ref lock;
    else the launch's exit status."""
    fetches = 0
    while True:
        fetch = conductor_common.git(base, "fetch", "-q", "origin",
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        fetches += 1
        if fetch.returncode == 0:
            return None
        sys.stderr.write(fetch.stderr.rstrip("\n") + "\n")
        held = any(wording in fetch.stderr for wording in HELD_REF_LOCK)
        if held and fetches < int(tunables.get("VERI_FETCH_RETRIES")):
            if subprocess.run(["sleep", tunables.get("VERI_FETCH_RETRY_SLEEP", unless_empty=True)]).returncode != 0:
                return 1
            continue
        if not held:
            return UNREACHABLE
        sys.stderr.write("run-conductor: another process holds the ref lock\n")
        return refuse_stale(base)


def refuse_stale(base):
    sys.stderr.write("run-conductor: fetch of origin failed in '%s'"
                     " — refusing to run a skill that may be stale\n" % base)
    return 2


def pin_stage(issue, snap):
    """Perform the effects skill_snapshot's table gives a pinned <snap>; None to go on, else the exit status."""
    run_state = os.path.join(event.toplevel(), ".tdd")
    os.makedirs(run_state, exist_ok=True)
    seed_path = os.path.join(run_state, ".gitignore")
    if not os.path.exists(seed_path):
        with open(seed_path, "w") as seed:
            seed.write(run_pins.gitignore_seed())
    if snap.kind == "refused":
        sys.stderr.write(snap.message)
        return snap.code
    if snap.kind == "kept":
        return None
    with open(conductor_common.record_path(issue), "w") as out:
        out.write(snap.commit + "\n")
    released = conductor_common.released_path(issue)
    if os.path.exists(released):
        os.remove(released)
    run_pins.write_skip_verify(event.toplevel(), issue, tunables.get("VERI_SKIP_VERIFY"))
    run_pins.write_baseline_full_tier(event.toplevel(), issue, tunables.get("VERI_BASELINE_FULL_TIER"))
    if snap.kind == "repin":
        if event.mark_at(run_place(issue), "skill-repin", ["commit=" + snap.commit]) != 0:
            return 2
    return None


def run_place(issue):
    """The RunPlace of <issue>'s events, its run worktree made first."""
    worktree = run_worktree(issue)
    os.makedirs(worktree, exist_ok=True)
    return event.RunPlace(worktree, event.context(tunables.with_values(VERI_ISSUE=issue)))


def snapshot_run_stage(issue, claim, pinned):
    """Launch, <pinned> exported, from a read-only snapshot of its commit; 2 when it changed during the run."""
    base, commit = pinned["VERI_SKILL_CLONE"], pinned["VERI_SKILL_COMMIT"]
    holding = hold_snapshot(run_worktree(issue))
    if holding is None:
        sys.stderr.write("run-conductor: waited %d seconds for an earlier launch of run %s to finish with its"
                         " snapshot '%s'\n"
                         % (SNAPSHOT_WAIT_SECONDS, issue, pinned_scripts.snapshot_path(run_worktree(issue))))
        return 2
    snapshot, held = holding
    try:
        status, extracted = fill_snapshot(base, commit, issue, snapshot)
        if status is not None:
            return status
        skill_pin.keep_pinned_scripts(snapshot, run_worktree(issue),
                                      conductor_common.is_registered_worktree(issue))
        pinned_scripts.open_to_leaf_user(tunables.venv_dir())
        code = conductor_launch.launch(snapshot, issue, commit, conductor_launch.Handover(claim, pinned))
        changed = snapshot_change(snapshot, issue, extracted)
        if changed is None:
            return code
        sys.stderr.write("run-conductor: the skill snapshot changed during the run\n")
        event.mark_at(run_place(issue), "snapshot-changed", ["path=" + changed])
        return 2
    finally:
        try:
            skill_pin.keep_pinned_scripts(snapshot, run_worktree(issue),
                                          conductor_common.is_registered_worktree(issue))
        finally:
            pinned_scripts.remove_tree(snapshot)
            os.close(held)


def fill_snapshot(base, commit, issue, snapshot):
    """(None, digest) once <commit> is extracted into <snapshot>, marked, read-only and its digest recorded;
    (status, None) when the launch ends here."""
    status = extract(base, commit, snapshot)
    if status != 0:
        return status if status <= 3 else 2, None
    pinned_scripts.write_snapshot_marker(snapshot, run_worktree(issue))
    pinned_scripts.make_read_only(snapshot)
    extracted = tree_digest.snapshot_digest(snapshot)
    run_pins.write_snapshot_digest(event.toplevel(), issue, tree_digest.digest_text(extracted))
    return None, extracted


def hold_snapshot(worktree):
    """(snapshot, held): <worktree>'s new snapshot directory, made once no launch holds the last one, and the
    descriptor whose flock holds it; None when another still holds it after SNAPSHOT_WAIT_SECONDS."""
    path = pinned_scripts.snapshot_path(worktree)
    deadline = time.monotonic() + SNAPSHOT_WAIT_SECONDS
    while True:
        with contextlib.suppress(FileExistsError):
            os.mkdir(path, 0o700)
        try:
            held = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except FileNotFoundError:
            continue
        if not lock_taken(held):
            os.close(held)
            if time.monotonic() >= deadline:
                return None
            time.sleep(1)
        elif still_at(held, path):
            return pinned_scripts.make_snapshot(worktree), held
        else:
            os.close(held)


def lock_taken(handle):
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def still_at(handle, path):
    try:
        return os.path.samestat(os.fstat(handle), os.lstat(path))
    except FileNotFoundError:
        return False


def extract(base, commit, snapshot):
    read_end, write_end = os.pipe()
    try:
        archive = subprocess.Popen(conductor_common.git_argv(base, "archive", commit, "."), stdout=write_end)
        tar = subprocess.Popen(["tar", "-x", "-C", snapshot], stdin=read_end)
    finally:
        os.close(read_end)
        os.close(write_end)
    tar_code, archive_code = tar.wait(), archive.wait()
    return tar_code or archive_code


def verifies(base, ref):
    return conductor_common.git(base, "rev-parse", "-q", "--verify", ref,
                                stdout=subprocess.DEVNULL).returncode == 0


def refuse_unpinned(base, why):
    sys.stderr.write("run-conductor: refs/remotes/origin/HEAD is not set in '%s' and %s — refusing to run unpinned\n"
                     % (base, why))
    return 2
