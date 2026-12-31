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


def _bash_call(command):
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})


@pytest.mark.parametrize("command", [
    "/usr/bin/find / -name x", "/usr/bin/locate x", "find /;ls", "find /&&ls", "ls||find /", "ls|find /", "ls;locate x",
    "find -L / -name x", "find . / -name x", "sudo locate x", "env locate x", "FOO=1 find / -name x",
    "sudo find / -name x", "find ~/ -name x", "find $HOME/ -name x", "find /Users/ -name x", "find // -name x",
    "find /tmp/../ -name x", "find /tmp/.. -name x", "find /./ -name x", "xargs find /", "ls | xargs find /",
    "ls | xargs -0 find /", "ls | xargs -n 1 find /", "ls | xargs -I {} find /"])
def test_main_5269_blocks_a_search_the_first_cut_missed_with_exit_2_and_one_line_telling_the_leaf_to_bail(
        command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err.count("\n"), "prompt" in err, "bail" in err) == (2, "", 1, True, True)


@pytest.mark.parametrize("command", [
    "git ls-files", "ls /find/x", "find /tmp/find/ -name x", "find . -name /", "find . -name x;ls /", "ls /;find .",
    "find /tmp -name x", "find /tmp/a/.. -name x", "ls | xargs grep find", "ls | xargs -n 1 echo /"])
def test_main_5269_allows_a_command_that_only_mentions_a_root_or_the_word_find_with_exit_0_and_no_output(
        command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err) == (0, "", "")


def test_main_5269_refuses_a_command_with_an_unterminated_quote_with_exit_2_and_a_one_line_message_not_a_traceback(
        run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call('find "/ -name x'))

    assert (code, out, err.count("\n"), "Traceback" in err, "bail" in err) == (2, "", 1, False, True)


def test_6708_ends_the_refusal_of_a_command_with_an_unterminated_quote_with_the_parse_error_in_parentheses(run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call('find "/ -name x'))

    assert (code, out, err.count("\n"), err.endswith("(the command does not parse)\n")) == (2, "", 1, True)


@pytest.mark.parametrize("command", [
    "LC_ALL=C grep -oE '.{0,100}x' f", "env LC_ALL=C grep -P '.{0,900}x' f", "grep -P '.{0,900}x' f",
    "grep -oP '.{0,900}x' f", "grep -o --perl-regexp '.{0,900}x' f", "grep -F '.{0,900}x' f",
    "grep -oE '.{0,100}x.{100}' f", """echo "grep -oE '.{0,900}x' f\"""", """git commit -m "grep -oE '.{0,900}x' f\""""])
def test_6481_allows_a_fast_search_or_a_mention_of_a_slow_one_with_exit_0_and_no_output(command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")
    call = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})

    code, out, err = run_cli(ban, [], stdin=call)

    assert (code, out, err) == (0, "", "")


@pytest.mark.parametrize("command", [
    "grep -oE '.{0,900}x' f", "grep -oE '.{900}x' f", "grep -oE '.{900,}x' f", r"grep -o '.\{0,900\}x' f",
    "grep -o -e '.{0,900}x' f", "egrep -o '.{0,900}x' f", "/usr/bin/grep -oE '.{0,900}x' f",
    "cat f | grep -oE '.{0,900}x'", "cd d && grep -oE '.{0,900}x' f", "ls | xargs grep -oE '.{0,900}x'",
    "LC_ALL=C.UTF-8 grep -oE '.{0,900}x' f", "grep -rE --include='*.PF' '.{0,900}x' d"])
def test_6481_blocks_a_grep_with_a_repeat_count_over_the_limit_with_exit_2_and_one_line_that_does_not_tell_it_to_bail(
        command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err.count("\n"), "minutes" in err, "long lines" in err, "repeat count" in err, "grep" in err,
            "bail" in err) == (2, "", 1, True, True, True, True, False)


