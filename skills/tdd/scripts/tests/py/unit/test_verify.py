"""In-process cases for veri/verify.py, the module verify.sh is a shim over."""
import importlib
import io
import json
import os
import pathlib
import re
import shlex
import signal
import subprocess
import sys

import pytest

from conftest import SCRIPTS


@pytest.fixture(autouse=True)
def no_ambient_leaf_args(monkeypatch):
    monkeypatch.delenv("VERIFY_LEAF_ARGS", raising=False)


BRANCH = ["--branch-base", "0123abc"]  # the run's recorded branch base every phase takes (#4375, #4376)
USAGE = (b"usage: verify.sh [--step '<STEP>'] [--fast-cmd '<CMD>'] [--supersede-base <sha>|--frozen-edit <sha>] [--step-green <sha>]"
         b" --branch-base <sha> <phase> <issue-spec-file> <test-path> [<target-test-id>]"
         b"\n       verify.sh [--step '<STEP>'] --branch-base <sha> pin <issue-spec-file> <test-id>..."
         b"\n       verify.sh --branch-base <sha> test-change <issue-spec-file> <file>::<case>..."
         b"\n       verify.sh --fast-cmd '<CMD>' --branch-base <sha> branch <issue-spec-file>")


def write_inputs(directory):
    directory = pathlib.Path(directory)
    (directory / "tests").mkdir(exist_ok=True)
    (directory / "spec.md").write_text("the behavior spec\n")
    (directory / "tests" / "x.test.sh").write_text("test\n")


def assert_prompt_rendered(directory="."):
    prompts = sorted((pathlib.Path(directory) / ".tdd").glob("verify-*.prompt"))
    assert [b"the behavior spec" in prompt.read_bytes() for prompt in prompts] == [True]


def record(event, *pairs, issue="", step="", phase="green"):
    named = {"name": "verify-" + phase} if event == "verdict" else {}
    return {"issue": issue, "actor": "verifier", "phase": phase, "step": step, "event": event, "attempt": "1",
            "skill_commit": "", **dict(pair.split("=", 1) for pair in pairs), **named}


def through_fixture(fake_processes, fake):
    """Hand the local <fake>(args, *rest, **kwargs), which answers with a CompletedProcess, to fake_processes as one callable answer."""
    holder = []

    def answer(line, **kwargs):
        done = holder[0].argvs[-1]
        done = fake(done, **kwargs)
        if not isinstance(done, subprocess.CompletedProcess):
            return 0, done, b""
        return done.returncode, done.stdout, done.stderr

    holder.append(fake_processes.answers({"": answer}))
    return holder[0]


@pytest.mark.parametrize("argv", [[], ["green", "spec"], ["--step", "x", "green"]])
def test_main_with_fewer_than_three_positionals_returns_2_with_the_usage_line_alone_and_starts_no_process(
        argv, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    calls = fake_processes()
    verify = importlib.import_module("veri.verify")

    code = verify.main(list(argv))

    captured = capfdbinary.readouterr()
    assert len(USAGE) == 454
    assert (code, captured.out, captured.err, calls) == (2, b"", USAGE + b"\n", [])


@pytest.mark.parametrize("argv, flag", [(["--step"], b"--step"), (["--step", ""], b"--step"),
                                        (["--fast-cmd", "", "green", "s", "t"], b"--fast-cmd")])
def test_main_with_a_flag_missing_its_value_returns_2_naming_the_flag_then_the_usage_line_and_starts_no_process(
        argv, flag, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    calls = fake_processes()
    verify = importlib.import_module("veri.verify")

    code = verify.main(list(argv))

    captured = capfdbinary.readouterr()
    assert (code, captured.out, captured.err, calls) == (
        2, b"", b"verify: " + flag + b" needs a value\n" + USAGE + b"\n", [])


@pytest.mark.parametrize("phase", ["red", "green", "refactor", "pin", "surround", "plan", "rebase", "diff"])
@pytest.mark.parametrize("flag, got", [([], b""), (["--branch-base", "not-a-sha"], b"not-a-sha"),
                                       (["--branch-base", "ABC1234"], b"ABC1234"), (["--branch-base", "abc123"], b"abc123"),
                                       (["--branch-base", "abc1234z"], b"abc1234z")])
def test_main_with_branch_base_missing_or_not_hex_returns_2_naming_the_flag_then_the_usage_line_and_starts_no_process_4375(
        phase, flag, got, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    calls = fake_processes()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*flag, phase, "spec.md", "tests/test_x.py"])

    captured = capfdbinary.readouterr()
    assert (code, captured.out, captured.err, calls) == (
        2, b"", b"verify: %s needs --branch-base <sha> as 7-40 lowercase hex characters, got '%s'\n" % (
            phase.encode(), got) + USAGE + b"\n", [])


@pytest.mark.parametrize("argv, stderr", [
    (["green", "missing-spec.md", "tests/x.test.sh"], b"build-verify-prompt: cannot read 'missing-spec.md'\n"),
    (["bogus", "spec.md", "tests/x.test.sh"], b"build-verify-prompt: unknown phase 'bogus'"),
])
def test_main_returns_the_builders_refusal_mapped_into_the_contract_with_its_stderr_and_launches_no_leaf(
        argv, stderr, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    launched = []

    def fake(args, *_, **__):
        launched.append(os.path.basename(str(args[0])))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", *argv])

    captured = capfdbinary.readouterr()
    assert (code, captured.out, stderr in captured.err, launched,
            (tmp_path / ".tdd" / "verify-green.prompt").exists()) == (2, b"", True, [], False)


def test_main_calls_the_builder_beside_the_shim_as_called_with_the_consumed_pairs_and_every_positional_and_writes_its_stdout_as_the_prompt_file(
        tmp_path, monkeypatch, fake_processes):
    link = tmp_path / "skill-link"
    link.symlink_to(SCRIPTS, target_is_directory=True)
    for name, module in list(sys.modules.items()):
        where = getattr(module, "__file__", None) or ""
        if name == "veri" or (where and pathlib.Path(where).resolve().is_relative_to(SCRIPTS)):
            monkeypatch.delitem(sys.modules, name)
    monkeypatch.syspath_prepend(str(link / "veri"))
    monkeypatch.syspath_prepend(str(link))
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    monkeypatch.setenv("VERI_STEP", "AMBIENT-STEP-SENTINEL")
    answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine")
    before = set(sys.modules)
    try:
        verify = importlib.import_module("veri.verify")
        argv = [*BRANCH, "--step", "--fast-cmd", "--fast-cmd", "make unit",
                "green", "spec.md", "tests/x.test.sh", "--step"]
        (work / "spec.md").write_text("an earlier, longer spec that must not survive in the prompt\n")
        verify.main(list(argv))
        prompt_file = work / ".tdd" / "verify-green.prompt"
        first = prompt_file.read_bytes() if prompt_file.exists() else None
        (work / "spec.md").write_text("blind spec\n")
        verify.main(list(argv))
    finally:
        for name in set(sys.modules) - before:
            del sys.modules[name]

    prompt = prompt_file.read_bytes() if prompt_file.exists() else None
    assert first is not None and b"an earlier, longer spec" in first
    assert prompt is not None and b"blind spec" in prompt and b"an earlier, longer spec" not in prompt
    assert not prompt.endswith(b"\n")
    assert b"### The step under judgement\n\n--fast-cmd\n" in prompt
    assert b"make unit" in prompt and b"tests/x.test.sh" in prompt
    assert str(link / "timed-test-run.sh").encode() in prompt
    assert b"AMBIENT-STEP-SENTINEL" not in prompt


@pytest.mark.parametrize("leaf_args", [None, ""])
def test_main_launches_the_verifier_leaf_through_supervise_with_the_default_flags_stdin_inherited_stderr_captured_and_starts_no_ported_helper_process(
        leaf_args, tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    if leaf_args is not None:
        monkeypatch.setenv("VERIFY_LEAF_ARGS", leaf_args)
    started = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in (args if isinstance(args, (list, tuple)) else [args])]
        started.append((words, kwargs.get("stdin"), kwargs.get("stderr")))
        name = os.path.basename(words[0])
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    for name in ("system", "fork", "posix_spawn", "posix_spawnp", "execv", "execvp", "execve"):
        if hasattr(os, name):
            monkeypatch.setattr(os, name, fake)
    verify = importlib.import_module("veri.verify")
    scripts = os.path.dirname(os.path.dirname(os.path.abspath(verify.__file__)))

    verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    write_ban_hooks = {"PreToolUse": [{"matcher": "Write|Edit|MultiEdit|NotebookEdit", "hooks": [
        {"type": "command",
         "command": shlex.join([sys.executable, os.path.join(scripts, "veri", "verifier_write_ban.py")])
         + " || exit 2"}]}]}
    supervised = [call for call in started if os.path.basename(call[0][0]) == "supervise.sh"]
    assert supervised == [([os.path.join(scripts, "supervise.sh"), "verify-green",
                            os.path.join(scripts, "run-leaf.sh"), ".tdd/verify-green.prompt",
                            "--permission-mode", "bypassPermissions",
                            "--settings", json.dumps({"hooks": write_ban_hooks})],
                           None, subprocess.PIPE)]
    forbidden = {"parse-verdict.sh", "leaf-role.sh", "leaf-model.sh"}
    assert [words for words, _, _ in started
            if os.path.basename(words[0]) in forbidden
            or os.path.basename(words[0]).startswith("python")] == []


def test_main_launches_the_leaf_with_a_relative_prompt_path_when_the_cwd_is_the_toplevel_6540(
        tmp_path, monkeypatch, fake_processes):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    prompt_paths = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "supervise.sh":
            prompt_paths.append(words[3])
            return subprocess.CompletedProcess(args, 0, GREEN.encode(), None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "green", "spec.md", "tests/x.test.sh"])

    assert (code, prompt_paths) == (0, [".tdd/verify-green.prompt"])


@pytest.mark.parametrize("phase", ["green", "pin"])
@pytest.mark.parametrize("leaf_out, expected", [
    (b"VERDICT: PASS\nthe whole\nreason\n\n", (0, b"the whole\nreason\n")),
    (b"VERDICT: REJECT\nthe whole\nreason", (1, b"the whole\nreason\n")),
    (b"VERDICT: PASS\n", (0, b"\n")),
    (b"VERDICT: REJECT\nnot \xff utf-8\n", (1, b"not \xff utf-8\n")),
    (b"no verdict here\nat all\n", (2, b"\n")),
])
def test_main_reads_the_verdict_from_supervises_stdout_and_prints_the_whole_reason_with_one_newline(
        phase, leaf_out, expected, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, leaf_out)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", *(["--step-green", "0123abc"] if phase == "refactor" else []),
                        phase, "spec.md", "tests/x.test.sh", *(["0123abc"] if phase == "refactor" else [])])

    assert (code, capfdbinary.readouterr().out) == expected


