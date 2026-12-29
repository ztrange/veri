"""supervise.sh's watchdog, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import errno
import json
import os
import re
import signal
import subprocess
import sys
import time
from typing import NamedTuple

import entry
import event
import event_log
import full_run_lock
import green_record
import harvest_usage
import leaf_timeout
import leaf_tree_guard
import paths
import pinned_scripts
import preserve_attempt
import run_dir
import run_pins
import tree_digest
import tunables
from extract_result import extract
from frozen_record import pass_marker_current, work_tree_hash
from leaf_log import result_records
from leaf_model import leaf_model
from leaf_role import leaf_role
from ledger import carries_mark, ledger_steps, step_at, trailing_markers
from pid_file import number_in, ps_field, record, same_start
from process_tree import answered, captured, descendant_starts, end_seen, kill_tree, tree_cpu_seconds
from production_snapshot import ProductionSnapshot

HERE = paths.scripts_of(__file__)

# A refused launch exits 2, writes one `launch-refused` event (name=, reason=) naming the leaf and
# starts no leaf. Causes: a run-leaf.sh launch whose prompt file is missing or empty, a run-leaf.sh
# launch with no prompt argument, VERI_STEP set but empty, an empty --step value, and a pending
# .tdd/stop of at-leaf or now.
USAGE = "usage: supervise.sh <name> <cmd> [args...]"
VERDICT_PREFIX, VERIFY_PREFIX = "verdict-", "verify-"


class Watch(NamedTuple):
    watched: bool
    timeout: str
    heartbeat: str
    poll: str
    kill_poll: float
    tool_idle: str = "600"


class LeafHolder:
    """What the trap reads to answer a signal: the leaf last started, whether one is being started now, and the
    signal that arrived while it was, raised once the leaf exists so the trap can kill it."""

    def __init__(self):
        self.leaf = None
        self.launching = False
        self.held = None
        self.seen = {}


def write_line(path, value):
    with open(path, "w") as f:
        f.write(f"{value}\n")


def discard(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def tolerated(name, action, path, op, *args):
    try:
        op(*args)
    except OSError as error:
        print(f"supervise[{name}]: could not {action} {path}: {error.strerror}", file=sys.stderr)


def truncate(path):
    open(path, "wb").close()


TRAPPED = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)


def leaf_dispositions(ignored):
    def preexec():
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        for sig in TRAPPED:
            if sig not in ignored:
                signal.signal(sig, signal.SIG_DFL)
    return preexec


def clock_command(command):
    """A test seam's clock: <command> split on spaces, through /bin/sh when it is not executable; its stdout."""
    words = command.split()
    try:
        done = captured(*words)
    except OSError as error:
        if error.errno != errno.ENOEXEC:
            raise
        done = captured("/bin/sh", *words)
    return done.stdout.rstrip("\n")


def awake_seconds():
    command = tunables.read("VERI_AWAKE_CLOCK")
    if command:
        return int(clock_command(command))
    clock = getattr(time, "CLOCK_UPTIME_RAW", time.CLOCK_MONOTONIC)
    return int(time.clock_gettime(clock))


def now():
    command = tunables.read("VERI_WALL_CLOCK")
    if command:
        return clock_command(command)
    return str(int(time.time()))


def mtime_of(path):
    try:
        return str(int(os.stat(path).st_mtime))
    except OSError:
        return now()


def log_growth(log, offset):
    try:
        with open(log, "rb") as f:
            if os.fstat(f.fileno()).st_size < offset:
                offset = 0
            f.seek(offset)
            data = f.read()
    except OSError:
        return [], offset
    end = data.rfind(b"\n") + 1
    return data[:end].splitlines(), offset + end


def heartbeat_line(line):
    try:
        record = json.loads(line)
    except ValueError:
        return False
    return isinstance(record, dict) and record.get("type") == "tool_progress" and record.get("heartbeat") is True


TOOL_COMMAND_LIMIT = 120


def command_head(command):
    """A command's first line, cut to TOOL_COMMAND_LIMIT characters with a trailing `…` when longer."""
    first = (command.splitlines() or [""])[0]
    return first if len(first) <= TOOL_COMMAND_LIMIT else first[:TOOL_COMMAND_LIMIT] + "…"


