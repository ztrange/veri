"""In-process cases for run_leaf.launch_spec: what a leaf is launched with, decided without a pipe or a process."""
import dataclasses
import importlib
import json
import os
import shlex
import sys

import pytest

import process_fakes


@pytest.fixture
def run_leaf(monkeypatch):
    monkeypatch.delenv("VERI_LEAF_TOOLS", raising=False)
    return importlib.import_module("veri.run_leaf")


@pytest.fixture
def leaf_launch_env():
    return importlib.import_module("veri.leaf_launch_env")


def spec(run_leaf, environ=None, *, git_path="/tmp/gitcfg", shell="/opt/bash", seconds="900",
         binary="claude", model="", extra=(), coerce_marker=""):
    return run_leaf.launch_spec(environ if environ is not None else {"PATH": "/usr/bin"},
                                run_leaf.LeafCommand(binary, model, list(extra)),
                                run_leaf.LeafHost(git_path, shell, seconds, coerce_marker))


def test_launch_spec_argv_is_the_binary_the_stream_options_the_model_only_when_non_empty_and_the_callers_arguments_in_order(
        run_leaf):
    head = ["-p", "--output-format", "stream-json", "--verbose"]
    limits = ["--disable-slash-commands", "--strict-mcp-config", "--mcp-config", '{"mcpServers": {}}']
    expected_settings = {"autoMemoryEnabled": False,
                         "claudeMdExcludes": [os.path.join(os.path.expanduser("~"), ".claude", "CLAUDE.md")]}
    tools = ["--tools", "Bash,Read,Edit,Write,Grep,Glob"]
    for binary, model, extra, tail in (
            ("claude", "", [], []),
            ("/stub/claude", "", ["--x"], ["--x"]),
            ("/stub/claude", "a model", ["--a", "", "b"], ["--model", "a model", "--a", "", "b"])):
        argv, _ = spec(run_leaf, binary=binary, model=model, extra=extra)
        at = argv.index("--settings") + 1
        [settings] = leaf_settings(argv)
        entries = settings["hooks"]["PreToolUse"]
        assert any(entry["matcher"] == "Bash" and any("leaf_search_ban.py" in hook["command"] for hook in entry["hooks"])
                   for entry in entries)
        without_hooks = {key: value for key, value in settings.items() if key != "hooks"}
        assert without_hooks == expected_settings
        assert argv[:at] + argv[at + 1:] == [binary, *head, *limits, "--settings", *tools, *tail]


def test_4013_veri_effort_verifier_adds_no_effort_to_a_leaf_the_caller_launched_without_one(run_leaf, monkeypatch):
    """A develop-*, revise-* or adjudicate-* leaf is launched as supervise.sh <name> run-leaf.sh <prompt> <flags>,
    with no --effort among the flags; run-leaf.sh must not add one from the verifier's knob."""
    monkeypatch.setenv("VERI_EFFORT_VERIFIER", "low")
    argv, _ = spec(run_leaf, {"PATH": "/usr/bin", "VERI_EFFORT_VERIFIER": "low"}, model="opus",
                   extra=["--permission-mode", "bypassPermissions"])
    assert "--effort" not in argv


def test_launch_spec_leaves_a_model_flag_in_the_callers_arguments_alone(run_leaf):
    argv, _ = spec(run_leaf, model="sonnet", extra=["--model", "haiku"])
    assert argv.count("--model") == 1 and argv[-2:] == ["--model", "haiku"]


def test_launch_spec_sets_the_private_git_config_whatever_the_caller_held(run_leaf):
    _, env = spec(run_leaf, {"GIT_CONFIG_GLOBAL": "/operator/gitconfig"}, git_path="/tmp/private")
    assert env["GIT_CONFIG_GLOBAL"] == "/tmp/private"


@pytest.mark.parametrize("name,held", [
    ("PYTHONDONTWRITEBYTECODE", "0"),
    ("FORCE_PROMPT_CACHING_5M", ""),
    ("CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", "0"),
])
def test_launch_spec_forces_the_flag_to_1_whatever_the_caller_held_or_left_unset(run_leaf, name, held):
    assert spec(run_leaf, {name: held})[1][name] == "1"
    assert spec(run_leaf, {})[1][name] == "1"


def test_launch_spec_names_the_given_bash_as_shell_and_claude_code_shell_whatever_the_caller_held(run_leaf):
    _, env = spec(run_leaf, {"SHELL": "/bin/zsh", "CLAUDE_CODE_SHELL": "/bin/zsh"}, shell="/opt/bash")
    assert (env["SHELL"], env["CLAUDE_CODE_SHELL"]) == ("/opt/bash", "/opt/bash")


def test_launch_spec_sets_both_bash_tool_timeouts_to_the_cap_in_milliseconds(run_leaf):
    _, env = spec(run_leaf, seconds="120")
    assert (env["BASH_DEFAULT_TIMEOUT_MS"], env["BASH_MAX_TIMEOUT_MS"]) == ("120000", "120000")