def test_main_drops_nul_bytes_from_the_leafs_output_so_a_verdict_carrying_them_is_read_as_the_same_verdict_without_them(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))

    answering_leaf(monkeypatch, fake_processes, "VER\x00DICT: REJ\x00ECT\nthe \x00whole\nreason\x00")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert (code, capfdbinary.readouterr().out) == (1, b"the whole\nreason\n")


@pytest.mark.parametrize("phase", ["green", "refactor"])
@pytest.mark.parametrize("leaf_out, word, reason_line", [
    (b"VERDICT: PASS\nfirst line\nsecond line\n", "PASS", "first line"),
    (b"VERDICT: REJECT\nwhy it fails\nmore\n", "REJECT", "why it fails"),
    (b"VERDICT: MAYBE\nundecided\n", "malformed", ""),
])
def test_main_appends_one_verdict_record_with_the_verdict_word_and_the_reasons_first_line_under_the_verifier_role(
        phase, leaf_out, word, reason_line, tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "5")
    answering_leaf(monkeypatch, fake_processes, leaf_out)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    verify.main([*BRANCH, "--fast-cmd", "make unit", *(["--step-green", "0123abc"] if phase == "refactor" else []),
                 phase, "spec.md", "tests/x.test.sh", *(["0123abc"] if phase == "refactor" else [])])

    assert events.records() == [
        record("verdict", "verdict=" + word, "reason=" + reason_line, issue="931", step="5", phase=phase)]


@pytest.mark.parametrize("verdict_lines, word, code", [
    ("VERDICT: REJECT\nREASON: the pass is not genuine\n", "REJECT", 1),
    ("VERDICT: PASS\nREASON: the pass is not genuine\n", "PASS", 0),
    ("VERDICT: MAYBE\nREASON: the pass is not genuine\n", "malformed", 2),
])
@pytest.mark.parametrize("check_line, check", [
    ("CHECK: 3\n", ["check=3"]), ("CHECK: 1\n", ["check=1"]), ("CHECK: 5\n", ["check=5"]),
    ("", []), ("CHECK: 0\n", []), ("CHECK: 6\n", []), ("CHECK: three\n", []), ("CHECK: 3 and 4\n", []),
    ("CHECK:\n", []), ("CHECK: 33\n", []),
])
def test_main_puts_a_check_from_1_to_5_on_a_green_verdict_event_and_none_for_an_absent_or_other_value_leaving_the_verdict_and_code_as_without_the_line(
        verdict_lines, word, code, check_line, check, tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "5")
    answering_leaf(monkeypatch, fake_processes, (check_line + verdict_lines).encode())
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    returned = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    reason = "" if word == "malformed" else "the pass is not genuine"
    assert (returned, events.records()) == (code, [
        record("verdict", "verdict=" + word, "reason=" + reason, *check, issue="931", step="5")])


def test_main_puts_no_check_on_a_refactor_verdict_event_whose_reply_names_one_6540(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "5")
    answering_leaf(monkeypatch, fake_processes, b"CHECK: 3\nVERDICT: REJECT\nREASON: the behaviour changed\n")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    returned = verify.main([*BRANCH, "--fast-cmd", "make unit", "--step-green", "0123abc",
                            "refactor", "spec.md", "tests/x.test.sh", "0123abc"])

    assert (returned, events.records()) == (1, [
        record("verdict", "verdict=REJECT", "reason=the behaviour changed", issue="931", step="5", phase="refactor")])


@pytest.mark.parametrize("leaf_out", [
    b"CHECK: 3\nVERDICT: REJECT\nREASON: the pass is not genuine\nsee the diff\n",
    b"VERDICT: REJECT\nCHECK: 3\nREASON: the pass is not genuine\nsee the diff\n",
    b"VERDICT: REJECT\nREASON: the pass is not genuine\n  CHECK: 7\nsee the diff\n",
    b"REASON: the pass is not genuine\nCHECK: 3\nsee the diff\nVERDICT: REJECT\n",
])
def test_main_prints_a_green_reason_holding_no_check_line_wherever_the_verifier_put_it(
        leaf_out, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, leaf_out)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    assert (code, capfdbinary.readouterr().out) == (1, b"the pass is not genuine\nsee the diff\n")


