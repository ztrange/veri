"""Process cases for worktree-setup.sh, the shim over veri/worktree_setup.py."""
import os
import subprocess

import pytest

import worktree_setup
from repo_builder import commit_all, git, new_repo

SHIM = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "..", "worktree-setup.sh"))


def run_shim(cwd, *args):
    return subprocess.run([SHIM, *args], capture_output=True, text=True, cwd=str(cwd))


@pytest.mark.process("worktree-setup.sh runs the CLAUDE.md setup line in the worktree root")
def test_2231_setup_line_in_claude_md_runs_once_in_the_worktree_root_and_exits_0(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: setup: `echo ran >> setup-marker`\n")
    (tmp_path / "sub").mkdir()

    result = run_shim(tmp_path, "2231")

    assert (result.returncode, (tmp_path / "setup-marker").read_text()) == (0, "ran\n")


@pytest.mark.process("worktree-setup.sh finds no setup line and does nothing")
def test_2231_no_setup_line_runs_nothing_writes_nothing_and_exits_3(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: all tests: `echo ran >> all-marker`\n")

    result = run_shim(tmp_path, "2231")

    assert (result.returncode, sorted(p.name for p in tmp_path.iterdir())) == (3, ["CLAUDE.md"])


@pytest.mark.process("worktree-setup.sh finds no CLAUDE.md and does nothing")
def test_2231_no_claude_md_runs_nothing_writes_nothing_and_exits_3(tmp_path):
    result = run_shim(tmp_path, "2231")

    assert (result.returncode, sorted(p.name for p in tmp_path.iterdir())) == (3, [])


@pytest.mark.process("worktree-setup.sh refuses a call with no arguments")
def test_2231_no_arguments_prints_a_usage_line_on_stderr_and_exits_2(tmp_path):
    result = run_shim(tmp_path)

    assert (result.returncode, result.stderr.strip()) == (2, "usage: worktree-setup.sh <n>")


@pytest.mark.process("worktree-setup.sh called again in a worktree whose setup already succeeded")
def test_2231_second_call_after_a_successful_setup_runs_nothing_and_exits_3(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: setup: `echo ran >> setup-marker`\n")
    run_shim(tmp_path, "2231")

    result = run_shim(tmp_path, "2231")

    assert (result.returncode, (tmp_path / "setup-marker").read_text()) == (3, "ran\n")


@pytest.mark.process("worktree-setup.sh called again in a worktree whose setup failed")
def test_2231_second_call_after_a_failed_setup_runs_the_command_again_and_exits_1(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: setup: `echo ran >> setup-marker; exit 7`\n")
    first = run_shim(tmp_path, "2231")

    second = run_shim(tmp_path, "2231")

    assert (
        first.returncode,
        "exit 7" in first.stderr and "echo ran >> setup-marker; exit 7" in first.stderr,
        second.returncode,
        (tmp_path / "setup-marker").read_text(),
    ) == (1, True, 1, "ran\nran\n")


@pytest.mark.process("worktree-setup.sh called after the CLAUDE.md setup line was edited")
def test_5935_edited_setup_line_runs_the_new_command_once_then_exits_3(tmp_path):
    claude = tmp_path / "CLAUDE.md"
    claude.write_text("# notes\n\nveri: setup: `echo old >> setup-marker`\n")
    run_shim(tmp_path, "5935")
    claude.write_text("# notes\n\nveri: setup: `echo new >> setup-marker`\n")

    second = run_shim(tmp_path, "5935")
    third = run_shim(tmp_path, "5935")

    assert (
        second.returncode,
        third.returncode,
        (tmp_path / "setup-marker").read_text(),
    ) == (0, 3, "old\nnew\n")


@pytest.mark.process("worktree-setup.sh called with a marker left empty by an older setup")
def test_5935_empty_legacy_marker_runs_the_current_setup_line_once_then_exits_3(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: setup: `echo ran >> setup-marker`\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-5935-setup-done").write_text("")

    second = run_shim(tmp_path, "5935")
    third = run_shim(tmp_path, "5935")

    assert (
        second.returncode,
        third.returncode,
        (tmp_path / "setup-marker").read_text(),
    ) == (0, 3, "ran\n")


@pytest.mark.process("worktree-setup.sh called after the setup line was edited to a failing command")
def test_5935_edited_setup_line_that_fails_exits_1_and_runs_again_on_the_next_call(tmp_path):
    claude = tmp_path / "CLAUDE.md"
    claude.write_text("# notes\n\nveri: setup: `echo old >> setup-marker`\n")
    run_shim(tmp_path, "5935")
    claude.write_text("# notes\n\nveri: setup: `echo bad >> setup-marker; exit 5`\n")

    second = run_shim(tmp_path, "5935")
    third = run_shim(tmp_path, "5935")

    assert (
        second.returncode,
        "setup failed: echo bad >> setup-marker; exit 5 exit 5" in second.stderr,
        third.returncode,
        (tmp_path / "setup-marker").read_text(),
    ) == (1, True, 1, "old\nbad\nbad\n")


@pytest.mark.process("worktree-setup.sh's setup command creates directories and files in a cloud-root run worktree")
def test_setup_hands_everything_the_command_created_to_uid_and_gid_1000_in_a_cloud_root_run_issue_6124(
        tmp_path, monkeypatch, run_cli):
    new_repo(tmp_path)
    (tmp_path / "CLAUDE.md").write_text(
        "# notes\n\nveri: setup: `mkdir -p node_modules/.cache && touch node_modules/top node_modules/.cache/nested`\n")
    owners = {}

    def record_owner(path, uid, gid, **kwargs):
        owners[os.path.abspath(path)] = (uid, gid)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)

    code, _, _ = run_cli(worktree_setup, ["6124"], env={"CLAUDE_CODE_REMOTE": "true"}, cwd=tmp_path)

    created = ["node_modules", "node_modules/top", "node_modules/.cache", "node_modules/.cache/nested"]
    assert (code, {name: owners.get(str(tmp_path / name)) for name in created}) == (
        0, {name: (1000, 1000) for name in created})


@pytest.mark.process("worktree-setup.sh's setup command creates a directory and a file outside a cloud-root run")
@pytest.mark.parametrize("euid, remote", [(1000, "true"), (0, None)], ids=["not-root-remote", "root-not-remote"])
def test_setup_changes_no_ownership_outside_a_cloud_root_run_issue_6124(
        tmp_path, monkeypatch, run_cli, euid, remote):
    new_repo(tmp_path)
    (tmp_path / "CLAUDE.md").write_text(
        "# notes\n\nveri: setup: `mkdir node_modules && touch node_modules/top`\n")
    changed = []
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda path, uid, gid, **kwargs: changed.append(path))
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)

    code, _, _ = run_cli(worktree_setup, ["6124"], env={"CLAUDE_CODE_REMOTE": remote} if remote else {}, cwd=tmp_path)

    assert (code, (tmp_path / "node_modules" / "top").exists(), changed) == (0, True, [])


@pytest.mark.process("worktree-setup.sh runs the veri.toml setup command in the worktree root")
def test_6840_veri_toml_setup_command_runs_without_a_claude_md_and_ahead_of_its_line(tmp_path):
    toml = "[commands]\nsetup = 'echo toml >> setup-marker'\n"
    trees = {"toml_alone": {"veri.toml": toml},
             "toml_and_line": {"veri.toml": toml, "CLAUDE.md": "veri: setup: `echo stale >> setup-marker`\n"}}
    seen = {}
    for name, files in trees.items():
        tree = tmp_path / name
        tree.mkdir()
        for path, text in files.items():
            (tree / path).write_text(text)
        result = run_shim(tree, "6840")
        marker = tree / "setup-marker"
        seen[name] = (result.returncode, marker.read_text() if marker.exists() else None)

    assert seen == {"toml_alone": (0, "toml\n"), "toml_and_line": (0, "toml\n")}


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then worktree-setup.sh in its linked worktrees")
def test_in_a_runs_worktree_the_setup_command_is_the_one_the_two_files_give_at_the_recorded_branch_base_6840(tmp_path):
    def files(prefix):
        return {"veri.toml": "[commands]\nsetup = 'echo %s-toml >> setup-marker'\n" % prefix,
                "CLAUDE.md": "veri: setup: `echo %s-claude >> setup-marker`\n" % prefix}

    main = new_repo(tmp_path / "main")
    neither = commit_all(main, "no setup command", **{"CLAUDE.md": "# notes\n"})
    line_only = commit_all(main, "a setup line", **{"CLAUDE.md": files("base")["CLAUDE.md"]})
    both = commit_all(main, "both setup commands", **files("base"))
    seen = {}
    for number, base in (("7", both), ("8", line_only), ("9", neither)):
        wt = main / ".tdd" / "wt" / number
        git(main, "worktree", "add", "-q", "-b", "tdd/%s-x" % number, str(wt), base)
        commit_all(wt, "the branch's own setup commands", **files("branch"))
        for name, text in files("uncommitted").items():
            (wt / name).write_text(text)
        (main / ".tdd" / ("issue-%s-branch-base" % number)).write_text(base + "\n")
        result = run_shim(wt, number)
        marker = wt / "setup-marker"
        seen[number] = (result.returncode, marker.read_text() if marker.exists() else None)

    assert seen == {"7": (0, "base-toml\n"), "8": (0, "base-claude\n"), "9": (3, None)}
