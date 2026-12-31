"""event.sh's mark, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import dataclasses
import errno
import os
import shutil
import subprocess
import sys
import time

import entry
import event_table
import journal_files
import run_dir
import run_mirror
import tunables
from event_fields import done_fields, escape, journal_marks, structural_pass_refusal

USAGE = "usage: event.sh <event> [key=value …]\n".encode()
ISSUE = b"issue"
CONTEXT = ((ISSUE, b"VERI_ISSUE"), (b"actor", b"VERI_ACTOR"), (b"phase", b"VERI_PHASE"),
           (b"step", b"VERI_STEP"), (b"event", None), (b"attempt", b"VERI_ATTEMPT"),
           (b"skill_commit", b"VERI_SKILL_COMMIT"))
DOT_GIT = ".git"


def run_program(path):
    try:
        return subprocess.run([path], stdout=subprocess.PIPE)
    except OSError as error:
        # hazard: a shell runs an executable with no #! line as a script; exec refuses it with ENOEXEC.
        if error.errno != errno.ENOEXEC:
            raise
        return subprocess.run(["/bin/sh", path], stdout=subprocess.PIPE)


def run_clock(clock):
    path = shutil.which(clock) or clock
    try:
        return run_program(path)
    except (FileNotFoundError, PermissionError):
        return None


def toplevel():
    here = os.getcwd()
    while True:
        if os.path.exists(os.path.join(here, DOT_GIT)):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            return ""
        here = parent


def line(args, context, ts, awake):
    fields = [(key, context.get(key, b"") if name else args[0]) for key, name in CONTEXT]
    fields += [arg.partition(b"=")[::2] for arg in args[1:]]
    text = b'{"ts": %d, "awake": ' % ts + awake
    for key, value in fields:
        text += b', "' + escape(key) + b'": "' + escape(value) + b'"'
    return text + b"}\n"


def awake_reading():
    clock = tunables.read_bytes("VERI_AWAKE_CLOCK")
    if clock:
        result = run_clock(os.fsdecode(clock))
        if result is None:
            return 2
        if result.returncode != 0:
            return result.returncode if 0 < result.returncode <= 3 else 2
        awake = result.stdout.rstrip(b"\n")
    else:
        awake = b"%d" % time.clock_gettime(getattr(time, "CLOCK_UPTIME_RAW", time.CLOCK_MONOTONIC))
    return awake


def write_metrics(top, issue, journal, run=True):
    """Rewrite `<issue>.metrics.json` beside the journal with `metrics.sh <issue> --json`'s object of the journal, read
    with `top` as its run directory, or alone when not `run` (no events file of `top`'s to read). A failure to compute
    or write it is one stderr line, never the event's: telemetry never bails a run."""
    target = journal.removesuffix(".jsonl") + ".metrics.json"
    try:
        import metrics
        read = metrics.Journal(issue, journal, run_dir.ledger(top, issue), top if run else None)
        metrics.publish(target, read)
    except Exception as exc:
        sys.stderr.write("event: cannot write metrics file %s: %s\n" % (target, " ".join(str(exc).split())))


def preload_metrics():
    """Load `metrics` now, so a later event runs the code on disk at this call; a failure is left to that event."""
    with contextlib.suppress(Exception):
        import metrics  # noqa: F401


def strict_refusal(args, context=None):
    """Under VERI_EVENT_STRICT=1, why veri/event_table.py does not allow this event and its values (the run context's
    `context` included), or None."""
    context = context or {}
    name = os.fsdecode(args[0])
    if name not in event_table.EVENTS:
        return ("event.sh: VERI_EVENT_STRICT=1 refuses event %s, which veri/event_table.py does not hold; declare it "
                "with the line  %s" % (name, event_table.declaring(name, None)))
    for arg in args[1:]:
        key = os.fsdecode(arg.partition(b"=")[0])
        if key not in event_table.keys(name):
            return ("event.sh: VERI_EVENT_STRICT=1 refuses event %s key %s, which veri/event_table.py does not "
                    "declare for it; declare it with the line  %s" % (name, key, event_table.declaring(name, key)))
    missing = sorted(event_table.required(name) - {os.fsdecode(arg.partition(b"=")[0]) for arg in args[1:]})
    if missing:
        return ("event.sh: VERI_EVENT_STRICT=1 refuses event %s without its required key %s (veri/event_table.py)"
                % (name, missing[0]))
    pairs = [(None, os.fsdecode(key), os.fsdecode(context.get(key, b""))) for key, source in CONTEXT if source]
    pairs += [(name, os.fsdecode(key), os.fsdecode(value))
              for key, _, value in (arg.partition(b"=") for arg in args[1:])]
    for owner, key, value in pairs:
        if not event_table.valid(owner, key, value):
            return ("event.sh: VERI_EVENT_STRICT=1 refuses event %s key %s value %r, which its declared format %s"
                    " (veri/event_table.py) does not accept; fix the value, or the format in the line  %s"
                    % (name, key, value, event_table.stated(owner, key), event_table.declaring(owner, None)))
    return None


def arguments_refused(args, context):
    """Whether the event's arguments are refused, the reason written to stderr."""
    if not args[0]:
        sys.stderr.buffer.write(USAGE)
        return True
    if args[0] == b"structural-pass":
        refusal = structural_pass_refusal(args[1:])
        if refusal:
            sys.stderr.buffer.write(refusal + b"\n")
            return True
    refusal = strict_refusal(args, context) if tunables.read("VERI_EVENT_STRICT") == "1" else None
    if refusal:
        sys.stderr.write(refusal + "\n")
        return True
    return False


def main_working_tree(top):
    """Whether `top` is a main working tree: its git directory holds a `config`, as a linked worktree's never does."""
    return os.path.isfile(os.path.join(run_dir.gitdir_of(top), "config"))


@dataclasses.dataclass(frozen=True)
class RunPlace:
    directory: object
    context: dict
    journal_only_on_main: bool = False


@dataclasses.dataclass(frozen=True)
class AppendedLine:
    top: str
    context: dict
    event: bytes
    ts: int


def publish_line(appended, journal, run):
    top, context, event, ts = appended.top, appended.context, appended.event, appended.ts
    METRICS_EVENTS = (b"exit", b"step-done", b"bail", b"done", b"stage-end")
    if journal and (event in METRICS_EVENTS or (event, context.get(b"actor")) == (b"usage", b"conductor")):
        write_metrics(top, os.fsdecode(context[ISSUE]), journal, run=run)
        run_mirror.replace_run_record(top, os.fsdecode(context[ISSUE]), ts, event)
    elif journal and event in (b"run-alive", b"conductor-turn"):
        run_mirror.replace_run_record(top, os.fsdecode(context[ISSUE]), ts, event)
    run_mirror.state_labels(event, tunables.read("VERI_STATE_LABEL_ISSUE"))


def append_at(place, event, fields=(), ts=None):
    """Append the event's line to `<directory>/.tdd/events.jsonl` (the cwd's toplevel when `directory` is empty) and to
    its issue's journal. With `journal_only_on_main` and that directory a main working tree, the journal alone: a
    merge-time stage never dirties the main clone, whose `.tdd/events.jsonl` a target may track; no issue, nowhere."""
    directory, journal_only_on_main = place.directory, place.journal_only_on_main
    args = [os.fsencode(event)] + [os.fsencode(field) for field in fields]
    context = {os.fsencode(key): os.fsencode(value) for key, value in place.context.items()}
    if arguments_refused(args, context):
        return 2
    top =os.fspath(directory) or toplevel()
    tdd = os.path.join(top, ".tdd")
    local = not (journal_only_on_main and main_working_tree(top))
    if local:
        os.makedirs(tdd, exist_ok=True)
    ts = int(time.time()) if ts is None else ts
    awake = awake_reading()
    if isinstance(awake, int):
        return awake
    if args[0] in (b"done", b"metrics-cut"):
        args += done_fields(tdd + "/events.jsonl", ts, awake.decode())
    text = line(args, context, ts, awake)
    if local:
        journal_files.append_once(tdd + "/events.jsonl", text)
    journal = journal_files.write_journal(top, context, text)
    publish_line(AppendedLine(top, context, args[0], ts), journal, run=local)
    return 0


def context(environ):
    return {os.fsdecode(key): environ.get(os.fsdecode(name), "") for key, name in CONTEXT if name}


def mark_at(place, event, fields=(), ts=None):
    try:
        return append_at(place, event, fields, ts)
    except Exception as exc:
        sys.stderr.flush()
        os.write(2, entry.refusal(main, exc).encode())
        return 2
    finally:
        sys.stderr.flush()


@dataclasses.dataclass(frozen=True)
class Release:
    tag: str = ""
    message: str = ""


def record_merged(directory, issue, pr, release=Release()):
    journal = journal_files.journal_path(os.fspath(directory) or toplevel(), str(issue))
    if any(m.get("event") == "merged" and m.get("pr") == pr for m in (journal_marks(journal) if journal else [])):
        return 0
    place = RunPlace(directory, {"issue": str(issue)})
    return mark_at(place, "merged", ["pr=" + pr, "tag=" + release.tag, "message=" + release.message])


def stage_mark(place, name, fields):
    """`mark_at`, and a SystemExit it lets through (append_once's short write exits 2) kept from ending the stage's
    caller: inside `stage`'s finally it would replace the body's exit code. Its stderr line is already written."""
    try:
        mark_at(place, name, fields)
    except SystemExit:
        pass


def stage(name, body, place=RunPlace("", None)):
    """Run `body()`, which returns an exit code, as stage `name` (D13): `stage-start stage=<name>` before it and
    `stage-end stage=<name> status=<code> secs=<whole seconds>` after it, on every exit; a body that raises ends its
    stage with status 2 and its error is raised on, and so does a code outside the four exit codes (a script's 4, git's
    128): no answer could be obtained, the code itself returned unchanged. Each line goes through `mark_at`, so a line
    that cannot be written is one stderr line and never changes what the body returns: telemetry never bails a run.
    With no context (None), the environment's, its issue `VERI_STATE_LABEL_ISSUE` when `VERI_ISSUE` is unset: the
    conductor exports that to every command it runs, so a script's stage reaches its issue's journal. A directory with
    no `.tdd/` runs the body unmarked: a stage never creates it, as its absence is state a body may read (wait-ci.sh's
    marks). `place.journal_only_on_main` (the merge-time stages: ci-wait, release, rebase, merge) writes both lines to
    the issue's journal alone when the directory is a main working tree (`append_at`), never to its
    `.tdd/events.jsonl`."""
    if not os.path.isdir(os.path.join(os.fspath(place.directory) or toplevel(), ".tdd")):
        return body()
    if place.context is None:
        run_context = context(os.environ)
        run_context["issue"] = run_context["issue"] or tunables.read("VERI_STATE_LABEL_ISSUE")
        place = dataclasses.replace(place, context=run_context)
    stage_mark(place, "stage-start", ["stage=" + name])
    began = time.monotonic()
    status = 2
    try:
        status = body()
        return status
    finally:
        stage_mark(place, "stage-end",
                   ["stage=" + name, "status=%d" % (status if status in (0, 1, 2, 3) else 2),
                    "secs=%d" % (time.monotonic() - began)])


def main(argv):
    if not argv:
        sys.stderr.buffer.write(USAGE)
        return 2
    context = {key: tunables.read_bytes(name) for key, name in CONTEXT if name}
    context[ISSUE] = context[ISSUE] or tunables.read_bytes("VERI_STATE_LABEL_ISSUE")
    if os.fsdecode(argv[0]) == "merged":
        fields = dict(os.fsdecode(a).partition("=")[::2] for a in argv[1:])
        return record_merged("", os.fsdecode(context[ISSUE]), fields["pr"])
    return append_at(RunPlace("", context), argv[0], argv[1:])


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
