"""In-process cases for veri/verify.py: the phase gates' own functions."""
import importlib
import os
import pathlib
import subprocess

import pytest
from verify_support import (
    no_ambient_leaf_args,  # noqa: F401
    through_fixture,
)


def test_added_markers_reports_the_marked_file_without_the_b_prefix_of_the_diff_header_6540(fake_processes):
    log = b"commit 4567def\n\n--- a/docs/backend.md\n+++ b/docs/backend.md\n@@ -0,0 +1 @@\n+>>>>>>> topic\n"
    through_fixture(fake_processes, lambda args, **_: subprocess.CompletedProcess(args, 0, log, b""))
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.added_markers("0123abc") == [("4567def", "docs/backend.md")]


def test_added_markers_detects_an_added_opening_marker_on_its_own_6540(fake_processes):
    log = b"commit 4567def\n\n--- a/docs/backend.md\n+++ b/docs/backend.md\n@@ -0,0 +1 @@\n+<<<<<<< HEAD\n"
    through_fixture(fake_processes, lambda args, **_: subprocess.CompletedProcess(args, 0, log, b""))
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.added_markers("0123abc") == [("4567def", "docs/backend.md")]


def test_added_markers_ignores_seven_marker_characters_with_no_space_after_them_6540(fake_processes):
    log = b"commit 4567def\n\n--- a/docs/backend.md\n+++ b/docs/backend.md\n@@ -0,0 +1,2 @@\n+<<<<<<<<<<\n+>>>>>>>>>>\n"
    through_fixture(fake_processes, lambda args, **_: subprocess.CompletedProcess(args, 0, log, b""))
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.added_markers("0123abc") == []


def test_added_markers_reads_non_utf_8_bytes_in_the_diff_as_replacement_characters_6540(fake_processes):
    log = b"commit 4567def\n\n--- a/docs/caf\xe9.md\n+++ b/docs/caf\xe9.md\n@@ -0,0 +1 @@\n+>>>>>>> topic\n"
    through_fixture(fake_processes, lambda args, **_: subprocess.CompletedProcess(args, 0, log, b""))
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.added_markers("0123abc") == [("4567def", "docs/caf\ufffd.md")]


def test_passes_in_reads_non_utf_8_gate_output_as_replacement_characters_6540(fake_processes):
    through_fixture(fake_processes, lambda args, **_: subprocess.CompletedProcess(args, 1, b"caf\xe9 broke\n", b""))
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.passes_in("make lint", ".") == (False, "caf\ufffd broke\n")


def test_fails_at_head_answers_when_removing_its_scratch_directory_fails_6540(tmp_path, monkeypatch, fake_processes):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))

    def gate_removes_scratch(args, cwd=None, **_):
        if str(args[0]) == "sh":
            os.rmdir(os.path.dirname(cwd))
            return subprocess.CompletedProcess(args, 1, b"red\n", b"")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, gate_removes_scratch)
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.fails_at_head("make lint", "red\n") is True


def test_fails_at_head_leaves_no_scratch_worktree_or_directory_when_the_gate_run_raises_6540(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    worktrees = set()

    def gate_raises(args, **_):
        words = [str(a) for a in args]
        if words[0] == "sh":
            raise RuntimeError("gate run broke")
        if "add" in words:
            os.mkdir(words[-2])
            worktrees.add(words[-2])
        if "remove" in words:
            os.rmdir(words[-1])
            worktrees.discard(words[-1])
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, gate_raises)
    verify_gates = importlib.import_module("veri.verify_gates")

    with pytest.raises(RuntimeError, match="gate run broke"):
        verify_gates.fails_at_head("make lint", "red\n")

    assert (worktrees, list(tmp_path.iterdir())) == (set(), [])


