"""In-process cases for veri/wrong_test_route.py: the route once the step's log or red record already holds something."""
import importlib

from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_1735_prints_revise_for_a_second_green_of_a_step_whose_log_already_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    first, second = "test_main_counts_a_repair_text_as_a_repair", "test_main_totals_an_invoice"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (first, second))
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh routes a contradicted case"
    monkeypatch.setenv("VERI_STEP", step)
    results = []
    for number, case in enumerate((first, second)):
        report = tmp_path / ("green-report-%d.txt" % number)
        report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % case + ("CONTRADICTS: %s\n" % case if number == 0 else ""))
        code, stdout, stderr = run_cli(
            wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)
        results.append((code, bare_route(stdout)))
        (tmp_path / ".tdd" / "events.jsonl").write_text(
            '{"event": "reroute", "step": "%s"}\n' % step)

    assert results == [(0, "red %s\n" % first), (3, "revise\n")]


def test_main_5030_prints_repair_of_the_own_case_for_a_wrong_test_naming_only_it_after_a_green_revise_event_of_the_step(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    own_id = "tests/py/unit/test_" + "ledger" + ".py::" + own
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh escalates a repeated wrong test of the own case"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "resume"}\n{"event": "revise", "step": "%s", "phase": "green", "budget": "2"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % own)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own_id], cwd=tmp_path)

    assert (code, stdout) == (0, "repair %s\n" % own_id)


def test_main_5030_escalates_to_repair_only_for_a_wrong_test_naming_the_own_case_after_a_green_phase_revise_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    own = "test_main_returns_zero"
    own_id = "tests/py/unit/test_" + "ledger" + ".py::" + own
    step = "wrong-test-route.sh escalates a repeated wrong test of the own case"
    monkeypatch.setenv("VERI_STEP", step)
    wrong_test = "SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % own
    resume = '{"event": "resume"}\n'
    revise = '{"event": "revise", "step": "%s", "phase": "%s", "budget": "2"}\n'
    results = []
    for directory, events, body in (
            ("green-wrong-test", resume + revise % (step, "green"), wrong_test),
            ("red-wrong-test", resume + revise % (step, "red"), wrong_test),
            ("green-reject", resume + revise % (step, "green"), "SUITE: make test\nVERDICT: REJECT\n"),
            ("other-step", resume + revise % ("another step of the plan", "green"), wrong_test),
            ("before-resume", revise % (step, "green") + resume, wrong_test)):
        repo = tmp_path / directory
        suite = repo / "tests" / "py" / "unit"
        suite.mkdir(parents=True)
        (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
        (repo / ".tdd").mkdir()
        (repo / ".tdd" / "events.jsonl").write_text(events)
        report = repo / "green-report.txt"
        report.write_text(body)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own_id], cwd=repo)
        results.append((directory, code, stdout))

    assert results == [("green-wrong-test", 0, "repair %s\n" % own_id),
                       ("red-wrong-test", 3, "revise\n"),
                       ("green-reject", 3, "revise\n"),
                       ("other-step", 3, "revise\n"),
                       ("before-resume", 3, "revise\n")]


def test_main_5030_prints_revise_for_a_wrong_test_naming_only_the_own_case_after_a_green_revise_event_once_the_step_rerouted(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    own_id = "tests/py/unit/test_" + "ledger" + ".py::" + own
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh escalates a repeated wrong test of the own case"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "resume"}\n{"event": "reroute", "step": "%s", "kind": "repair"}\n'
        '{"event": "revise", "step": "%s", "phase": "green", "budget": "2"}\n' % (step, step))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % own)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own_id], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1765_prints_repair_for_a_wrong_test_naming_a_pytest_function_in_the_step_red_record_even_the_own_target(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own, added = "test_main_returns_zero", "test_main_totals_an_invoice"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (own, added))
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh repairs a case red added"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\ncase: %s\n" % (own, added))
    results = []
    for number, case in enumerate((added, own)):
        report = tmp_path / ("green-report-%d.txt" % number)
        report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % case)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)
        results.append((code, bare_route(stdout)))

    assert results == [(0, "repair %s\n" % added), (0, "repair %s\n" % own)]


def test_main_1765_prints_red_for_a_wrong_test_naming_an_older_case_in_the_same_file_as_a_red_record_case(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    older, added = "test_main_totals_an_invoice", "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh keeps red for an older case in a red file"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % older + "CONTRADICTS: %s\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_1765_prints_red_for_a_wrong_test_naming_an_older_case_when_the_red_record_names_no_case_only_its_file(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    older, edited = "test_main_totals_an_invoice", "test_main_returns_zero"
    name = suite / ("test_" + "ledger" + ".py")
    name.write_text("def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, edited))
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh never routes a case-less record by file"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("%s  %s\n" % ("0" * 64, name.relative_to(tmp_path)))
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % older + "CONTRADICTS: %s\n" % older)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), edited], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % older)


def test_main_1765_prints_repair_for_a_wrong_test_naming_an_existing_case_the_step_red_edited_and_listed_in_its_record(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    older, edited = "test_main_totals_an_invoice", "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def %s():\n    pass\n\ndef %s():\n    assert True\n" % (older, edited))
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh repairs a case red edited"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % edited)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % edited)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), older], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % edited)


