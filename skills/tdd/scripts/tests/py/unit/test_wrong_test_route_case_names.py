"""In-process cases for veri/wrong_test_route.py: how a WRONG_TEST line names a case, and where that case is looked for."""
import importlib

import pytest
from wrong_test_route_support import SPEC

from conftest import ROOT, bare_route


def test_main_4050_reports_a_case_defined_only_by_a_name_line_in_a_test_sh_file_as_missing_like_a_case_with_no_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    case = "a repair text counts as a repair"
    results = []
    for directory, files in (("bare", {}), ("bash", {"ledger" + ".test" + ".sh": 'name="%s"\nrun_case\n' % case})):
        repo = tmp_path / directory / "spec"
        repo.mkdir(parents=True)
        for name, body in files.items():
            (repo / name).write_text(body)
        report = repo.parent / "green-report.txt"
        report.write_text(
            "SUITE: make test\n"
            "WRONG_TEST: the case `%s` asserts the opposite of the criterion\n" % case + "CONTRADICTS: `%s`\n" % case)
        code, stdout, stderr = run_cli(
            wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=repo.parent)
        results.append((code, stdout))

    assert results == [(2, ""), (2, "")]


def test_main_2878_routes_a_wrong_test_naming_another_existing_case_in_backticks_to_a_red_over_that_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "spec"
    suite.mkdir()
    contradicted = "a repair text counts as a repair"
    (suite / ("ledger" + ".test" + ".js")).write_text('it("%s", () => {});\n' % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: `%s` asserts the opposite of the criterion\n" % contradicted + "CONTRADICTS: `%s`\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


def test_main_2878_routes_a_wrong_test_naming_another_existing_case_in_double_quotes_to_a_red_over_that_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "spec"
    suite.mkdir()
    contradicted = "a repair text counts as a repair"
    (suite / ("ledger" + ".test" + ".js")).write_text('it("%s", () => {});\n' % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        'WRONG_TEST: "%s" asserts the opposite of the criterion\n' % contradicted + 'CONTRADICTS: "%s"\n' % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


def test_main_2878_routes_a_wrong_test_naming_another_existing_case_in_curly_quotes_to_a_red_over_that_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "spec"
    suite.mkdir()
    contradicted = "a repair text counts as a repair"
    (suite / ("ledger" + ".test" + ".js")).write_text('it("%s", () => {});\n' % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: “%s” asserts the opposite of the criterion\n" % contradicted + "CONTRADICTS: “%s”\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


def test_main_2878_routes_a_wrong_test_naming_another_existing_case_in_the_bare_test_form_to_a_red_over_that_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "spec"
    suite.mkdir()
    contradicted = "test_ledger_counts_a_repair_text_as_a_repair"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % contradicted + "CONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


def test_main_2878_routes_a_wrong_test_naming_another_existing_go_case_in_the_bare_test_form_to_a_red_over_that_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "spec"
    suite.mkdir()
    contradicted = "TestLedgerCountsARepairTextAsARepair"
    (suite / "ledger_test.go").write_text(
        "package spec\n\nfunc %s(t *testing.T) {\n}\n" % contradicted)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % contradicted + "CONTRADICTS: %s\n" % contradicted)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "TestMainReturnsZero"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red %s\n" % contradicted)


def test_main_2878_routes_a_wrong_test_naming_another_existing_case_in_the_suite_case_form_to_a_red_over_that_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "checkout.spec.ts").write_text(
        "describe('checkout', () => {\n"
        "  test('accepts a name', () => {});\n"
        "  test('rejects an empty name', () => {});\n"
        "});\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: checkout.spec.ts › rejects an empty name\n" + "CONTRADICTS: checkout.spec.ts › rejects an empty name\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "checkout.spec.ts::checkout accepts a name"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red rejects an empty name\n")


@pytest.mark.tree_audit("the repository's own tests directories, searched for the case a WRONG_TEST names")
def test_main_1621_prints_repair_of_its_own_case_when_a_wrong_test_quotes_a_string_in_a_real_suite_that_is_no_declared_case_name(
        run_cli, tmp_path, monkeypatch):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    monkeypatch.chdir(ROOT)
    not_a_name = ("through a symlink to the skill directory, from another working directory, "
                  "answers as in place")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the case `%s` asserts the opposite of the criterion\n" % not_a_name)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=ROOT)

    assert (code, stdout) == (0, "repair test_main_returns_zero\n")


def test_main_4874_prints_repair_of_its_own_case_when_the_searched_tree_holds_a_dangling_symlink(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    skills = tmp_path / ".claude" / "skills"
    skills.mkdir(parents=True)
    (skills / "gone").symlink_to("does-not-exist")
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the case `answers as in place` asserts the opposite of the criterion\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (0, "repair test_main_returns_zero\n")


def test_main_1621_routes_a_wrong_test_naming_a_case_in_a_repo_whose_tests_live_under_test_or_spec_to_red(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    pytest_case = "test_main_counts_a_repair_text_as_a_repair"
    js_case = "a repair text counts as a repair"
    results = []
    for directory, filename, body, case in (
            ("test", "test_" + "ledger" + ".py", "def %s():\n    pass\n" % pytest_case, pytest_case),
            ("spec", "ledger" + ".test" + ".js", 'it("%s", () => {});\n' % js_case, js_case)):
        repo = tmp_path / directory
        (repo / directory).mkdir(parents=True)
        (repo / directory / filename).write_text(body)
        report = repo / "green-report.txt"
        report.write_text(
            "SUITE: make test\n"
            "WRONG_TEST: the case `%s` asserts the opposite of the criterion\n" % case + "CONTRADICTS: `%s`\n" % case)
        code, stdout, stderr = run_cli(
            wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=repo)
        results.append((code, bare_route(stdout)))

    assert results == [(0, "red %s\n" % pytest_case), (0, "red %s\n" % js_case)]


def test_main_1621_counts_a_test_prefixed_python_function_only_when_defined_in_a_test_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    case = "test_totals_an_invoice"
    results = []
    for directory, filename in (("helpers", "pkg/helpers.py"), ("suffixed", "pkg/billing" + "_test" + ".py")):
        repo = tmp_path / directory
        (repo / "pkg").mkdir(parents=True)
        (repo / filename).write_text("def %s():\n    pass\n" % case)
        report = repo / "green-report.txt"
        report.write_text(
            "SUITE: make test\n"
            "WRONG_TEST: the case `%s` asserts the opposite of the criterion\n" % case + "CONTRADICTS: `%s`\n" % case)
        code, stdout, stderr = run_cli(
            wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=repo)
        results.append((code, bare_route(stdout)))

    assert results == [(2, ""), (0, "red %s\n" % case)]


def test_main_1736_prints_revise_when_the_named_case_exists_only_in_a_test_file_under_dot_git(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    case = "test_main_counts_a_repair_text_as_a_repair"
    hidden = tmp_path / ".git" / "hooks"
    hidden.mkdir(parents=True)
    (hidden / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % case)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % case)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1736_prints_revise_when_the_named_case_exists_only_in_a_test_file_under_another_runs_worktree(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    case = "test_main_counts_a_repair_text_as_a_repair"
    other_run = tmp_path / ".tdd" / "wt" / "1500" / "tests"
    other_run.mkdir(parents=True)
    (other_run / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % case)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % case)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1736_prints_revise_when_the_named_case_exists_only_in_a_test_file_under_venv(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    case = "test_main_counts_a_repair_text_as_a_repair"
    dependency = tmp_path / ".venv" / "lib" / "site-packages" / "dep"
    dependency.mkdir(parents=True)
    (dependency / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % case)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % case)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1736_prints_revise_when_the_named_case_exists_only_in_a_test_file_under_node_modules(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    case = "test_main_counts_a_repair_text_as_a_repair"
    dependency = tmp_path / "node_modules" / "dep" / "tests"
    dependency.mkdir(parents=True)
    (dependency / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % case)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: %s asserts the opposite of the criterion\n" % case)

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_1736_prints_revise_when_a_real_case_is_named_only_on_lines_other_than_wrong_test(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    case = "test_main_counts_a_repair_text_as_a_repair"
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % case)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "NOTE: %s looks suspicious\n"
        "VERDICT: REJECT because `%s` fails\n"
        "WRONG_TEST: none\n" % (case, case))

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_2878_prints_repair_of_the_step_own_case_for_a_wrong_test_naming_its_case_in_bare_prose_on_a_step_not_yet_rerouted(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    own = "test_main_returns_zero"
    (suite / ("test_" + "ledger" + ".py")).write_text("def %s():\n    pass\n" % own)
    report = tmp_path / "green-report.txt"
    report.write_text(
        "SUITE: make test\n"
        "WRONG_TEST: the red case omits the required environment stub and asserts a payload field the upstream never sends\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), own], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % own)


def test_main_2878_prints_revise_and_exits_3_for_a_green_report_whose_wrong_test_line_is_none(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / ("test_" + "ledger" + ".py")).write_text(
        "def test_main_returns_zero():\n    pass\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: none\n")

    code, stdout, stderr = run_cli(
        wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_2807_prints_red_over_the_go_case_a_superseded_line_names_from_a_go_test_file(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "foo_test.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func TestAdded(t *testing.T) {\n}\n\n"
        "func TestOther(t *testing.T) {\n}\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: go test ./...\nSUPERSEDED: TestOther\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "TestAdded"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red TestOther\n")


def test_main_2807_exits_2_for_a_superseded_line_naming_a_go_func_defined_only_in_a_file_not_named_test_go(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "foo.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func TestOther(t *testing.T) {\n}\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: go test ./...\nSUPERSEDED: TestOther\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "TestAdded"], cwd=tmp_path)

    assert (code, stdout) == (2, "")


def test_main_2807_prints_red_over_the_go_case_a_wrong_test_line_names_as_a_bare_word(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "foo_test.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func TestAdded(t *testing.T) {\n}\n\n"
        "func TestOther(t *testing.T) {\n}\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: go test ./...\nWRONG_TEST: TestOther asserts the opposite of the criterion\n" + "CONTRADICTS: TestOther\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "TestAdded"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "red TestOther\n")


def test_main_2807_prints_supersede_naming_both_go_cases_two_superseded_lines_name_from_go_test_files(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "foo_test.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func TestAdded(t *testing.T) {\n}\n\n"
        "func TestFirst(t *testing.T) {\n}\n")
    (tmp_path / "pkg" / "bar_test.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func TestSecond(t *testing.T) {\n}\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: go test ./...\nSUPERSEDED: TestFirst\nSUPERSEDED: TestSecond\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "TestAdded"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "supersede TestFirst TestSecond\n")


def test_main_2807_prints_revise_when_a_wrong_test_names_only_the_step_own_go_case(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "foo_test.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func TestOwn(t *testing.T) {\n}\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: go test ./...\nWRONG_TEST: TestOwn asserts the opposite of the criterion\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "TestOwn"], cwd=tmp_path)

    assert (code, stdout) == (3, "revise\n")


def test_main_2807_prints_fixture_with_the_go_test_file_path_when_a_wrong_test_names_a_go_helper_in_backticks(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "server_test.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func newServer(t *testing.T) *Server {\n\treturn nil\n}\n\n"
        "func TestOwn(t *testing.T) {\n}\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: go test ./...\nWRONG_TEST: the helper `newServer` seeds the wrong clock\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "TestOwn"], cwd=tmp_path)

    assert (code, stdout) == (0, "fixture pkg/server_test.go newServer\n")


def test_main_2807_prints_revise_when_a_wrong_test_names_a_go_helper_defined_only_in_a_file_not_named_test_go(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "server.go").write_text(
        "package pkg\n\nimport \"testing\"\n\n"
        "func newServer(t *testing.T) *Server {\n\treturn nil\n}\n")
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: go test ./...\nWRONG_TEST: the helper `newServer` seeds the wrong clock\n")

    code, stdout, stderr = run_cli(wrong_test_route, SPEC + [str(report), "TestOwn"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair TestOwn\n")
