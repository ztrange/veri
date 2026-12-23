"""run-conductor.sh's launch of one conductor, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
# hazard: runs on the python3 it may refuse, so nothing here may need more than Python 3.9.
import contextlib
import os
import shutil
import subprocess
import sys
import tempfile

import entry
import paths
import pid_file as pids
import pinned_scripts
import run_pins
import run_records as run_records
import skill_pin
from skill_pin import Snapshot as Snapshot
from skill_pin import adopt_carried_pin as adopt_carried_pin
from skill_pin import carried_pin as carried_pin
from skill_pin import carried_record as carried_record
from skill_pin import pin_mode as pin_mode
from skill_pin import skill_snapshot as skill_snapshot
from skill_pin import snapshot_change as snapshot_change

# Only the entry-point run switches bytecode off; an importer keeps its own setting.
sys.dont_write_bytecode = sys.dont_write_bytecode or __name__ == "__main__"

import conductor_common
import conductor_launch
import conductor_pin
import event
import github_outage
import launch_floor
import run_end as run_end
import tunables
from conductor_relay import relay as relay
from git import symref_default
from issue_thread import last_resume as last_resume
from issue_thread import posted_at as posted_at
from issue_thread import run_worktree

USAGE = "usage: run-conductor.sh <issue>"
HELD_REF_LOCK = ("cannot lock ref", "reference already exists")


class Claim:
    """conductor.pid taken for this process on entry, with the directories made to hold it; on exit the file, then
    those directories deepest first, are removed only while the file still holds this claim's own bytes."""

    def __init__(self, path):
        self.path, self.made, self.held = path, [], None

    def __enter__(self):
        directory = os.path.dirname(os.path.abspath(self.path))
        while not os.path.isdir(directory):
            self.made.insert(0, directory)
            directory = os.path.dirname(directory)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.held = pids.record(self.path, os.getpid()).encode()
        return self

    def keep_directories(self):
        """The launch is under way: the run's directories outlive the claim, so its exit removes none of them."""
        self.made = []

    def hand_off(self):
        """The launched conductor recorded its own pid: the file is no longer this claim's to remove."""
        self.held = None

    def __exit__(self, *_):
        try:
            with open(self.path, "rb") as handle:
                mine = self.held is not None and handle.read() == self.held
        except FileNotFoundError:
            mine = False
        if mine:
            os.remove(self.path)
            for directory in reversed(self.made):
                with contextlib.suppress(OSError):
                    os.rmdir(directory)


def main(argv):
    tunables.pop("VERI_EVENT_STRICT")  # a run never checks its events (PRD 014 JR3): telemetry never bails it
    for name in ("REVISE_BUDGET", "VERI_REBASED_TIP_SUITE", "VERI_BRANCH_SUITE", "VERI_BASELINE_FULL_TIER",
                 "VERI_FULL_TIER_MAX_AGE_DAYS", "VERI_CI_FLAKE_RERUNS",
                 "VERI_TEST_QUALITY_FIXES", "VERI_BRANCH_REPAIRS",
                 "VERI_REPLAN_BUDGET", "VERI_REPLAN_STEP_BUDGET"):
        _, bad = tunables.resolve(name)
        if bad:
            sys.stderr.write("run-conductor: %s must be %s, got '%s'\n" % (name, bad[1], bad[0]))
            return 2
    if launch_floor.bash_refusal("run-conductor") or launch_floor.python_refusal("run-conductor"):
        return 2
    if not argv or entry.whole_number(argv[0]) is None:
        sys.stderr.write(USAGE + "\n")
        return 2
    live = pids.recorded_started(run_worktree(argv[0]))
    if live:
        sys.stderr.write("run-conductor: a conductor for issue %s is already live (pid %s)\n" % (argv[0], live))
        return 2
    with Claim(conductor_common.pid_file_path(argv[0])) as claim:
        return preflight_and_launch(argv, claim)


def preflight_and_launch(argv, claim=None):
    if disk_refusal():
        return 2
    issue = argv[0]
    here = paths.scripts_of(__file__)
    base = os.path.dirname(here)
    judged = launch_mode(issue)
    if judged is None:
        return 2
    mode, carried = judged
    git_down = github_outage.git_operations_down(event.toplevel() or ".")
    if mode != "resume" and not git_down:
        update_veri(here)
    head_rev, status = conductor_pin.fetch_stage(base, git_down)
    if status is not None:
        return status
    if carried:
        mode = adopt_carried_pin(issue, base, head_rev, carried, conductor_common.record_path(issue),
                                   conductor_launch.restore_carried_timeout)
        if mode == "first" and not git_down:
            # A rejected carried pin leaves a fresh launch, which updates veri's clone first; that runs here instead.
            update_veri(here)
    snap = skill_snapshot(base, head_rev, conductor_common.record_path(issue), mode, git=conductor_common.git)
    if snap.kind == "unpinned":
        sys.stderr.write("run-conductor: no skill commit resolvable from '%s' — running unpinned\n" % base)
        pinned_scripts.open_to_leaf_user(tunables.venv_dir())
        return conductor_launch.launch(base, issue, None, claim=claim, VERI_SKILL_UNPINNED="1")
    status = conductor_pin.pin_stage(issue, snap)
    if status is not None:
        return status
    pinned = {"VERI_SKILL_COMMIT": snap.commit, "VERI_SKILL_CLONE": base, "VERI_SKILL_REF": head_rev}
    return conductor_pin.snapshot_run_stage(issue, claim, pinned)