def in_flight_tool(text):
    """The last `tool_use` in a stream log with no `tool_result` after it, as `<name>: <command_head> (<secs>s)`, else
    None."""
    call, answered, secs = None, set(), {}
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        if record.get("type") == "tool_progress":
            secs[record.get("parent_tool_use_id")] = record.get("elapsed_time_seconds", 0)
            continue
        message = record.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                call = block
            elif isinstance(block, dict) and block.get("type") == "tool_result":
                answered.add(block.get("tool_use_id"))
    if call is None or call.get("id") in answered:
        return None
    tool_input = call.get("input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    label = f"{call.get('name')}: {command_head(command)}" if isinstance(command, str) else f"{call.get('name')}"
    return f"{label} ({secs.get(call.get('id'), 0)}s)"


def log_in_flight_tool(log):
    """`in_flight_tool` over the log at `log`, None when it cannot be read (read_log already reports that)."""
    try:
        with open(log, "rb") as f:
            return in_flight_tool(f.read().decode("utf-8", errors="replace"))
    except OSError:
        return None


def pause(poll):
    try:
        secs = float(poll)
    except ValueError:
        print(f"sleep: invalid time interval '{poll}'", file=sys.stderr)
        return
    time.sleep(secs)


def read_log(name, log):
    try:
        with open(log, "rb") as f:
            return f.read()
    except OSError as error:
        print(f"supervise[{name}]: {error}", file=sys.stderr)
        return None


def recover_finished_leaf(name, log, reason):
    data = read_log(name, log)
    if data is None:
        return None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    records = result_records(text.splitlines())
    if not records:
        return None
    outcome = "failure" if records[-1].get("is_error") else "success"
    print(f"supervise[{name}]: killed after the leaf had already written its result ({reason})"
          f" — reporting the leaf's own {outcome}", file=sys.stderr)
    try:
        result = extract(text)
    except Exception:
        return outcome
    with open(log, "ab") as f:
        f.write(b"\n" + result.encode("utf-8"))
    return outcome


def launch_fields(name, cmd, model):
    """The `launch` event's fields: the leaf's name, its command line after the binary and its model, and for a
    verifier leaf the VERI_EFFORT_VERIFIER it was launched at, when that is set (absent otherwise)."""
    fields = [f"name={name}", f"cmd={' '.join(cmd)}", f"model={model}"]
    effort = tunables.get("VERI_EFFORT_VERIFIER")
    if effort and name.startswith(VERIFY_PREFIX):
        fields.append(f"effort={effort}")
    return fields


def mark(role, env, *fields):
    if not role:
        return
    pairs = dict(pair.split("=", 1) for pair in role.split())
    event.mark_at(event.RunPlace("", event.context(dict(env, **pairs))), fields[0], fields[1:])


def verify_timeout(name, env, reason):
    """A `verdict-<phase>` supervision killed-stuck after its retry budget writes the verdict event `verify.sh` writes
    for its own `verify-<phase>` leaf's kill, `cause=verify-timeout`, under that leaf's role (#5149): both supervisors
    get the same VERI_TIMEOUT and this outer one starts first, so it fires first and kills the whole process group,
    `verify.sh` with it, before `verify.sh` can write the event."""
    role = leaf_role(VERIFY_PREFIX + name.removeprefix(VERDICT_PREFIX))
    mark(" ".join(f"{k}={v}" for k, v in role.items()), env, "verdict", "verdict=malformed",
         f"reason={name} killed-stuck — {reason}", "cause=verify-timeout")


def drop_records(role, env, name):
    """Deletes the worktree's green-run record file (#4860) when a leaf not named `verify-*` exits, whatever its
    status: a developer leaf can write any record, so none it leaves is trusted; a verifier's run is kept for the
    next verifier. A failed delete is said on stderr and writes no event. The event is written for a `verdict-*`
    wrapper too, whose empty role makes `mark` write nothing, under the caller's own context."""
    if name.startswith(VERIFY_PREFIX) or not (top := event.toplevel()):
        return
    try:
        file = green_record.drop(top)
    except OSError as error:
        print(f"supervise[{name}]: could not drop the test records: {error}", file=sys.stderr)
        return
    if file:
        pairs = dict(pair.split("=", 1) for pair in role.split())
        place = event.RunPlace("", event.context(dict(env, **pairs)))
        event.mark_at(place, "test-records-dropped", (f"name={name}", f"file={file}"))


class Refusal:
    """A launch the gates refused: its stderr lines, and the side effects `perform` makes before printing them.

    `exit_file` is the `.exit` path that gets `2`, or None; `journal` the `(role, env, fields)` of the one event
    `mark` writes, or None. Every refusal exits 2.
    """
    __slots__ = ("lines", "exit_file", "journal")
    code = 2

    def __init__(self, *lines, exit_file=None, journal=None):
        self.lines, self.exit_file, self.journal = lines, exit_file, journal

    def __repr__(self):
        return f"Refusal{self.lines!r} exit_file={self.exit_file!r} journal={self.journal and self.journal[2]!r}"

    def perform(self):
        """Write the `.exit` file, then the event, then the lines to stderr; return the exit code."""
        if self.exit_file is not None:
            write_line(self.exit_file, 2)
        if self.journal is not None:
            role, env, fields = self.journal
            mark(role, env, *fields)
        entry.refuse(*self.lines)
        return self.code


def launch_refused(role, env, name, reason):
    """The refusal that writes `.exit` and a `launch-refused` event (name=, reason=)."""
    return Refusal(f"supervise: refusing to launch {name}: {reason}", exit_file=run_dir.run_file("", f"{name}.exit"),
                   journal=(role or "actor=supervisor", env, ("launch-refused", f"name={name}", f"reason={reason}")))


class Launch(NamedTuple):
    """What the attempt loop reads once every gate has let a leaf launch."""
    name: str
    cmd: list
    role: str
    model: str
    leaf_env: dict
    log: str
    rcfile: str
    exitfile: str
    ownerfile: str
    retries: str
    watch: Watch


def preserve_killed_attempt(name, attempt, env):
    issue, step = tunables.read("VERI_ISSUE"), tunables.read("VERI_STEP")
    if not issue or not step:
        return
    if captured("git", "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        return
    sys.stderr.flush()
    if preserve_attempt.preserve(".", issue, step, name, str(attempt), "stuck", env=env) != 0:
        print(f"supervise[{name}]: could not preserve the stuck attempt"
              f" (issue {issue} step {step} {name} attempt {attempt})", file=sys.stderr)


OWNER_EXIT_WAIT = 30.0


def owner_ended(alive):
    """Whether `alive()` turns false within OWNER_EXIT_WAIT seconds, asked every 0.1 s."""
    deadline = time.monotonic() + OWNER_EXIT_WAIT
    while alive():
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)
    return True


def still_alive_owner(ownerfile, root=""):
    """(pid, name) of the leaf <ownerfile> names while it is alive: its pid answers `kill 0` under the start time on
    line 2, when there is one, and `<root>/.tdd/<name>.exit` does not exist; None otherwise."""
    try:
        with open(ownerfile) as f:
            line, started = f.readline(), f.readline().strip()
    except OSError:
        return None
    fields = line.split(None, 1)
    owner_pid = fields[0] if fields else ""
    owner_name = fields[1].strip() if len(fields) > 1 else ""
    if os.path.exists(run_dir.run_file(root, f"{owner_name}.exit")) or not re.fullmatch(r"0*[1-9][0-9]*", owner_pid):
        return None
    try:
        os.kill(int(owner_pid), 0)
    except OSError:
        return None
    if started and (live := ps_field("lstart", owner_pid)) and live != started:
        return None
    return owner_pid, owner_name


def lock_waiting(marker):
    """Whether the lock-wait marker at <marker> says a pytest leg is waiting for the full-run lock (#3989).

    An empty marker (an older leg's) does; one naming a pid of at least 1 does only while that pid answers `kill 0`
    under the start time on its line 2, as `pid_file.same_start` compares it, both lines taken from the one read, so a
    marker removed after it is judged by what was read and never raises (#4415). A missing, unreadable or malformed
    one, pid 0, or one whose waiter's start time was not recorded or cannot be read now, does not, so a leaf's timers
    run."""
    try:
        with open(marker, "rb") as f:
            text = f.read()
    except OSError:
        return False
    if not text.strip():
        return True
    lines = text.split(b"\n")
    first = lines[0].strip(b" \t")
    pid = int(first) if re.fullmatch(rb"[0-9]+", first) else 0
    if pid < 1:
        return False
    try:
        os.kill(pid, 0)
    except PermissionError:
        pass
    except (OSError, OverflowError):
        return False
    started = (lines[1:2] or [b""])[0].decode(errors="replace").strip()
    return bool(started) and same_start(started, pid)


def clear_last_attempt(launch):
    name, log, rcfile = launch.name, launch.log, launch.rcfile
    waitfile = launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]
    tolerated(name, "remove", rcfile, discard, rcfile)
    tolerated(name, "truncate", log, truncate, log)
    tolerated(name, "remove", waitfile, discard, waitfile)


