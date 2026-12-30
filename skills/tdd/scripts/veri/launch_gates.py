"""Whether a leaf may launch: `launch_plan` and its gates, answering a `Launch` or a `Refusal`."""
import os
import sys
from typing import NamedTuple

import entry
import event
import event_log
import full_run_lock
import launch_evidence
import leaf_timeout
import leaf_watch
import paths
import pinned_scripts
import run_dir
import run_pins
import tree_digest
import tunables
from frozen_record import pass_marker_current, work_tree_hash
from leaf_alive import ends_in_time, live_leaf
from leaf_model import leaf_model
from leaf_role import leaf_role
from ledger import carries_mark, ledger_steps, step_at, trailing_markers
from process_tree import answered

HERE = paths.scripts_of(__file__)

USAGE = "usage: supervise.sh <name> <cmd> [args...]"
VERDICT_PREFIX = "verdict-"


def write_line(path, value):
    with open(path, "w") as f:
        f.write(f"{value}\n")


def tolerated(name, action, path, op, *args):
    try:
        op(*args)
    except OSError as error:
        print(f"supervise[{name}]: could not {action} {path}: {error.strerror}", file=sys.stderr)


def mark(role, env, *fields):
    if not role:
        return
    pairs = dict(pair.split("=", 1) for pair in role.split())
    event.mark_at(event.RunPlace("", event.context(dict(env, **pairs))), fields[0], fields[1:])


class Refusal:
    """A launch the gates refused: its stderr lines, and the side effects `perform` makes before printing them.

    `exit_file` is the `.exit` path that gets `2`, or None; `journal` the `(role, env, fields)` of the one event
    `mark` writes, or None. Every refusal exits 2.
    """
    __slots__ = ("lines", "exit_file", "journal")
    code = 2

    def __init__(self, *lines, exit_file=None, journal=None):
        self.lines, self.exit_file, self.journal = lines, exit_file, journal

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
    watch: leaf_watch.Watch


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
    if name.startswith("develop-green") and step and launch_evidence.red_unpassed(step) \
            and not ci_repair_step(issue, step):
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
        owner = live_leaf(ownerfile)
        return owner is not None and owner[1] == name

    ends_in_time(same_name_alive)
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
    poll = leaf_watch.poll_setting()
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
                  leaf_watch.Watch(watched, timeout, heartbeat, poll, kill_poll, tool_idle))
