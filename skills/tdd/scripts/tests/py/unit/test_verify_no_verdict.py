"""In-process cases for veri/verify.py: a leaf that gives no answer or no verdict, its relaunches and their records."""
import importlib
import os
import subprocess

import pytest
from verify_support import (
    BRANCH,
    NO_VERDICT,
    answering_leaf,
    assert_prompt_rendered,
    no_ambient_leaf_args,  # noqa: F401
    record,
    through_fixture,
    write_inputs,
)


@pytest.mark.parametrize("supervise, expected", [
    (2, (2, "verifier leaf killed-stuck — no verdict rendered (see .tdd/verify-green.log)\n")),
    (FileNotFoundError, (2, "\n")),
])
def test_main_returns_2_on_a_killed_stuck_leaf_with_no_tamper_check_event_or_preservation_and_reads_an_unstartable_supervise_as_no_answer(
        supervise, expected, tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "7")
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    started = []

    def fake(args, *_, **__):
        words = [str(a) for a in (args if isinstance(args, (list, tuple)) else [args])]
        started.append(words)
        name = os.path.basename(words[0])
        if name == "supervise.sh":
            if supervise is FileNotFoundError:
                raise FileNotFoundError(2, "No such file or directory", words[0])
            return subprocess.CompletedProcess(args, supervise, b"VERDICT: PASS\nfine\n", None)
        if name == "git" and "write-tree" in words:
            return subprocess.CompletedProcess(args, 0, b"0123456789abcdef0123456789abcdef01234567\n", b"")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out.decode("utf-8")) == expected
    if supervise == 2:
        launch = [os.path.basename(words[0]) for words in started].index("supervise.sh")
        assert [words for words in started[launch + 1:] if os.path.basename(words[0]) == "git"] == []
        assert [record for record in events.records() if record.get("cause") == "no-verdict"] == []


def test_5149_a_verify_leaf_supervise_exit_2_that_is_killed_external_not_killed_stuck_ends_exit_2_with_no_verify_timeout_event(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "5149")
    monkeypatch.setenv("VERI_STEP", "7")
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    status = "supervise[verify-green]: killed-external"

    def fake(args, *_, **__):
        words = [str(a) for a in (args if isinstance(args, (list, tuple)) else [args])]
        if os.path.basename(words[0]) == "supervise.sh":
            return subprocess.CompletedProcess(args, 2, b"", (status + "\n").encode())
        if words[0] == "git" and "write-tree" in words:
            return subprocess.CompletedProcess(args, 0, b"0123456789abcdef0123456789abcdef01234567\n", b"")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    capfdbinary.readouterr()
    assert (code, [r for r in events.records() if r.get("cause") == "verify-timeout"]) == (2, [])


REFUSAL = ("supervise: refusing to launch verify-green: step 7 has no current check-earlier pass marker"
           " (run tests-frozen.sh check-earlier first)")


def test_2206_a_verify_green_supervise_refuses_to_launch_exits_2_naming_the_refusal_not_killed_stuck(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "7")
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")

    def fake(args, *_, **kwargs):
        words = [str(a) for a in (args if isinstance(args, (list, tuple)) else [args])]
        if os.path.basename(words[0]) == "supervise.sh":
            if kwargs.get("stderr") == subprocess.PIPE:
                return subprocess.CompletedProcess(args, 2, b"", (REFUSAL + "\n").encode())
            os.write(2, (REFUSAL + "\n").encode())
            return subprocess.CompletedProcess(args, 2, b"", None)
        if words[0] == "git" and "write-tree" in words:
            return subprocess.CompletedProcess(args, 0, b"0123456789abcdef0123456789abcdef01234567\n", b"")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    captured = capfdbinary.readouterr()
    out, err = captured.out.decode("utf-8"), captured.err.decode("utf-8")
    assert (code, "killed-stuck" in out, REFUSAL in out, err.count(REFUSAL)) == (2, False, True, 1), (out, err)


NO_LINE = b"parse-verdict: no VERDICT: line found\n"


