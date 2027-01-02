"""What the run's-folder suites share: laying out a main tree with a linked worktree's git file."""


def lay_out(tmp_path, pointer, commondir="../..", admin="main/.git/worktrees/linked"):
    """A main tree with a `.git` directory and a linked tree whose `.git` file says `gitdir: <pointer>`."""
    (tmp_path / "main" / ".git").mkdir(parents=True)
    (tmp_path / admin).mkdir(parents=True)
    (tmp_path / admin / "commondir").write_text(commondir + "\n")
    (tmp_path / "linked" / "src" / "deep").mkdir(parents=True)
    (tmp_path / "linked" / ".git").write_text("gitdir: %s\n" % pointer)