def start_leaf(holder, launch, preexec):
    """Starts the leaf, holding a trapped signal that arrives meanwhile until `holder.leaf` is set."""
    holder.launching, holder.held = True, None
    try:
        leaf = subprocess.Popen(["/bin/sh", "-c",
                                 'log=$1 rc=$2; shift 2; "$@" >"$log" 2>&1; echo $? >"$rc.tmp" && mv "$rc.tmp" "$rc"',
                                 "sh", launch.log, launch.rcfile, *launch.cmd], process_group=0, env=launch.leaf_env,
                                restore_signals=False, preexec_fn=preexec)
    except BaseException:
        holder.launching, holder.held = False, None
        raise
    holder.leaf = leaf
    holder.seen = {}
    holder.launching = False
    held, holder.held = holder.held, None
    if held is not None:
        signal.raise_signal(held)
    return leaf


def start_attempt(holder, launch, preexec):
    """Clears the last attempt's files and starts the leaf: (leaf, wall clock, awake clock), both read before it."""
    clear_last_attempt(launch)
    t0 = now()
    a0 = awake_seconds()
    deadline = a0 + int(launch.watch.timeout, 10)
    outer = entry.whole_number(launch.leaf_env.get("VERI_LEAF_DEADLINE", ""), 0)
    if outer is not None:
        deadline = min(deadline, outer)
    leaf_env = {**launch.leaf_env, "VERI_LEAF_DEADLINE": str(deadline)}
    return start_leaf(holder, launch._replace(leaf_env=leaf_env), preexec), t0, a0


