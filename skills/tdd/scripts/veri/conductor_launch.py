"""The conductor's launch through its exit: its prompt, environment, token file, relay and what follows."""
# hazard: run-conductor's python3 may be one it refuses, so nothing here may need more than Python 3.9.
import collections
import contextlib
import functools
import glob
import hashlib
import io
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading

import conductor_common
import event
import github
import harvest_usage
import journal_files
import leaf_launch_env
import leg_tmpdir
import metrics_sessions
import pid_file as pids
import pinned_scripts
import redaction
import requirements
import run_dir
import run_leaf
import run_mirror
import run_pins
import tunables
from conductor_relay import relay
from context_limits import context_limits
from issue_thread import closed, run_worktree, verdict_posted
from session_env import strip_session_env
from skill_pin import carried_record

BASELINE_TMPDIR = "VERI_BASELINE_TMPDIR"
TURN_WAIT_SECONDS = 10


def restore_carried_timeout(issue):
    """Write the run's timeout pin (in its worktree, where run_pins.settled_timeout reads it) from the one origin's
    refs/veri/runs/<issue> carries, when the run has none of its own; a carried value settled() would refuse is named in
    one stderr line and ignored, so the run settles its timeout as a fresh one does."""
    pin = run_pins.timeout_pin_path(run_worktree(issue), issue)
    if os.path.lexists(pin):
        return
    carried = carried_record(issue, "issue-%s-timeout" % issue)
    if carried is None:
        return
    if not run_pins.valid_timeout_pin(carried):
        sys.stderr.write("run-conductor: the carried issue-%s-timeout holds '%s', not a whole number of seconds >= 1"
                         " — ignored\n" % (issue, " ".join(carried.split())))
        return
    os.makedirs(os.path.dirname(pin), exist_ok=True)
    with open(pin, "w") as out:
        out.write(carried.rstrip("\n") + "\n")


def pinned_tmpdir():
    return leg_tmpdir.PINNED_TMPDIR


def prompt(base, issue, commit):
    skill_file = os.path.join(base, "SKILL.md")
    try:
        with open(skill_file, "rb") as skill:
            text = skill.read().rstrip(b"\n")
    except OSError:
        sys.stderr.write("run-conductor: cannot read '%s'\n" % skill_file)
        return None
    text += ("\n\nBase directory for this skill: %s\n" % base).encode()
    if commit is not None:
        text += ("\nPinned skill commit (name it in the plan comment): %s\n" % commit).encode()
    budget = tunables.read("REVISE_BUDGET")
    if budget:
        text += ("\nREVISE_BUDGET=%s\n" % budget).encode()
    return text + ("\nSolve issue #%s by the procedure above.\n" % issue).encode()


def conductor_model():
    return tunables.get("VERI_MODEL_CONDUCTOR", unless_empty=True)


def row_ids_accepted(issue):
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            body = github.gh_issue_view(issue, "body")
    except github.NoAnswer:
        sys.stderr.write("run-conductor.sh: issue body unavailable, Requirements row IDs unchecked\n")
        return True
    bad = requirements.malformed_row_id(body.split("\n"))
    if bad is None:
        return True
    sys.stderr.write("run-conductor.sh: Requirement row ID is none of <prefix><digits>, <prefix><next>"
                     " or <prefix><digits><letters><reword>: %s\n" % bad)
    return False


