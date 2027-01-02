"""In-process cases for veri/verify.py: a contradictory branch-phase verdict relaunched as no verdict."""
import importlib

import pytest
from verify_support import (
    BRANCH,
    FAST,
    answering_leaf,
    no_ambient_leaf_args,  # noqa: F401
    write_inputs,
)


def test_main_relaunches_a_branch_phase_pass_that_holds_an_unpinned_line_as_no_verdict_and_the_next_verdict_stands_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: PASS\nevery criterion is pinned\nUNPINNED: an empty train raises\n",
                                b"VERDICT: REJECT\none behaviour has no case\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        1, 2, [("relaunch", "no-verdict", None), ("verdict", None, "REJECT")], b"one behaviour has no case\n")


def test_main_does_not_relaunch_a_green_phase_pass_that_holds_an_unpinned_line_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: PASS\nthe target test is green\nUNPINNED: an empty train raises\n",
                                b"VERDICT: REJECT\nthe leaf was relaunched\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "green", "spec.md", "tests/x.test.sh"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        0, 1, [("verdict", None, "PASS")], b"the target test is green\nUNPINNED: an empty train raises\n")


@pytest.mark.parametrize("line", [
    "Unpinned: an empty train raises",
    "   UNPINNED: an empty train raises",
    "- UNPINNED: an empty train raises",
    "`UNPINNED: an empty train raises`",
], ids=["other-case", "leading-space", "list-bullet", "opening-backtick"])
def test_main_relaunches_a_branch_phase_pass_that_holds_a_leniently_written_unpinned_line_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes, line):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                f"VERDICT: PASS\nevery criterion is pinned\n{line}\n".encode(),
                                b"VERDICT: REJECT\none behaviour has no case\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        1, 2, [("relaunch", "no-verdict", None), ("verdict", None, "REJECT")], b"one behaviour has no case\n")


def test_main_does_not_relaunch_a_branch_phase_pass_whose_moved_gap_line_quotes_unpinned_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    line = "MOVED_GAP: lib/gears.py | mesh | an `UNPINNED:` line in the reply is reported"
    supervised = answering_leaf(monkeypatch, fake_processes,
                                f"VERDICT: PASS\nevery criterion is pinned\n{line}\n".encode(),
                                b"VERDICT: REJECT\nthe leaf was relaunched\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        0, 1, [("verdict", None, "PASS")], f"every criterion is pinned\n{line}\n".encode())


def test_main_relaunches_a_branch_phase_reject_that_holds_only_moved_gap_lines_as_no_verdict_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: REJECT\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n",
                                b"VERDICT: PASS\nevery criterion is pinned\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        0, 2, [("relaunch", "no-verdict", None), ("verdict", None, "PASS")], b"every criterion is pinned\n")


def test_main_relaunches_a_branch_phase_reject_whose_only_moved_gap_lines_a_blank_line_separates_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: REJECT\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
                                b"\nMOVED_GAP: lib/gears.py | turn | a single gear turns\n",
                                b"VERDICT: PASS\nevery criterion is pinned\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        0, 2, [("relaunch", "no-verdict", None), ("verdict", None, "PASS")], b"every criterion is pinned\n")


@pytest.mark.parametrize("line", [
    "Moved_Gap: lib/gears.py | mesh | an empty train raises",
    "   MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "- MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "`MOVED_GAP: lib/gears.py | mesh | an empty train raises`",
], ids=["other-case", "leading-space", "list-bullet", "opening-backtick"])
def test_main_relaunches_a_branch_phase_reject_that_holds_only_leniently_written_moved_gap_lines_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes, line):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                f"VERDICT: REJECT\n{line}\n".encode(),
                                b"VERDICT: PASS\nevery criterion is pinned\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        0, 2, [("relaunch", "no-verdict", None), ("verdict", None, "PASS")], b"every criterion is pinned\n")


@pytest.mark.parametrize("lines", [
    "UNCHECKED: an empty train raises\nUNCHECKED: a single gear turns\n",
    "UNCHECKED: an empty train raises\nMOVED_GAP: lib/gears.py | turn | a single gear turns\n",
], ids=["unchecked-alone", "beside-moved-gap"])
def test_issue_6655_main_relaunches_a_branch_phase_reject_that_holds_only_unchecked_and_moved_gap_lines_as_no_verdict(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes, lines):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                f"VERDICT: REJECT\n{lines}".encode(),
                                b"VERDICT: PASS\nevery criterion is pinned\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        0, 2, [("relaunch", "no-verdict", None), ("verdict", None, "PASS")], b"every criterion is pinned\n")


def test_issue_6655_main_does_not_relaunch_a_branch_phase_reject_that_holds_a_plain_reason_beside_its_unchecked_lines(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    after = b"criterion 2 is not met\nUNCHECKED: an empty train raises\n"
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: REJECT\n" + after,
                                b"VERDICT: PASS\nthe leaf was relaunched\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        1, 1, [("verdict", None, "REJECT")], after)


def test_main_does_not_relaunch_a_green_phase_reject_that_holds_only_moved_gap_lines_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: REJECT\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n",
                                b"VERDICT: PASS\nthe leaf was relaunched\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "green", "spec.md", "tests/x.test.sh"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        1, 1, [("verdict", None, "REJECT")], b"MOVED_GAP: lib/gears.py | mesh | an empty train raises\n")


def test_main_does_not_relaunch_a_branch_phase_reject_that_holds_moved_gap_lines_and_a_plain_reason_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    after = b"criterion 2 is not met\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: REJECT\n" + after,
                                b"VERDICT: PASS\nthe leaf was relaunched\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        1, 1, [("verdict", None, "REJECT")], after)


def test_main_does_not_relaunch_a_branch_phase_reject_with_no_reason_and_no_moved_gap_line_6569(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    supervised = answering_leaf(monkeypatch, fake_processes,
                                b"VERDICT: REJECT\n",
                                b"VERDICT: PASS\nthe leaf was relaunched\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, len(supervised), marks, capfdbinary.readouterr().out) == (
        1, 1, [("verdict", None, "REJECT")], b"\n")


@pytest.mark.parametrize("reply", [
    b"VERDICT: PASS\nevery criterion is pinned\nUNPINNED: an empty train raises\n",
    b"VERDICT: REJECT\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n",
], ids=["pass-with-unpinned", "reject-with-only-moved-gaps"])
def test_main_exits_2_on_a_branch_phase_contradictory_verdict_once_the_no_verdict_retries_are_spent_6569(
        tmp_path, monkeypatch, events, fake_processes, reply):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    answering_leaf(monkeypatch, fake_processes, reply)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    marks = [(r["event"], r.get("cause"), r.get("verdict")) for r in events.records()]
    assert (code, marks) == (2, [("relaunch", "no-verdict", None), ("verdict", "no-verdict", "malformed")])
