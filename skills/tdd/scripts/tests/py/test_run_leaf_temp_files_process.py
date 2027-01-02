"""Process cases of run_leaf: the stream and git config temp files, the operator's gitconfig and their removal."""
import importlib
import os
import pathlib
import select
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile

import pytest

from conftest import SCRIPTS
from run_leaf_process_support import _FakeLeaf, _workspace, _write_prompt
from stub_script import write_stub


def test_main_when_copying_a_regular_gitconfig_into_the_leafs_temp_file_fails_returns_2_launches_nothing_and_leaves_no_temp_file(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    (tmp_path / "home" / ".gitconfig").write_text("[user]\n\tname = operator\n")
    made = []
    real_mkstemp = tempfile.mkstemp

    def mkstemp_with_a_directory_at_the_second_path(*args, **kwargs):
        fd, path = real_mkstemp(*args, **kwargs)
        made.append(path)
        if len(made) == 2:
            os.remove(path)
            os.mkdir(path)
        return fd, path

    monkeypatch.setattr(tempfile, "mkstemp", mkstemp_with_a_directory_at_the_second_path)
    launches = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))

    try:
        code = run_leaf.main(["prompt.txt"])
    except Exception as error:
        code = type(error).__name__
    capfd.readouterr()

    left = sorted(path for path in tmp.rglob("*") if not path.is_dir())
    assert (code, launches, left) == (2, [], [])


def test_main_when_a_gitconfig_that_was_a_regular_file_cannot_be_read_as_one_returns_2_launches_nothing_and_leaves_neither_temp_file(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    gitconfig = tmp_path / "home" / ".gitconfig"
    gitconfig.write_text("[user]\n\tname = operator\n")
    real_isfile = os.path.isfile

    def isfile_then_the_gitconfig_becomes_a_directory(path):
        answer = real_isfile(path)
        if os.fspath(path) == str(gitconfig) and answer:
            gitconfig.unlink()
            gitconfig.mkdir()
        return answer

    monkeypatch.setattr(os.path, "isfile", isfile_then_the_gitconfig_becomes_a_directory)
    launches = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))

    try:
        code = run_leaf.main(["prompt.txt"])
    except Exception as error:
        code = type(error).__name__
    capfd.readouterr()

    assert (code, launches, sorted(tmp.iterdir())) == (2, [], [])


def test_main_when_copying_the_gitconfig_into_the_leafs_temp_git_config_raises_oserror_returns_2_launches_nothing_leaves_no_temp_file_and_names_it_on_stderr(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    (tmp_path / "home" / ".gitconfig").write_text("[user]\n\tname = operator\n")
    made = []
    real_mkstemp = tempfile.mkstemp

    def recording_mkstemp(*args, **kwargs):
        fd, path = real_mkstemp(*args, **kwargs)
        made.append(path)
        return fd, path

    def copyfile_out_of_space(*args, **kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(tempfile, "mkstemp", recording_mkstemp)
    monkeypatch.setattr(shutil, "copyfile", copyfile_out_of_space)
    launches = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))

    try:
        code = run_leaf.main(["prompt.txt"])
    except Exception as error:
        code = type(error).__name__
    err = capfd.readouterr().err

    assert (code, launches, sorted(tmp.iterdir()), err) == (
        2, [], [], f"run-leaf.sh: {made[1]}: No space left on device\n")


