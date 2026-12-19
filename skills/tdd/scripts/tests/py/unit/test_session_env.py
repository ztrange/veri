"""In-process cases for veri/session_env.py, the strip run-leaf.sh's module launches its leaf through."""
import importlib
import shutil


def test_the_strip_removes_the_session_vars_and_only_with_an_id_every_value_carrying_it():
    session_env = importlib.import_module("veri.session_env")

    session_vars = (
        "CLAUDECODE",
        "CLAUDE_CODE_SESSION_ID",
        "CLAUDE_CODE_HOST_SESSION_ID",
        "CLAUDE_CODE_REMOTE_SESSION_ID",
        "CLAUDE_CODE_MESSAGING_SOCKET",
        "CLAUDE_CODE_MESSAGING_TOKEN",
        "CLAUDE_PID",
        "CLAUDE_CODE_CHILD_SESSION",
        "CLAUDE_CODE_ENTRYPOINT",
        "CLAUDE_AUTO_BACKGROUND_TASKS",
    )
    session_id = "a.b*c"
    with_id = {name: "x" for name in session_vars}
    with_id.update(CLAUDE_CODE_SESSION_ID=session_id, CARRIES="pre-a.b*c-post", PATTERN_ONLY="aXb_c", KEPT="v")
    session_env.strip_session_env(with_id)

    without_id = {name: "x" for name in session_vars}
    without_id.update(CLAUDE_CODE_SESSION_ID="", CARRIES="pre-a.b*c-post", KEPT="v")
    session_env.strip_session_env(without_id)

    assert (with_id, without_id) == (
        {"PATTERN_ONLY": "aXb_c", "KEPT": "v"},
        {"CARRIES": "pre-a.b*c-post", "KEPT": "v"},
    )


def test_1244_the_strip_keeps_claude_bin_and_every_veri_variable_carrying_the_id_and_removes_every_other():
    session_env = importlib.import_module("veri.session_env")
    scratch = "/private/tmp/claude-501/proj/sid-1244/scratchpad"
    env = {
        "CLAUDE_CODE_SESSION_ID": "sid-1244",
        "CLAUDE_BIN": scratch + "/claude",
        "VERI_TEST_CMD": scratch + "/run.sh",
        "VERI_LOG_DIR": scratch,
        "OTHER": scratch,
        "NOT_VERI_X": scratch,
        "KEPT": "v",
    }
    session_env.strip_session_env(env)

    assert env == {
        "CLAUDE_BIN": scratch + "/claude",
        "VERI_TEST_CMD": scratch + "/run.sh",
        "VERI_LOG_DIR": scratch,
        "KEPT": "v",
    }


def test_1252_the_strip_leaves_path_untouched_so_a_stub_claude_under_the_session_id_runs_ahead_of_a_later_one(tmp_path):
    session_env = importlib.import_module("veri.session_env")
    stubs = tmp_path / "claude-501" / "proj" / "sid-1252" / "scratchpad" / "stubs"
    later = tmp_path / "later"
    for directory in (stubs, later):
        directory.mkdir(parents=True)
        (directory / "claude").write_text("#!/bin/sh\n")
        (directory / "claude").chmod(0o755)
    path = f"{stubs}:{later}"
    env = {"CLAUDE_CODE_SESSION_ID": "sid-1252", "PATH": path}
    session_env.strip_session_env(env)

    assert (shutil.which("claude", path=env.get("PATH")), env.get("PATH")) == (str(stubs / "claude"), path)
