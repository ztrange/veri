"""In-process cases for veri/diff_step.py: the quality-repair step a possible bug appends, and its budget (#4760, #5597)."""
import pytest

from diff_step_support import (
    FLIP,
    LEDGER,
    POSSIBLE_BUG,
    QUALITY,
    _verified,
    make_diff,
)


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    return make_diff(monkeypatch, run_cli, tmp_path)


def test_4760_a_test_quality_steps_possible_bug_appends_one_quality_repair_step_last_and_commits_it_as_plan(
        diff, monkeypatch):
    """SG4: the finding becomes one ⟦diff-checked⟧ ⟦quality-repair⟧ step after the ledger's last step, outside the growth
    budget (no ⟦added⟧), carrying the POSSIBLE-BUG line, committed as a plan: commit."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
    repairs = [line for line in steps if "⟦quality-repair⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert repairs == [steps[-1]]
    assert ("⟦diff-checked⟧" in repairs[0], "⟦added⟧" in repairs[0], POSSIBLE_BUG.strip() in repairs[0]) == (
        True, False, True)
    assert [a[a.index("-m") + 1].startswith("plan:") for a in commits] == [True]


def test_5597_a_possible_bug_report_with_no_suite_line_appends_the_quality_repair_step_and_ticks_with_no_report_missing(
        diff, monkeypatch):
    """criterion 2: a leaf that reverted its case and ran no suite owes no SUITE: line; the route still runs."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    ledger = diff.wt / ".tdd" / "issue-12.md"
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report=POSSIBLE_BUG)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    repairs = [line for line in steps if "⟦quality-repair⟧" in line]
    assert code == 0, err
    assert (repairs == [steps[-1]], POSSIBLE_BUG.strip() in repairs[0]) == (True, True)
    assert "step-tick.sh" in fake.names()
    assert "report-missing" not in out + err


def test_4760_a_test_quality_step_whose_leaf_reports_a_killed_flip_and_no_possible_bug_appends_no_step(diff):
    """SG4's counter-case: a FLIP: line the probe kills and no POSSIBLE-BUG: line is the ordinary test-quality route, so
    the ledger gains no step and no plan: commit is made."""
    ledger = diff.wt / ".tdd" / "issue-12.md"
    code, out, err, fake = _verified(diff, report="SUITE: ok\n" + FLIP)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert "mutation-probe.sh" in fake.names()
    assert (len(steps), [line for line in steps if "⟦quality-repair⟧" in line]) == (3, [])
    assert [a for a in commits if any(str(x).startswith("plan:") for x in a)] == []


def test_4760_a_refused_quality_repair_append_makes_no_plan_commit_does_not_tick_and_stops_exit_2(diff, monkeypatch):
    """SG4's failure path: add-ledger-step.sh refusing the append (a ledger step carries two ⟦criterion k⟧ tags) is no
    answer, so nothing is committed, the step stays open and the run stops exit 2."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    ledger = diff.wt / ".tdd" / "issue-12.md"
    ledger.write_text("# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two, tagged twice ⟦criterion 1⟧ ⟦criterion 2⟧\n" % QUALITY)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 2
    assert (commits, "step-tick.sh" in fake.names()) == ([], False)
    assert "⟦quality-repair⟧" not in ledger.read_text()


def test_4760_a_spent_quality_repair_budget_appends_no_step_makes_no_plan_commit_and_ticks_exit_0(diff, monkeypatch):
    """SG5: with VERI_QUALITY_REPAIRS=0 the finding causes no repair step, and a spent budget is not a bail: the step
    ticks, exit 0."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "0")
    ledger = diff.wt / ".tdd" / "issue-12.md"
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    before = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert (len(steps), [line for line in steps if "⟦quality-repair⟧" in line]) == (len(before), [])
    assert commits == []
    assert "step-tick.sh" in fake.names()


