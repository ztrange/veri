"""In-process cases for veri/verify.py: preserving a failed verdict's attempt and settling the verdict."""
import importlib
import os
import subprocess

import pytest
from verify_support import (
    BRANCH,
    NO_VERDICT,
    assert_prompt_rendered,
    no_ambient_leaf_args,  # noqa: F401
    through_fixture,
    write_inputs,
)


@pytest.mark.parametrize("leaf_out, issue, step, preserver, expected_code, expected_mark", [
    (b"VERDICT: REJECT\nbad\n", "931", "7", 0, 1, "reject"),
    (b"VERDICT: MAYBE\nundecided\n", "931", "7", 0, 2, "malformed"),
    (NO_VERDICT, "931", "7", 0, 2, "no-verdict"),
    (b"VERDICT: REJECT\nbad\n", "931", "7", 1, 1, "reject"),
    (NO_VERDICT, "931", "7", 1, 2, "no-verdict"),
    (b"VERDICT: PASS\nfine\n", "931", "7", 0, 0, None),
    (b"VERDICT: REJECT\nbad\n", "", "7", 0, 1, None),
    (b"VERDICT: REJECT\nbad\n", "931", "", 0, 1, None),
])
def test_main_preserves_a_reject_malformed_or_no_verdict_attempt_under_its_attempts_ref_naming_a_failed_update_ref_and_still_returning_the_verdicts_code(
        leaf_out, issue, step, preserver, expected_code, expected_mark, tmp_path, monkeypatch,
        capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", issue)
    monkeypatch.setenv("VERI_STEP", step)
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    preserved = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = words[1:]
            while words and "=" in words[0]:
                words.pop(0)
        name = os.path.basename(words[0])
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, leaf_out, None)
        if name == "preserve-attempt.sh":
            raise AssertionError(f"preserve-attempt.sh started as a process: {words}")
        if name == "git" and "--show-toplevel" in words:
            return subprocess.CompletedProcess(args, 0, os.getcwd() + "\n", "")
        if name == "git" and "commit-tree" in words:
            return subprocess.CompletedProcess(args, 0, "c" * 40 + "\n", "")
        if name == "git" and "update-ref" in words:
            preserved.append(words)
            return subprocess.CompletedProcess(args, preserver, b"", b"")
        if name == "git" and "write-tree" in words:
            return subprocess.CompletedProcess(args, 0, "a" * 40 + "\n" if kwargs.get("text") else b"a" * 40 + b"\n", b"")
        if name == "git" and "rev-parse" in words:
            return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert code == expected_code
    if expected_mark is None:
        assert preserved == []
        return
    assert preserved == [["git", "update-ref", f"refs/veri/attempts/{issue}/{step}/verify-green-1", "c" * 40]]
    could_not = ("verify: could not preserve the %s attempt (issue %s step %s verify-green attempt 1)\n"
                 % (expected_mark, issue, step)).encode()
    assert (could_not in captured.err) == (preserver != 0)


def test_settled_verdict_preserves_a_failed_verdicts_tree_under_the_leafs_veri_attempt_6540(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "7")
    preserved = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if "commit-tree" in words:
            return subprocess.CompletedProcess(args, 0, "c" * 40 + "\n", "")
        if "update-ref" in words:
            preserved.append(words)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")
    role = {"VERI_ACTOR": "verifier", "VERI_PHASE": "green", "VERI_ATTEMPT": "2"}
    guard = type("Guard", (), {"tree": "a" * 40})()

    code = verify.settled_verdict({"--step": ""}, "green", "verify-green", guard,
                                  (role, b"VERDICT: REJECT\nbad\n", 1, "bad", False, False))

    assert (code, preserved) == (1, [["git", "update-ref", "refs/veri/attempts/931/7/verify-green-2", "c" * 40]])


def test_settled_verdict_prints_the_reason_only_after_the_failed_verdicts_tree_is_preserved_6540(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "7")
    printed_when_preserving = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if "commit-tree" in words:
            return subprocess.CompletedProcess(args, 0, "c" * 40 + "\n", "")
        if "update-ref" in words:
            printed_when_preserving.append(capfdbinary.readouterr().out)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")
    role = {"VERI_ACTOR": "verifier", "VERI_PHASE": "green", "VERI_ATTEMPT": "1"}
    guard = type("Guard", (), {"tree": "a" * 40})()

    verify.settled_verdict({"--step": ""}, "green", "verify-green", guard,
                           (role, b"VERDICT: REJECT\nbad\n", 1, "bad", False, False))

    assert (printed_when_preserving, capfdbinary.readouterr().out) == ([b""], b"bad\n")


def test_settled_verdict_leaves_a_pass_of_a_phase_other_than_green_standing_whatever_the_survivors_check_would_say_6540(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"": lambda line, **_: (0, b"", b"")})
    verify = importlib.import_module("veri.verify")
    monkeypatch.setattr(verify.replaces_case_survivors, "survivors", lambda step: (1, "a case survives\n", ""))
    role = {"VERI_ACTOR": "verifier", "VERI_PHASE": "pin", "VERI_ATTEMPT": "1"}
    guard = type("Guard", (), {"tree": ""})()

    code = verify.settled_verdict({"--step": "a step"}, "pin", "verify-pin", guard,
                                  (role, b"VERDICT: PASS\nfine\n", 0, "fine", False, False))

    assert (code, capfdbinary.readouterr().out) == (0, b"fine\n")


def test_settled_verdict_leaves_a_green_pass_standing_without_a_step_whatever_the_survivors_check_would_say_6540(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"": lambda line, **_: (0, b"", b"")})
    verify = importlib.import_module("veri.verify")
    monkeypatch.setattr(verify.replaces_case_survivors, "survivors", lambda step: (1, "a case survives\n", ""))
    role = {"VERI_ACTOR": "verifier", "VERI_PHASE": "green", "VERI_ATTEMPT": "1"}
    guard = type("Guard", (), {"tree": ""})()

    code = verify.settled_verdict({"--step": ""}, "green", "verify-green", guard,
                                  (role, b"VERDICT: PASS\nfine\n", 0, "fine", False, False))

    assert (code, capfdbinary.readouterr().out) == (0, b"fine\n")
