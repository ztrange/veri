"""In-process `check-earlier` cases for veri/tests_frozen.py: an earlier step's case renamed, repeated or holding quotes."""
import importlib

import pytest
from tests_frozen_check_earlier_support import OLDER, SUITE, make_based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


@pytest.fixture
def based(tmp_path, fed_commits):
    return make_based(tmp_path, fed_commits)


def test_check_earlier_exits_0_printing_nothing_for_an_earlier_steps_case_renamed_with_its_text_otherwise_unchanged_2329(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two renames it"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2329():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_and_renamed_2329():\n    assert 1 == 2\n")
    based.add("tests")
    based.commit("step two")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_exits_0_printing_nothing_for_an_earlier_steps_jest_case_renamed_whose_double_quoted_title_holds_an_apostrophe_5533(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a jest case", "step two renames it"
    jest = "tests/suite.test.js"
    body = "  expect(1).toBe(1);\n});\n"
    (tmp_path / jest).write_text('it("grants a, in the role\'s policies", () => {\n' + body)
    run_cli(tests_frozen, ["record", "--step", earlier, jest], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / jest).write_text('it("grants b, in the role\'s policies", () => {\n' + body)
    based.add("tests")
    based.commit("step two")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_exits_1_naming_the_old_case_and_its_step_when_an_earlier_steps_case_is_renamed_and_its_body_changed_2329(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds a case", "step two renames and weakens it"
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_2329():\n    assert 1 == 2\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_pinned_and_renamed_2329():\n    assert True\n")
    based.add("tests")
    based.commit("step two")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert code == 1
    assert "test_pinned_2329" in out and earlier in out


def test_check_earlier_exits_1_naming_exactly_one_case_when_two_identical_earlier_cases_are_removed_for_one_added_case_2419(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds two cases", "step two folds them into one"
    (tmp_path / SUITE).write_text(
        OLDER + "\n\ndef test_alpha_2419():\n    assert 1 == 1\n"
        "\n\ndef test_beta_2419():\n    assert 1 == 1\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(OLDER + "\n\ndef test_gamma_2419():\n    assert 1 == 1\n")
    based.add("tests")
    based.commit("step two")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert code == 1
    assert len(out.splitlines()) == 1


def test_check_earlier_exits_1_naming_exactly_the_third_of_three_identical_earlier_cases_removed_for_two_added_cases_2419(
        tmp_path, run_cli, tests_frozen, based):
    earlier, current = "step one adds three cases", "step two folds them into two"
    (tmp_path / SUITE).write_text(
        OLDER + "\n\ndef test_alpha_2419():\n    assert 1 == 1\n"
        "\n\ndef test_beta_2419():\n    assert 1 == 1\n"
        "\n\ndef test_delta_2419():\n    assert 1 == 1\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    based.add("tests")
    based.commit("step one")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    (tmp_path / SUITE).write_text(
        OLDER + "\n\ndef test_gamma_2419():\n    assert 1 == 1\n"
        "\n\ndef test_epsilon_2419():\n    assert 1 == 1\n")
    based.add("tests")
    based.commit("step two")

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (1, "test_delta_2419 (%s)\n" % earlier)


@pytest.mark.parametrize("quoted", ["expect(s).toMatch(/won't/)", "expect(s).toBe('won\\'t')", "expect(')').toBe(')')"])
def test_check_earlier_exits_0_printing_nothing_when_a_later_step_adds_a_quote_bearing_case_after_an_earlier_steps_case_throwing_a_quote_bearing_regex_5426(
        tmp_path, run_cli, tests_frozen, fed_commits, quoted):
    spec = "src/View.test.ts"
    case_a = ("  it('#5426 warns on a closed conversation', () => {\n"
              "    expect(() => { throw /it's/; }).toThrow();\n  });\n")
    case_b = "  it('#5426 later step adds this', () => {\n    const s = 'x';\n    %s;\n  });\n" % quoted
    top, bottom = "describe('View', () => {\n", "});\n"
    (tmp_path / "src").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / spec).write_text(top + bottom)
    repo = fed_commits()
    repo.add("src")
    repo.commit("base")
    earlier, current = "step five adds a case", "step eight adds another"
    (tmp_path / spec).write_text(top + case_a + bottom)
    run_cli(tests_frozen, ["record", "--step", earlier, spec], cwd=tmp_path)
    repo.add("src")
    repo.commit("step five")
    (tmp_path / spec).write_text(top + case_a + "\n" + case_b + bottom)
    repo.add("src")
    repo.commit("step six")
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", current], cwd=tmp_path)

    assert (code, out) == (0, "")