class Clocks:
    """One attempt's kill windows: hard timeout, log silence, idle tool, and the lock wait that shifts all three."""

    def __init__(self, log, waitfile, watch, t0, a0):
        self.log, self.waitfile, self.watch = log, waitfile, watch
        self.a0, self.prev_t, self.prev_a = a0, int(t0), a0
        self.seen_at = int(t0)
        self.tool_idle = int(watch.tool_idle, 10)
        self.idle_since, self.last_cpu, self.log_offset = a0, None, 0
        if watch.watched:
            self.last_m = mtime_of(log)

    def lock_wait(self, t, a):
        """Takes a suspension off the silence window and a wait for the full-run lock off all three."""
        self.seen_at += (t - self.prev_t) - (a - self.prev_a)
        if lock_waiting(self.waitfile):
            self.a0 += a - self.prev_a
            self.idle_since += a - self.prev_a
            self.seen_at += a - self.prev_a
        self.prev_t, self.prev_a = t, a

    def hard_timeout(self, a):
        timeout = self.watch.timeout
        return f"hard timeout {timeout}s exceeded" if a - self.a0 >= int(timeout, 10) else ""

    def log_silence(self, t):
        heartbeat = self.watch.heartbeat
        m = mtime_of(self.log)
        if m != self.last_m:
            self.last_m, self.seen_at = m, t
        silence = t - self.seen_at
        return f"no heartbeat for {silence}s (window {heartbeat}s)" if silence > int(heartbeat, 10) else ""

    def idle_tool(self, a, pid):
        cpu = tree_cpu_seconds(pid)
        lines, self.log_offset = log_growth(self.log, self.log_offset)
        streamed = any(line.strip() and not heartbeat_line(line) for line in lines)
        if cpu is None or cpu != self.last_cpu or streamed:
            self.idle_since, self.last_cpu = a, cpu
        elif a - self.idle_since >= self.tool_idle:
            return f"no descendant CPU for {a - self.idle_since}s (VERI_TOOL_IDLE window {self.tool_idle}s)"
        return ""

    def stuck_reason(self, t, a, pid):
        """Why this turn kills the leaf, or "": the hard timeout first; an idle tool outranks a silent log."""
        if reason := self.hard_timeout(a):
            return reason
        if not self.watch.watched:
            return ""
        silent = self.log_silence(t)
        return self.idle_tool(a, pid) or silent


def how_it_ended(leaf, rcfile):
    """(status, reason, rc) of a leaf that has ended, else None; the exit-code file is read before the leaf is
    polled."""
    if os.path.isfile(rcfile):
        with open(rcfile) as f:
            rc = f.read().rstrip("\n")
        return "success" if rc == "0" else "failure", "", rc
    if leaf.poll() is not None and not os.path.isfile(rcfile):
        return "killed-external", "killed-external", "0"
    return None


def kill_stuck(launch, leaf, reason):
    """Kills the stuck leaf's tree; `reason`, with the tool call its log then shows in flight."""
    kill_tree(leaf, launch.watch.kill_poll)
    tool = log_in_flight_tool(launch.log)
    return f"{reason}; in-flight tool call {tool}" if tool else reason


def watch_leaf(holder, launch, leaf, clocks, alive_every):
    """Turn by turn until the leaf ends or is killed as stuck: (status, reason, rc)."""
    alive_at, scanned_at = clocks.a0, None
    while True:
        if ended := how_it_ended(leaf, launch.rcfile):
            return ended
        t, a = int(now()), awake_seconds()
        clocks.lock_wait(t, a)
        if reason := clocks.stuck_reason(t, a, leaf.pid):
            return "killed-stuck", kill_stuck(launch, leaf, reason), "0"
        if alive_every and a - alive_at >= alive_every:
            alive_at += alive_every
            event.mark_at(event.RunPlace("", event.context(os.environ)), "run-alive", (f"name={launch.name}",))
        if a != scanned_at:
            holder.seen.update(descendant_starts(leaf.pid))
            scanned_at = a
        pause(launch.watch.poll)


def settle_outcome(holder, launch, leaf, status, reason):
    """Reaps the leaf and ends what it started; (status, reason), a stuck leaf's written result outranks the kill."""
    leaf.wait()
    end_seen(holder.seen, launch.watch.kill_poll)
    waitfile = launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]
    tolerated(launch.name, "remove", waitfile, discard, waitfile)
    if status == "killed-stuck":
        outcome = recover_finished_leaf(launch.name, launch.log, reason)
        if outcome is not None:
            return outcome, ""
    return status, reason


def attempt_once(holder, launch, preexec):
    leaf, t0, a0 = start_attempt(holder, launch, preexec)
    waitfile = launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]
    alive_every = tunables.run_alive_interval()
    clocks = Clocks(launch.log, waitfile, launch.watch, t0, a0)
    status, reason, rc = watch_leaf(holder, launch, leaf, clocks, alive_every)
    status, reason = settle_outcome(holder, launch, leaf, status, reason)
    return status, reason, rc, clocks.a0


def trap(holder, launch, ignored, on_exit=lambda: None):
    """Signals end supervise with exit 2, after killing the leaf and running `on_exit`, which drops the leaf's test
    records (#4860): `os._exit` skips the drop `main` makes after a leaf's exit."""
    exitfile, kill_poll = launch.exitfile, launch.watch.kill_poll

    def on_signal(signum, _frame):
        if holder.launching:
            holder.held = signum
            return
        if holder.leaf is not None:
            kill_tree(holder.leaf, kill_poll)
            end_seen(holder.seen, kill_poll)
        on_exit()
        write_line(exitfile, 2)
        os._exit(2)

    for sig in TRAPPED:
        if sig not in ignored:
            signal.signal(sig, on_signal)


