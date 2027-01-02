"""In-process rerecord-refactored cases without helpers, on a history committed through fed_commits (PRD 017.11).

A process case built the plan repository with git, committed step A's red and green, a verified refactor on top, and
ran `tests-frozen.sh rerecord-refactored <ledger> <green>`. Here every commit goes through fed_commits, so
case_history answers the green's and HEAD's cases, the step's own commits and their subjects from the fed log.
"""
import hashlib
import importlib

import pytest
from tests_frozen_rerecord_refactored_support import (
    BODY,
    CASE,
    GO_SUITE,
    JS_SUITE,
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


def test_rerecord_refactored_re_records_a_case_the_verified_refactor_tidied_and_leaves_one_already_stale_at_green_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    suite.write_text(suite.read_text().replace("x = 2\n    assert x\n", "x = 3\n    assert x\n"))
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    refused = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]
    skips = (_skip_lines(err, "%s test_one" % ROOT_SUITE), _skip_lines(
        err, "%s test_two (body digest matches neither green nor HEAD)" % ROOT_SUITE))

    assert (code, skips, refused[0]) == (1, (0, 1), 1)


def test_rerecord_refactored_re_records_an_earlier_steps_case_whose_assertion_line_the_refactor_only_reformatted_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), "def test_one():\n    x = 1\n    assert x == 1\n"]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done", B="pending")
    suite.write_text(suite.read_text() + "\n\n" + CASE % ("later", 9))
    green = repo.commit("B green", all=True)
    suite.write_text(suite.read_text().replace("assert x == 1\n", "assert x==1\n"))
    repo.commit("B refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", "step C"], cwd=tmp_path)[:2]

    assert checked == (0, "")


def test_rerecord_refactored_leaves_a_python_cases_record_when_the_refactor_changed_an_assertion_line_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n    assert x\n", "x = 1\n    assert x > 5\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "test_one (%s)\n" % step)


def test_rerecord_refactored_leaves_a_javascript_cases_record_when_the_refactor_changed_an_expect_line_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / JS_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("it('one', () => {\n  const x = 1;\n  expect(x).toBe(1);\n});\n")
    repo.add(JS_SUITE)
    run_cli(tests_frozen, ["record", "--step", step, JS_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("expect(x).toBe(1)", "expect(x).toBeGreaterThan(5)"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "one (%s)\n" % step)


@pytest.mark.parametrize("before, after", [
    ('if x != 1 {\n\t\tt.Fatalf("got %d", x)', 'if x != 5 {\n\t\tt.Fatalf("got %d", x)'),
    ('if x != 1 {\n\t\tt.Errorf("got %d", x)', 'if x != 5 {\n\t\tt.Errorf("got %d", x)'),
    ('if x != 1 {\n\t\tt.Fail()', 'if x != 1 {\n\t\tt.FailNow()'),
    ('if x != 1 {\n\t\trequire.Equal(t, 1, x)', 'if x != 1 {\n\t\trequire.Equal(t, 5, x)'),
])
def test_rerecord_refactored_leaves_a_go_cases_record_when_the_refactor_changed_its_check_line_2809(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, before, after):
    step = STEPS[1]
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("func TestOne(t *testing.T) {\n\tx := 1\n\t%s\n\t}\n}\n" % before)
    repo.add(GO_SUITE)
    run_cli(tests_frozen, ["record", "--step", step, GO_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace(before, after))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "TestOne (%s)\n" % step)


def test_rerecord_refactored_prints_one_stderr_line_naming_each_case_it_left_unrecorded_and_still_exits_0_2863(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return '\tif x != 1 {\n\t\tt.Fatal("%s")\n\t}\n' % m
    inline = 'func TestOne(t *testing.T) {\n\tx := 1\n' + chk("a") + chk("b") + '}\n'
    dropped = 'func TestOne(t *testing.T) {\n\tx := 1\n' + chk("b") + '}\n'
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, inline, dropped)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, "suite_test.go TestOne")) == (1, 1)


