"""In-process check-earlier cases on a python case whose recorded helpers: digest only an older formula gives
(#3164, #4642, #4868), on a history committed through fed_commits (PRD 017.8)."""
import importlib

import pytest
from veri.case_identity import assertion_lines


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


# Names, not literals, in calls: a literal suite path reads as a nested run.
SUITE = "tests/test_suite.py"
OLDER = "def test_older_case():\n    assert True\n"
EARLIER, CURRENT = "step one adds a case", "step two adds nothing"
WITH_TEST_B = ("def helper():\n    assert 1 == 1\n\n\ndef test_a():\n    helper()\n\n\n"
               "def test_b():\n    assert 3 == 3\n")


@pytest.fixture
def based(tmp_path, fed_commits):
    """tmp_path holding tests/ and .tdd/, the suite holding OLDER committed as "base"; returns the fed_commits log."""
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / SUITE).write_text(OLDER)
    repo = fed_commits()
    repo.add("tests")
    repo.commit("base")
    return repo


def _legacy_recorded(root, run_cli, tests_frozen, text):
    """Step EARLIER records OLDER + text; the record's helpers: lines are replaced by one for test_a holding the legacy
    digest of text. Returns (record, ledger)."""
    suite = root / SUITE
    suite.write_text(OLDER + "\n\n" + text)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=root)
    (record,) = (root / ".tdd").glob("tests-frozen-*.record")
    legacy = tests_frozen.body_digest("\n".join(sorted(assertion_lines(text))))
    kept = [line for line in record.read_text().splitlines(keepends=True) if not line.startswith("helpers:")]
    record.write_text("".join(kept) + "helpers: %s\ttest_a\t%s\n" % (SUITE, legacy))
    ledger = root / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    return record, ledger


def test_check_earlier_exits_1_and_leaves_a_legacy_helpers_line_as_recorded_when_its_own_case_was_edited_3164(
        tmp_path, run_cli, tests_frozen, based):
    record, ledger = _legacy_recorded(tmp_path, run_cli, tests_frozen, WITH_TEST_B)
    before = record.read_text()
    edited = WITH_TEST_B.replace("    helper()\n", "    helper()\n    assert 9 == 9\n")
    (tmp_path / SUITE).write_text(OLDER + "\n\n" + edited)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=tmp_path)

    assert (code, "test_a" in out, record.read_text()) == (1, True, before)


# (suite text under OLDER, the assertion lines the older formula digested)
OLDER_FORMULAS = {
    "stop_at_func": ("def helper():\n    assert 1 == 1\n\n\ndef test_a():\n    helper()\n\n\n"
                     "def other():\n    assert 2 == 2\n",
                     "assert1==1\nassert2==2"),
    "non_transitive": ("def inner():\n    assert 1 == 1\n\n\ndef outer():\n    assert 2 == 2\n    inner()\n\n\n"
                       "def test_a():\n    outer()\n\n\ndef other():\n    assert 3 == 3\n",
                       "assert2==2"),
    "uncut": ("def helper():\n    assert 1 == 1\n\n\nclass TestA:\n    def test_a(self):\n        helper()\n"
              "        assert 2 == 2\n\n\ndef other():\n    assert 3 == 3\n",
              "assert1==1\nassert2==2"),
}


@pytest.mark.parametrize("text, digested", OLDER_FORMULAS.values(), ids=OLDER_FORMULAS)
def test_check_earlier_exits_1_and_leaves_the_record_when_only_an_older_formula_gives_its_helpers_digest_6092(
        tmp_path, run_cli, tests_frozen, based, text, digested):
    suite = tmp_path / SUITE
    suite.write_text(OLDER + "\n\n" + text)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=tmp_path)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    kept = [line for line in record.read_text().splitlines(keepends=True) if not line.startswith("helpers:")]
    record.write_text("".join(kept) + "helpers: %s\ttest_a\t%s\n" % (SUITE, tests_frozen.body_digest(digested)))
    ledger = tmp_path / ".tdd/ledger.md"
    ledger.write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    before = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=tmp_path)

    assert (code, "test_a" in out, record.read_bytes()) == (1, True, before)
