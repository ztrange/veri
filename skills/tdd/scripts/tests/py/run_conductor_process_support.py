"""What the cases split from test_run_conductor_process.py share: the faked launch, the skill clone and the faked process boundary."""
import io
import json
import os
import pathlib
import subprocess

import pytest

from conftest import SCRIPTS


@pytest.fixture(autouse=True)
def issue_body_fetch_answers_empty(request, monkeypatch):
    """The pre-launch issue-body gh call answered with an empty body, so the row-ID check finds no rows."""
    if "reaches_issue_body_boundary" in request.fixturenames:
        return
    import github
    real = github.gh_issue_view

    def view(number, field):
        if field == "title":
            return "An issue title\n"
        return "" if field == "body" else real(number, field)

    monkeypatch.setattr(github, "gh_issue_view", view)


@pytest.fixture(autouse=True)
def state_label_clearing_answers_removed(request, monkeypatch):
    """The launch's gh calls taking bailed and pr-ready off the issue answered as removed, and its naming of the
    session on the pointer comment done as nothing."""
    import pointer_comment
    monkeypatch.setattr(pointer_comment, "name_session", lambda issue: None, raising=False)
    if "reaches_state_label_boundary" in request.fixturenames:
        return
    import github
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: None)


def past_the_guards(monkeypatch):
    """The bash and Python floors met, and claude named fake-claude."""
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")


def scratch_tmpdir(tmp_path, monkeypatch):
    """A directory under tmp_path that TMPDIR and tempfile both name, for the snapshot."""
    import tempfile
    scratch = tmp_path / "tmp"
    scratch.mkdir()
    monkeypatch.setenv("TMPDIR", str(scratch))
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    return scratch


def patch_process_boundary(monkeypatch, subprocess_fns, os_fn, extra_os=()):
    """Replace every way the code under test could start a process; os_fn(name, *args, **kwargs) answers the os ones."""
    if callable(subprocess_fns):
        subprocess_fns = dict.fromkeys(("run", "Popen", "call", "check_call", "check_output"), subprocess_fns)
    for name, fn in subprocess_fns.items():
        monkeypatch.setattr(subprocess, name, fn)
    for name in ("system", "fork", "posix_spawn", "posix_spawnp", "execv", "execvp", "execve", *extra_os):
        if hasattr(os, name):
            monkeypatch.setattr(os, name, lambda *args, _name=name, **kwargs: os_fn(_name, *args, **kwargs))


class FakeProcess:
    """A started process that has already exited 0, for whatever the module launches past resolution."""

    def __init__(self, args):
        self.args, self.returncode, self.pid = args, 0, 0
        self.stdin = self.stdout = self.stderr = None

    def communicate(self, *_, **__):
        return b"", b""

    def wait(self, *_, **__):
        return 0

    def poll(self):
        return 0


def fake_pin(monkeypatch, commit, accepted, carried=None, ancestor=True, carried_timeout=None):
    """git faked as a process: no origin, `rev-parse HEAD` resolves to `commit`, `cat-file -e`
    accepts only `accepted`, and `for-each-ref` names a run branch so a kept record stays; `carried`
    is the skill commit origin's refs/veri/runs/4242 records, None for no such ref."""
    calls = []

    def answer(args, *_, **kwargs):
        args = list(args)
        calls.append(args)
        code, out, err = 0, "", ""
        if args[:2] == ["git", "fetch"] and "refs/veri/runs/" in " ".join(args):
            code = 0 if carried is not None else 128
        elif args[:2] == ["git", "show"] and args[2:] == ["refs/veri/runs/4242:.tdd/issue-4242-skill-commit"]:
            code, out = (0, carried + "\n") if carried is not None else (128, "")
        elif args[:2] == ["git", "show"] and args[2:] == ["refs/veri/runs/4242:.tdd/issue-4242-timeout"]:
            code, out = (0, carried_timeout) if carried_timeout is not None else (128, "")
        elif args[:1] == ["git"] and args[3:5] == ["merge-base", "--is-ancestor"]:
            code = 0 if ancestor else 1
        elif args[:1] == ["git"] and args[3:] == ["remote", "get-url", "origin"]:
            code, err = 2, "error: No such remote 'origin'\n"
        elif args[:1] == ["git"] and args[3:4] == ["rev-parse"]:
            code, out = (0, commit + "\n") if args[4:] == ["HEAD"] else (128, "")
        elif args[:1] == ["git"] and args[3:5] == ["cat-file", "-e"]:
            code = 0 if args[5:] and args[5] in accepted else 128
        elif args[:1] == ["git"] and "for-each-ref" in args:
            out = "refs/heads/tdd/4242-run\n"
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out, err = out.encode(), err.encode()
        return subprocess.CompletedProcess(args, code, out, err)

    def check_output(args, *a, **kwargs):
        done = answer(args, *a, **kwargs)
        if done.returncode:
            raise subprocess.CalledProcessError(done.returncode, done.args, done.stdout, done.stderr)
        return done.stdout

    def popen(args, *_, **__):
        calls.append(list(args))
        return FakeProcess(list(args))

    patch_process_boundary(
        monkeypatch,
        {"run": answer, "call": lambda *a, **k: answer(*a, **k).returncode,
         "check_call": lambda *a, **k: answer(*a, **k).returncode, "check_output": check_output, "Popen": popen},
        lambda _name, *args, **__: calls.append(list(args)))
    return calls


