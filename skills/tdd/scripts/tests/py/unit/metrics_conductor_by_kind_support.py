"""What the cases on `conductor.by_kind` share: a turn's tool calls and the results around them."""
import importlib

import pytest


@pytest.fixture(autouse=True)
def no_records_on_origin(monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.run_ref"), "read", lambda issue, name, cwd, fetch=True: None)


def calling(record, *tools):
    """`record`'s turn as the stream log writes it: one record per tool call, all under the one message id."""
    return [dict(record, message=dict(record["message"], content=[
        {"type": "tool_use", "id": "t%d" % position, "name": name, "input": given}]))
        for position, (name, given) in enumerate(tools)]


def answered(tool_use_id):
    """The record holding the result of a tool call that exited 0, as the stream log writes it."""
    return {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": tool_use_id, "type": "tool_result", "content": "ok", "is_error": False}]}}


def failed(tool_use_id, code):
    """The record holding the result of a Bash call that exited non-zero, as the stream log writes it."""
    return {"type": "user", "message": {"role": "user", "content": [
        {"tool_use_id": tool_use_id, "type": "tool_result", "content": "Exit code %d" % code, "is_error": True}]}}
