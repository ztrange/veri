"""In-process cases for veri/step_close.py: what it does with verdict-test-change's PASS, REJECT or failure (#6483)."""
import hashlib
import importlib
import os

import pytest
from step_close_support import BODY, GREEN_SHA, STEP, Fake, _named, make_close


@pytest.fixture
def close(monkeypatch, run_cli, tmp_path):
    return make_close(monkeypatch, run_cli, tmp_path)


def test_a_verdict_test_change_pass_rerecords_the_judged_cases_as_approved_then_clears_and_commits_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    reason = "the lost check is still made by tests/test_b.py::test_b\nVERDICT: PASS\n"
    (close.wt / ".tdd" / "verify-test-change.reason").write_text(reason)

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            approved = any(c[1][:1] == ("rerecord-approved",) for c in self.calls)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",) and not approved:
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Refused(), ledger=ledger)

    assert code == 0, out
    approved = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert [(args[:3], args[3].strip(), args[4:]) for args in approved] == [
        (("rerecord-approved", ".tdd/issue-12.md", "--approval"), reason.strip(), ("tests/test_a.py::test_a",))]
    refactored, approval = ("tests-frozen.sh", ("rerecord-refactored",)), ("tests-frozen.sh", ("rerecord-approved",))
    steps = [refactored, approval, refactored, ("clear-refactor-pending.sh", (".tdd/issue-12.md",)),
             ("git", ("commit",))]
    assert [call for call in _named(fake) if call in steps] == steps


def test_a_verdict_test_change_exit_2_stops_step_close_with_2_rerecording_and_clearing_nothing_6483(close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (close.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line\n")
    (close.wt / ".tdd" / "issue-12-green-half").write_text("step=%s\ntest_path=tests/test_a.py\n" % STEP)

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (2, "")}), ledger=ledger)

    assert code == 2, out
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)] == []
    assert "clear-refactor-pending.sh" not in fake.names() and ("git", ("commit",)) not in _named(fake)
    assert importlib.import_module("veri.fused_step").rejected(str(close.wt), "12", "refactor-half", STEP) is None
    assert not (close.wt / ".tdd" / "verify-refactor.reason").exists()


def test_after_rerecord_approved_it_runs_rerecord_refactored_again_before_the_clear_6483(close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (close.wt / ".tdd" / "verify-test-change.reason").write_text("acceptable\nVERDICT: PASS\n")

    class RefusedUntilApproved(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            approved = any(c[1][:1] == ("rerecord-approved",) for c in self.calls)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",) and not approved:
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=RefusedUntilApproved(), ledger=ledger)

    assert code == 0, out
    steps = [("tests-frozen.sh", ("rerecord-refactored",)), ("tests-frozen.sh", ("rerecord-approved",)),
             ("clear-refactor-pending.sh", (".tdd/issue-12.md",))]
    assert [call for call in _named(fake) if call in steps] == [steps[0], steps[1], steps[0], steps[2]]
    again = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-refactored",)]
    assert again == [("rerecord-refactored", ".tdd/issue-12.md", GREEN_SHA)] * 2


def test_a_verdict_test_change_pass_posts_the_test_change_comment_with_the_judged_ids_after_rerecord_approved_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\ncase: test_b\n"
        + "".join("body: tests/test_a.py\t%s\t%s\n" % (case, "0" * 64) for case in ("test_a", "test_b")))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (close.wt / ".tdd" / "verify-test-change.reason").write_text("acceptable\nVERDICT: PASS\n")

    class RefusedUntilApproved(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            approved = any(c[1][:1] == ("rerecord-approved",) for c in self.calls)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",) and not approved:
                skipped = "".join("skipped: tests/test_a.py %s (an assertion changed)\n" % c
                                  for c in ("test_a", "test_b"))
                return 1, "test_a (%s)\ntest_b (%s)\n" % (earlier, earlier), skipped
            return answer

    code, out, err, fake = close(fake=RefusedUntilApproved(), ledger=ledger)

    assert code == 0, out
    told = [("rerecord-approved",) if c[0] == "tests-frozen.sh" else c[1][:2] + tuple(sorted(c[1][2:]))
            for c in fake.calls
            if c[1][:1] == ("rerecord-approved",) or c[0] == "comment.sh" and c[1][1:2] == ("test-change",)]
    assert told == [("rerecord-approved",),
                    ("12", "test-change", "tests/test_a.py::test_a", "tests/test_a.py::test_b")]


def test_a_rerecord_approved_exit_2_stops_step_close_with_2_posting_no_comment_and_clearing_nothing_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (close.wt / ".tdd" / "verify-test-change.reason").write_text("acceptable\nVERDICT: PASS\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Refused({("tests-frozen.sh", "rerecord-approved"): (2, "")}), ledger=ledger)

    assert code == 2, out
    assert [c[1] for c in fake.calls if c[0] == "comment.sh" and c[1][1:2] == ("test-change",)] == []
    assert "clear-refactor-pending.sh" not in fake.names() and ("git", ("commit",)) not in _named(fake)


def test_a_non_zero_test_change_comment_stops_step_close_with_its_code_clearing_and_committing_nothing_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (close.wt / ".tdd" / "verify-test-change.reason").write_text("acceptable\nVERDICT: PASS\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            approved = any(c[1][:1] == ("rerecord-approved",) for c in self.calls)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",) and not approved:
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            if os.path.basename(name) == "comment.sh" and args[1:2] == ("test-change",):
                return 2, "", ""
            return answer

    code, out, err, fake = close(fake=Refused(), ledger=ledger)

    assert code == 2, out
    assert out.splitlines()[-1].startswith("stopped at 6 comment.sh 12 test-change")
    assert "clear-refactor-pending.sh" not in fake.names() and ("git", ("commit",)) not in _named(fake)


def test_a_verdict_test_change_reject_leaves_the_refactor_half_rejected_record_and_exits_1_changing_nothing_else_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (close.wt / ".tdd" / "issue-12-green-half").write_text("step=%s\ntest_path=tests/test_a.py\n" % STEP)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            if os.path.basename(name) == "git" and args[:1] == ("log",) and "-p" in args:
                return 0, "\0%s\n\n@@ -3 +3 @@\n-a\n+b\n" % GREEN_SHA, ""
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (1, "")}), ledger=ledger)

    assert code == 1, out
    rejected = importlib.import_module("veri.fused_step").rejected(str(close.wt), "12", "refactor-half", STEP)
    assert rejected is not None
    expected = {"green_sha": GREEN_SHA, "step_green": GREEN_SHA, "test_path": "tests/test_a.py", "count": 1,
                "budget": 5, "stopped": "nothing-left", "touched": "src/a.py,tests/test_a.py"}
    assert {name: rejected[1].get(name) for name in expected} == expected
    assert [c[1][0] for c in fake.calls if c[0] == "tests-frozen.sh"] == ["rerecord-refactored"]
    assert "clear-refactor-pending.sh" not in fake.names() and ("git", ("commit",)) not in _named(fake)