def test_launch_spec_keeps_each_bash_tool_timeout_the_caller_set_and_fills_only_the_other(run_leaf):
    _, env = spec(run_leaf, {"BASH_DEFAULT_TIMEOUT_MS": "5"}, seconds="120")
    assert (env["BASH_DEFAULT_TIMEOUT_MS"], env["BASH_MAX_TIMEOUT_MS"]) == ("5", "120000")
    _, env = spec(run_leaf, {"BASH_MAX_TIMEOUT_MS": "7"}, seconds="120")
    assert (env["BASH_DEFAULT_TIMEOUT_MS"], env["BASH_MAX_TIMEOUT_MS"]) == ("120000", "7")


@pytest.mark.parametrize("seconds", ["abc", "", "1.5"])
def test_launch_spec_raises_value_error_for_a_cap_that_is_not_a_whole_number(run_leaf, seconds):
    with pytest.raises(ValueError):
        spec(run_leaf, seconds=seconds)


def test_launch_spec_puts_the_guard_first_on_path_whether_the_caller_held_one_or_not(run_leaf):
    guard = os.path.normpath(os.path.join(os.path.realpath(__file__), "..", "..", "..", "..", "leaf-guard"))
    assert spec(run_leaf, {"PATH": "/usr/bin"})[1]["PATH"] == guard + os.pathsep + "/usr/bin"
    assert spec(run_leaf, {})[1]["PATH"] == guard + os.pathsep


def test_launch_spec_drops_the_shims_locale_marker_and_pythoncoerceclocale_only_when_the_marker_is_1(run_leaf):
    _, env = spec(run_leaf, {"VERI_SHIM_SET_COERCE": "1", "PYTHONCOERCECLOCALE": "0"}, coerce_marker="1")
    assert "VERI_SHIM_SET_COERCE" not in env and "PYTHONCOERCECLOCALE" not in env
    for marker in ("0", ""):
        _, env = spec(run_leaf, {"VERI_SHIM_SET_COERCE": marker, "PYTHONCOERCECLOCALE": "0"},
                      coerce_marker=marker)
        assert (env["VERI_SHIM_SET_COERCE"], env["PYTHONCOERCECLOCALE"]) == (marker, "0")
    _, env = spec(run_leaf, {"PYTHONCOERCECLOCALE": "0"})
    assert env["PYTHONCOERCECLOCALE"] == "0"


def test_launch_spec_removes_the_conductors_session_variables_and_values_carrying_its_session_id(run_leaf):
    _, env = spec(run_leaf, {"CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "abc123", "CLAUDE_PID": "9",
                             "CLAUDE_AUTO_BACKGROUND_TASKS": "1", "CARRIER": "x-abc123-y",
                             "VERI_KEEP": "abc123", "CLAUDE_BIN": "abc123", "HOME": "ok", "PATH": "/p"})
    assert sorted(env) == ["BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS",
                           "CLAUDE_BIN", "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", "CLAUDE_CODE_SHELL",
                           "FORCE_PROMPT_CACHING_5M", "GIT_CONFIG_GLOBAL", "HOME", "PATH",
                           "PYTHONDONTWRITEBYTECODE", "SHELL", "VERI_KEEP"]


def test_launch_spec_passes_an_allow_listed_variable_through_and_leaves_the_incoming_environment_untouched(run_leaf):
    held = {"VERI_TEST_CMD": "make", "CLAUDE_CODE_SESSION_ID": "s", "VERI_SHIM_SET_COERCE": "1", "PATH": "/p"}
    before = dict(held)
    _, env = spec(run_leaf, held, coerce_marker="1")
    assert env["VERI_TEST_CMD"] == "make" and held == before


ALLOWED = {"PATH": "/usr/bin", "HOME": "/h", "TMPDIR": "/t", "PWD": "/w", "USER": "u", "LOGNAME": "u",
           "LANG": "C", "LC_ALL": "C", "LC_CTYPE": "C", "VERI_TEST_CMD": "make", "CLAUDE_BIN": "/c",
           "REVISE_BUDGET": "3", "VERIFY_LEAF_ARGS": "--x", "PYTHONCOERCECLOCALE": "0",
           "ANTHROPIC_API_KEY": "k", "CLAUDE_CODE_OAUTH_TOKEN": "o", "ANTHROPIC_BASE_URL": "b",
           "CLAUDE_CONFIG_DIR": "d", "HTTPS_PROXY": "p", "HTTP_PROXY": "p", "NO_PROXY": "n",
           "NODE_EXTRA_CA_CERTS": "c"}


def test_3976_launch_spec_passes_only_allow_listed_names_and_drops_every_credential_no_list_names(run_leaf):
    _, env = spec(run_leaf, {**ALLOWED, "GH_TOKEN": "g", "GITHUB_TOKEN": "g", "AWS_SECRET_ACCESS_KEY": "a",
                             "SOME_UNLISTED": "s"})
    assert not {"GH_TOKEN", "GITHUB_TOKEN", "AWS_SECRET_ACCESS_KEY", "SOME_UNLISTED"} & set(env)
    assert {name: env[name] for name in ALLOWED if name != "PATH"} == {
        name: value for name, value in ALLOWED.items() if name != "PATH"}


