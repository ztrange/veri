"""In-process rerecord-refactored cases on the guards that leave a record: moved or deleted assertions, body digests and shapes (PRD 017.11)."""
import importlib

import pytest
from tests_frozen_rerecord_refactored_support import (
    CASE,
    GO_SUITE,
    GO_X,
    PLAN_LEDGER,
    ROOT_SUITE,
    STEPS,
    VERDICT,
    _go_refactored,
    _ledger,
    _plan_repo,
    _skip_lines,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


TWO_ASSERTS = "def test_%s():\n    x = %d\n    assert x\n    assert x > 0\n"


ASSERT_REFUSED_CHECK = '\tif v != "x" {\n\t\tt.Fatal("%s")\n\t}\n'


ASSERT_REFUSED_INLINE = ('func TestOne(t *testing.T) {\n\tv := "x"\n' + ASSERT_REFUSED_CHECK % "a"
                         + ASSERT_REFUSED_CHECK % "b" + '}\n')


def test_rerecord_refactored_names_a_go_case_on_a_skipped_line_and_check_earlier_exits_1_when_a_refactor_moved_its_assertions_into_assert_refused_and_dropped_one_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return ASSERT_REFUSED_CHECK % m
    moved = ('func assertRefused(t *testing.T, v string) {\n' + chk("a") + '}\n\n'
             'func TestOne(t *testing.T) {\n\tv := "x"\n\tassertRefused(t, v)\n}\n')
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, ASSERT_REFUSED_INLINE, moved)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (code, _skip_lines(err, "suite_test.go TestOne"), checked) == (1, 1, 1)


def test_rerecord_refactored_names_a_go_case_on_a_skipped_line_and_check_earlier_exits_1_when_a_refactor_moved_its_assertions_into_assert_refused_and_deleted_the_call_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return ASSERT_REFUSED_CHECK % m
    moved = ('func assertRefused(t *testing.T, v string) {\n' + chk("a") + chk("b") + '}\n\n'
             'func TestOne(t *testing.T) {\n\tv := "x"\n\t_ = v\n}\n')
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, ASSERT_REFUSED_INLINE, moved)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (code, _skip_lines(err, "suite_test.go TestOne"), checked) == (1, 1, 1)


def test_rerecord_refactored_exits_3_and_check_earlier_exits_1_when_a_refactor_moved_a_go_cases_assertions_into_assert_refused_and_the_verdict_is_not_0_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return ASSERT_REFUSED_CHECK % m
    moved = ('func assertRefused(t *testing.T, v string) {\n' + chk("a") + chk("b") + '}\n\n'
             'func TestOne(t *testing.T) {\n\tv := "x"\n\tassertRefused(t, v)\n}\n')
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, ASSERT_REFUSED_INLINE, moved)
    (tmp_path / VERDICT).write_text("1")

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (code, checked) == (3, 1)


def test_rerecord_refactored_re_records_a_go_case_without_a_skipped_line_and_check_earlier_exits_0_when_a_refactor_moved_its_assertions_into_assert_refused_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return ASSERT_REFUSED_CHECK % m
    moved = ('func assertRefused(t *testing.T, v string) {\n' + chk("a") + chk("b") + '}\n\n'
             'func TestOne(t *testing.T) {\n\tv := "x"\n\tassertRefused(t, "x")\n}\n')
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, ASSERT_REFUSED_INLINE, moved)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (code, _skip_lines(err, "suite_test.go TestOne"), checked) == (0, 0, 0)


def test_rerecord_refactored_leaves_check_earlier_at_exit_1_when_an_assertion_is_deleted_from_assert_refused_after_a_successful_re_record_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return ASSERT_REFUSED_CHECK % m
    case = 'func TestOne(t *testing.T) {\n\tv := "x"\n\tassertRefused(t, "x")\n}\n'
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, ASSERT_REFUSED_INLINE,
                           'func assertRefused(t *testing.T, v string) {\n' + chk("a") + chk("b") + '}\n\n' + case)
    first = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    suite.write_text('func assertRefused(t *testing.T, v string) {\n' + chk("a") + '}\n\n' + case)
    repo.commit("A refactor drops an assertion from the helper", all=True)

    second = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (first[0], _skip_lines(first[2], "suite_test.go TestOne"), second[0], checked) == (
        0, 0, 1, 1)