def test_main_1765_prints_revise_for_a_wrong_test_naming_a_case_outside_the_step_red_record_and_in_no_suite(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    added, outside = "test_main_returns_zero", "test_main_totals_an_invoice"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh revises for a case outside the red record"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % outside)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), added], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1765_prints_revise_for_a_wrong_test_naming_a_red_record_case_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    added = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % added)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh bounds a repair by the shared reroute bound"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "reroute", "step": "%s"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % added)

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "test_other"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1808_prints_revise_and_exits_3_for_a_product_defect_reject_and_for_a_missing_test_line_with_an_empty_behaviour(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_STEP", "wrong-test-route.sh keeps product defects on revise")
    defect = tmp_path / "defect-report.txt"
    defect.write_text("VERDICT: REJECT\nREASON: the function returns the wrong exit code for an empty list\n")
    empty = tmp_path / "empty-report.txt"
    empty.write_text("VERDICT: REJECT\nREASON: a line is unpinned\nMISSING_TEST:   \n")

    answers = [run_cli(wrong_test_route, SPEC + [str(r), "test_other"], cwd=tmp_path)[:2]
               for r in (defect, empty)]

    assert answers == [(3, "revise\n"), (3, "revise\n")]


def test_main_1977_prints_revise_when_the_step_reroute_event_follows_a_line_of_the_log_that_is_not_json(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    case = "test_main_counts_a_repair_text_as_a_repair"
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n\ndef %s():\n    pass\n" % case)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh reads past a line that is not JSON"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        'this line is not json\n{"event": "reroute", "step": "%s"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % case)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_3292_prints_repair_of_the_step_own_case_for_a_wrong_test_naming_no_case_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh repairs an unnamed wrong test after the free reroute"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "reroute", "step": "%s"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the red case omits the required environment stub and asserts a payload field the upstream never sends\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_3292_prints_repair_of_the_step_own_case_for_a_green_report_saying_wrong_test_in_prose_without_a_wrong_test_line_and_naming_no_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "This is a WRONG_TEST situation: the red assertion cannot hold because the fixture holds a second matching issue\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_3292_prints_repair_exhausted_and_exits_1_for_a_wrong_test_naming_no_case_once_the_log_holds_a_repair_reroute_after_the_first(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh bounds an unnamed wrong test repair"
    monkeypatch.setenv("VERI_STEP", step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: the red case asserts a count the fixture cannot give\n")
    events = tmp_path / ".tdd" / "events.jsonl"
    first = '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step
    results = []
    for log in (first, first + '{"event": "reroute", "step": "%s", "kind": "repair"}\n' % step):
        events.write_text(log)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)
        results.append((code, bare_route(stdout)))

    assert results == [(0, "repair %s\n" % own), (1, "repair-exhausted %s\n" % own)]


def test_main_3292_keeps_repair_for_a_log_holding_only_a_repair_reroute_and_revise_for_a_wrong_test_naming_a_case_after_a_later_repair(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    other = "test_main_prints_nothing"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n\n\ndef %s():\n    pass\n" % (own, other))
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh bounds an unnamed wrong test repair only"
    monkeypatch.setenv("VERI_STEP", step)
    unnamed = tmp_path / "unnamed-report.txt"
    unnamed.write_text("SUITE: make test\nWRONG_TEST: the red case asserts a count the fixture cannot give\n")
    named = tmp_path / "named-report.txt"
    named.write_text("SUITE: make test\nWRONG_TEST: %s asserts a count the fixture cannot give\n" % other)
    events = tmp_path / ".tdd" / "events.jsonl"
    repair = '{"event": "reroute", "step": "%s", "kind": "repair"}\n' % step
    first = '{"event": "reroute", "step": "%s", "kind": "red"}\n' % step
    results = []
    for report, log in ((unnamed, repair), (named, first + repair)):
        events.write_text(log)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)
        results.append((code, bare_route(stdout)))

    assert results == [(0, "repair %s\n" % own), (3, "revise\n")]


def test_main_3292_prints_revise_for_a_green_report_whose_only_wrong_test_mention_is_negated_or_quoted(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    results = []
    for label, line in (
            ("negated", "REJECT: product defect, this is not a WRONG_TEST, the code returns 1"),
            ("quoted", 'the green said "WRONG_TEST" but named nothing')):
        report = tmp_path / ("green-report-%s.txt" % label)
        report.write_text("SUITE: make test\n%s\n" % line)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)
        results.append((label, code, bare_route(stdout)))

    assert results == [("negated", 3, "revise\n"), ("quoted", 3, "revise\n")]


def test_main_3292_routes_a_quoted_wrong_test_mention_to_revise_like_a_negated_one_and_an_unquoted_claim_to_repair(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    results = []
    for label, line in (
            ("negated", "REJECT: product defect, this is not a WRONG_TEST, the code returns 1"),
            ("quoted", "REJECT: product defect, the log line 'WRONG_TEST' is printed by the code under test"),
            ("unquoted", "REJECT: this is a WRONG_TEST, the red case asserts a count the fixture cannot give")):
        report = tmp_path / ("green-report-%s.txt" % label)
        report.write_text("SUITE: make test\n%s\n" % line)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)
        results.append((label, code, bare_route(stdout)))

    assert results == [("negated", 3, "revise\n"), ("quoted", 3, "revise\n"),
                       ("unquoted", 0, "repair %s\n" % own)]


def test_main_3292_criterion_3_prints_revise_and_exits_3_for_a_wrong_test_line_whose_body_is_none_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh answers revise for a none wrong test after the free reroute"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "reroute", "step": "%s"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: none\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")