def test_3976_veri_leaf_env_adds_its_names_to_the_allow_list_and_no_other(run_leaf):
    _, env = spec(run_leaf, {"VERI_LEAF_ENV": "JAVA_HOME", "JAVA_HOME": "/jdk", "GH_TOKEN": "g"})
    assert (env.get("JAVA_HOME"), "GH_TOKEN" in env) == ("/jdk", False)


def test_3976_ssh_auth_sock_reaches_a_develop_and_a_verify_leaf_and_gh_token_reaches_neither(run_leaf):
    verify = importlib.import_module("veri.verify")
    held = {"SSH_AUTH_SOCK": "/agent.sock", "GH_TOKEN": "g"}
    for extra in (["--permission-mode", "bypassPermissions"], verify.LEAF_ARGS):
        _, env = spec(run_leaf, held, extra=extra)
        assert (env.get("SSH_AUTH_SOCK"), "GH_TOKEN" in env) == ("/agent.sock", False)


def leaf_settings(argv):
    """Every --settings value of a leaf's argv, parsed."""
    return [json.loads(argv[at + 1]) for at, word in enumerate(argv) if word == "--settings"]


def test_a_verify_leaf_has_one_settings_carrying_the_write_ban_pre_tool_use_hook_and_a_develop_or_revise_leaf_has_none(run_leaf):
    verify = importlib.import_module("veri.verify")
    ban = os.path.join(os.path.dirname(os.path.abspath(verify.__file__)), "verifier_write_ban.py")
    develop, _ = spec(run_leaf, model="sonnet", extra=["--permission-mode", "bypassPermissions"])
    verifier, _ = spec(run_leaf, model="sonnet", extra=verify.LEAF_ARGS)

    [settings] = leaf_settings(verifier)
    [developer] = leaf_settings(develop)
    write_ban = {"matcher": "Write|Edit|MultiEdit|NotebookEdit", "hooks": [
        {"type": "command", "command": shlex.join([sys.executable, ban]) + " || exit 2"}]}
    assert write_ban in settings.pop("hooks")["PreToolUse"]
    developer_hooks = developer.pop("hooks")
    matchers = {event: [entry["matcher"] for entry in entries] for event, entries in developer_hooks.items()}
    assert matchers == {"PreToolUse": ["Bash"]}
    assert settings == developer


def test_a_develop_leaf_settings_carry_the_bash_search_ban_pre_tool_use_hook(run_leaf):
    develop, _ = spec(run_leaf, model="sonnet", extra=["--permission-mode", "bypassPermissions"])

    [settings] = leaf_settings(develop)
    entries = settings.get("hooks", {}).get("PreToolUse", [])
    commands = [hook["command"] for entry in entries if entry["matcher"] == "Bash" for hook in entry["hooks"]]
    assert any("leaf_search_ban.py" in command for command in commands)


def test_a_verify_leaf_settings_carry_both_the_write_ban_and_the_bash_search_ban_pre_tool_use_hooks(run_leaf):
    verify = importlib.import_module("veri.verify")
    verifier, _ = spec(run_leaf, model="sonnet", extra=verify.LEAF_ARGS)

    [settings] = leaf_settings(verifier)
    entries = settings.get("hooks", {}).get("PreToolUse", [])
    commands = {entry["matcher"]: [hook["command"] for hook in entry["hooks"]] for entry in entries}
    assert any("verifier_write_ban.py" in command for command in commands.get("Write|Edit|MultiEdit|NotebookEdit", []))
    assert any("leaf_search_ban.py" in command for command in commands.get("Bash", []))


@pytest.mark.parametrize("tools", [None, "Bash,Read"])
def test_a_verify_leaf_gets_the_tools_value_a_develop_leaf_gets_and_no_disallowed_tools(run_leaf, monkeypatch, tools):
    if tools is not None:
        monkeypatch.setenv("VERI_LEAF_TOOLS", tools)
    verify = importlib.import_module("veri.verify")
    develop, _ = spec(run_leaf, extra=["--permission-mode", "bypassPermissions"])
    verifier, _ = spec(run_leaf, extra=verify.LEAF_ARGS)

    def given(argv):
        return [argv[at + 1] for at, word in enumerate(argv) if word == "--tools"]
    assert (given(verifier), "--disallowedTools" in verifier) == ([tools or "Bash,Read,Edit,Write,Grep,Glob"], False)
    assert given(develop) == given(verifier)


def test_every_json_object_a_caller_passes_as_settings_is_merged_into_the_one_settings_flag(run_leaf):
    argv, _ = spec(run_leaf, extra=["--settings", '{"hooks": {"PreToolUse": []}}', "--x",
                                    "--settings", '{"env": {"A": "1"}}'])
    [settings] = leaf_settings(argv)
    caller_entry = {"matcher": "Bash", "hooks": [{"type": "command", "command": "true"}]}
    argv2, _ = spec(run_leaf, extra=["--settings", json.dumps({"hooks": {"PreToolUse": [caller_entry]}})])
    [settings2] = leaf_settings(argv2)
    assert caller_entry in settings2["hooks"]["PreToolUse"]
    assert (settings["env"], settings["autoMemoryEnabled"], argv[-1]) == ({"A": "1"}, False, "--x")