def disk_refusal():
    """True, with its stderr line, when VERI_MIN_FREE_GB is bad or a directory the run writes to is below it."""
    raw_minimum = tunables.get("VERI_MIN_FREE_GB")
    minimum = entry.whole_number(raw_minimum, 0)
    if minimum is None:
        sys.stderr.write("run-conductor: VERI_MIN_FREE_GB must be a whole number >= 0, got '%s'\n" % raw_minimum)
        return True
    for directory in (tempfile.gettempdir(), conductor_launch.pinned_tmpdir(), os.getcwd()):
        free = free_gb(directory)
        if free < minimum:
            sys.stderr.write("run-conductor: '%s' has %d GB free, below VERI_MIN_FREE_GB=%d\n"
                             % (directory, free, minimum))
            return True
    return False


def launch_mode(issue):
    """(mode, carried): the launch's pin_mode, "resume" with the carried commit when a run without a record has one on
    origin; None when a launch that would pin anew names a verifier that cannot be skipped."""
    record = conductor_common.record_path(issue)
    mode = pin_mode(record, conductor_common.released_path(issue))
    if mode != "resume" and skip_verify_refusal():
        return None
    carried = None
    if mode == "first" and not os.path.lexists(record):
        carried = carried_pin(issue)
    return ("resume" if carried else mode), carried


def skip_verify_refusal():
    """True, with its stderr line, when VERI_SKIP_VERIFY names a verifier that cannot be skipped."""
    for word in tunables.get("VERI_SKIP_VERIFY").split(","):
        if word and word not in ("refactor", "pin", "green", "red", "diff", "branch"):
            sys.stderr.write("run-conductor: VERI_SKIP_VERIFY names '%s', which cannot be skipped"
                             " (only refactor, pin, green, red, diff and branch can)\n" % word)
            return True
    return False


def fetch_stage(base, git_down):
    """(head_rev, None) naming the revision of <base> a fresh pin takes, origin fetched first when it has one and git
    can reach it; (None, status) when the launch ends here."""
    if git_down or conductor_common.git(base, "remote", "get-url", "origin",
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        return "HEAD", None
    status = fetch_origin(base)
    if status is not None:
        return None, status
    head_rev = "refs/remotes/origin/HEAD"
    if verifies(base, head_rev):
        return head_rev, None
    answer = conductor_common.git(base, "ls-remote", "--symref", "origin", "HEAD",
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
    """None once origin is fetched into <base>, a held ref lock retried; else the launch's exit status."""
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
        if held:
            sys.stderr.write("run-conductor: another process holds the ref lock\n")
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
        worktree = run_worktree(issue)
        os.makedirs(worktree, exist_ok=True)
        if event.mark_at(event.RunPlace(worktree, event.context(tunables.with_values(VERI_ISSUE=issue))),
                      "skill-repin", ["commit=" + snap.commit]) != 0:
            return 2
    return None


def snapshot_run_stage(issue, claim, pinned):
    """Launch, <pinned> exported, from a read-only snapshot of its commit, removed afterwards; 2 when the snapshot
    changed during the run."""
    base, commit = pinned["VERI_SKILL_CLONE"], pinned["VERI_SKILL_COMMIT"]
    snapshot = pinned_scripts.make_snapshot(run_worktree(issue))
    try:
        status = extract(base, commit, snapshot)
        if status != 0:
            return status if status <= 3 else 2
        pinned_scripts.write_snapshot_marker(snapshot, run_worktree(issue))
        pinned_scripts.make_read_only(snapshot)
        extracted = pinned_scripts.snapshot_digest(snapshot)
        run_pins.write_snapshot_digest(event.toplevel(), issue, pinned_scripts.digest_text(extracted))
        skill_pin.keep_pinned_scripts(snapshot, run_worktree(issue),
                                      conductor_common.is_registered_worktree(issue))
        pinned_scripts.open_to_leaf_user(tunables.venv_dir())
        code = conductor_launch.launch(snapshot, issue, commit, claim=claim, **pinned)
        changed = snapshot_change(snapshot, issue, extracted)
        if changed is None:
            return code
        sys.stderr.write("run-conductor: the skill snapshot changed during the run\n")
        worktree = run_worktree(issue)
        os.makedirs(worktree, exist_ok=True)
        event.mark_at(event.RunPlace(worktree, event.context(tunables.with_values(VERI_ISSUE=issue))),
                   "snapshot-changed", ["path=" + changed])
        return 2
    finally:
        try:
            skill_pin.keep_pinned_scripts(snapshot, run_worktree(issue),
                                          conductor_common.is_registered_worktree(issue))
        finally:
            pinned_scripts.remove_tree(snapshot)


def update_veri(here):
    """Fast-forward veri's own clone (update-veri.sh) before a fresh pin; a script that cannot start is skipped."""
    try:
        subprocess.run([os.path.join(here, "update-veri.sh")])
    except OSError:
        pass


def free_gb(path):
    return shutil.disk_usage(path).free // 2 ** 30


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


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
