"""ready-check.sh's tier runs, each in a detached worktree of the default branch's tip."""
import contextlib
import os
import shutil
import subprocess

import git
import paths
import pid_file as pid_file_module


def default_tip():
    name = git.default_branch(remote=False)
    return "refs/remotes/origin/" + name if name else "main"


def script(name):
    return os.path.join(paths.resolved_scripts_of(__file__), name)


def resolved_tier(tier):
    """detect-test-command.sh --tier <tier>'s (exit code, command)."""
    found = subprocess.run([script("detect-test-command.sh"), "--tier", tier], capture_output=True, text=True)
    return found.returncode, found.stdout.strip()


def tip_commit():
    """(the default branch's tip commit, None), or (None, why it does not resolve)."""
    ref = default_tip()
    found = git.git("rev-parse", "--verify", "--quiet", ref + "^{commit}", capture_output=True, text=True)
    sha = found.stdout.strip()
    if found.returncode != 0 or not sha:
        return None, f"the default branch's tip, {ref}, does not resolve to a commit"
    return sha, None


def record_path(wt, tier):
    """The record a tier run leaves in its worktree: its start time, the tip commit and the command, a line each."""
    return os.path.join(wt, ".tdd", f"ready-{tier}.record")


def read_record(wt, tier):
    """(start time, tip, command) from <wt>'s record, or None when there is none to read."""
    try:
        with open(record_path(wt, tier)) as record:
            began, tip, command = record.read().split("\n", 2)
        return float(began), tip, command.rstrip("\n")
    except (OSError, ValueError):
        return None


def listed(wt):
    """Whether `git worktree list` names <wt> as one of the repository's worktrees."""
    answer = git.git("worktree", "list", "--porcelain", capture_output=True, text=True).stdout
    paths = {os.path.realpath(line[len("worktree "):]) for line in answer.splitlines() if line.startswith("worktree ")}
    return os.path.realpath(wt) in paths


def run_state(wt, tier):
    """What is known of ready-<tier>'s detached run in <wt>: "ended" (it recorded an exit), "dead" (no exit, and its
    recorded pid answers no more, or now names a process started at another time), "running", or "unknown" (no
    exit and no readable pid file: it may be running). Only "ended" and "dead" let its worktree be removed."""
    base = os.path.join(wt, ".tdd", f"ready-{tier}")
    if os.path.exists(base + ".exit"):
        return "ended"
    try:
        with open(base + ".pid") as pid_file:
            lines = pid_file.read().split("\n")
        pid = int(lines[0])
    except (OSError, ValueError):
        return "unknown"
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return "dead"
    except PermissionError:
        pass
    except OSError:
        return "unknown"
    started = lines[1].strip() if len(lines) > 1 else ""
    if not started:
        return "running"
    if pid_file_module.ps_field("lstart", pid) is False:
        return "unknown"
    return "running" if pid_file_module.same_start(started, pid) else "dead"


def removable(wt, tier):
    """Whether <wt> may be removed: no suite of ready-<tier> is, or may be, still running in it."""
    return run_state(wt, tier) in ("ended", "dead")


def placed(tier, wt, tip, command):
    """How <wt> holds ready-<tier>'s run of <command> at <tip>: "reuse" when git lists it and its record names this
    tip and command; "fresh" when nothing is there, or only a stale tier worktree of ours whose run is over, removed
    first; else why it cannot hold the run."""
    if not os.path.lexists(wt):
        return "fresh"
    ours = listed(wt) and read_record(wt, tier)
    if ours and ours[1:] == (tip, command):
        return "reuse"
    if ours and not removable(wt, tier):
        return ("no answer was obtained: an earlier run for another tip or command still runs, or may, in "
                f"{wt}; wait for it to end")
    if ours and git.git("worktree", "remove", "--force", wt, capture_output=True, text=True).returncode == 0:
        return "fresh"
    return f"no answer was obtained: {wt} is in the way and is not a tier worktree this check made; move it aside"


NOT_STARTED = object()  # TierRuns.row's answer when the call's deadline passed before the tier could start


def lost_run(wt, tier):
    """Why an earlier call's run of ready-<tier> in <wt> can yield no result, or None when it can be waited on."""
    known = run_state(wt, tier)
    if known == "unknown":
        return (f"no answer was obtained: a run started in {wt} left no pid file and no exit, "
                "so it may still run; wait for it to end")
    if known == "dead":
        return f"no answer was obtained: the run in {wt} ended without recording an exit"
    return None


def added_worktree(wt, tip):
    """Add <wt>, detached at <tip>; why it could not be added, else None."""
    added = git.git("worktree", "add", "--detach", wt, tip, capture_output=True, text=True)
    if added.returncode == 0:
        return None
    said = [line.strip() for line in (added.stderr or "").splitlines() if line.strip()]
    return "no answer was obtained: " + (said[-1] if said else f"git worktree add exited {added.returncode}")