def fake_snapshot(monkeypatch, calls, archive_code, tar_code, files=None):
    """`git archive` and `tar` faked as processes exiting as given, tar dropping a SKILL.md (or <files>,
    relative path to text) into its -C directory, and the launch of fake-claude recorded with the
    environment it was handed."""
    snapshots, launches = [], []

    def wrap(started):
        def start(args, *a, **kwargs):
            args = list(args)
            if args[:1] == ["git"] and args[3:4] == ["archive"]:
                code = archive_code
                snapshots.append(args)
            elif args[:1] == ["tar"]:
                code = tar_code
                target = args[-1]
                snapshots.append(args[:-1] + [(os.path.dirname(target), os.path.basename(target)[:14],
                                               os.path.isdir(target))])
                if os.path.isdir(target):
                    for name, text in (files or {"SKILL.md": "# skill\n"}).items():
                        pathlib.Path(target, name).parent.mkdir(parents=True, exist_ok=True)
                        pathlib.Path(target, name).write_text(text)
            elif args[:1] == ["fake-claude"]:
                code = 0
                env = kwargs.get("env") if kwargs.get("env") is not None else os.environ
                launches.append({name: env.get(name) for name in
                                 ("VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED")})
            else:
                return started(args, *a, **kwargs)
            calls.append(args)
            if started is popen:
                process = FakeProcess(args)
                process.returncode = code
                process.stdout, process.stdin = io.BytesIO(b""), io.BytesIO()
                process.wait = process.poll = lambda *_, **__: code
                return process
            if started in (call, check_call):
                return code
            return subprocess.CompletedProcess(args, code, b"", b"")
        return start

    run, call, check_call, popen = subprocess.run, subprocess.call, subprocess.check_call, subprocess.Popen
    for name, started in (("run", run), ("call", call), ("check_call", check_call), ("Popen", popen)):
        monkeypatch.setattr(subprocess, name, wrap(started))
    return snapshots, launches