def red_awaits_pass(step):
    last = None
    try:
        for rec in event_log.events(".", "launch", "verdict", skip_unreadable=True):
            if str(rec.get("step")) != step or rec.get("phase") not in ("red", "pin"):
                continue
            if rec.get("event") == "launch" and rec.get("phase") == "red":
                last = False
            elif rec.get("event") == "verdict" and last is not None:
                last = rec.get("verdict") == "PASS"
    except OSError:
        return False
    return last is False


def ledger_step(issue, step, **rule):
    """The Step the reference `step` names in the run's ledger, or None; `rule` is ledger.step_at's.

    OSError, and ValueError for a digit that int() cannot read ("²"), reach the caller.
    """
    with open(run_dir.ledger(".", issue)) as f:
        steps = ledger_steps(f.read())
    return step_at(steps, step, **rule)


def starts_with(reference, text):
    return text.startswith(reference)


def ci_repair_step(issue, step):
    try:
        found = ledger_step(issue, step, text_matches=starts_with)
    except (OSError, ValueError):
        return False
    if not step.isdigit():
        return carries_mark(trailing_markers(step), "ci-repair") and found is not None
    return found is not None and carries_mark(trailing_markers(found.text), "ci-repair")


def step_text(issue, step):
    try:
        found = ledger_step(issue, step)
    except (OSError, ValueError):
        return None
    return None if found is None else found.text


def whole_number_refusal(var, value):
    """The refusal of a `value` that is no whole number (ASCII digits only), or None."""
    if entry.whole_number(value, 0) is None:
        return Refusal(f"supervise: {var} is not a number: '{value}'")
    return None


def not_a_number(var, value):
    """`whole_number_refusal` performed: its line printed and 2, or None."""
    refused = whole_number_refusal(var, value)
    return None if refused is None else refused.perform()


def snapshot_change(issue):
    """Why a leaf of run <issue> may not launch from the skill snapshot supervise runs from, or None: the first
    entry that differs from the digest recorded at extraction (the marker included), a missing digest, or what
    could not be read. Whether supervise runs from a snapshot is the name of the directory it runs from
    (`veri-snapshot-*`, which run-conductor.sh makes), a fact no leaf removes by deleting a file; a skill run from
    any other directory, or an unpinned run (VERI_SKILL_UNPINNED=1), is not checked."""
    snapshot = os.path.dirname(HERE)
    if not issue or tunables.read("VERI_SKILL_UNPINNED") == "1" \
            or not os.path.basename(snapshot).startswith(pinned_scripts.SNAPSHOT_PREFIX):
        return None
    try:
        main = run_dir.main_tree_from_files()
        recorded = run_pins.snapshot_digest(issue, main)
        if recorded is None:
            return f"the skill snapshot {snapshot} has no recorded digest " \
                   f"{run_dir.issue_file(main, issue, run_pins.SNAPSHOT_DIGEST)}"
        changed = tree_digest.first_change(tree_digest.parse_digest(recorded), snapshot)
    except (OSError, ValueError, RecursionError) as error:
        return f"the skill snapshot {snapshot} could not be checked: {error}"
    return changed and f"the skill snapshot {changed} changed since extraction"


def argument_refusal(argv):
    """Gates 1 and 2 of `launch_plan`: the refusal, or None."""
    if not argv or not argv[0]:
        return Refusal(USAGE)
    if len(argv) < 2:
        return Refusal("supervise: missing <cmd>", USAGE)
    return None


def settled_timeout(issue):
    """Gates 3 to 5 of `launch_plan`: the leaf's timeout (VERI_TIMEOUT, run <issue>'s pin or the default), or a
    `Refusal`."""
    timeout = tunables.read("VERI_TIMEOUT")
    if timeout and (refused := whole_number_refusal("VERI_TIMEOUT", timeout)):
        return refused
    if not timeout and issue:
        top = answered("git", "rev-parse", "--show-toplevel")
        try:
            timeout = leaf_timeout.settled("" if top is None else top, issue) or timeout
        except leaf_timeout.Malformed as bad:
            if bad.not_a_number:
                return Refusal(f"supervise: {bad.path} is not a number: '{bad.text}'")
            return Refusal(f"supervise: {bad.path} must hold a whole number of seconds >= 1: '{bad.text}'")
    return timeout or tunables.default("VERI_TIMEOUT")


def kill_poll_setting():
    """Gate 6 of `launch_plan`: VERI_KILL_POLL, or a `Refusal`."""
    kill_poll, bad = tunables.resolve("VERI_KILL_POLL")
    if bad:
        return Refusal(f"supervise: VERI_KILL_POLL must be {bad[1]}: {bad[0]}")
    return kill_poll


def whole_number_settings():
    """Gates 7 to 9 of `launch_plan`: [VERI_HEARTBEAT, VERI_TOOL_IDLE, VERI_STUCK_RETRIES], or a `Refusal`."""
    numbers = []
    for var in ("VERI_HEARTBEAT", "VERI_TOOL_IDLE", "VERI_STUCK_RETRIES"):
        value = tunables.get(var, unless_empty=True)
        if refused := whole_number_refusal(var, value):
            return refused
        numbers.append(value)
    return numbers