@pytest.mark.parametrize("command", [
    'git commit -m "a\nfind / -name y"', """git commit -m "a\ngrep -oE '.{0,900}x' f\"""",
    "echo a \\\nfind / -name y", "echo a \\\ngrep -oE '.{0,900}x' f"])
def test_6481_allows_a_search_on_a_line_that_is_only_the_rest_of_another_command_with_exit_0_and_no_output(
        command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err) == (0, "", "")


@pytest.mark.parametrize("command,told", [
    ("cat f | \\\nfind / -name y", (False, True, False)), ("cat f | \\\ngrep -oE '.{0,900}x'", (True, False, False))])
def test_6481_blocks_a_search_continued_onto_the_next_line_with_exit_2_and_one_line_on_stderr(
        command, told, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err.count("\n"), "repeat count" in err, "bail" in err, "parse" in err) == (2, "", 1, *told)


@pytest.mark.parametrize("command,told", [
    ("echo a \\\\\nfind / -name y", (False, True, False)),
    ("echo a \\\\\ngrep -oE '.{0,900}x' f", (True, False, False))])
def test_6481_blocks_a_search_on_the_line_after_an_escaped_backslash_with_exit_2_and_one_line_on_stderr(
        command, told, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err.count("\n"), "repeat count" in err, "bail" in err, "parse" in err) == (2, "", 1, *told)


@pytest.mark.parametrize("command,told", [
    ("cd x\nfind / -name y", (False, True, False)), ("cd x\ngrep -oE '.{0,900}x' f", (True, False, False))])
def test_6481_blocks_a_search_on_the_second_line_of_a_command_with_exit_2_and_one_line_on_stderr(
        command, told, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err.count("\n"), "repeat count" in err, "bail" in err, "parse" in err) == (2, "", 1, *told)


def test_6481_blocks_a_slow_grep_whose_pattern_attached_to_e_holds_a_capital_f_with_exit_2_and_one_line_on_stderr(
        run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call("grep -e'.{0,900}Final' f"))

    assert (code, out, err.count("\n"), "repeat count" in err, "bail" in err, "parse" in err) == (2, "", 1, True, False, False)


def test_6481_blocks_a_grep_whose_largest_repeat_count_is_501_with_exit_2_and_one_line_on_stderr(run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call("grep -oE '.{0,501}x.{0,100}' f"))

    assert (code, out, err.count("\n"), "repeat count" in err, "bail" in err, "parse" in err) == (2, "", 1, True, False, False)


@pytest.mark.parametrize("command", [
    "grep -oE '.{0,101}x' f", "egrep -o '.{101}x' f", 'grep -rhoE "^.{0,500}x" .tdd'])
def test_6697_blocks_a_grep_with_a_repeat_count_over_100_with_exit_2_and_one_line_on_stderr(command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err.count("\n")) == (2, "", 1)


def test_6697_the_slow_grep_refusal_tells_the_leaf_to_use_P_or_a_count_of_100_or_less_and_not_LC_ALL_or_bail(run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call("grep -oE '.{0,900}x' f"))

    assert (code, out, err.count("\n"), "-P" in err, "100 or less" in err, "LC_ALL" in err, "bail" in err,
            "minutes" in err, "long lines" in err) == (2, "", 1, True, True, False, False, True, True)


@pytest.mark.parametrize("command", [
    'LC_ALL=C grep -rhoE "^.{0,900}x" .tdd', "env LC_ALL=C grep -oE '.{0,101}x' f", "LC_ALL=C egrep -o '.{0,900}x' f"])
def test_6697_blocks_a_grep_with_a_repeat_count_over_100_under_LC_ALL_C_with_exit_2_and_one_line_on_stderr(
        command, run_cli):
    ban = importlib.import_module("veri.leaf_search_ban")

    code, out, err = run_cli(ban, [], stdin=_bash_call(command))

    assert (code, out, err.count("\n")) == (2, "", 1)


