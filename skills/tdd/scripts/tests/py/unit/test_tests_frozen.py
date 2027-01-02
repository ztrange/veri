"""In-process cases for veri/tests_frozen.py, the module tests-frozen.sh is a shim over."""
import hashlib

import pytest
from tests_frozen_support import make_tests_frozen


@pytest.fixture
def tests_frozen(monkeypatch):
    return make_tests_frozen(monkeypatch)


def test_path_names_a_steps_record_by_the_first_16_hex_digits_of_its_texts_sha256_whatever_its_length_or_slashes_1586(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.sh").write_text("assert one\n")
    long_step = "port the case / its pair " * 20
    short_step = "port the other case"

    answers = []
    for step in (long_step, short_step):
        code, out, err = run_cli(tests_frozen, ["path", step], cwd=tmp_path)
        recorded = run_cli(tests_frozen, ["record", out.rstrip("\n"), "a.test.sh"], cwd=tmp_path)[0]
        answers.append((code, out, err, recorded))

    assert answers == [(0, ".tdd/tests-frozen-%s.record\n" % hashlib.sha256(step.encode()).hexdigest()[:16], "", 0)
                       for step in (long_step, short_step)]


def test_path_without_a_step_text_or_with_an_empty_one_is_exit_2_naming_the_usage_1586(tmp_path, run_cli, tests_frozen):
    answers = [run_cli(tests_frozen, argv, cwd=tmp_path) for argv in (["path"], ["path", ""])]

    assert [(code, out, "path <step-text>" in err) for code, out, err in answers] == [(2, "", True), (2, "", True)]


def test_two_consecutive_steps_on_one_suite_file_each_check_against_their_own_record_and_a_step_with_none_is_exit_2_1586(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "a.test.sh"
    suite.write_text("case one\n")
    first, second, third = "step one adds case one", "step two adds case two", "step three never recorded"
    paths = {step: run_cli(tests_frozen, ["path", step], cwd=tmp_path)[1].rstrip("\n") for step in (first, second, third)}

    recorded_first = run_cli(tests_frozen, ["record", paths[first], "a.test.sh"], cwd=tmp_path)[0]
    suite.write_text("case one\ncase two\n")
    recorded_second = run_cli(tests_frozen, ["record", paths[second], "a.test.sh"], cwd=tmp_path)[0]
    checks = {step: run_cli(tests_frozen, ["check", paths[step]], cwd=tmp_path)[:2] for step in (first, second, third)}

    assert (recorded_first, recorded_second, checks) == (
        0, 0, {first: (1, "a.test.sh\n"), second: (0, ""), third: (2, "")})


@pytest.mark.parametrize("mark", ["⟦suite-repair⟧", "⟦ci-repair⟧"])
def test_a_repair_marked_step_is_never_frozen_so_an_edit_to_its_test_file_is_not_rejected_and_no_record_is_written_1586(
        tmp_path, run_cli, tests_frozen, mark):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "a.test.sh"
    suite.write_text("case one, stale\n")
    step = "fix the full-suite failure: a.test.sh — FAIL - case one " + mark

    recorded = run_cli(tests_frozen, ["record", "--step", step, "a.test.sh"], cwd=tmp_path)
    suite.write_text("case one, repaired\n")
    checked = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)

    assert (recorded, checked, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == ((0, "", ""), (0, "", ""), [])


def test_rerecord_rebased_with_no_pre_rebase_sha_or_an_extra_argument_is_exit_2_with_the_usage_and_no_record_2552(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    ledger = tmp_path / ".tdd" / "issue-1.md"
    ledger.write_text("- [x] step\n")

    answers = [run_cli(tests_frozen, argv, cwd=tmp_path)
               for argv in (["rerecord-rebased", str(ledger)], ["rerecord-rebased", str(ledger), "abc1234", "extra"])]

    assert ([(code, out, "rerecord-rebased <ledger> <pre-rebase-sha>" in err) for code, out, err in answers],
            sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (
        [(2, "", True), (2, "", True)], ["issue-1.md"])


def test_rerecord_rebased_in_a_repository_with_no_origin_head_exits_2_naming_that_ref_and_writes_no_record_3952(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    ledger = tmp_path / ".tdd" / "issue-1.md"
    ledger.write_text("- [x] step\n")
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.case_history.git, "default_branch", lambda cwd=None, remote=True: None)

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), "abc1234"], cwd=tmp_path)

    assert (code, out, "refs/remotes/origin/HEAD" in err, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (
        2, "", True, ["issue-1.md"])


def _rerecord_fixture(tmp_path, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name: [])
    return tmp_path / "test_suite.py"


def _recorded_names(tmp_path, tests_frozen, step):
    record = (tmp_path / tests_frozen.record_path(step)).read_text()
    return sorted(line[6:] for line in record.splitlines() if line.startswith("case: "))


def test_rerecord_on_head_keeps_every_recorded_case_still_there_and_never_one_a_later_step_added_to_the_file_2673(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite = _rerecord_fixture(tmp_path, tests_frozen, monkeypatch)
    step = "the step that owns the cases"
    suite.write_text("def test_one():\n    assert 1\n\n\ndef test_two():\n    assert 2\n")
    recorded = run_cli(tests_frozen, ["record", "--step", step, "test_suite.py"], cwd=tmp_path)[0]
    suite.write_text("def test_one():\n    assert 1\n\n\ndef test_later_step():\n    assert 9\n\n\n"
                     "def test_two():\n    assert 2\n\n\ndef test_last_step():\n    assert 8\n")
    head = dict(tests_frozen.cut_cases(suite.read_text()))
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: head)
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "_step_commits", lambda s: {"mine"})
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "_introduced_by", lambda name, own: set())

    rerecorded = run_cli(tests_frozen, ["record", "--step", step, "test_suite.py"], cwd=tmp_path)[0]

    assert (recorded, rerecorded, _recorded_names(tmp_path, tests_frozen, step)) == (0, 0, ["test_one", "test_two"])


