"""Cases for veri/verify.py that start a real process: the verify.sh entry point."""
import importlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import INTERPRETER_VENV
from repo_builder import new_repo
from test_supervise_process import checked_head, checked_step
from verify_process_support import (
    SCRIPTS,
    SPEC,
    answering_leaf,
    based,
    git_state,
    git_without_root_read_override,  # noqa: F401
    no_ambient_leaf_args,  # noqa: F401
    tamper_scratch,
    through_fixture,
    with_origin_head,
)


@pytest.mark.process("verify.sh run as a real shim over veri/verify.py, a real supervise.sh and run-leaf.sh"
                     " around a stub claude that answers VERDICT: PASS")
def test_verify_sh_green_rejects_a_pass_on_a_replaces_case_step_naming_each_case_its_suite_still_holds_1507(
        tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / "tests" / "x.test.sh").write_text("test\n")
    (tmp_path / "tests" / "demo.py").write_text('verdict "kept case" 0\nverdict "stale second" 0\n')
    claude = tmp_path / "claude-pass"
    claude.write_text("#!/bin/sh\nprintf 'VERDICT: PASS\\nREASON: the named cases are gone.'\n")
    claude.chmod(0o755)
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_step(tmp_path, with_origin_head(tmp_path))}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "--step", "the replacement takes over: replaces 'stale first', 'stale second'"
         " in tests/demo.py ⟦replaces-case⟧ ⟦criterion 1⟧", "--fast-cmd", "make unit", "green", "spec.md",
         "tests/x.test.sh"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True)

    assert (done.returncode, b"stale second" in done.stdout, b"stale first" in done.stdout) == (1, True, False)


@pytest.mark.process("verify.sh run as a real shim over veri/verify.py and a real supervise.sh around a stub claude,"
                     " from a subdirectory of a throwaway git repo")