class TierRuns:
    def __init__(self, clock, deadline):
        self.clock, self.deadline, self.state = clock, deadline, {}

    def row(self, tier, command, wt):
        """Run <command> once in <wt>, a detached worktree of the default branch's tip, through detach-command.sh; a run
        an earlier call started there for this tip and command is waited on, not started again. None while it is still
        running at wait's bound. self.state[wt] says how far this call got: added, started, or done."""
        row = f"{tier} tier run"
        tip, why = tip_commit()
        if tip is None:
            return row, f"no answer was obtained: {why}"
        how = placed(tier, wt, tip, command)
        if how not in ("reuse", "fresh"):
            return row, how
        if how == "reuse":
            self.state[wt] = "started"
            why = lost_run(wt, tier)
        elif self.deadline - self.clock.monotonic() <= 0:
            return NOT_STARTED
        else:
            why = self.start_run(tier, command, wt, tip)
        if why:
            return row, why
        self.state[wt] = "started"
        bound = str(max(0, int(self.deadline - self.clock.monotonic())))
        waited = subprocess.run([script("detach-command.sh"), "wait", "ready-" + tier, bound], cwd=wt,
                                capture_output=True, text=True)
        if waited.returncode == 3:
            return None
        self.state[wt] = "done"
        return self.finished_row(tier, wt, waited)

    def start_run(self, tier, command, wt, tip):
        """Add <wt> at <tip>, write its record and start ready-<tier>'s detached run of <command> there; why <wt> could
        not be added, else None."""
        why = added_worktree(wt, tip)
        if why is None:
            self.state[wt] = "added"
            os.makedirs(os.path.join(wt, ".tdd"), exist_ok=True)
            with open(record_path(wt, tier), "w") as record:
                record.write(f"{self.clock.time()!r}\n{tip}\n{command}\n")
            subprocess.run([script("detach-command.sh"), "start", "ready-" + tier, "sh", "-c", command], cwd=wt,
                           capture_output=True, text=True)
        return why

    def finished_row(self, tier, wt, waited):
        """The row of ready-<tier>'s run in <wt>, which <waited> (detach-command.sh wait's answer) says has ended; a red
        run's whole output is kept beside <wt>, and a green run removes one kept before."""
        name = "ready-" + tier
        exit_file, output = (os.path.join(wt, ".tdd", name + suffix) for suffix in (".exit", ".out"))
        ended = os.path.getmtime(exit_file) if os.path.exists(exit_file) else self.clock.time()
        row = f"{tier} tier run ({int(ended - read_record(wt, tier)[0])}s)"
        kept = os.path.join(os.path.dirname(wt), name + ".out")
        if waited.returncode == 0:
            with contextlib.suppress(FileNotFoundError):
                os.remove(kept)
            return row, None
        said = []
        if os.path.exists(output):
            shutil.copyfile(output, kept)
            with open(output, errors="replace") as out:
                said = [line.strip() for line in out if line.strip()]
        if waited.returncode == 2:
            return row, f"no answer was obtained (exit 2 from detach-command.sh wait {name})"
        return row, f"exit {waited.stdout.strip()}: {said[-1] if said else '(no output)'}"

    def rows(self, root):
        """(a row per tier RD2 resolves, None) — or, while a tier is still running at wait's bound, (the rows so far,
        the name it runs under). The tier worktrees this call added or used, and a .tdd/ made for those, are removed on
        every way out but that one, which leaves every tier's worktree in place for the call that waits again — save one
        whose detached run was started and not yet waited out, which an exception leaves in place, record and all."""
        rows, waiting, not_started = [], None, []
        tdd = os.path.join(root, ".tdd")
        made_tdd = not os.path.exists(tdd)
        try:
            for tier in ("fast", "all"):
                code, command = resolved_tier(tier)
                if code == 0:
                    row = self.row(tier, command, os.path.join(tdd, "ready-" + tier))
                    if row is NOT_STARTED:
                        not_started.append("ready-" + tier)
                        continue
                    if row is None:
                        waiting = "ready-" + tier
                        break
                    rows.append(row)
            if not_started and waiting is None:
                waiting = f"{not_started[0]} (not started, the call's deadline passed: {', '.join(not_started)})"
        finally:
            if waiting is None:
                for wt in [wt for wt in self.state if removable(wt, os.path.basename(wt)[len("ready-"):])]:
                    git.git("worktree", "remove", "--force", wt, capture_output=True, text=True)
                if made_tdd:
                    with contextlib.suppress(OSError):
                        os.rmdir(tdd)
        return rows, waiting