@pytest.mark.parametrize("value", ["/etc/leaf-settings.json", "[1]", "{not json"])
def test_main_refuses_a_callers_settings_that_is_not_a_json_object_with_exit_2_naming_it_and_launches_nothing(
        run_leaf, value, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    calls = fake_processes()

    code, out, err = run_cli(run_leaf, [str(prompt), "--settings", value])

    assert (code, out, err, calls) == (
        2, "", "run-leaf.sh: --settings %r is not a JSON object, so it cannot be merged into the leaf's"
               " one --settings\n" % value, [])


def test_3976_a_veri_leaf_env_name_veri_redact_vars_also_names_passes_with_one_stderr_line_naming_it_never_its_value(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("VERI_LEAF_ENV", "GH_TOKEN JAVA_HOME"), ("GH_TOKEN", "ghvalue-not-printed"),
                        ("JAVA_HOME", "/jdk")):
        monkeypatch.setenv(name, value)
    launched = fake_processes.answers({"claude": FileNotFoundError(2, "No such file or directory")})

    _, _, err = run_cli(run_leaf, [str(prompt)])

    [(_, kwargs)] = launched.seen
    named = [line for line in err.splitlines() if "GH_TOKEN" in line]
    assert (len(named), "ghvalue-not-printed" in err, "JAVA_HOME" in err) == (1, False, False)
    assert kwargs["env"]["GH_TOKEN"] == "ghvalue-not-printed"


def test_3976_one_stderr_line_names_each_veri_leaf_env_item_that_is_not_a_variable_name_and_the_leaf_still_launches(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("VERI_LEAF_ENV", "A=B JAVA_* 9LIVES UNSET_BUT_VALID")):
        monkeypatch.setenv(name, value)
    launched = fake_processes.answers({"claude": FileNotFoundError(2, "No such file or directory")})

    _, _, err = run_cli(run_leaf, [str(prompt)])

    named = [line for line in err.splitlines() if "VERI_LEAF_ENV" in line]
    assert (len(named), [item in named[0] for item in ("A=B", "JAVA_*", "9LIVES")] if named else None,
            "UNSET_BUT_VALID" in err, len(launched.seen)) == (1, [True, True, True], False, 1)


def test_in_a_cloud_session_a_leaf_gets_claude_code_oauth_token_from_veri_oauth_token(run_leaf):
    _, env = spec(run_leaf, {"PATH": "/p", "CLAUDE_CODE_REMOTE": "true", "VERI_OAUTH_TOKEN": "tok"})
    assert env.get("CLAUDE_CODE_OAUTH_TOKEN") == "tok"


def test_a_non_empty_claude_code_oauth_token_already_in_the_environment_is_kept_over_veri_oauth_token(run_leaf):
    _, env = spec(run_leaf, {"PATH": "/p", "CLAUDE_CODE_REMOTE": "true", "VERI_OAUTH_TOKEN": "tok",
                             "CLAUDE_CODE_OAUTH_TOKEN": "own"})
    assert env.get("CLAUDE_CODE_OAUTH_TOKEN") == "own"


@pytest.mark.parametrize("remote", [{}, {"CLAUDE_CODE_REMOTE": "false"}, {"CLAUDE_CODE_REMOTE": ""}])
def test_outside_a_cloud_session_a_leaf_still_gets_claude_code_oauth_token_from_veri_oauth_token(run_leaf, remote):
    _, env = spec(run_leaf, {"PATH": "/p", "VERI_OAUTH_TOKEN": "tok", **remote})
    assert env.get("CLAUDE_CODE_OAUTH_TOKEN") == "tok"


@pytest.mark.parametrize("token", [{"VERI_OAUTH_TOKEN": ""}, {}])
def test_in_a_cloud_session_an_empty_or_unset_veri_oauth_token_sets_no_claude_code_oauth_token(
        run_leaf, leaf_launch_env, token):
    environ = {"PATH": "/p", "CLAUDE_CODE_REMOTE": "true", **token}
    _, env = spec(run_leaf, environ)
    assert (leaf_launch_env.cloud_oauth_token(environ), env.get("CLAUDE_CODE_OAUTH_TOKEN")) == (None, None)


def test_5581_launch_spec_passes_is_sandbox_to_the_leaf_so_a_root_cloud_leaf_is_not_refused_bypass_permissions(
        run_leaf):
    _, env = spec(run_leaf, {"PATH": "/usr/bin", "IS_SANDBOX": "1"})
    assert env.get("IS_SANDBOX") == "1"


def test_5581_launch_spec_invents_no_is_sandbox_when_the_parent_environment_has_none(run_leaf):
    _, env = spec(run_leaf, {"PATH": "/usr/bin"})
    assert "IS_SANDBOX" not in env


def test_5866_launch_spec_drops_to_a_non_root_uid_ahead_of_claude_in_a_remote_session_run_as_root(run_leaf):
    argv, _ = run_leaf.launch_spec({"PATH": "/usr/bin", "CLAUDE_CODE_REMOTE": "true"}, run_leaf.LeafCommand("claude"),
                                   run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))
    prefix = argv[:argv.index("claude")]
    reuids = [arg.split("=", 1)[1] for arg in prefix if arg.startswith("--reuid=")]
    assert len(reuids) == 1 and int(reuids[0]) != 0