def input_refusal(argv, step, role, leaf_env):
    """Gates 10 to 15 of `launch_plan`: the refusal, or None."""
    name = argv[0]
    if "VERI_STEP" in tunables.environment() and not step:
        return launch_refused(role, leaf_env, name, "VERI_STEP is set but empty")
    if "--step" in argv and argv[argv.index("--step") + 1:][:1] == [""]:
        return launch_refused(role, leaf_env, name, "--step is empty")
    runs_leaf = os.path.basename(argv[1]) == "run-leaf.sh"
    if runs_leaf and len(argv) < 3:
        return launch_refused(role, leaf_env, name, "run-leaf.sh was given no prompt argument")
    if runs_leaf and not os.path.exists(argv[2]):
        return launch_refused(role, leaf_env, name, f"the prompt file {argv[2]} does not exist")
    if runs_leaf and os.path.isfile(argv[2]) and not os.path.getsize(argv[2]):
        return launch_refused(role, leaf_env, name, f"the prompt file {argv[2]} is empty")
    stopfile = run_dir.run_file("", "stop")
    if os.path.isfile(stopfile):
        with open(stopfile) as f:
            if (mode := f.read().strip()) in ("at-leaf", "now"):
                return launch_refused(role, leaf_env, name, f"a stop ({mode}) is pending")
    return None


def evidence_refusal(name, step, issue, exitfile):
    """Gates 16 to 18 of `launch_plan`: the refusal, or None."""
    refusing = f"supervise: refusing to launch {name}: "
    if name.startswith("develop-green") and step and red_awaits_pass(step) and not ci_repair_step(issue, step):
        return Refusal(f"{refusing}step {step} has no verify-red PASS after its latest red leaf", exit_file=exitfile)
    if name.startswith(("verify-red", "verify-green")) and not work_tree_hash():
        return Refusal(f"{refusing}the work-tree hash could not be computed", exit_file=exitfile)
    if name.startswith(("verify-red", "verify-green")) \
            and not ((text := step_text(issue, step) if step else None) is not None and pass_marker_current(text)):
        return Refusal(f"{refusing}step {step or '(unset)'} has no current check-earlier pass marker"
                       " (run tests-frozen.sh check-earlier first)", exit_file=exitfile)
    return None


def owner_refusal(name, ownerfile, exitfile):
    """Gate 19 of `launch_plan`: the refusal, or None."""
    owner = None

    def same_name_alive():
        nonlocal owner
        owner = still_alive_owner(ownerfile)
        return owner is not None and owner[1] == name

    owner_ended(same_name_alive)
    if owner is None:
        return None
    owner_pid, owner_name = owner
    return Refusal(f"supervise: refusing to launch {name}: leaf {owner_name or '?'} (pid {owner_pid})"
                   " is still alive in this worktree", exit_file=exitfile if owner_name != name else None)


def snapshot_refusal(issue, name, role, leaf_env):
    """Gate 20 of `launch_plan`: the refusal, or None."""
    changed = snapshot_change(issue)
    return launch_refused(role, leaf_env, name, changed) if changed else None


def leaf_setup(name):
    """Leaf <name>'s (watched, role, model, environment), read between gates 9 and 10."""
    role = model = ""
    watched = not name.startswith(VERDICT_PREFIX)
    if watched:
        found = leaf_role(name)
        if found is not None:
            role = " ".join(f"{k}={v}" for k, v in found.items())
        model = leaf_model(name)
    skill_commit = answered("git", "-C", HERE, "rev-parse", "HEAD") or tunables.read("VERI_SKILL_COMMIT") or "unknown"
    leaf_env = {**os.environ}
    leaf_env.update(VERI_LEAF_MODEL=model, VERI_SKILL_COMMIT=skill_commit,
                    PYTEST_LEG_LOCK_WAIT_MARKER=os.environ.get("PYTEST_LEG_LOCK_WAIT_MARKER")
                    or full_run_lock.wait_marker(os.getpid()))
    return watched, role, model, leaf_env


