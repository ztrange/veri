"""Cases for the owner and mode of the files rebase_onto_default.py rewrites, with a real process."""
import importlib
import os
import pathlib
import subprocess

import pytest

from rebase_onto_default_process_support import _4922_table


@pytest.fixture
def rebase_onto_default():
    return importlib.import_module("veri.rebase_onto_default")


@pytest.mark.process("git: a real rebase in a worktree or main working tree, the owner and mode of every entry read before and after")
@pytest.mark.parametrize("euid, remote, linked", [
    pytest.param(1000, "true", True, id="not-uid-0-with-remote-true"),
    pytest.param(0, None, True, id="uid-0-without-remote"),
    pytest.param(0, "true", False, id="cloud-root-main-working-tree"),
])
def test_main_changes_no_owner_or_mode_beyond_what_git_rewrites_outside_a_cloud_root_worktree_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, euid, remote, linked):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    def entries(root):
        found = {path: path.lstat() for path in [root, *root.rglob("*")]}
        return {path: (at.st_ino, (at.st_uid, at.st_gid, at.st_mode)) for path, at in found.items()}

    umask = os.umask(0o022)
    try:
        origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
        commit(seed, "file.txt", "base\n", "initial")
        git(seed, "push", "-q", str(origin), "main")
        subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
        git(clone, "config", "maintenance.auto", "false")
        checkout = clone / ".tdd" / "wt" / "1" if linked else clone
        if linked:
            git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
        else:
            git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
        commit(checkout, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
        commit(seed, "file.txt", "another run's edit\n", "feat: another run merged (#2)")
        git(seed, "push", "-q", str(origin), "main")
        before = entries(clone)

        chowned = []
        monkeypatch.setattr(os, "geteuid", lambda: euid)
        monkeypatch.setattr(os, "chown", lambda path, *args, **kwargs: chowned.append(path))
        if remote:
            monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
        else:
            monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)

        code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)
    finally:
        os.umask(umask)

    assert (code, err) == (0, "")
    assert (checkout / "file.txt").read_text() == "another run's edit\n"
    after = entries(clone)
    kept = [path for path in before.keys() & after.keys() if before[path][0] == after[path][0]]
    assert {path: (before[path][1], after[path][1]) for path in kept if before[path][1] != after[path][1]} == {}
    written = after.keys() - set(kept)
    assert [path for path in written if after[path][1][2] & 0o020 and not path.is_symlink()] == []
    assert chowned == []


@pytest.mark.process("git: a real run worktree rebased, aborted on a conflict, or left without its appends, the owner handed over read at each chown")
@pytest.mark.parametrize("ending, want_code", [
    pytest.param("rebased", 0, id="rebased"),
    pytest.param("conflict", 1, id="aborted-on-a-conflict"),
    pytest.param("appends-lost", 2, id="appends-not-reapplied"),
])
def test_main_hands_every_tracked_file_it_rewrote_in_a_cloud_root_run_worktree_to_uid_and_gid_1000_however_it_ends_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, ending, want_code):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message):
        for name, body in files.items():
            (repo / name).parent.mkdir(exist_ok=True)
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, {"file.txt": "base\n", ".tdd/issue-1.md": "- [ ] step one\n- [ ] step two\n"}, "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    checkout = clone / ".tdd" / "wt" / "1"
    git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
    commit(checkout, {"file.txt": "the run's edit\n"} if ending == "conflict" else {"work.txt": "the run's work\n"},
           "feat: a step's green commit (#1)")
    upstream = {"file.txt": "another run's edit\n"}
    if ending == "appends-lost":
        upstream[".tdd/issue-1.md"] = "- [ ] step one\n- [ ] step two, reworded\n"
    commit(seed, upstream, "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    ledger = checkout / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "- [ ] step three\n")

    def tracked():
        return [checkout / name for name in git(checkout, "ls-files").splitlines()]

    def written(path):
        found = os.lstat(path)
        return found.st_ino, found.st_mtime_ns, pathlib.Path(path).read_bytes()

    long_ago = 10**18
    for path in tracked():
        os.utime(path, ns=(long_ago, long_ago))
    handed = {}

    def chown(path, uid, gid, **kwargs):
        if (uid, gid) == (1000, 1000) and os.path.isfile(path):
            handed[os.path.realpath(path)] = written(path)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)

    assert code == want_code, err
    rewritten = [path for path in tracked() if path.lstat().st_mtime_ns != long_ago]
    assert {checkout / "file.txt", ledger} <= set(rewritten)
    assert [str(path.relative_to(checkout)) for path in rewritten
            if handed.get(os.path.realpath(path)) != written(path)] == []


