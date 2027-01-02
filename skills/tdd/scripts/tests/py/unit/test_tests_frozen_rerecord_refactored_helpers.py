"""In-process rerecord-refactored cases on a case's helpers, on a history committed through fed_commits (PRD 017.12).

A process case built the plan repository with git, committed step A's red and green, a verified refactor that moved
assertions into helpers on top, and ran `tests-frozen.sh rerecord-refactored <ledger> <green>`. Here every commit goes
through fed_commits, so case_history answers the green's and HEAD's text, the step's own commits and their subjects
from the fed log.
"""
import importlib

import pytest
from tests_frozen_rerecord_refactored_helpers_support import (
    CASE,
    CHECK_X,
    GO_SUITE,
    PLAN_LEDGER,
    ROOT_SUITE,
    STEPS,
    THREE,
    VERDICT,
    _ledger,
    _plan_repo,
    _record_of,
    _refactored,
    _skip_lines,
    case_identity,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


BODY = "def test_%s():\n    x = %d\n    assert x\n"


PY_SAMPLE = "test_sample.py"


def test_rerecord_refactored_re_records_an_earlier_steps_case_whose_body_the_refactor_moved_into_a_shared_helper_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done", B="pending")
    suite.write_text(suite.read_text() + "\n\n" + CASE % ("later", 9))
    green = repo.commit("B green", all=True)
    helper = "def _value(n):\n    return n\n\n\n"
    suite.write_text(helper + suite.read_text().replace("x = 1\n", "x = _value(1)\n"))
    repo.commit("B refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", "step C"], cwd=tmp_path)[:2]

    assert checked == (0, "")


GO_INLINE = 'func TestOne(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n\tif x != 1 {\n\t\tt.Fatal("b")\n\t}\n}\n'


def test_rerecord_refactored_then_check_earlier_exits_0_for_a_go_case_whose_refactor_moved_a_check_into_a_helper_after_the_last_case_2863(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    extracted = ('func TestOne(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal("b")\n\t}\n\tcheck(t, x)\n}\n\n'
                 'func check(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n}\n')
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, GO_INLINE, extracted)

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, checked) == (0, (0, ""))


def test_rerecord_refactored_then_check_earlier_exits_0_for_a_go_case_whose_refactor_moved_a_check_into_a_helper_between_two_cases_2863(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    two = 'func TestTwo(t *testing.T) {\n\tif 2 != 2 {\n\t\tt.Fatal("c")\n\t}\n}\n'
    extracted = ('func TestOne(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal("b")\n\t}\n\tcheck(t, x)\n}\n\n'
                 'func check(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n}\n\n' + two)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, GO_INLINE + "\n" + two, extracted)

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, checked) == (0, (0, ""))


def test_rerecord_refactored_then_check_earlier_exits_0_for_a_go_case_whose_refactor_moved_checks_into_a_new_helper_while_it_also_calls_an_asserting_helper_green_had_3077(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    build = 'func build(t *testing.T) {\n\tif 1 != 1 {\n\t\tt.Fatalf("build failed")\n\t}\n}\n'
    inline = ('func TestOne(t *testing.T) {\n\tbuild(t)\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n'
              '\tif x != 1 {\n\t\tt.Fatal("b")\n\t}\n}\n\n' + build)
    extracted = ('func TestOne(t *testing.T) {\n\tbuild(t)\n\tx := 1\n\tcheck(t, x)\n}\n\n'
                 'func check(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n'
                 '\tif x != 1 {\n\t\tt.Fatal("b")\n\t}\n}\n\n' + build)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, inline, extracted)

    rerecorded = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (rerecorded, checked) == ((0, "", ""), (0, ""))


SHORT_CHECKS = '\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n\tif x != 1 {\n\t\tt.Fatal("b")\n\t}\n'


SHORT_INLINE = ''.join('func %s(t *testing.T) {\n\tx := 1\n%s}\n\n' % (n, SHORT_CHECKS) for n in ("TestOne", "TestTwo"))


SHORT_CALLERS = ''.join('func %s(t *testing.T) {\n\tx := 1\n\tcheckShort(t, x)\n}\n\n' % n for n in ("TestOne", "TestTwo"))


def test_rerecord_refactored_re_records_two_go_cases_whose_refactor_moved_the_same_checks_verbatim_into_one_new_shared_helper_3332(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    extracted = SHORT_CALLERS + 'func checkShort(t *testing.T, x int) {\n%s}\n' % SHORT_CHECKS
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, SHORT_INLINE, extracted)

    rerecorded = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (rerecorded, checked) == ((0, "", ""), (0, ""))


def test_rerecord_refactored_skips_two_go_cases_whose_refactor_moved_the_checks_into_one_new_shared_helper_but_changed_one_3332(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    changed = SHORT_CHECKS.replace('if x != 1 {\n\t\tt.Fatal("b")', 'if x != 2 {\n\t\tt.Fatal("b")')
    extracted = SHORT_CALLERS + 'func checkShort(t *testing.T, x int) {\n%s}\n' % changed
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, SHORT_INLINE, extracted)
    recorded = _record_of(tmp_path).read_text()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, "suite_test.go TestOne"), _skip_lines(err, "suite_test.go TestTwo"),
            _record_of(tmp_path).read_text() == recorded) == (1, 1, 1, True), err


