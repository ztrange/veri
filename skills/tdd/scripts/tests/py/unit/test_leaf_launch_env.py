"""In-process cases for leaf_launch_env: what a leaf's environment holds."""
import importlib

import pytest


@pytest.fixture
def leaf_launch_env():
    return importlib.import_module("veri.leaf_launch_env")


@pytest.mark.parametrize("name", ["PATH", "HOME", "ANTHROPIC_API_KEY", "SSH_AUTH_SOCK", "IS_SANDBOX"])
def test_6201_leaf_passes_a_name_on_the_allow_list(leaf_launch_env, name):
    assert name in leaf_launch_env.LEAF_ENV_NAMES
    assert leaf_launch_env.leaf_passes(name)


@pytest.mark.parametrize("name", ["VERI_ISSUE", "LC_ALL"])
def test_6201_leaf_passes_a_name_under_an_allowed_prefix(leaf_launch_env, name):
    assert name.startswith(leaf_launch_env.LEAF_ENV_PREFIXES)
    assert leaf_launch_env.leaf_passes(name)


@pytest.mark.parametrize("name", ["GIT_CONFIG_GLOBAL", "SHELL", "BASH_MAX_TIMEOUT_MS"])
def test_6201_leaf_passes_a_name_the_launch_sets(leaf_launch_env, name):
    assert name in leaf_launch_env.SET_NAMES
    assert leaf_launch_env.leaf_passes(name)


@pytest.mark.parametrize("name", ["GH_TOKEN", "GITHUB_TOKEN", "GIT_SSH_COMMAND", "JAVA_HOME"])
def test_6201_leaf_passes_an_unlisted_name_only_when_it_is_among_the_added_names(leaf_launch_env, name):
    assert not leaf_launch_env.leaf_passes(name)
    assert leaf_launch_env.leaf_passes(name, [name])


@pytest.mark.parametrize("name", ["VERI_OAUTH_TOKEN", "VERI_OAUTH_TOKEN_FILE"])
def test_6201_leaf_passes_never_passes_a_withheld_name_even_when_added(leaf_launch_env, name):
    assert name in leaf_launch_env.WITHHELD_NAMES
    assert not leaf_launch_env.leaf_passes(name, [name])


@pytest.mark.parametrize("environ,expected", [
    ({}, None),
    ({"VERI_OAUTH_TOKEN": ""}, None),
    ({"VERI_OAUTH_TOKEN": "tok"}, "tok"),
    ({"VERI_OAUTH_TOKEN": "tok", "CLAUDE_CODE_OAUTH_TOKEN": ""}, "tok"),
    ({"VERI_OAUTH_TOKEN": "tok", "CLAUDE_CODE_OAUTH_TOKEN": "own"}, None),
], ids=["nothing set", "empty veri token", "veri token", "empty claude code token", "claude code token"])
def test_6201_cloud_oauth_token_is_veri_oauth_token_unless_claude_code_holds_one(leaf_launch_env, environ,
                                                                                expected):
    assert leaf_launch_env.cloud_oauth_token(environ) == expected


@pytest.mark.parametrize("veri_token,expected", [({}, "file-token"), ({"VERI_OAUTH_TOKEN": ""}, "file-token"),
                                                 ({"VERI_OAUTH_TOKEN": "tok"}, "tok")],
                         ids=["unset", "empty", "set"])
def test_6201_cloud_oauth_token_reads_the_token_file_only_when_veri_oauth_token_is_unset_or_empty(
        leaf_launch_env, tmp_path, veri_token, expected):
    token_file = tmp_path / "oauth-token"
    token_file.write_text("file-token")
    environ = {**veri_token, "VERI_OAUTH_TOKEN_FILE": str(token_file)}
    assert leaf_launch_env.cloud_oauth_token(environ) == expected


def test_6201_leaf_environment_keeps_only_the_passed_names_and_leaves_its_input_unchanged(leaf_launch_env):
    environ = {"PATH": "/p", "LC_ALL": "C", "GH_TOKEN": "g", "JAVA_HOME": "/jdk"}
    held = dict(environ)
    assert leaf_launch_env.leaf_environment(environ) == {"PATH": "/p", "LC_ALL": "C"}
    assert environ == held


def test_6201_leaf_environment_adds_the_names_veri_leaf_env_lists(leaf_launch_env):
    environ = {"VERI_LEAF_ENV": "JAVA_HOME  GH_TOKEN", "JAVA_HOME": "/jdk", "GH_TOKEN": "g", "AWS_X": "a"}
    assert leaf_launch_env.leaf_environment(environ) == {
        "VERI_LEAF_ENV": "JAVA_HOME  GH_TOKEN", "JAVA_HOME": "/jdk", "GH_TOKEN": "g"}


def test_6201_leaf_environment_strips_the_conductors_session_variables(leaf_launch_env):
    environ = {"VERI_LEAF_ENV": "CLAUDE_CODE_SESSION_ID CLAUDE_PID CARRIER", "CLAUDE_CODE_SESSION_ID": "abc123", "CLAUDE_PID": "9",
               "CARRIER": "x-abc123-y", "PATH": "/abc123/bin"}
    assert leaf_launch_env.leaf_environment(environ) == {"VERI_LEAF_ENV": environ["VERI_LEAF_ENV"],
                                                         "PATH": "/abc123/bin"}


def test_6201_leaf_environment_sets_the_cloud_oauth_token_and_holds_neither_veri_token_name(leaf_launch_env):
    environ = {"VERI_OAUTH_TOKEN": "tok", "VERI_OAUTH_TOKEN_FILE": "/no/such/file"}
    assert leaf_launch_env.leaf_environment(environ) == {"CLAUDE_CODE_OAUTH_TOKEN": "tok"}
