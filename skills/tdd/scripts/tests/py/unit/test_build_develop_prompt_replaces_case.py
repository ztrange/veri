"""In-process cases for veri/build_develop_prompt.py: the prompts of a replaces-case step."""
import importlib
import importlib.util
import re

import pytest
from build_develop_prompt_support import (
    _fragment,
    _spec,
    runs_issue_number,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def test_main_names_the_surviving_cases_in_a_replaces_case_green_prompt_rebuilt_after_the_first_green_left_them_issue_1406(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = ('tests/zorblat.test.sh: "zorblat frobs a nitz", "zorblat quuxes a frob" move to '
            'tests/py/test_zorblat.py ⟦replaces-case⟧ ⟦criterion 1⟧')
    survivors = "still present in tests/zorblat.test.sh: zorblat quuxes a frob"
    code = build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                                      "test_zorblat_frobs_a_nitz", "make unit", survivors])
    out, _ = capsysbinary.readouterr()
    prompt = re.sub(rb"\s+", b" ", out)

    assert (code, survivors.encode() in prompt) == (0, True), prompt


def test_main_renders_a_red_prompt_for_a_replaces_case_step_asking_one_pytest_replacement_per_named_case_and_a_replaces_report_line_for_each_not_one_criterion_one_case_1521(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    marked = ('tests/zorblat.test.sh: "zorblat frobs a nitz", "zorblat quuxes a frob", '
              '"zorblat refuses an empty nitz" move to tests/py/test_zorblat.py ⟦replaces-case⟧ ⟦criterion 1⟧')
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"

    def rendered(step):
        code = build_develop_prompt.main(["red", str(spec), step, "make test"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(rb"\s+", b" ", out)

    replaces = _fragment("_develop-red-cases-replaces-case.md").split(b". ")[0]
    ordinary = _fragment("_develop-red-cases.md")

    code, prompt = rendered(marked)
    marked_result = (code, replaces in prompt, ordinary in prompt)
    code, prompt = rendered(plain)
    plain_result = (code, replaces in prompt, ordinary in prompt)

    assert (marked_result, plain_result) == ((0, True, False), (0, False, True))


def test_main_renders_a_red_prompt_for_a_replaces_case_step_stating_the_replaces_test_id_is_the_pytest_node_id_and_the_line_starts_at_column_0_with_no_bullet_and_one_without_the_mark_unchanged_1660(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    marked = ("replaces 'zorblat frobs a nitz', 'zorblat quuxes a frob' in tests/zorblat.test.sh "
              "⟦replaces-case⟧ ⟦criterion 1⟧")
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"
    rule = _fragment("_develop-node-id-rule.md")

    def rendered(step):
        code = build_develop_prompt.main(["red", str(spec), step, "make test"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(rb"\s+", b" ", out)

    code, prompt = rendered(marked)
    marked_result = (code, rule in prompt)
    code, prompt = rendered(plain)
    plain_result = (code, rule in prompt)

    assert (marked_result, plain_result) == ((0, True), (0, False))


def test_main_renders_a_develop_replaces_report_prompt_stating_the_replaces_test_id_is_the_pytest_node_id_and_the_line_starts_at_column_0_with_no_bullet_1660(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    report = tmp_path / "red-report.txt"
    report.write_bytes(b"- REPLACES: zorblat frobs a nitz => test_zorblat_frobs\n")
    missing = tmp_path / "missing-cases.txt"
    missing.write_bytes(b"zorblat frobs a nitz\n")
    step = "\u27e6replaces-case\u27e7 replaces 'zorblat frobs a nitz' in tests/zorblat.test.sh \u27e6criterion 1\u27e7"
    rule = _fragment("_develop-node-id-rule.md")

    code = build_develop_prompt.main(["replaces-report", str(spec), step, "make test", str(report), str(missing)])
    out, _ = capsysbinary.readouterr()
    prompt = re.sub(rb"\s+", b" ", out)

    assert (code, rule in prompt) == (0, True)


def test_main_renders_a_revise_red_prompt_for_a_replaces_case_step_with_the_replaces_report_line_and_one_without_the_mark_unchanged_1521(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REJECT: the second named case has no replacement.\n")
    marked = ('tests/zorblat.test.sh: "zorblat frobs a nitz", "zorblat quuxes a frob" '
              'move to tests/py/test_zorblat.py ⟦replaces-case⟧ ⟦criterion 1⟧')
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"
    replaces = _fragment("_develop-red-cases-replaces-case.md").split(b". ")[0]

    def rendered(step):
        code = build_develop_prompt.main(["revise", "red", str(spec), step, "make test", str(reason)])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(rb"\s+", b" ", out)

    code, prompt = rendered(marked)
    marked_result = (code, replaces in prompt)
    code, prompt = rendered(plain)
    plain_result = (code, replaces in prompt)

    assert (marked_result, plain_result) == ((0, True), (0, False))


def test_main_renders_a_red_prompt_for_a_replaces_case_step_without_the_exactly_one_new_failing_test_case_instruction_and_one_without_the_mark_unchanged_1537(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    marked = ('tests/zorblat.test.sh: "zorblat frobs a nitz", "zorblat quuxes a frob" '
              'move to tests/py/test_zorblat.py ⟦replaces-case⟧ ⟦criterion 1⟧')
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"
    lead = _fragment("_develop-red-lead.md")

    def rendered(step):
        code = build_develop_prompt.main(["red", str(spec), step, "make test"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(rb"\s+", b" ", out)

    code, prompt = rendered(marked)
    marked_result = (code, lead in prompt)
    code, prompt = rendered(plain)
    plain_result = (code, lead in prompt)

    assert (marked_result, plain_result) == ((0, False), (0, True))


def test_main_renders_a_revise_red_prompt_for_a_replaces_case_step_without_an_instruction_to_add_a_single_case_and_one_without_the_mark_unchanged_1537(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REJECT: the second named case has no replacement.\n")
    marked = ('tests/zorblat.test.sh: "zorblat frobs a nitz", "zorblat quuxes a frob" '
              'move to tests/py/test_zorblat.py ⟦replaces-case⟧ ⟦criterion 1⟧')
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"
    fragment_line = re.sub(rb"\s+", b" ", (SCRIPTS / "prompts" / "_develop-red-cases-replaces-case.md")
                           .read_bytes()).split(b". ")[0]
    lead = _fragment("_develop-red-lead.md")
    one_case = _fragment("_develop-red-cases.md")

    def rendered(step):
        code = build_develop_prompt.main(["revise", "red", str(spec), step, "make test", str(reason)])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(rb"\s+", b" ", out)

    code, prompt = rendered(marked)
    marked_result = (code, lead in prompt, one_case in prompt)
    code, prompt = rendered(plain)
    plain_result = (code, fragment_line not in prompt)

    assert (marked_result, plain_result) == ((0, False, False), (0, True))


def test_cli_develop_replaces_report_names_every_case_in_the_missing_cases_file_points_at_the_report_file_and_asks_for_a_replaces_line_each_and_a_missing_report_or_cases_file_exits_2_with_no_stdout(
        tmp_path, run_cli, build_develop_prompt):
    spec, step, test_cmd = _spec(tmp_path), "QWIXTLE: a seed ending in a newline gains the block", "make test"
    report, cases = tmp_path / "red-report.txt", tmp_path / "missing-cases.txt"
    report.write_text("wrote the replacements\n")
    cases.write_text("zibble case alpha\nzibble case beta\n")

    ok = run_cli(build_develop_prompt, ["replaces-report", spec, step, test_cmd, str(report), str(cases)])
    no_report = run_cli(build_develop_prompt,
                        ["replaces-report", spec, step, test_cmd, str(tmp_path / "no-such-report.txt"), str(cases)])
    no_cases = run_cli(build_develop_prompt,
                       ["replaces-report", spec, step, test_cmd, str(report), str(tmp_path / "no-such-cases.txt")])

    assert ok[0] == 0
    assert [needle in ok[1] for needle in ("zibble case alpha", "zibble case beta", str(report))] == [True] * 3
    assert (no_report[0], no_report[1], no_cases[0], no_cases[1]) == (2, "", 2, "")


def test_main_builds_the_ordinary_red_and_green_prompts_for_a_step_that_only_mentions_the_replaces_case_mark_in_its_prose_or_backticks_and_the_replaces_case_ones_for_a_step_whose_trailing_marks_carry_it_1538(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    tail = "in tests/zorblat.test.sh"
    steps = {
        "prose": f"a step quoting ⟦replaces-case⟧ in its prose replaces 'zorblat frobs a nitz' {tail} ⟦criterion 2⟧",
        "backticks": f"a step quoting `⟦replaces-case⟧` replaces 'zorblat frobs a nitz' {tail} ⟦criterion 2⟧",
        "marked": f"replaces 'zorblat frobs a nitz' {tail} ⟦replaces-case⟧ ⟦criterion 2⟧",
    }
    red_ordinary = _fragment("_develop-red-lead.md")
    red_replaces = _fragment("_develop-red-lead-replaces-case.md")
    green_replaces = _fragment("_develop-green-replaces-case.md", after_include=True)

    results = {}
    for name, step in steps.items():
        build_develop_prompt.main(["red", str(spec), step, "make test"])
        red = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)
        build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                                   "test_zorblat_frobs_a_nitz", "make unit"])
        green = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)
        results[name] = (red_ordinary in red, red_replaces in red, green_replaces in green)

    assert results == {"prose": (True, False, False), "backticks": (True, False, False),
                       "marked": (False, True, True)}


def test_main_builds_the_replaces_case_red_and_green_prompts_for_a_step_whose_text_begins_with_the_mark_1538(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = "⟦replaces-case⟧ replaces 'zorblat frobs a nitz' in tests/zorblat.test.sh ⟦criterion 2⟧"

    build_develop_prompt.main(["red", str(spec), step, "make test"])
    red = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)
    build_develop_prompt.main(["green", str(spec), step, "make test", "tests/py/test_zorblat.py",
                               "test_zorblat_frobs_a_nitz", "make unit"])
    green = re.sub(rb"\s+", b" ", capsysbinary.readouterr().out)

    assert ([_fragment("_develop-red-lead-replaces-case.md") in red,
             _fragment("_develop-green-replaces-case.md", after_include=True) in green]
            == [True, True])
