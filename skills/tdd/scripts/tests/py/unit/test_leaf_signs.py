"""In-process cases for veri/leaf_signs.py: the signs that tell whether a running leaf is stuck."""
import errno
import importlib
import json
import os
import types

import pytest


def test_poll_interval_is_the_text_veri_poll_is_set_to_even_when_no_number(monkeypatch):
    monkeypatch.setenv("VERI_POLL", " often ")

    assert importlib.import_module("veri.leaf_signs").poll_interval() == " often "


@pytest.mark.parametrize("setting", [None, ""], ids=["unset", "empty"])
def test_poll_interval_is_1_when_veri_poll_is_unset_or_empty(monkeypatch, setting):
    if setting is None:
        monkeypatch.delenv("VERI_POLL", raising=False)
    else:
        monkeypatch.setenv("VERI_POLL", setting)

    assert importlib.import_module("veri.leaf_signs").poll_interval() == "1"


def test_open_tool_call_is_the_last_tool_use_as_its_name_and_0s_without_a_command_or_progress():
    text = "".join(
        json.dumps({"message": {"content": [{"type": "tool_use", "id": call_id, "name": name, "input": {}}]}}) + "\n"
        for call_id, name in [("a", "Glob"), ("b", "Read")]
    )

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


def test_open_tool_call_is_the_last_tool_use_when_a_block_of_another_type_follows_it():
    text = "".join(
        json.dumps({"message": {"content": [block]}}) + "\n"
        for block in [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}, {"type": "text", "text": "done"}]
    )

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


def test_open_tool_call_is_the_last_tool_use_without_an_id_when_a_block_of_another_type_follows_it():
    text = "".join(
        json.dumps({"message": {"content": [block]}}) + "\n"
        for block in [{"type": "tool_use", "name": "Read", "input": {}}, {"type": "text", "text": "done"}]
    )

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "not json\n",
        "[1]\n",
        '{"message": "done"}\n',
        '{"message": {"content": 5}}\n',
        '{"message": {"content": ["done"]}}\n',
    ],
    ids=["empty_log", "not_json", "array", "message_not_object", "content_not_list", "block_not_object"],
)
def test_open_tool_call_is_none_for_a_log_with_no_tool_use_block(text):
    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) is None


@pytest.mark.parametrize(
    "text",
    ['{"type": "system"}\n', '{"message": {}}\n', '{"message": {"content": [{}]}}\n'],
    ids=["no_message", "no_content", "block_without_type"],
)
def test_open_tool_call_is_none_for_records_that_leave_out_what_it_reads(text):
    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) is None


