"""Process cases of issue_worktree.py with git routed through a fake: the hand-back by n alone and the seeded log."""
import collections.abc
import importlib
import os
import pathlib
import subprocess
import sys
import tempfile

import pytest

from issue_worktree_process_support import (
    case_works_in_its_scratch_tree,  # noqa: F401
    scratch_repo,
    scratch_wt_path,
)


@pytest.fixture
def issue_worktree():
    return importlib.import_module("veri.issue_worktree")


class Argvs(collections.abc.Sequence):
    """The argv lists a fake_processes fake has recorded so far, read live: a helper hands one back before the code runs."""

    def __init__(self, fake):
        self.fake = fake

    def __len__(self):
        return len(self.fake.seen)

    def __getitem__(self, index):
        return self.fake.argvs[index]

    def __eq__(self, other):
        return self.fake.argvs == other


def routing_git(fake_processes, answers):
    """fake_processes answering each git argv tuple in <answers> with (exit code, stdout, stderr), each stream sent where the call routes it."""
    table = {" ".join(argv): answer for argv, answer in answers.items()}

    def deliver(text, target):
        if target in (subprocess.PIPE, subprocess.DEVNULL):
            return
        if target is None:
            sys.stdout.write(text)
        elif target == 1:
            sys.stdout.write(text)
        elif target == 2 or target == subprocess.STDOUT:
            sys.stderr.write(text)
        else:
            target.write(text)

    def answer(line, **kwargs):
        if line not in table and line.startswith("git for-each-ref "):
            return (0, "", "")
        if line not in table:
            raise AssertionError("unexpected command: %r" % (line,))
        code, stdout, stderr = table[line]
        captured = kwargs.get("capture_output")
        out_to = subprocess.PIPE if captured else kwargs.get("stdout")
        err_to = subprocess.PIPE if captured else kwargs.get("stderr")
        deliver(stdout, out_to)
        deliver(stderr, 2 if err_to is None else err_to)
        return (code, stdout if out_to == subprocess.PIPE else None, stderr if err_to == subprocess.PIPE else None)

    return Argvs(fake_processes.answers({}, default=answer))


def one_listing_repeat_dropped(calls):
    listing = ["git", "worktree", "list", "--porcelain"]
    kept = [list(call) for call in calls]
    if kept.count(listing) > 1:
        del kept[kept.index(listing, kept.index(listing) + 1)]
    return kept


@pytest.mark.process("a stand-in conductor (a claude under run_conductor.py) left running beside real git worktree calls")
def test_main_hands_back_a_registered_worktree_by_n_alone_unless_its_pid_file_names_a_live_conductor(fake_processes,
        monkeypatch, capfd, tmp_path, issue_worktree, run_cli):
    import os

    main_tree = str(tmp_path / "repo")
    path = f"{main_tree}/.tdd/wt/7"
    registry = ("worktree %s\nHEAD 1111111111111111111111111111111111111111\nbranch refs/heads/main\n\n"
                "worktree %s\nHEAD 2222222222222222222222222222222222222222\nbranch refs/heads/tdd/7-slug\n\n"
                % (main_tree, path))
    listing = ("git", "worktree", "list", "--porcelain")
    live = {0, 4242}

    def fake_kill(pid, sig):
        if pid > 2 ** 63:
            raise OverflowError("signed integer is greater than maximum")
        if pid == 1:
            raise PermissionError(1, "Operation not permitted")
        if pid not in live:
            raise ProcessLookupError(3, "No such process")

    monkeypatch.setattr(os, "kill", fake_kill)

    for slug in ("slug", "other"):
        calls = routing_git(fake_processes, {listing: (0, registry, "")})
        code = issue_worktree.main(["7", slug])
        assert (slug, code, capfd.readouterr()[:], one_listing_repeat_dropped(calls)) == (
            slug, 0, (path + "\n", ""), [list(listing)])

    pid_file = pathlib.Path(path) / ".tdd" / "conductor.pid"
    pid_file.parent.mkdir(parents=True)
    for content in ("4242\r\n", "pid 4242\n", "-4242\n", "1\n", "999\n", "99999999999999999999\n", "", "\n", "0\n"):
        pid_file.write_text(content)
        calls = routing_git(fake_processes, {listing: (0, registry, "")})
        code = issue_worktree.main(["7", "slug"])
        assert (content, code, capfd.readouterr()[:], one_listing_repeat_dropped(calls)) == (
            content, 0, (path + "\n", ""), [list(listing)])

    monkeypatch.undo()
    import time

    repo = scratch_repo(tmp_path / "held")
    want = scratch_wt_path(repo, 13)
    assert run_cli(issue_worktree, ["13", "own-run"], cwd=repo)[0] == 0
    real_pid_file = pathlib.Path(want, ".tdd", "conductor.pid")
    real_pid_file.parent.mkdir(parents=True, exist_ok=True)

    real_pid_file.write_text("%d\n" % os.getppid())
    own = run_cli(issue_worktree, ["13", "own-run"], cwd=repo)

    claude_pid = tmp_path / "claude.pid"
    claude = tmp_path / "claude"
    claude.write_text('#!/bin/sh\necho $$ > "%s"\nsleep 30\n' % claude_pid)
    launcher = tmp_path / "run_conductor.py"
    launcher.write_text('#!/bin/sh\n"%s" -p run\n' % claude)
    for stub in (claude, launcher):
        stub.chmod(0o755)
    parent = subprocess.Popen([str(launcher), "13"])
    try:
        for _ in range(200):
            if claude_pid.exists() and claude_pid.read_text().strip():
                break
            time.sleep(0.05)
        holder = claude_pid.read_text().strip()
        real_pid_file.write_text(holder + "\n")
        other = run_cli(issue_worktree, ["13", "own-run"], cwd=repo)
    finally:
        if claude_pid.exists() and claude_pid.read_text().strip():
            os.kill(int(claude_pid.read_text()), 15)
        parent.terminate()
        parent.wait()

    assert (own[0], own[1].strip(), other[0], other[1], holder in other[2]) == (0, want, 2, "", True)


