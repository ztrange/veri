"""git in a cloud-root run's worktree and main repository, under the environments the run hands its processes."""
import importlib
import json
import os
import subprocess
import sys

import pytest


@pytest.mark.process("git")
def test_git_works_for_the_conductor_and_a_leaf_in_a_cloud_root_run_and_no_safe_directory_is_set_outside_one_issue_5983(
        tmp_path, monkeypatch):
    run_conductor = importlib.import_module("veri.run_conductor")
    run_leaf = importlib.import_module("veri.run_leaf")
    main_tree = tmp_path / "repo"
    worktree = main_tree / ".tdd" / "wt" / "5983"
    home = tmp_path / "home"
    home.mkdir()
    for name in [name for name in os.environ if name.startswith("GIT_CONFIG_")]:
        monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)
    for argv in (["init", "-q", str(main_tree)],
                 ["-C", str(main_tree), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                  "commit", "-q", "--allow-empty", "-m", "base"],
                 ["-C", str(main_tree), "worktree", "add", "-q", "-b", "tdd/5983-cloud", str(worktree)]):
        subprocess.run(["git", *argv], check=True)
    (tmp_path / "SKILL.md").write_text("# skill\n")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    monkeypatch.setenv("HOME", str(home))
    stub = tmp_path / "bin" / "setpriv"
    stub.parent.mkdir()
    private, launched = tmp_path / "leaf.gitconfig", tmp_path / "leaf.env"
    stub.write_text(f"#!{sys.executable}\n"
                    "import json, os, shutil, sys\n"
                    f"shutil.copyfile(os.environ['GIT_CONFIG_GLOBAL'], {str(private)!r})\n"
                    f"with open({str(launched)!r}, 'w') as out:\n"
                    "    json.dump(dict(os.environ), out)\n"
                    "sys.exit(1)\n")
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{stub.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setattr(os, "chown", lambda *args, **kwargs: None)
    monkeypatch.setattr(run_conductor.github, "gh_issue_view", lambda *args: "")
    monkeypatch.setattr(importlib.import_module("run_mirror"), "state_labels", lambda *args: None)

    def git(env, directory, *args):
        return subprocess.run(["git", "-C", str(directory), *args], capture_output=True, text=True,
                              env={**env, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TEST_ASSUME_DIFFERENT_OWNER": "1"})

    def leaf_launched_from(conductor_env, look):
        with monkeypatch.context() as leaf:
            for name in set(os.environ) - set(conductor_env):
                leaf.delenv(name)
            for name, value in conductor_env.items():
                leaf.setenv(name, value)
            leaf.chdir(worktree)
            run_leaf.main([str(prompt)])
        env = json.loads(launched.read_text())
        launched.unlink()
        return look({**env, "GIT_CONFIG_GLOBAL": str(private)})

    def run_seen(euid, remote, look):
        seen = []

        def relay(text, issue, env, *args):
            seen.append((look(env), leaf_launched_from(env, look)))
            return 0

        monkeypatch.setattr(os, "geteuid", lambda: euid)
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
        monkeypatch.setattr(run_conductor, "launch_and_relay", relay)
        monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "launch_and_relay", relay)
        monkeypatch.chdir(main_tree)
        assert run_conductor.launch(str(tmp_path), "5983", None) == 0
        [answer] = seen
        return answer

    def git_exit_codes(env):
        return [git(env, directory, "status", "--porcelain").returncode for directory in (worktree, main_tree)]

    def trusted(env):
        return git(env, home, "config", "--get-all", "safe.directory").stdout

    cloud_root = run_seen(0, "true", git_exit_codes)
    not_root = run_seen(1000, "true", trusted)
    not_cloud = run_seen(0, "false", trusted)

    assert (cloud_root, not_root, not_cloud) == (([0, 0], [0, 0]), ("", ""), ("", ""))


@pytest.mark.process("git")
def test_the_launchers_worktree_check_recognises_a_handed_over_worktree_in_a_cloud_root_run_only_issue_5983(
        tmp_path, monkeypatch):
    conductor_common = importlib.import_module("veri.conductor_common")
    main_tree = tmp_path / "repo"
    monkeypatch.chdir(tmp_path)
    for argv in (["init", "-q", str(main_tree)],
                 ["-C", str(main_tree), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                  "commit", "-q", "--allow-empty", "-m", "base"],
                 ["-C", str(main_tree), "worktree", "add", "-q", "-b", "tdd/5983-cloud",
                  str(main_tree / ".tdd" / "wt" / "5983")]):
        subprocess.run(["git", *argv], check=True)
    for name in [name for name in os.environ if name.startswith("GIT_CONFIG_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
    monkeypatch.chdir(main_tree)

    def registered(euid, remote):
        monkeypatch.setattr(os, "geteuid", lambda: euid)
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
        return conductor_common.is_registered_worktree("5983")

    cloud_root = registered(0, "true")
    not_root = registered(1000, "true")
    not_cloud = registered(0, "false")

    assert (cloud_root, not_root, not_cloud) == (True, False, False)


@pytest.mark.process("git")
def test_the_cloud_root_run_case_passes_when_the_suite_inherits_a_safe_directory_entry_issue_6060(
        tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "safe.directory")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "/somewhere")

    test_git_works_for_the_conductor_and_a_leaf_in_a_cloud_root_run_and_no_safe_directory_is_set_outside_one_issue_5983(
        tmp_path, monkeypatch)