@pytest.mark.parametrize("before", [5, {}], ids=["block_not_object", "block_without_type"])
def test_open_tool_call_is_the_last_tool_use_after_an_unreadable_block_in_the_same_content_list(before):
    text = json.dumps({"message": {"content": [before, {"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}}) + "\n"

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


def test_open_tool_call_is_none_and_0s_for_a_last_tool_use_block_that_has_no_name():
    text = json.dumps({"message": {"content": [{"type": "tool_use", "id": "a", "input": {}}]}}) + "\n"

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "None (0s)"


def test_open_tool_call_is_none_when_a_tool_result_answers_the_last_call_and_an_earlier_one_is_unanswered():
    text = "".join(
        json.dumps({"message": {"content": [block]}}) + "\n"
        for block in [
            {"type": "tool_use", "id": "a", "name": "Glob", "input": {}},
            {"type": "tool_use", "id": "b", "name": "Read", "input": {}},
            {"type": "tool_result", "tool_use_id": "b"},
        ]
    )

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) is None


def test_open_tool_call_is_none_when_the_tool_result_for_the_last_call_stands_before_it_in_the_log():
    text = "".join(
        json.dumps({"message": {"content": [block]}}) + "\n"
        for block in [
            {"type": "tool_result", "tool_use_id": "a"},
            {"type": "tool_use", "id": "a", "name": "Read", "input": {}},
        ]
    )

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) is None


def test_open_tool_call_is_none_when_the_only_tool_use_block_is_in_the_message_of_a_tool_progress_record():
    text = json.dumps({"type": "tool_progress", "message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}}) + "\n"

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) is None


def test_open_tool_call_raises_type_error_for_a_tool_result_whose_tool_use_id_is_a_list():
    text = json.dumps({"message": {"content": [{"type": "tool_result", "tool_use_id": ["a"]}]}}) + "\n"

    with pytest.raises(TypeError):
        importlib.import_module("veri.leaf_signs").open_tool_call(text, str)


def test_open_tool_call_puts_what_head_of_gives_for_a_text_command_after_the_name():
    block = {"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": "make test\necho done"}}
    text = json.dumps({"message": {"content": [block]}}) + "\n"

    call = importlib.import_module("veri.leaf_signs").open_tool_call(text, lambda command: command.splitlines()[0])

    assert call == "Bash: make test (0s)"


def test_open_tool_call_is_the_call_before_a_record_that_a_raw_u2028_in_a_json_string_splits():
    text = "".join(
        json.dumps({"message": {"content": [block]}}, ensure_ascii=False) + "\n"
        for block in [
            {"type": "tool_use", "id": "a", "name": "Read", "input": {}},
            {"type": "tool_use", "id": "b", "name": "Bash", "input": {"command": "echo a\u2028b"}},
        ]
    )

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


@pytest.mark.parametrize("tool_input", [{"command": 5}, "make test"], ids=["command_not_text", "input_not_object"])
def test_open_tool_call_is_the_name_alone_and_never_calls_head_of_without_a_text_command(tool_input):
    block = {"type": "tool_use", "id": "a", "name": "Bash", "input": tool_input}
    text = json.dumps({"message": {"content": [block]}}) + "\n"
    heads = []

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, heads.append) == "Bash (0s)"
    assert heads == []


def test_open_tool_call_puts_a_colon_and_space_after_the_name_for_an_empty_text_command():
    block = {"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": ""}}
    text = json.dumps({"message": {"content": [block]}}) + "\n"

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Bash:  (0s)"


@pytest.mark.parametrize("last, secs", [({"elapsed_time_seconds": 12}, 12), ({}, 0)], ids=["last_holds_seconds", "last_holds_none"])
def test_open_tool_call_gives_the_seconds_of_the_last_progress_record_of_the_call(last, secs):
    records = [
        {"message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}},
        {"type": "tool_progress", "parent_tool_use_id": "a", "elapsed_time_seconds": 5},
        {"type": "tool_progress", "parent_tool_use_id": "a", **last},
        {"type": "tool_progress", "parent_tool_use_id": "b", "elapsed_time_seconds": 99},
    ]
    text = "".join(json.dumps(record) + "\n" for record in records)

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == f"Read ({secs}s)"


def test_open_tool_call_is_the_name_and_0s_for_a_last_tool_use_block_without_an_input_key():
    text = json.dumps({"message": {"content": [{"type": "tool_use", "id": "a", "name": "Read"}]}}) + "\n"

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


@pytest.mark.parametrize("parent_id", [["a"], {"id": "a"}], ids=["list", "object"])
def test_open_tool_call_raises_type_error_for_a_progress_record_whose_parent_tool_use_id_is_a_list_or_object(parent_id):
    text = json.dumps({"type": "tool_progress", "parent_tool_use_id": parent_id}) + "\n"

    with pytest.raises(TypeError):
        importlib.import_module("veri.leaf_signs").open_tool_call(text, str)


@pytest.mark.parametrize("first_line", ["4343", " \t4343\t "], ids=["bare_pid", "spaces_and_tabs_around_pid"])
def test_lock_waited_is_true_for_a_marker_naming_a_living_waiter_and_its_start_time(monkeypatch, tmp_path, first_line):
    def kill(pid, _sig):
        if pid != 4343:
            raise ProcessLookupError(pid)

    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, pid: "started" if pid == 4343 else None)
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_text(f"{first_line}\nstarted\n")

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is True


@pytest.mark.parametrize("rest", [b"other\n", b"", b" \t\n", b"\xff\n"],
                         ids=["another_start_time", "missing", "blank", "not_utf8"])
def test_lock_waited_is_false_for_a_living_waiter_whose_second_line_is_not_its_start_time(monkeypatch, tmp_path, rest):
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_bytes(b"4343\n" + rest)

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is False


@pytest.mark.parametrize("pid, error", [("4343", ProcessLookupError), ("9" * 30, OverflowError)],
                         ids=["no_process", "pid_too_large"])
def test_lock_waited_is_false_when_kill_0_finds_no_process_though_the_start_time_would_match(monkeypatch, tmp_path, pid, error):
    def kill(_pid, _sig):
        raise error

    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_text(f"{pid}\nstarted\n")

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is False


def test_lock_waited_is_true_when_kill_0_is_refused_permission_and_the_start_time_matches(monkeypatch, tmp_path):
    def kill(_pid, _sig):
        raise PermissionError

    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_text("4343\nstarted\n")

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is True


@pytest.mark.parametrize("first_line", ["word", "0", "-1", "4343\r", ""],
                         ids=["word", "zero", "negative", "carriage_return", "empty"])
def test_lock_waited_is_false_for_a_first_line_that_is_no_pid_though_the_start_time_would_match(monkeypatch, tmp_path, first_line):
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_bytes(f"{first_line}\nstarted\n".encode())

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is False


def test_lock_waited_is_false_for_a_first_line_of_non_ascii_digits_though_the_start_time_would_match(monkeypatch, tmp_path):
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_bytes("\u0664\u0663\u0664\u0663\nstarted\n".encode("utf-8"))

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is False


@pytest.mark.parametrize("content", [b"", b" \t\r\n\n"], ids=["empty", "whitespace_only"])
def test_lock_waited_is_true_for_an_empty_or_blank_marker_as_an_older_leg_writes_it(tmp_path, content):
    marker = tmp_path / "wait"
    marker.write_bytes(content)

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is True


def test_lock_waited_is_false_for_a_marker_holding_only_a_non_ascii_space(tmp_path):
    marker = tmp_path / "wait"
    marker.write_bytes("\u00a0".encode("utf-8"))

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is False


@pytest.mark.parametrize("name", ["missing", ""], ids=["missing_file", "directory"])
def test_lock_waited_is_false_for_a_marker_that_cannot_be_read(tmp_path, name):
    marker = tmp_path / name

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is False


@pytest.mark.parametrize("rest", [" \tstarted\t \n", "started\nmore\n", "started\n\n\n"],
                         ids=["spaces_and_tabs_around_start_time", "more_lines", "blank_lines"])
def test_lock_waited_is_true_for_a_padded_start_time_or_one_that_more_lines_follow(monkeypatch, tmp_path, rest):
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_text(f"4343\n{rest}")

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is True


def test_lock_waited_is_true_for_a_start_time_with_non_ascii_whitespace_around_it(monkeypatch, tmp_path):
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_bytes("4343\n\u00a0started\u3000\n".encode("utf-8"))

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is True


def test_lock_waited_is_true_for_a_waiter_whose_marker_has_a_line_that_is_not_utf8_after_its_start_time(monkeypatch, tmp_path):
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_bytes(b"4343\nstarted\n\xff\n")

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is True


@pytest.mark.parametrize("second_line, waited", [("started\rmore", False), ("\rstarted", True),
                                                 ("started\fmore", False), ("\fstarted", True)],
                         ids=["cr_then_text", "cr_first", "ff_then_text", "ff_first"])
def test_lock_waited_takes_all_of_the_second_line_up_to_a_newline_as_the_start_time(monkeypatch, tmp_path, second_line, waited):
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_bytes(f"4343\n{second_line}\n".encode())

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is waited


def test_lock_waited_raises_value_error_for_a_pid_of_more_digits_than_int_takes(tmp_path):
    marker = tmp_path / "wait"
    marker.write_text("9" * 5000 + "\nstarted\n")
    leaf_signs = importlib.import_module("veri.leaf_signs")

    with pytest.raises(ValueError):
        leaf_signs.lock_waited(str(marker))


@pytest.mark.parametrize("now, idle", [(700, 600), (750, 650)], ids=["at_the_window", "past_the_window"])
def test_tool_idleness_is_seen_unchanged_and_the_reason_once_no_cpu_change_and_no_line_for_the_window(now, idle):
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(now, 7), [], 600) == (
        (100, 7), f"no descendant CPU for {idle}s (VERI_TOOL_IDLE window 600s)")


