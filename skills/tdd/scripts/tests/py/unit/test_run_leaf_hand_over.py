"""In-process cases for who owns a run worktree's files when veri/run_leaf.py launches a leaf from it."""
import importlib
import os
import pathlib


def test_6504_a_launch_from_a_run_worktree_outside_a_cloud_root_run_changes_no_files_owner(
        monkeypatch, tmp_path, run_cli, fake_processes):
    run_leaf = importlib.import_module("veri.run_leaf")
    main_tree = tmp_path / "main"
    worktree = main_tree / ".tdd" / "wt" / "12"
    (main_tree / ".git" / "worktrees" / "12").mkdir(parents=True)
    (worktree / "src").mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {main_tree}/.git/worktrees/12\n")
    (worktree / "src" / "app.py").write_text("x = 1\n")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude")):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.chdir(worktree)
    changed = []
    for name in ("chown", "lchown", "fchown"):
        monkeypatch.setattr(os, name, lambda target, *_, **__: changed.append(target))
    launched = fake_processes.answers({"claude": FileNotFoundError(2, "No such file or directory")})

    for euid, remote in ((1000, "true"), (0, None)):
        monkeypatch.setattr(os, "geteuid", lambda euid=euid: euid)
        if remote is None:
            monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
        else:
            monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
        run_cli(run_leaf, [str(prompt)])

    assert ([argv[0] for argv, _ in launched.seen], changed) == (["/stub/claude"] * 2, [])