def test_rerecord_refactored_leaves_the_record_and_check_earlier_exits_1_for_a_go_case_whose_refactor_moved_checks_into_a_helper_after_it_and_dropped_one_2863(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return '\tif x != 1 {\n\t\tt.Fatal("%s")\n\t}\n' % m
    inline = 'func TestOne(t *testing.T) {\n\tx := 1\n' + chk("a") + chk("b") + chk("c") + '}\n'
    dropped = ('func TestOne(t *testing.T) {\n\tx := 1\n' + chk("b") + '\tcheck(t, x)\n}\n\n'
               'func check(t *testing.T, x int) {\n' + chk("a") + '}\n')
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, inline, dropped)

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (code, checked) == (1, 1)


GO_X = "func TestX(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n}\n"


def test_rerecord_refactored_re_records_a_go_case_whose_t_fatal_lines_a_refactor_moved_into_a_helper_it_calls_2837(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, GO_X,
                        CHECK_X + "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n}\n",
                        message="A refactor moves the check into a helper")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (0, "")


def test_rerecord_refactored_leaves_a_go_cases_record_when_a_later_commit_deleted_a_t_fatal_line_from_the_helper_it_calls_2837(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE,
                        "func TestX(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n"
                        "\tif x > 1 {\n\t\tt.Fatal(\"big\")\n\t}\n}\n",
                        "func checkX(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n"
                        "\tif x > 1 {\n\t\tt.Fatal(\"big\")\n\t}\n}\n\nfunc TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n}\n",
                        message="A refactor moves the checks into a helper")
    suite.write_text(CHECK_X + "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n}\n")
    repo.commit("A refactor drops a check from the helper", all=True)

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "TestX (%s)\n" % step)


def test_rerecord_refactored_leaves_a_go_cases_record_when_the_refactor_deleted_one_of_two_identical_t_fatal_lines_while_moving_the_other_into_a_helper_2853(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE,
                        "func TestX(t *testing.T) {\n\tx := 1\n\tt.Fatal(\"bad\")\n\tt.Error(\"mid\")\n\tt.Fatal(\"bad\")\n}\n",
                        "func checkX(t *testing.T) {\n\tt.Fatal(\"bad\")\n}\n\n"
                        "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t)\n\tt.Error(\"mid\")\n}\n",
                        message="A refactor moves one check into a helper and drops the other")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "TestX (%s)\n" % step)


SETUP_INLINE = "func TestX(t *testing.T) {\n\tx := 1\n\tt.Fatal(\"setup\")\n\tt.Error(\"later\")\n}\n"


SETUP_EXTRACTED = ("func setupX(t *testing.T) {\n\tt.Fatal(\"setup\")\n}\n\n"
                   "func TestX(t *testing.T) {\n\tx := 1\n\tsetupX(t)\n\tt.Error(\"later\")\n}\n")


def test_rerecord_refactored_re_records_a_go_case_whose_setup_t_fatal_lines_a_refactor_moved_into_a_helper_ahead_of_later_assertions_2853(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, SETUP_INLINE, SETUP_EXTRACTED,
                        message="A refactor extracts the setup check into a helper")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (0, "")


def test_rerecord_refactored_re_records_a_go_case_whose_helper_lines_sort_before_its_own_remaining_assertion_2853(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE,
                        "func TestX(t *testing.T) {\n\tt.Fatal(\"a setup\")\n\tt.Fatal(\"z later\")\n}\n",
                        "func setupX(t *testing.T) {\n\tt.Fatal(\"a setup\")\n}\n\n"
                        "func TestX(t *testing.T) {\n\tsetupX(t)\n\tt.Fatal(\"z later\")\n}\n",
                        message="A refactor extracts the setup check into a helper")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (0, "")


def test_rerecord_refactored_then_check_earlier_exits_0_printing_no_skipped_for_three_go_cases_sharing_a_helper_the_refactor_introduced_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    checks = "".join('\tif x != 1 {\n\t\tt.Fatal("%s")\n\t}\n' % m for m in "abc")
    inline = "".join('func Test%s(t *testing.T) {\n\tx := 1\n%s}\n\n' % (n, checks)
                     for n in ("One", "Two", "Three"))
    shared = "".join('func Test%s(t *testing.T) {\n\tx := 1\n\tsharedBase(t, x)\n}\n\n' % n for n in ("One", "Two", "Three"))
    helper = ('func sharedBase(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n\tif x != 1 {\n\t\tt.Fatal("b")\n\t}\n'
              '\tif x != 1 {\n\t\tt.Fatal("c")\n\t}\n}\n')
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, inline, shared + helper)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, err, checked) == (0, "", (0, ""))