def test_tool_idleness_is_seen_unchanged_and_no_reason_one_second_short_of_the_window():
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(699, 7), [], 600) == ((100, 7), "")


@pytest.mark.parametrize("last_cpu, cpu", [(7, 9), (7, None), (None, None)],
                         ids=["changed", "not_made", "never_made"])
def test_tool_idleness_is_now_and_cpu_and_no_reason_past_the_window_when_cpu_changed_or_was_not_read(last_cpu, cpu):
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, last_cpu), leaf_signs.Reading(750, cpu), [], 600) == ((750, cpu), "")


def test_tool_idleness_is_now_and_cpu_and_no_reason_past_the_window_when_a_new_line_holds_text():
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(750, 7), [b"\n", b"working\n"], 600) == ((750, 7), "")


def test_tool_idleness_is_seen_unchanged_and_the_reason_past_the_window_when_every_new_line_is_blank():
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(750, 7), [b"\n", b"   \n"], 600) == (
        (100, 7), "no descendant CPU for 650s (VERI_TOOL_IDLE window 600s)")


@pytest.mark.parametrize("polled", [None, 1], ids=["leaf_running", "leaf_ended"])
def test_leaf_end_is_success_and_0_when_the_exit_code_file_holds_0_whatever_the_leaf_does(tmp_path, polled):
    rcfile = tmp_path / "rc"
    rcfile.write_text("0\n")
    leaf = types.SimpleNamespace(poll=lambda: polled)

    assert importlib.import_module("veri.leaf_signs").leaf_end(leaf, str(rcfile)) == ("success", "", "0")


