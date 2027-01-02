"""In-process cases for veri/tests_frozen.py: record's --red-case, what it accepts, refuses and writes as a refusal event."""
import json

import pytest
from tests_frozen_support import make_tests_frozen


@pytest.fixture
def tests_frozen(monkeypatch):
    return make_tests_frozen(monkeypatch)


@pytest.mark.parametrize("value", ["::name", "path::"])
def test_record_refuses_a_red_case_value_with_an_empty_half_around_the_double_colon_and_writes_no_record_2269(
        tmp_path, run_cli, tests_frozen, value):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.sh").write_text("case one\n")

    code, out, err = run_cli(tests_frozen, ["record", ".tdd/x.record", "--red-case", value, "a.test.sh"], cwd=tmp_path)

    assert (code, out, "--red-case" in err and value in err, sorted(p.name for p in (tmp_path / ".tdd").iterdir() if p.name != "events.jsonl")) == (
        2, "", True, [])


def test_record_refuses_a_red_case_that_no_longer_exists_in_its_test_file_naming_it_and_keeps_the_old_record_2269(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "test_a.py"
    suite.write_text("def test_kept():\n    assert 1\n")
    record = tmp_path / ".tdd" / "x.record"
    record.write_text("old record\n")

    code, out, err = run_cli(
        tests_frozen, ["record", ".tdd/x.record", "--red-case", "test_a.py::test_gone", "test_a.py"], cwd=tmp_path)

    assert (code, "test_a.py::test_gone" in out, record.read_text()) == (1, True, "old record\n")


def test_record_with_a_red_case_still_present_records_exactly_as_without_it_2269(tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "test_a.py").write_text("def test_kept():\n    assert 1\n")

    plain = run_cli(tests_frozen, ["record", ".tdd/plain.record", "test_a.py"], cwd=tmp_path)
    withcase = run_cli(
        tests_frozen, ["record", ".tdd/case.record", "--red-case", "test_a.py::test_kept", "test_a.py"], cwd=tmp_path)

    recorded = {p.name: p.read_text() for p in (tmp_path / ".tdd").iterdir()}
    assert (plain[0], withcase, recorded.get("case.record")) == (0, (0, "", ""), recorded["plain.record"])


def test_record_accepts_a_red_case_qualified_by_its_enclosing_describe_and_writes_the_record_4870(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        "describe('outer', () => {\n  it('inner case', () => {\n    expect(1).toBe(1)\n  })\n})\n")

    result = run_cli(
        tests_frozen, ["record", ".tdd/x.record", "--red-case", "a.test.ts::outer > inner case", "a.test.ts"],
        cwd=tmp_path)

    assert (result, (tmp_path / ".tdd" / "x.record").is_file()) == ((0, "", ""), True)


def test_record_accepts_a_red_case_qualified_by_its_describe_joined_by_one_space_jest_form_4911(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        "describe('a lead told in simulation mode', () => {\n  it('clears the mark', () => {\n"
        "    expect(1).toBe(1)\n  })\n})\n")

    result = run_cli(
        tests_frozen,
        ["record", ".tdd/x.record", "--red-case", "a.test.ts::a lead told in simulation mode clears the mark",
         "a.test.ts"], cwd=tmp_path)

    assert (result, (tmp_path / ".tdd" / "x.record").is_file()) == ((0, "", ""), True)


def test_record_refuses_a_space_joined_red_case_whose_it_title_is_absent_and_keeps_the_old_record_4911(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        "describe('a lead told in simulation mode', () => {\n  it('clears the mark', () => {\n"
        "    expect(1).toBe(1)\n  })\n})\n")
    record = tmp_path / ".tdd" / "x.record"
    record.write_text("old record\n")
    case = "a lead told in simulation mode keeps the mark"

    code, out, err = run_cli(
        tests_frozen, ["record", ".tdd/x.record", "--red-case", "a.test.ts::" + case, "a.test.ts"], cwd=tmp_path)

    assert (code, "a.test.ts::%s no longer exists" % case in out, record.read_text()) == (1, True, "old record\n")


def test_record_accepts_a_red_case_qualified_by_two_nested_describes_4870(tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        "describe('a', () => {\n  describe('b', () => {\n    it('inner case', () => {\n      expect(1).toBe(1)\n"
        "    })\n  })\n})\n")

    result = run_cli(
        tests_frozen, ["record", ".tdd/x.record", "--red-case", "a.test.ts::a > b > inner case", "a.test.ts"],
        cwd=tmp_path)

    assert (result, (tmp_path / ".tdd" / "x.record").is_file()) == ((0, "", ""), True)


@pytest.mark.parametrize("case", ["maps a > b::c", "outer > maps a > b::c"])
def test_record_accepts_a_red_case_whose_it_title_holds_an_arrow_and_a_double_colon_bare_or_qualified_4870(
        tmp_path, run_cli, tests_frozen, case):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        "describe('outer', () => {\n  it('maps a > b::c', () => {\n    expect(1).toBe(1)\n  })\n})\n")

    result = run_cli(
        tests_frozen, ["record", ".tdd/x.record", "--red-case", "a.test.ts::" + case, "a.test.ts"], cwd=tmp_path)

    assert (result, (tmp_path / ".tdd" / "x.record").is_file()) == ((0, "", ""), True)


def test_record_refuses_a_describe_qualified_red_case_whose_it_title_is_absent_and_keeps_the_old_record_4870(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        "describe('outer', () => {\n  it('kept case', () => {\n    expect(1).toBe(1)\n  })\n})\n")
    record = tmp_path / ".tdd" / "x.record"
    record.write_text("old record\n")

    code, out, err = run_cli(
        tests_frozen, ["record", ".tdd/x.record", "--red-case", "a.test.ts::outer > gone case", "a.test.ts"],
        cwd=tmp_path)

    assert (code, "a.test.ts::outer > gone case no longer exists" in out, record.read_text()) == (1, True, "old record\n")


