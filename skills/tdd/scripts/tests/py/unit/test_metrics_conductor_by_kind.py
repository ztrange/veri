"""The conductor's turns and spend per kind of turn: `conductor.by_kind` in the JSON metrics."""
import importlib
import pathlib
import re

import pytest
from test_metrics import table
from test_metrics_conductor_by_phase import WINDOWS, conductor, markdown, result, turn


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


@pytest.fixture(autouse=True)
def no_records_on_origin(monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.run_ref"), "read", lambda issue, name, cwd, fetch=True: None)


def test_6615_with_no_conductor_log_beside_the_journal_by_kind_is_there_and_null(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, None)

    assert "by_kind" in shaped
    assert shaped["by_kind"] is None


def test_6615_a_turn_with_no_tool_call_is_the_only_kind_other_with_the_figures_by_phase_gives_it(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [turn(1, 150), result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_turns_the_result_counts_but_no_record_shows_are_unseen_and_by_kind_sums_to_by_phase(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [turn(1), result(3.0, 3, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0},
                                 "unseen": {"turns": 2, "output_tokens": 0, "cost_usd": 0.0}}
    assert sum(entry["turns"] for entry in shaped["by_kind"].values()) == sum(
        entry["turns"] for entry in shaped["by_phase"].values())


def test_6615_a_kind_holding_a_turn_of_a_session_with_no_price_has_a_null_cost_usd_as_in_by_phase(
        tmp_path, monkeypatch, capsys, metrics):
    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), result(3.0, 1, 100), turn(2, 160, model="mystery-1"), result(None, 1, 50)])

    assert shaped["by_kind"] == {"other": {"turns": 2, "output_tokens": 150, "cost_usd": None}}
    assert shaped["by_kind"]["other"] == shaped["by_phase"]["develop-green"]


def calling(record, *tools):
    """`record`'s turn as the stream log writes it: one record per tool call, all under the one message id."""
    return [dict(record, message=dict(record["message"], content=[
        {"type": "tool_use", "id": "t%d" % position, "name": name, "input": given}]))
        for position, (name, given) in enumerate(tools)]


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


def test_6615_a_turn_whose_bash_command_edits_a_file_in_place_with_sed_i_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    editing = calling(turn(1, 150), ("Bash", {"command": "sed -i 's/a/b/' a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*editing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": shaped["by_phase"]["develop-green"]}


def test_6615_a_turn_whose_bash_command_edits_a_file_in_place_with_sed_ni_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    editing = calling(turn(1, 150), ("Bash", {"command": "sed -ni '1,5p' a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*editing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_bash_command_edits_a_file_with_sed_long_in_place_option_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    editing = calling(turn(1, 150), ("Bash", {"command": "sed --in-place 's/a/b/' a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*editing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_bash_command_edits_a_file_in_place_with_sed_i_and_a_backup_suffix_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    editing = calling(turn(1, 150), ("Bash", {"command": "sed -i.bak 's/a/b/' a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*editing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_reading_bash_command_passes_i_to_a_command_other_than_sed_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    searching = calling(turn(1, 150), ("Bash", {"command": "grep -i pattern a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*searching, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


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


def answered(tool_use_id):
    """The record holding the result of a tool call that exited 0, as the stream log writes it."""
    return {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": tool_use_id, "type": "tool_result", "content": "ok", "is_error": False}]}}


def test_6615_a_turn_running_only_a_veri_script_by_its_path_right_after_a_result_that_exited_0_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_turn_whose_only_call_is_an_edit_right_after_a_result_that_exited_0_is_of_kind_other_never_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    editing = calling(turn(2, 160), ("Edit", {"file_path": "/r/a.py", "old_string": "a", "new_string": "b"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *editing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def failed(tool_use_id, code):
    """The record holding the result of a Bash call that exited non-zero, as the stream log writes it."""
    return {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": tool_use_id, "type": "tool_result", "content": "Exit code %d" % code, "is_error": True}]}}


def test_6615_a_turn_running_only_a_veri_script_right_after_a_result_that_exited_1_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "cat /r/missing"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, failed("t0", 1), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_veri_script_run_after_a_non_zero_result_and_a_turn_with_no_tool_call_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "cat /r/missing"}))
    saying = turn(2, 155)
    running = calling(turn(3, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, failed("t0", 1), saying, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 2}


def test_6615_a_turn_whose_bash_command_mixes_a_veri_script_with_git_status_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615; git status"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_turn_whose_bash_command_joins_a_veri_script_and_git_status_by_a_single_ampersand_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615 & git status"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_turn_whose_bash_command_joins_a_veri_script_to_git_status_by_an_ampersand_with_no_space_is_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "$S/a.sh 1&git status"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_veri_script_followed_on_a_new_line_by_another_command_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615\ngit status"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_veri_script_piped_by_one_or_two_bars_into_another_command_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    script = "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"
    records = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    for number, command in enumerate([script + " | git status", script + " || git status"], start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 2}


def test_6615_a_turn_running_a_file_under_scripts_that_is_not_a_sh_file_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/grade.py 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_veri_script_run_ending_in_a_newline_or_semicolon_or_quoting_a_semicolon_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    script = "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"
    commands = [script + "\n", script + ";", script + " 'a; b'"]
    records = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 4, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 3}


def test_6615_a_veri_script_run_quoting_a_pipe_a_double_ampersand_or_a_newline_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    script = "/tmp/veri-snapshot-1/scripts/next-step.sh"
    commands = [script + " 'a | b'", script + ' "a && b"', script + " 'a\nb'"]
    records = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 4, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 3}


def test_6615_a_veri_script_run_after_several_results_one_non_zero_and_the_last_exited_0_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "cat /r/missing"}), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, failed("t0", 1), answered("t1"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_veri_script_run_repeating_nothing_right_after_another_command_exited_3_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "cat /r/busy"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, failed("t0", 3), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_session_s_first_turn_running_only_a_veri_script_is_of_kind_other_whatever_the_session_before_answered(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        *reading, answered("t0"), result(3.0, 1, 100), {"type": "system", "subtype": "init"},
        *running, result(4.0, 1, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_session_s_first_turn_running_only_a_veri_script_preceded_only_by_user_text_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"}
    as_string = {"type": "user", "message": {"role": "user", "content": "solve issue 6615"}}
    as_block = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "solve issue 6615"}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        as_string, *calling(turn(1, 150), ("Bash", command)), result(3.0, 1, 100),
        {"type": "system", "subtype": "init"},
        as_block, *calling(turn(2, 160), ("Bash", command)), result(4.0, 1, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_veri_script_named_through_the_skill_s_s_variable_bare_or_quoted_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    bare = calling(turn(2, 160), ("Bash", {"command": "$S/next-step.sh 6615"}))
    quoted = calling(turn(3, 170), ("Bash", {"command": '"$S/next-step.sh" 6615'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *bare, answered("t0"), *quoted, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 2}


def test_6615_a_veri_script_named_with_only_the_s_variable_quoted_or_in_braces_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    quoted = calling(turn(2, 160), ("Bash", {"command": '"$S"/next-step.sh 6615'}))
    braced = calling(turn(3, 170), ("Bash", {"command": "${S}/next-step.sh 6615"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *quoted, answered("t0"), *braced, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 2}


def test_6615_a_veri_script_run_with_environment_assignments_in_front_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "VERI_ISSUE=7 /tmp/veri-snapshot-1/scripts/event.sh step-start"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_veri_script_run_behind_an_assignment_whose_quoted_value_holds_a_space_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": 'VERI_STEP="a b" $S/event.sh step-start'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_an_assignment_whose_quoted_value_holds_a_space_beside_a_veri_script_leaves_the_turn_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": 'X="a b"; $S/a.sh'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_cd_a_lone_assignment_and_echo_beside_a_veri_script_leave_the_turn_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    command = 'cd /r && S=/tmp/veri-snapshot-1/scripts; $S/next-step.sh 6615; echo "exit $?"'
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_cd_or_echo_writing_to_a_file_beside_a_veri_script_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cd /r > /r/cd.log && $S/next-step.sh 6615", "$S/next-step.sh 6615; echo done > /r/note"]
    records = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 2}


def test_6615_a_bash_command_with_no_veri_script_among_its_parts_is_of_kind_other_never_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "cd /r & echo started"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_command_substitution_running_only_a_veri_script_inside_a_veri_script_s_line_leaves_the_turn_next(
        tmp_path, monkeypatch, capsys, metrics):
    command = 'VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-7.md)" $S/event.sh step-start'
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_command_substitution_running_another_command_inside_a_veri_script_line_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": '$S/event.sh step-start "$(git rev-parse HEAD)"'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_command_substitution_only_reading_a_file_inside_a_veri_script_line_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": '$S/event.sh step-start "$(cat .tdd/issue-7.md)"'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_backticked_or_parenthesised_substitution_of_another_command_in_a_veri_script_line_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    commands = [
        "$S/event.sh step-start `git rev-parse HEAD`",
        "$S/event.sh step-start \"$(git log --format='%(refname)')\"",
        '$S/event.sh step-start "$(git log $($S/next-step.sh))"',
    ]
    records = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 4, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 3}


def test_6615_a_process_substitution_running_another_command_in_a_veri_script_line_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "$S/event.sh step-start <(git rev-parse HEAD)"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_an_output_process_substitution_running_another_command_in_a_veri_script_line_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "$S/event.sh step-start >(tee step.log)"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_turn_repeating_word_for_word_the_command_that_just_exited_3_is_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, failed("t0", 3), *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "wait": 1}


def test_6615_a_turn_repeating_a_command_whose_exit_3_came_in_an_earlier_result_record_than_the_last_is_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command), ("Read", {"file_path": "/r/a.py"}))
    repeating = calling(turn(2, 160), ("Bash", command))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, failed("t0", 3), answered("t1"), *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "wait": 1}


def test_6615_an_exit_3_from_an_earlier_session_does_not_make_a_repeat_in_the_next_session_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        *first, failed("t0", 3), result(3.0, 1, 100), {"type": "system", "subtype": "init"},
        *repeating, result(4.0, 1, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_repeat_of_a_command_whose_exit_3_is_followed_by_a_later_turn_s_result_is_of_kind_next_not_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command))
    reading = calling(turn(2, 160), ("Read", {"file_path": "/r/a.py"}))
    repeating = calling(turn(3, 170), ("Bash", command))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, failed("t0", 3), *reading, answered("t0"), *repeating, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "read": 1, "next": 1}


def test_6615_a_turn_repeating_a_veri_script_that_exited_0_printing_exit_code_3_first_is_of_kind_next_not_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "Exit code 3\nold log", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, printed, *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "next": 1}


def test_6615_a_turn_repeating_a_command_that_failed_printing_exit_code_3_only_after_its_first_line_is_not_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "Exit code 1\nExit code 3", "is_error": True}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, printed, *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_turn_repeating_a_command_that_failed_printing_exit_code_30_first_is_not_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, failed("t0", 30), *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_turn_repeating_a_command_that_just_exited_3_beside_a_call_repeating_none_is_of_kind_other_not_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"}
    first = calling(turn(1, 150), ("Bash", command))
    mixing = calling(turn(2, 160), ("Bash", command), ("Read", {"file_path": "/r/a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, failed("t0", 3), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_non_zero_result_of_a_turn_s_own_first_call_logged_between_its_records_leaves_it_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    first, second = calling(turn(2, 160), ("Bash", {"command": "$S/next-step.sh 6615"}),
                            ("Bash", {"command": "$S/event.sh step-start"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), first, failed("t0", 1), second, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_result_of_a_turn_s_own_first_call_logged_between_its_records_leaves_it_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    awaiting = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"})
    checking = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/run-finished.sh 6615"})
    both = calling(turn(1, 150), awaiting, checking)
    first, second = calling(turn(2, 160), awaiting, checking)

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*both, failed("t0", 3), failed("t1", 3), first, answered("t0"), second, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "wait": 1}


def test_6615_a_veri_script_run_after_a_call_that_echoed_exit_1_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    echoing = calling(turn(2, 160), ("Bash", {"command": '$S/run-step.sh 7; echo "exit=$?"'}))
    running = calling(turn(3, 170), ("Bash", {"command": "$S/next-step.sh 7"}))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "step failed\nexit=1", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *echoing, printed, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1, "other": 1}


def test_6615_a_veri_script_run_after_a_call_that_echoed_exit_0_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    echoing = calling(turn(2, 160), ("Bash", {"command": '$S/run-step.sh 7; echo "exit=$?"'}))
    running = calling(turn(3, 170), ("Bash", {"command": "$S/next-step.sh 7"}))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "step done\nexit=0", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *echoing, printed, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 2}


def test_6615_a_veri_script_run_after_a_call_holding_a_status_it_does_not_echo_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    keeping = calling(turn(2, 160), ("Bash", {"command": "$S/run-step.sh 7; rc=$?"}))
    running = calling(turn(3, 170), ("Bash", {"command": "$S/next-step.sh 7"}))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "steps left: 1", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *keeping, printed, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 2}


def test_6615_a_turn_repeating_word_for_word_a_call_that_echoed_its_status_and_printed_exit_3_is_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": '/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615; echo "exit=$?"'}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "still running\nexit=3", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, printed, *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "wait": 1}


def test_6615_a_turn_repeating_a_call_whose_echoed_status_printed_exit_13_is_not_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": '/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615; echo "exit=$?"'}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "step failed\nexit=13", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, printed, *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_veri_script_run_after_a_call_whose_echoed_status_does_not_end_its_output_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    echoing = calling(turn(2, 160), ("Bash", {"command": '$S/run-step.sh 7; echo "exit=$? (run-step)"'}))
    running = calling(turn(3, 170), ("Bash", {"command": "$S/next-step.sh 7"}))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "step failed\nexit=1 (run-step)", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *echoing, printed, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1, "other": 1}


def test_6615_a_veri_script_run_after_a_call_that_runs_on_past_its_echoed_status_is_of_kind_other_though_digits_end_it(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    echoing = calling(turn(2, 160), ("Bash", {"command": '$S/run-step.sh 7; echo "exit=$?"; $S/steps-left.sh 7'}))
    running = calling(turn(3, 170), ("Bash", {"command": "$S/next-step.sh 7"}))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "step failed\nexit=1\nsteps left: 0",
         "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *echoing, printed, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1, "other": 1}


def test_6615_a_veri_script_run_after_an_echoed_exit_0_ending_output_that_holds_an_earlier_number_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    echoing = calling(turn(2, 160), ("Bash", {"command": '$S/run-step.sh 7; echo "exit=$?"'}))
    running = calling(turn(3, 170), ("Bash", {"command": "$S/next-step.sh 7"}))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "steps left: 2\nexit=0", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *echoing, printed, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 2}


def test_6615_a_veri_script_run_after_a_call_to_a_command_whose_name_only_ends_in_echo_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    calling_recho = calling(turn(2, 160), ("Bash", {"command": "$S/run-step.sh 7; recho $?"}))
    running = calling(turn(3, 170), ("Bash", {"command": "$S/next-step.sh 7"}))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "exit=1", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *calling_recho, printed, *running, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1, "next": 1}


def test_6615_the_report_prints_an_estimated_conductor_by_kind_table_its_figures_those_of_the_json(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    by_kind = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        *reading, result(3.0, 1, 100), turn(2, 160, model="mystery-1"), result(None, 1, 50)])["by_kind"]
    out = markdown(metrics, capsys)

    heading = "#### Conductor by kind of turn (estimated)"
    assert heading in out.split("\n")
    rows = [list(row.values()) for row in table(out, heading)]
    assert sorted(rows) == sorted(
        [kind, str(entry["turns"]), str(entry["output_tokens"]),
         "unknown" if entry["cost_usd"] is None else "%.2f" % entry["cost_usd"]]
        for kind, entry in by_kind.items())
    assert {row[0]: row[3] == "unknown" for row in rows} == {"read": False, "other": True}


def test_6615_with_by_kind_null_the_report_prints_no_conductor_by_kind_table(tmp_path, monkeypatch, capsys, metrics):
    assert conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, None)["by_kind"] is None

    out = markdown(metrics, capsys)

    assert "#### By phase" in out
    assert "Conductor by kind of turn" not in out


def test_6615_a_log_that_was_read_but_holds_no_turn_prints_no_conductor_by_kind_table(
        tmp_path, monkeypatch, capsys, metrics):
    assert conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [result(0.0, 0, 0)])["by_kind"] == {}

    out = markdown(metrics, capsys)

    assert "#### By phase" in out
    assert "Conductor by kind of turn" not in out