@pytest.mark.parametrize("held", [b"0\r\n", b"0\r"], ids=["crlf", "bare_cr"])
def test_leaf_end_is_success_and_0_when_the_exit_code_file_holds_0_and_a_carriage_return_ending(tmp_path, held):
    rcfile = tmp_path / "rc"
    rcfile.write_bytes(held)
    leaf = types.SimpleNamespace(poll=lambda: None)

    assert importlib.import_module("veri.leaf_signs").leaf_end(leaf, str(rcfile)) == ("success", "", "0")


@pytest.mark.parametrize(
    "held, rc", [("3\n", "3"), (" 0 ", " 0 "), ("0 ", "0 "), ("", "")],
    ids=["3_and_a_newline", "0_in_spaces", "0_and_a_space", "empty"])
def test_leaf_end_is_failure_and_the_text_for_any_other_exit_code_file(tmp_path, held, rc):
    rcfile = tmp_path / "rc"
    rcfile.write_text(held)
    leaf = types.SimpleNamespace(poll=lambda: None)

    assert importlib.import_module("veri.leaf_signs").leaf_end(leaf, str(rcfile)) == ("failure", "", rc)


def test_leaf_end_is_killed_external_and_0_when_the_leaf_has_ended_and_there_is_no_exit_code_file(tmp_path):
    leaf = types.SimpleNamespace(poll=lambda: 0)
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.leaf_end(leaf, str(tmp_path / "rc")) == ("killed-external", "killed-external", "0")


def test_leaf_end_raises_unicode_decode_error_for_an_exit_code_file_that_is_not_utf_8(tmp_path):
    rcfile = tmp_path / "rc"
    rcfile.write_bytes(b"\xff\n")
    leaf = types.SimpleNamespace(poll=lambda: None)
    leaf_signs = importlib.import_module("veri.leaf_signs")

    with pytest.raises(UnicodeDecodeError):
        leaf_signs.leaf_end(leaf, str(rcfile))


@pytest.mark.parametrize("polled, written", [(None, False), (0, True)],
                         ids=["leaf_running", "file_appears_while_polled"])
def test_leaf_end_is_none_while_the_leaf_runs_or_when_the_exit_code_file_appears_as_it_is_polled(
        tmp_path, polled, written):
    rcfile = tmp_path / "rc"

    def poll():
        if written:
            rcfile.write_text("0\n")
        return polled

    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.leaf_end(types.SimpleNamespace(poll=poll), str(rcfile)) is None