def test_rerecord_refactored_skips_only_the_go_case_whose_own_lines_the_shared_helper_exceeds_and_check_earlier_exits_1_2942(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)

    def check(m):
        return '\tif x != 1 {\n\t\tt.Fatal("%s")\n\t}\n' % m

    inline = ("func TestX(t *testing.T) {\n\tx := 1\n" + check("a") + check("b") + "}\n\n"
              "func TestY(t *testing.T) {\n\tx := 1\n" + check("a") + check("b") + check("c") + "}\n\n")
    shared = "".join("func Test%s(t *testing.T) {\n\tx := 1\n\tsharedBase(t, x)\n}\n\n" % n for n in ("X", "Y"))
    helper = "func sharedBase(t *testing.T, x int) {\n" + check("a") + check("b") + check("c") + "}\n"
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, inline, shared + helper)

    err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[2]
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    skipped = [line.split(" (")[0] for line in err.splitlines() if line.startswith("skipped: ")]
    assert (skipped, checked) == (["skipped: suite_test.go TestX"], 1)


def test_rerecord_refactored_then_check_earlier_exits_0_for_a_python_case_whose_refactor_moved_assertions_into_a_module_level_helper_before_a_second_case_2931(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    test_b = 'def test_b():\n    y = 2\n    assert y == 2\n    assert y != 3\n'
    inline = ('def test_a():\n    x = 1\n    assert x == 1\n    assert x != 2\n\n\n' + test_b)
    extracted = ('def assert_refused(x):\n    assert x == 1\n    assert x != 2\n\n\n'
                 'def test_a():\n    x = 1\n    assert_refused(x)\n\n\n' + test_b)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, PY_SAMPLE, inline, extracted)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, "skipped:" in err, checked) == (0, False, (0, ""))


OWN = "\tif x != 1 {\n\t\tt.Fatal(\"own\")\n\t}\n"


WRITE_FOLDER = "func writeDataFolder(t *testing.T, x int) {\n" + THREE + "}\n\n"


CALLS_DIRECTLY = WRITE_FOLDER + "func TestX(t *testing.T) {\n\tx := 1\n\twriteDataFolder(t, x)\n" + OWN + "}\n"


CALLS_VIA_WRAPPER = (WRITE_FOLDER + "func planThenApply(t *testing.T, x int) {\n\twriteDataFolder(t, x)\n}\n\n"
                     "func TestX(t *testing.T) {\n\tx := 1\n\tplanThenApply(t, x)\n" + OWN + "}\n")


def test_rerecord_refactored_re_records_a_go_case_whose_direct_helper_call_a_refactor_moved_into_a_new_helper_that_calls_it_4642(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, CALLS_DIRECTLY, CALLS_VIA_WRAPPER,
                        message="A refactor extracts the helper call into a wrapper")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, _skip_lines(err, GO_SUITE + " TestX"), checked) == (0, 0, (0, ""))


CHECK_ONE = "def check_one(x):\n    assert x == 1\n\n\n"


ONE_ASSERTING = "def test_one():\n    x = 1\n    assert x == 1\n"


ONE_BARE = "def test_one():\n    x = 1\n"


ONE_CALLING = "def test_one():\n    x = 1\n    check_one(x)\n"


@pytest.mark.parametrize("recorded, refactored", [
    pytest.param(ONE_ASSERTING, ONE_BARE, id="dropped"),
    pytest.param(ONE_ASSERTING, CHECK_ONE.replace("== 1", ">= 1") + ONE_CALLING, id="changed_into_the_called_helper"),
    pytest.param(ONE_ASSERTING, CHECK_ONE + ONE_BARE, id="moved_into_an_uncalled_helper"),
    pytest.param(CHECK_ONE + ONE_CALLING + "    assert x == 1\n", CHECK_ONE + ONE_CALLING,
                 id="dropped_beside_an_identical_assertion_in_an_already_called_helper"),
])
def test_rerecord_refactored_skips_a_shown_case_whose_refactor_lost_an_assertion_it_held_6181(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, recorded, refactored):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, ROOT_SUITE, recorded, refactored)
    shown = case_identity.bodies_of(refactored, "test_one")[0]
    (tmp_path / ".tdd/verify-refactor-frozen-shown").write_text(
        "%s\ttest_one\t%s\n" % (ROOT_SUITE, case_identity.body_digest(shown)))
    record = _record_of(tmp_path)
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    skipped = "skipped: %s test_one (an assertion changed)" % ROOT_SUITE
    assert (code, err.splitlines().count(skipped), record.read_bytes() == before) == (1, 1, True), err


def test_rerecord_refactored_re_records_a_shown_case_whose_refactor_moved_an_assertion_into_a_called_helper_unchanged_6181(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    refactored = CHECK_ONE + ONE_CALLING
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, ROOT_SUITE, ONE_ASSERTING, refactored)
    shown = case_identity.bodies_of(refactored, "test_one")[0]
    (tmp_path / ".tdd/verify-refactor-frozen-shown").write_text(
        "%s\ttest_one\t%s\n" % (ROOT_SUITE, case_identity.body_digest(shown)))

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, "%s test_one" % ROOT_SUITE),
            case_identity.body_digest(shown) in _record_of(tmp_path).read_text()) == (0, 0, True), err
