"""The conductor's turns of kind `read`: tool calls and bash commands that only read."""
import importlib

import pytest
from metrics_conductor_by_kind_support import (
    calling,
    no_records_on_origin,  # noqa: F401
)
from test_metrics_conductor_by_phase import WINDOWS, conductor, result, turn


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_6615_a_turn_whose_every_tool_call_is_read_grep_or_glob_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}), ("Grep", {"pattern": "a"}),
                      ("Glob", {"pattern": "*.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_with_an_edit_beside_a_read_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    mixed = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}),
                    ("Edit", {"file_path": "/r/a.py", "old_string": "a", "new_string": "b"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*mixed, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": shaped["by_phase"]["develop-green"]}


def test_6615_a_turn_of_bash_calls_that_only_read_or_print_files_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = [
        "cd /r && cat a.py | head -n 5 | tail -n 2",
        "F=a.py; sed -n '1,5p' \"$F\" || echo missing",
        "grep -n pattern a.py | cut -d: -f1 | wc -l\nls /r\nprintf '%s\\n' done",
    ]
    reading = calling(turn(1, 150), *[("Bash", {"command": command}) for command in commands])

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": shaped["by_phase"]["develop-green"]}


def test_6615_a_turn_whose_bash_command_also_runs_a_command_outside_the_reading_list_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    mixed = calling(turn(1, 150), ("Bash", {"command": "cat a; git commit -m x"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*mixed, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": shaped["by_phase"]["develop-green"]}


def test_6615_a_reading_command_followed_on_a_new_line_by_a_non_reading_command_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    mixed = calling(turn(1, 150), ("Bash", {"command": "cat a\ngit commit -m x"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*mixed, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_reading_bash_command_redirects_output_to_a_file_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    writing = calling(turn(1, 150), ("Bash", {"command": "cat a > b"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*writing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": shaped["by_phase"]["develop-green"]}


def test_6615_a_turn_whose_reading_bash_command_redirects_with_greater_ampersand_to_a_file_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    writing = calling(turn(1, 150), ("Bash", {"command": "cat a >& b"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*writing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_of_reading_bash_commands_redirecting_only_to_dev_null_or_a_descriptor_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cat a.py 2>/dev/null", "grep -n pattern a.py 2>&1 | head -n 5", "ls /r >/dev/null"]
    reading = calling(turn(1, 150), *[("Bash", {"command": command}) for command in commands])

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": shaped["by_phase"]["develop-green"]}


def test_6615_a_turn_whose_reading_bash_command_holds_a_command_substitution_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    substituting = calling(turn(1, 150), ("Bash", {"command": 'cat "$(git ls-files)"'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*substituting, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": shaped["by_phase"]["develop-green"]}


def test_6615_a_turn_whose_reading_bash_command_holds_a_backtick_substitution_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    substituting = calling(turn(1, 150), ("Bash", {"command": "cat `git ls-files`"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*substituting, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_reading_bash_command_has_an_unclosed_quote_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    unparsable = calling(turn(1, 150), ("Bash", {"command": "cat 'a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*unparsable, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_reading_bash_command_runs_another_command_after_a_hash_inside_a_word_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    hashed = calling(turn(1, 150), ("Bash", {"command": "echo issue#1; git commit -m x"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*hashed, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": shaped["by_phase"]["develop-green"]}


def test_6615_reading_commands_joined_by_and_or_or_pipe_with_a_newline_after_the_joiner_are_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cat a.py &&\nls /r", "cat a.py ||\nls /r", "cat a.py |\nhead -n 5"]
    reading = [record for number, command in enumerate(commands, start=1)
               for record in calling(turn(number, 150), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 3, 300)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 3}


def test_6615_a_reading_bash_command_with_an_input_redirect_or_a_subshell_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cat < a.py", "(cat a.py)", "cat a.py; (ls /r)"]
    records = []
    for number, command in enumerate(commands, start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 3}


def test_6615_a_redirect_target_that_only_starts_with_dev_null_or_a_descriptor_digit_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cat a.py >/dev/null.log", "cat a.py 2>&1x"]
    records = []
    for number, command in enumerate(commands, start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_reading_command_with_an_argument_naming_a_reading_command_keeps_its_own_name_and_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    searching = calling(turn(1, 150), ("Bash", {"command": "grep sed -i f"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*searching, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_first_word_only_holds_an_assignment_further_on_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    running = calling(turn(1, 150), ("Bash", {"command": "./x=1 cat a"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*running, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_reading_command_behind_an_assignment_whose_name_holds_a_digit_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "A1=2 cat a"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_reading_command_behind_a_word_whose_part_before_the_equals_begins_with_a_digit_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    running = calling(turn(1, 150), ("Bash", {"command": "1x=2 cat a"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*running, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_reading_command_with_a_tab_between_its_words_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "cat\ta.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}
