"""In-process cases for veri/build_develop_prompt.py: the dual-stub prompt."""
import importlib
import importlib.util
import re

import pytest
from build_develop_prompt_support import (
    _spec,
    runs_issue_number,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def test_main_keeps_a_dual_stub_revise_prompt_on_the_production_freeze_rule_and_off_the_test_freeze_rule_2922(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REJECT: a case stubs only the old transport.\n")

    test_fragment = (SCRIPTS / "prompts" / "_develop-revise-freeze-test.md").read_bytes().rstrip(b"\n")
    production_fragment = (SCRIPTS / "prompts" / "_develop-revise-freeze-production.md").read_bytes().rstrip(b"\n")
    code = build_develop_prompt.main(
        ["revise", "dual-stub", str(spec), "QWIXTLE: zorblat quuxes", "make test", str(reason), "make unit"])
    out, _ = capsysbinary.readouterr()

    assert (code, production_fragment in out, test_fragment in out) == (0, True, False)


def test_main_renders_a_dual_stub_prompt_that_changes_only_tests_each_edited_case_stubs_both_transports_and_weakens_no_assertion_2826(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')

    code = build_develop_prompt.main(["dual-stub", str(spec), "QWIXTLE: zorblat quuxes", "make test"])
    out, err = capsysbinary.readouterr()

    assert (code, err) == (0, b""), err
    assert (b"develop-dual-stub" in out, b"QWIXTLE: zorblat quuxes" in out) == (True, True), out


def test_main_renders_a_dual_stub_prompt_that_runs_the_affected_suites_and_reports_transform_and_suite_2826(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')

    code = build_develop_prompt.main(["dual-stub", str(spec), "QWIXTLE: zorblat quuxes", "make test"])
    out, err = capsysbinary.readouterr()
    prompt = re.sub(rb"\s+", b" ", out)

    assert (code, err) == (0, b""), err
    assert (b"changed '<the test files you ran>'" in prompt,
            b"They must stay green" in prompt,
            b"TRANSFORM: <the refactoring applied" in prompt,
            b"SUITE: GREEN | RED" in prompt) == (True, True, True, True), out


def test_cli_dual_stub_with_too_few_arguments_exits_2_naming_the_four_it_needs_and_prints_no_prompt_2826(
        tmp_path, run_cli, build_develop_prompt):
    code, out, err = run_cli(build_develop_prompt, ["dual-stub", _spec(tmp_path), "QWIXTLE: zorblat quuxes"])

    assert (code, out, "dual-stub needs 4 arguments, got 3" in err) == (2, "", True), err


def test_main_with_no_arguments_exits_2_and_prints_a_usage_line_naming_dual_stub_2923(
        capsysbinary, build_develop_prompt):
    code = build_develop_prompt.main([])
    out, err = capsysbinary.readouterr()
    phases = err.decode().splitlines()[0].split("usage: build-develop-prompt.sh ")[1].split(" ")[0].split("|")

    assert (code, out, "dual-stub" in phases) == (2, b"", True)
