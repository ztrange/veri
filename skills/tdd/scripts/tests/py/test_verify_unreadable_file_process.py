"""Cases for veri/verify.py that start a real process: a verifier leaf that left an unreadable file."""
import importlib
import os
import shutil
import subprocess

import pytest

from test_supervise_process import checked_head
from verify_process_support import (
    based,
    no_ambient_leaf_args,  # noqa: F401
    tamper_scratch,
)


@pytest.mark.process("a real git scratch repository whose verifier leaf edits a tracked file and makes an untracked one unreadable")
def test_verify_sh_does_not_accept_a_pass_from_a_verifier_leaf_that_left_an_unreadable_file_in_the_tree_2764(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    mutation = 'printf "the verifier rewrote this\\n" > src.txt; printf "secret\\n" > hidden.txt; chmod 000 hidden.txt'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, out, err = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    refusal = "could not read the tree after the verify-green leaf; its verdict is not accepted"
    assert (code, refusal in err, "full suite are green" in out) == (2, True, False)


@pytest.mark.process("a real git scratch repository whose verifier leaf edits a tracked file and makes an untracked one unreadable")
def test_verify_sh_restores_a_tracked_file_the_leaf_edited_when_it_refuses_for_an_unreadable_file_2773(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    mutation = 'printf "the verifier rewrote this\\n" > src.txt; printf "secret\\n" > hidden.txt; chmod 000 hidden.txt'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, (repo / "src.txt").read_text()) == (2, "the developer committed this\n")


@pytest.mark.process("a real git scratch repository whose verifier leaf edits a tracked file and makes an untracked one unreadable")
def test_verify_sh_names_the_unreadable_file_on_stderr_when_it_refuses_for_one_the_leaf_left_2773(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    mutation = 'printf "the verifier rewrote this\\n" > src.txt; printf "secret\\n" > hidden.txt; chmod 000 hidden.txt'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, _, err = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, "hidden.txt" in err) == (2, True)


@pytest.mark.process("a real git scratch repository whose verifier leaf adds a file and makes an untracked one unreadable")
def test_verify_sh_removes_a_file_the_leaf_added_when_it_refuses_for_an_unreadable_file_2784(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    mutation = 'printf "added\\n" > added.txt; printf "secret\\n" > hidden.txt; chmod 000 hidden.txt'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, (repo / "added.txt").exists()) == (2, False)


@pytest.mark.process("a real git scratch repository with an untracked file, whose verifier leaf makes another untracked file unreadable")
def test_verify_sh_keeps_an_untracked_file_that_predates_the_leaf_when_it_refuses_for_an_unreadable_file_2784(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    (repo / "notes.txt").write_text("the developer has not committed this yet\n")
    mutation = 'printf "secret\\n" > hidden.txt; chmod 000 hidden.txt'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, (repo / "notes.txt").read_text()) == (2, "the developer has not committed this yet\n")


@pytest.mark.process("a real git scratch repository whose pin verifier leaf rewrites its mutation record and makes it unreadable")
def test_verify_sh_does_not_accept_a_pass_from_a_pin_verifier_leaf_that_rewrote_its_mutation_record_and_made_it_unreadable_2764(
        run_cli, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "2764")
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/*\n!.tdd/issue-2764-mutations.md\n",
                                  {".tdd/issue-2764-mutations.md": "mutation one\n", "tests/test_slugify.py": "def test_lowercases():\n    pass\n"})
    mutation = 'printf "rewritten\\n" > .tdd/issue-2764-mutations.md; chmod 000 .tdd/issue-2764-mutations.md'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "pin", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "tests/test_slugify.py::test_lowercases"], env=env, cwd=repo)

    assert (code, "full suite are green" in out) == (2, False)


@pytest.mark.process("a real git scratch repository whose pin verifier leaf replaces a mutation record that was unreadable before it ran")
def test_verify_sh_does_not_accept_a_pass_from_a_pin_verifier_leaf_that_left_a_regular_file_where_the_mutation_record_was_unreadable_2764(
        run_cli, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "2764")
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/*\n!.tdd/issue-2764-mutations.md\n",
                                  {".tdd/issue-2764-mutations.md": "mutation one\n", "tests/test_slugify.py": "def test_lowercases():\n    pass\n"})
    subprocess.run(["chmod", "000", str(repo / ".tdd" / "issue-2764-mutations.md")], check=True)
    mutation = 'rm -f .tdd/issue-2764-mutations.md; printf "mutation one\\n" > .tdd/issue-2764-mutations.md'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "pin", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "tests/test_slugify.py::test_lowercases"], env=env, cwd=repo)

    assert (code, "full suite are green" in out) == (2, False)


@pytest.mark.process("a real git scratch repository whose pin verifier leaf replaces a mutation record that was a symlink before it ran")
def test_verify_sh_does_not_accept_a_pass_from_a_pin_verifier_leaf_that_replaced_a_symlinked_mutation_record_with_a_regular_file_2772(
        run_cli, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "2772")
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/*\n!.tdd/issue-2772-mutations.md\n", {"tests/test_slugify.py": "def test_lowercases():\n    pass\n"})
    (tmp_path / "elsewhere.md").write_text("mutation one\n")
    (repo / ".tdd").mkdir(exist_ok=True)
    (repo / ".tdd" / "issue-2772-mutations.md").symlink_to(tmp_path / "elsewhere.md")
    mutation = 'rm -f .tdd/issue-2772-mutations.md; printf "mutation one\\n" > .tdd/issue-2772-mutations.md'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo, issue="2772")}
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "pin", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "tests/test_slugify.py::test_lowercases"], env=env, cwd=repo)

    assert (code, "full suite are green" in out) == (2, False)


@pytest.mark.process("a real git scratch repository holding an unreadable file, and a git wrapper translating Permission denied")
def test_verify_sh_does_not_accept_a_pass_from_a_verifier_leaf_that_left_an_unreadable_file_when_git_translates_its_messages_2772(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {"tests/test_slugify.py": "def test_lowercases():\n    pass\n"})
    wrapper = tmp_path / "translating-bin"
    wrapper.mkdir()
    (wrapper / "git").write_text(
        '#!/bin/sh\nerr="$(mktemp)"\n%s "$@" 2>"$err"\nrc=$?\n'
        'case "$LC_ALL" in de_*) sed "s/Permission denied/Zugriff verweigert/" "$err" >&2 ;; *) cat "$err" >&2 ;; esac\n'
        'rm -f "$err"\nexit $rc\n' % shutil.which("git"))
    (wrapper / "git").chmod(0o755)
    (repo / "hidden.txt").write_text("secret\n")
    subprocess.run(["chmod", "000", str(repo / "hidden.txt")], check=True)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "HOME": str(tmp_path), "CLAUDE_BIN": str(claude),
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", "LC_ALL": "de_DE.UTF-8",
           "PATH": "%s:%s" % (wrapper, os.environ["PATH"]), **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "pin", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "tests/test_slugify.py::test_lowercases"], env=env, cwd=repo)

    assert (code, "full suite are green" in out) == (2, False)


@pytest.mark.process("a real git scratch repository whose pin verifier leaf replaces a mutation record that was a directory before it ran")
def test_verify_sh_does_not_accept_a_pass_from_a_pin_verifier_leaf_that_replaced_a_directory_mutation_record_with_a_regular_file_2772(
        run_cli, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "2772")
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/*\n!.tdd/issue-2772-mutations.md\n", {"tests/test_slugify.py": "def test_lowercases():\n    pass\n"})
    (repo / ".tdd" / "issue-2772-mutations.md").mkdir(parents=True)
    mutation = 'rmdir .tdd/issue-2772-mutations.md; printf "mutation one\\n" > .tdd/issue-2772-mutations.md'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo, issue="2772")}
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "pin", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "tests/test_slugify.py::test_lowercases"], env=env, cwd=repo)

    assert (code, "full suite are green" in out) == (2, False)