def test_6504_a_launch_from_the_main_working_tree_in_a_cloud_root_run_changes_no_files_owner(
        monkeypatch, tmp_path, run_cli, fake_processes):
    run_leaf = importlib.import_module("veri.run_leaf")
    main_tree = tmp_path / "main"
    (main_tree / ".git").mkdir(parents=True)
    (main_tree / "src").mkdir()
    (main_tree / "src" / "app.py").write_text("x = 1\n")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true")):
        monkeypatch.setenv(name, value)
    for name in ("VERI_ISSUE", "NODE_EXTRA_CA_CERTS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(main_tree)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    changed = []
    for name in ("chown", "lchown", "fchown"):
        monkeypatch.setattr(os, name, lambda target, *_, **__: changed.append(target))
    launched = fake_processes.answers({"setpriv": FileNotFoundError(2, "No such file or directory")})

    run_cli(run_leaf, [str(prompt)])

    in_tree = [target for target in changed
               if isinstance(target, int) or pathlib.Path(os.path.abspath(target)).is_relative_to(main_tree)]
    assert ([argv[0] for argv, _ in launched.seen], in_tree) == (["setpriv"], [])


def test_6504_a_launch_from_outside_a_git_tree_in_a_cloud_root_run_changes_no_files_owner(
        monkeypatch, tmp_path, run_cli, fake_processes):
    run_leaf = importlib.import_module("veri.run_leaf")
    outside = tmp_path / "outside"
    (outside / "src").mkdir(parents=True)
    (outside / "src" / "app.py").write_text("x = 1\n")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true")):
        monkeypatch.setenv(name, value)
    for name in ("VERI_ISSUE", "NODE_EXTRA_CA_CERTS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(outside)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    changed = []
    for name in ("chown", "lchown", "fchown"):
        monkeypatch.setattr(os, name, lambda target, *_, **__: changed.append(target))
    launched = fake_processes.answers({"setpriv": FileNotFoundError(2, "No such file or directory")})

    run_cli(run_leaf, [str(prompt)])

    in_directory = [target for target in changed
                    if isinstance(target, int) or pathlib.Path(os.path.abspath(target)).is_relative_to(outside)]
    assert (run_leaf.top_level(str(outside)), [argv[0] for argv, _ in launched.seen], in_directory) == (
        None, ["setpriv"], [])


def test_6504_a_launch_from_a_run_worktree_in_a_cloud_root_run_first_hands_every_entry_of_it_to_uid_1000(
        monkeypatch, tmp_path, run_cli, fake_processes):
    run_leaf = importlib.import_module("veri.run_leaf")
    main_tree = tmp_path / "main"
    worktree = main_tree / ".tdd" / "wt" / "12"
    (main_tree / ".git" / "worktrees" / "12").mkdir(parents=True)
    (worktree / "src").mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {main_tree}/.git/worktrees/12\n")
    (worktree / "README.md").write_text("read me\n")
    (worktree / "src" / "app.py").write_text("x = 1\n")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true")):
        monkeypatch.setenv(name, value)
    for name in ("VERI_ISSUE", "NODE_EXTRA_CA_CERTS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(worktree)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    handed = set()

    def record(target, uid, gid, **_):
        if uid == 1000:
            handed.add(os.path.abspath(target))

    for name in ("chown", "lchown"):
        monkeypatch.setattr(os, name, record)
    handed_at_launch = []

    def launch(line, **_):
        handed_at_launch.append(set(handed))
        raise FileNotFoundError(2, "No such file or directory")

    fake_processes.answers({"setpriv": launch})

    run_cli(run_leaf, [str(prompt)])

    entries = {str(path) for path in (worktree, worktree / ".git", worktree / "README.md", worktree / "src",
                                      worktree / "src" / "app.py")}
    assert [sorted(entries - at_launch) for at_launch in handed_at_launch] == [[]]


def test_6504_a_file_that_disappears_while_its_owner_is_changed_does_not_stop_the_launch(
        monkeypatch, tmp_path, run_cli, fake_processes):
    run_leaf = importlib.import_module("veri.run_leaf")
    main_tree = tmp_path / "main"
    worktree = main_tree / ".tdd" / "wt" / "12"
    (main_tree / ".git" / "worktrees" / "12").mkdir(parents=True)
    (worktree / "src").mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {main_tree}/.git/worktrees/12\n")
    (worktree / "one.md").write_text("one\n")
    (worktree / "two.md").write_text("two\n")
    (worktree / "src" / "app.py").write_text("x = 1\n")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true")):
        monkeypatch.setenv(name, value)
    for name in ("VERI_ISSUE", "NODE_EXTRA_CA_CERTS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(worktree)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    handed, vanished = set(), []

    def record(target, uid, gid, **_):
        path = pathlib.Path(os.path.abspath(target))
        if not vanished and path.parent == worktree and path.suffix == ".md":
            path.unlink()
            vanished.append(str(path))
            raise FileNotFoundError(2, "No such file or directory", str(path))
        if uid == 1000:
            handed.add(str(path))

    for name in ("chown", "lchown"):
        monkeypatch.setattr(os, name, record)
    handed_at_launch = []

    def launch(line, **_):
        handed_at_launch.append(set(handed))
        raise FileNotFoundError(2, "No such file or directory")

    fake_processes.answers({"setpriv": launch})

    run_cli(run_leaf, [str(prompt)])

    entries = {str(path) for path in (worktree, worktree / ".git", worktree / "one.md", worktree / "two.md",
                                      worktree / "src", worktree / "src" / "app.py")}
    assert (len(vanished), [sorted(entries - at_launch - set(vanished)) for at_launch in handed_at_launch]) == (
        1, [[]])


def test_6504_a_launch_from_a_subdirectory_of_a_run_worktree_hands_every_entry_of_the_whole_worktree_to_uid_1000(
        monkeypatch, tmp_path, run_cli, fake_processes):
    run_leaf = importlib.import_module("veri.run_leaf")
    main_tree = tmp_path / "main"
    worktree = main_tree / ".tdd" / "wt" / "12"
    (main_tree / ".git" / "worktrees" / "12").mkdir(parents=True)
    (worktree / "src").mkdir(parents=True)
    (worktree / "docs").mkdir()
    (worktree / ".git").write_text(f"gitdir: {main_tree}/.git/worktrees/12\n")
    (worktree / "README.md").write_text("read me\n")
    (worktree / "docs" / "guide.md").write_text("guide\n")
    (worktree / "src" / "app.py").write_text("x = 1\n")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude"),
                        ("CLAUDE_CODE_REMOTE", "true")):
        monkeypatch.setenv(name, value)
    for name in ("VERI_ISSUE", "NODE_EXTRA_CA_CERTS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(worktree / "src")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    handed = set()

    def record(target, uid, gid, **_):
        if uid == 1000:
            handed.add(os.path.abspath(target))

    for name in ("chown", "lchown"):
        monkeypatch.setattr(os, name, record)
    handed_at_launch = []

    def launch(line, **_):
        handed_at_launch.append(set(handed))
        raise FileNotFoundError(2, "No such file or directory")

    fake_processes.answers({"setpriv": launch})

    run_cli(run_leaf, [str(prompt)])

    entries = {str(path) for path in (worktree, worktree / ".git", worktree / "README.md", worktree / "docs",
                                      worktree / "docs" / "guide.md", worktree / "src",
                                      worktree / "src" / "app.py")}
    assert [sorted(entries - at_launch) for at_launch in handed_at_launch] == [[]]