def test_verify_sh_run_from_a_subdirectory_writes_its_prompt_and_run_state_under_the_repo_root_1895(tmp_path):
    with_origin_head(tmp_path)
    sub = tmp_path / "skills"
    sub.mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / "x_test.py").write_text("def test_x():\n    pass\n")
    claude = tmp_path / "claude-pass"
    claude.write_text("#!/bin/sh\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV, "CLAUDE_BIN": str(claude),
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", "PYTHONDONTWRITEBYTECODE": "1"}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(sub), "--fast-cmd", "make unit", "green", "../spec.md", "../x_test.py", "x_test.py::test_x"],
        cwd=sub, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert ((tmp_path / ".tdd" / "verify-green.prompt").exists(), (sub / ".tdd").exists()) == (True, False), done.stderr


def test_verify_sh_red_with_a_suite_command_failing_only_on_the_target_test_still_launches_the_verifier_and_its_pass_stands(
        run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")
    launches = answering_leaf(monkeypatch, fake_processes, "VERDICT: PASS\nREASON: ok")
    env = {"HOME": str(tmp_path),
           "VERI_TEST_CMD": "echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'; exit 1"}

    code, out, _ = run_cli(verify, [*based(tmp_path), "red", str(tmp_path / "spec.md"), "tests/test_slugify.py", "test_lowercases"],
                           env=env, cwd=tmp_path)

    assert (code, [phase for phase, _ in launches], out.startswith("ok")) == (0, ["verify-red"], True)


@pytest.mark.process("a real git scratch repository whose state the verifier leaf changes")
@pytest.mark.parametrize("mutation, leaf_args, expected_code, named", [
    ('printf "the verifier rewrote this\\n" > src.txt', None, 2, "src.txt"),
    ('printf "the verifier left this behind\\n" > leftover.txt', None, 2, "leftover.txt"),
    ('git commit -q -a -m "the verifier committed the developer\'s work"', None, 2, "HEAD"),
    ('b="$(mktemp)"; cp src.txt "$b"; printf "the verifier broke this\\n" > src.txt; cp "$b" src.txt; rm -f "$b"',
     None, 0, "full suite are green"),
    ('printf "%s\\n" "$@" > "$VERI_TEST_LEAFARGS_OUT"; printf "the verifier rewrote this\\n" > src.txt',
     "--permission-mode bypassPermissions --disallowedTools Write", 2, "src.txt"),
])
def test_verify_sh_refuses_a_verifier_leaf_that_changed_the_tree_or_head_with_exit_2_naming_it_and_restores_what_it_was_handed(
        mutation, leaf_args, expected_code, named, run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    (repo / "src.txt").write_text("the developer is still editing this\n")
    (repo / "new.txt").write_text("the developer has not committed this yet\n")
    leafargs_out = tmp_path / "leafargs"
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_TEST_LEAFARGS_OUT": str(leafargs_out), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}
    if leaf_args is not None:
        env["VERIFY_LEAF_ARGS"] = leaf_args
    env.update(checked_head(repo))
    verify = importlib.import_module("veri.verify")
    before = git_state(repo)

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, named in out, git_state(repo)) == (expected_code, True, before)
    if leaf_args is not None:
        reached = leafargs_out.read_text().splitlines()
        assert ("--disallowedTools" in reached, "MultiEdit" in reached) == (True, False)


def test_4375_verify_sh_pin_renders_the_prompt_naming_its_test_ids_with_no_before_state_probe_and_no_branch_base_slot(
        run_cli, tmp_path, monkeypatch, fake_processes):
    base = "3f9a1c0d5e7b"
    (tmp_path / "spec.md").write_text(SPEC)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_slugify.py").write_text("def test_lowercases():\n    pass\n")
    launched = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine")
    fallback = subprocess.run

    def fake(args, *rest, **kwargs):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "git" and "merge-base" in words and "HEAD" in words:
            return subprocess.CompletedProcess(args, 0, b"0123abcdef01\n", b"")
        return fallback(args, *rest, **kwargs)

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, ["--branch-base", base, "--fast-cmd", "make unit", "pin", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "tests/test_slugify.py::test_lowercases"],
                         env={"HOME": str(tmp_path)}, cwd=tmp_path)

    prompt = launched[0][1] if launched else ""
    assert (code, "tests/test_slugify.py::test_lowercases" in prompt, "--before" in prompt, "{{BRANCH_BASE}}" in prompt) == (
        0, True, False, False)


@pytest.mark.process("verify_gates.passes_in runs a real sh gate that writes to stderr and exits 1")
def test_passes_in_includes_the_gates_stderr_in_its_output_6540(tmp_path):
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.passes_in("echo offending-line >&2; exit 1", str(tmp_path)) == (False, "offending-line\n")


@pytest.mark.process("verify_gates.passes_in runs a real sh gate that reads its stdin")
def test_passes_in_gives_the_gate_an_empty_stdin_and_not_the_callers_6540(tmp_path):
    verify_gates = importlib.import_module("veri.verify_gates")
    (tmp_path / "callers-stdin").write_text("callers-line\n")
    saved = os.dup(0)
    try:
        with open(tmp_path / "callers-stdin") as callers:
            os.dup2(callers.fileno(), 0)
        result = verify_gates.passes_in("cat", str(tmp_path))
    finally:
        os.dup2(saved, 0)
        os.close(saved)

    assert result == (True, "")


@pytest.mark.process("verify_gates.fails_at_head adds and removes a real git worktree of HEAD~1")
def test_fails_at_head_leaves_no_scratch_worktree_registered_in_the_repository_6540(tmp_path, monkeypatch):
    verify_gates = importlib.import_module("veri.verify_gates")
    new_repo(tmp_path)
    for message in ("base", "red"):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", message],
                       cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)

    result = verify_gates.fails_at_head("exit 1", "")

    listed = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=tmp_path, check=True,
                            capture_output=True, text=True).stdout
    assert (result, [line for line in listed.splitlines() if line.startswith("worktree ")]) == (
        True, ["worktree %s" % os.path.realpath(tmp_path)])


@pytest.mark.process("verify_gates.fails_at_head removes a real git worktree its gate left a file in")
def test_fails_at_head_unregisters_a_scratch_worktree_the_gate_left_files_in_6540(tmp_path, monkeypatch):
    verify_gates = importlib.import_module("veri.verify_gates")
    new_repo(tmp_path)
    for message in ("base", "red"):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", message],
                       cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)

    result = verify_gates.fails_at_head("echo left > left-by-gate; exit 1", "")

    listed = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=tmp_path, check=True,
                            capture_output=True, text=True).stdout
    assert (result, [line for line in listed.splitlines() if line.startswith("worktree ")]) == (
        True, ["worktree %s" % os.path.realpath(tmp_path)])


@pytest.mark.process("verify_gates.fails_at_head adds a real git worktree of HEAD~1 under a temp directory")
def test_fails_at_head_removes_its_scratch_temp_directory_6540(tmp_path, monkeypatch):
    verify_gates = importlib.import_module("veri.verify_gates")
    new_repo(tmp_path)
    for message in ("base", "red"):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", message],
                       cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    temp_root = Path(os.path.realpath(tmp_path)) / "temp-root"
    temp_root.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(temp_root))
    ran_in = tmp_path / "gate-ran-in"

    result = verify_gates.fails_at_head('pwd > "%s"; exit 1' % ran_in, "")

    scratch = Path(ran_in.read_text().strip()).parent
    assert (result, scratch.parent, list(temp_root.iterdir())) == (True, temp_root, [])
