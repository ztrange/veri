"""In-process cases for veri/wrong_test_route.py, the module wrong-test-route.sh is a shim over."""
import importlib

import pytest
from wrong_test_route_support import SPEC

from conftest import ROOT, bare_route


def test_main_1621_routes_a_green_whose_wrong_test_names_a_contradicted_case_to_a_red_over_that_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n" % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % contradicted + "CONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


def test_main_1621_prints_revise_and_exits_3_when_the_green_report_has_no_wrong_test_line(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nVERDICT: REJECT\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_2596_prints_revise_and_exits_3_for_a_red_green_report_carrying_an_impl_path_and_no_wrong_test_line(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("IMPL_PATH: skills/tdd/scripts/veri/ledger.py\nSUITE: RED\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1621_exits_2_with_nothing_on_stdout_when_the_green_report_is_a_directory(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    report = tmp_path / "green-report.txt"
    report.mkdir()

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (2, "")


@pytest.mark.tree_audit("the repository's own tests directories, searched for the case a WRONG_TEST names")
def test_main_1621_finds_a_real_pytest_function_from_the_repository_root(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    monkeypatch.chdir(ROOT)
    pytest_case = "test_parse_reads_each_declared_format_refuses_none_and_a_required_format_without_suite_and_never_reads_an_outcome_line"
    report = tmp_path / "report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % pytest_case + "CONTRADICTS: %s\n" % pytest_case)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=ROOT)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % pytest_case)


@pytest.mark.tree_audit("the repository's own tests directories, searched for the case a WRONG_TEST names")
def test_main_1621_refuses_a_wrong_test_naming_no_case_only_its_own_red_or_a_missing_case_and_a_bad_argument_list(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    monkeypatch.chdir(ROOT)
    own_id = "test_parse_reads_each_declared_format_refuses_none_and_a_required_format_without_suite_and_never_reads_an_outcome_line"
    usage = wrong_test_route.USAGE + "\n"
    lines = ("WRONG_TEST: the criterion contradicts nothing I can name",
             "WRONG_TEST: %s asserts the opposite of the criterion" % own_id,
             "WRONG_TEST: test_1621_no_such_case_exists_anywhere_in_the_tree asserts the opposite")
    results = []
    for number, line in enumerate(lines):
        report = tmp_path / ("report-%d.txt" % number)
        report.write_text("SUITE: make test\n" + line + "\n")
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own_id], cwd=ROOT)
        results.append((code, bare_route(stdout)))
    for argv in ([], [str(report)], [str(report), own_id, "extra"], ["", own_id], [str(report), ""], SPEC + [str(report)], SPEC + [str(report), own_id, "extra"], SPEC + ["", own_id], ["--spec", "", str(report), own_id]):
        code, stdout, stderr = run_cli(wrong_test_route, argv, cwd=ROOT)
        results.append((code, stdout, stderr))

    assert results == [(0, "repair %s\n" % own_id), (3, "revise\n"), (3, "revise\n")] + [(2, "", usage)] * 9


def test_main_3292_usage_on_a_bad_argument_list_names_repair_exhausted_and_exit_1(run_cli):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")

    code, stdout, stderr = run_cli(wrong_test_route, [])

    assert (code, stdout, "repair-exhausted" in stderr, "exit 1" in stderr) == (2, "", True, True)


def test_main_1621_routes_a_revise_green_report_in_the_revise_template_shape_to_a_red_over_the_contradicted_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n" % contradicted)
    report = tmp_path / "revise-green-report.txt"
    report.write_text(
        "OUTCOME: the revised green still fails the suite\n"
        "AGAINST_UNMODIFIED: N/A\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % contradicted + "CONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


@pytest.mark.tree_audit("the repository's own tests directories, searched for the case a WRONG_TEST names")
def test_main_1621_prints_revise_when_a_wrong_test_names_only_the_step_own_red_passed_as_a_pytest_node_id(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    monkeypatch.chdir(ROOT)
    own_case = "test_parse_reads_each_declared_format_refuses_none_and_a_required_format_without_suite_and_never_reads_an_outcome_line"
    own_id = "skills/tdd/scripts/tests/py/unit/test_report_formats" + ".py::" + own_case
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % own_case)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own_id], cwd=ROOT)

    assert (code, stdout) == (3, "revise\n")


def test_main_3135_exits_2_with_the_usage_and_nothing_on_stdout_when_spec_is_absent_even_if_a_ledger_step_matches(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    step = "a wheel turns ⟦criterion 1⟧"
    later = "a cog never moves alone ⟦criterion 2⟧"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-77.md").write_text("# Plan for #77\n\n- [ ] %s\n- [ ] %s\n" % (step, later))
    monkeypatch.setenv("VERI_STEP", step)
    monkeypatch.setenv("VERI_ISSUE", "77")
    report = tmp_path / "verify-green.out"
    report.write_text("MISSING_TEST: cog never moves\nVERDICT: REJECT\n")

    code, stdout, stderr = run_cli(wrong_test_route, [str(report), "test_a_wheel_turns"], cwd=tmp_path)

    assert (code, stdout) == (2, "")
    assert stderr.startswith("usage: wrong-test-route.sh --spec <spec-file> ")


def _bad_arity(run_cli, tmp_path, monkeypatch, extra):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    step = "a wheel turns ⟦criterion 1⟧"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-77.md").write_text("# Plan for #77\n\n- [ ] %s\n" % step)
    monkeypatch.setenv("VERI_STEP", step)
    monkeypatch.setenv("VERI_ISSUE", "77")
    report = tmp_path / "verify-green.out"
    report.write_text("MISSING_TEST: cog never moves\nVERDICT: REJECT\n")
    return run_cli(wrong_test_route, extra(report), cwd=tmp_path)


def test_main_3135_exits_2_with_the_usage_for_four_arguments_when_the_first_is_not_spec(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _bad_arity(
        run_cli, tmp_path, monkeypatch,
        lambda report: ["--other", str(tmp_path / "spec.md"), str(report), "test_a_wheel_turns"])

    assert (code, stdout) == (2, "")
    assert stderr.startswith("usage: wrong-test-route.sh --spec <spec-file> ")


def test_main_3135_exits_2_with_the_usage_for_three_arguments_naming_spec(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _bad_arity(
        run_cli, tmp_path, monkeypatch,
        lambda report: ["--spec", str(report), "test_a_wheel_turns"])

    assert (code, stdout) == (2, "")
    assert stderr.startswith("usage: wrong-test-route.sh --spec <spec-file> ")


def test_main_3292_usage_states_one_extra_repair_after_the_free_reroute_for_a_wrong_test_naming_no_case(run_cli):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")

    code, stdout, stderr = run_cli(wrong_test_route, [])

    assert (code, stdout, "one extra repair" in stderr, "free reroute" in stderr) == (2, "", True, True)
