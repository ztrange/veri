"""Process cases of run_leaf: the environment and signal dispositions the CLI hands claude, and bytecode under a leaf."""
import importlib
import os
import shlex
import signal
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from run_leaf_process_support import (
    _OK_RESULT_LINE,
    _RESULT_STREAM,
    _executable,
    _FakeLeaf,
    _prompt_workspace,
    _workspace,
    _write_prompt,
)

_SESSION_VARS_621 = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_HOST_SESSION_ID",
                     "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_PID",
                     "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_ENTRYPOINT")


def _cli_launch(run_cli, monkeypatch, tmp_path, env=None, unset=(), returncode=0,
                stream=_RESULT_STREAM):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    for name in (*_SESSION_VARS_621, "CLAUDE_AUTO_BACKGROUND_TASKS",
                 "CLAUDE_CODE_REMOTE_SESSION_ID"):
        monkeypatch.delenv(name, raising=False)
    for name in unset:
        monkeypatch.delenv(name, raising=False)
    seen = []

    def launch(argv, *args, **kwargs):
        seen.append(dict(kwargs.get("env") or os.environ))
        leaf = _FakeLeaf([], argv, stream=stream, **kwargs)
        leaf.returncode = returncode
        return leaf

    monkeypatch.setattr(subprocess, "Popen", launch)
    code, out, err = run_cli(run_leaf, ["prompt.txt"], env=env, cwd=work)
    return code, out, err, seen


def test_cli_starts_claude_without_the_conductor_sessions_variables(
        tmp_path, monkeypatch, run_cli):
    env = {name: "from-the-conductor" for name in _SESSION_VARS_621}

    code, _, _, seen = _cli_launch(run_cli, monkeypatch, tmp_path, env=env)

    assert (code, len(seen), [n for n in _SESSION_VARS_621 if n in seen[0]]) == (0, 1, [])


def test_cli_starts_claude_without_claude_auto_background_tasks(tmp_path, monkeypatch, run_cli):
    code, _, _, seen = _cli_launch(run_cli, monkeypatch, tmp_path,
                                   env={"CLAUDE_AUTO_BACKGROUND_TASKS": "true"})

    assert (code, len(seen), "CLAUDE_AUTO_BACKGROUND_TASKS" in seen[0]) == (0, 1, False)


def test_cli_a_non_numeric_veri_timeout_exits_2_before_claude_with_one_stderr_line_naming_it_and_no_traceback_1939(
        tmp_path, monkeypatch, run_cli):
    code, _, err, seen = _cli_launch(run_cli, monkeypatch, tmp_path,
                                     env={"VERI_TIMEOUT": "abc"})

    assert (code, len(seen), err.count("\n"), "Traceback" in err) == (2, 0, 1, False)
    assert "VERI_TIMEOUT" in err, err


def test_cli_still_passes_veri_test_cmd_and_git_config_global_through_to_claude(
        tmp_path, monkeypatch, run_cli):
    code, _, _, seen = _cli_launch(run_cli, monkeypatch, tmp_path,
                                   env={"VERI_TEST_CMD": "make unit"})

    assert (code, len(seen), seen[0].get("VERI_TEST_CMD"),
            bool(seen[0].get("GIT_CONFIG_GLOBAL"))) == (0, 1, "make unit", True)


def test_cli_with_no_session_variable_set_exits_with_the_stubs_code_and_prints_the_same_stdout(
        tmp_path, monkeypatch, run_cli):
    want_out = _RESULT_STREAM.decode() + "\nVERDICT: PASS\n"
    answers = []
    for returncode in (0, 1, 2, 3, 7):
        scratch = tmp_path / f"c{returncode}"
        scratch.mkdir()
        code, out, err, _ = _cli_launch(run_cli, monkeypatch, scratch, returncode=returncode)
        answers.append((code, out == want_out, err))

    assert answers == [(0, True, ""), (1, True, ""), (2, True, ""), (3, True, ""), (2, True, "")]


def test_cli_with_the_session_id_unset_or_empty_strips_nothing_beyond_session_vars(
        tmp_path, monkeypatch, run_cli):
    kept = []
    for how in ("unset", "empty"):
        scratch = tmp_path / how
        scratch.mkdir()
        env = {"VERI_TEST_CMD": "make unit", "VERI_FAKE_CARRIER": "x-unrelated-y"}
        if how == "empty":
            env["CLAUDE_CODE_SESSION_ID"] = ""
        _, _, _, seen = _cli_launch(run_cli, monkeypatch, scratch, env=env)
        kept.append((seen[0].get("VERI_TEST_CMD"), seen[0].get("VERI_FAKE_CARRIER")))

    assert kept == [("make unit", "x-unrelated-y")] * 2


