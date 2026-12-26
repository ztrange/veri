"""watch-runs.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import io
import json
import os
import subprocess
import sys
import time

import entry
import github
import paths  # noqa: F401
import pid_file
import restart_marker
import run_dir
import solvable_issues as selection
import status
import tunables

USAGE = "usage: watch-runs.sh [--target <N>] [--max-wait <seconds>]  (N, seconds: whole numbers >= 1)"


def _runs():
    _, document = status.json_document(scope="", read_states=False)
    return json.loads(document)["runs"]


def _starting():
    return pid_file.starting_runs(run_dir.main_tree(missing=""))


def _pid_filed():
    wt = run_dir.worktrees(run_dir.main_tree(missing=""))
    return [issue for issue in (os.listdir(wt) if os.path.isdir(wt) else [])
            if pid_file.recorded_started(os.path.join(wt, issue))]


def live_conductors():
    live = [str(run["issue"]) for run in _runs() if run.get("state") == "running"]
    return live + [issue for issue in dict.fromkeys(_starting() + _pid_filed()) if issue not in live]


def run_state(issue):
    for run in _runs():
        if str(run["issue"]) == issue:
            return run.get("state", "")
    return ""


def state_word(issue):
    return run_state(issue).split(" ")[0]


class QueueUnreadable(Exception):
    @property
    def kind(self):
        """github.refusal_kind of the stderr this carries."""
        return github.refusal_kind(str(self))


def solvable_issues():
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        try:
            code, numbers = selection.listed(not_running=True)
        except Exception as exc:
            raise QueueUnreadable(entry.refusal(selection.listed, exc)) from exc
    if code != 0:
        raise QueueUnreadable(err.getvalue())
    return [str(number) for number in numbers]


_pause = None


def wait():
    pause = _pause
    if pause is None:
        pause = float(tunables.get("VERI_WATCH_POLL"))
    time.sleep(pause)


def clock():
    return time.monotonic()


def _seen_path():
    return run_dir.main_file(run_dir.main_tree(missing=""), "watch-seen-live")


def _seen():
    try:
        with open(_seen_path()) as f:
            return f.read().split()
    except Exception:
        return []


def _remember(issues):
    try:
        os.makedirs(os.path.dirname(_seen_path()), exist_ok=True)
        with open(_seen_path(), "w") as f:
            f.write("".join(issue + "\n" for issue in issues))
    except Exception:
        pass


def _report_exit(issue, state, live=()):
    kept = [i for i in _seen() if i != issue]
    _remember(kept + [i for i in live if i not in kept])
    print("exited %s %s" % (issue, state))
    return 0


def _restart_pending(issue):
    # An empty, non-digit or unreadable marker counts as dead: SCRIPTS.md's watch-runs entry.
    try:
        run = run_dir.worktree(run_dir.main_tree(missing=""), issue)
    except Exception:
        return False
    return restart_marker.in_flight(run, unreadable=False)


def _whole_number(text):
    return entry.whole_number(text) is not None


def _report_ended_run(started, live, missed):
    for issue in started:
        if issue in live:
            continue
        if _restart_pending(issue):
            continue
        state = state_word(issue)
        if state == "running":
            continue
        if not state and pid_file.recorded_started(
                run_dir.worktree(run_dir.main_tree(missing=""), issue)):
            continue
        if not state:
            if issue in pid_file.conductor_processes():
                continue
            if issue not in missed:
                missed.add(issue)
                continue
            print("vanished %s" % issue)
            return 2
        return _report_exit(issue, state)
    return None


def _rate_limit_resume(interval, deadline):
    """Time before which not to read a rate-limited queue again, None to end the watch with exit 2."""
    resume_at = github.rate_limit_reset(subprocess.run)
    if resume_at is None:
        sys.stderr.write("gh rate limit exceeded and no reset time could be obtained\n")
        return None
    resume_at = max(resume_at, time.time() + interval)
    if deadline is not None and resume_at - time.time() > deadline - clock():
        sys.stderr.write("gh rate limit exceeded; resets at %d, beyond --max-wait\n" % resume_at)
        return None
    return resume_at


def _read_queue(failing_since, interval, deadline):
    """(solvable issues, or None to end the watch with exit 2; time before which not to read again;
    when the unbroken run of failed reads began; a poll that reads no queue breaks the run)."""
    try:
        solvable = solvable_issues()
    except QueueUnreadable as failure:
        if failure.kind == github.RATE_LIMIT:
            resume_at = _rate_limit_resume(interval, deadline)
            return (None if resume_at is None else []), resume_at, None
        if failing_since is None:
            failing_since = clock()
        if (failure.kind != "transient"
                or clock() - failing_since >= float(tunables.get("VERI_DISPATCH_TRANSIENT_BOUND"))):
            sys.stderr.write(str(failure))
            return None, 0, failing_since
        return [], 0, failing_since
    return solvable, time.time() + interval, None


def _parse_arguments(argv):
    """({flag: value}, queue interval), or None after saying on stderr what is wrong."""
    given = {}
    for i in range(0, len(argv), 2):
        flag, value = argv[i], argv[i + 1:i + 2]
        if flag not in ("--target", "--max-wait") or flag in given or not (value and _whole_number(value[0])):
            print(USAGE, file=sys.stderr)
            return None
        given[flag] = int(value[0])
    interval = tunables.get("VERI_WATCH_QUEUE_INTERVAL")
    if not _whole_number(interval):
        print("VERI_WATCH_QUEUE_INTERVAL must be a whole number >= 1, got %r" % interval, file=sys.stderr)
        return None
    return given, int(interval)


def _watch(started, target, interval, deadline):
    missed = set()
    resume_at = 0
    failing_since = None
    while True:
        wait()
        live = live_conductors()
        arrived = [issue for issue in live if issue not in started]
        if arrived:
            started += arrived
            _remember(started)
        if target is not None and len(live) < target and time.time() >= resume_at:
            solvable, resume_at, failing_since = _read_queue(failing_since, interval, deadline)
            if solvable is None:
                return 2
            if solvable:
                print("slot-free %d/%d next %s" % (len(live), target, solvable[0]))
                return 0
        else:
            failing_since = None
        missed &= set(started) - set(live)
        code = _report_ended_run(started, live, missed)
        if code is not None:
            return code
        if deadline is not None and clock() >= deadline:
            print("timeout")
            return 3


def main(argv):
    parsed = _parse_arguments(argv)
    if parsed is None:
        return 2
    given, interval = parsed
    target = given.get("--target")
    max_wait = given.get("--max-wait")
    started = live_conductors()
    seen = _seen()
    for issue in seen:
        if issue not in started:
            state = state_word(issue)
            return _report_exit(issue, state, started)
    _remember(started)
    if not given and not started:
        print("nothing to watch")
        return 3
    global _pause
    poll = float(tunables.get("VERI_WATCH_POLL"))
    _pause = poll if max_wait is None else min(poll, max_wait)
    deadline = clock() + max_wait if max_wait is not None else None
    return _watch(started, target, interval, deadline)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
