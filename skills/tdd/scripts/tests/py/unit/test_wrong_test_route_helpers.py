"""In-process cases for veri/wrong_test_route.py: a WRONG_TEST line that names a helper, not a case."""
import importlib

import pytest
from wrong_test_route_support import SPEC

from conftest import bare_route


def test_main_2172_prints_fixture_with_the_test_file_path_when_a_wrong_test_names_a_python_helper_with_no_test_prefix(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "backend" / "tests"
    suite.mkdir(parents=True)
    (suite / "test_router.py").write_text(
        "def admin_on_clock(client):\n    client.post('/admin/password')\n\n"
        "def test_session_expires():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `admin_on_clock` sets a password without the injected clock\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_session_expires"], cwd=tmp_path)

    assert (code, stdout) == (0, "fixture backend/tests/test_router.py admin_on_clock\n")


def test_main_2172_prints_repair_of_its_own_case_when_a_wrong_test_names_a_python_method_without_test_prefix_defined_only_in_a_test_class(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "test_router.py").write_text(
        "class TestRouter:\n"
        "    def admin_on_clock(self, client):\n        client.post('/admin/password')\n\n"
        "    def test_session_expires(self):\n        pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `admin_on_clock` sets a password without the injected clock\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_session_expires"], cwd=tmp_path)

    assert (code, stdout) == (0, "repair test_session_expires\n")


def test_main_2172_prints_fixture_for_a_ts_function_helper_in_a_test_ts_file_and_repair_when_it_sits_only_in_a_non_test_ts_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    helper = "async function adminOnClock(app) {\n  await app.post('/admin/password');\n}\n"
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `adminOnClock` sets a password without the injected clock\n")
    with_test = tmp_path / "with-test"
    (with_test / "backend" / "src").mkdir(parents=True)
    (with_test / "backend" / "src" / "router.test.ts").write_text(
        helper + "it('expires an idle session', () => {});\n")

    without_test = tmp_path / "without-test"
    (without_test / "backend" / "src").mkdir(parents=True)
    (without_test / "backend" / "src" / "router.ts").write_text(helper)
    (without_test / "backend" / "src" / "router.test.ts").write_text(
        "it('expires an idle session', () => {});\n")

    found = run_cli(wrong_test_route, SPEC + [str(report), "expires an idle session"], cwd=with_test)
    missed = run_cli(wrong_test_route, SPEC + [str(report), "expires an idle session"], cwd=without_test)

    assert (found[0], found[1]) == (0, "fixture backend/src/router.test.ts adminOnClock\n")
    assert (missed[0], missed[1]) == (0, "repair 'expires an idle session'\n")


def test_main_2172_prints_fixture_for_a_const_arrow_helper_in_a_spec_file_and_a_const_function_expression_helper_in_a_tests_directory_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `adminOnClock` sets a password without the injected clock\n")
    arrow = tmp_path / "arrow"
    (arrow / "backend" / "src").mkdir(parents=True)
    (arrow / "backend" / "src" / "router.spec.ts").write_text(
        "const adminOnClock = async (app) => {\n  await app.post('/admin/password');\n};\n"
        "it('expires an idle session', () => {});\n")
    expression = tmp_path / "expression"
    (expression / "backend" / "__tests__").mkdir(parents=True)
    (expression / "backend" / "__tests__" / "router.ts").write_text(
        "const adminOnClock = function (app) {\n  return app.post('/admin/password');\n};\n"
        "it('expires an idle session', () => {});\n")

    first = run_cli(wrong_test_route, SPEC + [str(report), "expires an idle session"], cwd=arrow)
    second = run_cli(wrong_test_route, SPEC + [str(report), "expires an idle session"], cwd=expression)

    assert (first[0], first[1], second[0], second[1]) == (
        0, "fixture backend/src/router.spec.ts adminOnClock\n",
        0, "fixture backend/__tests__/router.ts adminOnClock\n")


