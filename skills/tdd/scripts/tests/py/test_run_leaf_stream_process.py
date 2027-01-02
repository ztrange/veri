"""Process cases of run_leaf: copying the leaf's stream to stdout and the stream file, redaction and the extraction."""
import importlib
import io
import os
import pathlib
import select
import socket
import subprocess
import sys
import threading
import time

from run_leaf_process_support import _INIT_LINE, _FakeLeaf, _StdinSink, _workspace, _write_prompt


def _as_extract_result_sh_prints(stream):
    extract_result = importlib.import_module("veri.extract_result")
    stdin = io.TextIOWrapper(io.BytesIO(stream), encoding=sys.__stdin__.encoding,
                             errors=sys.__stdin__.errors)
    stdout = io.TextIOWrapper(io.BytesIO(), encoding=sys.__stdout__.encoding,
                              errors=sys.__stdout__.errors, newline="\n")
    saved = sys.stdin, sys.stdout
    sys.stdin, sys.stdout = stdin, stdout
    try:
        extract_result.main([])
    except UnicodeDecodeError:
        pass
    finally:
        sys.stdin, sys.stdout = saved
    stdout.flush()
    return stdout.buffer.getvalue()


def test_main_writes_after_the_leaf_ends_a_newline_then_the_extraction_the_stream_twice_with_no_result_record_and_a_non_utf8_byte_as_extract_result_sh_prints_it(
        tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    with_result = (b'{"type":"assistant","message":{"content":[]}}\n'
                   b'{"type":"result","subtype":"success","result":"done"}\n')
    without_result = b'{"type":"system","subtype":"init"}\nplain line\n'
    non_utf8 = b'{"type":"system","subtype":"init"}\nraw \xff\xfe byte\n'
    for name in ("__stdin__", "__stdout__"):
        monkeypatch.setattr(sys, name, io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="surrogateescape"))

    outs = []
    for stream in (with_result, without_result, non_utf8):
        monkeypatch.setattr(subprocess, "Popen",
                            lambda argv, *args, stream=stream, **kwargs:
                            _FakeLeaf([], argv, stream=stream, **kwargs))
        run_leaf.main(["prompt.txt"])
        outs.append(capfdbinary.readouterr().out)

    assert outs == [
        with_result + b"\n" + b"done\n",
        without_result + b"\n" + without_result,
        non_utf8 + b"\n" + b'{"type":"system","subtype":"init"}\n' b"raw \xff\xfe byte\n",
    ]


def test_6127_a_leafs_stream_holding_no_listed_variables_value_reaches_stdout_and_the_stream_file_byte_for_byte(
        tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("VERI_REDACT_VARS", "VERI_OAUTH_TOKEN")
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "example-value-123")
    unlisted_token = b"ghp_" + b"A" * 36
    stream = (_INIT_LINE + b"caf\xe9 \xff\xfe not UTF-8\n"
              + b'{"type":"result","subtype":"success","result":"' + unlisted_token + b'"}\n'
              + b"cut short: example-value-")
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf([], argv, stream=stream, **kwargs))
    removed = []
    remove = os.remove

    def keeping_what_it_removes(path):
        removed.append(pathlib.Path(path).read_bytes())
        remove(path)

    monkeypatch.setattr(os, "remove", keeping_what_it_removes)

    run_leaf.main(["prompt.txt"])

    assert (capfdbinary.readouterr().out, stream in removed) == (
        stream + b"\n" + _as_extract_result_sh_prints(stream), True)


def test_6127_a_listed_variables_value_held_whole_in_one_read_reaches_stdout_and_the_stream_file_as_redacted(
        tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("VERI_REDACT_VARS", "VERI_OAUTH_TOKEN FAKE_SECRET")
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "example-value-123")
    monkeypatch.setenv("FAKE_SECRET", "hunter22")

    def stream_holding(token, secret):
        return (_INIT_LINE + b"VERI_OAUTH_TOKEN=" + token + b"\n"
                + b'{"type":"result","subtype":"success","result":"' + token + b" " + secret + b'"}\n')

    stream = stream_holding(b"example-value-123", b"hunter22")
    redacted = stream_holding(b"[redacted]", b"[redacted]")
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf([], argv, stream=stream, **kwargs))
    removed = []
    remove = os.remove

    def keeping_what_it_removes(path):
        removed.append(pathlib.Path(path).read_bytes())
        remove(path)

    monkeypatch.setattr(os, "remove", keeping_what_it_removes)

    run_leaf.main(["prompt.txt"])

    assert (capfdbinary.readouterr().out, redacted in removed) == (
        redacted + b"\n" + _as_extract_result_sh_prints(redacted), True)


