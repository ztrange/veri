"""Process cases of run_leaf: the environment main launches claude with (background tasks, shell, Bash timeouts, session strip)."""
import importlib
import os
import shutil
import subprocess

import pytest

from conftest import SCRIPTS
from run_leaf_process_support import (
    _OK_RESULT_LINE,
    _executable,
    _FakeLeaf,
    _prompt_workspace,
    _workspace,
    _write_prompt,
)


def test_main_launches_claude_with_background_tasks_disabled_whatever_the_callers_environment_holds_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", "0")
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        seen.append(kwargs["env"].get("CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == ["1"]


def test_main_launches_claude_with_shell_and_claude_code_shell_naming_the_bash_on_path_under_a_zsh_login_shell_2204(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("SHELL", "/bin/zsh")
    monkeypatch.delenv("CLAUDE_CODE_SHELL", raising=False)
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("SHELL"), env.get("CLAUDE_CODE_SHELL")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    bash = shutil.which("bash")

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [(bash, bash)]


def test_main_launches_claude_with_the_bash_tool_timeouts_at_the_default_hard_cap_in_milliseconds_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    for name in ("VERI_TIMEOUT", "BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS"):
        monkeypatch.delenv(name, raising=False)
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("BASH_DEFAULT_TIMEOUT_MS"), env.get("BASH_MAX_TIMEOUT_MS")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [("900000", "900000")]


def test_main_launches_claude_with_the_bash_tool_timeouts_at_the_supervisors_hard_cap_in_milliseconds_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.delenv("BASH_DEFAULT_TIMEOUT_MS", raising=False)
    monkeypatch.delenv("BASH_MAX_TIMEOUT_MS", raising=False)
    monkeypatch.setenv("VERI_TIMEOUT", "120")
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("BASH_DEFAULT_TIMEOUT_MS"), env.get("BASH_MAX_TIMEOUT_MS")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [("120000", "120000")]


def test_main_launches_claude_with_the_bash_tool_timeouts_at_the_runs_timeout_file_in_milliseconds_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".tdd")
    _write_prompt(work, "do the step\n")
    (work / ".tdd" / "issue-7-timeout").write_text("3570\n")
    monkeypatch.delenv("BASH_DEFAULT_TIMEOUT_MS", raising=False)
    monkeypatch.delenv("BASH_MAX_TIMEOUT_MS", raising=False)
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    monkeypatch.setenv("VERI_ISSUE", "7")
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("BASH_DEFAULT_TIMEOUT_MS"), env.get("BASH_MAX_TIMEOUT_MS")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [("3570000", "3570000")]


def test_main_launches_claude_with_the_bash_tool_timeouts_at_veri_timeout_over_the_runs_timeout_file_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".tdd")
    _write_prompt(work, "do the step\n")
    (work / ".tdd" / "issue-7-timeout").write_text("3570\n")
    monkeypatch.delenv("BASH_DEFAULT_TIMEOUT_MS", raising=False)
    monkeypatch.delenv("BASH_MAX_TIMEOUT_MS", raising=False)
    monkeypatch.setenv("VERI_TIMEOUT", "120")
    monkeypatch.setenv("VERI_ISSUE", "7")
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("BASH_DEFAULT_TIMEOUT_MS"), env.get("BASH_MAX_TIMEOUT_MS")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [("120000", "120000")]


def test_main_reports_a_malformed_timeout_pin_by_its_file_not_as_veri_timeout_and_exits_2_before_claude(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".tdd")
    _write_prompt(work, "do the step\n")
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    monkeypatch.setenv("VERI_ISSUE", "7")
    launches = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, *a, **kw: _FakeLeaf(launches, argv, **kw))
    seen = []
    for text in ("abc\n", "0\n"):
        (work / ".tdd" / "issue-7-timeout").write_text(text)
        seen.append((run_leaf.main(["prompt.txt"]), capfd.readouterr().err))

    assert (seen, launches) == ([
        (2, "run-leaf.sh: .tdd/issue-7-timeout must hold a whole number of seconds >= 1: 'abc'\n"),
        (2, "run-leaf.sh: .tdd/issue-7-timeout must hold a whole number of seconds >= 1: '0'\n"),
    ], [])


def test_main_launches_claude_with_the_bash_tool_timeouts_at_the_default_hard_cap_when_the_run_wrote_no_timeout_file_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".tdd")
    _write_prompt(work, "do the step\n")
    monkeypatch.delenv("BASH_DEFAULT_TIMEOUT_MS", raising=False)
    monkeypatch.delenv("BASH_MAX_TIMEOUT_MS", raising=False)
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    monkeypatch.setenv("VERI_ISSUE", "7")
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("BASH_DEFAULT_TIMEOUT_MS"), env.get("BASH_MAX_TIMEOUT_MS")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [("900000", "900000")]


def test_main_launches_claude_with_the_bash_tool_timeouts_the_caller_set_unchanged_whatever_veri_timeout_says_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("BASH_DEFAULT_TIMEOUT_MS", "45000")
    monkeypatch.setenv("BASH_MAX_TIMEOUT_MS", "60000")
    monkeypatch.setenv("VERI_TIMEOUT", "120")
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("BASH_DEFAULT_TIMEOUT_MS"), env.get("BASH_MAX_TIMEOUT_MS")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [("45000", "60000")]


