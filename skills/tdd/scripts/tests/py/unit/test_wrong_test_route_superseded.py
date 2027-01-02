"""In-process cases for veri/wrong_test_route.py: SUPERSEDED lines."""
import importlib

import pytest
from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_1862_prints_supersede_naming_every_older_case_a_green_report_lists_as_superseded_when_a_step_changes_a_usage_string_two_of_them_compare_against(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    first, second = "test_main_prints_usage_on_no_arguments", "test_main_prints_usage_on_a_bad_flag"
    (suite / "test_solvable.py").write_text(
        "USAGE = 'usage: solvable-issues.sh'\n\n"
        "def %s():\n    assert USAGE\n\n"
        "def %s():\n    assert USAGE\n\n"
        "def %s():\n    pass\n" % (first, second, added))
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\nSUPERSEDED: %s\n" % (first, second))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "supersede %s %s\n" % (first, second))


def test_main_1862_prints_revise_when_superseded_lines_are_joined_by_a_wrong_test_naming_another_older_case_the_step_does_not_supersede(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    first, second = "test_main_prints_usage_on_no_arguments", "test_main_prints_usage_on_a_bad_flag"
    unrelated = "test_main_totals_an_invoice"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n\ndef %s():\n    pass\n\ndef %s():\n    pass\n"
        % (first, second, unrelated, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, one case not superseded"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\nSUPERSEDED: %s\nSUPERSEDED: %s\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % (first, second, unrelated))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1865_prints_red_over_another_existing_case_a_wrong_test_line_says_contradicts_the_step_criterion(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own, contradicting = "test_main_prices_a_turn_at_the_rates_of_its_model", "test_main_totals_an_invoice"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (own, contradicting))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s contradicts the step's criterion, it asserts the opposite\n" % contradicting + "CONTRADICTS: %s\n" % contradicting)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicting)


def test_main_1865_prints_repair_of_the_step_own_case_when_the_wrong_test_line_faults_it_and_cites_another_existing_case_only_as_the_pattern_to_follow(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_conductor_sessions_prices_a_turn_at_the_rates_of_the_model_its_record_names_1859"
    pattern = "test_issue_1815_a_conductor_turn_is_priced_from_the_prices_price_table"
    (suite / ("test_" + "metrics" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (pattern, own))
    (tmp_path / ".tdd").mkdir()
    step = "conductor sessions price a turn at its model's rates"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s patches veri.prices.PRICES, which metrics never reads;"
        " the correct pattern is %s, which patches metrics.prices.PRICES\n" % (own, pattern))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_1865_prints_revise_when_every_missing_test_line_is_empty(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "wrong-test-route.sh falls back on empty missing test lines")
    report = tmp_path / "verify-green-report.txt"
    report.write_text(
        "VERDICT: REJECT\n"
        "MISSING_TEST:\n"
        "MISSING_TEST:   \n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_other"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1865_prints_red_over_the_one_case_a_green_report_lists_as_superseded(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, one case superseded"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_1865_prints_red_over_the_one_case_the_remaining_superseded_lines_name_when_another_superseded_line_is_empty(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, an empty superseded line"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED:\nSUPERSEDED: %s\nSUPERSEDED:   \n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_1865_prints_red_over_the_one_case_a_superseded_line_names_in_backticks(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, a backticked superseded line"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: `%s`\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_3654_prints_red_over_the_defined_case_a_superseded_line_names_by_its_parametrized_id(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "import pytest\n\n@pytest.mark.parametrize('n, expected', [(1, 2), (4, 5)])\n"
        "def %s(n, expected):\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, a parametrized superseded id"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: `%s[4-expected1]`\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_3654_exits_2_for_a_superseded_parametrized_id_whose_bare_name_has_no_def(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, an undefined parametrized superseded id"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: `test_nobody_defines_this[4-expected1]`\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout, "no defined test case resolves" in stderr) == (2, "", True)


def test_main_3654_prints_red_over_the_defined_case_a_wrong_test_contradicts_by_its_parametrized_id(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    (suite / "test_ledger.py").write_text(
        "import pytest\n\ndef test_main_returns_zero():\n    pass\n\n"
        "@pytest.mark.parametrize('n', [1, 2])\ndef %s(n):\n    pass\n" % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s[2] asserts the opposite of the criterion\n" % contradicted
        + "CONTRADICTS: %s[2]\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


@pytest.mark.parametrize("indent", [" ", "  ", "   "])
def test_main_1957_prints_revise_when_a_superseded_line_is_indented_by_one_to_three_spaces_since_it_is_prose(
        indent, run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, an indented superseded line"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\n%sSUPERSEDED: %s\n" % (indent, older))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1865_prints_red_over_the_one_case_a_superseded_line_names_before_a_trailing_reason(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, a superseded line with a reason"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s asserts the old usage\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_1865_prints_repair_keeping_the_superseded_cases_a_repair_report_also_carries(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    own = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, own))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, a repair carrying a superseded case"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\nWRONG_TEST: %s asserts the wrong usage\nSUPERSEDED: %s\n" % (own, older))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s %s\n" % (own, older))


def test_main_2568_prints_red_over_the_one_superseded_case_when_the_step_reroute_event_precedes_a_resume_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, rerouted before a resume"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n{"event": "resume"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_2568_prints_revise_and_exits_3_for_the_one_superseded_case_when_the_step_log_holds_a_red_reroute_and_no_resume_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, rerouted with no resume"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the old usage\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def _superseded_2568(run_cli, tmp_path, monkeypatch, label, events, wrong_test=False):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, " + label
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join('{"event": "%s", "step": "%s", "kind": "red"}\n' % (e, step) for e in events))
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\n" + (
        "WRONG_TEST: %s asserts the old usage\n" if wrong_test else "SUPERSEDED: %s\n") % older)
    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)
    return (code, stdout), older


def test_main_2568_prints_revise_and_exits_3_for_the_one_superseded_case_when_a_red_reroute_follows_the_latest_of_two_resume_events(
        run_cli, tmp_path, monkeypatch):
    answer, _ = _superseded_2568(run_cli, tmp_path, monkeypatch, "rerouted after the latest resume",
                                 ["reroute", "resume", "reroute", "resume", "reroute"], wrong_test=True)

    assert answer == (3, "revise\n")


def test_main_2568_prints_red_over_the_one_superseded_case_when_the_only_red_reroute_sits_between_two_resume_events(
        run_cli, tmp_path, monkeypatch):
    answer, older = _superseded_2568(run_cli, tmp_path, monkeypatch, "rerouted between two resumes",
                                     ["resume", "reroute", "resume"])

    assert (answer[0], bare_route(answer[1])) == (0, "red %s\n" % older)


def test_main_1865_exits_2_for_a_lone_superseded_line_naming_a_case_no_test_file_defines(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "solvable-issues.sh usage mentions --not-running, a ghost superseded case")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: test_a_case_nobody_defines\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (2, "")
