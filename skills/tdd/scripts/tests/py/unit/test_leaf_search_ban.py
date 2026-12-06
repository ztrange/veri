"""In-process cases for veri/leaf_search_ban.py, the PreToolUse hook command that refuses a filesystem-wide search."""
import importlib
import json

import pytest


@pytest.mark.parametrize("command", ["find / -name x", "find ~ -name x", "find $HOME -name x", "find /Users -name x",
                                     "find /System -name x", "find /private -name x", "find /Volumes -name x"])
def test_main_5269_blocks_a_find_from_a_filesystem_wide_root_with_exit_2_and_one_line_telling_the_leaf_to_bail(
        command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")
    call = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})

    code, out, err = run_cli(ban, [], stdin=call)

    assert (code, out, err.count("\n"), "prompt" in err, "bail" in err) == (2, "", 1, True, True)


@pytest.mark.parametrize("command", ["find . -name x", "find skills/ -name x", 'find "$PWD" -name x', "git grep x"])
def test_main_5269_allows_a_scoped_search_or_a_non_search_command_with_exit_0_and_no_output(command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")
    call = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})

    code, out, err = run_cli(ban, [], stdin=call)

    assert (code, out, err) == (0, "", "")


@pytest.mark.parametrize("command", ["locate x", "mdfind x"])
def test_main_5269_blocks_a_whole_disk_index_search_with_exit_2_and_one_line_telling_the_leaf_to_bail(command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")
    call = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})

    code, out, err = run_cli(ban, [], stdin=call)

    assert (code, out, err.count("\n"), "prompt" in err, "bail" in err) == (2, "", 1, True, True)


def test_main_5269_blocks_an_fd_from_a_filesystem_wide_root_with_exit_2_and_one_line_telling_the_leaf_to_bail(run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")
    call = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "fd x /"}})

    code, out, err = run_cli(ban, [], stdin=call)

    assert (code, out, err.count("\n"), "prompt" in err, "bail" in err) == (2, "", 1, True, True)


@pytest.mark.parametrize("command", ["fd x skills/", "ls /"])
def test_main_5269_allows_a_scoped_fd_or_a_non_fd_command_ending_in_a_slash_with_exit_0_and_no_output(command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")
    call = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})

    code, out, err = run_cli(ban, [], stdin=call)

    assert (code, out, err) == (0, "", "")