def launch(base, issue, commit, claim=None, **exports):
    if not row_ids_accepted(issue):
        return 2
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            title = github.gh_issue_view(issue, "title").rstrip("\n")
    except github.NoAnswer:
        title = ""
    text = prompt(base, issue, commit)
    if text is None:
        return 2
    run_state = os.path.join(event.toplevel(), ".tdd")
    os.makedirs(run_state, exist_ok=True)
    sweep_dead_runs(run_state)
    run_tmp = make_run_tmp(issue)
    try:
        with open(run_dir.issue_file(event.toplevel(), issue, "-tmpdir-skill-commit"), "w") as record:
            record.write("%s %d\n" % (run_tmp, os.getpid()))
        run_pins.write_conductor_model(event.toplevel(), issue, conductor_model())
        run_pins.write_launch_env(event.toplevel(), issue, tunables.environment())
        env = run_environment(issue, run_tmp, exports)
        try:
            return conduct(text, issue, env, Start(claim, title))
        finally:
            if BASELINE_TMPDIR in env:
                shutil.rmtree(env[BASELINE_TMPDIR])
    finally:
        shutil.rmtree(run_tmp, ignore_errors=True)


def make_run_tmp(issue):
    run_tmp = tempfile.mkdtemp(prefix="veri-run-%s-" % issue)
    if pinned_scripts.cloud_root():
        os.chown(run_tmp, run_leaf.CLOUD_UID, run_leaf.CLOUD_UID)
    return run_tmp


def run_environment(issue, run_tmp, exports):
    env = tunables.with_values(**dict(exports, VERI_STATE_LABEL_ISSUE=issue), TMPDIR=run_tmp)
    if pinned_scripts.cloud_root():
        pinned_scripts.trust(env, [event.toplevel(), run_worktree(issue)])
        env[BASELINE_TMPDIR] = tempfile.mkdtemp(prefix=os.path.basename(run_tmp) + "-")
    return env


def remove_dead_run_directories(parent, leaf):
    for name in os.listdir(parent):
        if name == leaf or name.startswith(leaf + "-"):
            shutil.rmtree(os.path.join(parent, name), ignore_errors=True)


def sweep_dead_runs(run_state):
    for name in glob.glob(os.path.join(run_state, "issue-*-tmpdir-skill-commit")):
        try:
            with open(name) as record:
                directory, pid = record.read().split()
            pid = int(pid)
        except (OSError, ValueError):
            sys.stderr.write("run-conductor: cannot read '%s'; leaving its directory alone\n" % name)
            continue
        try:
            os.kill(pid, 0)
        except PermissionError:
            continue
        except ProcessLookupError:
            parent, leaf = os.path.split(os.path.realpath(directory))
            if parent == os.path.realpath(tempfile.gettempdir()) and leaf.startswith("veri-run-"):
                remove_dead_run_directories(parent, leaf)


Collectors = collections.namedtuple("Collectors", "unread results records first_turn take_turn",
                                    defaults=(lambda record: None,))
Start = collections.namedtuple("Start", "claim title", defaults=(None, ""))
Relaying = collections.namedtuple("Relaying", "start binary collectors")


def prepare_environment(env, issue):
    strip_session_env(env)
    env.pop("VERI_NEW_SKILL", None)
    env.pop("FORCE_PROMPT_CACHING_5M", None)
    env.pop("VERI_EVENT_STRICT", None)
    env["SHELL"] = env["CLAUDE_CODE_SHELL"] = shutil.which("bash")
    token = leaf_launch_env.cloud_oauth_token(env)
    if token is not None:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    if env.get("VERI_OAUTH_TOKEN"):
        env[redaction.OAUTH_TOKEN_FILE] = write_token_file(issue, env.pop("VERI_OAUTH_TOKEN"))


def token_file_path(issue):
    repository = hashlib.sha256(os.fsencode(event.toplevel())).hexdigest()[:16]
    return os.path.join(journal_files.veri_home(), "tokens", repository, "oauth-token-%s" % issue)


def remove_token_file(issue):
    with contextlib.suppress(FileNotFoundError):
        os.remove(token_file_path(issue))


@contextlib.contextmanager
def token_file_removed_on_error(issue):
    try:
        yield
    except BaseException:
        remove_token_file(issue)
        raise


def exit_on_sigterm(*_):
    sys.exit(128 + signal.SIGTERM)


