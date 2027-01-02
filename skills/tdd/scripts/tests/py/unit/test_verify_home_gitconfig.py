"""In-process cases for veri/verify.py: a leaf that touches the home gitconfig, and one that cannot be read."""
import importlib
import os
import subprocess

import pytest
from verify_support import (
    BRANCH,
    answering_leaf,
    assert_prompt_rendered,
    no_ambient_leaf_args,  # noqa: F401
    through_fixture,
    write_inputs,
)


@pytest.mark.parametrize("before, after", [(b"[user]\n\tname = op\n", b"[user]\n\tname = leaf\n"),
                                           (None, b"[user]\n\tname = leaf\n"),
                                           (b"[user]\n\tname = op\n", None)])
def test_main_returns_2_naming_home_gitconfig_when_the_leaf_changed_created_or_deleted_it_and_restores_nothing(
        before, after, tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    if before is not None:
        gitconfig.write_bytes(before)
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "7")
    started = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        started.append(" ".join(words) if name == "git" else name)
        if name == "git":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
        if name == "supervise.sh":
            if after is None:
                gitconfig.unlink()
            else:
                gitconfig.write_bytes(after)
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    left = gitconfig.read_bytes() if gitconfig.exists() else None
    assert (code, captured.out) == (
        2, ("verifier leaf modified the operator's global git config — verdict not accepted"
            " (see .tdd/verify-green.log); changed:\n%s\n" % os.path.join(str(home), ".gitconfig")).encode())
    assert (left, events.records(), any(" update-ref refs/veri/attempts/" in w for w in started)) == (after, [], False)


def test_main_reports_a_leaf_that_changed_both_the_repository_and_home_gitconfig_for_the_repository_only(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    writes = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            if verb == "write-tree":
                writes.append(verb)
                return subprocess.CompletedProcess(args, 0, trees[min(len(writes), 2) - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            gitconfig.write_bytes(b"[user]\n\tname = leaf\n")
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out) == (
        2, "verifier leaf modified the repository — verdict not accepted"
           " (see .tdd/verify-green.log); changed:\nsrc.txt\n".encode())


def test_main_returns_2_before_any_leaf_launches_when_reading_home_gitconfig_a_regular_file_raises_oserror_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    launched = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine\n")
    real_open = open

    def unreadable(path, *args, **kwargs):
        if os.fspath(path) == str(gitconfig):
            raise PermissionError(13, "Permission denied", os.fspath(path))
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", unreadable)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out, launched) == (2, b"", [])


def test_main_returning_2_because_reading_home_gitconfig_raised_oserror_names_that_path_on_stderr_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    answering_leaf(monkeypatch, fake_processes, b"")
    real_open = open

    def unreadable(path, *args, **kwargs):
        if os.fspath(path) == str(gitconfig):
            raise PermissionError(13, "Permission denied", os.fspath(path))
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", unreadable)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err) == (2, True)


def test_main_returns_2_naming_home_gitconfig_on_stderr_without_launching_a_leaf_when_it_is_a_directory_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    gitconfig = home / ".gitconfig"
    gitconfig.mkdir()
    launched = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine\n")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err, b"Traceback" in captured.err,
            launched) == (2, True, False, [])


def test_main_returns_2_naming_home_gitconfig_on_stderr_when_the_leaf_left_it_a_directory_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
        if name == "supervise.sh":
            gitconfig.unlink()
            gitconfig.mkdir()
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err, b"Traceback" in captured.err) == (2, True, False)


def test_main_returns_2_naming_home_gitconfig_on_stderr_when_the_leaf_left_it_unreadable_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    leaf_ran = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
        if name == "supervise.sh":
            leaf_ran.append(name)
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    real_open = open

    def unreadable_after_the_leaf(path, *args, **kwargs):
        if leaf_ran and os.fspath(path) == str(gitconfig):
            raise PermissionError(13, "Permission denied", os.fspath(path))
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", unreadable_after_the_leaf)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err, b"Traceback" in captured.err,
            leaf_ran) == (2, True, False, ["supervise.sh"])
