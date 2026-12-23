"""In-process cases for veri/conductor_relay.py, the stream relay conductor_launch.py hands the child's stdout to."""
import importlib
import json
import types

import pytest


def _collectors():
    return types.SimpleNamespace(unread=[], results=[], records=[])


def test_a_terminal_write_error_marks_the_stream_unread_and_the_relay_finishes(monkeypatch):
    relay_mod = importlib.import_module("veri.conductor_relay")
    written = []

    def broken_write(fd, data):
        written.append((fd, data))
        raise BrokenPipeError("terminal closed")

    monkeypatch.setattr(relay_mod.os, "write", broken_write)
    collectors = _collectors()
    lines = [b'{"type":"result","result":"one"}\n', b'{"type":"result","result":"two"}\n']

    relay_mod.relay(iter(lines), 7, collectors)

    assert written == [(7, lines[0]), (7, lines[1])]
    assert collectors.unread == [True, True]
    assert collectors.results == ["one", "two"]


def test_a_working_terminal_leaves_the_stream_read(monkeypatch):
    relay_mod = importlib.import_module("veri.conductor_relay")
    written = []
    monkeypatch.setattr(relay_mod.os, "write", lambda fd, data: written.append(data))
    collectors = _collectors()

    relay_mod.relay(iter([b"not json\n"]), 7, collectors)

    assert written == [b"not json\n"]
    assert collectors.unread == []


def test_6127_a_stream_holding_no_listed_variables_value_reaches_the_terminal_byte_for_byte(monkeypatch):
    relay_mod = importlib.import_module("veri.conductor_relay")
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "example-value-123")
    written = []
    monkeypatch.setattr(relay_mod.os, "write", lambda fd, data: written.append(data))
    unlisted_token = b"ghp_" + b"A" * 36
    lines = [b"caf\xe9 \xff\xfe not UTF-8\n",
             b'{"type":"user","message":{"content":[{"type":"tool_result","content":"' + unlisted_token + b'"}]}}\n']

    relay_mod.relay(iter(lines), 7, _collectors())

    assert b"".join(written) == b"".join(lines)


def test_6127_a_listed_variables_value_shorter_than_8_characters_reaches_the_terminal_unchanged(monkeypatch):
    relay_mod = importlib.import_module("veri.conductor_relay")
    monkeypatch.setenv("VERI_REDACT_VARS", "VERI_OAUTH_TOKEN")
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "short-7")
    written = []
    monkeypatch.setattr(relay_mod.os, "write", lambda fd, data: written.append(data))
    line = b'{"type":"user","message":{"content":[{"type":"tool_result","content":"VERI_OAUTH_TOKEN=short-7"}]}}\n'

    relay_mod.relay(iter([line]), 7, _collectors())

    assert b"".join(written) == line


@pytest.mark.parametrize("written_as", [
    lambda value: value,
    lambda value: json.dumps(value)[1:-1],
    lambda value: json.dumps(value, ensure_ascii=False)[1:-1],
], ids=["as-it-is", "json-u-escapes", "json-raw-non-ascii"])
def test_6127_a_listed_variables_value_reaches_the_terminal_redacted(monkeypatch, written_as):
    relay_mod = importlib.import_module("veri.conductor_relay")
    values = {"VERI_OAUTH_TOKEN": 'exämple"value-123', "FAKE_SECRET": "other\\sécret-456"}
    monkeypatch.setenv("VERI_REDACT_VARS", " ".join(values))
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    written = []
    monkeypatch.setattr(relay_mod.os, "write", lambda fd, data: written.append(data))
    line = b"\xff one=%s two=%s end\n" % tuple(written_as(value).encode() for value in values.values())

    relay_mod.relay(iter([line]), 7, _collectors())

    assert b"".join(written) == b"\xff one=[redacted] two=[redacted] end\n"


def test_6127_a_listed_value_inside_a_longer_listed_value_leaves_none_of_the_longer_one_on_the_terminal(monkeypatch):
    relay_mod = importlib.import_module("veri.conductor_relay")
    values = {"FAKE_SHORT": "inner-value", "FAKE_LONG": "head-inner-value-tail"}
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    written = []
    monkeypatch.setattr(relay_mod.os, "write", lambda fd, data: written.append(data))
    line = b"one=%s end\n" % values["FAKE_LONG"].encode()

    for order in ("FAKE_SHORT FAKE_LONG", "FAKE_LONG FAKE_SHORT"):
        monkeypatch.setenv("VERI_REDACT_VARS", order)
        relay_mod.relay(iter([line]), 7, _collectors())

    assert written == [b"one=[redacted] end\n"] * 2
