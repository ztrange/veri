"""Helpers shared by the test_github*.py files split from test_github.py."""
import json
import re
import subprocess
import sys
import time


def unsized(line):
    """<line> with a list read's `per_page=100` struck from its query."""
    return re.sub(r"[?&]per_page=100(?![\d&])", "", re.sub(r"(?<=[?&])per_page=100&", "", line))


def unsized_argvs(fake):
    """The calls <fake> recorded, each argument as `unsized`."""
    return [[unsized(arg) for arg in argv] for argv in fake.argvs]


def full_page(*items, key="number"):
    """The text of a list page of 100 items: <items>, then filler."""
    return json.dumps(list(items) + [{key: "filler-%d" % n} for n in range(100 - len(items))])


def fake_gh(fake_processes, answers):
    """fake_processes answering each command in <answers> (argv tuple → (returncode, stdout,
    stderr)), a `per_page=100` in either's query disregarded, and no other; every subprocess call, run
    or Popen, recorded as made in the returned fake's argvs."""
    table = {unsized(" ".join(argv)): answer for argv, answer in answers.items()}

    def answer(line, **kwargs):
        if unsized(line) not in table:
            raise AssertionError("unexpected command: %r" % (line,))
        return table[unsized(line)]
    return fake_processes.answers(dict.fromkeys(table, answer), default=answer)


def inheriting(answers):
    """An answer callable for fake_processes.answers(default=...) behaving like gh for the streams: <answers>
    maps an argv tuple to (returncode, stdout, stderr); a stream the call did not ask for as PIPE is written
    to this process's own stream and answered None, and a command not in <answers>, a
    `per_page=100` in either's query disregarded, fails the case."""
    table = {unsized(" ".join(argv)): answer for argv, answer in answers.items()}

    def answer(line, **kwargs):
        line = unsized(line)
        if line not in table:
            raise AssertionError("unexpected command: %r" % (line,))
        returncode, stdout, stderr = table[line]
        for stream, text, name in ((sys.stdout, stdout, "stdout"), (sys.stderr, stderr, "stderr")):
            if kwargs.get(name) is None:
                stream.write(text)
        return (returncode, stdout if kwargs.get("stdout") == subprocess.PIPE else None,
                stderr if kwargs.get("stderr") == subprocess.PIPE else None)
    return answer


def fake_clock(monkeypatch):
    """time.monotonic, time.time and time.sleep on one fake clock starting at 1000.0, which
    each sleep advances; returns ([now], sleeps), the sleeps taken in order. A 200th sleep fails
    the case, so a wait that never ends is red, not hung."""
    now = [1000.0]
    sleeps = []

    def fake_sleep(seconds):
        assert len(sleeps) < 200, "still waiting after %d sleeps" % len(sleeps)
        sleeps.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    return now, sleeps