def test_rerecord_refactored_names_a_case_gone_at_head_a_digest_mismatch_and_an_assertionless_shape_change_2863(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    chk = '\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n'
    def fn(name, body):
        return 'func %s(t *testing.T) {\n%s}\n\n' % (name, body)
    suite.write_text(fn("TestGone", "\tx := 1\n" + chk) + fn("TestMismatch", "\tx := 1\n" + chk) + fn("TestBare", "\tx := 1\n"))
    repo.add(GO_SUITE)
    run_cli(tests_frozen, ["record", "--step", step, GO_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    suite.write_text(fn("TestGone", "\tx := 1\n" + chk) + fn("TestMismatch", "\tx := 1\n\ty := 2\n" + chk) + fn("TestBare", "\tx := 1\n"))
    green = repo.commit("A green", all=True)
    suite.write_text(fn("TestMismatch", "\tx := 1\n\ty := 2\n" + chk) + fn("TestBare", "\tx := 2\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, sorted(line.split(" (")[0] for line in err.splitlines() if line.startswith("skipped:"))) == (1, [
        "skipped: suite_test.go TestBare", "skipped: suite_test.go TestGone", "skipped: suite_test.go TestMismatch"])


def test_rerecord_refactored_heals_a_format_2_go_record_cut_with_the_body_running_past_the_closing_brace_so_check_earlier_exits_0_2863(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return '\tif x != 1 {\n\t\tt.Fatal("%s")\n\t}\n' % m
    other = '\nfunc other(t *testing.T) {\n\tt.Fatal("z")\n}\n'
    inline = 'func TestOne(t *testing.T) {\n\tx := 1\n' + chk("a") + chk("b") + '}\n' + other
    extracted = ('func TestOne(t *testing.T) {\n\tx := 1\n' + chk("b") + '\tcheck(t, x)\n}\n\n'
                 'func check(t *testing.T, x int) {\n' + chk("a") + '}\n' + other)

    def format_2():
        record = tmp_path / run_cli(tests_frozen, ["path", step], cwd=tmp_path)[1].strip()
        old_digest = hashlib.sha256(inline.rstrip().encode()).hexdigest()
        record.write_text("".join(
            "body: suite_test.go\tTestOne\t%s\n" % old_digest if line.startswith("body: ") else line
            for line in record.read_text().splitlines(keepends=True)))

    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, inline, extracted, edit_record=format_2)

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, checked) == (0, (0, ""))


def test_rerecord_refactored_leaves_the_record_of_a_case_with_no_assertion_line_when_the_refactor_changed_its_body_2809(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    recorded = "func TestOne(t *testing.T) {\n\tx := 1\n\tpanic(x)\n}\n"
    green = _go_refactored(tmp_path, run_cli, tests_frozen, repo, recorded, recorded.replace("panic(x)", "panic(x + 1)"))

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "TestOne (%s)\n" % step)


def test_rerecord_refactored_leaves_a_cases_record_when_the_refactor_changed_its_title_and_body_together_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("def test_one():\n    x = 1\n", "def test_uno():\n    x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (1, "test_one (%s)\n" % step)


def test_rerecord_refactored_still_re_records_the_other_cases_when_the_refactor_renamed_one_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("def test_one():\n", "def test_uno():\n")
                     .replace("x = 2\n", "x = 3 - 1\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    spared = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2], "--except", "test_one"],
                     cwd=tmp_path)[:2]

    assert (code, spared) == (0, (0, ""))


def test_rerecord_refactored_still_re_records_the_other_cases_when_an_earlier_refactor_renamed_one_before_green_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1), BODY % ("two", 2)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("def test_one():\n", "def test_uno():\n"))
    repo.commit("A refactor renames a case", all=True)
    _ledger(tmp_path, A="done", B="pending")
    suite.write_text(suite.read_text() + "\n\n" + CASE % ("later", 9))
    green = repo.commit("B green", all=True)
    suite.write_text(suite.read_text().replace("x = 2\n", "x = 3 - 1\n"))
    repo.commit("B refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    spared = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", "step C", "--except", "test_one"],
                     cwd=tmp_path)[:2]

    assert (code, spared) == (0, (0, ""))


def test_rerecord_refactored_re_records_nothing_and_exits_3_unless_verdict_refactor_exit_holds_0_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    verdict = tmp_path / VERDICT

    def records():
        return {str(p): p.read_bytes() for p in sorted((tmp_path / ".tdd").rglob("*"))
                if p.is_file() and p != verdict}
    before, outcomes = records(), []
    for held in (None, "1"):
        if held is not None:
            verdict.write_text(held)
        outcomes.append((run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0],
                         records() == before))

    assert outcomes == [(3, True), (3, True)]


def test_rerecord_refactored_run_outside_any_git_repository_exits_2_and_re_records_nothing_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    # Outside any repository case_history.toplevel answers None, as `git rev-parse --show-toplevel` failing makes it.
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: None)
    (tmp_path / ".tdd").mkdir()
    ledger, record = tmp_path / PLAN_LEDGER, tmp_path / ".tdd/record"
    ledger.write_text("- [x] step one\n")
    record.write_text("kept\n")

    code, out, _ = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, "deadbeef"], cwd=tmp_path)

    assert (code, out, record.read_text()) == (2, "", "kept\n")


def test_rerecord_refactored_unreadable_ledger_exits_2_and_re_records_nothing_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / PLAN_LEDGER).unlink(missing_ok=True)
    (tmp_path / PLAN_LEDGER).mkdir()
    record = tmp_path / ".tdd/record"
    record.write_text("kept\n")

    code, out, _ = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, "deadbeef"], cwd=tmp_path)

    assert (code, out, record.read_text()) == (2, "", "kept\n")


def test_rerecord_refactored_exits_2_naming_the_record_when_writing_it_raises_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, capfd, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("A refactor", all=True)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()
    (tmp_path / VERDICT).write_text("0")

    def refusing_open(name, mode="r", *rest, **kwargs):
        if "w" in mode and str(name).endswith(record.name):
            raise OSError(28, "No space left on device", str(name))
        return open(name, mode, *rest, **kwargs)

    monkeypatch.setattr(tests_frozen.tests_frozen_rerecord, "open", refusing_open, raising=False)
    monkeypatch.chdir(tmp_path)

    code = tests_frozen.rerecord_refactored(PLAN_LEDGER, green, lambda *args, **kwargs: 0)

    assert (code, record.name in capfd.readouterr().err, record.read_bytes() == old) == (2, True, True)


def test_rerecord_refactored_re_records_a_case_with_no_assertion_line_when_the_refactor_only_changed_whitespace_2809(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), "def test_one():\n    x = 1\n    check(x)\n"]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("check(x)\n", "check( x )\n"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (0, "")
