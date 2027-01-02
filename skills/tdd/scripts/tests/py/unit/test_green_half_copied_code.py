"""In-process cases for veri/green_half.py: a replacement step's copied-code check before the verifier (#6325)."""
import importlib
import json

import pytest
from green_half_support import (
    PRE_RUN,
    make_green,
)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


@pytest.mark.parametrize("skipped", [None, "green\n"], ids=["green verified", "green switched off"])
def test_a_replacement_steps_copied_code_exit_1_is_a_reject_with_no_verifier_launched_6325(green, skipped):
    """PRD 063.1: the copied lines are the reason, and the rejected record sends the step to revise.sh."""
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    copied = "src/new.py:3-7\na = 1\nb = 2\nc = 3\nd = 4\ne = 5\n"
    if skipped:
        (green.wt / ".tdd" / "issue-12-skip-verify").write_text(skipped)
    code, out, err, fake = green(step=step, answers={("copied-code.sh", None): (1, copied)})

    assert (code, fake.launched()) == (1, ["develop-green"])
    assert fake.call("copied-code.sh")[1:3] == (("12",), str(green.wt))
    assert fake.names().index("tests-frozen.sh") < fake.names().index("copied-code.sh")
    assert not {*PRE_RUN, "comment.sh", "tick-ledger.sh"} & set(fake.names())
    assert (green.wt / ".tdd" / "verdict-green.exit").read_text().strip() == "1"
    assert copied.strip() in (green.wt / ".tdd" / "verify-green.reason").read_text()
    record = json.loads((green.wt / ".tdd" / "issue-12-green-half-rejected-wait").read_text())
    assert (record["step"], record["at"], record["values"]) == (
        step, "copied-code.sh", {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"})
    assert "copied-code.sh" in importlib.import_module("veri.green_half").CALLS


def test_a_replacement_steps_copied_code_exit_3_goes_on_to_launch_verify_green_6325(green):
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=step, answers={("copied-code.sh", None): (3, ""),
                                                     ("wait-leaf.sh", "verdict-green"): (3, "")})

    assert (code, fake.launched()) == (3, ["develop-green", "verdict-green"])
    assert "copied-code.sh" in fake.names()


def test_a_replacement_steps_copied_code_exit_2_stops_at_2_with_no_verifier_and_no_rejected_record_6325(green):
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    code, out, err, fake = green(step=step, answers={("copied-code.sh", None): (2, "")})

    assert (code, fake.launched()) == (2, ["develop-green"])
    last = out.splitlines()[-1]
    assert last.startswith("stopped at ") and last.endswith(" copied-code.sh 12 exit 2"), last
    assert not (green.wt / ".tdd" / "issue-12-green-half-rejected-wait").exists()
