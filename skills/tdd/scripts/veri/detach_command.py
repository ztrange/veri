"""detach-command.sh's start and wait, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import calendar
import os
import re
import signal
import subprocess
import sys
import time
from dataclasses import dataclass

import detach
import entry
import event
import pid_file as pid_file_module
import rerun_alone
import run_dir
import tunables

WRAPPER = '"$@"; rc=$?; echo "$rc" > "$0.tmp"; mv "$0.tmp" "$0"'
WAIT = "wait"
USAGE = "usage: detach-command.sh start <name> <cmd> [args…] | wait <name> [max-seconds] [--total <seconds>]"


@dataclass(frozen=True)
class _WaitRequest:
    exit_file: str
    pid_file: str
    text: str
    alone: str | None
    total: int | None


def _read(path):
    with open(path) as handle:
        return handle.read().rstrip("\n")


def _recorded(exit_file):
    return _read(exit_file) if os.path.isfile(exit_file) else None


def _ensure_rerun(alone, stem):
    exit_file, pid_file = f"{stem}.rerun.exit", f"{stem}.rerun.pid"
    if not os.path.isfile(pid_file):
        with open(f"{stem}.rerun.out", "w") as out, open(f"{stem}.rerun.err", "w") as err:
            pid = detach.start(["sh", "-c", WRAPPER, exit_file, sys.executable, __file__, "rerun", alone,
                                f"{stem}.out"], subprocess.DEVNULL, out, err)
        pid_file_module.record(pid_file, pid)
    return exit_file, pid_file


def _pass_on(stem):
    for path, stream in ((f"{stem}.rerun.out", sys.stdout), (f"{stem}.rerun.err", sys.stderr)):
        with open(path, "rb") as handle:
            stream.buffer.write(handle.read())


def _pid(pid_file):
    return _read(pid_file).split("\n")[0]


def _alive(pid_file):
    try:
        pid = _pid(pid_file)
        if not re.fullmatch(r"\s*[-+]?[0-9]+\s*", pid):
            return False
        os.kill(int(pid), 0)
    except OSError:
        return False
    return True


def _limit(text):
    try:
        return int(text, 8 if text.startswith("0") else 10)
    except ValueError:
        print(f'detach-command.sh: {text}: value too great for base (error token is "{text}")',
              file=sys.stderr)
        return None


def _started(pid_file, fallback):
    """The epoch second `start` recorded on the pid file's line 2 (ps lstart under TZ=UTC); <fallback> without one."""
    try:
        return calendar.timegm(time.strptime(pid_file_module.start_recorded(pid_file), "%a %b %d %H:%M:%S %Y"))
    except (OSError, ValueError):
        return fallback


def _stopping_now():
    try:
        return _read(f"{run_dir.STATE_DIR}/stop") == "now"
    except OSError:
        return False


def _on_code(code, red, alone, stem):
    """The status to answer a recorded <code> with, or the (exit file, pid file) of the rerun to wait on next."""
    if red is None and code != "0" and alone:
        return _ensure_rerun(alone, stem)
    if red is not None:
        _pass_on(stem)
        code = "0" if code == "0" else red
    if code == "0":
        return 0
    print(code)
    return 1


def _wait(request):
    exit_file, pid_file, alone = request.exit_file, request.pid_file, request.alone
    start = int(time.time())
    poll = tunables.read("VERI_POLL") or "1"
    if not re.fullmatch(r"[0-9]+(\.[0-9]*)?|\.[0-9]+", poll):
        print(f"detach-command.sh: VERI_POLL must be a non-negative number: {poll}", file=sys.stderr)
        return 2
    alive_every = tunables.run_alive_interval()
    alive_at = start
    stem, red = exit_file[:-5], None
    done_file, running = exit_file, pid_file
    while True:
        code = _recorded(done_file)
        if code is None and not _alive(running):
            code = _recorded(done_file)
            if code is None:
                return 2
        if code is not None:
            answer = _on_code(code, red, alone, stem)
            if isinstance(answer, int):
                return answer
            red, (done_file, running) = code, answer
            continue
        status, alive_at = _still_running(request, start, alive_every, alive_at)
        if status is not None:
            return status
        time.sleep(float(poll))