def test_5866_launch_spec_returns_the_same_argv_and_env_for_uid_0_as_for_another_uid_when_the_remote_flag_is_unset(
        run_leaf):
    environ = {"PATH": "/usr/bin", "HOME": "/root"}
    command = run_leaf.LeafCommand("claude")
    root = run_leaf.launch_spec(environ, command, run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))
    other = run_leaf.launch_spec(environ, command, run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=1234))
    assert root == other


def test_5866_launch_spec_returns_the_same_argv_and_env_for_a_non_root_uid_with_the_remote_flag_as_without_it(
        run_leaf):
    base = {"PATH": "/usr/bin", "HOME": "/home/u", "VERI_OAUTH_TOKEN": "tok"}
    command, host = run_leaf.LeafCommand("claude"), run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=1234)
    remote = run_leaf.launch_spec({**base, "CLAUDE_CODE_REMOTE": "true"}, command, host)
    plain = run_leaf.launch_spec(base, command, host)
    assert remote == plain


def test_5866_launch_spec_sets_all_five_ca_bundle_variables_to_the_session_bundle_for_a_root_cloud_launch(run_leaf):
    bundle = "/etc/session-ca.pem"
    _, env = run_leaf.launch_spec({"PATH": "/usr/bin", "CLAUDE_CODE_REMOTE": "true", "NODE_EXTRA_CA_CERTS": bundle},
                                  run_leaf.LeafCommand("claude"),
                                  run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))
    names = ("SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "GIT_SSL_CAINFO", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE")
    assert {name: env.get(name) for name in names} == dict.fromkeys(names, bundle)


def test_5866_launch_spec_puts_veri_venv_bin_ahead_of_every_session_path_entry_for_a_root_cloud_launch(run_leaf):
    session_path = ["/usr/local/bin", "/usr/bin", "/bin"]
    _, env = run_leaf.launch_spec({"PATH": os.pathsep.join(session_path), "CLAUDE_CODE_REMOTE": "true",
                                   "VERI_VENV": "/opt/veri-venv"},
                                  run_leaf.LeafCommand("claude"),
                                  run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))
    entries = env["PATH"].split(os.pathsep)
    venv_bin = "/opt/veri-venv/bin"
    assert venv_bin in entries and all(entries.index(venv_bin) < entries.index(p) for p in session_path)


def test_6110_a_root_cloud_leaf_with_veri_venv_unset_gets_the_session_homes_default_venv_right_after_the_guard(
        run_leaf, monkeypatch):
    import pwd
    monkeypatch.setattr(pwd, "getpwnam", lambda name: pwd.struct_passwd(
        (name, "x", 1000, 1000, "", "/home/leaf-user", "/bin/sh")))
    session_path = ["/usr/local/bin", "/usr/bin", "/bin"]
    _, env = run_leaf.launch_spec({"PATH": os.pathsep.join(session_path), "HOME": "/session-home",
                                   "CLAUDE_CODE_REMOTE": "true"},
                                  run_leaf.LeafCommand("claude"),
                                  run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))
    venv = "/session-home/.veri-tools/venv"
    guard = os.path.normpath(os.path.join(os.path.realpath(__file__), "..", "..", "..", "..", "leaf-guard"))
    assert (env.get("VERI_VENV"), env["PATH"].split(os.pathsep)) == (
        venv, [guard, venv + "/bin"] + session_path)


def test_6110_a_root_cloud_leaf_with_veri_venv_set_keeps_it_and_gets_its_bin_right_after_the_guard(run_leaf):
    session_path = ["/usr/local/bin", "/usr/bin", "/bin"]
    _, env = run_leaf.launch_spec({"PATH": os.pathsep.join(session_path), "HOME": "/session-home",
                                   "CLAUDE_CODE_REMOTE": "true", "VERI_VENV": "/opt/veri-venv"},
                                  run_leaf.LeafCommand("claude"),
                                  run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))
    assert (env.get("VERI_VENV"), env["PATH"].split(os.pathsep)) == (
        "/opt/veri-venv", [run_leaf.GUARD, "/opt/veri-venv/bin"] + session_path)