def fake_unresolvable(monkeypatch):
    """git faked as a process with no origin and no commit to resolve; fake-claude's launch recorded
    with the environment it was handed."""
    launches = []

    def answer(args, *_, **kwargs):
        args = list(args)
        code, out, err = 128, "", ""
        if args[:1] == ["fake-claude"]:
            env = kwargs.get("env") if kwargs.get("env") is not None else os.environ
            launches.append({name: env.get(name) for name in
                             ("VERI_SKILL_UNPINNED", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF")})
            code = 0
        elif args[:1] == ["git"] and args[3:] == ["remote", "get-url", "origin"]:
            code, err = 2, "error: No such remote 'origin'\n"
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out, err = out.encode(), err.encode()
        return subprocess.CompletedProcess(args, code, out, err)

    def popen(args, *a, **kwargs):
        done = answer(args, *a, **kwargs)
        process = FakeProcess(list(args))
        process.returncode = done.returncode
        process.stdout, process.stdin = io.BytesIO(b""), io.BytesIO()
        process.wait = process.poll = lambda *_, **__: done.returncode
        process.communicate = lambda *_, **__: (b"", b"")
        return process

    patch_process_boundary(
        monkeypatch,
        {"run": answer, "call": lambda *a, **k: answer(*a, **k).returncode,
         "check_call": lambda *a, **k: answer(*a, **k).returncode, "Popen": popen},
        lambda _name, *args, **__: launches.append(list(args)))
    return launches


def fake_claude_launch(monkeypatch):
    """git faked as a process with no origin and no commit to resolve; every other process recorded
    with its argv, the bytes written to its stdin and the stdout, stderr and session options it was given."""
    launches = []

    def as_bytes(data):
        return data.encode() if isinstance(data, str) else (data or b"")

    def launched(args, kwargs):
        launch = {"argv": list(args), "stdin": as_bytes(kwargs.get("input")),
                  "stdout": kwargs.get("stdout"), "stderr": kwargs.get("stderr"),
                  "capture_output": kwargs.get("capture_output", False),
                  "start_new_session": kwargs.get("start_new_session", False),
                  "process_group": kwargs.get("process_group"), "preexec_fn": kwargs.get("preexec_fn")}
        launches.append(launch)
        return launch

    def answer(args, *_, **kwargs):
        args = list(args)
        if args[:1] == ["git"]:
            code = 2 if args[3:] == ["remote", "get-url", "origin"] else 128
            empty = "" if kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding") else b""
            return subprocess.CompletedProcess(args, code, empty, empty)
        launched(args, kwargs)
        return subprocess.CompletedProcess(args, 0, None, None)

    def popen(args, *_, **kwargs):
        args = list(args)
        if args[:1] == ["git"]:
            raise AssertionError("git started through Popen: %r" % args)
        launch = launched(args, kwargs)
        process = FakeProcess(args)

        class Stdin(io.BytesIO):
            def write(self, data):
                launch["stdin"] += as_bytes(data)
                return len(data)

        process.stdin = Stdin()

        def communicate(input=None, *_, **__):
            launch["stdin"] += as_bytes(input)
            return None, None

        process.communicate = communicate
        process.poll = lambda *_, **__: 0
        return process

    real_check_output = subprocess.check_output

    def check_output(args, *a, **kwargs):
        if list(args)[:1] == ["git"]:
            return real_check_output(args, *a, **kwargs)
        launched(list(args), kwargs)
        return b""

    patch_process_boundary(
        monkeypatch,
        {"run": answer, "call": lambda *a, **k: answer(*a, **k).returncode,
         "check_call": lambda *a, **k: answer(*a, **k).returncode, "check_output": check_output, "Popen": popen},
        lambda _name, *args, **__: launches.append({"os": _name, "args": args}),
        extra_os=("setsid", "setpgid"))
    return launches


def answering_the_claims_start_time(monkeypatch):
    """The launch's own `ps -o lstart=` answered, before the process stub it wraps, and left out of its record."""
    inner = subprocess.run

    def run(args, *rest, **kwargs):
        words = [str(word) for word in args]
        if words[:1] == ["ps"] and "lstart=" in words:
            return subprocess.CompletedProcess(args, 0, stdout="Tue Oct 27 13:40:12 2026\n", stderr="")
        return inner(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)


def runs_update_veri(argv):
    return any(os.path.basename(str(word)) == "update-veri.sh" for word in argv)


def after_update_veri(launches):
    """The launches past the one update-veri.sh, which a fresh run makes first of all."""
    assert [i for i, launch in enumerate(launches) if runs_update_veri(launch.get("argv", []))] == [0], launches
    return launches[1:]


def fake_tar(args, tar_code):
    """tar exiting `tar_code` after dropping the real SKILL.md into its -C directory."""
    process = FakeProcess(args)
    pathlib.Path(args[-1], "SKILL.md").write_bytes((SCRIPTS.parent / "SKILL.md").read_bytes())
    process.returncode = tar_code
    process.wait = process.poll = lambda *_, **__: tar_code
    return process


def fake_claude_exiting(monkeypatch, child_code, tar_code):
    """git faked as a process with no origin whose HEAD resolves; tar exiting `tar_code` after dropping
    the real SKILL.md into its -C directory; fake-claude recorded with its argv and stdin, exiting `child_code`."""
    launches = []

    def answer(args, *_, **kwargs):
        args = list(args)
        code, out = 128, ""
        if args[:1] == ["fake-claude"]:
            launches.append((args, kwargs.get("input")))
            return subprocess.CompletedProcess(args, child_code, None, None)
        if args[3:] == ["rev-parse", "HEAD"]:
            code, out = 0, "1111111111111111111111111111111111111111\n"
        elif args[3:] == ["remote", "get-url", "origin"]:
            code = 2
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out = out.encode()
        return subprocess.CompletedProcess(args, code, out, out[:0])

    def popen(args, *_, **__):
        args = list(args)
        return fake_tar(args, tar_code) if args[:1] == ["tar"] else FakeProcess(args)

    monkeypatch.setattr(subprocess, "run", answer)
    monkeypatch.setattr(subprocess, "Popen", popen)
    return launches


REAL_RUN, REAL_POPEN = subprocess.run, subprocess.Popen


def fake_claude_env(monkeypatch, origin, resolves, leaf):
    """git faked as a process: origin and its fetch present when `origin`, its HEAD and the clone's resolving when
    `resolves`; tar dropping the real SKILL.md into its -C directory; fake-claude
    recorded with its environment, and, given a `leaf` directory, detaching a real develop-red leaf there through
    supervise.sh and run-leaf.sh from that environment with a stub claude writing the VERI_GH_DRIVER it saw."""
    launches = []

    def answer(args, *_, **kwargs):
        args = list(args)
        code, out = 128, ""
        if args[:1] == ["fake-claude"]:
            launches.append(dict(kwargs["env"]))
            if leaf is not None:
                stub = leaf / "leaf-claude"
                stub.write_text('#!/bin/sh\nprintf \'%s\\n\' "${VERI_GH_DRIVER-<unset>}" > "$VERI_TEST_LEAF_DRIVER_OUT"\n'
                                'printf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"ok"}\'\n')
                stub.chmod(0o755)
                leaf_env = dict(kwargs["env"], CLAUDE_BIN=str(stub), VERI_TEST_LEAF_DRIVER_OUT=str(leaf / "leaf-driver"),
                                VERI_POLL="0.02")
                REAL_RUN([str(SCRIPTS / "detach-leaf.sh"), str(SCRIPTS / "supervise.sh"), "develop-red",
                          str(SCRIPTS / "run-leaf.sh"), "leaf.prompt"], cwd=leaf, env=leaf_env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                waited = REAL_RUN([str(SCRIPTS / "wait-leaf.sh"), "develop-red", "27"], cwd=leaf, env=leaf_env,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if waited.returncode != 0:
                    pytest.fail(f"the develop-red leaf did not finish (wait-leaf.sh exit {waited.returncode})")
            return subprocess.CompletedProcess(args, 0, None, None)
        if args[3:] == ["remote", "get-url", "origin"] and origin:
            code, out = 0, "https://example.invalid/skill.git\n"
        elif args[3:] == ["fetch", "-q", "origin"] and origin:
            code = 0
        elif args[3:] == ["rev-parse", "-q", "--verify", "refs/remotes/origin/HEAD"] and origin:
            code = 0
        elif args[3:4] == ["rev-parse"] and args[4:] in (["HEAD"], ["refs/remotes/origin/HEAD"]) and resolves:
            code, out = 0, "1111111111111111111111111111111111111111\n"
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out = out.encode()
        return subprocess.CompletedProcess(args, code, out, out[:0])

    def popen(args, *rest, **kwargs):
        args = list(args)
        if args[:1] not in (["git"], ["tar"]):
            return REAL_POPEN(args, *rest, **kwargs)
        return fake_tar(args, 0) if args[:1] == ["tar"] else FakeProcess(args)

    monkeypatch.setattr(subprocess, "run", answer)
    monkeypatch.setattr(subprocess, "Popen", popen)
    return launches


def conductor_that_prints(monkeypatch, tmp_path, events, stdout, code=0):
    """The snapshot materialised and the conductor started in-process: the conductor appends events (a list of
    event names) to the run's log, prints stdout on its stream and exits code; the gh calls are returned."""
    commit = "1111111111111111111111111111111111111111"
    calls = fake_pin(monkeypatch, commit, set())
    fake_snapshot(monkeypatch, calls, 0, 0)
    started, gh_calls = subprocess.run, []

    def start(args, *a, **kwargs):
        args = list(args)
        if args[:1] == ["gh"]:
            gh_calls.append(args[1:])
            # An empty JSON list: a comments read sees an empty thread (a body that is not JSON is no answer, #3970).
            return subprocess.CompletedProcess(args, 0, "[]" if kwargs.get("text") else b"[]", b"")
        if args[:1] != ["fake-claude"]:
            return started(args, *a, **kwargs)
        log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a") as appended:
            for name in events:
                appended.write(json.dumps({"event": name, "ts": 1}) + "\n")
        os.write(1, stdout.encode())
        return subprocess.CompletedProcess(args, code, None, None)

    monkeypatch.setattr(subprocess, "run", start)
    return gh_calls


def result_record(text):
    return json.dumps({"type": "result", "subtype": "success", "result": text}) + "\n"


def events_named(tmp_path):
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    return [json.loads(line) for line in log.read_text().splitlines()]
