"""In-process cases for veri/verify.py: the model and effort words a verifier leaf is launched with."""
import importlib
import os
import subprocess

import pytest
from verify_support import (
    BRANCH,
    answering_leaf,
    assert_prompt_rendered,
    no_ambient_leaf_args,  # noqa: F401
    through_fixture,
    write_inputs,
)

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
