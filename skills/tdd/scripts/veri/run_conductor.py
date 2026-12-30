"""run-conductor.sh's entry, run in-process: its refusals, the pid claim and the choice of pin a launch takes."""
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
import run_records as run_records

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
from issue_thread import run_worktree
from skill_pin import FIRST, NEW_SKILL, PinTarget
from skill_pin import RESUME as RESUME
from skill_pin import adopt_carried_pin as adopt_carried_pin
from skill_pin import carried_pin as carried_pin
from skill_pin import pin_mode as pin_mode
from skill_pin import skill_snapshot as skill_snapshot

USAGE = "usage: run-conductor.sh <issue>"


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
    base = os.path.dirname(paths.scripts_of(__file__))
    judged = launch_mode(issue)
    if judged is None:
        return 2
    head_rev, snap, status = choose_snapshot(issue, base, judged)
    if status is not None:
        return status
    if snap.kind == "unpinned":
        sys.stderr.write("run-conductor: no skill commit resolvable from '%s' — running unpinned\n" % base)
        pinned_scripts.open_to_leaf_user(tunables.venv_dir())
        return conductor_launch.launch(base, issue, None,
                                       conductor_launch.Handover(claim, {"VERI_SKILL_UNPINNED": "1"}))
    status = conductor_pin.pin_stage(issue, snap)
    if status is not None:
        return status
    pinned = {"VERI_SKILL_COMMIT": snap.commit, "VERI_SKILL_CLONE": base, "VERI_SKILL_REF": head_rev}
    return conductor_pin.snapshot_run_stage(issue, claim, pinned)


def choose_snapshot(issue, base, judged):
    """(head_rev, snapshot, status) for launch_mode's <judged>; a status that is not None ends the launch with it."""
    here = paths.scripts_of(__file__)
    mode, carried = judged
    git_down = github_outage.git_operations_down(event.toplevel() or ".")
    updated = not git_down and (mode != RESUME or tunables.get(NEW_SKILL) != "0")
    if updated:
        update_veri(here)
    has_pin = bool(carried) or os.access(conductor_common.record_path(issue), os.R_OK)
    head_rev, status = conductor_pin.fetch_stage(base, git_down, has_pin)
    if status is not None:
        return None, None, status
    if head_rev is None:
        head_rev, git_down = conductor_pin.HEAD, True
    if carried:
        target = PinTarget(base, head_rev, conductor_common.record_path(issue), git_down)
        mode = adopt_carried_pin(issue, target, carried, conductor_launch.restore_carried_timeout)
        if mode == FIRST and not git_down and not updated:
            # A rejected carried pin leaves a fresh launch, which updates veri's clone first; that runs here instead.
            update_veri(here)
    snap = skill_snapshot(base, head_rev, conductor_common.record_path(issue), mode)
    if git_down:
        snap = keep_recorded_commit(issue, base, head_rev, snap)
    return head_rev, snap, None


def keep_recorded_commit(issue, base, head_rev, snap):
    """The recorded commit's snapshot, said in one line, when the clone holds it; <snap> otherwise."""
    held = skill_snapshot(base, head_rev, conductor_common.record_path(issue), RESUME)
    if held.kind != "kept":
        return snap
    sys.stderr.write("run-conductor: git cannot reach origin — keeping the recorded skill commit %s\n" % held.commit)
    return held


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
    if mode != RESUME and skip_verify_refusal():
        return None
    carried = None
    if mode == FIRST and not os.path.lexists(record):
        carried = carried_pin(issue)
    return (RESUME if carried else mode), carried


def skip_verify_refusal():
    """True, with its stderr line, when VERI_SKIP_VERIFY names a verifier that cannot be skipped."""
    for word in tunables.get("VERI_SKIP_VERIFY").split(","):
        if word and word not in ("refactor", "pin", "green", "red", "diff", "branch"):
            sys.stderr.write("run-conductor: VERI_SKIP_VERIFY names '%s', which cannot be skipped"
                             " (only refactor, pin, green, red, diff and branch can)\n" % word)
            return True
    return False


def update_veri(here):
    """Fast-forward veri's own clone (update-veri.sh) before a fresh pin; a script that cannot start is skipped."""
    try:
        subprocess.run([os.path.join(here, "update-veri.sh")])
    except OSError:
        pass


def free_gb(path):
    return shutil.disk_usage(path).free // 2 ** 30


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
