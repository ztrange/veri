"""In-process cases for veri/verify.py: which refusal a bad call gets and what it leaves behind."""
import importlib
import os
import subprocess

import pytest
from verify_support import (
    BRANCH,
    USAGE,
    answering_leaf,
    no_ambient_leaf_args,  # noqa: F401
    through_fixture,
    write_inputs,
)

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
