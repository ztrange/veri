"""In-process cases for veri/build_develop_prompt.py: the red prompts and their red-contradicted, red-repair and red-supersede kin."""
import importlib
import importlib.util
import os
import re

import pytest
from build_develop_prompt_support import (
    _fragment,
    _spec,
    runs_issue_number,  # noqa: F401
)


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def test_cli_red_contradicted_builds_a_prompt_naming_the_case_to_update_and_the_red_footer_and_refuses_an_empty_case_or_missing_spec_1621(
        tmp_path, run_cli, build_develop_prompt):
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    case = "zorblat frobs a nitz"

    code, out, err = run_cli(build_develop_prompt, ["red-contradicted", _spec(tmp_path), step, "make test", case])
    empty = run_cli(build_develop_prompt, ["red-contradicted", _spec(tmp_path), step, "make test", ""])
    missing = run_cli(build_develop_prompt, ["red-contradicted", str(tmp_path / "absent.md"), step, "make test", case])

    footer = ("TEST_PATH:", "TARGET_TEST:", "AGAINST_UNMODIFIED:", "WHY:", "FAIL_OUTPUT:", "PREDICTED_FAILURE:", "PREDICTION:")
    assert (code, [needle in out for needle in (step, case, *footer)], empty[0], empty[1], missing[0], missing[1]) == (
        0, [True] * (2 + len(footer)), 2, "", 2, "")


def test_cli_red_contradicted_names_the_file_with_the_case_under_the_case_to_update_given_a_file_qualified_case_3367(
        tmp_path, run_cli, build_develop_prompt):
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    case = "tests/py/unit/test_emitted_text.py::test_usage_output_on_a_missing_argument_is_unchanged"

    code, out, err = run_cli(build_develop_prompt, ["red-contradicted", _spec(tmp_path), step, "make test", case])

    assert (code, "### The case to update\n\n%s\n" % case in out) == (0, True)


def test_cli_red_repair_prompt_carries_the_named_case_and_the_wrong_test_reason_and_tells_the_leaf_to_edit_that_case_only_never_create_a_suite_1765(
        tmp_path, run_cli, build_develop_prompt):
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    case = "zorblat frobs a nitz"
    report = tmp_path / "green-report.md"
    report.write_text("noise\nWRONG_TEST: the stub matches GLORPNAK pages it must not\nVERDICT: none\n")

    code, out, err = run_cli(build_develop_prompt, ["red-repair", _spec(tmp_path), step, "make test", case, str(report)])

    flat = " ".join(out.split())
    assert (code, err) == (0, "")
    assert [needle in flat for needle in (step, case, "the stub matches GLORPNAK pages it must not")] == [True] * 3


def test_cli_red_repair_prompt_names_every_superseded_case_listed_after_the_report_file_1932(
        tmp_path, run_cli, build_develop_prompt):
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    case = "zorblat frobs a nitz"
    first, second = "zorblat prints the usage on a bad flag", "zorblat prints the usage on no arguments"
    report = tmp_path / "green-report.md"
    report.write_text("WRONG_TEST: the stub matches GLORPNAK pages it must not\n")

    code, out, err = run_cli(build_develop_prompt, ["red-repair", _spec(tmp_path), step, "make test", case, str(report), first, second])

    flat = " ".join(out.split())
    assert (code, err) == (0, "")
    assert [needle in flat for needle in (case, first, second)] == [True] * 3


def test_cli_red_supersede_prompt_names_every_listed_case_lets_the_leaf_update_those_only_and_forbids_new_cases_and_production_code_1862(
        tmp_path, run_cli, build_develop_prompt):
    step = "QWIXTLE: the usage line gains --not-zorblat"
    first, second = "zorblat prints the usage on a bad flag", "zorblat prints the usage on no arguments"
    report = tmp_path / "green-report.md"
    report.write_text("SUPERSEDED: " + first + "\nSUPERSEDED: " + second + "\n")

    code, out, err = run_cli(build_develop_prompt, ["red-supersede", _spec(tmp_path), step, "make test", str(report), first, second])

    flat = " ".join(out.split())
    assert (code, err) == (0, "")
    assert [needle in flat for needle in (step, first, second)] == [True] * 3


