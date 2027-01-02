"""Cases for veri/verify.py that start a real process: verify.sh diff on renamed, changed and removed pytest cases."""
import importlib
import subprocess

import pytest

from repo_builder import new_repo
from verify_process_support import (
    SPEC,
    no_ambient_leaf_args,  # noqa: F401
)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2329_verify_sh_diff_exits_1_naming_a_renamed_case_whose_body_or_def_line_also_changed_and_a_removed_case_without_launching_the_leaf(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\ndef test_body_alpha():\n    assert 1 == 1\n"
        "\n\ndef test_head_beta():\n    assert 2 == 2\n"
        "\n\ndef test_gone_gamma():\n    assert 3 == 3\n")
    step_base = commit("an earlier step adds three cases")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_body_renamed():\n    assert 1 == 2\n"
        "\n\ndef test_head_renamed(tmp_path):\n    assert 2 == 2\n")
    commit("this step renames two cases and changes a line of each, and removes the third")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, started.exists()) == (1, False)
    for vanished in ("test_body_alpha", "test_gone_gamma", "test_head_beta"):
        assert "tests/test_start.py::" + vanished in out


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2329_verify_sh_diff_exits_1_naming_a_renamed_case_whose_decorator_line_also_changed_without_launching_the_leaf(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\n@pytest.mark.timeout(5)\ndef test_decorated_old():\n    assert 1 == 1\n")
    step_base = commit("an earlier step adds test_decorated_old")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\n@pytest.mark.timeout(60)\ndef test_decorated_new():\n    assert 1 == 1\n")
    commit("this step renames the case and changes its decorator")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, started.exists()) == (1, False)
    assert "tests/test_start.py::test_decorated_old" in out


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2594_verify_sh_diff_exits_1_with_a_line_naming_a_case_renamed_and_changed_to_be_split_without_launching_the_leaf(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\ndef test_defaults_to_3_2594():\n    assert 3 == 3\n")
    step_base = commit("an earlier step adds test_defaults_to_3_2594")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_defaults_to_5_2594():\n    assert 5 == 5\n")
    commit("this step renames the case and changes its body")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    named = [line for line in out.splitlines()
             if "tests/test_start.py::test_defaults_to_3_2594 -> " in line and "test_defaults_to_5_2594" in line]
    assert (code, started.exists(), len(named)) == (1, False, 1)
    assert "renamed" in named[0] and "split" in named[0]


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2594_verify_sh_diff_launches_the_leaf_and_exits_0_on_its_pass_printing_no_renamed_and_changed_line_for_a_case_renamed_with_its_body_and_def_line_unchanged(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\ndef test_defaults_to_3_2594():\n    assert 3 == 3\n")
    step_base = commit("an earlier step adds test_defaults_to_3_2594")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_defaults_to_5_2594():\n    assert 3 == 3\n")
    commit("this step renames the case, its body unchanged")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, started.exists(), "renamed" in out or "split" in out) == (0, True, False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2594_verify_sh_diff_exits_1_with_the_deleted_cases_line_and_no_traceback_for_an_async_case_removed_with_no_counterpart(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\nasync def test_async_2594():\n    assert 3 == 3\n")
    step_base = commit("an earlier step adds test_async_2594")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_unrelated_2594():\n    assert 1 == 1\n")
    commit("this step removes the async case and adds an unrelated one")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, err = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists(), "Traceback" in err) == (
        1, "step deleted test cases an earlier step added: tests/test_start.py::test_async_2594", False, False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2594_verify_sh_diff_exits_1_with_the_deleted_cases_line_alone_for_a_removed_case_whose_def_line_no_added_case_shares_but_for_the_name(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\ndef test_dropped_2594():\n    assert 3 == 3\n")
    step_base = commit("an earlier step adds test_dropped_2594")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_other_2594(tmp_path):\n    assert 5 == 5\n")
    commit("this step drops the case and adds one with another def line")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: tests/test_start.py::test_dropped_2594", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2419_verify_sh_diff_exits_1_naming_exactly_one_of_two_identical_removed_cases_when_one_added_case_carries_their_text(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\ndef test_alpha():\n    assert 1 == 1\n"
        "\n\ndef test_beta():\n    assert 1 == 1\n")
    step_base = commit("an earlier step adds two identical cases")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_gamma():\n    assert 1 == 1\n")
    commit("this step removes both and adds one case with their text")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: tests/test_start.py::test_beta", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2419_verify_sh_diff_exits_1_naming_exactly_the_third_of_three_identical_removed_cases_when_two_added_cases_carry_their_text(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\ndef test_alpha():\n    assert 1 == 1\n"
        "\n\ndef test_beta():\n    assert 1 == 1\n"
        "\n\ndef test_delta():\n    assert 1 == 1\n")
    step_base = commit("an earlier step adds three identical cases")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_gamma():\n    assert 1 == 1\n"
        "\n\ndef test_epsilon():\n    assert 1 == 1\n")
    commit("this step removes all three and adds two cases with their text")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: tests/test_start.py::test_delta", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2419_verify_sh_diff_launches_the_leaf_for_a_single_removed_case_renamed_to_one_added_case_while_an_identical_twin_stays(
        run_cli, tmp_path, monkeypatch):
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
        "def test_keeps():\n    pass\n\n\ndef test_alpha():\n    assert 1 == 1\n"
        "\n\ndef test_twin():\n    assert 1 == 1\n")
    step_base = commit("an earlier step adds two identical cases")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_gamma():\n    assert 1 == 1\n"
        "\n\ndef test_twin():\n    assert 1 == 1\n")
    commit("this step renames one case; its identical twin stays")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts \u27e6diff-checked\u27e7", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, "test_alpha" in out, started.exists()) == (0, False, True)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2329_verify_sh_diff_exits_1_naming_a_removed_case_whose_text_reappears_under_another_name_in_another_file(
        run_cli, tmp_path, monkeypatch):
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
    (repo / "tests" / "test_other.py").write_text("def test_other_keeps():\n    pass\n")
    branch_base = commit("branch base")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_moved_old():\n    assert 1 == 1\n")
    step_base = commit("an earlier step adds test_moved_old")
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    (repo / "tests" / "test_other.py").write_text(
        "def test_other_keeps():\n    pass\n\n\ndef test_moved_new():\n    assert 1 == 1\n")
    commit("this step removes the case and adds an identical one under another name in another file")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: tests/test_start.py::test_moved_old", False)
