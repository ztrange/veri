"""In-process cases for veri/verify.py: what verify.sh hands the builder and the leaf for each phase's arguments."""
import importlib
import io
import os
import re
import signal
import sys

import pytest
from verify_support import (
    BRANCH,
    FAKE_BASE,
    FAST,
    GREEN,
    answering_leaf,
    no_ambient_leaf_args,  # noqa: F401
)


def build_prompt(words, monkeypatch):
    built, captured = io.BytesIO(), sys.stdout
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(built, write_through=True))
    pinned = (["--branch-base", FAKE_BASE] if ("pin" in words or "surround" in words) and "--branch-base" not in words
              else [])
    code = importlib.import_module("veri.build_verify_prompt").main([*pinned, *words])
    monkeypatch.setattr(sys, "stdout", captured)
    return code, built.getvalue()


SPEC = "slugify must lowercase the title and join words with hyphens."


WAITING = "Waiting for the background `make test` run to complete before rendering a verdict."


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
