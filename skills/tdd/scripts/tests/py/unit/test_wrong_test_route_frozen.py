"""In-process cases for veri/wrong_test_route.py: an older frozen case, and frozen test text."""
import hashlib
import importlib
import os

from wrong_test_route_support import SPEC

from conftest import bare_route

# main through run_cli as wrong-test-route.sh is called by the Green step and REVISE.md: --spec, the report, the step's
# own red id, from the repository root, VERI_STEP naming the step.

STEP = "a wheel turns ⟦criterion 1⟧"


OWN_ID = "tests/test_wheel.py::test_a_wheel_turns"


OLDER = "test_a_cog_never_moves"


def a_repo_with_an_older_frozen_case(tmp_path):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    (repo / "tests" / "test_cog.py").write_text("def %s():\n    assert True\n" % OLDER)
    (repo / "tests" / "test_wheel.py").write_text("def test_a_wheel_turns():\n    assert True\n")
    return repo


def route(run_cli, repo, report, **env):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    return run_cli(wrong_test_route, ["--spec", ".tdd/issue-0-spec.md", report, OWN_ID], env={"VERI_STEP": STEP, **env},
                   cwd=repo)


def test_2254_criterion_1_a_develop_green_report_naming_one_older_case_on_superseded_alone_reroutes_red_over_it(
        run_cli, tmp_path):
    repo = a_repo_with_an_older_frozen_case(tmp_path)
    (repo / ".tdd" / "develop-green.out").write_text(
        "The wheel now turns, so the cog moves with it.\n"
        "SUPERSEDED: tests/test_cog.py::%s asserts the cog never moves, which this step's change supersedes\n"
        "SUITE: make test\n" % OLDER)

    code, out, err = route(run_cli, repo, ".tdd/develop-green.out")

    assert (code, out) == (0, "red tests/test_cog.py::%s\n" % OLDER), err


def test_2254_criterion_3_a_revise_green_report_naming_one_older_case_on_superseded_alone_is_never_answered_revise(
        run_cli, tmp_path):
    repo = a_repo_with_an_older_frozen_case(tmp_path)
    (repo / ".tdd" / "revise-green-1.out").write_text(
        "Revised: the wheel turns and drives the cog.\n"
        "SUPERSEDED: `tests/test_cog.py::%s` — the cog now moves with the wheel\n" % OLDER)

    code, out, err = route(run_cli, repo, ".tdd/revise-green-1.out")

    assert out != "revise\n" and code != 3, err
    assert (code, out) == (0, "red tests/test_cog.py::%s\n" % OLDER), err


def test_2868_two_superseded_cases_with_the_own_red_case_recorded_and_unnamed_route_supersede_diff(run_cli, tmp_path):
    repo = a_repo_with_an_older_frozen_case(tmp_path)
    (repo / "tests" / "test_gear.py").write_text("def test_a_gear_never_slips():\n    assert True\n")
    key = hashlib.sha256(os.fsencode(STEP)).hexdigest()[:16]
    (repo / ".tdd" / ("tests-frozen-%s.record" % key)).write_text("case: test_a_wheel_turns\n")
    (repo / ".tdd" / "develop-green.out").write_text(
        "The wheel now turns, so the cog and the gear move with it.\n"
        "SUPERSEDED: tests/test_cog.py::%s asserts the cog never moves\n"
        "SUPERSEDED: tests/test_gear.py::test_a_gear_never_slips asserts the gear never slips\n"
        "WRONG_TEST: none\n" % OLDER)

    code, out, err = route(run_cli, repo, ".tdd/develop-green.out")

    assert (code, out) == (0, "supersede-diff %s test_a_gear_never_slips\n" % OLDER), err


def test_3037_criterion_1_a_name_defined_only_in_an_untouched_test_file_routes_no_fixture(run_cli, tmp_path):
    repo = a_repo_with_an_older_frozen_case(tmp_path)
    (repo / "tests" / "test_cog.py").write_text("def ran():\n    return 1\n")
    (repo / ".tdd" / "develop-green.out").write_text(
        "WRONG_TEST: the local variable `ran` in the Red case is never set\n")

    code, out, err = route(run_cli, repo, ".tdd/develop-green.out")

    assert (out, code) == ("repair %s\n" % OWN_ID, 0), err


