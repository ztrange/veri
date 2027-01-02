"""The conductor's turns of kind `read` when the bash command is `sed`: one that writes a file is `other`."""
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


def test_6615_sed_in_place_flags_combined_after_e_r_s_u_or_z_make_the_turn_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    flags = ["-Ei", "-ri", "-si", "-ui", "-zi"]
    editing = [record for number, flag in enumerate(flags, start=1)
               for record in calling(turn(number, 150), ("Bash", {"command": f"sed {flag} 's/a/b/' a.py"}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*editing, result(3.0, 5, 500)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 5}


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


def test_6615_a_turn_whose_sed_argument_only_holds_the_in_place_flag_further_on_is_of_kind_read(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Bash", {"command": "sed s/x-i/y/ a"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*reading, result(3.0, 1, 100)])

    assert shaped["by_kind"] == {"read": {"turns": 1, "output_tokens": 100, "cost_usd": 3.0}}


def test_6615_a_bare_sed_w_command_after_a_dollar_address_or_a_space_makes_the_turn_of_kind_other_not_read(
        tmp_path, monkeypatch, capsys, metrics):
    records = []
    for number, command in enumerate(['sed -n "$w out" a', 'sed -n "/x/ w out" a'], start=1):
        records += calling(turn(number, 140 + 10 * number), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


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
