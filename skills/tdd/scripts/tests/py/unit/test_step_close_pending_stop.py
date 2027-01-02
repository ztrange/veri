"""In-process cases for veri/step_close.py: a pending stop asked for after the step is mirrored (#6287)."""
import os

import pytest
from step_close_support import STEP, Fake, _queued, make_close


@pytest.fixture
def close(monkeypatch, run_cli, tmp_path):
    return make_close(monkeypatch, run_cli, tmp_path)


@pytest.mark.parametrize("stop, outage, exit_code, line", [
    ((0, "at-ledger\n"), False, 1, "stopped at 6 stop-requested.sh exit 0 at-ledger"),
    ((0, "now\n"), False, 1, "stopped at 6 stop-requested.sh exit 0 now"),
    ((2, ""), False, 2, "stopped at 6 stop-requested.sh exit 2"),
    ((0, "at-ledger\n"), True, 1, "stopped at 6 stop-requested.sh exit 0 at-ledger"),
], ids=["at-ledger", "now", "unreadable", "at-ledger-github-down"])
def test_6287_a_pending_stop_is_asked_for_only_after_the_step_is_mirrored_and_marked_step_done(
        close, tmp_path, stop, outage, exit_code, line):
    if outage:
        (tmp_path / ".tdd" / "github-outage").write_text("")

    code, out, err, fake = close(answers={("stop-requested.sh", None): stop})

    assert (code, out.splitlines()[-1]) == (exit_code, line)
    made = [(c[0], c[1]) for c in fake.calls]
    tail = made[made.index(("push-branch.sh", ())) + 1:]
    assert tail[0][1][:1] == ("stage-end",)
    tick_calls = [] if outage else [("gh", ("api", "repos/{owner}/{repo}/issues/12", "-q", ".body")),
                                    ("ledger-steps.sh", ("criterion", "1")),
                                    ("tick-issue-criterion.sh", ("12", "one thing works"))]
    assert tail[1:] == [("comment.sh", ("12", "step-done")), ("criterion-finished.sh", ("1",)), *tick_calls,
                        ("ledger-steps.sh", ("last-done",)), ("event.sh", ("step-done",)), ("stop-requested.sh", ())]
    if outage:
        assert _queued(tmp_path) == [("tick", "12", 1)]


def test_6287_run_again_after_a_stop_it_took_once_mirrored_it_writes_no_second_step_done(close):
    ledger = close.wt / ".tdd" / "issue-12.md"

    class Clearing(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "clear-refactor-pending.sh":
                ledger.write_text(ledger.read_text().replace(" ⟂ refactor pending", ""))
            return super().__call__(name, *args, **kw)

    fake = Clearing({("stop-requested.sh", None): (0, "at-ledger\n")})
    first = close(fake=fake)
    close(fake=fake)

    assert first[0] == 1
    assert [c[3]["VERI_STEP"] for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("step-done",)] == [STEP]