def test_rerecord_on_head_exits_2_naming_the_step_and_file_and_keeps_the_record_when_every_recorded_case_is_gone_2673(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite = _rerecord_fixture(tmp_path, tests_frozen, monkeypatch)
    step = "the step that owns the cases"
    suite.write_text("def test_one():\n    assert 1\n")
    run_cli(tests_frozen, ["record", "--step", step, "test_suite.py"], cwd=tmp_path)
    kept = (tmp_path / tests_frozen.record_path(step)).read_text()
    suite.write_text("def test_other_step():\n    assert 9\n")
    head = dict(tests_frozen.cut_cases(suite.read_text()))
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: head)
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "_step_commits", lambda s: {"mine"})
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "_introduced_by", lambda name, own: set())

    code, _, err = run_cli(tests_frozen, ["record", "--step", step, "test_suite.py"], cwd=tmp_path)

    assert (code, step in err and "test_suite.py" in err, (tmp_path / tests_frozen.record_path(step)).read_text()) == (
        2, True, kept)


def test_rerecord_earlier_exits_2_naming_the_case_and_the_base_when_base_to_head_leaves_it_unchanged_and_rewrites_it_when_changed_3440(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite = _rerecord_fixture(tmp_path, tests_frozen, monkeypatch)
    earlier, edit = "step one adds a case", "step two ⟦diff-checked⟧ ⟦criterion 1⟧"
    base = "b45e0001b45e0001b45e0001b45e0001b45e0001"
    old = "def test_pinned_3440():\n    assert 1 == 2\n"
    new = "def test_pinned_3440():\n    assert 2 == 2\n"
    suite.write_text(old)
    run_cli(tests_frozen, ["record", "--step", earlier, "test_suite.py"], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n" % (earlier, edit))
    kept = (tmp_path / tests_frozen.record_path(earlier)).read_text()
    monkeypatch.setattr(tests_frozen.case_history, "first_revision_with", lambda needle, path: base)
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name, since=None: [base])
    monkeypatch.setattr(tests_frozen.case_history, "text_at", lambda rev, name, quiet=False: new)
    old_cases, new_cases = dict(tests_frozen.cut_cases(old)), dict(tests_frozen.cut_cases(new))
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: old_cases)

    run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)
    unchanged = (tmp_path / tests_frozen.record_path(earlier)).read_text() == kept

    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: old_cases if rev == base else new_cases)
    code2 = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    rewritten = (tmp_path / tests_frozen.record_path(earlier)).read_text()

    assert (unchanged, code2, rewritten != kept) == (True, 0, True)


