"""The `stopped at` line and exit code of reroute.sh's verify stage."""
import importlib
import os
from pathlib import Path

import pytest

SCRIPTS = str(Path(__file__).resolve().parents[3])
STEP = "one thing works ⟦criterion 1⟧"
LEDGER = "# Plan for #12\n\n- [ ] %s\n" % STEP
RED_HALF = ("step=%s\ntest_path=tests/test_a.py\ntarget_test=tests/test_a.py::test_one\n"
            "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)
REROUTED = "TEST_PATH: tests/test_b.py\nTARGET_TEST: tests/test_b.py::test_two\nAGAINST_UNMODIFIED: FAILS\n"


@pytest.fixture
def reroute(monkeypatch, run_cli, tmp_path):
    """reroute(failing, code, switched_off=False) runs one reroute of issue 12 up to its verify stage, every inner
    call clean except the one <failing>(script, args) picks, which exits <code>; (exit code, last stdout line)."""
    fused = importlib.import_module("veri.fused")
    module = importlib.import_module("veri.reroute")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    files = {"issue-12-branch-base": "abc1234\n", "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % wt,
             "issue-12.md": LEDGER, "issue-12-spec.md": "# spec\n", "issue-12-red-half": RED_HALF,
             "develop-green.out": "WRONG_TEST: the case asserts the old rule\n",
             "develop-red-contradicted.out": REROUTED}
    for name, text in files.items():
        (wt / ".tdd" / name).write_text(text)

    def go(failing, code, switched_off=False):
        if switched_off:
            (wt / ".tdd" / "issue-12-skip-verify").write_text("red\n")

        def run_script(name, *args, **kw):
            base = os.path.basename(name)
            if failing(base, args):
                return code, "", ""
            if base == "wrong-test-route.sh":
                return 0, "red tests/test_b.py::test_two\n", ""
            if base == "extract-result.sh":
                return 0, kw.get("stdin") or "", ""
            if base == "stop-requested.sh":
                return 3, "", ""
            if base == "step-cost.sh":
                return 0, "1.00\n", ""
            if base == "step-budget.sh":
                return 0, "12\n120\n", ""
            return 0, "", ""

        monkeypatch.setattr(fused, "run_script", run_script)
        got, out, _ = run_cli(module, ["12", ".tdd/develop-green.out"], cwd=str(tmp_path))
        return got, out.splitlines()[-1]

    return go


def waiting_on_verdict_red(base, args):
    return base == "wait-leaf.sh" and args[0] == "verdict-red"


def check_earlier(base, args):
    return base == "tests-frozen.sh" and args[0] == "check-earlier"


def skip_mark(base, args):
    return base == "event.sh" and args[0] == "verify-red-skipped"


def verdict_launch(base, args):
    return base == "detach-leaf.sh" and args[1] == "verdict-red"


@pytest.mark.parametrize("inner, exit_code", [(2, 2), (124, 124)])
def test_a_failing_verdict_red_wait_stops_at_verify_6794(reroute, inner, exit_code):
    assert reroute(waiting_on_verdict_red, inner) == (
        exit_code, "stopped at verify wait-leaf.sh verdict-red exit %d" % inner)


@pytest.mark.parametrize("switched_off", [False, True])
@pytest.mark.parametrize("inner, exit_code", [(1, 1), (2, 2), (3, 1)])
def test_a_failing_check_earlier_stops_at_verify_6794(reroute, switched_off, inner, exit_code):
    assert reroute(check_earlier, inner, switched_off) == (
        exit_code, "stopped at verify tests-frozen.sh check-earlier .tdd/issue-12.md --step %s "
                   "--except tests/test_b.py::test_two exit %d" % (STEP, inner))


@pytest.mark.parametrize("inner, exit_code", [(1, 1), (2, 2)])
def test_a_failing_skip_mark_with_red_switched_off_stops_at_verify_6794(reroute, inner, exit_code):
    assert reroute(skip_mark, inner, switched_off=True) == (
        exit_code, "stopped at verify event.sh verify-red-skipped reason=switched-off exit %d" % inner)


@pytest.mark.parametrize("inner, exit_code", [(1, 1), (2, 2)])
def test_a_failing_verdict_red_launch_stops_at_verify_6794(reroute, inner, exit_code):
    assert reroute(verdict_launch, inner) == (
        exit_code,
        "stopped at verify detach-leaf.sh {s}/supervise.sh verdict-red {s}/run-verdict.sh --step {step} "
        "--fast-cmd make unit --branch-base abc1234 red .tdd/issue-12-spec.md tests/test_b.py "
        "tests/test_b.py::test_two > .tdd/verify-red.reason 2> .tdd/verify-red.err exit {code}".format(
            s=SCRIPTS, step=STEP, code=inner))