@pytest.mark.parametrize("retries, leaf_outs, launches, marks, expected_code, expected_err", [
    (None, [NO_VERDICT, b"VERDICT: PASS\nfine\n"], 2,
     [["relaunch", "cause=no-verdict"], ["verdict", "verdict=PASS", "reason=fine"]], 0, NO_LINE),
    ("", [NO_VERDICT, NO_VERDICT], 2,
     [["relaunch", "cause=no-verdict"],
      ["verdict", "verdict=malformed", "reason=", "cause=no-verdict"]], 2, NO_LINE * 2),
    ("2", [NO_VERDICT, NO_VERDICT, NO_VERDICT], 3,
     [["relaunch", "cause=no-verdict"], ["relaunch", "cause=no-verdict"],
      ["verdict", "verdict=malformed", "reason=", "cause=no-verdict"]], 2, NO_LINE * 3),
    ("0", [NO_VERDICT], 1,
     [["verdict", "verdict=malformed", "reason=", "cause=no-verdict"]], 2, NO_LINE),
    (None, [b"VERDICT: MAYBE\nundecided\n", b"VERDICT: PASS\nfine\n"], 1,
     [["verdict", "verdict=malformed", "reason="]], 2,
     b"parse-verdict: unrecognised verdict word 'MAYBE'\n"),
])
def test_main_relaunches_a_leaf_with_no_verdict_line_up_to_the_no_verdict_budget_marking_each_relaunch_and_the_last_verdict_while_an_unrecognised_word_is_malformed_and_not_relaunched(
        retries, leaf_outs, launches, marks, expected_code, expected_err, tmp_path, monkeypatch,
        capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    if retries is not None:
        monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", retries)
    supervised = answering_leaf(monkeypatch, fake_processes, *leaf_outs)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert (code, len(supervised), events.records(), capfdbinary.readouterr().err) == (
        expected_code, launches, [record(*mark) for mark in marks], expected_err)


def test_5352_a_no_verdict_leaf_whose_mutation_probe_outlived_its_cap_is_not_relaunched_and_its_verdict_event_says_verify_timeout(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    timed_out = (b"mutation-probe.sh: the mutated run outlived VERI_MUTATION_PROBE_TIMEOUT, 600 seconds\n"
                 b"I did not rerun the probe another way.\n")
    supervised = answering_leaf(monkeypatch, fake_processes, timed_out)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    verdicts = [r.get("cause") for r in events.records() if r["event"] == "verdict"]
    assert (len(supervised), verdicts) == (1, ["verify-timeout"])


def test_5352_a_no_verdict_leaf_naming_the_probe_knob_without_the_probes_timeout_line_is_still_relaunched(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    knob_only = b"VERI_MUTATION_PROBE_TIMEOUT is unset, so the probe runs under its default.\n"
    supervised = answering_leaf(monkeypatch, fake_processes, knob_only, b"VERDICT: PASS\nfine\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    marks = [(r["event"], r.get("cause")) for r in events.records()]
    assert (len(supervised), marks) == (2, [("relaunch", "no-verdict"), ("verdict", None)])


@pytest.mark.parametrize("verdict", [b"VERDICT: PASS\nfine\n", b"VERDICT: REJECT\nno test reached it\n"])
def test_5352_a_leaf_with_a_verdict_whose_stdout_carries_the_probe_timeout_line_records_no_verify_timeout_cause(
        tmp_path, monkeypatch, events, fake_processes, verdict):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    timed_out = b"mutation-probe.sh: the mutated run outlived VERI_MUTATION_PROBE_TIMEOUT, 600 seconds\n"
    supervised = answering_leaf(monkeypatch, fake_processes, timed_out + verdict)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    verdicts = [(r.get("verdict"), r.get("cause")) for r in events.records() if r["event"] == "verdict"]
    assert (len(supervised), verdicts) == (1, [(verdict.split()[1].decode(), None)])


def test_main_returns_2_when_the_relaunch_record_cannot_be_appended_and_makes_no_relaunch(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    events.unappendable()
    supervised = answering_leaf(monkeypatch, fake_processes, NO_VERDICT, b"VERDICT: PASS\nfine\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert (code, len(supervised), capfdbinary.readouterr().out) == (2, 1, b"")


def test_main_returns_2_when_the_verdict_record_cannot_be_appended_with_no_preservation_and_nothing_on_stdout(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "7")
    events.unappendable()
    preserved = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        name = os.path.basename(words[0])
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: REJECT\nnot pinned\n", None)
        if name == "git" and "write-tree" in words:
            return subprocess.CompletedProcess(args, 0, b"a" * 40 + b"\n", b"")
        if name == "git" and "rev-parse" in words:
            return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
        if name == "git" and "update-ref" in words and words[2].startswith("refs/veri/attempts/"):
            preserved.append(words)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert (code, preserved, capfdbinary.readouterr().out) == (2, [], b"")


@pytest.mark.parametrize("retries, launches", [("", 2), ("010", 11), ("09", 10), ("08", 9)])
def test_main_reads_an_empty_no_verdict_budget_as_1_and_a_leading_zero_as_decimal_so_010_allows_10_relaunches_and_09_allows_9(
        retries, launches, tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", retries)
    supervised = answering_leaf(monkeypatch, fake_processes, NO_VERDICT)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert (code, len(supervised)) == (2, launches)


def test_main_copies_parse_verdicts_stderr_to_its_own_stderr_after_every_launch_relaunched_ones_included(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "2")
    leaf_outs = [NO_VERDICT, NO_VERDICT, b"VERDICT: MAYBE\nundecided\n"]
    supervised = []

    def fake(args, *_, **__):
        name = os.path.basename(str(args[0]))
        if name == "supervise.sh":
            supervised.append(args)
            os.write(2, b"launch %d\n" % len(supervised))
            return subprocess.CompletedProcess(args, 0, leaf_outs[len(supervised) - 1], None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert (code, capfdbinary.readouterr().err) == (
        2, b"launch 1\n" + NO_LINE + b"launch 2\n" + NO_LINE
        + b"launch 3\nparse-verdict: unrecognised verdict word 'MAYBE'\n")


@pytest.mark.parametrize("retries", ["x", "-1", " 1"])
def test_main_refuses_a_no_verdict_budget_that_is_not_a_non_negative_integer_after_the_prompt_file_is_written_and_launches_no_leaf(
        retries, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", retries)
    launched = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine\n")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    prompt = tmp_path / ".tdd" / "verify-green.prompt"
    assert (code, captured.out, captured.err, b"the behavior spec" in prompt.read_bytes(),
            launched) == (
        2, b"",
        b"verify: VERI_NO_VERDICT_RETRIES must be a non-negative integer, got '"
        + retries.encode() + b"'\n",
        True, [])