def test_main_puts_a_seeded_log_back_when_the_cut_dies_and_still_maps_the_dying_add_into_0_to_3(fake_processes,
        monkeypatch, capsys, tmp_path, issue_worktree):
    main_tree = str(tmp_path / "repo")
    path = f"{main_tree}/.tdd/wt/63"
    seeded = pathlib.Path(path, ".tdd", "events.jsonl")
    seeded.parent.mkdir(parents=True)
    seeded.write_bytes(b'{"event":"seeded"}\n{"event":"second"}\n')
    tmpdir = tmp_path / "tmp"
    tmpdir.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    monkeypatch.setattr(tempfile, "tempdir", None)
    registry = "worktree %s\nHEAD 1111111111111111111111111111111111111111\nbranch refs/heads/main\n\n" % main_tree
    routing_git(fake_processes, {
        ("git", "worktree", "list", "--porcelain"): (0, registry, ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/heads/tdd/63-own-trap"): (1, "", ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/remotes/origin/tdd/63-own-trap"): (1, "", ""),
        ("git", "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"): (1, "", ""),
        ("git", "remote", "get-url", "origin"): (2, "", "error: No such remote 'origin'\n"),
        ("git", "show-ref", "--verify", "--quiet", "refs/heads/main"): (0, "", ""),
        ("git", "worktree", "add", "-q", "--no-track", "-b", "tdd/63-own-trap", path, "main"): (5, "", ""),
    })
    routed = subprocess.run
    path_at_add = []

    def run(args, **kwargs):
        if list(args[:3]) == ["git", "worktree", "add"]:
            path_at_add.append(sorted(str(p.relative_to(path)) for p in pathlib.Path(path).rglob("*"))
                               if os.path.exists(path) else None)
        return routed(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)

    code = issue_worktree.main(["63", "own-trap"])

    assert (code, capsys.readouterr().out, path_at_add, seeded.read_bytes(), sorted(tmpdir.rglob("*"))) == (
        2, "", [None], b'{"event":"seeded"}\n{"event":"second"}\n', [])


