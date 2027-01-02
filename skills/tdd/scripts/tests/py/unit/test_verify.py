"""In-process cases for veri/verify.py, the module verify.sh is a shim over."""
import importlib
import io
import json
import os
import pathlib
import shlex
import subprocess
import sys

import pytest
from verify_support import (
    BRANCH,
    FAST,
    GREEN,
    USAGE,
    answering_leaf,
    assert_prompt_rendered,
    no_ambient_leaf_args,  # noqa: F401
    record,
    through_fixture,
    write_inputs,
)

from conftest import SCRIPTS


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