def test_6615_the_conductor_by_kind_table_s_columns_are_headed_kind_turns_output_tokens_and_dollars(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    rows = table(markdown(metrics, capsys), "#### Conductor by kind of turn (estimated)")

    assert list(rows[0]) == ["kind", "turns", "output tokens", "$"]


def test_6615_the_conductor_by_kind_table_right_aligns_its_three_figure_columns(tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    lines = markdown(metrics, capsys).split("\n")
    delimiter = lines[lines.index("#### Conductor by kind of turn (estimated)") + 3]

    assert [cell.strip() for cell in delimiter.strip("|").split("|")] == ["---", "---:", "---:", "---:"]


def test_6615_a_reading_command_other_than_cd_or_echo_beside_a_veri_script_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "$S/next-step.sh 7; cat a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_sed_in_place_flags_combined_after_e_r_s_u_or_z_make_the_turn_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    flags = ["-Ei", "-ri", "-si", "-ui", "-zi"]
    editing = [record for number, flag in enumerate(flags, start=1)
               for record in calling(turn(number, 150), ("Bash", {"command": f"sed {flag} 's/a/b/' a.py"}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*editing, result(3.0, 5, 500)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 5}


def test_6615_reading_commands_joined_by_and_or_or_pipe_with_a_newline_after_the_joiner_are_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cat a.py &&\nls /r", "cat a.py ||\nls /r", "cat a.py |\nhead -n 5"]
    reading = [record for number, command in enumerate(commands, start=1)
               for record in calling(turn(number, 150), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 3, 300)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 3}


def test_6615_an_exit_3_logged_between_its_turn_s_records_with_a_later_call_s_result_after_still_makes_a_repeat_wait(
        tmp_path, monkeypatch, capsys, metrics):
    awaiting = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"})
    checking = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/run-finished.sh 6615"})
    first, second = calling(turn(1, 150), awaiting, checking)
    repeating = calling(turn(2, 160), awaiting)

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [first, failed("t0", 3), second, answered("t1"), *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "wait": 1}


def test_6615_a_veri_script_run_redirecting_2_to_1_is_not_split_at_the_ampersand_and_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615 2>&1"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_command_only_naming_a_veri_script_as_an_argument_of_another_command_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    staging = calling(turn(2, 160), ("Bash", {"command": "git add x/scripts/a.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *staging, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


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


def test_6615_a_veri_script_run_with_an_ampersand_greater_redirect_is_not_split_at_it_and_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "$S/a.sh &>log"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_veri_script_run_redirecting_its_output_with_greater_ampersand_2_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "$S/a.sh >&2"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_turn_whose_sed_command_writes_a_file_through_its_w_command_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    writing = calling(turn(1, 150), ("Bash", {"command": "sed -n \"/x/w out\" a"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*writing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_sed_w_command_after_a_line_number_or_with_no_space_before_its_file_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    records = []
    for number, command in enumerate(['sed -n "1w out" a', 'sed -n "/x/wout" a'], start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_turn_whose_sed_command_reads_a_file_whose_path_has_a_w_at_the_start_of_a_name_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "sed -n 1p /tmp/work.txt"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_sed_command_names_its_file_after_a_double_dash_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "sed -n 1p -- /tmp/work.txt"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_sed_w_command_after_a_redirect_that_follows_the_flags_makes_the_turn_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    writing = calling(turn(1, 150), ("Bash", {"command": 'sed -n 2>/dev/null "1w out" a'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*writing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_sed_pattern_only_holds_the_letter_w_writes_no_file_and_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": 'sed -n "/word/p" a'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_whose_sed_s_command_writes_a_file_through_its_w_flag_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    records = []
    for number, command in enumerate(['sed "s/a/b/w out" a', 'sed "s/a/b/gw out" a', 'sed "s/a/b/wout" a'], start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 3}


def test_6615_a_sed_s_command_w_flag_behind_a_flag_or_address_or_with_another_delimiter_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    records = []
    for number, command in enumerate(['sed "s/a/b/pw out" a', 'sed "1s/a/b/wout" a', 'sed "s|a|b|gw out" a'], start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 3}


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


def test_6615_a_turn_whose_sed_argument_only_holds_the_in_place_flag_further_on_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "sed s/x-i/y/ a"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_turn_running_only_a_veri_script_written_over_backslash_continued_lines_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    command = "/tmp/veri-snapshot-1/scripts/event.sh step-start \\\n  --issue 6615 \\\n  --step 2"
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert shaped["by_kind"].get("next", {}).get("turns") == 1


def test_6615_a_command_after_a_line_ending_in_an_escaped_backslash_makes_a_veri_script_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    command = "$S/a.sh a; echo b\\\\\nrm -rf y"
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_bare_sed_w_command_after_a_dollar_address_or_a_space_makes_the_turn_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    records = []
    for number, command in enumerate(['sed -n "$w out" a', 'sed -n "/x/ w out" a'], start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_turn_repeating_a_call_that_ended_in_an_unquoted_echo_of_its_status_and_printed_3_is_of_kind_wait(
        tmp_path, monkeypatch, capsys, metrics):
    command = {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615; echo $?"}
    first = calling(turn(1, 150), ("Bash", command))
    repeating = calling(turn(2, 160), ("Bash", command))
    printed = {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": "t0", "type": "tool_result", "content": "still running\n3", "is_error": False}]}}

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*first, printed, *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "wait": 1}


def test_6615_a_bare_cd_or_echo_with_no_argument_beside_a_veri_script_leaves_the_turn_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cd && $S/next-step.sh 6615", "$S/next-step.sh 6615; echo"]
    records = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 2}


def test_6615_a_command_after_a_veri_script_argument_holding_an_escaped_double_quote_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    command = '$S/event.sh note "a \\" b"; git push; echo "c"'
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_command_on_the_line_after_a_veri_script_s_comment_holding_a_quote_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    command = "$S/a.sh # don't\ngit push # can't"
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_command_between_backslash_escaped_quotes_after_a_veri_script_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    command = "$S/a.sh don\\'t; git push; echo can\\'t"
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_turn_running_a_file_under_scripts_with_a_further_suffix_after_sh_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/r/scripts/a.sh.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_turn_running_a_project_s_own_sh_file_under_scripts_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "./scripts/deploy.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_sed_s_command_w_flag_behind_a_regular_expression_address_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    writing = calling(turn(1, 150), ("Bash", {"command": 'sed "/x/s/a/b/wout" a'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*writing, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"other": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_sed_s_command_w_flag_behind_any_address_or_after_another_command_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["sed '$s/a/b/wout' a", "sed '1,2s/a/b/wout' a", "sed '/x/,/y/s/a/b/wout' a", "sed '/x/ s/a/b/wout' a",
                "sed 's/a/b/;s/c/d/wout' a"]
    records = []
    for number, command in enumerate(commands, start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 5, 500)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 5}


def test_6615_a_sed_s_command_w_flag_wherever_it_stands_in_the_script_is_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["sed 's/a/b/; s/c/d/wout' a", "sed 's/a/b/\ns/c/d/wout' a", "sed '/x/{s/a/b/wout}' a",
                "sed '/x/!s/a/b/wout' a", "sed '1,$ s/a/b/wout' a"]
    records = []
    for number, command in enumerate(commands, start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 5, 500)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 5}


def test_6615_a_command_after_a_veri_script_argument_holding_a_hash_inside_a_word_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    running = calling(turn(2, 160), ("Bash", {"command": "$S/a.sh x#y; git push"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_command_after_a_comment_right_after_a_semicolon_bar_or_ampersand_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["$S/a.sh%s# don't\ngit push # can't" % joiner for joiner in (";", "|", "&")]
    records = [turn(1, 150)]
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 4, 400)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 4}


def test_6615_a_turn_running_a_sh_file_in_a_directory_below_the_s_variable_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    running = calling(turn(2, 160), ("Bash", {"command": "$S/sub/x.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_turn_running_a_sh_file_below_a_snapshot_but_not_directly_in_its_scripts_directory_is_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/x/scripts/a.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


def test_6615_a_veri_script_in_a_snapshot_not_named_by_a_number_nor_under_tmp_makes_the_turn_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/var/tmp/veri-snapshot-9a6818ce/scripts/a.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_file_under_the_s_variable_whose_name_goes_on_after_sh_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["$S/a.sh" + rest for rest in (".py", "-bak", "_old", "x", "2", "~")]
    records = [*calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))]
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 7, 700)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 6}


def test_6615_a_veri_script_run_behind_two_environment_assignments_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "A=1 B=2 $S/a.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


def test_6615_a_reading_command_with_an_assignment_in_front_beside_a_veri_script_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "X=1 cat a; $S/a.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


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


def test_6615_a_sed_command_whose_replacement_is_the_letter_w_writes_no_file_and_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": 'sed "s/a/w/" f'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_sed_command_whose_pattern_has_a_word_ending_in_w_before_a_space_writes_no_file_and_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": 'sed -n "/new file/p" f'}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_the_kinds_the_by_kind_rows_of_published_md_name_are_the_kinds_the_code_gives(
        tmp_path, monkeypatch, capsys, metrics):
    checking = ("Bash", {"command": "cat /r/busy"})
    running = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615"})
    records = [*calling(turn(1, 150), checking), failed("t0", 3), *calling(turn(2, 160), checking), answered("t0"),
               *calling(turn(3, 170), running), turn(4, 180), result(3.0, 5, 100)]
    published = (pathlib.Path(__file__).parents[4] / "PUBLISHED.md").read_text()
    rows = [line for line in published.splitlines() if line.startswith("| `conductor.by_kind")]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, records)

    fields = set(shaped["by_kind"]["other"])
    named = set(re.findall(r"`([a-z]+)`", "\n".join(rows))) - fields - {"cd", "echo"}
    assert named == set(shaped["by_kind"]) == {"wait", "next", "read", "other", "unseen"}