def test_record_step_with_a_red_case_whose_test_file_is_gone_exits_1_naming_it_and_writes_no_record_2269(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / "test_b.py").write_text("def test_b():\n    assert 1\n")

    code, out, err = run_cli(
        tests_frozen,
        ["record", "--step", "step one", "--red-case", "gone/test_a.py::test_gone", "test_b.py"],
        cwd=tmp_path)

    journal = tmp_path / ".tdd" / "events.jsonl"
    events = journal.read_text().splitlines() if journal.exists() else []
    assert (code, "gone/test_a.py::test_gone" in out, "Traceback" in err,
            sorted(p.name for p in tmp_path.rglob("*.record")),
            ["gone/test_a.py::test_gone" in line for line in events]) == (1, True, False, [], [True])


def test_record_with_a_red_case_flag_and_no_value_is_exit_2_printing_the_usage_line_without_a_traceback_2269(
        tmp_path, run_cli, tests_frozen):
    code, out, err = run_cli(tests_frozen, ["record", "--step", "x", "--red-case"], cwd=tmp_path)

    assert (code, out, tests_frozen.USAGE in err, "Traceback" in err, sorted(p.name for p in tmp_path.rglob("*") if p.name not in (".tdd", "events.jsonl"))) == (
        2, "", True, False, [])


def test_record_resolves_a_red_case_naming_a_vitest_it_or_test_in_a_ts_file_and_still_exits_1_for_one_the_file_lacks_2426(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        'import { it, test } from "vitest";\n'
        'it("adds two numbers", () => {\n  expect(1 + 1).toBe(2);\n});\n'
        'test("subtracts", () => {\n  expect(2 - 1).toBe(1);\n});\n')

    answers = [
        run_cli(tests_frozen, ["record", ".tdd/%s.record" % name, "--red-case", "a.test.ts::" + case, "a.test.ts"],
                cwd=tmp_path)
        for name, case in (("it", "adds two numbers"), ("test", "subtracts"), ("gone", "divides"))]

    assert [(code, out.strip()) for code, out, _ in answers] == [
        (0, ""), (0, ""), (1, "tests-frozen.sh: red case a.test.ts::divides no longer exists")]


def _refusals(tmp_path):
    journal = tmp_path / ".tdd" / "events.jsonl"
    lines = [line for line in journal.read_text().splitlines() if line.strip()] if journal.exists() else []
    return [json.loads(line) for line in lines]


def test_record_over_a_deleted_red_case_exits_1_and_writes_a_refusal_event_naming_it_3778(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "test_a.py").write_text("def test_kept():\n    assert 1\n")
    monkeypatch.setenv("VERI_ISSUE", "3778")
    monkeypatch.setenv("VERI_ACTOR", "conductor")

    code, _, _ = run_cli(
        tests_frozen, ["record", "--step", "step one", "--red-case", "test_a.py::test_gone", "test_a.py"],
        cwd=tmp_path)
    events = _refusals(tmp_path)

    assert (code, [(e["event"], e["exit"], "test_a.py::test_gone" in e["reason"], e["issue"], e["actor"],
                    isinstance(e["ts"], int)) for e in events]) == (
        1, [("tests-frozen-refused", "1", True, "3778", "conductor", True)])


def test_record_step_given_no_test_file_exits_2_and_writes_a_refusal_event_carrying_the_exit_code_3778(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])

    code, _, _ = run_cli(tests_frozen, ["record", "--step", "step one"], cwd=tmp_path)

    assert (code, [(e["event"], e["exit"]) for e in _refusals(tmp_path)]) == (
        2, [("tests-frozen-refused", "2")])


def test_record_with_a_malformed_red_case_exits_2_and_writes_a_refusal_event_with_its_reason_3778(
        tmp_path, run_cli, tests_frozen):
    (tmp_path / ".tdd").mkdir()

    code, _, _ = run_cli(tests_frozen, ["record", "rec", "--red-case", "no_separator", "test_a.py"], cwd=tmp_path)

    assert (code, [(e["event"], e["exit"], "--red-case no_separator" in e["reason"])
                   for e in _refusals(tmp_path)]) == (2, [("tests-frozen-refused", "2", True)])


def test_record_whose_every_recorded_case_is_gone_exits_2_and_writes_a_refusal_event_3778(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "test_a.py").write_text("")
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "_added_cases", lambda name: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "guard_subjects", lambda step: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "_kept_cases", lambda *a, **k: [])
    monkeypatch.setattr(tests_frozen.tests_frozen_record, "_recorded_digests", lambda record, name: ["old"])

    code, _, _ = run_cli(tests_frozen, ["record", "--step", "step one", "test_a.py"], cwd=tmp_path)

    assert (code, [(e["event"], e["exit"], "nothing left to record" in e["reason"])
                   for e in _refusals(tmp_path)]) == (2, [("tests-frozen-refused", "2", True)])


@pytest.mark.parametrize("title, case", [
    ("`cost \\${x} y`", "cost ${x} y"), ("'\\d matches'", "d matches"), ("'a\\-b'", "a-b")])
def test_record_accepts_a_red_case_named_as_the_runner_reports_a_title_escaping_a_plain_character_5425(
        tmp_path, run_cli, tests_frozen, title, case):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text("it(%s, () => {\n  expect(1).toBe(1)\n})\n" % title)

    result = run_cli(tests_frozen, ["record", ".tdd/x.record", "--red-case", "a.test.ts::" + case, "a.test.ts"],
                     cwd=tmp_path)

    assert (result, (tmp_path / ".tdd" / "x.record").is_file()) == ((0, "", ""), True)
