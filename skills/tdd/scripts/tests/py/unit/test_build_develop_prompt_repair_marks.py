"""In-process cases for veri/build_develop_prompt.py: the prompts of a step carrying a repair or guard-subject mark."""
import importlib
import importlib.util
import re

import pytest
from build_develop_prompt_support import (
    _fragment,
    runs_issue_number,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def test_main_renders_a_red_prompt_taking_a_ci_repair_steps_quoted_ci_log_as_its_evidence_of_failure_and_a_local_pass_as_no_pin_only_for_the_mark_1431(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    marked = ("CI job gates is red on a1b2c3d: tests/zorblat.test.sh — FAIL - zorblat frobs a nitz "
              "-frob-nitz +frob_nitz ⟦ci-repair⟧")
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"

    def rendered(step):
        code = build_develop_prompt.main(["red", str(spec), step, "make test"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(rb"\s+", b" ", out)

    probe = _fragment("_develop-red-ci-repair.md").split(b". ")[0]

    results = {}
    for name, step in (("marked", marked), ("plain", plain)):
        code, prompt = rendered(step)
        results[name] = (code, probe in prompt)

    assert results == {"marked": (0, True), "plain": (0, False)}


def test_main_renders_a_red_prompt_carrying_the_fixture_repair_fragment_only_for_a_step_ending_in_the_fixture_repair_mark_5423(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat must frob a nitz.\n")
    marked = "Repair the base-URL setting in tests/zorblat_helpers.py ⟦fixture-repair⟧"
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"
    fragment = _fragment("_develop-red-fixture-repair.md")

    results = {}
    for name, step in (("marked", marked), ("plain", plain)):
        code = build_develop_prompt.main(["red", str(spec), step, "make test"])
        out, _ = capsysbinary.readouterr()
        results[name] = (code, fragment in re.sub(rb"\s+", b" ", out))

    assert results == {"marked": (0, True), "plain": (0, False)}


def test_main_renders_a_red_prompt_without_the_fixture_repair_fragment_for_a_step_naming_the_mark_mid_sentence_5423(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat must frob a nitz.\n")
    step = "zorblat quotes ⟦fixture-repair⟧ mid-sentence in its prose ⟦criterion 1⟧"

    code = build_develop_prompt.main(["red", str(spec), step, "make test"])
    out, _ = capsysbinary.readouterr()

    fragment = _fragment("_develop-red-fixture-repair.md")
    assert (code, fragment in re.sub(rb"\s+", b" ", out)) == (0, False)


def test_main_renders_green_revise_green_and_revise_red_prompts_for_a_fixture_repair_step_without_the_red_fixture_repair_fragment_5423(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat must frob a nitz.\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    s, r = str(spec), str(reason)
    step = "Repair the base-URL setting in tests/zorblat_helpers.py ⟦fixture-repair⟧"
    fragment = _fragment("_develop-red-fixture-repair.md")

    results = {}
    for name, argv in (
            ("green", ["green", s, step, "make test", "t.py", "test_x", "make unit"]),
            ("revise green", ["revise", "green", s, step, "make test", r]),
            ("revise red", ["revise", "red", s, step, "make test", r])):
        code = build_develop_prompt.main(argv)
        out, _ = capsysbinary.readouterr()
        results[name] = (code, fragment in re.sub(rb"\s+", b" ", out))

    assert results == {"green": (0, False), "revise green": (0, False), "revise red": (0, False)}


def test_main_renders_a_green_prompt_for_a_suite_repair_or_ci_repair_step_permitting_the_failing_tests_edit_with_every_other_test_frozen_and_without_the_freeze_rule_1653(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    steps = {
        "suite-repair": "fix the full-suite failure: tests/zorblat.test.sh — FAIL - zorblat frobs a nitz ⟦suite-repair⟧",
        "ci-repair": "CI job gates is red on a1b2c3d: tests/zorblat.test.sh — FAIL - zorblat frobs a nitz ⟦ci-repair⟧",
    }
    freeze = _fragment("_develop-green-freeze-rule.md")
    edit = _fragment("_develop-repair-test-edit.md")

    results = {}
    for name, step in steps.items():
        code = build_develop_prompt.main(["green", str(spec), step, "make test", "tests/zorblat.test.sh",
                                          "zorblat frobs a nitz", "make unit"])
        out, _ = capsysbinary.readouterr()
        prompt = re.sub(rb"\s+", b" ", out)
        results[name] = (code, freeze in prompt, edit in prompt)

    assert results == {"suite-repair": (0, False, True), "ci-repair": (0, False, True)}


def test_main_renders_a_revise_green_prompt_for_a_suite_repair_or_ci_repair_step_without_the_leave_the_tests_rule_or_the_freeze_rule_and_permitting_the_failing_tests_edit_1653(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected: the roster still lists a deleted suite\n")
    steps = {
        "suite-repair": "fix the full-suite failure: tests/zorblat.test.sh — FAIL - zorblat frobs a nitz ⟦suite-repair⟧",
        "ci-repair": "CI job gates is red on a1b2c3d: tests/zorblat.test.sh — FAIL - zorblat frobs a nitz ⟦ci-repair⟧",
    }
    leave = _fragment("_develop-test-rewrite-none.md")
    freeze = _fragment("_develop-green-freeze-rule.md")
    results = {}
    for name, step in steps.items():
        code = build_develop_prompt.main(["revise", "green", str(spec), step, "make test", str(reason)])
        out, _ = capsysbinary.readouterr()
        prompt = re.sub(rb"\s+", b" ", out)
        results[name] = (code, leave in prompt, freeze in prompt)

    assert results == {"suite-repair": (0, False, False), "ci-repair": (0, False, False)}


def test_main_renders_the_ordinary_freeze_rule_in_a_green_prompt_for_a_step_naming_suite_repair_mid_sentence_1919(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = "zorblat quotes ⟦suite-repair⟧ mid-sentence in its prose ⟦criterion 1⟧"

    code = build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                                      "test_zorblat_frobs_a_nitz", "make unit"])
    prompt = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)

    assert (code, _fragment("_develop-green-freeze-rule.md") in prompt,
            _fragment("_develop-repair-test-edit.md") in prompt) == (0, True, False)


def test_main_renders_the_ordinary_freeze_rule_in_a_green_prompt_for_a_step_naming_ci_repair_mid_sentence_1919(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = "zorblat quotes ⟦ci-repair⟧ mid-sentence in its prose ⟦criterion 1⟧"

    code = build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                                      "test_zorblat_frobs_a_nitz", "make unit"])
    prompt = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)

    assert (code, _fragment("_develop-green-freeze-rule.md") in prompt,
            _fragment("_develop-repair-test-edit.md") in prompt) == (0, True, False)


def test_main_renders_no_fixture_repair_paragraph_in_a_green_prompt_for_a_step_naming_fixture_repair_mid_sentence_1989(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = "zorblat quotes ⟦fixture-repair⟧ mid-sentence in its prose ⟦criterion 3⟧"

    code = build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                                      "test_zorblat_frobs_a_nitz", "make unit"])
    prompt = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)

    assert (code, _fragment("_develop-green-fixture-repair.md") in prompt) == (0, False)


def test_main_renders_the_fixture_repair_paragraph_in_a_green_prompt_for_a_step_ending_in_fixture_repair_1989(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = "repairs the fixture 'quux' in tests/fx.sh, reproduced by a case in tests/t.sh ⟦fixture-repair⟧ ⟦added⟧ ⟦criterion 3⟧"

    code = build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                                      "test_zorblat_frobs_a_nitz", "make unit"])
    prompt = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)

    assert (code, _fragment("_develop-green-fixture-repair.md") in prompt) == (0, True)


def test_mid_line_marks_render_todays_prompts(tmp_path, capsysbinary, build_develop_prompt):
    verify = importlib.import_module("veri.build_verify_prompt")
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = "zorblat quotes ⟦ci-repair⟧ and ⟦suite-repair⟧ mid-line in its prose ⟦criterion 1⟧"

    def flat(module, argv):
        assert module.main(argv) == 0
        return re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)

    red = flat(build_develop_prompt, ["red", str(spec), step, "make test"])
    green = flat(build_develop_prompt, ["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                                        "test_zorblat_frobs_a_nitz", "make unit"])
    verified = flat(verify, ["--step", step, "--fast-cmd", "make unit", "green", str(spec),
                             "tests/py/test_zorblat.py", "test_zorblat_frobs_a_nitz"])

    ci_red = _fragment("_develop-red-ci-repair.md")
    suite_develop = _fragment("_develop-green-suite-repair.md")
    ci_verify = _fragment("_verify-green-ci-repair.md")
    assert ([ci_red in red, suite_develop in red, ci_red in green, suite_develop in green,
             ci_verify in verified, _fragment("_verify-green-suite-repair.md") in verified]
            == [False, False, False, False, False, False])


def test_main_renders_the_fixture_repair_paragraph_in_green_and_revise_green_for_a_marked_step_permitting_the_named_fixture_only_and_in_no_other_prompt_1021(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    s, r = str(spec), str(reason)
    marked = ("the case passes under load: repairs the fixture 'awake-clock' in tests/zorblat.test.sh, "
              "reproduced by a case in tests/zorblat.test.sh ⟦fixture-repair⟧ ⟦criterion 1⟧")
    unmarked = "the case passes under load ⟦criterion 1⟧"

    def rendered(argv):
        code = build_develop_prompt.main(argv)
        out, _ = capsysbinary.readouterr()
        return re.sub(rb"\s+", b" ", out) if code == 0 else None

    prompts = {
        ("marked", "green"): rendered(["green", s, marked, "make test", "t.py", "test_x", "make unit"]),
        ("marked", "revise green"): rendered(["revise", "green", s, marked, "make test", r]),
        ("unmarked", "green"): rendered(["green", s, unmarked, "make test", "t.py", "test_x", "make unit"]),
        ("marked", "red"): rendered(["red", s, marked, "make test"]),
        ("marked", "refactor"): rendered(["refactor", s, marked, "make test", "t.py"]),
        ("marked", "revise refactor"): rendered(["revise", "refactor", s, marked, "make test", r]),
    }
    fixture = _fragment("_develop-green-fixture-repair.md")

    assert {key: prompt is not None and fixture in prompt for key, prompt in prompts.items()} == {
        ("marked", "green"): True,
        ("marked", "revise green"): True,
        ("unmarked", "green"): False,
        ("marked", "red"): False,
        ("marked", "refactor"): False,
        ("marked", "revise refactor"): False,
    }


def test_main_refuses_a_fixture_repair_step_in_green_with_exit_2_naming_the_fixture_repair_partial_when_it_is_missing_1021(
        tmp_path, capsysbinary):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    (scripts / "prompts").mkdir()
    (scripts / "veri" / "build_develop_prompt.py").write_bytes((SCRIPTS / "veri" / "build_develop_prompt.py").read_bytes())
    for name in ("develop-green.md", "_develop-shared.md"):
        (scripts / "prompts" / name).write_bytes(b"x\n")
    loader = importlib.util.spec_from_file_location("build_develop_prompt_no_fixture_partial",
                                                    scripts / "veri" / "build_develop_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    step = ("the case passes under load: repairs the fixture 'awake-clock' in tests/zorblat.test.sh, "
            "reproduced by a case in tests/zorblat.test.sh ⟦fixture-repair⟧ ⟦criterion 1⟧")

    code = module.main(["green", str(spec), step, "make test", "t.py", "test_x", "make unit"])

    assert (code, *capsysbinary.readouterr()) == (
        2, b"", f"build-develop-prompt: cannot read '{scripts / 'prompts' / '_develop-green-fixture-repair.md'}'\n".encode())


def test_main_tells_a_green_prompt_of_a_guard_subject_step_it_may_edit_the_guard_subject_file_and_no_other_test_file_1775(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    step = ("each guard's scanner-failure output names the guard "
            "⟦guard-subject: skills/tdd/scripts/tests/py/conftest.py⟧ ⟦criterion 5⟧")
    build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                               "test_zorblat_frobs_a_nitz", "make unit"])
    out, _ = capsysbinary.readouterr()
    prompt = re.sub(rb"\s+", b" ", out)

    assert _fragment("_develop-guard-subject-grant.md") in prompt, prompt
