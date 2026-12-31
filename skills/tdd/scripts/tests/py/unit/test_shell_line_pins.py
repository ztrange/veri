"""Characterization pins for the shell lines the leaf_search_ban.py hook command reads."""
import importlib
import json

import pytest

REFUSAL = "leaf-search-ban: the script paths are in your prompt; bail rather than search the disk"
BLOCKED = (2, "", REFUSAL + "\n")
UNPARSED = (2, "", REFUSAL + " (the command does not parse)\n")
ALLOWED = (0, "", "")


@pytest.fixture
def hook(run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    def call(command):
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
        return run_cli(ban, [], stdin=json.dumps(payload))

    return call


@pytest.mark.parametrize("separator", ["(", ")", "<", ">", ";", "|", "&", "\n"],
                         ids=["open", "close", "less", "greater", "semicolon", "pipe", "ampersand", "newline"])
@pytest.mark.parametrize("line", ["echo a {} find / -name x", "echo a{}find / -name x"], ids=["spaced", "glued"])
def test_6708_pins_the_refusal_of_a_search_after_a_separator(hook, line, separator):
    assert hook(line.format(separator)) == BLOCKED


@pytest.mark.parametrize("command", ["find\t/ -name x", 'find "/" -name x', "find $HOME -name x", "echo a;;find / -name x"])
def test_6708_pins_the_refusal_of_a_search_spelled_with_a_tab_a_quoted_root_a_variable_or_a_doubled_separator(
        hook, command):
    assert hook(command) == BLOCKED


@pytest.mark.parametrize("command", [
    'echo "a ; find / -name x"', 'echo "a;find / -name x"', "echo 'x | locate y'", 'echo ";x" find / -name x',
    'echo "x;" find / -name x', "echo a\\; find / -name x"])
def test_6708_pins_a_separator_inside_a_quoted_or_escaped_word_as_part_of_that_word(hook, command):
    assert hook(command) == ALLOWED


@pytest.mark.parametrize("command", [
    "echo a # ; find / -name x", "echo a #;find / -name x", "echo a#;find / -name x", "ls # x\nfind / -name x",
    "find / # x"])
def test_6708_pins_the_refusal_of_a_line_holding_a_hash_and_a_search(hook, command):
    assert hook(command) == BLOCKED


@pytest.mark.parametrize("command", ["echo # find / -name x", "# find / -name x"])
def test_6708_pins_a_hash_as_an_ordinary_word(hook, command):
    assert hook(command) == ALLOWED


@pytest.mark.parametrize("command", [
    'echo "" find / -name x', "echo '' locate x", 'echo ";" find / -name x', 'echo "&&" find / -name x',
    "echo '()<>|&;' find / -name x", 'echo "\n" find / -name x'],
    ids=["empty-double", "empty-single", "semicolon", "two-ampersands", "every-mark", "newline"])
def test_6708_pins_an_empty_or_separator_only_quoted_word_as_ending_the_command(hook, command):
    assert hook(command) == BLOCKED


@pytest.mark.parametrize("command", ['echo " " find / -name x', 'echo "\t" find / -name x'], ids=["space", "tab"])
def test_6708_pins_a_blank_quoted_word_as_an_ordinary_word(hook, command):
    assert hook(command) == ALLOWED


@pytest.mark.parametrize("command", [
    'echo "a', "echo 'a", "echo a\\", 'ls; echo "', "ls # don't"],
    ids=["open-double", "open-single", "trailing-backslash", "after-separator", "quote-after-hash"])
def test_6708_pins_the_whole_line_for_a_command_that_does_not_parse(hook, command):
    assert hook(command) == UNPARSED
