"""In-process cases for veri/wrong_test_route.py: how a report's lines may be written (indented, bulleted, none)."""
import importlib

import pytest
from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_1932_prints_repair_of_the_step_own_case_when_the_wrong_test_line_faults_it_and_cites_another_as_the_example_and_the_step_has_no_red_record(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_conductor_sessions_prices_a_turn_at_the_rates_of_the_model_its_record_names_1859"
    example = "test_issue_1815_a_conductor_turn_is_priced_from_the_prices_price_table"
    (suite / ("test_" + "metrics" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (example, own))
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "conductor sessions price a turn at its model's rates, no red record")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s patches veri.prices.PRICES, which metrics never reads;"
        " the correct example is %s, which patches metrics.prices.PRICES\n" % (own, example))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_1932_prints_repair_of_the_step_own_case_when_the_wrong_test_line_faults_it_and_cites_another_as_the_example_and_the_red_record_names_only_its_file(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_conductor_sessions_prices_a_turn_at_the_rates_of_the_model_its_record_names_1859"
    example = "test_issue_1815_a_conductor_turn_is_priced_from_the_prices_price_table"
    name = suite / ("test_" + "metrics" + ".py")
    name.write_text("def %s():\n    pass\n\ndef %s():\n    pass\n" % (example, own))
    (tmp_path / ".tdd").mkdir()
    step = "conductor sessions price a turn at its model's rates, file-only record"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("%s  %s\n" % ("0" * 64, name.relative_to(tmp_path)))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s patches veri.prices.PRICES, which metrics never reads;"
        " the correct example is %s, which patches metrics.prices.PRICES\n" % (own, example))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_1932_prints_repair_of_the_step_own_case_when_the_wrong_test_line_faults_it_and_cites_another_as_the_example_and_the_red_record_names_it_as_a_path_and_id(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_conductor_sessions_prices_a_turn_at_the_rates_of_the_model_its_record_names_1859"
    example = "test_issue_1815_a_conductor_turn_is_priced_from_the_prices_price_table"
    name = suite / ("test_" + "metrics" + ".py")
    name.write_text("def %s():\n    pass\n\ndef %s():\n    pass\n" % (example, own))
    (tmp_path / ".tdd").mkdir()
    step = "conductor sessions price a turn at its model's rates, path and id record"
    monkeypatch.setenv("VERI_STEP", step)
    own_id = "%s::%s" % (name.relative_to(tmp_path), own)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % own_id)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s patches veri.prices.PRICES, which metrics never reads;"
        " the correct example is %s, which patches metrics.prices.PRICES\n" % (own, example))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own_id], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_1932_prints_revise_when_a_missing_test_line_is_indented_as_a_quote_inside_prose(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "an indented quote is not a route line")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "The verifier's last report read:\n\n"
        "    MISSING_TEST: the router ignores quoted lines\n\n"
        "which I could not satisfy.\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1932_prints_red_over_the_case_a_bulleted_superseded_line_names(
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
    step = "solvable-issues.sh usage mentions --not-running, a bulleted superseded line"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: - %s\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_1932_prints_revise_when_the_missing_test_line_says_none(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "MISSING_TEST: NONE names no behaviour")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nMISSING_TEST: NONE\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1932_prints_red_over_the_one_case_a_backticked_superseded_line_names_before_a_backticked_reason(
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
    step = "solvable-issues.sh usage mentions --not-running, a backticked case and reason"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: `%s` asserts the old `usage`\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


@pytest.mark.parametrize("indent", [" ", "  ", "   "])
def test_main_1957_prints_revise_when_a_wrong_test_line_is_indented_by_one_to_three_spaces_since_it_is_prose(
        indent, run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    (suite / "test_ledger.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n" % contradicted)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "a space-indented quote is not a route line")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\n%sWRONG_TEST: %s asserts the opposite\n" % (indent, contradicted))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1932_prints_revise_when_a_wrong_test_line_is_indented_by_a_tab_inside_prose(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    (suite / "test_ledger.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n" % contradicted)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "a tab-indented quote is not a route line")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "The verifier's last report read:\n\n"
        "\tWRONG_TEST: %s asserts the opposite of the criterion\n\n"
        "which I could not satisfy.\n" % contradicted)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1932_prints_red_over_the_case_a_star_bulleted_superseded_line_names(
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
    step = "solvable-issues.sh usage mentions --not-running, a star-bulleted superseded line"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: * %s\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_1932_prints_revise_with_nothing_on_stderr_when_missing_test_none_precedes_a_well_formed_missing_test_line(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "MISSING_TEST: NONE stops the search")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "MISSING_TEST: NONE\n"
        "MISSING_TEST: the router ignores quoted lines\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout, stderr) == (3, "revise\n", "")


def test_main_2845_prints_revise_and_exits_3_for_a_reject_whose_missing_test_line_is_lower_case_none_with_trailing_text(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "wrong-test-route.sh treats none as no missing test")
    report = tmp_path / "verify-green-report.txt"
    report.write_text(
        "VERDICT: REJECT\n"
        "REASON: the extra handling should be removed\n"
        "MISSING_TEST: none; the extra handling should be removed, not tested.\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_other"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_2845_prints_revise_and_exits_3_for_a_reject_whose_missing_test_line_is_capitalised_none_none_with_a_full_stop_or_none_with_a_dash_and_text(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "wrong-test-route.sh treats none as no missing test")
    answers = []
    for i, line in enumerate(["None", "NONE.", "none - the extra handling should be removed"]):
        report = tmp_path / ("verify-green-report-%d.txt" % i)
        report.write_text("VERDICT: REJECT\nREASON: remove the extra handling\nMISSING_TEST: %s\n" % line)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_other"], cwd=tmp_path)
        answers.append((code, stdout))

    assert answers == [(3, "revise\n")] * 3


def test_main_5344_prints_revise_and_exits_3_for_a_missing_test_claim_whatever_later_step_it_matches_and_however_many_missing_reroutes_the_log_holds(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    own = "test_main_returns_zero"
    own_id = "tests/py/unit/test_" + "ledger" + ".py::" + own
    step = "wrong-test-route.sh totals an invoice ⟦criterion 1⟧"
    later_step = "wrong-test-route.sh rounds an invoice total to cents ⟦criterion 1⟧"
    behaviour = "wrong-test-route.sh rounds an invoice total to cents"
    monkeypatch.setenv("VERI_STEP", step)
    monkeypatch.setenv("VERI_ISSUE", "7")
    missing = '{"event": "reroute", "step": "%s", "kind": "missing"}\n' % step
    results = []
    for directory, events in (("plain", ""), ("later-step", ""), ("exhausted", missing * 3)):
        repo = tmp_path / directory
        suite = repo / "tests" / "py" / "unit"
        suite.mkdir(parents=True)
        (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
        (repo / ".tdd").mkdir()
        (repo / ".tdd" / "events.jsonl").write_text(events)
        if directory == "later-step":
            (repo / ".tdd" / "issue-7.md").write_text("- [ ] %s\n- [ ] %s\n" % (step, later_step))
        spec = repo / ".tdd" / "issue-7-spec.md"
        spec.write_text("## Acceptance criteria\n\n- [ ] %s\n" % behaviour)
        report = repo / "green-report.txt"
        report.write_text("SUITE: make test\nMISSING_TEST: %s\n" % behaviour)
        code, stdout, stderr = run_cli(wrong_test_route, ["--spec", str(spec), str(report), own_id], cwd=repo)
        results.append((directory, code, stdout))

    assert results == [("plain", 3, "revise\n"), ("later-step", 3, "revise\n"), ("exhausted", 3, "revise\n")]