def launch_plan(argv):
    """May this leaf launch, and with what settings: a `Launch`, or the first gate's `Refusal`.

    The gates, in the order they are tried (an input tripping two reports the first). Every refusal exits 2;
    "journal" is one `launch-refused` event (name=, reason=), written after `.exit` and before stderr:

    | # | gate                                        | stderr (after `supervise: `)              | `.exit` | journal |
    |---|---------------------------------------------|-------------------------------------------|---------|---------|
    | 1 | no argument, or an empty name               | the usage line alone (no prefix)          | no      | no      |
    | 2 | a name and no command                       | `missing <cmd>`, then the usage line      | no      | no      |
    | 3 | VERI_TIMEOUT set, not a whole number        | `VERI_TIMEOUT is not a number: '<v>'`     | no      | no      |
    | 4 | no VERI_TIMEOUT, VERI_ISSUE set: the run's  | `<pin> is not a number: '<v>'`            | no      | no      |
    |   | timeout pin (`git rev-parse                 |                                           |         |         |
    |   | --show-toplevel` finds it) not a number     |                                           |         |         |
    | 5 | that pin empty or below 1                   | `<pin> must hold a whole number of …`     | no      | no      |
    | 6 | VERI_KILL_POLL invalid                      | `VERI_KILL_POLL must be <rule>: <v>`      | no      | no      |
    | 7 | VERI_HEARTBEAT, 8 VERI_TOOL_IDLE, 9         | `<VAR> is not a number: '<v>'`            | no      | no      |
    |   | VERI_STUCK_RETRIES not a whole number (each |                                           |         |         |
    |   | in that order)                              |                                           |         |         |
    |   | -- then: chdir to the work tree, create .tdd, read the leaf's role and model, `git -C <skill> rev-parse     |
    |   | HEAD`                                                                                                       |
    | 10| VERI_STEP set but empty                     | `refusing to launch <n>: VERI_STEP is …`  | yes     | yes     |
    | 11| `--step` with an empty value                | `refusing to launch <n>: --step is empty` | yes     | yes     |
    | 12| run-leaf.sh with no prompt argument         | `… run-leaf.sh was given no prompt …`     | yes     | yes     |
    | 13| run-leaf.sh, prompt file missing            | `… the prompt file <f> does not exist`    | yes     | yes     |
    | 14| run-leaf.sh, prompt file empty              | `… the prompt file <f> is empty`          | yes     | yes     |
    | 15| `.tdd/stop` holds at-leaf or now            | `… a stop (<mode>) is pending`            | yes     | yes     |
    | 16| develop-green, the step's latest red has no | `… step <s> has no verify-red PASS …`     | yes     | no      |
    |   | verify-red PASS, and the step is no         |                                           |         |         |
    |   | `⟦ci-repair⟧` step                          |                                           |         |         |
    | 17| verify-red/verify-green, work-tree hash not | `… the work-tree hash could not be …`     | yes     | no      |
    |   | computable                                  |                                           |         |         |
    | 18| verify-red/verify-green, no current         | `… step <s> has no current check-earlier …` | yes   | no      |
    |   | check-earlier marker                        |                                           |         |         |
    | 19| `.tdd/leaf.owner` names a live other leaf   | `… leaf <o> (pid <p>) is still alive …`   | yes     | no      |
    |   | (refused at once), or a live leaf of this   | the same                                  | no      | no      |
    |   | same name whose pid outlives the bound      |                                           |         |         |
    |   | (first waited for, up to OWNER_EXIT_WAIT;   |                                           |         |         |
    |   | if it ends within it, the launch goes on)   |                                           |         |         |
    | 20| run from a `veri-snapshot-*` directory      | `… the skill snapshot <file> changed …`   | yes     | yes     |
    |   | whose entry (the marker included) differs   | `… the skill snapshot <s> has no …`       | yes     | yes     |
    |   | from the run's recorded digest, no digest   | `… the skill snapshot <s> could not …`    | yes     | yes     |
    |   | recorded, or unreadable (`snapshot_change`) |                                           |         |         |

    Gates 1-9 change nothing on disk; from gate 10 on the working directory is the work tree.
    """
    if refused := argument_refusal(argv):
        return refused
    issue = tunables.read("VERI_ISSUE")
    timeout = settled_timeout(issue)
    if isinstance(timeout, Refusal):
        return timeout
    kill_poll = kill_poll_setting()
    if isinstance(kill_poll, Refusal):
        return kill_poll
    numbers = whole_number_settings()
    if isinstance(numbers, Refusal):
        return numbers
    heartbeat, tool_idle, retries = numbers
    poll = tunables.read("VERI_POLL", unless_empty="1")
    name = argv[0]
    if top := event.toplevel():
        os.chdir(top)
    tolerated(name, "create", ".tdd", lambda: os.makedirs(".tdd", exist_ok=True))
    log, rcfile, exitfile = (run_dir.run_file("", f"{name}.{ext}") for ext in ("log", "rc", "exit"))
    watched, role, model, leaf_env = leaf_setup(name)
    step = tunables.read("VERI_STEP")
    ownerfile = run_dir.run_file("", "leaf.owner")
    refused = (input_refusal(argv, step, role, leaf_env)
               or evidence_refusal(name, step, issue, exitfile)
               or owner_refusal(name, ownerfile, exitfile)
               or snapshot_refusal(issue, name, role, leaf_env))
    if refused:
        return refused
    return Launch(name, argv[1:], role, model, leaf_env, log, rcfile, exitfile, ownerfile, retries,
                  Watch(watched, timeout, heartbeat, poll, kill_poll, tool_idle))


def retry_command(name, cmd, log):
    """`cmd`, a `run-leaf.sh <prompt-file>` launch, with its prompt file swapped for `.tdd/<name>.retry-prompt`: the
    original prompt plus a note naming the tool call in flight when the last attempt was killed-stuck, so the retry
    does not hang on the same unbounded call again. When the prompt cannot be read or the retry prompt written, it
    warns on stderr and returns `cmd` unchanged, so the retry still runs and its exit is still recorded."""
    tool = log_in_flight_tool(log)
    if not tool or os.path.basename(cmd[0]) != "run-leaf.sh":
        return cmd
    note = (f"Your previous attempt was killed as stuck while this tool call was in flight: "
            f"{tool}. Do not repeat it unbounded: run one test file at a time, time-limited.")
    retry = run_dir.run_file("", f"{name}.retry-prompt")
    try:
        with open(cmd[1]) as f:
            prompt = f.read()
        with open(retry, "w") as f:
            f.write(f"{prompt}\n\n{note}\n")
    except OSError as error:
        print(f"supervise[{name}]: could not write the retry prompt {retry}: {error.strerror}"
              " — retrying with the first attempt's prompt", file=sys.stderr)
        return cmd
    return [cmd[0], retry, *cmd[2:]]