def test_main_2172_prints_red_when_a_wrong_test_name_is_both_a_js_it_title_and_a_helper_and_revise_when_it_is_found_nowhere(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    shared = tmp_path / "shared"
    (shared / "backend" / "src").mkdir(parents=True)
    (shared / "backend" / "src" / "router.test.ts").write_text(
        "function adminOnClock(app) {\n  return app.post('/admin/password');\n}\n"
        "it('adminOnClock', () => {});\n"
        "it('expires an idle session', () => {});\n")
    nowhere = tmp_path / "nowhere"
    nowhere.mkdir()
    (nowhere / "router.test.ts").write_text("it('expires an idle session', () => {});\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: `adminOnClock` sets a password without the clock\n" + "CONTRADICTS: `adminOnClock`\n")

    case = run_cli(wrong_test_route, SPEC + [str(report), "expires an idle session"], cwd=shared)
    missed = run_cli(wrong_test_route, SPEC + [str(report), "expires an idle session"], cwd=nowhere)

    assert (case[0], bare_route(case[1]), missed[0], missed[1]) == (0, "red adminOnClock\n", 2, "")


def test_main_2172_prints_revise_for_a_wrong_test_naming_a_helper_in_a_test_file_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "backend" / "src").mkdir(parents=True)
    (tmp_path / "backend" / "src" / "router.test.ts").write_text(
        "function adminOnClock(app) {\n  return app.post('/admin/password');\n}\n"
        "it('expires an idle session', () => {});\n")
    (tmp_path / ".tdd").mkdir()
    step = "the fixture route shares the step's one free reroute"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "reroute", "step": "%s"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: `adminOnClock` sets a password without the clock\n")

    code, stdout, _ = run_cli(wrong_test_route, SPEC + [str(report), "expires an idle session"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_3037_criterion_2_prints_fixture_with_the_own_file_when_the_helper_is_defined_there_and_in_another_test_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests"
    suite.mkdir()
    (suite / "test_a_other.py").write_text("def ran():\n    return 1\n")
    (suite / "test_z_own.py").write_text(
        "def ran():\n    return 2\n\ndef test_session_expires():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: `ran` is never set in the Red case\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "tests/test_z_own.py::test_session_expires"], cwd=tmp_path)

    assert (code, stdout) == (0, "fixture tests/test_z_own.py ran\n")


def test_main_4997_criterion_1_a_wrong_test_citing_an_own_file_helper_as_the_correct_pattern_routes_repair_of_the_own_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests"
    suite.mkdir()
    (suite / "test_wait_ci.py").write_text(
        "def ready_pr_checks(tmp_path):\n    return tmp_path\n\n"
        "def test_a_no_run_head_is_re_readied(tmp_path):\n    gh = tmp_path / 'gh'\n    assert gh\n")
    own = "tests/test_wait_ci.py::test_a_no_run_head_is_re_readied"
    report = tmp_path / "green-report.txt"
    answers = []
    for cited in ("`ready_pr_checks` is the correct fake to build it on.",
                  "build the fake as `ready_pr_checks` does."):
        report.write_text(
            "SUITE: make test\n"
            "WRONG_TEST: the Red case's inline fake `gh` serves no `check-runs?page=2`, so every read "
            "after the re-ready fails `unexpected`; %s\n" % cited)
        code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)
        answers.append((code, stdout))

    assert answers == [(0, "repair %s\n" % own)] * 2


@pytest.mark.parametrize("line", [
    "SUITE: make test, which builds the fake as `ready_pr_checks` does\n",
], ids=["suite-line"])
def test_main_4997_criterion_1_a_correct_pattern_phrase_outside_the_wrong_test_line_still_routes_fixture(
        run_cli, tmp_path, line):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests"
    suite.mkdir()
    (suite / "test_wait_ci.py").write_text(
        "def ready_pr_checks(tmp_path):\n    return tmp_path\n\n"
        "def test_a_no_run_head_is_re_readied(tmp_path):\n    gh = tmp_path / 'gh'\n    assert gh\n")
    own = "tests/test_wait_ci.py::test_a_no_run_head_is_re_readied"
    report = tmp_path / "green-report.txt"
    report.write_text(
        line + "WRONG_TEST: `ready_pr_checks` never sets the page cursor, so every read after the re-ready fails\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, stdout) == (0, "fixture tests/test_wait_ci.py ready_pr_checks\n"), stderr


@pytest.mark.parametrize("claim", [
    "The case pins production behaviour, not a fixture defect. The fixture `ready_pr_checks` is already repaired"
    " (it serves a `pull_request` `ci.yml`), and the case still fails `(2, 0) == (0, 1)` because `wait_ci.wait`"
    " re-readies only when the state is `skipped` (`wait_ci.py:341`), while a `none` head on a ready, mergeable PR"
    " exits 2 `no CI run for <sha>` at the grace (`ci_decision.py:159-166`). Making it pass needs the production"
    " change of the plain criterion-2 step (re-ready on the no-run grace, counted on the `reready` mark and"
    " `REREADY_BOUND`), which a `⟦fixture-repair⟧` step may not make. This step should be that green step, not a"
    " fixture repair.",
    "`ready_pr_checks` never sets the page cursor",
], ids=["verbatim-run-4992-report", "helper-named-as-the-defect"])
def test_main_4997_criterion_2_a_fixture_repair_step_wrong_test_never_routes_fixture(run_cli, tmp_path, claim):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests"
    suite.mkdir()
    (suite / "test_wait_ci.py").write_text(
        "def ready_pr_checks(tmp_path):\n    return tmp_path\n\n"
        "def test_a_no_run_head_is_re_readied(tmp_path):\n    gh = tmp_path / 'gh'\n    assert gh\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s\n" % claim)
    step = ("criterion 2: repairs the fixture 'ready_pr_checks' in tests/test_wait_ci.py, reproduced by a case in"
            " tests/test_wait_ci.py ⟦fixture-repair⟧")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "tests/test_wait_ci.py::test_a_no_run_head_is_re_readied"],
        env={"VERI_STEP": step}, cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n"), stderr


def test_main_5033_criterion_1_a_wrong_test_naming_an_own_file_helper_contradicting_the_own_case_routes_repair_of_it(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests"
    suite.mkdir()
    (suite / "test_sdk_mount.py").write_text(
        "def retry_panel(hook):\n    return hook.state\n\n"
        "def test_a_failed_mount_offers_a_retry_button(tmp_path):\n    assert retry_panel\n")
    own = "tests/test_sdk_mount.py::test_a_failed_mount_offers_a_retry_button"
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `retry_panel` renders no retry button, since it reads no `retry` from the hook\n"
        "CONTRADICTS: test_a_failed_mount_offers_a_retry_button\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, stdout) == (0, "repair %s\n" % own), stderr


def test_main_5033_criterion_2_a_wrong_test_naming_an_own_file_helper_and_the_own_case_routes_repair_of_it(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests"
    suite.mkdir()
    (suite / "test_sdk_mount.py").write_text(
        "def retry_panel(hook):\n    return hook.state\n\n"
        "def test_a_failed_mount_offers_a_retry_button(tmp_path):\n    assert retry_panel\n")
    own = "tests/test_sdk_mount.py::test_a_failed_mount_offers_a_retry_button"
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `retry_panel` renders no retry button, since it reads no `retry` from the hook,"
        " so test_a_failed_mount_offers_a_retry_button cannot pass\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, stdout) == (0, "repair %s\n" % own), stderr


def test_main_5240_prints_repair_of_the_own_case_for_a_wrong_test_quoting_only_a_function_defined_in_a_production_module(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_5240_releases_a_parked_issue"
    (suite / "test_dispatch.py").write_text("def %s():\n    pass\n" % own)
    production = tmp_path / "veri"
    production.mkdir()
    (production / "github.py").write_text("def rest_items(path):\n    return []\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the fake's paging check never returns an empty page, so `rest_items` never terminates\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_5240_prints_repair_of_the_own_case_for_a_wrong_test_quoting_only_a_production_function_once_the_step_log_holds_a_reroute_event(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_5240_releases_a_parked_issue"
    (suite / "test_dispatch.py").write_text("def %s():\n    pass\n" % own)
    production = tmp_path / "veri"
    production.mkdir()
    (production / "github.py").write_text("def rest_items(path):\n    return []\n")
    (tmp_path / ".tdd").mkdir()
    step = "a dispatch pass releases a parked issue whose blockers closed"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "reroute", "step": "%s"}\n' % step)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the fake's paging check never returns an empty page, so `rest_items` never terminates\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_5240_prints_repair_exhausted_and_exits_1_for_a_wrong_test_quoting_only_a_production_function_once_the_log_holds_a_repair_reroute_after_the_first(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_5240_releases_a_parked_issue"
    (suite / "test_dispatch.py").write_text("def %s():\n    pass\n" % own)
    production = tmp_path / "veri"
    production.mkdir()
    (production / "github.py").write_text("def rest_items(path):\n    return []\n")
    (tmp_path / ".tdd").mkdir()
    step = "a dispatch pass releases a parked issue whose blockers closed"
    monkeypatch.setenv("VERI_STEP", step)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "red"}\n'
        '{"event": "reroute", "step": "%s", "kind": "repair"}\n' % (step, step))
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the fake's paging check never returns an empty page, so `rest_items` never terminates\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (1, "repair-exhausted %s\n" % own)


def test_main_5240_prints_fixture_for_a_wrong_test_quoting_a_helper_of_the_own_test_file_beside_a_production_function(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_5240_releases_a_parked_issue"
    (suite / "test_dispatch.py").write_text(
        "def fake_gh(path):\n    return [1]\n\ndef %s():\n    pass\n" % own)
    production = tmp_path / "veri"
    production.mkdir()
    (production / "github.py").write_text("def rest_items(path):\n    return []\n")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `fake_gh` never returns an empty page, so `rest_items` never terminates\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, stdout) == (0, "fixture tests/py/unit/test_dispatch.py fake_gh\n")