def test_6127_a_listed_variables_value_split_across_two_reads_reaches_stdout_and_the_stream_file_as_redacted(
        tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("VERI_REDACT_VARS", "VERI_OAUTH_TOKEN")
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "example-value-123")
    head = _INIT_LINE + b'{"type":"result","subtype":"success","result":"'
    tail = b'"}\n'
    redacted = head + b"[redacted]" + tail

    class _TwoReadLeaf(_FakeLeaf):
        def __init__(self, argv, *args, **kwargs):
            read_end, write_end = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
            with write_end:
                for chunk in (head + b"example-", b"value-123" + tail, b""):
                    write_end.send(chunk)
            self.stdin = _StdinSink()
            self.stdout = read_end
            self.returncode = 0
            self.pid = 0

    monkeypatch.setattr(subprocess, "Popen", _TwoReadLeaf)
    removed = []
    remove = os.remove

    def keeping_what_it_removes(path):
        removed.append(pathlib.Path(path).read_bytes())
        remove(path)

    monkeypatch.setattr(os, "remove", keeping_what_it_removes)

    run_leaf.main(["prompt.txt"])

    assert (capfdbinary.readouterr().out, redacted in removed) == (
        redacted + b"\n" + _as_extract_result_sh_prints(redacted), True)


def test_6127_a_listed_value_holding_another_split_across_two_reads_reaches_stdout_and_the_stream_file_wholly_redacted(
        tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("VERI_REDACT_VARS", "FAKE_SHORT FAKE_LONG")
    monkeypatch.setenv("FAKE_SHORT", "inner-value")
    monkeypatch.setenv("FAKE_LONG", "head-inner-value-tail")
    head = _INIT_LINE + b'{"type":"result","subtype":"success","result":"'
    tail = b'"}\n'
    redacted = head + b"[redacted]" + tail

    class _TwoReadLeaf(_FakeLeaf):
        def __init__(self, argv, *args, **kwargs):
            read_end, write_end = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
            with write_end:
                for chunk in (head + b"head-inner-value-ta", b"il" + tail, b""):
                    write_end.send(chunk)
            self.stdin = _StdinSink()
            self.stdout = read_end
            self.returncode = 0
            self.pid = 0

    monkeypatch.setattr(subprocess, "Popen", _TwoReadLeaf)
    removed = []
    remove = os.remove

    def keeping_what_it_removes(path):
        removed.append(pathlib.Path(path).read_bytes())
        remove(path)

    monkeypatch.setattr(os, "remove", keeping_what_it_removes)

    run_leaf.main(["prompt.txt"])

    assert (capfdbinary.readouterr().out, redacted in removed) == (
        redacted + b"\n" + _as_extract_result_sh_prints(redacted), True)


def test_main_writes_each_chunk_of_the_leafs_stdout_to_stdout_and_the_stream_temp_file_before_the_next_chunk_is_read(
        tmp_path, monkeypatch):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    first = b'{"type":"system","subtype":"init"}\n'
    second = b'{"type":"result","subtype":"success","result":"done"}\n'
    leaf_read, leaf_write = os.pipe()

    class _ChunkedLeaf(_FakeLeaf):
        def __init__(self, argv, *args, **kwargs):
            self.stdout = open(leaf_read, "rb", buffering=0)
            self.returncode = 0
            self.pid = 0

    monkeypatch.setattr(subprocess, "Popen", _ChunkedLeaf)

    def next_stdout_chunk():
        ready, _, _ = select.select([out_read], [], [], 5)
        return os.read(out_read, 65536) if ready else b"<nothing on stdout>"

    def a_stream_file_holds(expected):
        deadline = time.monotonic() + 5
        while expected not in [path.read_bytes() for path in sorted(tmp.iterdir())]:
            if time.monotonic() > deadline:
                return False
            time.sleep(0.01)
        return True

    out_read, out_write = os.pipe()
    saved_stdout = os.dup(1)
    os.dup2(out_write, 1)
    results = []
    leaf = threading.Thread(target=lambda: results.append(run_leaf.main(["prompt.txt"])))
    observed = []
    try:
        leaf.start()
        os.write(leaf_write, first)
        observed.append((next_stdout_chunk(), a_stream_file_holds(first)))
        os.write(leaf_write, second)
        observed.append((next_stdout_chunk(), a_stream_file_holds(first + second)))
    finally:
        os.close(leaf_write)
        leaf.join()
        os.dup2(saved_stdout, 1)
        os.close(saved_stdout)
        os.close(out_write)
    rest = b""
    while chunk := os.read(out_read, 65536):
        rest += chunk
    os.close(out_read)

    assert (observed, results, rest) == (
        [(first, True), (second, True)], [0], b"\n" + b"done\n")