def test_open_tool_call_prints_fractional_and_non_numeric_elapsed_seconds_as_they_are():
    open_tool_call = importlib.import_module("veri.leaf_signs").open_tool_call

    def call_after(seconds):
        records = [
            {"message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}},
            {"type": "tool_progress", "parent_tool_use_id": "a", "elapsed_time_seconds": seconds},
        ]
        return open_tool_call("".join(json.dumps(record) + "\n" for record in records), str)

    assert call_after(1.5) == "Read (1.5s)"
    assert call_after("soon") == "Read (soons)"


def test_open_tool_call_is_none_when_a_tool_result_without_a_tool_use_id_follows_a_last_call_without_an_id():
    text = "".join(
        json.dumps({"message": {"content": [block]}}) + "\n"
        for block in [{"type": "tool_use", "name": "Read", "input": {}}, {"type": "tool_result"}]
    )

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) is None


def test_open_tool_call_raises_recursion_error_for_a_very_deeply_nested_log_line():
    with pytest.raises(RecursionError):
        importlib.import_module("veri.leaf_signs").open_tool_call("[" * 100_000 + "\n", str)


def test_open_tool_call_gives_a_last_call_without_an_id_the_seconds_of_an_unparented_progress_record():
    records = [
        {"message": {"content": [{"type": "tool_use", "name": "Read", "input": {}}]}},
        {"type": "tool_progress", "elapsed_time_seconds": 7},
    ]
    text = "".join(json.dumps(record) + "\n" for record in records)

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (7s)"


@pytest.mark.parametrize(
    "records, call",
    [
        ([{"message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}},
          {"type": "tool_progress", "parent_tool_use_id": "a", "elapsed_time_seconds": None}], "Read (Nones)"),
        ([{"type": "tool_progress", "parent_tool_use_id": "a", "elapsed_time_seconds": 8},
          {"message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}}], "Read (8s)"),
    ],
    ids=["null_seconds", "progress_before_its_call"])
def test_open_tool_call_gives_the_seconds_a_progress_record_holds_wherever_it_stands(records, call):
    text = "".join(json.dumps(record) + "\n" for record in records)

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == call


def test_open_tool_call_reads_a_last_log_line_that_has_no_final_newline():
    text = json.dumps({"message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}})

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


def test_lock_waited_probes_the_pid_with_signal_0_and_no_other(monkeypatch, tmp_path):
    probes = set()
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", lambda pid, sig: probes.add((pid, sig)))
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, _pid: "started")
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_text("4343\nstarted\n")

    importlib.import_module("veri.leaf_signs").lock_waited(str(marker))

    assert probes == {(4343, 0)}


@pytest.mark.parametrize("content, waiter", [("1\nstarted\n", 1), ("007\nstarted\n", 7), ("4343\nstarted", 4343)],
                         ids=["pid_1", "leading_zeros", "no_final_newline"])
def test_lock_waited_is_true_for_the_lowest_pid_a_zero_led_pid_and_an_unended_start_time(monkeypatch, tmp_path, content, waiter):
    def kill(pid, _sig):
        if pid != waiter:
            raise ProcessLookupError(pid)

    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, pid: "started" if pid == waiter else None)
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)
    marker = tmp_path / "wait"
    marker.write_text(content)

    assert importlib.import_module("veri.leaf_signs").lock_waited(str(marker)) is True


@pytest.mark.parametrize("content", [b"4343", b"4343\xff\nstarted\n", b"4343\n \t\n"],
                         ids=["pid_alone_without_a_newline", "non_utf8_byte_beside_the_pid", "blank_start_time"])
def test_lock_waited_is_false_for_a_marker_without_a_clean_pid_and_start_time_that_would_else_be_accepted(
        monkeypatch, tmp_path, content):
    leaf_signs = importlib.import_module("veri.leaf_signs")
    monkeypatch.setattr(os, "kill", lambda _pid, _sig: None)
    monkeypatch.setattr(leaf_signs, "same_start", lambda _started, _pid: True)
    marker = tmp_path / "wait"
    marker.write_bytes(content)

    assert leaf_signs.lock_waited(str(marker)) is False


def test_lock_waited_is_false_when_the_probe_raises_an_os_error_other_than_permission_error(monkeypatch, tmp_path):
    def kill(_pid, _sig):
        raise OSError(errno.EINVAL, "invalid argument")

    leaf_signs = importlib.import_module("veri.leaf_signs")
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(leaf_signs, "same_start", lambda _started, _pid: True)
    marker = tmp_path / "wait"
    marker.write_text("4343\nstarted\n")

    assert leaf_signs.lock_waited(str(marker)) is False


def test_tool_idleness_takes_a_cpu_reading_that_fell_as_activity():
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(750, 5), [], 600) == ((750, 5), "")


@pytest.mark.parametrize("held, end", [("0\n\n\n", ("success", "", "0")), ("00", ("failure", "", "00"))],
                         ids=["0_and_three_newlines", "00"])
def test_leaf_end_takes_off_every_trailing_newline_and_is_success_for_0_alone(tmp_path, held, end):
    rcfile = tmp_path / "rc"
    rcfile.write_text(held)
    leaf = types.SimpleNamespace(poll=lambda: None)

    assert importlib.import_module("veri.leaf_signs").leaf_end(leaf, str(rcfile)) == end


@pytest.mark.parametrize("polled, end", [(None, None), (0, ("killed-external", "killed-external", "0"))],
                         ids=["leaf_running", "leaf_ended"])
def test_leaf_end_takes_a_directory_at_the_exit_code_path_for_no_exit_code_file(tmp_path, polled, end):
    leaf = types.SimpleNamespace(poll=lambda: polled)

    assert importlib.import_module("veri.leaf_signs").leaf_end(leaf, str(tmp_path)) == end


def test_open_tool_call_is_0s_when_a_progress_record_names_the_call_only_as_its_tool_use_id():
    records = [
        {"message": {"content": [{"type": "tool_use", "id": "a", "name": "Read", "input": {}}]}},
        {"type": "tool_progress", "tool_use_id": "a", "elapsed_time_seconds": 5},
    ]
    text = "".join(json.dumps(record) + "\n" for record in records)

    assert importlib.import_module("veri.leaf_signs").open_tool_call(text, str) == "Read (0s)"


def test_tool_idleness_reads_no_line_after_the_first_one_that_holds_text():
    def lines():
        yield b"\n"
        yield b"working\n"
        raise AssertionError("read past the first line with text")

    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(750, 7), lines(), 600) == ((750, 7), "")


@pytest.mark.parametrize("cpu", [None, 9], ids=["absent", "changed"])
def test_tool_idleness_reads_no_line_when_the_cpu_reading_is_absent_or_changed(cpu):
    def lines():
        raise AssertionError("read a line")
        yield

    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(750, cpu), lines(), 600) == ((750, cpu), "")


