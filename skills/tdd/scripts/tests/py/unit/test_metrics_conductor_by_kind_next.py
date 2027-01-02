"""The conductor's turns of kind `next`: only a veri script, right after a result that exited 0."""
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


def test_6615_a_veri_script_run_redirecting_2_to_1_is_not_split_at_the_ampersand_and_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    reading = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    running = calling(turn(2, 160), ("Bash", {"command": "/tmp/veri-snapshot-1/scripts/next-step.sh 6615 2>&1"}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS,
                       [*reading, answered("t0"), *running, result(3.0, 2, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 1}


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


def test_6615_a_turn_running_only_a_veri_script_written_over_backslash_continued_lines_is_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    command = "/tmp/veri-snapshot-1/scripts/event.sh step-start \\\n  --issue 6615 \\\n  --step 2"
    running = calling(turn(2, 160), ("Bash", {"command": command}))

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [
        turn(1, 150), answered("t0"), *running, result(3.0, 2, 200)])

    assert shaped["by_kind"].get("next", {}).get("turns") == 1


def test_6615_a_bare_cd_or_echo_with_no_argument_beside_a_veri_script_leaves_the_turn_of_kind_next(
        tmp_path, monkeypatch, capsys, metrics):
    commands = ["cd && $S/next-step.sh 6615", "$S/next-step.sh 6615; echo"]
    records = calling(turn(1, 150), ("Read", {"file_path": "/r/a.py"}))
    for number, command in enumerate(commands, start=2):
        records += [answered("t0"), *calling(turn(number, 150 + 10 * number), ("Bash", {"command": command}))]

    shaped = conductor(tmp_path, monkeypatch, capsys, metrics, WINDOWS, [*records, result(3.0, 3, 100)])

    assert {kind: entry["turns"] for kind, entry in shaped["by_kind"].items()} == {"read": 1, "next": 2}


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