def test_rerecord_earlier_exits_2_only_when_the_targeted_case_is_unchanged_not_for_an_untouched_other_earlier_record_3440(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite = _rerecord_fixture(tmp_path, tests_frozen, monkeypatch)
    first, second, edit = "step one adds a case", "step two adds another", "step three ⟦diff-checked⟧ ⟦criterion 1⟧"
    base = "b45e0002b45e0002b45e0002b45e0002b45e0002"
    old = "def test_edited_3440():\n    assert 1 == 2\n\n\ndef test_untouched_3440():\n    assert 3 == 3\n"
    new = old.replace("1 == 2", "2 == 2")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n- [x] %s\n" % (first, second, edit))
    for step, case in ((first, "test_edited_3440"), (second, "test_untouched_3440")):
        suite.write_text("".join(c for n, c in tests_frozen.cut_cases(old) if n == case))
        run_cli(tests_frozen, ["record", "--step", step, "test_suite.py"], cwd=tmp_path)
    monkeypatch.setattr(tests_frozen.case_history, "first_revision_with", lambda needle, path: base)
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name, since=None: [base])
    monkeypatch.setattr(tests_frozen.case_history, "text_at", lambda rev, name, quiet=False: new)
    old_cases, new_cases = dict(tests_frozen.cut_cases(old)), dict(tests_frozen.cut_cases(new))
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: old_cases)
    def record(step):
        return (tmp_path / tests_frozen.record_path(step)).read_text()
    kept_first, kept_second = record(first), record(second)

    run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)
    untouched = (record(first), record(second)) == (kept_first, kept_second)

    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: old_cases if rev == base else new_cases)
    one_edited = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]

    assert (untouched, one_edited, record(first) != kept_first, record(second) == kept_second) == (
        True, 0, True, True)


def test_rerecord_earlier_exits_0_not_2_and_keeps_the_record_when_every_earlier_case_is_unchanged_3641(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    suite = _rerecord_fixture(tmp_path, tests_frozen, monkeypatch)
    earlier, edit = "step one adds a case", "step two ⟦diff-checked⟧ ⟦criterion 1⟧"
    base = "b45e0003b45e0003b45e0003b45e0003b45e0003"
    text = "def test_pinned_3641():\n    assert 1 == 1\n"
    suite.write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, "test_suite.py"], cwd=tmp_path)
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [x] %s\n" % (earlier, edit))
    kept = (tmp_path / tests_frozen.record_path(earlier)).read_text()
    monkeypatch.setattr(tests_frozen.case_history, "first_revision_with", lambda needle, path: base)
    monkeypatch.setattr(tests_frozen.case_history, "revisions", lambda name, since=None: [base])
    monkeypatch.setattr(tests_frozen.case_history, "text_at", lambda rev, name, quiet=False: text)
    cases = dict(tests_frozen.cut_cases(text))
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: cases)

    code = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]

    assert (code, (tmp_path / tests_frozen.record_path(earlier)).read_text() == kept) == (0, True)


# record(...) and check(...) called with explicit arguments: they return the exit code and speak as the CLI does.

def _in_repo(monkeypatch, tests_frozen, tmp_path, differing=()):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: list(differing))
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})