def test_cli_with_the_session_id_set_still_passes_veri_test_cmd_and_run_leafs_git_config_global_through(
        tmp_path, monkeypatch, run_cli):
    code, _, _, seen = _cli_launch(
        run_cli, monkeypatch, tmp_path,
        env={"CLAUDE_CODE_SESSION_ID": "sess-933-fake", "VERI_TEST_CMD": "make unit",
             "GIT_CONFIG_GLOBAL": "/from/the/caller"})
    config = seen[0].get("GIT_CONFIG_GLOBAL")

    assert (code, seen[0].get("VERI_TEST_CMD"), bool(config), config != "/from/the/caller") == (
        0, "make unit", True, True)


def test_cli_strips_a_variable_whose_value_contains_the_session_id_and_the_id_itself(
        tmp_path, monkeypatch, run_cli):
    code, _, _, seen = _cli_launch(
        run_cli, monkeypatch, tmp_path,
        env={"CLAUDE_CODE_SESSION_ID": "sess-933-fake", "FAKE_CARRIER": "x-sess-933-fake-y"})

    assert (code, [n for n in ("CLAUDE_CODE_SESSION_ID", "FAKE_CARRIER") if n in seen[0]]) == (0, [])


def test_cli_starts_claude_without_claude_code_remote_session_id_whose_value_need_not_contain_the_session_id(
        tmp_path, monkeypatch, run_cli):
    code, _, _, seen = _cli_launch(
        run_cli, monkeypatch, tmp_path,
        env={"CLAUDE_CODE_SESSION_ID": "sess-966-fake",
             "CLAUDE_CODE_REMOTE_SESSION_ID": "remote-unrelated-value"})

    assert (code, "CLAUDE_CODE_REMOTE_SESSION_ID" in seen[0]) == (0, False)


@pytest.mark.process("a real stub claude inheriting the signal dispositions its launcher was handed")
def test_cli_hands_claude_sigpipe_and_sigxfsz_as_its_caller_had_them_at_default_when_default_ignored_when_ignored(
        tmp_path, monkeypatch, run_cli):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    stub = tmp_path / "claude"
    stub.write_text("#!/usr/bin/env bash\n"
                    'trap -p PIPE XFSZ > "$VERI_TEST_DISP_OUT"\n'
                    "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"ok\"}'\n")
    stub.chmod(0o755)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    saved = {name: signal.getsignal(name) for name in (signal.SIGPIPE, signal.SIGXFSZ)}
    seen = {}
    try:
        for caller, shim in (("default", " PIPE XFSZ"), ("ignored", "")):
            for name in saved:
                signal.signal(name, signal.SIG_IGN)
            out = tmp_path / f"disp-{caller}"
            code, _, _ = run_cli(run_leaf, ["prompt.txt"], env={
                "VERI_TEST_DISP_OUT": str(out), "VERI_SHIM_DEFAULT_SIGNALS": shim})
            seen[caller] = (code, out.read_text())
    finally:
        for name, handler in saved.items():
            signal.signal(name, handler)

    assert seen == {"default": (0, ""),
                    "ignored": (0, "trap -- '' SIGPIPE\ntrap -- '' SIGXFSZ\n")}


_EXEC_WITH_DISPOSITION = """
import os, signal, sys
for name in ("SIGPIPE", "SIGXFSZ"):
    signal.signal(getattr(signal, name), getattr(signal, sys.argv[1]))
os.execv(sys.argv[2], sys.argv[2:])
"""


@pytest.mark.process("run-leaf.sh exec'd by a real caller holding SIGPIPE and SIGXFSZ default or ignored, deriving what a real stub claude inherits")
def test_cli_run_leaf_sh_hands_claude_sigpipe_and_sigxfsz_as_its_caller_had_them_at_default_when_default_ignored_when_ignored(
        tmp_path, monkeypatch, run_cli):
    work = _prompt_workspace(tmp_path, monkeypatch, "Verify the test for issue 3.")
    stub = _executable(tmp_path / "claude", "#!/usr/bin/env bash\n"
                       'trap -p PIPE XFSZ > "$VERI_TEST_DISP_OUT"\n' + _OK_RESULT_LINE)
    seen = {}
    for handed in ("SIG_DFL", "SIG_IGN"):
        out = tmp_path / f"disp-{handed}"

        class _Caller:
            @staticmethod
            def main(argv, handed=handed):
                return subprocess.run(
                    [sys.executable, "-c", _EXEC_WITH_DISPOSITION, handed,
                     str(SCRIPTS / "run-leaf.sh"), *argv],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL).returncode

        code, _, _ = run_cli(_Caller, ["prompt.txt"], cwd=work,
                             env={"CLAUDE_BIN": str(stub), "VERI_TEST_DISP_OUT": str(out)})
        seen[handed] = (code, out.read_text() if out.exists() else None)

    assert seen == {"SIG_DFL": (0, ""),
                    "SIG_IGN": (0, "trap -- '' SIGPIPE\ntrap -- '' SIGXFSZ\n")}


