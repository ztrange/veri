"""In-process cases for veri/supervise.py: the unanswered tool call a kill names in the stream log."""
import importlib

import pytest
from supervise_unit_support import (
    HARD_TIMEOUT,
    marker_outcome,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def tool_use(call_id, command, name="Bash"):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": call_id, "name": name,
                                                          "input": command}]}}


def tool_progress(call_id, secs):
    return {"type": "tool_progress", "tool_use_id": call_id + "-heartbeat", "tool_name": "Bash",
            "parent_tool_use_id": call_id, "elapsed_time_seconds": secs, "heartbeat": True}


def tool_result(call_id):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": call_id, "content": "ok"}]}}


LONG_FIRST = "make test TESTS=" + "x" * 200


EXACT_FIRST = "make test TESTS=" + "x" * 104


@pytest.mark.parametrize("lines, named", [
    ([tool_use("toolu_X", {"command": "make test"}), tool_progress("toolu_X", 870), tool_result("toolu_X")],
     None),
    ([tool_use("toolu_X", {"command": LONG_FIRST + "\necho done"})], "Bash: " + LONG_FIRST[:120] + "… (0s)"),
    ([tool_use("toolu_A", {"command": "git status"}), tool_progress("toolu_A", 4), tool_result("toolu_A"),
      tool_use("toolu_B", {"command": "make test"}), tool_progress("toolu_B", 870), tool_progress("toolu_A", 5)],
     "Bash: make test (870s)"),
    ([tool_use("toolu_X", {"command": EXACT_FIRST})], "Bash: " + EXACT_FIRST + " (0s)"),
    ([tool_use("toolu_X", ["make", "test"]), tool_progress("toolu_X", 870)], "Bash (870s)"),
    ([tool_use("toolu_X", {"command": 7}), tool_progress("toolu_X", 870)], "Bash (870s)"),
    ([tool_use("toolu_X", {"command": "make test\necho done"})], "Bash: make test (0s)"),
    (["7", '"x"', "[]", tool_use("toolu_X", {"command": "make test"}), "[]", '"x"', "7"], "Bash: make test (0s)"),
], ids=["answered", "long-multi-line", "second-unanswered", "exactly-120", "input-a-list", "command-a-number",
        "short-multi-line", "non-object-lines"])
def test_a_kill_names_the_unanswered_tool_call_in_the_stream_log_by_its_tool_and_first_command_line_cut_to_120_characters_4627(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, lines, named):
    import json
    log = "".join((line if isinstance(line, str) else json.dumps(line)) + "\n" for line in lines)

    code, last = marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, None, log_text=log)

    assert (code, last) == (HARD_TIMEOUT[0], HARD_TIMEOUT[1] + (f"; in-flight tool call {named}" if named else ""))
