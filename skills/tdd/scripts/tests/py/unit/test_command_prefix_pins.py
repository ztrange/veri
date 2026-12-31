"""Characterization pins: what the search-ban hook does with a search written behind other words."""
import importlib
import json

import pytest

REFUSAL = "leaf-search-ban: the script paths are in your prompt; bail rather than search the disk\n"
SLOW_REFUSAL = ("leaf-search-ban: a repeat count over 100 can take minutes on long lines; "
                "use grep -P or a repeat count of 100 or less\n")


@pytest.fixture
def hook(run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    def run(command):
        call = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})
        return run_cli(ban, [], stdin=call)

    return run


@pytest.mark.parametrize("before", ["sudo", "env", "command", "exec", "nohup", "time", "nice", "VAR=value", "VAR="])
def test_a_search_behind_a_leading_word_is_refused(before, hook):
    assert hook(f"{before} find / -name x") == (2, "", REFUSAL)


@pytest.mark.parametrize("command", [
    "xargs find /",
    "xargs -0 find /",
    "xargs -r find /",
    "xargs -0 -r -t find /",
    "xargs -n 1 find /",
    "xargs -I {} find /",
    "xargs -L 1 find /",
    "xargs -P 4 find /",
    "xargs -s 100 find /",
    "xargs -d , find /",
    "xargs -E END find /",
    "xargs -a list.txt find /",
    "xargs -n1 find /",
    "ls | xargs -n 1 -P 4 locate",
])
def test_a_search_behind_xargs_and_its_options_is_refused(command, hook):
    assert hook(command) == (2, "", REFUSAL)


@pytest.mark.parametrize("command", [
    "sudo env find /",
    "A=1 B=2 nohup nice find /",
    "time command exec find /",
    "sudo VAR=value xargs -0 -n 1 nice find /",
    "xargs xargs -n 1 find /",
])
def test_a_search_behind_several_leading_words_in_a_row_is_refused(command, hook):
    assert hook(command) == (2, "", REFUSAL)


@pytest.mark.parametrize("command", ["sudo find . -name x", "xargs -n 1 find skills/", "VAR=/ find .",
                                     "xargs -I find /", "echo sudo find /"])
def test_a_line_whose_command_is_no_wide_search_is_let_through(command, hook):
    assert hook(command) == (0, "", "")


@pytest.mark.parametrize("command", [
    "sudo -u root find /",
    "sudo -u find /",
    "sudo -E find /",
    "env -i find /",
    "nice -n 5 find /",
    "time -p find /",
    "/usr/bin/sudo find /",
    "xargs --max-args 1 find /",
    "xargs -0n 1 find /",
])
def test_a_search_behind_a_leading_word_written_this_way_is_let_through_today(command, hook):
    assert hook(command) == (0, "", "")


@pytest.mark.parametrize("command", ["sudo", "env", "command", "exec", "nohup", "time", "nice", "VAR=value",
                                     "xargs", "xargs -0", "xargs -n", "xargs -n 1", "sudo env VAR=1 xargs"])
def test_a_line_of_leading_words_only_is_let_through(command, hook):
    assert hook(command) == (0, "", "")


@pytest.mark.parametrize("command", ["sudo grep 'a{101}' f", "xargs -n 1 grep 'a{101}'", "VAR=1 nice egrep 'a{101}' f"])
def test_a_slow_grep_behind_leading_words_is_refused(command, hook):
    assert hook(command) == (2, "", SLOW_REFUSAL)
