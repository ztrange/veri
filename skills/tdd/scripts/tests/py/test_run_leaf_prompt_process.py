"""Process cases of run_leaf: reading the prompt (file, stdin, empty, larger than ARG_MAX or the pipe buffer)."""
import importlib
import io
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from run_leaf_process_support import (
    _INIT_LINE,
    _RESULT_STREAM,
    _FakeLeaf,
    _leaf_stub,
    _prompt_workspace,
    _with_prompt,
    _workspace,
    _write_prompt,
)


def test_main_reads_the_prompt_from_a_relative_file_or_stdin_as_bytes_and_refuses_a_missing_file_or_a_directory_with_2(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch, "sub", "adir")
    (work / "sub" / "p.txt").write_bytes(b"line one\nline two\n\n\n")
    (work / "raw.txt").write_bytes(b"a\x00b\xff\xfec\n\n")
    stdin_file = tmp_path / "stdin"
    stdin_file.write_bytes(b"from stdin\n\n")

    saved_stdin = os.dup(0)
    stdin_fd = os.open(stdin_file, os.O_RDONLY)
    os.dup2(stdin_fd, 0)
    os.close(stdin_fd)
    monkeypatch.setattr(sys, "stdin", open(stdin_file, encoding="utf-8"))
    answers = []
    try:
        for prompt_arg in ("sub/p.txt", "raw.txt", "-", "nope.txt", "adir"):
            launches = []
            monkeypatch.setattr(subprocess, "Popen",
                                lambda argv, *args, launches=launches, **kwargs: _FakeLeaf(launches, argv, **kwargs))
            try:
                code = run_leaf.main([prompt_arg])
            except Exception as error:
                code = type(error).__name__
            out = capfd.readouterr().out
            prompts = [os.fsencode(_with_prompt(argv)[2]) for argv in launches]
            answers.append((prompt_arg, code, prompts) if prompts
                           else (prompt_arg, code, out, sorted(tmp.iterdir())))
    finally:
        os.dup2(saved_stdin, 0)
        os.close(saved_stdin)

    assert answers == [
        ("sub/p.txt", 0, [b"line one\nline two"]),
        ("raw.txt", 0, [b"ab\xff\xfec"]),
        ("-", 0, [b"from stdin"]),
        ("nope.txt", 2, "", []),
        ("adir", 2, "", []),
    ]


def test_main_when_the_prompt_file_is_a_directory_returns_2_launches_nothing_and_names_it_on_stderr(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch, "adir")
    launches = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))

    code = run_leaf.main(["adir"])
    err = capfd.readouterr().err

    assert (code, launches, err) == (2, [], "run-leaf.sh: adir: Is a directory\n")


def test_main_when_the_prompt_file_is_empty_or_only_nul_bytes_and_newlines_returns_2_launches_nothing_and_says_the_prompt_is_empty_2137(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    launches = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))

    answers = []
    for content in (b"", b"\0\n\0\n\n"):
        (work / "prompt.txt").write_bytes(content)
        code = run_leaf.main(["prompt.txt"])
        answers.append((code, "empty" in capfd.readouterr().err))

    assert (answers, launches) == ([(2, True), (2, True)], [])


def test_main_when_stdin_is_empty_for_the_dash_prompt_returns_2_launches_nothing_and_says_the_prompt_is_empty_2137(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    _workspace(tmp_path, monkeypatch)
    launches = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"")))

    code = run_leaf.main(["-"])
    err = capfd.readouterr().err

    assert (code, launches, "empty" in err) == (2, [], True)


def test_cli_run_through_a_symlink_to_the_skill_directory_from_another_working_directory_reads_its_relative_prompt_and_prints_and_exits_as_in_place(
        tmp_path, monkeypatch, run_cli):
    import importlib.util
    importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "the prompt in the other working directory")
    (tmp_path / "skill").symlink_to(SCRIPTS.parent)
    launches = []

    def launch(argv, *args, **kwargs):
        leaf = _FakeLeaf(launches, argv, stream=_RESULT_STREAM, **kwargs)
        leaf.returncode = 3
        return leaf
    monkeypatch.setattr(subprocess, "Popen", launch)

    answers = {}
    for how, path in (("inplace", SCRIPTS / "veri" / "run_leaf.py"),
                      ("linked", tmp_path / "skill" / "scripts" / "veri" / "run_leaf.py")):
        spec = importlib.util.spec_from_file_location(f"run_leaf_{how}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        answers[how] = run_cli(module, ["prompt.txt"], cwd=work)

    assert ([_with_prompt(argv)[2] for argv in launches], answers["linked"] == answers["inplace"],
            answers["linked"][0]) == (["the prompt in the other working directory"] * 2, True, 3)


@pytest.mark.process("run-leaf.sh exec'd with a prompt file larger than ARG_MAX, a real stub claude recording its stdin")
def test_cli_launches_a_prompt_larger_than_arg_max_and_the_child_receives_it_whole_on_stdin_2882(
        tmp_path, monkeypatch, run_cli):
    prompt = ("line of a very large revise prompt, padding padding padding\n" * (2 * os.sysconf("SC_ARG_MAX") // 60)).rstrip("\n")
    work = _prompt_workspace(tmp_path, monkeypatch, prompt)
    stub = _leaf_stub(tmp_path, 'cat > "$VERI_TEST_STDIN_OUT"\n')

    class _EntryPoint:
        @staticmethod
        def main(argv):
            return subprocess.run([str(SCRIPTS / "run-leaf.sh"), *argv], stdin=subprocess.DEVNULL).returncode

    code, _, _ = run_cli(_EntryPoint, ["prompt.txt"], cwd=work,
                         env={"CLAUDE_BIN": str(stub), "VERI_TEST_STDIN_OUT": str(tmp_path / "stdin")})

    received = (tmp_path / "stdin").read_bytes() if (tmp_path / "stdin").exists() else b""
    assert (code, len(received), received.rstrip(b"\n") == prompt.encode()) == (0, len(prompt), True)


@pytest.mark.process("run-leaf.sh exec'd with a prompt larger than the pipe buffer, a real stub claude that exits 1 without reading its stdin")
def test_cli_returns_the_childs_status_when_the_leaf_exits_without_reading_a_prompt_larger_than_the_pipe_buffer_2882(
        tmp_path, monkeypatch, run_cli):
    prompt = "line of a revise prompt the leaf never reads, padding padding\n" * 4000
    work = _prompt_workspace(tmp_path, monkeypatch, prompt.rstrip("\n"))
    stub = _leaf_stub(tmp_path, "printf '%s\\n' '" + _INIT_LINE.decode().rstrip("\n") + "'\nexit 1\n")

    class _EntryPoint:
        @staticmethod
        def main(argv):
            return subprocess.run([str(SCRIPTS / "run-leaf.sh"), *argv], stdin=subprocess.DEVNULL).returncode

    code, _, _ = run_cli(_EntryPoint, ["prompt.txt"], cwd=work, env={"CLAUDE_BIN": str(stub)})

    assert code == 1