@pytest.mark.parametrize("extra", ["notes.txt", ".tdd/.lock"])
def test_main_leaves_a_path_holding_more_than_the_seeded_log_where_it_is_for_git_to_refuse(fake_processes,
        monkeypatch, capsys, tmp_path, issue_worktree, extra):
    main_tree = str(tmp_path / "repo")
    path = f"{main_tree}/.tdd/wt/63"
    seeded = pathlib.Path(path, ".tdd", "events.jsonl")
    seeded.parent.mkdir(parents=True)
    seeded.write_bytes(b'{"event":"seeded"}\n')
    pathlib.Path(path, extra).write_bytes(b"x\n")
    tmpdir = tmp_path / "tmp"
    tmpdir.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    monkeypatch.setattr(tempfile, "tempdir", None)
    registry = "worktree %s\nHEAD 1111111111111111111111111111111111111111\nbranch refs/heads/main\n\n" % main_tree
    routing_git(fake_processes, {
        ("git", "worktree", "list", "--porcelain"): (0, registry, ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/heads/tdd/63-own-trap"): (1, "", ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/remotes/origin/tdd/63-own-trap"): (1, "", ""),
        ("git", "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"): (1, "", ""),
        ("git", "remote", "get-url", "origin"): (2, "", "error: No such remote 'origin'\n"),
        ("git", "show-ref", "--verify", "--quiet", "refs/heads/main"): (0, "", ""),
        ("git", "worktree", "add", "-q", "--no-track", "-b", "tdd/63-own-trap", path, "main"): (
            128, "", "fatal: '%s' already exists\n" % path),
    })
    routed = subprocess.run
    path_at_add = []

    def run(args, **kwargs):
        if list(args[:3]) == ["git", "worktree", "add"]:
            path_at_add.append(sorted(str(p.relative_to(path)) for p in pathlib.Path(path).rglob("*")))
        return routed(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)

    code = issue_worktree.main(["63", "own-trap"])

    assert (code, capsys.readouterr().out, path_at_add, seeded.read_bytes(), sorted(tmpdir.rglob("*"))) == (
        2, "", [sorted([".tdd", ".tdd/events.jsonl", extra])], b'{"event":"seeded"}\n', [])