@pytest.mark.parametrize("at, reason", [
    (699, ""),
    (700, "no descendant CPU for 600s (VERI_TOOL_IDLE window 600s)"),
    (750, "no descendant CPU for 650s (VERI_TOOL_IDLE window 600s)"),
], ids=["short_of_the_window", "at_the_window", "past_the_window"])
def test_tool_idleness_given_a_reading_keeps_seen_and_names_the_idle_seconds_once_the_window_is_reached(at, reason):
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(at, 7), [b"\n", b"   \n"], 600) == ((100, 7), reason)


@pytest.mark.parametrize("last_cpu, cpu, lines", [
    (7, 9, []),
    (7, 5, []),
    (7, None, []),
    (None, None, []),
    (7, 7, [b"\n", b"working\n"]),
], ids=["cpu_rose", "cpu_fell", "cpu_not_read", "cpu_never_read", "new_line_with_text"])
def test_tool_idleness_given_a_reading_is_that_reading_as_the_next_seen_and_no_reason_on_activity(last_cpu, cpu, lines):
    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, last_cpu), leaf_signs.Reading(at=750, cpu=cpu), lines, 600) == ((750, cpu), "")


def test_tool_idleness_given_a_reading_reads_no_line_after_the_first_one_that_holds_text():
    def lines():
        yield b"\n"
        yield b"working\n"
        raise AssertionError("read past the first line with text")

    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(750, 7), lines(), 600) == ((750, 7), "")


@pytest.mark.parametrize("cpu", [None, 9], ids=["absent", "changed"])
def test_tool_idleness_given_a_reading_reads_no_line_when_its_cpu_is_absent_or_changed(cpu):
    def lines():
        raise AssertionError("read a line")
        yield

    leaf_signs = importlib.import_module("veri.leaf_signs")

    assert leaf_signs.tool_idleness((100, 7), leaf_signs.Reading(750, cpu), lines(), 600) == ((750, cpu), "")
