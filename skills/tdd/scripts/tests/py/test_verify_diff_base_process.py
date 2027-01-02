"""Cases for veri/verify.py that start a real process: the base verify.sh diff compares against, and one it cannot read."""
import importlib
import subprocess

import pytest

from repo_builder import new_repo
from verify_process_support import (
    SPEC,
    no_ambient_leaf_args,  # noqa: F401
)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, with origin/main rewritten"
                     " past the branch base, and a stub claude that records any start")
@pytest.mark.parametrize("deletes", [True, False], ids=["gate-reads-cases-at-branch-base", "prompt-diffs-from-branch-base"])
def test_4376_verify_sh_diff_takes_its_branch_base_from_the_branch_base_flag_not_origin_main_for_both_its_gate_and_its_prompt(
        deletes, run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_refuses_start():\n    pass\n")
    step_base = commit("an earlier step adds test_refuses_start")
    for ref in ("refs/remotes/origin/main", "refs/remotes/origin/HEAD"):
        subprocess.run(["git", "-C", str(repo), "update-ref", ref, step_base], check=True)
    if deletes:
        (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    else:
        (repo / "tests" / "test_other.py").write_text("def test_other():\n    pass\n")
    commit("this step")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, err = run_cli(
        verify, ["--step", "no test fakes X any longer ⟦diff-checked⟧", "--fast-cmd", "make unit",
                 "--branch-base", branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    if deletes:
        assert (code, out.strip(), started.exists()) == (
            1, "step deleted test cases an earlier step added: tests/test_start.py::test_refuses_start", False), err
    else:
        prompt = " ".join((repo / ".tdd" / "verify-diff.prompt").read_text().split())
        assert (code, started.exists(), f"git diff {branch_base}..HEAD" in prompt,
                f"git diff {step_base}..HEAD" in prompt, f"branched at `{branch_base}`" in prompt) == (
            0, True, True, True, True), err


@pytest.mark.process("a real git scratch repository whose working tree and git stash create snapshot the diff check reads, and a stub claude that records any start")
def test_3120_verify_sh_diff_with_supersede_base_exits_1_naming_a_case_the_uncommitted_edits_delete_though_head_still_holds_it(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    test_file = repo / "tests" / "test_start.py"
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    test_file.write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    keeps_and_old = "def test_keeps():\n    pass\n\n\ndef test_old_3120():\n    assert 3 == 3\n"
    test_file.write_text(keeps_and_old)
    step_base = commit("an earlier step adds test_old_3120")
    test_file.write_text(keeps_and_old.replace("pass", "assert True", 1))
    snapshot = subprocess.run(["git", "-C", str(repo), "stash", "create"], check=True,
                              capture_output=True).stdout.decode().strip()
    assert snapshot
    test_file.write_text("def test_keeps():\n    assert True\n")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit",
                 "--supersede-base", snapshot, "--branch-base", branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: tests/test_start.py::test_old_3120", False)


@pytest.mark.process("a real git scratch repository whose working tree and git stash create snapshot the diff check reads, and a stub claude that records any start")
def test_3120_verify_sh_diff_without_supersede_base_still_compares_against_head_so_an_uncommitted_deletion_is_not_reported(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    test_file = repo / "tests" / "test_start.py"
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    test_file.write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    keeps_and_old = "def test_keeps():\n    pass\n\n\ndef test_old_3120():\n    assert 3 == 3\n"
    test_file.write_text(keeps_and_old)
    step_base = commit("an earlier step adds test_old_3120")
    test_file.write_text(keeps_and_old.replace("pass", "assert True", 1))
    snapshot = subprocess.run(["git", "-C", str(repo), "stash", "create"], check=True,
                              capture_output=True).stdout.decode().strip()
    assert snapshot
    test_file.write_text("def test_keeps():\n    assert True\n")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, "deleted test cases" in out, started.exists()) == (0, False, True), out


@pytest.mark.process("a real git scratch repository whose working tree and git stash create snapshot the diff check reads, and a stub claude that records any start")
def test_3120_verify_sh_diff_with_supersede_base_does_not_report_a_case_the_uncommitted_edits_only_rename(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    test_file = repo / "tests" / "test_start.py"
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    test_file.write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    keeps_and_old = "def test_keeps():\n    pass\n\n\ndef test_old_3120():\n    assert 3 == 3\n"
    test_file.write_text(keeps_and_old)
    step_base = commit("an earlier step adds test_old_3120")
    test_file.write_text(keeps_and_old.replace("pass", "assert True", 1))
    snapshot = subprocess.run(["git", "-C", str(repo), "stash", "create"], check=True,
                              capture_output=True).stdout.decode().strip()
    assert snapshot
    test_file.write_text("def test_keeps():\n    assert True\n\n\ndef test_renamed_3120():\n    assert 3 == 3\n")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit",
                 "--supersede-base", snapshot, "--branch-base", branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, "deleted test cases" in out, started.exists()) == (0, False, True), out


@pytest.mark.process("a real git scratch repository whose working tree and git stash create snapshot the diff check reads, and a stub claude that records any start")
def test_3120_verify_sh_diff_with_supersede_base_tells_the_step_to_split_when_the_uncommitted_edits_rename_and_change_a_case(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    test_file = repo / "tests" / "test_start.py"
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    test_file.write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    keeps_and_old = "def test_keeps():\n    pass\n\n\ndef test_old_3120():\n    assert 3 == 3\n"
    test_file.write_text(keeps_and_old)
    step_base = commit("an earlier step adds test_old_3120")
    test_file.write_text(keeps_and_old.replace("pass", "assert True", 1))
    snapshot = subprocess.run(["git", "-C", str(repo), "stash", "create"], check=True,
                              capture_output=True).stdout.decode().strip()
    assert snapshot
    test_file.write_text("def test_keeps():\n    assert True\n\n\ndef test_renamed_3120():\n    assert 4 == 4\n")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit",
                 "--supersede-base", snapshot, "--branch-base", branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step renamed and changed test cases, so the step must be split: tests/test_start.py::test_old_3120 -> test_renamed_3120", False)


@pytest.mark.process("a real git scratch repository whose frozen-edit snapshot commit the diff check reads instead of HEAD, and a stub claude that records any start")
def test_4730_verify_sh_diff_with_frozen_edit_judges_the_snapshot_tip_so_a_case_it_deletes_is_named_though_head_still_holds_it(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    test_file = repo / "tests" / "test_start.py"
    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    test_file.write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    keeps_and_old = "def test_keeps():\n    pass\n\n\ndef test_old_4730():\n    assert 3 == 3\n"
    test_file.write_text(keeps_and_old)
    step_base = commit("an earlier step adds test_old_4730")
    test_file.write_text("def test_keeps():\n    assert True\n")
    snapshot = commit("the frozen edit's snapshot drops test_old_4730")
    subprocess.run(["git", "-C", str(repo), "reset", "-q", "--hard", step_base], check=True)
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit",
                 "--frozen-edit", snapshot, "--branch-base", branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: tests/test_start.py::test_old_4730", False)


@pytest.mark.process("a real git scratch repository with one test file's blob removed from its object store, and a stub"
                     " claude that records any start")
def test_6399_verify_sh_diff_exits_2_without_launching_the_leaf_when_one_test_file_of_a_readable_commit_cannot_be_read(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def git(*argv):
        return subprocess.run(["git", "-C", str(repo), *argv], check=True, capture_output=True).stdout.decode().strip()

    def commit(message):
        git("add", "-A")
        git("commit", "-q", "-m", message)
        return git("rev-parse", "HEAD")

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    assert True\n")
    step_base = commit("an earlier step")
    (repo / "tests" / "test_new.py").write_text("def test_new():\n    pass\n")
    commit("this step")
    blob = git("rev-parse", branch_base + ":tests/test_start.py")
    (repo / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, _, err = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base",
                 branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    line = "verify: cannot read the test files at %s, %s or HEAD" % (branch_base, step_base)
    assert (code, line in err.splitlines(), started.exists()) == (2, True, False), err


@pytest.mark.process("a real git scratch repository asked for a step base commit it does not hold, and a stub claude"
                     " that records any start")
def test_6399_verify_sh_diff_exits_2_without_launching_the_leaf_when_the_step_base_commit_cannot_be_read(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def git(*argv):
        return subprocess.run(["git", "-C", str(repo), *argv], check=True, capture_output=True).stdout.decode().strip()

    def commit(message):
        git("add", "-A")
        git("commit", "-q", "-m", message)
        return git("rev-parse", "HEAD")

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    (repo / "tests" / "test_new.py").write_text("def test_new():\n    pass\n")
    commit("this step")
    step_base = "deadbeef" * 5
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, _, err = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base",
                 branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    line = "verify: cannot read the test files at %s, %s or HEAD" % (branch_base, step_base)
    assert (code, line in err.splitlines(), started.exists()) == (2, True, False), err


@pytest.mark.process("a real git scratch repository holding a test file whose path has a space and a non-ASCII"
                     " character, and a stub claude that records any start")
def test_6399_verify_sh_diff_exits_1_naming_a_case_deleted_from_a_test_file_whose_path_has_a_space_and_a_non_ascii_character(
        run_cli, tmp_path):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test"), ("core.quotePath", "true")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    suite = repo / "tests" / "test_caf\u00e9 start.py"
    suite.write_text("def test_keeps():\n    pass\n")
    branch_base = commit("branch base")
    suite.write_text("def test_keeps():\n    pass\n\n\ndef test_refuses_start():\n    pass\n")
    step_base = commit("an earlier step adds test_refuses_start")
    suite.write_text("def test_keeps():\n    pass\n")
    commit("this step deletes test_refuses_start")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, err = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base",
                 branch_base, "diff", str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: tests/test_caf\u00e9 start.py::test_refuses_start",
        False), err