def test_4760_a_ledger_already_holding_one_quality_repair_step_gets_no_second_at_the_default_budget_and_ticks(
        diff, monkeypatch):
    """SG5: VERI_QUALITY_REPAIRS counts the run's ⟦quality-repair⟧ steps; at the default 1, with one already in the
    ledger, a further finding appends no step and makes no plan: commit, and the step ticks, exit 0."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    ledger = diff.wt / ".tdd" / "issue-12.md"
    ledger.write_text((LEDGER % QUALITY) + "- [ ] fix the bug ⟦diff-checked⟧ ⟦quality-repair⟧ ⟦criterion 2⟧\n")
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    repairs = [line for line in ledger.read_text().split("\n") if line.startswith("- [") and "⟦quality-repair⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert len(repairs) == 1
    assert commits == []
    assert "step-tick.sh" in fake.names()


def test_4760_a_quality_repairs_cap_of_2_with_one_quality_repair_step_already_in_the_ledger_appends_a_second(
        diff, monkeypatch):
    """SG5: the cap is read from VERI_QUALITY_REPAIRS, not fixed at 1: at 2, with one ⟦quality-repair⟧ step already in
    the ledger, a further finding appends a second one, last, as a plan: commit."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "2")
    ledger = diff.wt / ".tdd" / "issue-12.md"
    ledger.write_text((LEDGER % QUALITY) + "- [ ] fix the bug ⟦diff-checked⟧ ⟦quality-repair⟧ ⟦criterion 2⟧\n")
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [")]
    repairs = [line for line in steps if "⟦quality-repair⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert (len(repairs), repairs[-1] == steps[-1], POSSIBLE_BUG.strip() in repairs[-1]) == (2, True, True)
    assert [a[a.index("-m") + 1].startswith("plan:") for a in commits] == [True]


def test_4760_a_spent_quality_repair_budget_appends_the_possible_bug_to_the_test_quality_record_as_not_fixed(
        diff, monkeypatch):
    """SG5: past VERI_QUALITY_REPAIRS the finding is not repaired, so it lands in .tdd/issue-<n>-test-quality, the record
    the PR body's ### Test quality section renders as `<kind> | <file>::<case> | <why>`, after the lines already there."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "0")
    record = diff.wt / ".tdd" / "issue-12-test-quality"
    earlier = "redundant | tests/test_a.py::test_other | the same as test_split\n"
    record.write_text(earlier)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    assert code == 0, err
    assert record.read_text() == earlier + (
        "possible-bug | tests/test_a.py::test_split | expects [300, 300, 300], code yields [300, 300, 299];"
        " not fixed: past VERI_QUALITY_REPAIRS\n")


def test_5597_a_possible_bug_report_with_no_suite_line_past_the_repair_budget_writes_the_record_line_and_ticks(
        diff, monkeypatch):
    """criterion 2: with VERI_QUALITY_REPAIRS spent, a report with no SUITE: line still reaches the record route."""
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", "0")
    record = diff.wt / ".tdd" / "issue-12-test-quality"
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report=POSSIBLE_BUG)

    assert code == 0, err
    assert record.read_text() == (
        "possible-bug | tests/test_a.py::test_split | expects [300, 300, 300], code yields [300, 300, 299];"
        " not fixed: past VERI_QUALITY_REPAIRS\n")
    assert "step-tick.sh" in fake.names()
    assert "report-missing" not in out + err


def test_4760_a_possible_bug_within_the_default_budget_leaves_the_test_quality_record_byte_for_byte_unchanged(
        diff, monkeypatch):
    """SG5's counter-case: at the default VERI_QUALITY_REPAIRS with no ⟦quality-repair⟧ step in the ledger, the finding
    is repaired by its own step, so .tdd/issue-<n>-test-quality keeps exactly the bytes it held."""
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    record = diff.wt / ".tdd" / "issue-12-test-quality"
    earlier = b"redundant | tests/test_a.py::test_other | the same as test_split\n"
    record.write_bytes(earlier)
    diff(step=QUALITY, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=QUALITY, report="SUITE: ok\n" + POSSIBLE_BUG)

    assert code == 0, err
    assert "⟦quality-repair⟧" in (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert record.read_bytes() == earlier
