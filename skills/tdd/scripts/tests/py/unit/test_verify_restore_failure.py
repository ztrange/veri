"""In-process cases for veri/verify.py: an update-ref restoring HEAD that fails."""
import importlib
import os
import subprocess

from verify_support import (
    BRANCH,
    assert_prompt_rendered,
    no_ambient_leaf_args,  # noqa: F401
    through_fixture,
    write_inputs,
)


def test_main_returns_2_with_no_traceback_when_the_update_ref_restoring_head_fails_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            if verb == "update-ref":
                return subprocess.CompletedProcess(args, 128, None, None)
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert ("update-ref" in verbs, code, b"Traceback" in captured.err) == (True, 2, False)


def test_main_returns_2_not_1_when_the_update_ref_restoring_head_exits_1_1183(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            if verb == "update-ref":
                return subprocess.CompletedProcess(args, 1, None, None)
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert ("update-ref" in verbs, code) == (True, 2)


def test_main_returns_2_with_no_traceback_when_git_cannot_be_started_to_restore_head_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            if verb == "update-ref":
                raise FileNotFoundError(2, "No such file or directory", "git")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    raised = None
    try:
        code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    except OSError as error:
        code, raised = None, type(error).__name__

    captured = capfdbinary.readouterr()
    assert ("update-ref" in verbs, code, raised, b"Traceback" in captured.err) == (True, 2, None, False)
