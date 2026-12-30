"""supervise.sh's watchdog, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import signal
import subprocess
import sys
import time  # noqa: F401

import entry
import event
import green_record
import harvest_usage
import launch_gates
import leaf_tree_guard
import leaf_watch
import preserve_attempt
import run_dir
import tunables
from awake_clock import awake_seconds
from extract_result import extract
from leaf_log import result_records
from leaf_role import leaf_role
from pid_file import number_in, ps_field, record
from process_tree import captured, end_seen, kill_tree
from production_snapshot import ProductionSnapshot

# A refused launch exits 2, writes one `launch-refused` event (name=, reason=) naming the leaf and
# starts no leaf. Causes: a run-leaf.sh launch whose prompt file is missing or empty, a run-leaf.sh
# launch with no prompt argument, VERI_STEP set but empty, an empty --step value, and a pending
# .tdd/stop of at-leaf or now.
USAGE = "usage: supervise.sh <name> <cmd> [args...]"
VERIFY_PREFIX = "verify-"


class LeafHolder:
    """What the trap reads to answer a signal: the leaf last started, whether one is being started now, and the
    signal that arrived while it was, raised once the leaf exists so the trap can kill it."""

    def __init__(self):
        self.leaf = None
        self.launching = False
        self.held = None
        self.seen = {}


def discard(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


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


def verify_timeout(name, env, reason):
    """A `verdict-<phase>` supervision killed-stuck after its retry budget writes the verdict event `verify.sh` writes
    for its own `verify-<phase>` leaf's kill, `cause=verify-timeout`, under that leaf's role (#5149): both supervisors
    get the same VERI_TIMEOUT and this outer one starts first, so it fires first and kills the whole process group,
    `verify.sh` with it, before `verify.sh` can write the event."""
    role = leaf_role(VERIFY_PREFIX + name.removeprefix(launch_gates.VERDICT_PREFIX))
    launch_gates.mark(" ".join(f"{k}={v}" for k, v in role.items()), env, "verdict", "verdict=malformed",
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


def clear_last_attempt(launch):
    name, log, rcfile = launch.name, launch.log, launch.rcfile
    waitfile = launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]
    launch_gates.tolerated(name, "remove", rcfile, discard, rcfile)
    launch_gates.tolerated(name, "truncate", log, truncate, log)
    launch_gates.tolerated(name, "remove", waitfile, discard, waitfile)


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
    t0 = leaf_watch.now()
    a0 = awake_seconds()
    deadline = a0 + int(launch.watch.timeout, 10)
    inherited = launch.leaf_env.get("VERI_LEAF_DEADLINE")
    outer = None if inherited is None else entry.whole_number(inherited, 0)
    if outer is not None:
        deadline = min(deadline, outer)
    leaf_env = {**launch.leaf_env, "VERI_LEAF_DEADLINE": str(deadline)}
    return start_leaf(holder, launch._replace(leaf_env=leaf_env), preexec), t0, a0


def settle_outcome(holder, launch, leaf, status, reason):
    """Reaps the leaf and ends what it started; (status, reason), a stuck leaf's written result outranks the kill."""
    leaf.wait()
    end_seen(holder.seen, launch.watch.kill_poll)
    waitfile = launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]
    launch_gates.tolerated(launch.name, "remove", waitfile, discard, waitfile)
    if status == "killed-stuck":
        outcome = recover_finished_leaf(launch.name, launch.log, reason)
        if outcome is not None:
            return outcome, ""
    return status, reason


def attempt_once(holder, launch, preexec):
    leaf, t0, a0 = start_attempt(holder, launch, preexec)
    waitfile = launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]
    alive_every = tunables.run_alive_interval()
    clocks = leaf_watch.Clocks(launch.log, waitfile, launch.watch, t0, a0)
    status, reason, rc = leaf_watch.watch_leaf(holder, launch, leaf, clocks, alive_every)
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
        launch_gates.write_line(exitfile, 2)
        os._exit(2)

    for sig in TRAPPED:
        if sig not in ignored:
            signal.signal(sig, on_signal)


def retry_command(name, cmd, log):
    """`cmd`, a `run-leaf.sh <prompt-file>` launch, with its prompt file swapped for `.tdd/<name>.retry-prompt`: the
    original prompt plus a note naming the tool call in flight when the last attempt was killed-stuck, so the retry
    does not hang on the same unbounded call again. When the prompt cannot be read or the retry prompt written, it
    warns on stderr and returns `cmd` unchanged, so the retry still runs and its exit is still recorded."""
    tool = leaf_watch.log_in_flight_tool(log)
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
    if not (reason.startswith("hard timeout") and name.startswith((launch_gates.VERDICT_PREFIX, VERIFY_PREFIX))):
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
        launch_gates.mark(role, leaf_env, "retry", f"cause={reason}", f"name={name}")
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
    if status == "killed-stuck" and name.startswith(launch_gates.VERDICT_PREFIX):
        verify_timeout(name, leaf_env, reason)
    launch_gates.mark(role, leaf_env, "exit", f"status={ec}", *([f"cause={reason}"] if reason else []),
                      f"secs={secs}", f"name={name}")
    data = read_log(name, plan.log) or b""
    try:
        sys.stdout.buffer.write(data)
        sys.stdout.flush()
    except BrokenPipeError:
        entry.silence_stdout()
    if number_in(plan.exitfile) is None:
        launch_gates.write_line(plan.exitfile, ec)
    return ec


def main(argv):
    ignored = {sig for sig in TRAPPED if signal.getsignal(sig) is signal.SIG_IGN}
    if signal.SIGINT not in ignored:
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    plan = launch_gates.launch_plan(argv)
    if isinstance(plan, launch_gates.Refusal):
        return plan.perform()
    name, role, leaf_env = plan.name, plan.role, plan.leaf_env
    if plan.watch.watched and not name.startswith("conductor-"):
        started = ps_field("lstart", os.getpid())
        owner = f"{os.getpid()} {name}\n{started}" if started else f"{os.getpid()} {name}"
        launch_gates.tolerated(name, "write", plan.ownerfile, launch_gates.write_line, plan.ownerfile, owner)
    launch_gates.mark(role, leaf_env, "launch", *launch_fields(name, plan.cmd, plan.model))
    pidfile = run_dir.run_file("", f"{name}.pid")
    launch_gates.tolerated(name, "write", pidfile, record, pidfile, os.getpid())
    discard(plan.exitfile)
    production = ProductionSnapshot() if name.startswith(("develop-red", "revise-red")) else None
    guard = leaf_tree_guard.snapshot() if name.startswith((launch_gates.VERDICT_PREFIX, VERIFY_PREFIX)) else None
    holder = LeafHolder()
    preexec = leaf_dispositions(ignored)
    trap(holder, plan, ignored, lambda: drop_records(role, leaf_env, name))
    outcome = run_attempts(plan, holder, preexec, guard)
    if production is not None:
        for path in production.restore():
            launch_gates.mark(role, leaf_env, "production-file-restored", f"name={name}", f"file={path}")
    drop_records(role, leaf_env, name)
    return report_exit(plan, outcome)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