@pytest.mark.parametrize("counted, touched, code_wanted, left", [
    ((0, "2\n"), (0, "src/b.py\n"), 1, "src/b.py"), ((0, "2\n"), (3, ""), 1, ""),
    ((0, "2\n"), (2, ""), 2, None), ((128, ""), (0, "src/b.py\n"), 128, None)])
def test_a_verdict_test_change_reject_after_a_refactor_done_by_hand_still_leaves_the_rejected_record_and_exits_1_6483(
        close, tmp_path, counted, touched, code_wanted, left):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (close.wt / ".tdd" / "issue-12-green-half").write_text("step=%s\ntest_path=tests/test_a.py\n" % STEP)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            if os.path.basename(name) == "git" and args[:1] == ("log",) and "-p" in args:
                return 0, "\0%s\n\n@@ -3 +3 @@\n-a\n+b\n" % GREEN_SHA, ""
            return answer

    by_hand = "step=%s\ngreen_sha=%s\nverdict_log=none\n" % (STEP, GREEN_SHA)
    code, out, err, fake = close(half=by_hand, ledger=ledger, fake=Refused({
        ("wait-leaf.sh", None): (1, ""), ("git", "rev-list"): counted,
        ("refactor-budget.sh", "0"): (0, "refactor 0/7\n"), ("refactor-touched.sh", GREEN_SHA): touched}))

    assert code == code_wanted, out
    rejected = importlib.import_module("veri.fused_step").rejected(str(close.wt), "12", "refactor-half", STEP)
    kept = {} if rejected is None else {name: rejected[1].get(name) for name in (
        "green_sha", "step_green", "test_path", "count", "budget", "stopped", "touched")}
    assert kept == ({} if left is None else {
        "green_sha": GREEN_SHA, "step_green": GREEN_SHA, "test_path": "tests/test_a.py", "count": 2, "budget": 7,
        "stopped": "nothing-left", "touched": left})
    assert fake.call("git", "rev-list")[1] == ("rev-list", "--count", GREEN_SHA + "..HEAD")


def test_a_verdict_test_change_reject_writes_the_reason_and_a_test_change_line_per_judged_case_for_the_revise_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\ncase: test_b\nbody: tests/test_a.py\ttest_a\t%s\nbody: tests/test_b.py\ttest_b\t%s\n"
        % ("0" * 64, "1" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (close.wt / ".tdd" / "issue-12-green-half").write_text("step=%s\ntest_path=tests/test_a.py\n" % STEP)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    reason = "test_a no longer checks the empty input\nVERDICT: REJECT"
    (close.wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return (1, "test_a (%s)\ntest_b (%s)\n" % (earlier, earlier),
                        "skipped: tests/test_a.py test_a (an assertion changed)\n"
                        "skipped: tests/test_b.py test_b (an assertion changed)\n")
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (1, "")}), ledger=ledger)

    assert code == 1, out
    path = close.wt / ".tdd" / "verify-refactor.reason"
    written = path.read_text() if path.exists() else ""
    assert reason in written
    assert sorted(line for line in written.splitlines() if line.startswith("TEST_CHANGE:")) == [
        "TEST_CHANGE: tests/test_a.py::test_a", "TEST_CHANGE: tests/test_b.py::test_b"]


def test_a_rerecord_refactored_exit_1_after_rerecord_approved_stops_step_close_clearing_and_committing_nothing_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (close.wt / ".tdd" / "verify-test-change.reason").write_text("acceptable\nVERDICT: PASS\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Refused(), ledger=ledger)

    assert code == 1, out
    assert [c[1][0] for c in fake.calls if c[0] == "tests-frozen.sh"] == [
        "rerecord-refactored", "rerecord-approved", "rerecord-refactored"]
    assert "clear-refactor-pending.sh" not in fake.names() and ("git", ("commit",)) not in _named(fake)
