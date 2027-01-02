"""Helpers shared by the test_run_leaf_*_process.py files: the workspace, the fake leaf and the stub claude."""
import os

from stub_script import write_stub


def _write_prompt(work, text):
    (work / "prompt.txt").write_text(text)


def _workspace(tmp_path, monkeypatch, *extra_dirs):
    work, home, tmp = (tmp_path / name for name in ("work", "home", "tmp"))
    for path in (work, home, tmp, *(work / name for name in extra_dirs)):
        path.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("TMPDIR", str(tmp))
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.delenv("CLAUDE_BIN", raising=False)
    monkeypatch.delenv("VERI_LEAF_MODEL", raising=False)
    return work, tmp


class _StdinSink:
    def __init__(self):
        self.data = b""

    def write(self, data):
        self.data += data
        return len(data)

    def flush(self):
        pass

    def close(self):
        pass


_INIT_LINE = b'{"type":"system","subtype":"init","session_id":"x"}\n'


class _Launch(list):
    stdin = None


def _with_prompt(argv):
    """argv with the prompt at index 2 whether it arrived after -p or on the child's stdin."""
    sink = getattr(argv, "stdin", None)
    argv = list(argv)
    if argv[1] == "-p" and argv[2].startswith("--") and sink is not None:
        argv.insert(2, os.fsdecode(sink.data.rstrip(b"\n")))
    return argv


class _FakeLeaf:
    def __init__(self, launches, argv, stream=b"", **kwargs):
        launch = _Launch(argv)
        launches.append(launch)
        self.stdin = launch.stdin = _StdinSink() if kwargs.get("stdin") is not None else None
        read_end, write_end = os.pipe()
        os.write(write_end, stream)
        os.close(write_end)
        self.stdout = open(read_end, "rb", buffering=0)
        self.returncode = 0
        self.pid = 0

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        return self.returncode

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stdout.close()
        return False


_RESULT_STREAM = (b'{"type":"system","subtype":"init","session_id":"x"}\n'
                  b'{"type":"assistant","message":{"content":[{"type":"text","text":"VERDICT: PASS"}]}}\n'
                  b'{"type":"result","subtype":"success","is_error":false,"result":"VERDICT: PASS"}\n')


_OK_RESULT_LINE = "printf '%s\\n' '{\"type\":\"result\",\"subtype\":\"success\",\"is_error\":false,\"result\":\"ok\"}'\n"


def _executable(path, text):
    path.write_text(text)
    path.chmod(0o755)
    return path


def _leaf_stub(tmp_path, body):
    return write_stub(tmp_path / "claude", body + _OK_RESULT_LINE)


def _prompt_workspace(tmp_path, monkeypatch, prompt):
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, prompt)
    return work
