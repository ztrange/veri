"""In-process cases for veri/wrong_test_route.py: the file a route names for a case, and the prep route."""
import importlib
import shlex

import pytest
from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_3367_prints_red_with_the_file_that_defines_a_bare_named_contradicted_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_usage_output_on_a_missing_argument_is_unchanged"
    (suite / "test_emitted_text.py").write_text("def %s():\n    pass\n" % contradicted)
    (suite / "test_tick_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % contradicted + "CONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (0, "red tests/py/unit/test_emitted_text.py::%s\n" % contradicted)


def test_main_3367_prints_a_file_qualified_contradicted_id_as_given_without_resolving_a_file_again(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    qualified = "test_odd::case"
    (suite / "test_odd.py").write_text("def %s():\n    pass\n" % qualified)
    (suite / "test_tick_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nCONTRADICTS: `%s`\n" % qualified)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (0, "red %s\n" % qualified)


def test_main_3367_prints_repair_with_the_file_of_the_red_test_id_for_the_step_own_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / "test_ledger.py").write_text("def %s():\n    pass\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the red case omits the required environment stub and asserts a payload field the upstream never sends\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "tests/py/unit/test_ledger.py::" + own], cwd=tmp_path)

    assert (code, stdout) == (0, "repair tests/py/unit/test_ledger.py::%s\n" % own)


def test_main_3367_prints_supersede_with_the_file_of_each_older_case_a_green_report_lists_by_bare_name(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    first, second = "test_main_prints_usage_on_no_arguments", "test_main_prints_usage_on_a_bad_flag"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    assert USAGE\n\ndef %s():\n    pass\n" % (first, added))
    (suite / "test_emitted.py").write_text("def %s():\n    assert USAGE\n" % second)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\nSUPERSEDED: %s\n" % (first, second))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (0, "supersede tests/py/unit/test_solvable.py::%s tests/py/unit/test_emitted.py::%s\n" % (first, second))


def test_main_3367_prints_red_with_the_file_a_contradicts_id_gives_even_when_another_file_defines_the_same_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_usage_output_on_a_missing_argument_is_unchanged"
    for name in ("test_aaa.py", "test_zzz.py", "test_mmm.py"):
        (suite / name).write_text("def %s():\n    pass\n" % contradicted)
    (suite / "test_tick_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\nCONTRADICTS: tests/py/unit/test_zzz.py::%s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (0, "red tests/py/unit/test_zzz.py::%s\n" % contradicted)


def test_main_3367_exits_2_printing_no_route_for_a_bare_contradicted_case_defined_in_more_than_one_test_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    contradicted = "test_usage_output_on_a_missing_argument_is_unchanged"
    for name in ("test_aaa.py", "test_zzz.py"):
        (suite / name).write_text("def %s():\n    pass\n" % contradicted)
    (suite / "test_tick_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nCONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def test_main_3367_exits_2_printing_no_route_and_no_file_for_a_bare_contradicted_case_no_test_file_defines(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / "test_emitted_text.py").write_text("def test_some_other_case():\n    pass\n")
    (suite / "test_tick_ledger.py").write_text("def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: test_a_case_nobody_defines asserts the opposite of the criterion\n"
        "CONTRADICTS: test_a_case_nobody_defines\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def _lone_superseded_3367(run_cli, tmp_path, monkeypatch, files, superseded="test_a"):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_tick_ledger.py").write_text("def %s():\n    pass\n" % added)
    for name in files:
        (suite / name).write_text("def test_a():\n    pass\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "solvable-issues.sh usage mentions --not-running, one case superseded")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s pins the old usage\nSUPERSEDED: %s\n" % (superseded, superseded))
    return run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)


def test_main_3367_prints_red_with_the_file_that_defines_the_one_superseded_case_a_green_report_names_by_bare_name(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _lone_superseded_3367(run_cli, tmp_path, monkeypatch, ["test_emitted_text.py"])

    assert (code, stdout) == (0, "red tests/py/unit/test_emitted_text.py::test_a\n")


def test_main_3367_exits_2_printing_no_route_for_the_one_superseded_case_more_than_one_test_file_defines(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _lone_superseded_3367(
        run_cli, tmp_path, monkeypatch, ["test_aaa.py", "test_zzz.py"])

    assert (code, stdout) == (2, "")


def test_main_3367_exits_2_printing_no_route_for_the_one_superseded_case_no_test_file_defines(
        run_cli, tmp_path, monkeypatch):
    code, stdout, stderr = _lone_superseded_3367(
        run_cli, tmp_path, monkeypatch, ["test_emitted_text.py"], superseded="test_a_case_nobody_defines")

    assert (code, stdout) == (2, "")


def test_main_3367_exits_2_printing_no_route_for_two_superseded_cases_one_of_them_defined_in_more_than_one_test_file(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_tick_ledger.py").write_text("def %s():\n    pass\n\ndef test_b():\n    pass\n" % added)
    for name in ("test_aaa.py", "test_zzz.py"):
        (suite / name).write_text("def test_a():\n    pass\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "solvable-issues.sh usage mentions --not-running, two cases superseded")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: test_a\nSUPERSEDED: test_b\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def test_main_3367_prints_supersede_with_the_file_of_each_of_two_js_ts_titles_a_green_report_lists_as_superseded(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "  it('rejects an empty name', () => {});\n"
        "  it('rejects a long name', () => {});\n"
        "});\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "foo accepts names, two superseded titles")
    report = tmp_path / "green-report.txt"
    report.write_text('SUITE: make test\nSUPERSEDED: "rejects an empty name"\nSUPERSEDED: "rejects a long name"\n')

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, shlex.split(stdout), stderr) == (
        0, ["supersede", "foo.test.ts::rejects an empty name", "foo.test.ts::rejects a long name"], "")


def test_main_3543_prints_repair_for_a_wrong_test_backticking_a_defined_other_case_beside_backticked_non_case_values(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own, other = "test_main_returns_zero", "test_main_keeps_other"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (own, other))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` asserts no `zq7marker` in the `command` field, which is plain by design\n" % other)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_3543_prints_repair_for_a_wrong_test_whose_backticked_values_resolve_to_no_defined_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the fixture puts `zq7marker` in the `command` field, which is plain by design\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


@pytest.mark.parametrize("value", ["zq7marker_old", "a b", "x.y"])
def test_main_3543_prints_repair_of_its_own_case_for_a_wrong_test_whose_only_backticked_value_of_any_shape_resolves_to_no_defined_case(
        run_cli, tmp_path, value):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def %s():\n    record = {'command': '%s'}\n" % (own, value))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the fixture puts `%s` in the plain `command` field, which is plain by design\n" % value)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_3543_prints_revise_when_a_wrong_test_backticks_the_own_describe_qualified_title_no_file_spells_whole(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "foo.test.ts").write_text(
        "describe('foo', () => {\n"
        "  it('accepts a name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `foo accepts a name` contradicts the criterion\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "foo.test.ts::foo accepts a name"], cwd=tmp_path)

    assert (code, stdout, stderr) == (3, "revise\n", "")


def test_main_3785_exits_2_with_nothing_on_stdout_for_a_superseded_case_that_resolves_to_no_test_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, superseded name unresolved"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: test_main_prints_usage_on_no_arguments\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def test_main_3785_exits_2_with_nothing_on_stdout_for_a_superseded_case_defined_in_more_than_one_test_file_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    for name in ("test_aaa.py", "test_zzz.py"):
        (suite / name).write_text("def test_a():\n    pass\n")
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, superseded name ambiguous"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: test_a\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def test_main_3785_exits_2_with_nothing_on_stdout_for_a_contradicted_case_that_resolves_to_no_test_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, contradicted name unresolved"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nCONTRADICTS: test_main_prints_usage_on_no_arguments\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def test_main_3785_prints_prep_naming_each_resolvable_superseded_case_other_than_the_own_red_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = ["test_main_prints_usage_on_no_arguments", "test_main_prints_usage_on_a_bad_flag"]
    (suite / "test_solvable.py").write_text(
        "".join("def %s():\n    pass\n\n" % name for name in older + [added]))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, prep after a spent reroute"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\n" + "".join("SUPERSEDED: %s\n" % name for name in older))

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    words = bare_route(stdout).split()
    assert (code, words[:1], sorted(words[1:])) == (
        0, ["prep"], sorted("tests/py/test_solvable.py::%s" % name for name in older))


def test_main_3785_prints_prep_naming_the_resolvable_contradicted_case_other_than_the_own_red_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    older = "test_main_prints_usage_on_no_arguments"
    (suite / "test_solvable.py").write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, prep for a contradicted case"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nCONTRADICTS: %s\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout).split()) == (
        0, ["prep", "tests/py/test_solvable.py::" + older])


def test_main_3785_prints_revise_and_exits_3_for_a_green_report_whose_superseded_and_contradicts_lines_name_no_case_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, no case named after a reroute"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED:\nCONTRADICTS:\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_3785_prints_revise_and_exits_3_for_a_green_report_whose_superseded_line_names_only_the_own_red_case_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py"
    suite.mkdir(parents=True)
    added = "test_main_prints_the_usage_with_not_running"
    (suite / "test_solvable.py").write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "solvable-issues.sh usage mentions --not-running, only the own case superseded"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nSUPERSEDED: %s\n" % added)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")
