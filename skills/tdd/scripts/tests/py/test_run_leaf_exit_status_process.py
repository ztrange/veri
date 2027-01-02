"""Process cases of run_leaf: the exit status returned for the leaf's own status and stream."""
import importlib
import subprocess

import pytest

from conftest import SCRIPTS
from run_leaf_process_support import _INIT_LINE, _FakeLeaf, _leaf_stub, _prompt_workspace, _workspace, _write_prompt


def test_main_returns_the_leafs_status_when_it_is_0_to_3_else_2_and_for_a_leaf_that_cannot_start_prints_its_own_line_then_the_newline_and_returns_2(
        tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")

    def answer():
        try:
            code = run_leaf.main(["prompt.txt"])
        except Exception as error:
            code = type(error).__name__
        captured = capfdbinary.readouterr()
        return code, captured.out, captured.err

    def ending_with(returncode):
        def launch(argv, *args, **kwargs):
            leaf = _FakeLeaf([], argv, stream=_INIT_LINE, **kwargs)
            leaf.returncode = returncode
            return leaf
        return launch

    statuses = []
    for returncode in (0, 1, 2, 3, 7, -9):
        monkeypatch.setattr(subprocess, "Popen", ending_with(returncode))
        statuses.append(answer()[0])

    unstartable = []
    for error in (FileNotFoundError(2, "No such file or directory"),
                  PermissionError(13, "Permission denied"),
                  OSError(7, "Argument list too long")):
        def refuse(argv, *args, error=error, **kwargs):
            raise error
        monkeypatch.setattr(subprocess, "Popen", refuse)
        code, out, err = answer()
        unstartable.append((code, out, err.count(b"\n"), err.endswith(b"\n"), len(err) > 1))

    assert (statuses, unstartable) == (
        [0, 1, 2, 3, 2, 2],
        [(2, b"\n", 1, True, True)] * 3)


@pytest.mark.process("run-leaf.sh exec'd with a real stub claude that exits 1 having written one stderr line and no stream-json event")
def test_cli_exits_2_when_claude_exits_non_zero_without_writing_any_stream_json_event_5583(
        tmp_path, monkeypatch, run_cli):
    work = _prompt_workspace(tmp_path, monkeypatch, "do the step")
    stub = _leaf_stub(tmp_path, "echo 'cannot be used with root/sudo privileges' >&2\nexit 1\n")

    class _EntryPoint:
        @staticmethod
        def main(argv):
            return subprocess.run([str(SCRIPTS / "run-leaf.sh"), *argv], stdin=subprocess.DEVNULL).returncode

    code, _, _ = run_cli(_EntryPoint, ["prompt.txt"], cwd=work, env={"CLAUDE_BIN": str(stub)})

    assert code == 2


@pytest.mark.process("run-leaf.sh exec'd with a real stub claude that writes an init and a result event and exits 1")
def test_cli_keeps_exit_1_when_claude_writes_a_stream_json_session_then_exits_non_zero_5583(
        tmp_path, monkeypatch, run_cli):
    work = _prompt_workspace(tmp_path, monkeypatch, "do the step")
    stub = _leaf_stub(
        tmp_path,
        "printf '%s\\n' '" + _INIT_LINE.decode().rstrip("\n") + "'\n"
        "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"done\"}'\n"
        "exit 1\n")

    class _EntryPoint:
        @staticmethod
        def main(argv):
            return subprocess.run([str(SCRIPTS / "run-leaf.sh"), *argv], stdin=subprocess.DEVNULL).returncode

    code, _, _ = run_cli(_EntryPoint, ["prompt.txt"], cwd=work, env={"CLAUDE_BIN": str(stub)})

    assert code == 1