@pytest.mark.process("a real python3 started by a stub claude importing a module mutated and reverted in one mtime second")
def test_cli_under_a_leaf_a_python_module_mutated_and_reverted_at_the_same_whole_second_mtime_and_size_is_re_read_from_source(
        tmp_path, monkeypatch, run_cli):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    pyc = tmp_path / "pyc"
    pyc.mkdir()
    (pyc / "mod.py").write_text("ANSWER = 1\n")
    os.utime(pyc / "mod.py", (1672531200, 1672531200))
    stub = tmp_path / "claude"
    py = shlex.quote(sys.executable)
    stub.write_text(
        "#!/bin/sh\n"
        'cd "$VERI_TEST_MOD_DIR" || exit 2\n'
        "same_second='import os, sys; open(\"mod.py\", \"w\").write(sys.argv[1]); "
        "os.utime(\"mod.py\", (1700000100, 1700000100))'\n"
        f"{py} -c 'import mod; print(mod.ANSWER)' > before\n"
        f"{py} -c \"$same_second\" 'ANSWER = 2\n'\n"
        f"{py} -c 'import mod; print(mod.ANSWER)' > mutated\n"
        f"{py} -c \"$same_second\" 'ANSWER = 1\n'\n"
        f"{py} -c 'import mod; print(mod.ANSWER)' > after\n"
        "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"ok\"}'\n")
    stub.chmod(0o755)
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    monkeypatch.delenv("PYTHONPYCACHEPREFIX", raising=False)

    code, _, _ = run_cli(run_leaf, ["prompt.txt"],
                         env={"CLAUDE_BIN": str(stub), "VERI_TEST_MOD_DIR": str(pyc)})

    assert (code, [(pyc / name).read_text().strip() for name in ("before", "mutated", "after")]) == (
        0, ["1", "2", "1"])


def test_cli_hands_the_leaf_pythondontwritebytecode_1_whether_the_caller_left_it_unset_set_it_to_0_or_set_it_empty(
        tmp_path, monkeypatch, run_cli):
    handed = []
    for caller in ("unset", "0", "empty"):
        scratch = tmp_path / caller
        scratch.mkdir()
        if caller == "unset":
            _, _, _, seen = _cli_launch(run_cli, monkeypatch, scratch, unset=("PYTHONDONTWRITEBYTECODE",))
        else:
            _, _, _, seen = _cli_launch(run_cli, monkeypatch, scratch,
                                        env={"PYTHONDONTWRITEBYTECODE": "0" if caller == "0" else ""})
        handed.append(seen[0].get("PYTHONDONTWRITEBYTECODE"))

    assert handed == ["1", "1", "1"]


@pytest.mark.process("a real python3 started by a stub claude importing from a tree")
def test_cli_a_python_process_under_a_leaf_writes_no_pyc_into_the_tree_it_imports_from(
        tmp_path, monkeypatch, run_cli):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    tree = tmp_path / "tree"
    (tree / "pkg").mkdir(parents=True)
    (tree / "mod.py").write_text("ANSWER = 1\n")
    (tree / "pkg" / "__init__.py").write_text("")
    (tree / "pkg" / "sub.py").write_text("ANSWER = 2\n")
    stub = tmp_path / "claude"
    stub.write_text(
        "#!/bin/sh\n"
        'cd "$VERI_TEST_MOD_DIR" || exit 2\n'
        f"{shlex.quote(sys.executable)} -c 'import mod, pkg.sub; print(mod.ANSWER + pkg.sub.ANSWER)' > ../answer\n"
        "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"ok\"}'\n")
    stub.chmod(0o755)
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    monkeypatch.delenv("PYTHONPYCACHEPREFIX", raising=False)

    code, _, _ = run_cli(run_leaf, ["prompt.txt"],
                         env={"CLAUDE_BIN": str(stub), "VERI_TEST_MOD_DIR": str(tree)})

    assert (code, (tmp_path / "answer").read_text().strip(), sorted(tree.rglob("*.pyc"))) == (0, "3", [])