def test_main_launches_claude_with_the_bash_tool_timeouts_the_caller_set_unchanged_whatever_the_runs_timeout_file_holds_1939(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".tdd")
    _write_prompt(work, "do the step\n")
    (work / ".tdd" / "issue-7-timeout").write_text("3570\n")
    monkeypatch.setenv("BASH_DEFAULT_TIMEOUT_MS", "45000")
    monkeypatch.setenv("BASH_MAX_TIMEOUT_MS", "60000")
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    monkeypatch.setenv("VERI_ISSUE", "7")
    seen = []
    launches = []

    def fake_popen(argv, *args, **kwargs):
        env = kwargs["env"]
        seen.append((env.get("BASH_DEFAULT_TIMEOUT_MS"), env.get("BASH_MAX_TIMEOUT_MS")))
        return _FakeLeaf(launches, argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert seen == [("45000", "60000")]


def test_main_strips_the_launched_environment_through_veri_session_env_so_a_name_added_to_its_session_vars_is_absent_from_the_leafs_environment(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    monkeypatch.setenv("VERI_PLANTED_621", "from-the-conductor")
    monkeypatch.setenv("VERI_KEPT_621", "kept")
    session_env = importlib.import_module("session_env")
    monkeypatch.setattr(session_env, "SESSION_VARS", (*session_env.SESSION_VARS, "VERI_PLANTED_621"))
    seen = []

    def launch(argv, *args, **kwargs):
        env = kwargs.get("env") or dict(os.environ)
        seen.append((env.get("VERI_PLANTED_621"), env.get("VERI_KEPT_621")))
        return _FakeLeaf([], argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", launch)
    code = run_leaf.main(["prompt.txt"])
    capfd.readouterr()

    assert (code, seen) == (0, [(None, "kept")])


def test_main_reads_claude_bin_and_veri_leaf_model_before_the_strip_sets_git_config_global_after_it_and_drops_the_shims_locale_guard_only_when_its_marker_is_set(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    session_id = "sess-1071-id"
    session_tmp = tmp_path / f"tmp-{session_id}"
    session_tmp.mkdir()
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    monkeypatch.delenv("PYTHONCOERCECLOCALE", raising=False)
    monkeypatch.delenv("VERI_SHIM_SET_COERCE", raising=False)
    seen = []

    def launch(argv, *args, **kwargs):
        env = kwargs.get("env") or dict(os.environ)
        seen.append((argv[0], argv[argv.index("--model") + 1] if "--model" in argv else None,
                     env.get("GIT_CONFIG_GLOBAL") is not None,
                     env.get("PYTHONCOERCECLOCALE"), env.get("VERI_SHIM_SET_COERCE")))
        return _FakeLeaf([], argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", launch)
    answers = []
    for settings in (
            {"CLAUDE_CODE_SESSION_ID": session_id, "TMPDIR": str(session_tmp),
             "CLAUDE_BIN": f"/stub/{session_id}/claude", "VERI_LEAF_MODEL": f"model-{session_id}"},
            {"PYTHONCOERCECLOCALE": "0", "VERI_SHIM_SET_COERCE": "1"},
            {"PYTHONCOERCECLOCALE": "1"}):
        with monkeypatch.context() as run:
            for name, value in settings.items():
                run.setenv(name, value)
            seen.clear()
            code = run_leaf.main(["prompt.txt"])
            capfd.readouterr()
            answers.append((code, list(seen)))

    assert answers == [
        (0, [(f"/stub/{session_id}/claude", f"model-{session_id}", True, None, None)]),
        (0, [("claude", None, True, None, None)]),
        (0, [("claude", None, True, "1", None)]),
    ]


@pytest.mark.process("run-leaf.sh under a zsh login shell, a stub claude running word-splitting and pipeline-exit forms through the SHELL it was handed")
def test_cli_run_leaf_sh_under_a_zsh_login_shell_hands_claude_a_shell_that_splits_words_and_survives_a_pipeline_ending_in_exit_2204(
        tmp_path, monkeypatch, run_cli):
    work = _prompt_workspace(tmp_path, monkeypatch, "Verify the test for issue 3.")
    out = tmp_path / "seen"
    stub = _executable(tmp_path / "claude", "#!/bin/sh\n"
                       "\"$SHELL\" -c 'x=\"make unit\"; set -- $x; echo $#' > \"$VERI_TEST_OUT_DIR.count\"\n"
                       "\"$SHELL\" -c 'true | { exit 3; }; echo later' > \"$VERI_TEST_OUT_DIR.later\"\n"
                       + _OK_RESULT_LINE)

    class _Launcher:
        @staticmethod
        def main(argv):
            return subprocess.run([str(SCRIPTS / "run-leaf.sh"), *argv], stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode

    code, _, _ = run_cli(_Launcher, ["prompt.txt"], cwd=work,
                         env={"CLAUDE_BIN": str(stub), "SHELL": "/bin/zsh", "VERI_TEST_OUT_DIR": str(out)})
    def read(suffix):
        return (out.parent / f"seen.{suffix}").read_text() if (out.parent / f"seen.{suffix}").exists() else None

    assert (code, read("count"), read("later")) == (0, "2\n", "later\n")
