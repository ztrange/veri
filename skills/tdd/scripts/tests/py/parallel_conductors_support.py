"""Fakes and fixture builders the in-process cases for veri/parallel_conductors.py share."""
import os
import pathlib
import subprocess
import sys
import threading
import time

from conftest import issues_listing, listed, serve_through_gh, started_for_real


class FakeSupervisor:
    """A supervise.sh that is alive until the faked clock lets it exit."""

    pid = 424242

    def __init__(self, args):
        self.args = args
        self.returncode = None
        self.exited = threading.Event()

    def exit(self, code):
        self.returncode = code
        self.exited.set()

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        if not self.exited.wait(10 if timeout is None else timeout):
            raise subprocess.TimeoutExpired(self.args, timeout)
        return self.returncode


def _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n"), through_gh=False):
    """Fake git, supervise.sh, os.kill and the clock, and serve <solvable> (an answer, or a list of answers in
    turn) as the listings the real solvable-issues.sh selects from, issue 7 by default."""
    common = tmp_path / "repo" / ".git"
    (common / "info").mkdir(parents=True, exist_ok=True)
    supervisors = []

    answers = solvable if isinstance(solvable, list) else [solvable]
    if len(answers) > 1 or through_gh:
        serve_through_gh(tmp_path / "solvable-listing", monkeypatch, prs=tmp_path / "gh" / "prs.json")(answers)
    else:
        code, stdout, *priority = answers[0]
        (tmp_path / "gh").mkdir(exist_ok=True)
        (tmp_path / "gh" / "issues.json").write_text(issues_listing(listed(code, stdout), priority=(priority or [()])[0]))

    def answer(args):
        if list(args) == ["git", "rev-parse", "--git-common-dir"]:
            return subprocess.CompletedProcess(args, 0, "%s\n" % common, "")
        if list(args[:3]) == ["git", "worktree", "list"]:
            return subprocess.CompletedProcess(args, 0, "worktree %s\n\n" % (tmp_path / "repo"), "")
        raise AssertionError("unexpected subprocess call: %r" % (args,))

    def fake_run(args, *rest, **kwargs):
        if pathlib.Path(args[0]).name != "git":
            return started_for_real(args, *rest, **kwargs)
        done = answer(args)
        if kwargs.get("check") and done.returncode:
            raise subprocess.CalledProcessError(done.returncode, args, done.stdout)
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            done = subprocess.CompletedProcess(args, done.returncode, done.stdout.encode(), b"")
        return done

    def fake_check_output(args, *rest, **kwargs):
        return fake_run(args, *rest, check=True, **kwargs).stdout

    def fake_popen(args, *rest, **kwargs):
        if pathlib.Path(args[0]).name != "supervise.sh":
            raise AssertionError("unexpected subprocess.Popen call: %r" % (args,))
        sup = FakeSupervisor(args)
        supervisors.append(sup)
        on_launch(sup)
        return sup

    def fake_kill(pid, sig):
        live = [s for s in supervisors if s.pid == pid and s.returncode is None]
        if not live:
            raise ProcessLookupError(pid)

    clock = {"now": 1000.0}
    real_sleep = time.sleep

    def fake_sleep(seconds):
        if sys._getframe(1).f_globals.get("__name__") == "subprocess":
            return real_sleep(seconds)
        clock["now"] += seconds if seconds else 0.001
        on_sleep(supervisors)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(subprocess, "check_output", fake_check_output)
    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    monkeypatch.setattr(os, "kill", fake_kill)
    monkeypatch.setattr(time, "sleep", fake_sleep)
    monkeypatch.setattr(time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(time, "time", lambda: clock["now"])
    return supervisors


def _gh_and_work(tmp_path):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    return gh, work


def _event_log(work, n, text):
    log = work / ".tdd" / "wt" / n / ".tdd"
    log.mkdir(parents=True)
    (log / "events.jsonl").write_text(text)
