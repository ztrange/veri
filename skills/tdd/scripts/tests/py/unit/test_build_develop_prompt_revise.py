"""In-process cases for veri/build_develop_prompt.py: the revise prompts."""
import importlib
import importlib.util
import os
import re

import pytest
from build_develop_prompt_support import (
    _fragment,
    revisable_phases,
    runs_issue_number,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def test_main_renders_a_revise_prompt_for_each_interface_phase_naming_it_and_carrying_the_rejection_reason_verbatim_1448(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    reason_text = b"REJECT: the migrate phase left a caller on the old name & {tricky}\\chars."
    reason = tmp_path / "reason.md"
    reason.write_bytes(reason_text + b"\n")

    results = {}
    for phase in ("migrate", "contract-a", "contract-b"):
        code = build_develop_prompt.main(
            ["revise", phase, str(spec), "QWIXTLE: zorblat quuxes", "make test", str(reason), "make unit"])
        out, err = capsysbinary.readouterr()
        results[phase] = (code, f"(redoing {phase})".encode() in out, reason_text in out, err)

    assert results == {phase: (0, True, True, b"") for phase in ("migrate", "contract-a", "contract-b")}


def test_main_states_each_interface_phases_freeze_rule_in_its_revise_prompt_1448(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REJECT: the phase left a caller on the old name.\n")

    test_fragment = (SCRIPTS / "prompts" / "_develop-revise-freeze-test.md").read_bytes().rstrip(b"\n")
    production_fragment = (SCRIPTS / "prompts" / "_develop-revise-freeze-production.md").read_bytes().rstrip(b"\n")
    frozen = {}
    for phase in ("migrate", "contract-a", "contract-b"):
        code = build_develop_prompt.main(
            ["revise", phase, str(spec), "QWIXTLE: zorblat quuxes", "make test", str(reason), "make unit"])
        out, _ = capsysbinary.readouterr()
        frozen[phase] = (code, test_fragment in out, production_fragment in out)

    assert frozen == {"migrate": (0, True, False),
                      "contract-a": (0, False, True), "contract-b": (0, True, False)}


def test_main_renders_a_revise_of_green_with_develop_greens_do_not_modify_the_test_and_wrong_test_rule_and_a_revise_of_red_without_it_1586(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    freeze = _fragment("_develop-green-freeze-rule.md")

    answers = {}
    for revised in ("green", "red"):
        code = build_develop_prompt.main(["revise", revised, str(spec), "s", "make test", str(reason)])
        out, err = capsysbinary.readouterr()
        answers[revised] = (code, freeze in re.sub(rb"\s+", b" ", out))

    assert answers == {"green": (0, True), "red": (0, False)}


def test_main_renders_a_revise_of_green_declaring_a_suite_exempt_wrong_test_report_and_skill_md_routes_it_to_verify_green_1586(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    code = build_develop_prompt.main(["revise", "green", str(spec), "s", "make test", str(reason)])
    out = capsysbinary.readouterr().out.decode()

    declared = [line for line in out.splitlines() if line.startswith("REPORT-FORMAT ") and "keys WRONG_TEST:" in line]
    assert (code, len(declared), "suite exempt" in " ".join(declared)) == (
        0, 2, True)


def test_main_asks_green_and_revise_green_prompts_to_name_the_contradicted_case_in_the_wrong_test_line_1621(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    ask = _fragment("_develop-wrong-test-report.md")

    code = build_develop_prompt.main(["revise", "green", str(spec), "s", "make test", str(reason)])
    out, _ = capsysbinary.readouterr()

    assert (code, re.sub(rb"\s+", b" ", out).count(ask)) == (0, 1)


def test_main_grants_a_test_rewrite_in_a_revise_prompt_only_when_the_revised_phase_is_red_1586(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    run_state = os.fsencode(os.path.join(build_develop_prompt.event.toplevel() or os.getcwd(), ".tdd"))
    grant = (SCRIPTS / "prompts" / "_develop-test-rewrite-grant.md").read_bytes().rstrip(b"\n")
    for name in (b"red-prediction.md", b"red-run-output.txt"):
        grant = grant.replace(b"`.tdd/" + name + b"`", b"`" + run_state + b"/" + name + b"`")

    granted = {}
    revisable = revisable_phases(build_develop_prompt, capsysbinary)
    for revised in revisable:
        fast = ["make unit"] if revised == "diff" else []
        code = build_develop_prompt.main(["revise", revised, str(spec), "s", "make test", str(reason)] + fast)
        out, _ = capsysbinary.readouterr()
        granted[revised] = (code, grant in out)

    assert granted == {revised: (0, revised == "red") for revised in revisable}


def test_main_tells_a_revise_of_contract_a_to_move_the_old_interfaces_tests_without_a_new_prediction_1586(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    move = (SCRIPTS / "prompts" / "_develop-test-move-contract-a.md").read_bytes().rstrip(b"\n")

    told = {}
    revisable = revisable_phases(build_develop_prompt, capsysbinary)
    for revised in revisable:
        fast = ["make unit"] if revised == "diff" else []
        code = build_develop_prompt.main(["revise", revised, str(spec), "s", "make test", str(reason)] + fast)
        out, _ = capsysbinary.readouterr()
        told[revised] = (code, move in out)

    assert told == {revised: (0, revised == "contract-a") for revised in revisable}


def test_main_declares_a_wrong_test_report_format_in_a_revise_prompt_only_for_green_1586(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    seen = {}
    for revised in ("red", "green", "refactor"):
        code = build_develop_prompt.main(["revise", revised, str(spec), "s", "make test", str(reason)])
        out = capsysbinary.readouterr().out
        formats = [line for line in out.splitlines() if line.startswith(b"REPORT-FORMAT ") and b"keys WRONG_TEST:" in line]
        seen[revised] = (code, len(formats), b"WRONG_TEST" in out)

    assert seen == {"red": (0, 0, False), "green": (0, 2, True), "refactor": (0, 0, False)}


def test_main_asks_for_fail_output_and_prediction_note_in_a_revise_prompt_only_when_redoing_red_2949(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    seen = {}
    for revised in ("red", "green", "refactor"):
        code = build_develop_prompt.main(["revise", revised, str(spec), "s", "make test", str(reason)])
        out = capsysbinary.readouterr().out
        lines = out.splitlines()
        format_line = next(line for line in lines if line.startswith(b"REPORT-FORMAT revise |"))
        seen[revised] = (
            code,
            any(line.startswith(b"FAIL_OUTPUT:") for line in lines),
            any(line.startswith(b"PREDICTION_NOTE:") for line in lines),
            b" FAIL_OUTPUT:" in format_line,
            b" PREDICTION_NOTE:" in format_line,
        )

    assert seen == {
        "red": (0, True, True, True, True),
        "green": (0, False, False, False, False),
        "refactor": (0, False, False, False, False),
    }


@pytest.mark.parametrize("revised", ["red", "green", "refactor"])
def test_main_renders_the_revise_check_earlier_command_with_the_runs_issue_number_and_step_3123(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt, revised):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    monkeypatch.setenv("VERI_ISSUE", "3123")
    argv = ["revise", revised, str(spec), "The prompt names the ledger", "make test", str(reason)]

    code = build_develop_prompt.main(argv)

    out, err = capsysbinary.readouterr()
    text = re.sub(rb"\s+", b" ", out)
    scripts_dir = os.path.dirname(os.path.dirname(os.path.abspath(build_develop_prompt.__file__)))
    absolute = os.fsencode(os.path.join(scripts_dir, "tests-frozen.sh"))
    expected = b"`" + absolute + b" check-earlier .tdd/issue-3123.md --step 'The prompt names the ledger'`"
    assert (code, err, b"<n>" in out, b"<next-unchecked step>" in out,
            expected in text) == (0, b"", False, False, True)


@pytest.mark.parametrize("issue", [None, "", "abc"])
def test_main_refuses_a_revise_prompt_with_exit_2_and_one_stderr_line_when_the_issue_number_is_missing_3123(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt, issue):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    if issue is None:
        monkeypatch.delenv("VERI_ISSUE")
    else:
        monkeypatch.setenv("VERI_ISSUE", issue)

    code = build_develop_prompt.main(["revise", "red", str(spec), "s", "make test", str(reason)])

    out, err = capsysbinary.readouterr()
    assert (code, out, err) == (
        2, b"", b"build-develop-prompt: a revise prompt needs VERI_ISSUE, the run's issue number\n")


def test_main_renders_the_revise_check_earlier_step_shell_quoted_so_a_quote_backtick_and_dollar_survive_3123(
        tmp_path, capsysbinary, build_develop_prompt):
    import shlex
    step = "Pin it's `odd` $HOME step"
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    code = build_develop_prompt.main(["revise", "red", str(spec), step, "make test", str(reason)])

    out, _ = capsysbinary.readouterr()
    command = re.search(rb"`/\S*tests-frozen\.sh check-earlier (\S+) --step (.*?)` \xe2\x80\x94", re.sub(rb"\s+", b" ", out))
    assert (code, shlex.split(command.group(2).decode())) == (0, [step])


@pytest.mark.parametrize("issue, accepted", [
    ("0", True), ("007", True), ("9" * 30, True),
    ("-1", False), ("+1", False), (" 7", False), ("7\n", False), ("1.5", False), ("\u00b2", False), ("\u0661", False)])
def test_main_takes_the_revise_prompts_issue_number_only_of_ascii_digits_and_renders_it_as_given(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt, issue, accepted):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    monkeypatch.setenv("VERI_ISSUE", issue)

    code = build_develop_prompt.main(["revise", "red", str(spec), "s", "make test", str(reason)])

    out, err = capsysbinary.readouterr()
    assert (code, b".tdd/issue-" + issue.encode() + b".md" in re.sub(rb"\s+", b" ", out),
            b"a revise prompt needs VERI_ISSUE" in err) == ((0, True, False) if accepted else (2, False, True))


def test_main_asks_for_a_setup_line_in_a_revise_prompt_only_when_redoing_red_4117(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    seen = {}
    for revised in ("red", "green", "refactor"):
        code = build_develop_prompt.main(["revise", revised, str(spec), "s", "make test", str(reason)])
        lines = capsysbinary.readouterr().out.splitlines()
        format_line = next(line for line in lines if line.startswith(b"REPORT-FORMAT revise |"))
        seen[revised] = (code, any(line.startswith(b"SETUP:") for line in lines), b" SETUP:?" in format_line)

    assert seen == {"red": (0, True, True), "green": (0, False, False), "refactor": (0, False, False)}
