"""In-process cases for veri/tests_frozen.py: a JavaScript case whose call never closes."""
import importlib

import pytest
from tests_frozen_support import make_tests_frozen


@pytest.fixture
def tests_frozen(monkeypatch):
    return make_tests_frozen(monkeypatch)


def test_cases_refuses_a_case_whose_call_the_plain_paren_count_cannot_close_either_2970(tests_frozen):
    text = "it('a', () => { (\n"

    with pytest.raises(tests_frozen.UnclosedCase):
        tests_frozen.cut_cases(text)


def test_record_over_a_js_case_whose_closing_paren_is_never_found_exits_2_naming_the_file_and_the_case_2970(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(
        'import { it } from "vitest";\n'
        'it("never closes", () => {\n  expect(1).toBe(1);\n')
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    step = "the case passes: adds a case in a.test.ts"

    code, out, err = run_cli(tests_frozen, ["record", "--step", step, "a.test.ts"], cwd=tmp_path)

    assert (code, "a.test.ts" in err, "never closes" in err, "Traceback" in err) == (2, True, True, False)


def _record_then_break(tmp_path, run_cli, tests_frozen, monkeypatch, step):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "a.test.ts"
    suite.write_text('import { it } from "vitest";\nit("never closes", () => {\n  expect(1).toBe(1);\n});\n')
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    recorded = run_cli(tests_frozen, ["record", "--step", step, "a.test.ts"], cwd=tmp_path)[0]
    suite.write_text('import { it } from "vitest";\nit("never closes", () => {\n  expect(1).toBe(1);\n')
    return recorded


def test_check_over_a_js_case_whose_closing_paren_is_never_found_exits_2_naming_the_file_and_the_case_2970(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    step = "the case passes: repairs the fixture 'db' in a.test.ts, reproduced by a case in a.test.ts ⟦fixture-repair⟧"
    recorded = _record_then_break(tmp_path, run_cli, tests_frozen, monkeypatch, step)

    code, out, err = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)

    assert (recorded, code, "a.test.ts" in err, "never closes" in err, "Traceback" in err) == (0, 2, True, True, False)


def test_check_earlier_over_a_js_case_whose_closing_paren_is_never_found_exits_2_naming_the_file_and_the_case_2970(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    earlier, later = "the earlier step", "the later step"
    recorded = _record_then_break(tmp_path, run_cli, tests_frozen, monkeypatch, earlier)
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))

    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (recorded, code, "a.test.ts" in err, "never closes" in err, "Traceback" in err) == (0, 2, True, True, False)


_DESCRIBE_UNCLOSED = (
    'import { describe, it } from "vitest";\n'
    'describe("d", () => {\n'
    '  it("bad", () => {\n    expect(foo(1).toBe(1);\n  });\n'
    '  it("next", () => {\n    expect(foo(1)).toBe(1);\n  });\n'
    '});\n')


_DESCRIBE_CLOSED = _DESCRIBE_UNCLOSED.replace("expect(foo(1).toBe(1);", "expect(foo(1)).toBe(1);")


def test_cases_refuses_a_case_whose_call_is_not_closed_before_its_enclosing_blocks_brace_2970(tests_frozen):
    with pytest.raises(tests_frozen.UnclosedCase):
        tests_frozen.cut_cases(_DESCRIBE_UNCLOSED)


def test_record_over_a_js_case_not_closed_before_its_describes_brace_exits_2_naming_the_file_and_the_case_2970(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "a.test.ts").write_text(_DESCRIBE_UNCLOSED)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})

    code, out, err = run_cli(tests_frozen, ["record", "--step", "the case passes: adds a case in a.test.ts", "a.test.ts"],
                             cwd=tmp_path)

    assert (code, "a.test.ts" in err, "bad" in err, "Traceback" in err) == (2, True, True, False)


def test_check_over_a_js_case_not_closed_before_its_describes_brace_exits_2_naming_the_file_and_the_case_2970(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    step = "the case passes: repairs the fixture 'db' in a.test.ts, reproduced by a case in a.test.ts ⟦fixture-repair⟧"
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / "a.test.ts"
    suite.write_text(_DESCRIBE_CLOSED)
    monkeypatch.setattr(tests_frozen.tests_frozen_check, "has_head", lambda: True)
    monkeypatch.setattr(tests_frozen.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(tests_frozen.tests_frozen_shared, "differing_tests", lambda: [])
    monkeypatch.setattr(tests_frozen.case_history, "cases_at", lambda rev, name: {})
    recorded = run_cli(tests_frozen, ["record", "--step", step, "a.test.ts"], cwd=tmp_path)[0]
    suite.write_text(_DESCRIBE_UNCLOSED)

    code, out, err = run_cli(tests_frozen, ["check", "--step", step], cwd=tmp_path)

    assert (recorded, code, "a.test.ts" in err, "bad" in err, "Traceback" in err) == (0, 2, True, True, False)


def test_check_earlier_over_a_case_whose_call_never_closes_removes_the_steps_pass_marker_2970(
        tmp_path, run_cli, tests_frozen, monkeypatch):
    earlier, later = "the earlier step", "the later step"
    _record_then_break(tmp_path, run_cli, tests_frozen, monkeypatch, earlier)
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, later))
    marker = tmp_path / importlib.import_module("frozen_record").pass_marker_path(later)
    marker.write_text("step: %s\n" % later)

    code = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0]

    assert (code, marker.exists()) == (2, False)