def test_fails_at_head_is_false_for_a_gate_that_passes_there_with_the_same_output_6540(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    through_fixture(fake_processes, lambda args, **_: subprocess.CompletedProcess(
        args, 0, b"warning\n" if str(args[0]) == "sh" else b"", b""))
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.fails_at_head("make lint", "warning\n") is False


def test_fails_at_head_is_false_when_the_outputs_differ_only_in_surrounding_whitespace_6540(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    through_fixture(fake_processes, lambda args, **_: subprocess.CompletedProcess(
        args, 1 if str(args[0]) == "sh" else 0, b"red\n" if str(args[0]) == "sh" else b"", b""))
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.fails_at_head("make lint", "  red\n\n") is False


def test_fails_at_head_runs_the_gate_under_a_veri_head_scratch_directory_6540(tmp_path, monkeypatch, fake_processes):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    ran_in = []

    def gate(args, cwd=None, **_):
        if str(args[0]) == "sh":
            ran_in.append(pathlib.Path(cwd))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, gate)
    verify_gates = importlib.import_module("veri.verify_gates")

    verify_gates.fails_at_head("make lint", "red\n")

    assert [path.parent.name.startswith("veri-head-") for path in ran_in] == [True]


def test_added_markers_asks_git_log_for_uncoloured_built_in_diffs_so_the_markers_are_read_6540(fake_processes):
    log = b"commit 4567def\n\n--- a/docs/backend.md\n+++ b/docs/backend.md\n@@ -0,0 +1 @@\n+<<<<<<< HEAD\n"

    def git(args, **_):
        words = [str(a) for a in args]
        out = log if "--no-ext-diff" in words else b"commit 4567def\n\nEXTERNAL-DRIVER-OUTPUT\n"
        if "--no-color" not in words:
            out = b"".join(b"\x1b[32m%s\x1b[m\n" % line for line in out.splitlines())
        return subprocess.CompletedProcess(args, 0, out, b"")

    through_fixture(fake_processes, git)
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.added_markers("0123abc") == [("4567def", "docs/backend.md")]


def test_red_gate_failure_asks_the_next_gate_after_one_failing_only_on_missing_modules_6540(
        monkeypatch, fake_processes):
    monkeypatch.setenv("VERI_TEST_CMD", "make typecheck && make lint && make test")

    def gates(args, cwd=None, **_):
        words = [str(a) for a in args]
        if words[0] != "sh" or cwd != ".":
            return subprocess.CompletedProcess(args, 0, b"", b"")
        output = b"a.ts(1,1): error TS2307: no module\n" if words[-1] == "make typecheck" else b"lint broke\n"
        return subprocess.CompletedProcess(args, 1, output, b"")

    through_fixture(fake_processes, gates)
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.red_gate_failure() == "GATE: make lint fails on the Red's tree: lint broke"


def test_red_gate_failure_calls_a_gate_already_red_on_missing_modules_pre_existing_6540(monkeypatch, fake_processes):
    monkeypatch.setenv("VERI_TEST_CMD", "make typecheck && make test")

    def gates(args, **_):
        if str(args[0]) != "sh":
            return subprocess.CompletedProcess(args, 0, b"", b"")
        return subprocess.CompletedProcess(args, 1, b"a.ts(1,1): error TS2307: no module\n", b"")

    through_fixture(fake_processes, gates)
    verify_gates = importlib.import_module("veri.verify_gates")

    assert verify_gates.red_gate_failure() == (
        "verify: make typecheck is red before the Red (a pre-existing red suite, not the Red's fault)")


def test_rebase_gate_names_a_dirty_file_whose_name_is_not_utf_8_in_its_own_bytes_6540(capfdbinary, fake_processes):
    def git(args, **_):
        out = b" M docs/caf\xe9.md\n" if "status" in [str(a) for a in args] else b""
        return subprocess.CompletedProcess(args, 0, out, b"")

    through_fixture(fake_processes, git)
    verify_gates = importlib.import_module("veri.verify_gates")

    code = verify_gates.rebase_gate(["rebase", "spec.md", "0123abc"], {})

    assert (code, capfdbinary.readouterr().err) == (
        2, b"verify: the tree has uncommitted changes to tracked files, so HEAD is not what the verifier would judge: "
           b"docs/caf\xe9.md\n")


def test_rebase_gate_separates_several_dirty_files_with_a_comma_and_a_space_6540(capfdbinary, fake_processes):
    def git(args, **_):
        out = b" M docs/a.md\n M docs/b.md\n" if "status" in [str(a) for a in args] else b""
        return subprocess.CompletedProcess(args, 0, out, b"")

    through_fixture(fake_processes, git)
    verify_gates = importlib.import_module("veri.verify_gates")

    code = verify_gates.rebase_gate(["rebase", "spec.md", "0123abc"], {})

    assert (code, capfdbinary.readouterr().err) == (
        2, b"verify: the tree has uncommitted changes to tracked files, so HEAD is not what the verifier would judge: "
           b"docs/a.md, docs/b.md\n")


def test_rebase_gate_scans_for_conflict_markers_from_the_onto_sha_not_the_pre_rebase_sha_6540(
        capfdbinary, fake_processes):
    log = b"commit 4567def\n\n--- a/docs/backend.md\n+++ b/docs/backend.md\n@@ -0,0 +1 @@\n+<<<<<<< HEAD\n"

    def git(args, **_):
        out = log if "0123abc..HEAD" in [str(a) for a in args] else b""
        return subprocess.CompletedProcess(args, 0, out, b"")

    through_fixture(fake_processes, git)
    verify_gates = importlib.import_module("veri.verify_gates")

    code = verify_gates.rebase_gate(["rebase", "spec.md", "0123abc", "89abcde"], {})

    assert (code, capfdbinary.readouterr().out) == (
        1, b"rebase committed conflict markers: 4567def docs/backend.md\n")


def test_rebase_gate_separates_several_committed_conflict_markers_with_a_comma_and_a_space_6540(
        capfdbinary, fake_processes):
    log = (b"commit 4567def\n\n--- a/docs/a.md\n+++ b/docs/a.md\n@@ -0,0 +1 @@\n+<<<<<<< HEAD\n"
           b"--- a/docs/b.md\n+++ b/docs/b.md\n@@ -0,0 +1 @@\n+>>>>>>> topic\n")

    def git(args, **_):
        out = log if "log" in [str(a) for a in args] else b""
        return subprocess.CompletedProcess(args, 0, out, b"")

    through_fixture(fake_processes, git)
    verify_gates = importlib.import_module("veri.verify_gates")

    code = verify_gates.rebase_gate(["rebase", "spec.md", "0123abc"], {})

    assert (code, capfdbinary.readouterr().out) == (
        1, b"rebase committed conflict markers: 4567def docs/a.md, 4567def docs/b.md\n")


def test_only_missing_module_errors_ignores_a_ts_code_not_written_as_an_error_6540():
    verify_gates = importlib.import_module("veri.verify_gates")
    output = "a.ts(1,1): error TS2307: Cannot find module './TS2322' or its corresponding type declarations.\n"

    assert verify_gates.only_missing_module_errors(output) is True