@pytest.mark.parametrize("line, expected", [
    *[(f"a b{sep}c {sep} d", [["a", "b"], ["c"], ["d"]]) for sep in "();<>|&\n"],
    ('a "b  c;d|e" f', [["a", "b  c;d|e", "f"]]),
    ("a#b # c", [["a#b", "#", "c"]]),
    ('a "" b', [["a"], ["b"]]),
    ('a ";|" b', [["a"], ["b"]]),
])
def test_6708_commands_returns_the_word_lists_of_a_shell_line_starting_a_new_command_at_each_separator(line, expected):
    shell_line = importlib.import_module("veri.shell_line")

    assert shell_line.commands(line) == expected


def test_6708_commands_raises_a_value_error_saying_the_command_does_not_parse_for_an_unterminated_quote():
    shell_line = importlib.import_module("veri.shell_line")

    with pytest.raises(ValueError) as raised:
        shell_line.commands('echo "a b')

    assert str(raised.value) == "the command does not parse"


def test_6708_commands_keeps_a_carriage_return_as_an_ordinary_character_of_the_word_it_stands_in():
    shell_line = importlib.import_module("veri.shell_line")

    assert shell_line.commands("find /\r") == [["find", "/\r"]]


def test_6708_commands_separates_words_at_a_tab():
    shell_line = importlib.import_module("veri.shell_line")

    assert shell_line.commands("find\t/") == [["find", "/"]]


@pytest.mark.parametrize("words, expected", [
    *[([prefix, "find", "/"], ["find", "/"]) for prefix in ("sudo", "env", "command", "exec", "nohup", "time", "nice")],
    (["sudo", "nice", "find", "/"], ["find", "/"]),
    (["find", "/", "-name", "x"], ["find", "/", "-name", "x"]),
    (["sudo", "env"], []),
])
def test_6708_without_returns_the_words_from_the_command_name_past_any_leading_run_of_prefixes(words, expected):
    command_prefix = importlib.import_module("veri.command_prefix")

    assert command_prefix.without(words) == expected


def test_6708_without_passes_var_value_words_before_between_and_after_the_prefix_words():
    command_prefix = importlib.import_module("veri.command_prefix")

    assert command_prefix.without(["A=1", "sudo", "B=2", "env", "C=3", "find", "."]) == ["find", "."]


def test_6708_without_passes_a_leading_xargs_its_options_that_take_no_value_and_the_prefixes_after_them():
    command_prefix = importlib.import_module("veri.command_prefix")

    assert command_prefix.without(["xargs", "-0", "-r", "nice", "find", "/"]) == ["find", "/"]


@pytest.mark.parametrize("option, value", [
    ("-n", "1"), ("-I", "{}"), ("-L", "1"), ("-P", "4"), ("-s", "100"), ("-d", ","), ("-E", "END"), ("-a", "list")])
def test_6708_without_passes_the_value_of_an_xargs_option_that_takes_one(option, value):
    command_prefix = importlib.import_module("veri.command_prefix")

    assert command_prefix.without(["xargs", option, value, "find", "/"]) == ["find", "/"]


def test_6708_without_passes_an_xargs_that_follows_a_prefix_or_a_var_value_word():
    command_prefix = importlib.import_module("veri.command_prefix")

    assert [command_prefix.without([word, "xargs", "find", "/"]) for word in ("sudo", "A=1")] == [["find", "/"]] * 2


def test_6708_without_returns_no_words_for_an_xargs_with_options_and_no_command():
    command_prefix = importlib.import_module("veri.command_prefix")

    assert command_prefix.without(["xargs", "-0"]) == []


def test_6708_without_passes_a_second_xargs_after_the_first():
    command_prefix = importlib.import_module("veri.command_prefix")

    assert command_prefix.without(["xargs", "xargs", "find", "/"]) == ["find", "/"]


def test_6708_without_passes_xargs_and_prefixes_in_whatever_order_they_alternate():
    command_prefix = importlib.import_module("veri.command_prefix")

    assert [command_prefix.without(line.split()) for line in (
        "xargs sudo xargs find /", "xargs A=1 xargs -n 1 nice xargs find /")] == [["find", "/"]] * 2