@pytest.mark.process("git: a real run worktree rebased, then the renumbering commit refused by a hook, the owner handed over read at each chown")
def test_main_hands_every_tracked_file_it_rewrote_in_a_cloud_root_run_worktree_to_uid_and_gid_1000_when_the_rebase_raises_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message):
        for name, body in files.items():
            (repo / name).parent.mkdir(exist_ok=True)
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    def requirements(a_rows, b_rows):
        return _4922_table("a.md", a_rows) + _4922_table("b.md", b_rows)

    a_rows, b_rows = [("PL1", "a one"), ("PL2", "a two")], [("PL3", "b one"), ("PL4", "b two")]
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, {"file.txt": "base\n", "REQUIREMENTS.md": requirements(a_rows, b_rows),
                  ".tdd/issue-1.md": "- [ ] step one\n"}, "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    checkout = clone / ".tdd" / "wt" / "1"
    git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
    commit(checkout, {"REQUIREMENTS.md": requirements(a_rows, b_rows + [("PL5", "the branch's row")])},
           "docs: the run's row (#1)")
    commit(seed, {"file.txt": "another run's edit\n",
                  "REQUIREMENTS.md": requirements(a_rows + [("PL5", "main's row")], b_rows)},
           "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    hook = clone / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    ledger = checkout / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "- [ ] step two\n")

    def tracked():
        return [checkout / name for name in git(checkout, "ls-files").splitlines()]

    def written(path):
        found = os.lstat(path)
        return found.st_ino, found.st_mtime_ns, pathlib.Path(path).read_bytes()

    long_ago = 10**18
    for path in tracked():
        os.utime(path, ns=(long_ago, long_ago))
    handed = {}

    def chown(path, uid, gid, **kwargs):
        if (uid, gid) == (1000, 1000) and os.path.isfile(path):
            handed[os.path.realpath(path)] = written(path)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)

    assert (code, "rebase-onto-default.sh: CalledProcessError: " in err) == (2, True), err
    rewritten = [path for path in tracked() if path.lstat().st_mtime_ns != long_ago]
    assert {checkout / "file.txt", checkout / "REQUIREMENTS.md", ledger} <= set(rewritten)
    assert [str(path.relative_to(checkout)) for path in rewritten
            if handed.get(os.path.realpath(path)) != written(path)] == []


@pytest.mark.process("git: a real run worktree already holding origin/main, its set-aside appends re-applied, the owner handed over read at each chown")
def test_main_hands_each_tdd_file_whose_set_aside_appends_it_reapplied_to_uid_and_gid_1000_when_up_to_date_with_3_in_a_cloud_root_run_worktree_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "main")
    (clone / ".tdd").mkdir()
    for name in ("issue-1.md", "issue-1-notes.md"):
        (clone / ".tdd" / name).write_text("- [x] step one\n")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "plan: scope #1 (#1)")
    git(clone, "push", "-q", "origin", "main")
    checkout = clone / ".tdd" / "wt" / "1"
    git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
    appended = [checkout / ".tdd" / "issue-1.md", checkout / ".tdd" / "issue-1-notes.md"]
    for path in appended:
        path.write_text(path.read_text() + "- [ ] step two\n")
    saved = pathlib.Path(git(checkout, "rev-parse", "--git-path", "set-aside-tdd-appends.diff"))
    saved.write_text(git(checkout, "diff") + "\n")
    git(checkout, "checkout", "--", ".tdd")

    def written(path):
        found = os.lstat(path)
        return found.st_ino, found.st_mtime_ns, pathlib.Path(path).read_bytes()

    long_ago = 10**18
    for path in appended:
        os.utime(path, ns=(long_ago, long_ago))
    handed = {}

    def chown(path, uid, gid, **kwargs):
        if (uid, gid) == (1000, 1000) and os.path.isfile(path):
            handed[os.path.realpath(path)] = written(path)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)

    assert code == 3, err
    assert [path.read_text() for path in appended] == ["- [x] step one\n- [ ] step two\n"] * 2
    assert [path.name for path in appended if path.lstat().st_mtime_ns == long_ago] == []
    assert [path.name for path in appended if handed.get(os.path.realpath(path)) != written(path)] == []
