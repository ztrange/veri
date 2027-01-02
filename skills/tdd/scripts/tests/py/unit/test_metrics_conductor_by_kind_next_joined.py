"""The conductor's turns of kind `next`: another command beside the veri script makes the turn `other`."""
import importlib

import pytest
from metrics_conductor_by_kind_support import (
    answered,
    calling,
    no_records_on_origin,  # noqa: F401
)
from test_metrics_conductor_by_phase import WINDOWS, conductor, result, turn


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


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


def test_6615_a_reading_command_other_than_cd_or_echo_beside_a_veri_script_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "$S/next-step.sh 7; cat a.py"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_command_only_naming_a_veri_script_as_an_argument_of_another_command_is_of_kind_other_not_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    staging = calling(turn(2, 160), ("Bash", {"command": "git add x/scripts/a.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *staging, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}


def test_6615_a_command_after_a_line_ending_in_an_escaped_backslash_makes_a_veri_script_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    command = "$S/a.sh a; echo b\\\\\nrm -rf y"
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 2}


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


def test_6615_a_reading_command_with_an_assignment_in_front_beside_a_veri_script_makes_the_turn_of_kind_other(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    mixing = calling(turn(2, 160), ("Bash", {"command": "X=1 cat a; $S/a.sh"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *mixing, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "other": 1}
