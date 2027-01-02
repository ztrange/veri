"""In-process cases for veri/step_close.py: when and how it launches verdict-test-change (#6483, #6565)."""
import hashlib
import os

import pytest
from step_close_support import BODY, STEP, Fake, _named, make_close


@pytest.fixture
def close(monkeypatch, run_cli, tmp_path):
    return make_close(monkeypatch, run_cli, tmp_path)


def test_a_rerecord_refactored_exit_1_naming_a_refused_frozen_case_launches_verdict_test_change_and_waits_6483(
        close, tmp_path):
    earlier, refused = "zero works ⟦criterion 9⟧", "tests/test_a.py::test_a"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (3, "")}), ledger=ledger)

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-test-change")
    launched = [c[1] for c in fake.calls if c[0] == "detach-leaf.sh"]
    assert [(args[1], os.path.basename(args[2])) for args in launched] == [("verdict-test-change", "run-verdict.sh")]
    judged = launched[0][launched[0].index("test-change"):]
    assert judged == ("test-change", ".tdd/issue-12-spec.md", refused)
    assert "clear-refactor-pending.sh" not in fake.names() and ("git", ("commit",)) not in _named(fake)


def test_a_skipped_case_rerecord_refactored_does_not_refuse_is_not_sent_to_verdict_test_change_6483(close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\ncase: test_b\n"
        + "".join("body: tests/test_a.py\t%s\t%s\n" % (case, "0" * 64) for case in ("test_a", "test_b")))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                skipped = "".join("skipped: tests/test_a.py %s (an assertion changed)\n" % c
                                  for c in ("test_a", "test_b"))
                return 1, "test_a (%s)\n" % earlier, skipped
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (3, "")}), ledger=ledger)

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-test-change")
    launched = fake.call("detach-leaf.sh")[1]
    judged = launched[launched.index("test-change"):]
    assert judged == ("test-change", ".tdd/issue-12-spec.md", "tests/test_a.py::test_a")


def test_a_case_only_the_refused_list_names_is_not_sent_to_verdict_test_change_6483(close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\ncase: test_b\n"
        + "".join("body: tests/test_a.py\t%s\t%s\n" % (case, "0" * 64) for case in ("test_a", "test_b")))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return (1, "test_a (%s)\ntest_b (%s)\n" % (earlier, earlier),
                        "skipped: tests/test_a.py test_a (an assertion changed)\n")
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (3, "")}), ledger=ledger)

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-test-change")
    launched = fake.call("detach-leaf.sh")[1]
    judged = launched[launched.index("test-change"):]
    assert judged == ("test-change", ".tdd/issue-12-spec.md", "tests/test_a.py::test_a")


def test_step_close_called_again_while_verdict_test_change_runs_waits_for_it_and_launches_no_second_one_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (close.wt / ".tdd" / "conductor.pid").write_text("4242\nstarted\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Running(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    fake = Running({("wait-leaf.sh", None): (3, "")})
    close(fake=fake, ledger=ledger)
    first_call = len(fake.calls)

    code, out, err, fake = close(fake=fake, ledger=ledger)

    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["verdict-test-change"]
    assert [c[1] for c in fake.calls[first_call:] if c[0] == "wait-leaf.sh"] == [("verdict-test-change",)]
    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-test-change")


def test_6565_a_stop_at_the_test_change_verdict_launch_of_step_close_names_6(close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, _, fake = close(fake=Refused({("stop-requested.sh", None): (0, "now\n")}), ledger=ledger)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 6 stop-requested.sh exit 0 now")
    assert "detach-leaf.sh" not in fake.names()


def test_verdict_test_change_is_launched_with_the_steps_veri_issue_and_veri_step_6483(close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (3, "")}), ledger=ledger)

    env = fake.call("detach-leaf.sh")[3]
    assert (env["VERI_ISSUE"], env["VERI_STEP"]) == ("12", STEP)


def test_the_verdict_test_change_leafs_stderr_goes_to_the_verify_test_change_err_file_6483(close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Refused(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Refused({("wait-leaf.sh", None): (3, "")}), ledger=ledger)

    assert fake.call("detach-leaf.sh")[4]["err"] == ".tdd/verify-test-change.err"


def test_a_rerecord_refactored_exit_2_printing_skipped_lines_launches_no_verdict_test_change_and_stops_with_2_6483(
        close, tmp_path):
    earlier = "zero works ⟦criterion 9⟧"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (close.wt / ".tdd" / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (close.wt / ".tdd" / "issue-12-spec.md").write_text(BODY)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")

    class Unanswered(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "tests-frozen.sh" and args[:1] == ("rerecord-refactored",):
                return 2, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            return answer

    code, out, err, fake = close(fake=Unanswered(), ledger=ledger)

    assert [c[1] for c in fake.calls if c[0] == "detach-leaf.sh"] == []
    assert code == 2, out
    assert out.splitlines()[-1].startswith("stopped at 6 tests-frozen.sh rerecord-refactored")
    assert out.splitlines()[-1].endswith(" exit 2")
    assert "clear-refactor-pending.sh" not in fake.names() and ("git", ("commit",)) not in _named(fake)
