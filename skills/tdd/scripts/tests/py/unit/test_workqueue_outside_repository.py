"""In-process cases for veri/workqueue.py: a call outside a repository (issue 898)."""
import importlib
import os

import pytest
from workqueue_support import (
    PS_STARTED,
    fake_git,
    no_ambient_tunables,  # noqa: F401
)


@pytest.fixture
def workqueue():
    return importlib.import_module("veri.workqueue")


def test_show_next_and_assign_with_an_empty_toplevel_exit_2_and_read_lock_and_write_nothing_under_the_filesystem_root_issue_898(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    root = tmp_path / "root"
    (root / ".tdd").mkdir(parents=True)
    planted = root / ".tdd" / "workqueue"
    planted.write_bytes(b"beta\t7\tqueued\t\n")
    touched = []

    def rooted(path):
        if isinstance(path, str) and path.startswith(os.sep + ".tdd"):
            touched.append(path)
            return str(root) + path
        return path

    real_open, real_mkdir, real_makedirs, real_rmdir, real_isfile = open, os.mkdir, os.makedirs, os.rmdir, os.path.isfile
    monkeypatch.setattr(workqueue, "open", lambda path, *a, **k: real_open(rooted(path), *a, **k), raising=False)
    monkeypatch.setattr(os, "mkdir", lambda path, *a, **k: real_mkdir(rooted(path), *a, **k))
    monkeypatch.setattr(os, "makedirs", lambda path, *a, **k: real_makedirs(rooted(path), *a, **k))
    monkeypatch.setattr(os, "rmdir", lambda path, *a, **k: real_rmdir(rooted(path), *a, **k))
    monkeypatch.setattr(os.path, "isfile", lambda path: real_isfile(rooted(path)))
    fake_git(fake_processes, "")
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text('[{"number": 7, "state": "OPEN", "body": ""}]')
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    outside = (2, "", "workqueue.sh: outside a repository\n")
    assert run(["show"]) == outside
    assert run(["next", "beta"]) == outside
    assert run(["assign", "beta", "8"]) == outside
    assert touched == []
    assert planted.read_bytes() == b"beta\t7\tqueued\t\n"
    assert sorted(p.name for p in (root / ".tdd").iterdir()) == ["workqueue"]


def test_the_outside_a_repository_part_of_the_assign_case_reads_and_writes_nothing_outside_tmp_path_whatever_exists_at_the_root_issue_898(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    root = tmp_path / "root"
    (root / ".tdd").mkdir(parents=True)
    planted = root / ".tdd" / "workqueue"
    planted.write_bytes(b"beta\t7\tqueued\t\n")
    touched = []

    def rooted(path):
        path = os.fspath(path)
        touched.append(path)
        return str(root) + path if path.startswith(os.sep + ".tdd") else path

    real_open, real_mkdir, real_makedirs, real_rmdir, real_remove, real_isfile = (
        open, os.mkdir, os.makedirs, os.rmdir, os.remove, os.path.isfile)
    monkeypatch.setattr(workqueue, "open", lambda path, *a, **k: real_open(rooted(path), *a, **k), raising=False)
    monkeypatch.setattr(os, "mkdir", lambda path, *a, **k: real_mkdir(rooted(path), *a, **k))
    monkeypatch.setattr(os, "makedirs", lambda path, *a, **k: real_makedirs(rooted(path), *a, **k))
    monkeypatch.setattr(os, "rmdir", lambda path, *a, **k: real_rmdir(rooted(path), *a, **k))
    monkeypatch.setattr(os, "remove", lambda path, *a, **k: real_remove(rooted(path), *a, **k))
    monkeypatch.setattr(os.path, "isfile", lambda path: real_isfile(rooted(path)))
    monkeypatch.setenv("VERI_WORKQUEUE_LOCK_WAIT", "0")

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / ".tdd").write_bytes(b"")
    fake_git(fake_processes, outside)
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text('[{"number": 7, "state": "OPEN", "body": ""}]')
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))
    code, out, err = run(["assign", "beta", "7"])
    assert (code, out, err.startswith("mkdir: %s/.tdd: " % outside)) == (1, "", True)
    code, out, err = run(["start", "beta", "7"])
    assert (code, out, err.startswith("mkdir: %s/.tdd: " % outside)) == (1, "", True)
    fake_git(fake_processes, "")
    assert run(["show"])[:2] == (2, "")
    assert run(["next", "beta"])[:2] == (2, "")
    assert [path for path in touched if not path.startswith(str(tmp_path) + "/")] == []
    assert planted.read_bytes() == b"beta\t7\tqueued\t\n"
    assert sorted(p.name for p in (root / ".tdd").iterdir()) == ["workqueue"]


def test_show_with_an_empty_toplevel_exits_2_with_empty_stdout_saying_it_is_outside_a_repository_issue_898(monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, "")
    code = workqueue.main(["show"])
    out, err = capsys.readouterr()
    assert (code, out, err) == (2, "", "workqueue.sh: outside a repository\n")


def test_next_with_an_empty_toplevel_exits_2_with_empty_stdout_saying_it_is_outside_a_repository_issue_898(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, "")
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text('[{"number": 7, "state": "OPEN", "body": ""}]')
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))
    code = workqueue.main(["next", "beta"])
    out, err = capsys.readouterr()
    assert (code, out, err) == (2, "", "workqueue.sh: outside a repository\n")


def test_assign_with_an_empty_toplevel_exits_2_with_empty_stdout_saying_it_is_outside_a_repository_issue_898(monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, "")
    code = workqueue.main(["assign", "beta", "8"])
    out, err = capsys.readouterr()
    assert (code, out, err) == (2, "", "workqueue.sh: outside a repository\n")


def test_start_done_and_park_with_an_empty_toplevel_exit_2_with_empty_stdout_saying_it_is_outside_a_repository_taking_no_lock_issue_898(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, "")
    monkeypatch.chdir(tmp_path)
    answers = []
    for argv in (["start", "beta", "7"], ["done", "beta", "7", "abc1234"], ["park", "beta", "7", "stuck"]):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        answers.append((argv[0], code, out, err))
    assert answers == [(command, 2, "", "workqueue.sh: outside a repository\n") for command in ("start", "done", "park")]
    assert list(tmp_path.rglob("workqueue.lock")) == []


def test_show_when_git_worktree_list_fails_with_no_output_exits_2_with_empty_stdout_saying_it_is_outside_a_repository_issue_898(monkeypatch, capsys, workqueue, fake_processes):
    def answer(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            return (128, "", "fatal: not a git repository (or any of the parent directories): .git\n")
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": answer, **PS_STARTED})
    code = workqueue.main(["show"])
    out, err = capsys.readouterr()
    assert (code, out, err) == (2, "", "workqueue.sh: outside a repository\n")