def write_token_file(issue, token):
    path = token_file_path(issue)
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    os.chmod(directory, 0o700)
    with open(path, "w", opener=lambda name, flags: os.open(name, flags, 0o600)) as token_file:
        os.fchmod(token_file.fileno(), 0o600)
        token_file.write(token)
    return path


def install_handlers(collectors, terminated):
    return {sig: signal.signal(sig, handler) for sig, handler in (
        (signal.SIGPIPE, lambda *_: collectors.unread.append(True)),
        (signal.SIGTERM, lambda *_: terminated.append(True)),
        (signal.SIGINT, lambda *_: None),
        (signal.SIGHUP, lambda *_: None))}


def journal_turn(issue, logs, record):
    if "session_id" in record and os.path.isdir(run_worktree(issue)):
        log = logs[record["session_id"]]
        turns = log.opened["turns"]
        log.take_assistant(record)
        if log.opened["turns"] == turns:
            return
        place = event.RunPlace(run_worktree(issue),
                               event.context({"VERI_ISSUE": issue, "VERI_ACTOR": "conductor"}))
        with contextlib.suppress(SystemExit):
            event.mark_at(place, "conductor-turn", ["session=%s" % record["session_id"],
                                                    "num_turns=%d" % log.opened["turns"],
                                                    "total_cost_usd=%s" % log.opened["cost"]])


def write_after(earlier, abandoned, write):
    for writer in earlier:
        writer.join()
    if not abandoned.is_set():
        write()


def start_writer(latest, abandoned, write):
    writer = threading.Thread(target=write_after, args=(latest[:], abandoned, write))
    writer.start()
    latest[:] = [writer]


def launch_and_relay(text, issue, env, relaying):
    (claim, _), _, collectors = relaying
    with token_file_removed_on_error(issue):
        read_end, write_end = os.pipe()
        sys.stdout.flush()
        terminal = os.dup(1)
        reader = threading.Thread(target=relay, args=(os.fdopen(read_end, "rb"), terminal, collectors),
                                  daemon=True)
        reader.start()
        os.dup2(write_end, 1)
        recorded_read, recorded_write = os.pipe()
    try:
        pid_file = conductor_common.pid_file_path(issue)
        os.makedirs(os.path.dirname(pid_file), exist_ok=True)
        if claim is not None:
            claim.keep_directories()

        return launch_claude(issue, relaying, recorded_write, input=text, env=env)
    finally:
        remove_token_file(issue)
        release_pid_file(recorded_read, recorded_write, pid_file, claim)
        restore_stdout(terminal, write_end, reader)


def launch_claude(issue, relaying, recorded_write, **streams):
    (_, title), binary, _ = relaying

    def record_pid():
        recorded = pids.record(conductor_common.pid_file_path(issue), os.getpid())
        os.write(recorded_write, recorded.encode())
        event.mark_at(event.RunPlace(run_worktree(issue), event.context(tunables.with_values(VERI_ISSUE=issue))),
                   "conductor-start", ["pid=%d" % os.getpid(), "started=%s" % recorded.split("\n")[1],
                                       "title=%s" % title])
    return subprocess.run([binary, "-p", "--output-format", "stream-json",
                           "--verbose"] + context_limits() + [
                           "--tools", "Bash,Read,Edit,Write",
                           "--exclude-dynamic-system-prompt-sections",
                           "--permission-mode", "bypassPermissions", "--model",
                           conductor_model()],
                          preexec_fn=record_pid, **streams).returncode


def release_pid_file(recorded_read, recorded_write, pid_file, claim):
    os.close(recorded_write)
    with os.fdopen(recorded_read, "rb") as recorded:
        ours = recorded.read()
    if ours and claim is not None:
        claim.hand_off()
    try:
        with open(pid_file, "rb") as handle:
            if handle.read() == ours:
                os.remove(pid_file)
    except FileNotFoundError:
        pass


def restore_stdout(terminal, write_end, reader):
    os.dup2(terminal, 1)
    os.close(write_end)
    reader.join()
    os.close(terminal)


