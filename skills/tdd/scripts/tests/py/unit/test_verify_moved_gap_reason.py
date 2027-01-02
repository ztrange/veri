"""In-process cases for veri/verify.py: moved-gap and unpinned lines kept in or left out of a verdict's reason."""
import importlib

import pytest
from verify_support import (
    BRANCH,
    FAST,
    answering_leaf,
    no_ambient_leaf_args,  # noqa: F401
    write_inputs,
)


def test_main_leaves_a_moved_gap_line_before_the_verdict_line_out_of_a_green_phase_reason_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, b"MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
                                                b"VERDICT: PASS\nthe target test is green")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "green", "spec.md", "tests/x.test.sh"])

    assert (code, capfdbinary.readouterr().out) == (0, b"the target test is green\n")


def test_main_leaves_a_moved_gap_line_before_a_green_phase_verdict_line_with_no_reason_after_it_out_of_the_reason_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, b"MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
                                                b"REASON: the target test is green\nVERDICT: PASS")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "green", "spec.md", "tests/x.test.sh"])

    assert (code, capfdbinary.readouterr().out) == (0, b"the target test is green\n")


@pytest.mark.parametrize("line", [
    "Moved_Gap: lib/gears.py | mesh | an empty train raises",
    "   MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "- MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "`MOVED_GAP: lib/gears.py | mesh | an empty train raises`",
], ids=["other-case", "leading-space", "list-bullet", "opening-backtick"])
def test_main_keeps_a_leniently_written_moved_gap_line_before_the_verdict_line_in_a_branch_phase_reason_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes, line):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, line.encode() + b"\nVERDICT: PASS\nevery criterion is pinned")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (code, capfdbinary.readouterr().out) == (
        0, line.lstrip().encode() + b"\nevery criterion is pinned\n")


@pytest.mark.parametrize("line", [
    "- UNPINNED: an empty train raises",
    "`UNPINNED: an empty train raises`",
], ids=["list-bullet", "opening-backtick"])
def test_main_keeps_a_bulleted_or_backticked_unpinned_line_before_the_verdict_line_in_a_branch_phase_reason_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes, line):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, line.encode() + b"\nVERDICT: REJECT\none behaviour has no case")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (code, capfdbinary.readouterr().out) == (1, line.encode() + b"\none behaviour has no case\n")


def test_main_keeps_star_bulleted_moved_gap_and_unpinned_lines_before_the_verdict_line_in_a_branch_phase_reason_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    findings = (b"* MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
                b"* UNPINNED: a single gear turns\n")
    answering_leaf(monkeypatch, fake_processes, findings + b"VERDICT: REJECT\none behaviour has no case")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (code, capfdbinary.readouterr().out) == (1, findings + b"one behaviour has no case\n")


@pytest.mark.parametrize("line", [
    "- UNPINNED: an empty train raises",
    "`UNPINNED: an empty train raises`",
], ids=["list-bullet", "opening-backtick"])
def test_main_leaves_a_bulleted_or_backticked_unpinned_line_before_the_verdict_line_out_of_a_green_phase_reason_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes, line):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, line.encode() + b"\nVERDICT: PASS\nthe target test is green")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "green", "spec.md", "tests/x.test.sh"])

    assert (code, capfdbinary.readouterr().out) == (0, b"the target test is green\n")


@pytest.mark.parametrize("word, code, after", [
    ("PASS", 0, "every criterion is pinned\n"
                "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"),
    ("REJECT", 1, "one behaviour has no case\n"
                  "UNPINNED: a single gear turns\n"
                  "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"),
], ids=["pass", "reject-with-unpinned"])
def test_main_keeps_a_moved_gap_line_written_after_the_verdict_line_in_a_branch_phase_reason_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes, word, code, after):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, f"VERDICT: {word}\n{after}".encode())
    verify = importlib.import_module("veri.verify")

    got = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (got, capfdbinary.readouterr().out) == (code, after.encode())


def test_main_keeps_a_reason_block_before_a_branch_phase_reject_that_only_moved_gap_lines_follow_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, b"REASON: criterion 2 is not met\nVERDICT: REJECT\n"
                                                b"MOVED_GAP: lib/gears.py | mesh | an empty train raises\n")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (code, capfdbinary.readouterr().out) == (
        1, b"criterion 2 is not met\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n")


def test_main_keeps_a_reason_written_on_a_branch_phase_reject_line_that_only_moved_gap_lines_follow_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, "VERDICT: REJECT — criterion 2 is not met\n"
                                                "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n".encode())
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (code, capfdbinary.readouterr().out) == (
        1, b"criterion 2 is not met\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n")


def test_main_keeps_a_reason_block_before_a_branch_phase_reject_whose_moved_gap_lines_a_blank_line_separates_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    gaps = (b"MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
            b"\nMOVED_GAP: lib/gears.py | turn | a single gear turns\n")
    answering_leaf(monkeypatch, fake_processes, b"REASON: criterion 2 is not met\nVERDICT: REJECT\n" + gaps)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (code, capfdbinary.readouterr().out) == (1, b"criterion 2 is not met\n" + gaps)