def retry_limits(name, reason, leaf_env, watch):
    """The environment and watch of the retry of an attempt killed for `reason`."""
    if not (reason.startswith("hard timeout") and name.startswith((VERDICT_PREFIX, VERIFY_PREFIX))):
        return leaf_env, watch
    doubled = str(2 * int(watch.timeout, 10))
    return {**leaf_env, "VERI_TIMEOUT": doubled}, watch._replace(timeout=doubled)


def put_tree_back(name, guard):
    """Puts back what a killed attempt changed, when `guard` holds a before-state; False when HEAD could not be."""
    if not isinstance(guard, leaf_tree_guard.Guard):
        return True
    found = guard.changes()
    if isinstance(found, leaf_tree_guard.Changed):
        if not guard.restore(found):
            print(f"supervise[{name}]: HEAD could not be put back — not retrying", file=sys.stderr)
            return False
    elif isinstance(found, leaf_tree_guard.Unreadable):
        guard.restore_unreadable()
    return True


def run_attempts(plan, holder, preexec, guard):
    """Attempts the leaf until one is not killed-stuck, the retries are spent or `guard` cannot put HEAD back;
    the last attempt's `attempt_once` answer."""
    name, role, leaf_env, retries = plan.name, plan.role, plan.leaf_env, plan.retries
    tries = 0
    launch = plan
    while True:
        status, reason, rc, a0 = attempt_once(holder, launch, preexec)
        if status != "killed-stuck":
            break
        preserve_killed_attempt(name, tries + 1, leaf_env)
        if not put_tree_back(name, guard):
            break
        if tries >= int(retries, 10):
            break
        tries += 1
        mark(role, leaf_env, "retry", f"cause={reason}", f"name={name}")
        print(f"supervise[{name}]: retry {tries}/{retries} after killed-stuck", file=sys.stderr)
        command = retry_command(name, plan.cmd, plan.log)
        attempt_env, attempt_watch = retry_limits(name, reason, leaf_env, plan.watch)
        launch = plan._replace(cmd=command, leaf_env=attempt_env, watch=attempt_watch)
    return status, reason, rc, a0


def report_exit(plan, outcome):
    """Says how the leaf ended (stderr, events, its log on stdout, `.exit`) and returns the exit code."""
    name, role, leaf_env = plan.name, plan.role, plan.leaf_env
    status, reason, rc, a0 = outcome
    ec ={"success": 0, "failure": 1, "killed-stuck": 2, "killed-external": 2}[status]
    if rc == "2":
        ec = 2
    secs = awake_seconds() - a0
    if plan.watch.watched:
        sys.stderr.flush()
        harvest_usage.harvest(name, leaf_env)
    print(f"supervise[{name}]: {status}" + (f" — {reason}" if reason else ""), file=sys.stderr)
    sys.stderr.flush()
    if status == "killed-stuck" and name.startswith(VERDICT_PREFIX):
        verify_timeout(name, leaf_env, reason)
    mark(role, leaf_env, "exit", f"status={ec}", *([f"cause={reason}"] if reason else []), f"secs={secs}",
         f"name={name}")
    data = read_log(name, plan.log) or b""
    try:
        sys.stdout.buffer.write(data)
        sys.stdout.flush()
    except BrokenPipeError:
        entry.silence_stdout()
    if number_in(plan.exitfile) is None:
        write_line(plan.exitfile, ec)
    return ec


def main(argv):
    ignored = {sig for sig in TRAPPED if signal.getsignal(sig) is signal.SIG_IGN}
    if signal.SIGINT not in ignored:
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    plan = launch_plan(argv)
    if isinstance(plan, Refusal):
        return plan.perform()
    name, role, leaf_env = plan.name, plan.role, plan.leaf_env
    if plan.watch.watched and not name.startswith("conductor-"):
        started = ps_field("lstart", os.getpid())
        owner = f"{os.getpid()} {name}\n{started}" if started else f"{os.getpid()} {name}"
        tolerated(name, "write", plan.ownerfile, write_line, plan.ownerfile, owner)
    mark(role, leaf_env, "launch", *launch_fields(name, plan.cmd, plan.model))
    pidfile = run_dir.run_file("", f"{name}.pid")
    tolerated(name, "write", pidfile, record, pidfile, os.getpid())
    discard(plan.exitfile)
    production = ProductionSnapshot() if name.startswith(("develop-red", "revise-red")) else None
    guard = leaf_tree_guard.snapshot() if name.startswith((VERDICT_PREFIX, VERIFY_PREFIX)) else None
    holder = LeafHolder()
    preexec = leaf_dispositions(ignored)
    trap(holder, plan, ignored, lambda: drop_records(role, leaf_env, name))
    outcome = run_attempts(plan, holder, preexec, guard)
    if production is not None:
        for path in production.restore():
            mark(role, leaf_env, "production-file-restored", f"name={name}", f"file={path}")
    drop_records(role, leaf_env, name)
    return report_exit(plan, outcome)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
