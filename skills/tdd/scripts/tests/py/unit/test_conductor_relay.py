"""In-process cases for veri/conductor_relay.py, the stream relay run_conductor.py hands the child's stdout to."""
import importlib
import types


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