def test_main_launches_the_leaf_with_verify_leaf_args_words_split_on_whitespace_and_glob_expanded_in_the_working_directory(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    for name in ("b.flag", "a.flag", "c.other"):
        (tmp_path / name).write_text("")
    monkeypatch.setenv("VERIFY_LEAF_ARGS", "--one two\t*.flag\n nomatch-*.zz  --three")
    supervised = []
    answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine", supervised=supervised)
    verify = importlib.import_module("veri.verify")
    scripts = os.path.dirname(os.path.dirname(os.path.abspath(verify.__file__)))

    verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert supervised == [[os.path.join(scripts, "supervise.sh"), "verify-green",
                           os.path.join(scripts, "run-leaf.sh"), ".tdd/verify-green.prompt",
                           "--one", "two", "a.flag", "b.flag", "nomatch-*.zz", "--three"]]


CLASH = ("verify: VERIFY_LEAF_ARGS carries its own --model and a role model variable resolved"
         " '%s' — which one the leaf would run on is flag order; unset one of them\n")


WITH_MODEL = "--permission-mode bypassPermissions --model sonnet"


@pytest.mark.parametrize("leaf_args, models, expected_code, expected_err, launches", [
    (WITH_MODEL, {"VERI_MODEL_VERIFIER": "opus", "VERI_MODEL": "haiku"}, 2, CLASH % "opus", False),
    (WITH_MODEL, {"VERI_MODEL": "haiku"}, 2, CLASH % "haiku", False),
    (WITH_MODEL, {"VERI_MODEL_VERIFIER": "two words"}, 0,
     "leaf-model: model 'two words' contains whitespace (a model id or alias is one word)\n", True),
    (WITH_MODEL, {"VERI_MODEL_VERIFIER": "-n"}, 0, "", True),
    ("--permission-mode bypassPermissions", {"VERI_MODEL_VERIFIER": "opus"}, 0, "", True),
    (None, {"VERI_MODEL": "two words"}, 0, "", True),
])
def test_main_refuses_a_literal_model_word_in_verify_leaf_args_beside_a_resolved_role_model_before_the_builder_runs(
        leaf_args, models, expected_code, expected_err, launches, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    for name, value in models.items():
        monkeypatch.setenv(name, value)
    if leaf_args is not None:
        monkeypatch.setenv("VERIFY_LEAF_ARGS", leaf_args)
    started = []

    def fake(args, *_, **__):
        name = os.path.basename(str(args[0]))
        started.append(name)
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    if launches:
        assert_prompt_rendered()
    else:
        assert list((tmp_path / ".tdd").glob("verify-*.prompt")) == []

    captured = capfdbinary.readouterr()
    assert (code, captured.err.decode("utf-8"), "supervise.sh" in started) == (
        expected_code, expected_err, launches)
    if not launches:
        assert (captured.out, started) == (b"", [])


@pytest.mark.parametrize("effort", ["HIGH", " high", "high\n", "max "])
def test_4013_a_veri_effort_verifier_outside_the_five_levels_exits_2_naming_the_knob_and_the_levels_and_launches_nothing(
        effort, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_EFFORT_VERIFIER", effort)
    supervised = []
    answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine", supervised=supervised)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    err = capfdbinary.readouterr().err.decode("utf-8")
    assert (code, supervised, "VERI_EFFORT_VERIFIER" in err,
            all(level in err for level in ("low", "medium", "high", "xhigh", "max"))) == (2, [], True, True), err


def test_main_lets_a_literal_model_word_in_verify_leaf_args_stand_when_no_model_variable_is_set(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERIFY_LEAF_ARGS", "--model x")
    supervised = []
    answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine", supervised=supervised)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.err, [words[-2:] for words in supervised]) == (0, b"", [["--model", "x"]])


@pytest.mark.parametrize("leaf_args", [None, "--permission-mode bypassPermissions"])
@pytest.mark.parametrize("effort, expected", [(None, []), ("", []), ("high", ["--effort", "high"]),
                                              ("low", ["--effort", "low"])])
def test_4013_a_verifier_leaf_carries_effort_and_veri_effort_verifiers_value_only_when_it_is_set_and_not_empty(
        effort, expected, leaf_args, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    if effort is not None:
        monkeypatch.setenv("VERI_EFFORT_VERIFIER", effort)
    if leaf_args is not None:
        monkeypatch.setenv("VERIFY_LEAF_ARGS", leaf_args)
    supervised = []
    answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine", supervised=supervised)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    efforts = [words[words.index("--effort"):words.index("--effort") + 2] if "--effort" in words else []
               for words in supervised]
    assert (code, supervised[0][1], efforts) == (0, "verify-green", [expected])


@pytest.mark.parametrize("effort, leaf_args, refused", [
    ("high", "--permission-mode bypassPermissions --effort low", True),
    ("high", "--effort", True),
    ("high", "--permission-mode bypassPermissions --effort=low", True),
    ("", "--effort=low", False),
    ("", "--effort low", False),
    (None, "--effort low", False),
    ("high", "--permission-mode bypassPermissions", False),
])
def test_4013_verify_leaf_args_carrying_effort_beside_a_set_veri_effort_verifier_exits_2_naming_both_and_launches_nothing(
        effort, leaf_args, refused, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    if effort is not None:
        monkeypatch.setenv("VERI_EFFORT_VERIFIER", effort)
    monkeypatch.setenv("VERIFY_LEAF_ARGS", leaf_args)
    supervised = []
    answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine", supervised=supervised)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    err = capfdbinary.readouterr().err.decode("utf-8")
    if refused:
        assert (code, len(err.splitlines()), "VERIFY_LEAF_ARGS" in err, "--effort" in err,
                "VERI_EFFORT_VERIFIER" in err, supervised) == (2, 1, True, True, True, [])
    else:
        assert (code, err, len(supervised)) == (0, "", 1)


def test_main_still_refuses_a_literal_model_word_in_verify_leaf_args_when_veri_model_verifier_is_also_set(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_MODEL_VERIFIER", "opus")
    monkeypatch.setenv("VERIFY_LEAF_ARGS", "--model x")
    started = []

    def fake(args, *_, **__):
        started.append(os.path.basename(str(args[0])))
        return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "green", "spec.md", "tests/x.test.sh"])

    captured = capfdbinary.readouterr()
    assert (code, captured.err.decode("utf-8"), captured.out, started) == (2, CLASH % "opus", b"", [])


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


NO_VERDICT = b"I looked around and have no opinion\n"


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


def test_main_snapshots_the_tree_through_a_temporary_index_and_head_around_the_launch_and_returns_2_naming_the_changed_paths_then_head_with_no_verdict_event_or_preservation(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_STEP", "2")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    order = []
    updated = []
    indexes = []
    diffed = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in args]
        env = dict(kwargs.get("env") or os.environ)
        if os.path.basename(words[0]) == "env":
            words = words[1:]
            while words and "=" in words[0]:
                key, _, value = words.pop(0).partition("=")
                env[key] = value
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            order.append(verb)
            if verb == "update-ref":
                updated.append(words[2])
            if verb in ("add", "write-tree"):
                indexes.append((verb, env.get("GIT_INDEX_FILE")))
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[order.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[order.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                diffed.append(words[2:])
                return subprocess.CompletedProcess(args, 0, b"src.txt\0new.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        order.append(name)
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: REJECT\nbad\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out) == (
        2, "verifier leaf modified the repository — verdict not accepted"
           " (see .tdd/verify-green.log); changed:\nsrc.txt\nnew.txt\nHEAD\n".encode())
    launch = order.index("supervise.sh")
    assert [v for v in order[:launch] if v in ("add", "write-tree", "rev-parse")] == [
        "add", "write-tree", "rev-parse"]
    assert [v for v in order[launch:] if v in ("add", "write-tree", "rev-parse")][:3] == [
        "add", "write-tree", "rev-parse"]
    assert diffed == [["-r", "-z", "--name-only", "--no-commit-id", "a" * 40, "b" * 40]]
    snapshots = indexes[:4]
    assert all(index and not pathlib.Path(index).is_relative_to(tmp_path) for _, index in snapshots)
    assert (snapshots[0][1] == snapshots[1][1], snapshots[2][1] == snapshots[3][1]) == (True, True)
    assert ([r for r in updated if r.startswith("refs/veri/attempts/")], events.records()) == ([], [])


@pytest.mark.parametrize("failing", ["add", "git-missing", "write-tree", "diff-tree"])
def test_main_takes_a_git_call_that_fails_as_no_snapshot_or_no_change_whatever_it_printed_and_returns_the_verdict(
        failing, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if failing == "git-missing":
                raise FileNotFoundError(2, "No such file or directory", "git")
            code = 128 if verb == failing else 0
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, code, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, code, b"src.txt\n", b"")
            return subprocess.CompletedProcess(args, code, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    no_snapshot = failing in ("add", "git-missing", "write-tree")
    assert (code, captured.out, "diff-tree" in verbs, "write-tree" in verbs) == (
        0, b"fine\n", not no_snapshot, failing in ("write-tree", "diff-tree"))


@pytest.mark.parametrize("head_moved", [True, False])
def test_main_restores_a_modified_tree_through_a_fresh_temporary_index_and_a_moved_head_with_update_ref(
        head_moved, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", (b"2" if head_moved else b"1") * 40 + b"\n"]
    verbs = []
    indexes = []
    restored = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in args]
        env = dict(kwargs.get("env") or os.environ)
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb in ("add", "write-tree", "read-tree"):
                indexes.append((verb, env.get("GIT_INDEX_FILE")))
            if verb in ("read-tree", "update-ref"):
                restored.append(words[1:])
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    capfdbinary.readouterr()
    expected = [["read-tree", "-u", "--reset", "a" * 40]]
    if head_moved:
        expected.append(["update-ref", "HEAD", "1" * 40])
    assert (code, restored) == (2, expected)
    snapshot_indexes = {index for verb, index in indexes if verb == "write-tree"}
    read_tree_index = [index for verb, index in indexes if verb == "read-tree"][0]
    assert read_tree_index and read_tree_index not in snapshot_indexes
    assert not pathlib.Path(read_tree_index).is_relative_to(tmp_path)


def test_main_runs_the_tamper_check_after_a_relaunchs_launch_and_refuses_a_relaunched_leaf_that_modified_the_repository(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    trees = [b"a" * 40 + b"\n", b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    leaf_outs = [b"no verdict here\n", b"VERDICT: PASS\nfine\n"]
    supervised = []
    writes = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            if verb == "write-tree":
                writes.append(verb)
                return subprocess.CompletedProcess(args, 0, trees[min(len(writes), 3) - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                out = b"src.txt\0" if words[-2] != words[-1] else b""
                return subprocess.CompletedProcess(args, 0, out, b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            supervised.append(words)
            return subprocess.CompletedProcess(args, 0, leaf_outs[len(supervised) - 1], None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, len(supervised), captured.out, events.records()) == (
        2, 2, "verifier leaf modified the repository — verdict not accepted"
              " (see .tdd/verify-green.log); changed:\nsrc.txt\n".encode(),
        [record("relaunch", "cause=no-verdict")])


@pytest.mark.parametrize("where", ["not-a-repository", "git-missing", "add-fails"])
def test_main_outside_a_repository_without_git_or_with_a_failing_add_takes_no_snapshot_runs_no_tamper_check_or_preservation_and_returns_the_verdict(
        where, tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_STEP", "2")
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if where == "git-missing":
                raise FileNotFoundError(2, "No such file or directory", "git")
            if where == "not-a-repository" or verb == "add":
                return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, b"a" * 40 + b"\n", b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: REJECT\nbad\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out) == (1, b"bad\n")
    assert [v for v in verbs if v in ("write-tree", "diff-tree", "read-tree", "update-ref")] == []
    assert events.records() == [record("verdict", "verdict=REJECT", "reason=bad", issue="7", step="2")]


def test_4221_main_names_on_the_verdict_event_the_tree_the_guard_took_before_the_leaf_it_judged(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_STEP", "2")

    def fake(args, *_, **__):
        words = [w for w in (str(a) for a in args) if os.path.basename(w) != "env" and "=" not in w]
        name = os.path.basename(words[0])
        if name == "git" and words[1] == "write-tree":
            return subprocess.CompletedProcess(args, 0, b"c" * 40 + b"\n", b"")
        if name == "git" and words[1] == "rev-parse":
            return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    assert (code, events.records()) == (
        0, [record("verdict", "verdict=PASS", "reason=fine", "tree=" + "c" * 40, issue="7", step="2")])


def test_main_in_a_repository_with_no_commit_reports_a_leaf_that_commits_as_head_and_makes_no_update_ref_call(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    heads = [subprocess.CompletedProcess([], 128, b"", b"fatal: Needed a single revision\n"),
             subprocess.CompletedProcess([], 0, b"2" * 40 + b"\n", b"")]
    reads = []
    updated = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            if verb == "update-ref":
                updated.append(words[1:])
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, b"a" * 40 + b"\n", b"")
            if verb == "rev-parse":
                reads.append(verb)
                return heads[min(len(reads), 2) - 1]
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out, updated) == (
        2, "verifier leaf modified the repository — verdict not accepted"
           " (see .tdd/verify-green.log); changed:\nHEAD\n".encode(), [])


def test_main_returns_2_with_no_traceback_when_the_update_ref_restoring_head_fails_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            if verb == "update-ref":
                return subprocess.CompletedProcess(args, 128, None, None)
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert ("update-ref" in verbs, code, b"Traceback" in captured.err) == (True, 2, False)


def test_main_returns_2_not_1_when_the_update_ref_restoring_head_exits_1_1183(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            if verb == "update-ref":
                return subprocess.CompletedProcess(args, 1, None, None)
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    assert ("update-ref" in verbs, code) == (True, 2)


def test_main_returns_2_with_no_traceback_when_git_cannot_be_started_to_restore_head_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            if verb == "update-ref":
                raise FileNotFoundError(2, "No such file or directory", "git")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    raised = None
    try:
        code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    except OSError as error:
        code, raised = None, type(error).__name__

    captured = capfdbinary.readouterr()
    assert ("update-ref" in verbs, code, raised, b"Traceback" in captured.err) == (True, 2, None, False)


@pytest.mark.parametrize("before, after", [(b"[user]\n\tname = op\n", b"[user]\n\tname = leaf\n"),
                                           (None, b"[user]\n\tname = leaf\n"),
                                           (b"[user]\n\tname = op\n", None)])
def test_main_returns_2_naming_home_gitconfig_when_the_leaf_changed_created_or_deleted_it_and_restores_nothing(
        before, after, tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    if before is not None:
        gitconfig.write_bytes(before)
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "7")
    started = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        started.append(" ".join(words) if name == "git" else name)
        if name == "git":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
        if name == "supervise.sh":
            if after is None:
                gitconfig.unlink()
            else:
                gitconfig.write_bytes(after)
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    left = gitconfig.read_bytes() if gitconfig.exists() else None
    assert (code, captured.out) == (
        2, ("verifier leaf modified the operator's global git config — verdict not accepted"
            " (see .tdd/verify-green.log); changed:\n%s\n" % os.path.join(str(home), ".gitconfig")).encode())
    assert (left, events.records(), any(" update-ref refs/veri/attempts/" in w for w in started)) == (after, [], False)


def test_main_reports_a_leaf_that_changed_both_the_repository_and_home_gitconfig_for_the_repository_only(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    writes = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            if verb == "write-tree":
                writes.append(verb)
                return subprocess.CompletedProcess(args, 0, trees[min(len(writes), 2) - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            gitconfig.write_bytes(b"[user]\n\tname = leaf\n")
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out) == (
        2, "verifier leaf modified the repository — verdict not accepted"
           " (see .tdd/verify-green.log); changed:\nsrc.txt\n".encode())


def test_main_returns_2_before_any_leaf_launches_when_reading_home_gitconfig_a_regular_file_raises_oserror_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    launched = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine\n")
    real_open = open

    def unreadable(path, *args, **kwargs):
        if os.fspath(path) == str(gitconfig):
            raise PermissionError(13, "Permission denied", os.fspath(path))
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", unreadable)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out, launched) == (2, b"", [])


def test_main_returning_2_because_reading_home_gitconfig_raised_oserror_names_that_path_on_stderr_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    answering_leaf(monkeypatch, fake_processes, b"")
    real_open = open

    def unreadable(path, *args, **kwargs):
        if os.fspath(path) == str(gitconfig):
            raise PermissionError(13, "Permission denied", os.fspath(path))
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", unreadable)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err) == (2, True)


def test_main_returns_2_naming_home_gitconfig_on_stderr_without_launching_a_leaf_when_it_is_a_directory_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    gitconfig = home / ".gitconfig"
    gitconfig.mkdir()
    launched = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine\n")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err, b"Traceback" in captured.err,
            launched) == (2, True, False, [])


def test_main_returns_2_naming_home_gitconfig_on_stderr_when_the_leaf_left_it_a_directory_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
        if name == "supervise.sh":
            gitconfig.unlink()
            gitconfig.mkdir()
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err, b"Traceback" in captured.err) == (2, True, False)


def test_main_returns_2_naming_home_gitconfig_on_stderr_when_the_leaf_left_it_unreadable_1183(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    gitconfig = home / ".gitconfig"
    gitconfig.write_bytes(b"[user]\n\tname = op\n")
    leaf_ran = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
        if name == "supervise.sh":
            leaf_ran.append(name)
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    real_open = open

    def unreadable_after_the_leaf(path, *args, **kwargs):
        if leaf_ran and os.fspath(path) == str(gitconfig):
            raise PermissionError(13, "Permission denied", os.fspath(path))
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", unreadable_after_the_leaf)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, str(gitconfig).encode() in captured.err, b"Traceback" in captured.err,
            leaf_ran) == (2, True, False, ["supervise.sh"])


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


def test_main_writes_every_line_it_prints_the_em_dash_in_its_refusals_included_as_utf8_bytes_under_lc_all_c(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("LC_ALL", "C")
    answer = {}

    def fake(args, *_, **__):
        name = os.path.basename(str(args[0]))
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, answer["code"], answer["out"], None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    def run(code, out, env):
        answer.update(code=code, out=out)
        stdout, stderr = io.BytesIO(), io.BytesIO()
        with monkeypatch.context() as scoped:
            for variable, value in env.items():
                scoped.setenv(variable, value)
            scoped.setattr(sys, "stdout", io.TextIOWrapper(stdout, encoding="ascii", write_through=True))
            scoped.setattr(sys, "stderr", io.TextIOWrapper(stderr, encoding="ascii", write_through=True))
            try:
                status = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
            except Exception as error:
                status = type(error).__name__
            return status, stdout.getvalue(), stderr.getvalue()

    seen = [run(2, b"", {}),
            run(0, b"", {"VERIFY_LEAF_ARGS": "--model x", "VERI_MODEL_VERIFIER": "sonnet"}),
            run(0, "VERDICT: PASS\nfine — ok\n".encode(), {})]

    assert seen == [
        (2, "verifier leaf killed-stuck — no verdict rendered (see .tdd/verify-green.log)\n".encode(), b""),
        (2, b"", ("verify: VERIFY_LEAF_ARGS carries its own --model and a role model variable resolved"
                  " 'sonnet' — which one the leaf would run on is flag order; unset one of them\n").encode()),
        (0, "fine — ok\n".encode(), b""),
    ]


def test_launched_reply_strips_only_trailing_newlines_from_the_prompt_it_writes_6540(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, GREEN)
    verify = importlib.import_module("veri.verify")

    verify.launched_reply("verify-green", b"the prompt \t\r\n\n", [])

    assert (tmp_path / ".tdd" / "verify-green.prompt").read_bytes() == b"the prompt \t\r"


def test_launched_reply_says_the_tree_before_the_leaf_could_not_be_read_and_launches_nothing_6540(
        tmp_path, monkeypatch, fake_processes, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    launched = answering_leaf(monkeypatch, fake_processes, GREEN)
    verify = importlib.import_module("veri.verify")
    monkeypatch.setattr(verify.leaf_tree_guard, "snapshot",
                        lambda: verify.leaf_tree_guard.Unreadable("Permission denied"))

    code = verify.launched_reply("verify-green", b"the prompt", [])

    assert (code, capsys.readouterr().err, launched) == (
        2, "verify: could not read the tree before the verify-green leaf; its verdict is not accepted\n", [])


def build_prompt(words, monkeypatch):
    built, captured = io.BytesIO(), sys.stdout
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(built, write_through=True))
    pinned = (["--branch-base", FAKE_BASE] if ("pin" in words or "surround" in words) and "--branch-base" not in words
              else [])
    code = importlib.import_module("veri.build_verify_prompt").main([*pinned, *words])
    monkeypatch.setattr(sys, "stdout", captured)
    return code, built.getvalue()


FAKE_BASE = "3f9a1c0d5e7b4a2896fd01c3b5e7a9d2c4f60812"


SPEC = "slugify must lowercase the title and join words with hyphens."


def answering_leaf(monkeypatch, fake_processes, *leaf_outs, supervised=None):
    """Fake the verifier's processes: supervise.sh answers <leaf_outs> in turn, git merge-base FAKE_BASE, git ls-files
    every file under the cwd (a pin's test ids name tracked files), any other git 128."""
    launches = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in args]
        name = os.path.basename(words[0])
        if name == "git" and "ls-files" in words:
            root = kwargs.get("cwd") or os.getcwd()
            names = sorted(os.path.relpath(os.path.join(top, file), root) for top, _, files in os.walk(root) for file in files)
            return subprocess.CompletedProcess(args, 0, "".join(n + "\0" for n in names).encode(), None)
        if name == "supervise.sh":
            launches.append((words[1], pathlib.Path(words[3]).read_text()))
            if supervised is not None:
                supervised.append(words)
            out = leaf_outs[min(len(launches), len(leaf_outs)) - 1]
            return subprocess.CompletedProcess(args, 0, out if isinstance(out, bytes) else (out + "\n").encode(), None)
        if name == "git" and "merge-base" in words:
            return subprocess.CompletedProcess(args, 0, (FAKE_BASE + "\n").encode(), None)
        return subprocess.CompletedProcess(args, 128 if name == "git" else 0, b"", None)

    through_fixture(fake_processes, fake)
    return launches


FAST = ["--fast-cmd", "make unit"]


WAITING = "Waiting for the background `make test` run to complete before rendering a verdict."


GREEN_REASON = "Target test and full suite are green."


GREEN = "VERDICT: PASS\nREASON: " + GREEN_REASON


FLAG_STEP = "FLAG-STEP slugify joins words with hyphens"


AMBIENT_STEP = "AMBIENT-STEP-must-not-appear"


@pytest.mark.parametrize("flags, phase, fourth, leaf_out, expected_code, launches, present, absent", [
    pytest.param(FAST, "green", "test_lowercases", WAITING, 2, 2, [SPEC], [], id="relaunch-byte-identical"),
    pytest.param([*FAST, "--step-green", "0123abc"], "refactor", "0123abc", GREEN, 0, 1, ["git diff 0123abc..HEAD"], [], id="refactor-base-sha"),
    pytest.param(["--step", FLAG_STEP, *FAST], "green", "test_lowercases", GREEN, 0, 1, [FLAG_STEP],
                 [AMBIENT_STEP], id="step-flag-not-ambient"),
    *[pytest.param([*(FAST if phase in ("green", "refactor") else []),
                    *(["--step-green", "0123abc"] if phase == "refactor" else [])], phase,
                   {"refactor": "0123abc", "pin": "tests/test_slugify.py::test_lowercases"}.get(phase, "test_lowercases"),
                   GREEN, 0, 1, [SPEC, "VERDICT:"], [], id="no-step-" + phase) for phase in ("red", "green", "refactor", "pin", "surround")],
])
def test_verify_sh_hands_every_launch_the_builders_own_prompt_for_its_arguments_carrying_base_sha_and_step_flag_not_ambient_veri_step_with_no_unfilled_placeholder(
        flags, phase, fourth, leaf_out, expected_code, launches, present, absent, run_cli, tmp_path, monkeypatch, fake_processes):
    monkeypatch.setenv("VERI_STEP", AMBIENT_STEP)
    (tmp_path / "spec.md").write_text(SPEC)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_slugify.py").write_text("def test_lowercases():\n    pass\n")
    argv = [*BRANCH, *flags, phase, str(tmp_path / "spec.md"), "tests/test_slugify.py", fourth]
    launched = answering_leaf(monkeypatch, fake_processes, leaf_out)
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, argv, env={"HOME": str(tmp_path)}, cwd=tmp_path)

    expected = build_prompt(argv, monkeypatch)[1].decode().rstrip("\n")
    assert (code, [prompt for _, prompt in launched]) == (expected_code, [expected] * launches)
    assert [text for text in present if text not in expected] == []
    assert [text for text in absent if text in expected] == []
    assert re.findall(r"\{\{[A-Z_]*\}\}", expected) == []


def test_3104_verify_sh_hands_supersede_base_to_the_diff_prompt_so_the_leaf_judges_only_git_diff_of_that_sha(
        run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    sha = "abcdef1234567"
    argv = ["--step", FLAG_STEP, "--fast-cmd", "make unit", "--supersede-base", sha,
            "--branch-base", "0123abc", "diff", str(tmp_path / "spec.md"), "0123abd"]
    launched = answering_leaf(monkeypatch, fake_processes, GREEN)
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, argv, env={"HOME": str(tmp_path)}, cwd=tmp_path)

    prompts = [" ".join(prompt.split()) for _, prompt in launched]
    assert code == 0
    assert len(prompts) == 1
    assert f"git diff {sha}" in prompts[0]


def test_verify_sh_hands_frozen_edit_to_the_diff_prompt_so_the_leaf_judges_the_snapshot_pair_4730(
        run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    sha = "abcdef1234567"
    argv = ["--step", FLAG_STEP, "--fast-cmd", "make unit", "--frozen-edit", sha,
            "--branch-base", "0123abc", "diff", str(tmp_path / "spec.md"), "0123abd"]
    launched = answering_leaf(monkeypatch, fake_processes, GREEN)
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, argv, env={"HOME": str(tmp_path)}, cwd=tmp_path)

    prompts = [" ".join(prompt.split()) for _, prompt in launched]
    assert (code, [name for name, _ in launched]) == (0, ["verify-diff"])
    assert f"git diff {sha}~1 {sha}" in prompts[0]
    assert "when verify-red judged it" in prompts[0]


def test_verify_sh_refuses_missing_test_as_an_unknown_argument_with_exit_2_and_launches_no_verifier_5344(
        run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_slugify.py").write_text("def test_lowercases():\n    pass\n")
    argv = ["--step", FLAG_STEP, "--branch-base", "0123abc", "--missing-test", "MISSING_TEST: slugify drops ampersands",
            "pin", str(tmp_path / "spec.md"), "tests/test_slugify.py::test_lowercases"]
    launched = answering_leaf(monkeypatch, fake_processes, GREEN)
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, argv, env={"HOME": str(tmp_path)}, cwd=tmp_path)

    assert (code, launched) == (2, [])


def test_4544_verify_sh_hands_step_green_to_the_refactor_prompt_as_the_steps_green_commit_not_the_base_sha(
        run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    green = "abcdef1234567"
    argv = [*BRANCH, *FAST, "--step-green", green, "refactor", str(tmp_path / "spec.md"), "tests/test_slugify.py",
            "0123abc"]
    launched = answering_leaf(monkeypatch, fake_processes, GREEN)
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, argv, env={"HOME": str(tmp_path)}, cwd=tmp_path)

    prompts = [" ".join(prompt.split()) for _, prompt in launched]
    assert (code, len(prompts)) == (0, 1)
    assert f"the step's green commit is `{green}`" in prompts[0]


def test_3104_verify_sh_names_the_leaf_verify_diff_when_supersede_base_precedes_the_diff_phase(
        run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    argv = ["--step", FLAG_STEP, "--fast-cmd", "make unit", "--supersede-base", "abcdef1234567", "--branch-base", "0123abc", "diff", str(tmp_path / "spec.md"), "0123abd"]
    launched = answering_leaf(monkeypatch, fake_processes, GREEN)
    verify = importlib.import_module("veri.verify")

    run_cli(verify, argv, env={"HOME": str(tmp_path)}, cwd=tmp_path)

    assert [name for name, _ in launched] == ["verify-diff"]


DIFF_STEP = "DIFF-STEP the old cases are gone"


DIFF = ["--step", DIFF_STEP, *FAST, "--branch-base", "0123abc", "diff", "{spec}", "0123abc"]


REBASE = [*BRANCH, "rebase", "{spec}", "0123abc", "4567def"]


NO_STEP = "build-verify-prompt: diff needs --step '<STEP>'"


NON_HEX = "build-verify-prompt: diff needs <step-base-sha> as 7-40 lowercase hex characters, got 'not-a-sha'"


TOO_MANY = "build-verify-prompt: too many arguments"


STEP_VALUE = "verify: --step needs a value"


DIFF_NO_BASE = ["--step", DIFF_STEP, *FAST, "diff", "{spec}", "0123abc"]


@pytest.mark.parametrize("entry", ["verify", "run_verdict"])
@pytest.mark.parametrize("argv, named", [
    pytest.param(DIFF_NO_BASE, "--branch-base", id="missing"),
    pytest.param(["--branch-base", "", *DIFF_NO_BASE], "--branch-base", id="empty"),
    *[pytest.param(["--branch-base", value, *DIFF_NO_BASE], "--branch-base", id="not-hex-" + label)
      for label, value in (("HEAD", "HEAD"), ("short", "abc"), ("uppercase", "0123ABC"))],
    pytest.param([*DIFF, "4567def"], "<spec-file> <step-base-sha>", id="third-positional"),
])
def test_4376_the_diff_verifier_with_branch_base_missing_or_malformed_or_a_third_positional_exits_2_naming_it_before_any_prompt_or_leaf(
        entry, argv, named, run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    argv = [word.format(spec=tmp_path / "spec.md") for word in argv]
    verify = importlib.import_module("veri.verify")
    launches = answering_leaf(monkeypatch, fake_processes, GREEN)

    def exec_verify(path, words):
        raise SystemExit(verify.main(list(words[1:])))

    monkeypatch.setattr(os, "execv", exec_verify)
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    code, _, err = run_cli(importlib.import_module("veri." + entry), argv, env={"HOME": str(tmp_path)}, cwd=tmp_path)

    first = err.splitlines()[0] if err else ""
    assert (code, named in first, launches, sorted((tmp_path / ".tdd").glob("*.prompt"))) == (2, True, [], []), err


@pytest.mark.parametrize("entry, argv, leaf_out, expected", [
    pytest.param("run_verdict", REBASE, "VERDICT: PASS\nREASON: both sides kept.",
                 (0, None, ["verify-rebase"], []), id="rebase-pass"),
    pytest.param("run_verdict", REBASE, "VERDICT: REJECT\nREASON: the onto side is dropped.",
                 (1, None, ["verify-rebase"], []), id="rebase-reject"),
    pytest.param("run_verdict", REBASE, "VERDICT: MAYBE\nREASON: might be fine.",
                 (2, None, ["verify-rebase"], []), id="rebase-malformed"),
    *[pytest.param(entry, DIFF, text, (code, None, ["verify-diff"], ["git diff 0123abc..HEAD", DIFF_STEP, SPEC]),
                   id="diff-%s-%s" % (word, entry))
      for entry in ("verify", "run_verdict")
      for word, text, code in (("pass", "VERDICT: PASS\nREASON: the diff removes the cases.", 0),
                               ("reject", "VERDICT: REJECT\nREASON: the diff leaves a case behind.", 1))],
    *[pytest.param(entry, argv, GREEN, (2, message, [], []), id="%s-%s" % (label, entry))
      for entry in ("verify", "run_verdict")
      for label, argv, message in (
          ("no-step", [*FAST, "--branch-base", "0123abc", "diff", "{spec}", "0123abc"], NO_STEP),
          ("non-hex", ["--step", DIFF_STEP, *FAST, "--branch-base", "0123abc", "diff", "{spec}", "not-a-sha"], NON_HEX),
          ("extra", [*DIFF, "extra", "extra"], TOO_MANY))],
    pytest.param("verify", ["--step", "", *BRANCH, "red", "{spec}", "tests/test_slugify.py", "test_lowercases"], GREEN,
                 (2, STEP_VALUE, [], []), id="empty-step"),
    pytest.param("verify", ["--step"], GREEN, (2, STEP_VALUE, [], []), id="trailing-step"),
])
def test_verify_sh_and_run_verdict_sh_answer_a_rebase_or_diff_verdict_from_one_leaf_named_for_the_phase_and_refuse_a_bad_step_sha_or_extra_argument_with_exit_2_the_named_checks_message_first_and_no_leaf(
        entry, argv, leaf_out, expected, run_cli, tmp_path, monkeypatch, fake_processes):
    (tmp_path / "spec.md").write_text(SPEC)
    argv = [word.format(spec=tmp_path / "spec.md") for word in argv]
    verify = importlib.import_module("veri.verify")
    launches = answering_leaf(monkeypatch, fake_processes, leaf_out)

    def exec_verify(path, words):
        assert os.path.basename(path) == "verify.sh"
        raise SystemExit(verify.main(list(words[1:])))

    monkeypatch.setattr(os, "execv", exec_verify)
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    code, _, err = run_cli(importlib.import_module("veri." + entry), argv,
                           env={"HOME": str(tmp_path)}, cwd=tmp_path)

    want_code, want_first, want_leaves, present = expected
    first = err.splitlines()[0] if err else ""
    assert (code, first if want_first is not None else None, [leaf for leaf, _ in launches]) == (
        want_code, want_first, want_leaves)
    assert [text for text in present for _, prompt in launches if text not in prompt] == []


def test_4472_the_argv_verify_branch_launches_run_verdict_with_passes_verifys_argument_parsing_and_reaches_the_leaf(
        tmp_path, monkeypatch, run_cli, fake_processes):
    """verify_branch.launch hands run-verdict.sh, which passes argv to verify.sh unexamined, `branch <spec>` with no
    <test-path>; run #4698 bailed when verify.main refused that arity with its usage line, exit 2."""
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    base = "abc1234def5678"
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("the behavior spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    launched = []

    def launch(where, wt_, name, command, *args, env, out, err, clear=()):
        launched.append((command, list(args)))

    monkeypatch.setattr(fused, "launch", launch)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert [command for command, _ in launched] == ["run-verdict.sh"]

    (tmp_path / ".git").rmdir()  # no git tree around the verifier, so the builder reads nothing at the fake base
    monkeypatch.chdir(wt)
    leaves = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nthe branch holds")
    verify = importlib.import_module("veri.verify")
    code = verify.main(launched[0][1])

    assert (code, [name for name, _ in leaves]) == (0, ["verify-branch"])
    assert "the behavior spec" in leaves[0][1]




def test_deleted_cases_reads_one_listing_per_commit_and_each_distinct_test_blob_once_in_one_batched_read_6399(fake_processes):
    a_base = "def test_keeps():\n    pass\n"
    a_step = a_base + "\n\ndef test_dropped_6399():\n    assert 3 == 3\n"
    b = "def test_other():\n    assert 1 == 1\n"
    blobs = {"a1" * 20: a_base, "a2" * 20: a_step, "b1" * 20: b, "d1" * 20: "no cases here\n"}
    trees = {
        "ba5e001": {"README.md": "d1" * 20, "tests/test_a.py": "a1" * 20, "tests/test_b.py": "b1" * 20},
        "57e9002": {"README.md": "d1" * 20, "tests/test_a.py": "a2" * 20, "tests/test_b.py": "b1" * 20,
                    "tests/test_c.py": "b1" * 20},
        "71b0003": {"README.md": "d1" * 20, "tests/test_a.py": "a1" * 20, "tests/test_b.py": "b1" * 20,
                    "tests/test_c.py": "b1" * 20},
    }
    asked = []

    def listing(line, **_):
        words = line.split()
        tree = trees[words[-1]]
        if "--name-only" in words:
            return 0, "".join(path + "\0" for path in tree), ""
        return 0, "".join("100644 blob %s\t%s\0" % (oid, path) for path, oid in tree.items()), ""

    def batch(line, input=b"", **_):
        out = b""
        for wanted in input.decode().splitlines():
            commit, colon, path = wanted.partition(":")
            oid = trees[commit][path] if colon else wanted
            asked.append(oid)
            content = blobs[oid].encode()
            out += b"%s blob %d\n%s\n" % (oid.encode(), len(content), content)
        return 0, out, ""

    calls = fake_processes.answers({"git ls-tree": listing, "git cat-file --batch": batch})
    verify = importlib.import_module("veri.verify")

    deleted = verify.case_deletions.deleted_cases("ba5e001", "57e9002", "71b0003")

    assert deleted == [("tests/test_a.py", "test_dropped_6399")]
    assert sorted((argv[1], argv[-1]) for argv in calls.argvs if argv[1] == "ls-tree") == [
        ("ls-tree", "57e9002"), ("ls-tree", "71b0003"), ("ls-tree", "ba5e001")]
    assert [argv[1] for argv in calls.argvs if argv[1] != "ls-tree"] == ["cat-file"]
    assert sorted(asked) == ["a1" * 20, "a2" * 20, "b1" * 20]


def test_deleted_cases_answers_over_a_listing_holding_a_file_name_that_is_not_utf8_6399(fake_processes):
    kept = "def test_keeps():\n    pass\n"
    blobs = {"a1" * 20: kept, "a2" * 20: kept + "\n\ndef test_dropped_6399():\n    assert 3 == 3\n"}
    trees = {"ba5e001": "a1" * 20, "57e9002": "a2" * 20, "71b0003": "a1" * 20, "71b0004": "a2" * 20}

    def listing(line, **_):
        oid = trees[line.split()[-1]].encode()
        return 0, (b"100644 blob " + b"d1" * 20 + b"\ttests/caf\351.txt\0"
                   + b"100644 blob " + oid + b"\ttests/test_a.py\0"), ""

    def batch(line, input=b"", **_):
        out = b""
        for oid in input.decode().splitlines():
            content = blobs[oid].encode()
            out += b"%s blob %d\n%s\n" % (oid.encode(), len(content), content)
        return 0, out, ""

    fake_processes.answers({"git ls-tree": listing, "git cat-file --batch": batch})
    verify = importlib.import_module("veri.verify")

    none_deleted = verify.case_deletions.deleted_cases("ba5e001", "57e9002", "71b0004")
    one_deleted = verify.case_deletions.deleted_cases("ba5e001", "57e9002", "71b0003")

    assert (none_deleted, one_deleted) == ([], [("tests/test_a.py", "test_dropped_6399")])


def test_main_test_change_over_three_ids_launches_one_verify_test_change_leaf_and_journals_its_verdict_6483(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "5")
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nevery check is kept")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("{{TEST_CHANGES}}\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(verify.build_verify_prompt, "PROMPTS", str(prompts))
    monkeypatch.setattr(verify.build_verify_prompt, "test_change", lambda ids: "\n".join(ids).encode())
    ids = ["tests/x.py::test_one", "tests/x.py::test_two", "tests/x.py::test_three"]

    code = verify.main([*BRANCH, "test-change", "spec.md", *ids])

    assert (code, [(leaf, [i for i in ids if i in prompt]) for leaf, prompt in launches], events.records()) == (
        0, [("verify-test-change", ids)],
        [record("verdict", "verdict=PASS", "reason=every check is kept", issue="931", step="5", phase="test-change")])


def test_main_test_change_over_six_ids_launches_one_leaf_naming_all_six_6483(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nevery check is kept")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("{{TEST_CHANGES}}\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(verify.build_verify_prompt, "PROMPTS", str(prompts))
    monkeypatch.setattr(verify.build_verify_prompt, "test_change", lambda ids: "\n".join(ids).encode())
    ids = [f"tests/x.py::test_case_{n}" for n in range(1, 7)]

    code = verify.main([*BRANCH, "test-change", "spec.md", *ids])

    assert (code, [(leaf, [i for i in ids if i in prompt]) for leaf, prompt in launches]) == (
        0, [("verify-test-change", ids)])


GATE_REFUSES = (b"verify: git status failed (exit 128), so whether the tree holds uncommitted changes to tracked files"
                b" is unknown\n")


@pytest.mark.parametrize("argv, env, gitconfig_is_a_directory, expected_err", [
    pytest.param(["--step", ""], {}, False, b"verify: --step needs a value\n<usage>\n", id="no-value-before-too-few"),
    pytest.param(["green", "spec.md"], {}, False, b"<usage>\n", id="too-few-before-no-branch-base"),
    pytest.param(["green", "spec.md", "tests/x.test.sh"], {"VERI_EFFORT_VERIFIER": "HIGH"}, False,
                 b"verify: green needs --branch-base <sha> as 7-40 lowercase hex characters, got ''\n<usage>\n",
                 id="no-branch-base-before-bad-effort"),
    pytest.param([*BRANCH, "green", "", "tests/x.test.sh"], {"VERI_EFFORT_VERIFIER": "HIGH"}, False,
                 b"verify: VERI_EFFORT_VERIFIER is 'HIGH', not one of low, medium, high, xhigh or max"
                 b" \xe2\x80\x94 the CLI would ignore it and run at its default effort\n",
                 id="bad-effort-before-empty-positional"),
    pytest.param([*BRANCH, "green", "", "tests/x.test.sh", "id", "extra"], {}, False, b"<builder usage>\n",
                 id="empty-positional-before-too-many"),
    pytest.param([*BRANCH, "green", "missing.md", "tests/x.test.sh", "id", "extra"], {}, False,
                 b"build-verify-prompt: too many arguments\n<builder usage>\n", id="too-many-before-unreadable-spec"),
    pytest.param([*BRANCH, "rebase", "missing.md", "0123abc", "4567def"], {}, False,
                 b"build-verify-prompt: cannot read 'missing.md'\n", id="unreadable-spec-before-gate"),
    pytest.param([*BRANCH, "rebase", "spec.md", "0123abc", "4567def"], {}, True, GATE_REFUSES, id="gate-before-gitconfig"),
    pytest.param([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"],
                 {"VERI_NO_VERDICT_RETRIES": "x"}, True,
                 b"verify: cannot read the global git config <home>/.gitconfig: Is a directory\n",
                 id="gitconfig-before-bad-retries"),
])
def test_main_refuses_an_input_tripping_two_refusals_with_the_earlier_ones_lines_6540(
        argv, env, gitconfig_is_a_directory, expected_err, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    if gitconfig_is_a_directory:
        (tmp_path / ".gitconfig").mkdir()
    launched = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        launched.append(os.path.basename(words[0]))
        return subprocess.CompletedProcess(args, 128 if "status" in words else 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")
    builder_usage = (b"usage: build-verify-prompt.sh [--step '<STEP>'] [--fast-cmd '<CMD>'] [--supersede-base <sha>|--frozen-edit <sha>]"
                     b" [--branch-base <sha>] [--step-green <sha>] <phase> <issue-spec-file> <test-path> [<target-test-id>]"
                     b"\n       build-verify-prompt.sh [--step '<STEP>'] --branch-base <sha> pin <issue-spec-file> <test-id>..."
                     b"\n       build-verify-prompt.sh --branch-base <sha> test-change <issue-spec-file> <file>::<case>..."
                     b"\n       build-verify-prompt.sh --fast-cmd '<CMD>' --branch-base <sha> branch <issue-spec-file>")
    expected = (expected_err.replace(b"<usage>", USAGE)
                .replace(b"<builder usage>", builder_usage)
                .replace(b"<home>", os.fsencode(tmp_path)))

    code = verify.main(list(argv))

    captured = capfdbinary.readouterr()
    assert (code, captured.out, captured.err, "supervise.sh" in launched) == (2, b"", expected, False)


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


def test_main_refuses_a_branch_call_with_a_test_path_and_id_naming_the_test_path_6540(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nthe branch holds")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "branch", "spec.md", "tests/x.test.sh", "id"])

    assert (code, capfdbinary.readouterr().err.split(b"\n")[0], launches) == (
        2, b"build-verify-prompt: branch takes only <spec-file>, not 'tests/x.test.sh'", [])


def test_main_refuses_a_green_call_with_an_empty_test_path_with_the_builders_usage_6540(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nfine")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", ""])

    assert (code, capfdbinary.readouterr().err.startswith(b"usage: build-verify-prompt.sh "), launches) == (2, True, [])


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


def test_main_leaves_no_prompt_file_when_the_phases_gate_refuses_6540(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)

    def git(args, **_):
        out = b" M docs/a.md\n" if "status" in [str(a) for a in args] else b""
        return subprocess.CompletedProcess(args, 0, out, b"")

    through_fixture(fake_processes, git)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "rebase", "spec.md", "0123abc", "4567def"])

    assert (code, list((tmp_path / ".tdd").glob("*.prompt"))) == (2, [])


def test_main_builds_the_prompt_from_the_repositorys_toplevel_when_run_from_a_subdirectory_6540(
        tmp_path, monkeypatch, fake_processes):
    (tmp_path / ".git").mkdir()
    work = tmp_path / "sub"
    work.mkdir()
    monkeypatch.chdir(work)
    write_inputs(work)

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        name = os.path.basename(words[0])
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, GREEN.encode(), None)
        if name == "git" and words[-1] == "0123abc:./CLAUDE.md":
            return subprocess.CompletedProcess(args, 0, b'veri: one test file: TOPLEVEL-RUNNER "$1"\n', b"")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    verify.main([*BRANCH, *FAST, "green", "spec.md", "tests/x.test.sh"])

    assert "TOPLEVEL-RUNNER" in (tmp_path / ".tdd" / "verify-green.prompt").read_text()


def test_main_keeps_a_moved_gap_line_written_before_the_verdict_line_with_the_reason_that_follows_it_6569(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    answering_leaf(monkeypatch, fake_processes, b"MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
                                                b"VERDICT: PASS\nevery criterion is pinned")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, *FAST, "branch", "spec.md"])

    assert (code, capfdbinary.readouterr().out) == (
        0, b"MOVED_GAP: lib/gears.py | mesh | an empty train raises\nevery criterion is pinned\n")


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