def test_rerecord_refactored_re_records_a_python_case_without_a_skipped_line_and_check_earlier_exits_0_when_a_refactor_moved_its_assert_into_assert_refused_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("class TestSuite:\n    def test_one(self):\n        x = 1\n        assert x == 1\n")
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text("class TestSuite:\n    def test_one(self):\n        x = 1\n        assert_refused(x)\n\n\ndef assert_refused(x):\n    assert x == 1\n")
    repo.commit("A refactor moves the assert into assert_refused", all=True)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (code, _skip_lines(err, "test_suite.py test_one"), checked) == (0, 0, 0)


def test_rerecord_refactored_leaves_a_go_cases_record_when_the_refactor_deleted_its_t_fatal_line_without_moving_it_2837(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, GO_X,
                           "func TestX(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t}\n}\n")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "TestX (%s)\n" % step)


def test_rerecord_refactored_leaves_a_go_cases_record_when_its_t_fatal_lines_moved_into_another_test_function_2837(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, GO_X,
                           "func TestShared(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n}\n\n"
                           "func TestX(t *testing.T) {\n\tx := 1\n\tTestShared(t, x)\n}\n")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "TestX (%s)\n" % step)


def _record_of(tmp_path):
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    return record


def _body_line_reads(record, digest):
    record.write_text("".join(
        "body: suite_test.go\tTestX\t%s\n" % digest if line.startswith("body: ") else line
        for line in record.read_text().splitlines(keepends=True)))


def test_rerecord_refactored_skips_a_go_case_whose_body_record_digest_is_neither_greens_nor_heads_and_leaves_its_record_untouched_2973(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    recorded = ("func checkX(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n}\n\n"
                "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n\tif x > 1 {\n\t\tt.Fatal(\"big\")\n\t}\n}\n")

    def foreign_digest():
        record = _record_of(tmp_path)
        _body_line_reads(record, "f" * 64)
        with record.open("a") as handle:
            identity = importlib.import_module("veri.case_identity")
            handle.write("helpers: suite_test.go\tTestX\t%s\n" % identity.helper_digest(
                suite.read_text(), identity.bodies_of(suite.read_text(), "TestX")[0]))

    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, recorded, recorded.replace("x := 1", "x := 1 // one"),
                           edit_record=foreign_digest)
    record = _record_of(tmp_path)
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (b"\nhelpers: " in before, code, _skip_lines(err, "suite_test.go TestX"),
            record.read_bytes() == before) == (True, 1, 1, True)


def test_rerecord_refactored_names_the_body_digest_guard_in_parentheses_on_the_skipped_line_of_a_case_whose_body_digest_is_neither_greens_nor_heads_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, GO_X, GO_X.replace("x := 1", "x := 1 // one"),
                           edit_record=lambda: _body_line_reads(_record_of(tmp_path), "f" * 64))

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    lines = [line for line in err.splitlines() if line.startswith("skipped: suite_test.go TestX")]
    assert (code, len(lines), [line.startswith("skipped: suite_test.go TestX (") and line.endswith(")")
                               and len(line) > len("skipped: suite_test.go TestX ()") for line in lines]) == (
        1, 1, [True])


def test_rerecord_refactored_names_the_assertionless_shape_guard_in_parentheses_on_the_skipped_line_of_a_case_with_no_assertion_lines_whose_body_changed_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, "func TestX(t *testing.T) {\n\tx := 1\n}\n",
                           "func TestX(t *testing.T) {\n\tx := 2\n}\n")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    lines = [line for line in err.splitlines() if line.startswith("skipped: suite_test.go TestX")]
    assert (code, len(lines), [line.startswith("skipped: suite_test.go TestX (") and line.endswith(")")
                               and len(line) > len("skipped: suite_test.go TestX ()") for line in lines]) == (
        1, 1, [True])


def test_rerecord_refactored_exits_0_having_skipped_a_case_whose_record_is_already_at_heads_body_3051(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), TWO_ASSERTS % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("    assert x > 0\n", ""))
    repo.commit("A refactor", all=True)
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, _skip_lines(err, "test_suite.py test_one"), checked) == (0, 1, (0, ""))


def test_rerecord_refactored_exits_1_naming_a_case_whose_assertion_line_the_refactor_removed_and_check_earlier_still_refuses_3051(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), TWO_ASSERTS % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("    assert x > 0\n", ""))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (code, _skip_lines(err, "test_suite.py test_one"), checked) == (1, 1, 1), err