def _still_running(request, start, alive_every, alive_at):
    """(the status that ends the wait, or None to poll again; what the next run-alive mark counts from)."""
    if _stopping_now():
        return 2, alive_at
    now = time.time()
    if request.total is not None and int(now) - _started(request.pid_file, start) >= request.total:
        if _stop_group(request.pid_file):
            print(f"detach-command.sh: still running past --total {request.total} seconds; stopped its process group",
                  file=sys.stderr)
        return 2, alive_at
    if alive_every and now - alive_at >= alive_every:
        alive_at += alive_every
        event.mark_at(event.RunPlace("", event.context(os.environ)), "run-alive",
                      (f"name={os.path.basename(request.exit_file)[:-5]}",))
    limit = _limit(request.text)
    if limit is not None and int(now) - start >= limit:
        return 3, alive_at
    return None, alive_at


def _enforce_limit(name, total):
    pid_file = f"{run_dir.STATE_DIR}/{name}.pid"
    start = int(time.time())
    while int(time.time()) - _started(pid_file, start) < total:
        time.sleep(1)
    _stop_group(pid_file)
    return 0


def _stop_group(pid_file):
    """As a `now` stop ends a detached command: TERM its process group, then KILL after VERI_STOP_KILL_GRACE, and answer
    True; False, signalling nothing, when the live pid is not the process the pid file recorded (a recycled pid)."""
    group = int(_pid(pid_file))
    if not pid_file_module.start_matches(pid_file, group):
        return False
    try:
        os.killpg(group, signal.SIGTERM)
        time.sleep(float(tunables.get("VERI_STOP_KILL_GRACE", unless_empty=True)))
        os.killpg(group, signal.SIGKILL)
    except ProcessLookupError:
        pass
    return True


def _refused(argv):
    if len(argv) < 2 or argv[0] not in ("start", WAIT):
        return True
    if argv[0] == "start":
        return len(argv) < 3
    return len(argv) > 2 and argv[2] != "" and entry.whole_number(argv[2], minimum=0) is None


def _start(name, command, exit_file, pid_file):
    rerun_pid_file = f"{run_dir.STATE_DIR}/{name}.rerun.pid"
    if os.path.isfile(rerun_pid_file):
        _stop_group(rerun_pid_file)
    for stale in (exit_file, f"{run_dir.STATE_DIR}/{name}.rerun.exit", rerun_pid_file):
        try:
            os.unlink(stale)
        except FileNotFoundError:
            pass
    limit = tunables.pop("VERI_DETACH_LIMIT")
    with open(f"{run_dir.STATE_DIR}/{name}.out", "w") as out:
        pid = detach.start(["sh", "-c", WRAPPER, exit_file, *command], subprocess.DEVNULL, out, out)
    pid_file_module.record(pid_file, pid)
    if limit:
        detach.start([sys.executable, __file__, "limit", name, limit], subprocess.DEVNULL, subprocess.DEVNULL,
                     subprocess.DEVNULL)
    return 0


def main(argv):
    if argv[:1] == ["rerun"] and len(argv) == 3:
        return rerun_alone.rerun(argv[1], argv[2])
    if argv[:1] == ["limit"]:
        return _enforce_limit(argv[1], int(argv[2]))
    total = None
    if argv[:1] == [WAIT] and "--total" in argv[2:]:
        at = argv.index("--total", 2)
        total = entry.whole_number(argv[at + 1], minimum=0) if at + 1 < len(argv) else None
        argv = argv[:at] + argv[at + 2:]
        if total is None:
            print(USAGE, file=sys.stderr)
            return 2
    alone = None
    if argv[:1] == [WAIT] and len(argv) >= 4 and argv[-2] == "--alone":
        alone, argv = argv[-1], argv[:-2]
    if _refused(argv):
        print(USAGE, file=sys.stderr)
        return 2
    mode, name, rest = argv[0], argv[1], argv[2:]
    exit_file, pid_file = f"{run_dir.STATE_DIR}/{name}.exit", f"{run_dir.STATE_DIR}/{name}.pid"
    if mode == WAIT:
        return _wait(_WaitRequest(exit_file, pid_file, rest[0] if rest and rest[0] else "590", alone, total))
    return _start(name, rest, exit_file, pid_file)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