def test_cli_red_tells_a_bugs_leaf_to_write_from_expected_drive_with_steps_and_fail_as_what_happened_describes_and_a_leaf_with_no_bug_section_none_of_it(
        tmp_path, run_cli, build_develop_prompt):
    bug = ('\n## Bug\n\n### What happened\n\nzorblat returned "FROB_NITZ" on the quuxed seed.\n\n### Expected\n\n'
           'zorblat returns "frob-nitz-quux".\n\n### Steps to reproduce\n\nRun zorblat --seed "Frob & Nitz/Quux".\n\n'
           '### Environment\n\nveri on bash 5.2, macOS 15.\n')
    probe = _fragment("_develop-red-bug.md").split(b". ")[0].decode()
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    test_cmd = 'make test ZORBLAT=1 -- --only "frob & nitz/quux"'

    def told(extra):
        code, out, err = run_cli(build_develop_prompt, ["red", _spec(tmp_path, extra), step, test_cmd])
        return code, err, out, probe in " ".join(out.split())

    bug_code, bug_err, bug_out, bug_told = told(bug)
    plain_code, plain_err, _, plain_told = told("")

    assert (bug_code, plain_code, bug_err, plain_err) == (0, 0, "", "")
    assert 'zorblat returned "FROB_NITZ" on the quuxed seed.' in bug_out
    assert (bug_told, plain_told) == (True, False)


def test_cli_red_red_supersede_red_missing_and_revise_red_prompts_built_from_a_subdirectory_name_red_prediction_and_red_run_output_by_absolute_paths_under_the_repo_root_tdd_1895(
        tmp_path, monkeypatch, run_cli, build_develop_prompt):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    sub = repo / "skills"
    sub.mkdir()
    monkeypatch.chdir(sub)
    root = os.path.realpath(repo)
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    reason = tmp_path / "reason.md"
    reason.write_text("MISSING_TEST: no case requires GLORPNAK\nWRONG_TEST: nope\nVERDICT: REJECT\n")
    spec = _spec(tmp_path)
    calls = {
        "red": ["red", spec, step, "make test"],
        "red-supersede": ["red-supersede", spec, step, "make test", "test_old_case", "test_other_case"],
        "revise-red": ["revise", "red", spec, step, "make test", str(reason)],
    }
    problems = []
    for label, argv in calls.items():
        code, out, err = run_cli(build_develop_prompt, argv, cwd=str(sub))
        assert code == 0, err
        for name in ("red-prediction.md", "red-run-output.txt"):
            bare = re.findall(rf"(?<![\w/.-]){re.escape('.tdd/' + name)}", out)
            absolute = re.findall(rf"{re.escape(root + '/.tdd/' + name)}", out)
            if bare or not absolute:
                problems.append(f"{label}: {name} bare={len(bare)} absolute={len(absolute)}")

    assert problems == []


def test_main_renders_a_red_prompt_naming_the_test_command_once_3179(tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"## Problem\n\nzorblat frobs.\n\nTest command: zorblat-suite --all\n")

    code = build_develop_prompt.main(["red", str(spec), "zorblat frobs a nitz", "zorblat-suite --all"])

    out, _ = capsysbinary.readouterr()
    section = out.split(b"### The test command", 1)[1]
    assert (code, out.count(b"zorblat-suite --all"), b"zorblat-suite --all" in section) == (0, 1, True)


def test_main_renders_a_red_prompt_with_a_line_starting_setup_4117(tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat frobs a nitz.\n")

    code = build_develop_prompt.main(["red", str(spec), "zorblat frobs a nitz ⟦criterion 1⟧", "make test"])
    out, _ = capsysbinary.readouterr()

    assert (code, [line for line in out.split(b"\n") if line.startswith(b"SETUP:")] != []) == (0, True)