def test_5531_a_wrong_test_naming_only_a_conftest_fixture_outside_the_own_test_file_repairs_the_own_case(
        run_cli, tmp_path):
    repo = a_repo_with_an_older_frozen_case(tmp_path)
    (repo / "tests" / "test_cog.py").write_text(
        "import pytest\n\n\n@pytest.fixture\ndef fake_processes():\n    return 1\n")
    (repo / ".tdd" / "develop-green.out").write_text(
        "WRONG_TEST: `fake_processes` is a function with no `.calls`, so the Red case raises AttributeError\n")

    code, out, err = route(run_cli, repo, ".tdd/develop-green.out")

    assert (code, out) == (0, "repair %s\n" % OWN_ID), err


def _test_text_case(run_cli, tmp_path, monkeypatch, cited, production=""):
    """A step whose frozen record holds tests/test_slug.py, and a verify-green reason whose only findings are the
    `TEST_TEXT:` lines <cited>: (code, bare route)."""
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_slug.py").write_text(
        "# slugify lowercases first, since the table is ASCII\ndef test_slug_lowers():\n    pass\n")
    (tmp_path / "slug.py").write_text("def slug(s):\n    return s.lower()\n")
    (tmp_path / ".tdd").mkdir()
    step = "slug lowers its input ⟦criterion 1⟧"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text(
        "format: 2\n%s  tests/test_slug.py\ncase: test_slug_lowers\n" % ("0" * 64))
    reason = tmp_path / ".tdd" / "verify-green.reason"
    reason.write_text("".join("TEST_TEXT: %s\n" % c for c in cited)
                      + "the comment in the test file explains the implementation.\n" + production)

    code, stdout, _ = run_cli(wrong_test_route, SPEC + [".tdd/verify-green.reason", "tests/test_slug.py::test_slug_lowers"],
                              cwd=tmp_path)
    return code, bare_route(stdout)


def test_main_4885_routes_a_reason_whose_only_findings_are_frozen_test_text_to_test_text(
        run_cli, tmp_path, monkeypatch):
    assert _test_text_case(run_cli, tmp_path, monkeypatch, ["tests/test_slug.py:1", "./tests/test_slug.py:2"]) == (
        0, "test-text tests/test_slug.py:1 ./tests/test_slug.py:2\n")


def test_main_5593_revises_a_reason_whose_frozen_test_text_lines_sit_beside_a_production_finding(
        run_cli, tmp_path, monkeypatch):
    assert _test_text_case(run_cli, tmp_path, monkeypatch, ["tests/test_slug.py:1"],
                           production="slug.py:2 discards the exit code of the lowering call.\n") == (3, "revise\n")


def test_main_4885_a_test_text_line_naming_a_production_file_is_revised_as_today(run_cli, tmp_path, monkeypatch):
    assert _test_text_case(run_cli, tmp_path, monkeypatch, ["tests/test_slug.py:1", "slug.py:2"]) == (3, "revise\n")


def test_main_4885_a_test_text_line_without_a_line_number_is_revised_as_today(run_cli, tmp_path, monkeypatch):
    assert _test_text_case(run_cli, tmp_path, monkeypatch, ["tests/test_slug.py"]) == (3, "revise\n")


def test_main_4885_a_reason_citing_the_frozen_test_file_in_prose_only_is_revised_as_today(
        run_cli, tmp_path, monkeypatch):
    assert _test_text_case(run_cli, tmp_path, monkeypatch, []) == (3, "revise\n")


def test_main_4885_a_test_text_reroute_in_the_step_log_leaves_a_later_wrong_test_routed_as_on_a_step_not_yet_rerouted(
        run_cli, tmp_path, monkeypatch):
    """#4885: a test-text reroute sends a REJECT to a red revise and reroutes no case, so it is not the one reroute a
    step gets: a later WRONG_TEST is still repaired."""
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = tmp_path / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    older, added = "test_main_totals_an_invoice", "test_main_returns_zero"
    (suite / "test_ledger.py").write_text("def %s():\n    pass\n\ndef %s():\n    pass\n" % (older, added))
    (tmp_path / ".tdd").mkdir()
    step = "wrong-test-route.sh does not count a test-text reroute"
    monkeypatch.setenv("VERI_STEP", step)
    _, record_path, _ = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
    (tmp_path / record_path.rstrip("\n")).write_text("case: %s\n" % added)
    wrong = tmp_path / "wrong-report.txt"
    wrong.write_text("SUITE: make test\nWRONG_TEST: %s and %s contradict the criterion\n" % (older, added))
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "reroute", "step": "%s", "kind": "test-text"}\n' % step)

    code, stdout, _ = run_cli(wrong_test_route, SPEC + [str(wrong), "test_other"], cwd=tmp_path)

    assert (code, bare_route(stdout)) == (0, "repair %s\n" % added)