def test_main_when_the_stream_temp_file_vanishes_during_the_leafs_run_returns_2_and_names_it_on_stderr(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    made = []
    real_mkstemp = tempfile.mkstemp

    def recording_mkstemp(*args, **kwargs):
        fd, path = real_mkstemp(*args, **kwargs)
        made.append(path)
        return fd, path

    def launch_then_lose_the_stream(argv, *args, **kwargs):
        os.remove(made[0])
        return _FakeLeaf([], argv, **kwargs)

    monkeypatch.setattr(tempfile, "mkstemp", recording_mkstemp)
    monkeypatch.setattr(subprocess, "Popen", launch_then_lose_the_stream)

    try:
        code = run_leaf.main(["prompt.txt"])
    except Exception as error:
        code = type(error).__name__
    err = capfd.readouterr().err

    assert (code, err) == (2, f"run-leaf.sh: {made[0]}: No such file or directory\n")


def test_main_makes_the_stream_then_the_git_config_temp_file_in_tmpdir_copies_the_gitconfig_into_it_launches_with_git_config_global_on_it_and_removes_both(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    home = tmp_path / "home"
    operator_config = tmp_path / "operator.gitconfig"
    operator_config.write_text("[user]\n\tname = operator\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "caller.gitconfig"))
    made = []
    real_mkstemp = tempfile.mkstemp

    def recording_mkstemp(*args, **kwargs):
        fd, path = real_mkstemp(*args, **kwargs)
        made.append(path)
        return fd, path

    monkeypatch.setattr(tempfile, "mkstemp", recording_mkstemp)
    seen = []

    def launch(argv, *args, remove_stream=False, **kwargs):
        env = kwargs.get("env") or dict(os.environ)
        config = env.get("GIT_CONFIG_GLOBAL")
        seen.append((config == (made[1] if len(made) == 2 else None),
                     [os.path.exists(path) for path in made],
                     pathlib.Path(config).read_text() if config and os.path.isfile(config) else None))
        if remove_stream:
            os.remove(made[0])
        return _FakeLeaf([], argv, **kwargs)

    def refuse(argv, *args, **kwargs):
        raise FileNotFoundError(2, "No such file or directory")

    answers = []
    for tmpdir, gitconfig, launcher in (
            (str(tmp), "symlink", launch),
            (str(tmp), None, launch),
            (None, None, launch),
            ("", None, launch),
            (str(tmp), None, refuse),
            (str(tmp), None, lambda argv, *a, **k: launch(argv, *a, remove_stream=True, **k))):
        made.clear()
        seen.clear()
        if tmpdir is None:
            monkeypatch.delenv("TMPDIR", raising=False)
        else:
            monkeypatch.setenv("TMPDIR", tmpdir)
        if (home / ".gitconfig").is_symlink():
            (home / ".gitconfig").unlink()
        if gitconfig:
            (home / ".gitconfig").symlink_to(operator_config)
        monkeypatch.setattr(subprocess, "Popen", launcher)
        try:
            code = run_leaf.main(["prompt.txt"])
        except Exception as error:
            code = type(error).__name__
        capfd.readouterr()
        answers.append((code, [os.path.dirname(path) for path in made], list(seen),
                        [os.path.exists(path) for path in made]))

    copied = "[user]\n\tname = operator\n"
    assert answers == [
        (0, [str(tmp)] * 2, [(True, [True, True], copied)], [False, False]),
        (0, [str(tmp)] * 2, [(True, [True, True], "")], [False, False]),
        (0, ["/tmp"] * 2, [(True, [True, True], "")], [False, False]),
        (0, ["/tmp"] * 2, [(True, [True, True], "")], [False, False]),
        (2, [str(tmp)] * 2, [], [False, False]),
        (2, [str(tmp)] * 2, [(True, [True, True], "")], [False, False]),
    ]


_RUN_MAIN = """
import signal, sys
sys.path[:0] = sys.argv[1:3]
signal.signal(signal.SIGPIPE, signal.SIG_DFL)
signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
import veri.run_leaf
sys.exit(veri.run_leaf.main(sys.argv[3:]))
"""


@pytest.mark.process("SIGTERM reaching a real process group of a stub claude")
def test_main_launches_the_leaf_in_its_callers_process_group_with_sigpipe_and_sigxfsz_as_handed_and_on_sigterm_removes_both_temp_files(
        tmp_path, monkeypatch):
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    report = tmp_path / "report"
    stub = tmp_path / "claude"
    stub.write_text(
        "#!/usr/bin/env bash\n"
        f"trap -p PIPE XFSZ > {shlex.quote(str(report))}\n"
        f"exec {shlex.quote(sys.executable)} -c "
        "'import os, sys, time; open(sys.argv[1], \"a\").write(\"pgid %d pid %d\\n\" % (os.getpgid(0), os.getpid())); "
        "print(\"{}\", flush=True); time.sleep(30)' "
        f"{shlex.quote(str(report))}\n")
    stub.chmod(0o755)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))

    runner = subprocess.Popen(
        [sys.executable, "-c", _RUN_MAIN, str(SCRIPTS), str(SCRIPTS / "veri"), "prompt.txt"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        start_new_session=True)
    leaf_pid = None
    try:
        ready, _, _ = select.select([runner.stdout], [], [], 10)
        first = runner.stdout.readline() if ready else b""
        lines = report.read_text().splitlines()
        leaf_pid = int(lines[-1].split()[3])
        os.killpg(runner.pid, signal.SIGTERM)
        runner.wait(timeout=10)
    finally:
        for pid in (runner.pid if runner.poll() is None else None, leaf_pid):
            if pid:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        runner.stdout.close()
        runner.wait()

    assert (first, lines, sorted(path.name for path in tmp.iterdir())) == (
        b"{}\n", ["trap -- '' SIGXFSZ", f"pgid {runner.pid} pid {leaf_pid}"], [])


def _run_with_operator_gitconfig(tmp_path, monkeypatch, run_cli, gitconfig, stub_body):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "Write the failing test for issue 276.")
    home = tmp_path / "home"
    (home / ".gitconfig").write_bytes(gitconfig)
    stub = write_stub(tmp_path / "claude", stub_body +
        "printf '%s\\n' '{\"type\":\"system\",\"subtype\":\"init\",\"session_id\":\"x\"}'\n"
        "printf '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"%s\"}\\n' \"$note\"\n")
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)

    code, out, _ = run_cli(run_leaf, ["prompt.txt"], cwd=work, env={
        "CLAUDE_BIN": str(stub), "XDG_CONFIG_HOME": str(home / ".config")})
    return (home / ".gitconfig").read_bytes(), code, out


@pytest.mark.process("a real git run by a stub claude writing and reading the leaf's private global config")
def test_cli_a_leafs_git_config_global_write_leaves_the_operators_global_config_byte_identical_and_the_leaf_reads_it_back(
        tmp_path, monkeypatch, run_cli):
    before = b"[user]\n\tname = Operator\n"

    after, code, out = _run_with_operator_gitconfig(tmp_path, monkeypatch, run_cli, before,
        "git config --global veri.probe wrote-it 2>/dev/null || true\n"
        "readback=\"$(git config --global --get veri.probe 2>/dev/null)\" || readback='<unset>'\n"
        "note=\"read-back: $readback\"\n")

    assert (after, code, "read-back: wrote-it" in out) == (before, 0, True)


@pytest.mark.process("a real git run by a stub claude reading the leaf's private global config")
def test_cli_a_leafs_private_global_git_config_starts_as_a_copy_of_the_operators_so_a_key_there_is_visible_to_the_leaf(
        tmp_path, monkeypatch, run_cli):
    before = b"[user]\n\tname = Operator\n[credential]\n\thelper = veri-test-helper\n"

    after, code, out = _run_with_operator_gitconfig(tmp_path, monkeypatch, run_cli, before,
        "seen=\"$(git config --global --get credential.helper 2>/dev/null)\" || seen='<unset>'\n"
        "note=\"sees: $seen\"\n")

    assert (after, code, "sees: veri-test-helper" in out) == (before, 0, True)