def handle_verdict(issue, result):
    posted = verdict_posted(issue) if result is not None and not closed(issue) else True
    if posted is None:
        sys.stderr.write("run-conductor: no answer reading the comments of issue #%s; no needs-user bail written\n"
                         % issue)
        return 2
    if not posted and os.path.isdir(run_worktree(issue)):
        if event.mark_at(event.RunPlace(run_worktree(issue), event.context(tunables.with_values(VERI_ISSUE=issue))),
                      "bail", ["cause=needs-user"]) != 0:
            return 2
        run_mirror.state_labels(b"bail", issue)
        paragraphs = [p for p in result.split("\n\n") if p.strip()]
        quoted = "\n".join("> " + line for line in (paragraphs[-1] if paragraphs else "").strip().splitlines())
        try:
            github.gh_issue_comment(
                issue, github.published("needs-user: the conductor stopped without a verdict.\n\n" + quoted))
        except github.NoAnswer:
            sys.stderr.write("run-conductor: needs-user comment on issue #%s was refused by GitHub\n" % issue)
    return None


def conduct(text, issue, env, start=None):
    latest_writer, abandoned = [], threading.Event()
    take_turn = functools.partial(journal_turn, issue, collections.defaultdict(metrics_sessions.ConductorLog))
    collectors = Collectors([], [], [], [], lambda record: start_writer(
        latest_writer, abandoned, functools.partial(take_turn, record)))
    terminated = []
    with token_file_removed_on_error(issue):
        unhandled = signal.signal(signal.SIGTERM, exit_on_sigterm)
        unhandled_hangup = signal.signal(signal.SIGHUP, lambda *_: None)
        prepare_environment(env, issue)
        binary = tunables.claude_bin()
        run_mirror.state_labels(b"start", env.get("VERI_STATE_LABEL_ISSUE"))
        previous = install_handlers(collectors, terminated)
        previous[signal.SIGTERM], previous[signal.SIGHUP] = unhandled, unhandled_hangup
    try:
        code = launch_and_relay(text, issue, env, Relaying(start or Start(), binary, collectors))
        for writer in latest_writer:
            writer.join(TURN_WAIT_SECONDS)
        abandoned.set()
        record_conductor_usage(issue, collectors.records, collectors.first_turn)
    except FileNotFoundError:
        sys.stderr.write("run-conductor: %s: command not found\n" % binary)
        code = 127
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    return exit_status(issue, code, collectors, terminated)


def exit_status(issue, code, collectors, terminated):
    if terminated:
        return 128 + signal.SIGTERM
    if not past_preflight(issue):
        try:
            os.remove(conductor_common.record_path(issue))
        except FileNotFoundError:
            pass
    if code < 0:
        return 128 - code
    if code == 0:
        failed = handle_verdict(issue, collectors.results[-1] if collectors.results else None)
        if failed is not None:
            return failed
    return 141 if code == 0 and collectors.unread else code


def record_conductor_usage(issue, records, first_turn):
    if records and "usage" in records[-1] and os.path.isdir(run_worktree(issue)):
        with contextlib.suppress(SystemExit):
            place = event.RunPlace(run_worktree(issue),
                                   event.context({"VERI_ISSUE": issue, "VERI_ACTOR": "conductor"}))
            pairs = harvest_usage.usage_pairs(records[-1])
            for key in ("cache_read_input_tokens", "cache_creation_input_tokens"):
                if first_turn and key in first_turn[0]:
                    pairs.append("first_turn_%s=%s" % (key, first_turn[0][key]))
            if "session_id" in records[-1]:
                pairs.append("session=%s" % records[-1]["session_id"])
            event.mark_at(place, "usage", pairs)


def past_preflight(issue):
    if conductor_common.is_registered_worktree(issue):
        return True
    branches = subprocess.run(["git", "for-each-ref", "--format=%(refname)", "refs/heads/tdd/%s-*" % issue],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return bool(branches.stdout.rstrip("\n"))
