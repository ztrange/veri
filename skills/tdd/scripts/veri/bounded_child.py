"""Child processes run under a time limit, and the whole-number tunable that states a limit."""
import contextlib
import os
import signal
import subprocess
import sys

import entry
import gh_call_log
import tunables
from gh_argv_redaction import redacted_argv
from github_refusal import NoAnswer
from redaction import redact


def wait_seconds(name, least):
    raw = tunables.get(name)
    value = entry.whole_number(raw, least)
    if value is None:
        print("%s: invalid value %r" % (name, raw), file=sys.stderr)
        raise NoAnswer("")
    return value


def bounded(argv, run=None, **kwargs):
    """(run or subprocess.run)(argv, **kwargs), killed after VERI_GH_TIMEOUT seconds and then answered as a failed
    call: exit 124, with a line naming the command and the limit on the stream the caller captures (written to ours
    when it captures none)."""
    limit = wait_seconds("VERI_GH_TIMEOUT", 1)
    with contextlib.ExitStack() as cleanup:
        if argv[0] == "gh":
            argv = redacted_argv(argv, cleanup)
            if isinstance(kwargs.get("input"), str):
                kwargs["input"] = redact(kwargs["input"])
            elif isinstance(kwargs.get("input"), bytes):
                kwargs["input"] = os.fsencode(redact(os.fsdecode(kwargs["input"])))
        try:
            done = (run or subprocess.run)(argv, timeout=limit, **kwargs)
        except subprocess.TimeoutExpired:
            done = _timed_out(argv, limit, kwargs)
    if argv[0] == "gh":
        gh_call_log.note(argv, done.returncode)
    return done


def bounded_group(argv, limit_name="VERI_GH_TIMEOUT", limit=None, **kwargs):
    """bounded, for a child that starts children of its own (git over ssh): it runs in a session of its own, and at
    <limit> seconds, else <limit_name>'s (VERI_GH_TIMEOUT unless named), its whole process group is killed, so no
    ssh outlives it. Same exit 124 and line, the line naming <limit_name>."""
    limit = wait_seconds(limit_name, 1) if limit is None else limit
    with subprocess.Popen(argv, start_new_session=True, **kwargs) as child:
        try:
            out, err = child.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(child.pid, signal.SIGKILL)
            child.communicate()
            return _timed_out(argv, limit, kwargs, limit_name)
    return subprocess.CompletedProcess(argv, child.returncode, out, err)


class TimedOut(subprocess.CompletedProcess):
    """The answer of a call killed at its bound (exit 124); isinstance tells it from a child that exited 124 itself."""


def _timed_out(argv, limit, kwargs, limit_name="VERI_GH_TIMEOUT"):
    """The failed call a timed-out <argv> is answered as: exit 124, with a line naming the command and the limit on
    the stream the caller captures (written to ours when it captures none)."""
    said = "%s: no answer after %ds (%s)\n" % (" ".join(argv), limit, limit_name)
    stdout = "" if kwargs.get("capture_output") or kwargs.get("stdout") == subprocess.PIPE else None
    if kwargs.get("stderr") == subprocess.STDOUT:
        return TimedOut(argv, 124, said, None)
    if kwargs.get("capture_output") or kwargs.get("stderr") == subprocess.PIPE:
        return TimedOut(argv, 124, stdout, said)
    sys.stderr.write(said)
    return TimedOut(argv, 124, stdout, None)
