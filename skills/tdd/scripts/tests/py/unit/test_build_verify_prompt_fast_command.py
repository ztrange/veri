"""In-process cases for veri/build_verify_prompt.py: the fast command and the affected suites a prompt tells the verifier to run."""
import importlib
import importlib.util
import re

import pytest
from build_verify_prompt_support import tracked_tree  # noqa: F401

from conftest import SCRIPTS


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def coverage_probe():
    text = (SCRIPTS / "prompts" / "_verify-coverage-probe.md").read_text()
    return " ".join(text.replace("{{FAST_CMD}}", "make unit").replace(
        "{{AFFECTED_SUITES}}", f"{SCRIPTS}/affected-suites.sh").split())


def test_the_green_prompt_requires_a_coverage_judgement_to_run_the_fast_command_and_the_affected_suites_never_one_file_and_a_reject_to_name_the_command_run_2477(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    assert build_verify_prompt.main(
        ["--fast-cmd", "make unit", "green", str(spec), "tests/test_slugify.py", "test_slugify_lowercases"]) == 0
    prompt = " ".join(capsysbinary.readouterr()[0].decode("utf-8", "surrogateescape").split())

    assert "is made by running the fast command you were given, `make unit`, and the test files covering the files the change touched" in prompt
    assert f"as `{SCRIPTS}/affected-suites.sh` prints them, never one test file alone" in prompt
    assert "A REJECT on that ground names the exact command that was run." in prompt


def test_the_refactor_and_diff_prompts_each_require_a_coverage_judgement_to_run_the_fast_command_and_the_affected_suites_never_one_file_2477(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    probe = coverage_probe()
    found = {}
    for phase, flags, rest in (("refactor", ["--step-green", "0123abc"], ["t", "0123abc"]), ("diff", ["--branch-base", "0123abc"], ["0123abc"])):
        assert build_verify_prompt.main(["--fast-cmd", "make unit", "--step", "s", *flags, phase, str(spec), *rest]) == 0
        found[phase] = probe in " ".join(capsysbinary.readouterr()[0].decode("utf-8", "surrogateescape").split())

    assert found == {"refactor": True, "diff": True}


@pytest.mark.parametrize("phase_args", [["green", "t"], ["transform", "t", "0123abc"]], ids=["green", "transform"])
def test_5363_the_green_and_transform_verifiers_render_a_compound_fast_command_as_one_wrapped_command(
        tmp_path, capsysbinary, build_verify_prompt, phase_args):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")

    code = build_verify_prompt.main(["--step", "s", "--fast-cmd", "make unit && a/b", phase_args[0], str(spec),
                                     *phase_args[1:]])
    out, err = capsysbinary.readouterr()

    assert (code, err, b" fast '' sh -c 'make unit && a/b'" in out, b" fast '' make unit && a/b" in out) == (
        0, b"", True, False)


def test_the_affected_suites_command_of_the_real_red_prompt_lists_the_steps_uncommitted_red_test_6418(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    red_test = "skills/tdd/scripts/tests/py/unit/test_zorblat.py"
    (tmp_path / red_test).parent.mkdir(parents=True)
    (tmp_path / red_test).write_bytes(b"")
    assert build_verify_prompt.main(["red", str(spec), red_test, "test_zorblat"]) == 0
    command = re.search(rf"`{re.escape(str(SCRIPTS))}/affected-suites\.sh([^`]*)`",
                        capsysbinary.readouterr()[0].decode("utf-8", "surrogateescape"))
    fake_processes.answers({"git rev-parse": (0, b"abc\n", b""), "git cat-file -t": (0, b"tree\n", b""),
                            "git diff --name-only": (0, b"", b""),
                            "git ls-files --others": (0, f"{red_test}\n".encode(), b"")})
    monkeypatch.chdir(tmp_path)

    code = importlib.import_module("veri.affected_suites").main(command[1].split())

    assert (code, capsysbinary.readouterr()[0]) == (0, f"{red_test}\n".encode())