def test_5866_a_root_cloud_launch_hands_the_token_to_the_dropped_claude_through_its_env_alone(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    token = "oauth-secret-5866"
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true"), ("VERI_OAUTH_TOKEN", token)):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    launched = fake_processes.answers({"setpriv": FileNotFoundError(2, "No such file or directory")})

    _, out, err = run_cli(run_leaf, [str(prompt)])

    [(argv, kwargs)] = launched.seen
    logs = [p.read_text(errors="replace") for p in tmp_path.rglob("*") if p.is_file()]
    assert (kwargs["env"].get("CLAUDE_CODE_OAUTH_TOKEN"), argv[0],
            any(token in element for element in argv), token in out, token in err,
            any(token in text for text in logs)) == (token, "setpriv", False, False, False, False)


def test_5866_a_root_cloud_launch_names_a_non_root_readable_git_config_with_signing_off_and_no_signing_helper(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    import configparser
    import stat
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    (tmp_path / ".gitconfig").write_text(
        "[gpg]\n\tformat = ssh\n[gpg \"ssh\"]\n\tprogram = /bin/signer\n[user]\n\tsigningkey = key\n"
        "[commit]\n\tgpgsign = true\n")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true")):
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    seen = []

    def launch(line, **kwargs):
        path = kwargs["env"]["GIT_CONFIG_GLOBAL"]
        seen.append((os.stat(path), open(path).read()))
        raise FileNotFoundError(2, "No such file or directory")

    fake_processes.answers({"setpriv": launch})

    run_cli(run_leaf, [str(prompt)])

    [(info, text)] = seen
    config = configparser.ConfigParser(strict=False)
    config.read_string(text)
    assert info.st_uid == 1000 or info.st_mode & stat.S_IROTH
    assert config.get("commit", "gpgsign", fallback=None) == "false"
    assert not config.has_option("gpg", "format")
    assert not config.has_option('gpg "ssh"', "program")
    assert not config.has_option("user", "signingkey")


def test_5866_a_root_cloud_launch_has_the_non_root_users_home_as_home_where_setup_left_its_gh_credentials(
        run_leaf, tmp_path, monkeypatch):
    import pwd
    user_home = tmp_path / "userhome"
    monkeypatch.setattr(pwd, "getpwnam", lambda name: pwd.struct_passwd(
        (name, "x", 1000, 1000, "", str(user_home), "/bin/sh")))
    _, env = run_leaf.launch_spec({"PATH": "/usr/bin", "HOME": "/root", "CLAUDE_CODE_REMOTE": "true"},
                                  run_leaf.LeafCommand("claude"),
                                  run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))
    assert env["HOME"] == str(user_home)


@pytest.fixture
def root_cloud_git_config(run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    def launched_from(cwd):
        prompt = tmp_path / "leaf.prompt"
        prompt.write_text("hello")
        for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                            ("CLAUDE_CODE_REMOTE", "true")):
            monkeypatch.setenv(name, value)
        monkeypatch.setattr(os, "geteuid", lambda: 0)
        seen = []

        def launch(line, **kwargs):
            seen.append(open(kwargs["env"]["GIT_CONFIG_GLOBAL"]).read())
            raise FileNotFoundError(2, "No such file or directory")

        fake_processes.answers({"setpriv": launch})

        run_cli(run_leaf, [str(prompt)], cwd=cwd)

        [text] = seen
        return text

    return launched_from


def test_6004_a_root_cloud_leaf_launched_outside_any_git_working_tree_is_launched_with_no_safe_directory_in_its_git_config(
        run_leaf, tmp_path, root_cloud_git_config):
    import configparser
    assert run_leaf.top_level(str(tmp_path)) is None

    text = root_cloud_git_config(tmp_path)

    config = configparser.ConfigParser(strict=False)
    config.read_string(text)
    assert not config.has_option("safe", "directory")


def test_6004_a_root_cloud_leaf_launched_inside_a_git_working_tree_has_its_top_level_as_safe_directory_in_its_git_config(
        tmp_path, monkeypatch, root_cloud_git_config):
    import configparser
    tree = tmp_path / "tree"
    below = tree / "below"
    below.mkdir(parents=True)
    (tree / ".git").write_text("gitdir: elsewhere\n")
    monkeypatch.delenv("GIT_CONFIG_COUNT", raising=False)

    text = root_cloud_git_config(below)

    config = configparser.ConfigParser(strict=False, interpolation=None)
    config.read_string(text)
    assert config.get("safe", "directory", fallback="").strip('"') == str(tree)


def test_6004_a_leaf_launched_outside_a_cloud_root_session_gets_node_extra_ca_certs_exactly_as_the_caller_set_it(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    bundle = tmp_path / "session-ca.pem"
    bundle.write_text("certificate\n")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("NODE_EXTRA_CA_CERTS", str(bundle))):
        monkeypatch.setenv(name, value)
    launched = fake_processes.answers({"claude": FileNotFoundError(2, "No such file or directory")})

    for euid, remote in ((1234, "true"), (0, "false")):
        monkeypatch.setattr(os, "geteuid", lambda uid=euid: uid)
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
        run_cli(run_leaf, [str(prompt)])

    assert [kwargs["env"].get("NODE_EXTRA_CA_CERTS") for _, kwargs in launched.seen] == [str(bundle)] * 2


def test_6004_a_root_cloud_leaf_with_no_node_extra_ca_certs_is_launched_with_no_ca_bundle_variable(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    names = ("SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "GIT_SSL_CAINFO", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true")):
        monkeypatch.setenv(name, value)
    for name in (*names, "VERI_LEAF_ENV"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    launched = fake_processes.answers({"setpriv": FileNotFoundError(2, "No such file or directory")})

    run_cli(run_leaf, [str(prompt)])

    assert [sorted(set(names) & set(kwargs["env"])) for _, kwargs in launched.seen] == [[]]


def test_6004_a_root_cloud_leaf_gets_all_five_ca_bundle_variables_naming_one_readable_copy_in_tmpdir_of_roots_bundle(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    import pathlib
    import stat
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    root_home, tmpdir = tmp_path / "roothome", tmp_path / "tmp"
    (root_home / ".ccr").mkdir(parents=True)
    tmpdir.mkdir()
    bundle = root_home / ".ccr" / "ca-bundle.crt"
    bundle.write_text("certificate\n")
    bundle.chmod(0o600)
    for name, value in (("HOME", str(root_home)), ("TMPDIR", str(tmpdir)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true"), ("NODE_EXTRA_CA_CERTS", str(bundle))):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("VERI_LEAF_ENV", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    names = ("SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "GIT_SSL_CAINFO", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE")
    seen = []

    def launch(line, **kwargs):
        named = {kwargs["env"].get(name) for name in names}
        [copy] = named if len(named) == 1 else [None]
        if copy is None or copy == str(bundle):
            seen.append((named, None, None))
        else:
            info = os.stat(copy)
            seen.append((pathlib.Path(copy).is_relative_to(tmpdir), pathlib.Path(copy).read_text(),
                         info.st_uid == 1000 or bool(info.st_mode & stat.S_IROTH)))
        raise FileNotFoundError(2, "No such file or directory")

    fake_processes.answers({"setpriv": launch})

    run_cli(run_leaf, [str(prompt)])

    assert seen == [(True, "certificate\n", True)]


def test_6004_the_ca_bundle_copy_of_a_root_cloud_leaf_is_there_while_it_runs_and_gone_once_run_leaf_returns(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    bundle = tmp_path / "session-ca.pem"
    bundle.write_text("certificate\n")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true"), ("NODE_EXTRA_CA_CERTS", str(bundle))):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("VERI_LEAF_ENV", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    output = tmp_path / "leaf-output"
    output.write_text('{"type": "result", "result": "done"}\n')
    seen = []

    with open(output, "rb") as stdout:
        class RunningLeaf(process_fakes.FakePopen):
            def __init__(self, args, kwargs, *answer):
                super().__init__(args, kwargs, *answer)
                self.stdout = stdout
                self.copy = kwargs["env"]["NODE_EXTRA_CA_CERTS"]
                seen.append(("started", self.copy != str(bundle), os.path.isfile(self.copy)))

            def _finish(self, timeout=None):
                seen.append(("ending", self.copy != str(bundle), os.path.isfile(self.copy)))
                return super()._finish(timeout)

        monkeypatch.setattr(process_fakes, "FakePopen", RunningLeaf)
        launched = fake_processes.answers({"setpriv": (0, "", "")})

        code, out, _ = run_cli(run_leaf, [str(prompt)])

    [leaf] = launched.popens
    assert (code, "done" in out, seen, os.path.exists(leaf.copy)) == (
        0, True, [("started", True, True), ("ending", True, True)], False)


def test_6004_a_root_cloud_leaf_whose_node_extra_ca_certs_file_cannot_be_read_is_not_launched_and_the_file_is_named(
        run_leaf, tmp_path, monkeypatch, run_cli, fake_processes):
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    bundle = tmp_path / "absent-ca.pem"
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true"), ("NODE_EXTRA_CA_CERTS", str(bundle))):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("VERI_LEAF_ENV", raising=False)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    launched = fake_processes.answers({"setpriv": FileNotFoundError(2, "No such file or directory")})

    code, _, err = run_cli(run_leaf, [str(prompt)])

    lines = err.splitlines()
    assert (code, len(launched.seen), len(lines), str(bundle) in err) == (2, 0, 1, True)


def test_6038_launch_spec_given_a_leaf_command_and_a_leaf_host_holding_only_the_required_fields_launches_with_their_defaults(
        run_leaf):
    environ = {"PATH": "/usr/bin", "CLAUDE_CODE_REMOTE": "true", "VERI_SHIM_SET_COERCE": "1",
               "PYTHONCOERCECLOCALE": "0"}
    argv, env = run_leaf.launch_spec(environ, run_leaf.LeafCommand("/stub/claude"),
                                     run_leaf.LeafHost("/tmp/private", "/opt/bash", "120"))

    [settings] = leaf_settings(argv)
    assert (argv[0], "--model" in argv, argv[-2:]) == ("/stub/claude", False, ["--tools", "Bash,Read,Edit,Write,Grep,Glob"])
    assert settings["claudeMdExcludes"] == [os.path.join(os.path.expanduser("~"), ".claude", "CLAUDE.md")]
    assert (env["GIT_CONFIG_GLOBAL"], env["SHELL"], env["CLAUDE_CODE_SHELL"], env["BASH_MAX_TIMEOUT_MS"]) == (
        "/tmp/private", "/opt/bash", "/opt/bash", "120000")
    assert (env["VERI_SHIM_SET_COERCE"], env["PYTHONCOERCECLOCALE"]) == ("1", "0")


def test_6038_launch_spec_builds_the_argv_and_env_from_every_field_of_a_leaf_command_and_a_leaf_host(run_leaf):
    command = run_leaf.LeafCommand("/stub/claude", model="a model", extra=("--x",), toplevel="/top/tree",
                                   own_dir="/grader")
    host = run_leaf.LeafHost("/tmp/private", "/opt/bash", "120", coerce_marker="1", euid=0)

    argv, env = run_leaf.launch_spec({"PATH": "/usr/bin", "CLAUDE_CODE_REMOTE": "true", "VERI_SHIM_SET_COERCE": "1",
                                      "PYTHONCOERCECLOCALE": "0"}, command, host)

    [settings] = leaf_settings(argv)
    assert argv[0] == "setpriv" and "/stub/claude" in argv
    assert argv[-3:] == ["--model", "a model", "--x"]
    assert {"/grader/CLAUDE.md", "/top/CLAUDE.md", "/CLAUDE.md"} <= set(settings["claudeMdExcludes"])
    assert "/top/tree/CLAUDE.md" not in settings["claudeMdExcludes"]
    assert (env["GIT_CONFIG_GLOBAL"], env["CLAUDE_CODE_SHELL"], env["BASH_DEFAULT_TIMEOUT_MS"]) == (
        "/tmp/private", "/opt/bash", "120000")
    assert "VERI_SHIM_SET_COERCE" not in env and "PYTHONCOERCECLOCALE" not in env


def test_6038_launch_spec_given_parameter_objects_takes_the_user_and_the_environment_from_its_arguments_alone(
        run_leaf, monkeypatch):
    def unread():
        raise AssertionError("launch_spec read os.geteuid")

    monkeypatch.setattr(os, "geteuid", unread)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setenv("VERI_PROCESS_ONLY", "x")
    command = run_leaf.LeafCommand("claude")

    for environ, euid in (({"PATH": "/usr/bin"}, 0), ({"PATH": "/usr/bin", "CLAUDE_CODE_REMOTE": "true"}, None)):
        argv, env = run_leaf.launch_spec(environ, command, run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900",
                                                                             euid=euid))
        assert (argv[0], "VERI_PROCESS_ONLY" in env) == ("claude", False)


@pytest.mark.parametrize("extra,seconds,error", [
    ((), "1.5", "ValueError"),
    (("--settings", "[1]"), "900", "UnmergeableSettings"),
])
def test_6038_launch_spec_given_parameter_objects_raises_for_a_bad_cap_or_unmergeable_settings(
        run_leaf, extra, seconds, error):
    expected = {"ValueError": ValueError, "UnmergeableSettings": run_leaf.UnmergeableSettings}[error]
    with pytest.raises(expected):
        run_leaf.launch_spec({"PATH": "/usr/bin"}, run_leaf.LeafCommand("claude", extra=extra),
                             run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", seconds))


@pytest.mark.parametrize("name,fields", [("LeafCommand", ("claude",)), ("LeafHost", ("/g", "/opt/bash", "900"))])
def test_6038_a_launch_spec_parameter_object_cannot_be_changed_after_it_is_made(run_leaf, name, fields):
    made = getattr(run_leaf, name)(*fields)
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(made, dataclasses.fields(made)[0].name, "other")


@pytest.mark.parametrize("name", ["missing", "."], ids=["a missing file", "a directory"])
def test_6132_a_token_file_that_cannot_be_read_reads_as_no_token(leaf_launch_env, tmp_path, name):
    assert leaf_launch_env.cloud_oauth_token({"VERI_OAUTH_TOKEN_FILE": str(tmp_path / name)}) is None


@pytest.mark.parametrize("environ,expected", [({"VERI_OAUTH_TOKEN": "tok"}, "tok"),
                                              ({"CLAUDE_CODE_OAUTH_TOKEN": "own"}, None)],
                         ids=["veri token set", "claude code token set"])
def test_6132_a_token_file_holding_another_value_changes_no_answer(leaf_launch_env, tmp_path, environ, expected):
    token_file = tmp_path / "oauth-token-6132"
    token_file.write_text("file-token")
    assert leaf_launch_env.cloud_oauth_token({**environ, "VERI_OAUTH_TOKEN_FILE": str(token_file)}) == expected


def test_6132_a_leaf_holds_neither_veri_oauth_token_name_even_when_veri_leaf_env_names_them(run_leaf):
    _, env = spec(run_leaf, {"PATH": "/p", "VERI_OAUTH_TOKEN": "tok", "VERI_OAUTH_TOKEN_FILE": "/t/oauth-token-6132",
                             "VERI_LEAF_ENV": "VERI_OAUTH_TOKEN VERI_OAUTH_TOKEN_FILE"})
    assert sorted({"VERI_OAUTH_TOKEN", "VERI_OAUTH_TOKEN_FILE"} & set(env)) == []
