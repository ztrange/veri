"""restart-conductor.sh's watch, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import signal
import subprocess
import sys
import time
from typing import NamedTuple

import entry
import event
import git
import github
import growth
import paths
import pid_file
import restart_marker
import run_activity
import run_dir
import run_mirror
import run_pins
import stop_run as stop_run_module
import tunables

SCRIPT = "restart-conductor.sh"
USAGE = f"usage: {SCRIPT} <n>"
NO_ANSWER = 2
LAUNCH_WAIT = 60
API_ERROR_RETRIES = 2
API_ERROR_RETRY_WAIT = 60


def _positive_int(text):
    return entry.whole_number(text) is not None


def _main_tree():
    return run_dir.main_tree_from_files(os.getcwd())


def _run_dir(run):
    return run_dir.worktree(_main_tree(), run)


def _run_file(run, name):
    return run_dir.run_file(_run_dir(run), name)


def _head_sha(run):
    git_dir = os.path.join(_run_dir(run), ".git")
    try:
        if os.path.isfile(git_dir):
            with open(git_dir) as f:
                git_dir = f.read().strip().removeprefix("gitdir:").strip()
        with open(os.path.join(git_dir, "HEAD")) as f:
            head = f.read().strip()
        if head.startswith("ref: "):
            return git.out("rev-parse", "HEAD", cwd=_run_dir(run))
    except (OSError, git.GitFailed):
        return ""
    return head


def _log_path(run):
    return run_dir.main_file(_main_tree(), f"conductor-{run}.log")


def conductor_alive(run):
    return pid_file.live_conductor(_run_dir(run)) is not None


def _process_live(run):
    root = _main_tree()
    return any(issue == run and pid_file.is_inside(pid_file.cwd_of(pid), root) for pid, issue in pid_file.conductors())


def stop_run(mode, run):
    stop_run_module.stop_run(_run_dir(run), mode)


def run_state(run):
    return run_activity.state(_run_dir(run))


def _launch_env(run):
    env = {k: v for k, v in tunables.environment().items()
           if not k.startswith("VERI_") or run_pins.credential_shaped(k)}
    recorded = run_pins.launch_env(run, _main_tree()) or {}
    env.update((k, v) for k, v in recorded.items() if not run_pins.credential_shaped(k))
    env["VERI_NEW_SKILL"] = "0"
    return env


def detach_leaf(run):
    scripts = paths.resolved_scripts_of(__file__)
    env = _launch_env(run)
    with open(_log_path(run), "a") as log:
        subprocess.Popen(
            [os.path.join(scripts, "detach-leaf.sh"), os.path.join(scripts, "run-conductor.sh"), run],
            stdout=log, env=env)


def _log_size(run):
    return os.path.getsize(_log_path(run))


def _log_records(run, offset):
    records = []
    with open(_log_path(run)) as f:
        f.seek(offset)
        for line in f:
            try:
                records.append(json.loads(line))
            except ValueError:
                continue
    return records


def _growth(run, offset=0):
    try:
        records = _log_records(run, offset)
    except FileNotFoundError:
        return None
    return growth.growth(records)


def _results(run, offset):
    return [r for r in _log_records(run, offset) if r.get("type") == "result"]


def _ended_on_api_error_with_no_turn(run, offset):
    results = _results(run, offset)
    return bool(results) and (results[-1].get("terminal_reason") == "api_error"
                              and results[-1]["usage"]["output_tokens"] == 0)


def _stop_mark(run):
    try:
        return os.stat(_run_file(run, "stop")).st_mtime_ns
    except FileNotFoundError:
        return None


def sleep(seconds):
    time.sleep(seconds)


def _new_conductor_appears(run):
    """The old conductor is dead, so any live one is the new launch; its pid file may lag the launch."""
    waited = 0
    while waited < LAUNCH_WAIT:
        if conductor_alive(run):
            return True
        sleep(1)
        if pid_file.recorded_started(_run_dir(run)) is None:
            waited += 1
    return conductor_alive(run)


def _clean_up_unstopped_exit(run, mark):
    restart_marker.clear(_run_dir(run))
    try:
        if _stop_mark(run) == mark:
            os.remove(_run_file(run, "stop"))
    except FileNotFoundError:
        pass


def _stop_on_growth(run, knob, g):
    if g is None or g < 0.85 * int(knob):
        return False, False, None, None
    if _stop_mark(run) is not None:
        return False, True, None, None
    restart_marker.claim(_run_dir(run), os.getpid(), _head_sha(run))
    stop_run("at-ledger", run)
    return True, False, _stop_mark(run), g


def _watch(run, knob, offset):
    asked, foreign, misses, reasons = False, False, 0, []
    mark = asked_growth = None
    while misses < 3:
        if asked and _stop_mark(run) not in (None, mark):
            foreign = True
        if not conductor_alive(run):
            misses += 1
            reasons.append(pid_file.not_live_reason(_run_dir(run)))
            if misses >= 3 and (reasons[-1] in ("parent command", "own command", "lstart unreadable")
                                or (set(reasons) == {"pid file unreadable"} and _process_live(run))):
                misses = 0
            sleep(1)
            continue
        misses = 0
        reasons = []
        try:
            g = _growth(run, offset)
        except OSError as e:
            print(f"{SCRIPT}: cannot read conductor-{run}.log: {e}", file=sys.stderr)
            return None
        if not asked and not foreign:
            asked, foreign, mark, asked_growth = _stop_on_growth(run, knob, g)
        sleep(5)
    return asked, foreign, reasons, mark, asked_growth


def _relaunch(run, knob, asked_growth):
    offset = _log_size(run)
    detach_leaf(run)
    event.mark_at(event.RunPlace(_run_dir(run), event.context(tunables.environment())), "conductor-restart",
               [f"growth={asked_growth}", f"knob={knob}"])
    appeared = _new_conductor_appears(run)
    restart_marker.clear(_run_dir(run))
    return offset, appeared


class _Exit(NamedTuple):
    run: str
    unstopped: bool
    restarts: int
    offset: int
    refusals: int


def _count_refusals_and_hold_retry(ended):
    refused = ended.restarts and _ended_on_api_error_with_no_turn(ended.run, ended.offset)
    refusals = ended.refusals + 1 if refused else 0
    if ended.unstopped and 0 < refusals <= API_ERROR_RETRIES:
        restart_marker.claim(_run_dir(ended.run), os.getpid())
        sleep(API_ERROR_RETRY_WAIT)
    return refusals


def _exit_code_unless_retrying(run, offset, refusals):
    if refusals > API_ERROR_RETRIES:
        event.mark_at(event.RunPlace(_run_dir(run), event.context(tunables.environment())), "bail",
                      ["cause=killed-external", "classification=system"])
        run_mirror.state_labels(b"bail", run)
        error = _results(run, offset)[-1]["result"]
        github.gh_issue_comment(run, github.published(
            "### ⛔ Bailed — conductor relaunch (system failure)\n\n%s\n" % error))
        return NO_ANSWER
    return None if refusals else 0


def _decide_api_error_retry(ended):
    refusals = _count_refusals_and_hold_retry(ended)
    code = _exit_code_unless_retrying(ended.run, ended.offset, refusals) if ended.unstopped else None
    return refusals, code


def _exit_on_signals(run):
    def on_signal(signum, frame):
        print(f"{SCRIPT}: run {run} restarter exiting on {signal.Signals(signum).name}")
        sys.exit(NO_ANSWER)

    for signum in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(signum, on_signal)


def _watch_and_relaunch(run, knob):
    restarts = 0
    offset = 0
    refusals = 0
    while True:
        watched = _watch(run, knob, offset)
        if watched is None:
            return None
        asked, foreign, reasons, mark, asked_growth = watched
        for reason in reasons:
            print(f"{SCRIPT}: conductor read not-live: {reason}")
        unstopped = not asked or foreign or run_state(run) != "stopped"
        if asked and unstopped:
            _clean_up_unstopped_exit(run, mark)
        refusals, code = _decide_api_error_retry(_Exit(run, unstopped, restarts, offset, refusals))
        if code == NO_ANSWER:
            return None
        if code == 0:
            break
        offset, appeared = _relaunch(run, knob, asked_growth)
        restarts += 1
        if not appeared and not _ended_on_api_error_with_no_turn(run, offset):
            print(f"{SCRIPT}: no conductor was recorded for run {run} within {LAUNCH_WAIT}s"
                  " of its relaunch",
                  file=sys.stderr)
            return None
    return restarts


def main(argv):
    if not argv or not _positive_int(argv[0]):
        print(USAGE, file=sys.stderr)
        return NO_ANSWER
    knob = tunables.get("VERI_RESET_GROWTH_CONDUCTOR")
    if not _positive_int(knob):
        print(f"{SCRIPT}: VERI_RESET_GROWTH_CONDUCTOR must be a whole number >= 1, got {knob!r}",
              file=sys.stderr)
        return NO_ANSWER
    run = argv[0]
    _exit_on_signals(run)
    if not conductor_alive(run) and not _new_conductor_appears(run):
        return 3
    restarts = _watch_and_relaunch(run, knob)
    if restarts is None:
        return NO_ANSWER
    print(f"restarts {run} {restarts}")
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
