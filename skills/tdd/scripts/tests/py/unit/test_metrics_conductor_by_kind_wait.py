"""The conductor's turns of kind `wait`, and the exit status a call's output echoes."""
import importlib

import pytest
from metrics_conductor_by_kind_support import (
    answered,
    calling,
    failed,
    no_records_on_origin,  # noqa: F401
)
from test_metrics_conductor_by_phase import WINDOWS, conductor, result, turn


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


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


def test_6615_an_exit_3_logged_between_its_turn_s_records_with_a_later_call_s_result_after_still_makes_a_repeat_wait(
        tmp_path, monkeypatch, capsys, metrics):
    awaiting = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/await-leaf.sh 6615"})
    checking = ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/run-finished.sh 6615"})
    first, second = calling(turn(1, 150), awaiting, checking)
    repeating = calling(turn(2, 160), awaiting)

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [first, failed("t0", 3), second, answered("t1"), *repeating, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"other": 1, "wait": 1}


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
