"""Process cases for setting.sh, the shim over veri/setting.py."""
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo

SHIM = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "..", "setting.sh"))


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then setting.sh in its linked worktree")
def test_in_a_runs_worktree_setting_sh_prints_the_value_veri_toml_gives_at_the_recorded_branch_base_6840(tmp_path):
    def toml(prefix, step, extra=""):
        return {"veri.toml": "[commands]\nfast = '%s-fast'\n%s[time_limits]\nstep = %d\n" % (prefix, extra, step)}

    def lint(prefix):
        return "lint = '%s-lint'\n" % prefix

    main = new_repo(tmp_path / "main")
    base = commit_all(main, "the branch base", **toml("base", 1))
    commit_all(main, "the default branch moves on", **toml("later", 4, lint("later")))
    wt = main / ".tdd" / "wt" / "7"
    git(main, "worktree", "add", "-q", "-b", "tdd/7-x", str(wt), base)
    commit_all(wt, "the branch's own settings", **toml("branch", 2, lint("branch")))
    for name, text in toml("uncommitted", 3, lint("uncommitted")).items():
        (wt / name).write_text(text)
    (main / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    def setting(*args, cwd):
        done = subprocess.run([SHIM, *args], cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        return done.returncode, done.stdout, done.stderr

    seen = [setting("commands.fast", str(wt), cwd=tmp_path),
            setting("time_limits.step", cwd=wt),
            setting("commands.lint", str(wt), cwd=tmp_path)]

    assert seen == [(0, "base-fast\n", ""), (0, "1\n", ""), (3, "", "")]


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then setting.sh in its linked worktree")
def test_in_a_runs_worktree_a_dangling_veri_toml_symlink_at_the_branch_base_counts_as_absent_6840(tmp_path):
    main = new_repo(tmp_path / "main")
    (main / "veri.toml").symlink_to("config/veri.toml")
    base = commit_all(main, "a veri.toml link to no file")
    wt = main / ".tdd" / "wt" / "7"
    git(main, "worktree", "add", "-q", "-b", "tdd/7-x", str(wt), base)
    commit_all(wt, "the branch adds the link's target", **{"config__veri.toml": "[commands]\nfast = 'branch-fast'\n"})
    (main / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    done = subprocess.run([SHIM, "commands.fast", str(wt)], cwd=tmp_path, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL)

    assert (done.returncode, done.stdout, done.stderr) == (3, "", "")
