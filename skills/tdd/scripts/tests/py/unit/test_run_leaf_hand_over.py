"""In-process cases for who owns a run worktree's files when veri/run_leaf.py launches a leaf from it."""
import importlib
import os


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