def test_main_appends_a_seeded_log_into_the_tdd_directory_a_successful_cut_checked_out(fake_processes,
        monkeypatch, capsys, tmp_path, issue_worktree):
    main_tree = str(tmp_path / "repo")
    path = f"{main_tree}/.tdd/wt/63"
    seeded = pathlib.Path(path, ".tdd", "events.jsonl")
    seeded.parent.mkdir(parents=True)
    seeded.write_bytes(b'{"event":"seeded"}\n')
    tmpdir = tmp_path / "tmp"
    tmpdir.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    monkeypatch.setattr(tempfile, "tempdir", None)
    registry = "worktree %s\nHEAD 1111111111111111111111111111111111111111\nbranch refs/heads/main\n\n" % main_tree
    routing_git(fake_processes, {
        ("git", "worktree", "list", "--porcelain"): (0, registry, ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/heads/tdd/63-own-trap"): (0, "", ""),
        ("git", "worktree", "add", "-q", path, "tdd/63-own-trap"): (0, "", ""),
    })
    routed = subprocess.run

    def run(args, **kwargs):
        if list(args[:3]) == ["git", "worktree", "add"]:
            pathlib.Path(path, ".tdd").mkdir(parents=True)
            pathlib.Path(path, ".tdd", "events.jsonl").write_bytes(b'{"event":"committed"}\n')
        return routed(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)

    code = issue_worktree.main(["63", "own-trap"])

    assert (code, capsys.readouterr().out, seeded.read_bytes(), sorted(tmpdir.rglob("*"))) == (
        0, path + "\n", b'{"event":"committed"}\n{"event":"seeded"}\n', [])


def test_main_restores_a_seeded_log_after_a_successful_cut_without_issue_worktree_opening_events_jsonl_itself(fake_processes,
        monkeypatch, capsys, tmp_path, issue_worktree):
    import builtins

    main_tree = str(tmp_path / "repo")
    path = f"{main_tree}/.tdd/wt/63"
    seeded = pathlib.Path(path, ".tdd", "events.jsonl")
    seeded.parent.mkdir(parents=True)
    seeded.write_bytes(b'{"event":"seeded"}\n')
    tmpdir = tmp_path / "tmp"
    tmpdir.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    monkeypatch.setattr(tempfile, "tempdir", None)
    registry = "worktree %s\nHEAD 1111111111111111111111111111111111111111\nbranch refs/heads/main\n\n" % main_tree
    routing_git(fake_processes, {
        ("git", "worktree", "list", "--porcelain"): (0, registry, ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/heads/tdd/63-own-trap"): (0, "", ""),
        ("git", "worktree", "add", "-q", path, "tdd/63-own-trap"): (0, "", ""),
    })
    routed = subprocess.run

    def run(args, **kwargs):
        if list(args[:3]) == ["git", "worktree", "add"]:
            pathlib.Path(path, ".tdd").mkdir(parents=True)
            pathlib.Path(path, ".tdd", "events.jsonl").write_bytes(b'{"event":"committed"}\n')
        return routed(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    opened = []

    def spy_open(file, *args, **kwargs):
        opened.append(str(file))
        return builtins.open(file, *args, **kwargs)

    monkeypatch.setattr(issue_worktree, "open", spy_open, raising=False)

    code = issue_worktree.main(["63", "own-trap"])

    assert (code, capsys.readouterr().out, seeded.read_bytes(), sorted(tmpdir.rglob("*"))) == (
        0, path + "\n", b'{"event":"committed"}\n{"event":"seeded"}\n', [])
    assert [p for p in opened if p.endswith("events.jsonl")] == []


def test_main_puts_a_seeded_log_back_when_it_refuses_for_the_origin_default_the_missing_default_or_the_failed_fetch(fake_processes,
        monkeypatch, capsys, tmp_path, issue_worktree):
    main_tree = str(tmp_path / "repo")
    path = f"{main_tree}/.tdd/wt/63"
    seeded = pathlib.Path(path, ".tdd", "events.jsonl")
    tmpdir = tmp_path / "tmp"
    tmpdir.mkdir()
    monkeypatch.setenv("TMPDIR", str(tmpdir))
    monkeypatch.setattr(tempfile, "tempdir", None)
    registry = "worktree %s\nHEAD 1111111111111111111111111111111111111111\nbranch refs/heads/main\n\n" % main_tree
    symref = ("git", "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    get_url = ("git", "remote", "get-url", "origin")
    ls_remote = ("git", "ls-remote", "--symref", "origin", "HEAD")
    fetch = ("git", "fetch", "-q", "origin", "trunk")
    base = {
        ("git", "ls-remote", "--heads", "origin", "refs/heads/tdd/63-*"): (0, "", ""),
        ("git", "worktree", "list", "--porcelain"): (0, registry, ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/heads/tdd/63-own-trap"): (1, "", ""),
        ("git", "show-ref", "--verify", "--quiet", "refs/remotes/origin/tdd/63-own-trap"): (1, "", ""),
    }
    refusals = (
        ("origin default", ls_remote,
         {symref: (1, "", ""), get_url: (0, "/srv/origin.git\n", ""), ls_remote: (128, "", "")},
         "issue-worktree: cannot determine origin's default branch"
         " (no refs/remotes/origin/HEAD, and the remote did not name one)\n"),
        ("no origin", ("git", "show-ref", "--verify", "--quiet", "refs/heads/master"),
         {symref: (1, "", ""), get_url: (2, "", ""),
          ("git", "show-ref", "--verify", "--quiet", "refs/heads/main"): (1, "", ""),
          ("git", "show-ref", "--verify", "--quiet", "refs/heads/master"): (1, "", "")},
         "issue-worktree: cannot determine the default branch (no origin/HEAD, no local main or master)\n"),
        ("fetch", fetch,
         {symref: (0, "origin/trunk\n", ""), get_url: (0, "/srv/origin.git\n", ""),
          fetch: (1, "", "fatal: couldn't find remote ref trunk\n")},
         "issue-worktree: git fetch origin trunk failed — refusing to cut tdd/63-own-trap from a stale origin/trunk\n"),
    )
    for label, refusing, answers, refusal in refusals:
        seeded.parent.mkdir(parents=True)
        seeded.write_bytes(b'{"event":"seeded"}\n{"event":"second"}\n')
        routing_git(fake_processes, {**base, **answers})
        routed = subprocess.run
        path_at_refusal = []

        def run(args, *, refusing=refusing, path_at_refusal=path_at_refusal, routed=routed, **kwargs):
            if tuple(args) == refusing:
                path_at_refusal.append(os.path.exists(path))
            return routed(args, **kwargs)

        monkeypatch.setattr(subprocess, "run", run)

        code = issue_worktree.main(["63", "own-trap"])

        out, err = capsys.readouterr()
        assert (label, code, out, err.endswith(refusal), path_at_refusal,
                seeded.read_bytes() if seeded.exists() else None, sorted(tmpdir.rglob("*"))) == (
            label, 2, "", True, [False], b'{"event":"seeded"}\n{"event":"second"}\n', [])
        seeded.unlink()
        seeded.parent.rmdir()
        pathlib.Path(path).rmdir()


def scratch_git(repo, *args):
    """Real git in <repo> under a fixed identity; its stdout, stripped."""
    done = subprocess.run(["git", "-C", str(repo), "-c", "user.name=veri", "-c", "user.email=veri@example.test", *args],
                          capture_output=True, text=True)
    return done.stdout.strip()