def test_record_function_writes_a_digest_line_per_file_and_returns_0_naming_nothing(
        tmp_path, tests_frozen, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.test.sh").write_text("case one\n")

    code = tests_frozen.record(str(tmp_path / "x.record"), ["a.test.sh"])

    assert (code, (tmp_path / "x.record").read_text(), capfd.readouterr()) == (
        0, "%s  a.test.sh\n" % hashlib.sha256(b"case one\n").hexdigest(), ("", ""))


def test_record_function_without_a_test_file_returns_2_saying_so_and_writes_no_record(
        tmp_path, tests_frozen, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)

    code = tests_frozen.record(str(tmp_path / "x.record"), [])

    assert (code, (tmp_path / "x.record").exists(), capfd.readouterr()) == (
        2, False, ("", "tests-frozen.sh: record needs at least one test file\n"))


def test_record_function_refuses_a_red_case_option_without_its_value_returning_2_with_the_usage(
        tmp_path, tests_frozen, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)

    code = tests_frozen.record(str(tmp_path / "x.record"), ["a.test.sh", "--red-case"])
    out, err = capfd.readouterr()

    assert (code, out, err.startswith("tests-frozen.sh: --red-case needs a <red-test-id>\nusage: ")) == (2, "", True)


def test_record_function_returns_1_naming_a_red_case_that_no_longer_exists_and_writes_no_record(
        tmp_path, tests_frozen, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.test.sh").write_text("case one\n")

    code = tests_frozen.record(str(tmp_path / "x.record"), ["--red-case", "a.test.sh::gone", "a.test.sh"])

    assert (code, (tmp_path / "x.record").exists(), capfd.readouterr()) == (
        1, False, ("tests-frozen.sh: red case a.test.sh::gone no longer exists\n\n", ""))


def test_record_function_by_step_outside_a_repository_returns_2_saying_so(tmp_path, tests_frozen, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: None)

    code = tests_frozen.record(str(tmp_path / "x.record"), ["a.test.sh"], step="a step")

    assert (code, capfd.readouterr()) == (2, ("", "tests-frozen.sh: not inside a git repository\n"))


def test_check_function_returns_0_for_an_unchanged_file_and_1_naming_a_changed_or_deleted_one(
        tmp_path, tests_frozen, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.test.sh").write_text("case one\n")
    (tmp_path / "b.test.sh").write_text("case two\n")
    record = str(tmp_path / "x.record")
    tests_frozen.record(record, ["a.test.sh", "b.test.sh"])
    capfd.readouterr()
    unchanged = tests_frozen.check(record)
    (tmp_path / "b.test.sh").write_text("case two, edited\n")
    (tmp_path / "a.test.sh").unlink()

    changed = tests_frozen.check(record)

    assert (unchanged, changed, capfd.readouterr()) == (0, 1, ("a.test.sh\nb.test.sh\n", ""))


def test_check_function_returns_2_for_a_missing_or_a_malformed_record_naming_it(
        tmp_path, tests_frozen, monkeypatch, capfd):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "bad.record").write_text("not a digest line\n")

    answers = [(tests_frozen.check(str(tmp_path / name)), capfd.readouterr()[1]) for name in ("gone.record", "bad.record")]

    assert answers == [(2, "tests-frozen.sh: record %s/gone.record is missing\n" % tmp_path),
                       (2, "tests-frozen.sh: record %s/bad.record is malformed\n" % tmp_path)]


def test_check_function_by_step_returns_2_when_the_repository_has_no_head_commit(
        tmp_path, tests_frozen, monkeypatch, capfd):
    _in_repo(monkeypatch, tests_frozen, tmp_path)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: False)

    code = tests_frozen.check(str(tmp_path / "x.record"), step="a step")

    assert (code, capfd.readouterr()) == (2, ("", "tests-frozen.sh: repository has no HEAD commit\n"))


def test_check_function_by_step_names_a_test_file_that_differs_from_head_and_is_not_in_the_record(
        tmp_path, tests_frozen, monkeypatch, capfd):
    _in_repo(monkeypatch, tests_frozen, tmp_path)
    (tmp_path / "a.test.sh").write_text("case one\n")
    record = str(tmp_path / "x.record")
    tests_frozen.record(record, ["a.test.sh"], step="a step")
    capfd.readouterr()
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: ["b.test.sh"])

    code = tests_frozen.check(record, step="a step")

    assert (code, capfd.readouterr()) == (1, ("b.test.sh\n", ""))
