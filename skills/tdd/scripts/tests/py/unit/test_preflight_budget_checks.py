"""In-process cases for veri/preflight.py: steps 4 to 7 and the checks that stop at step 5."""
import importlib
import os

import pytest
from preflight_cases_support import default_branch_is_main  # noqa: F401

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401

# The call preflight's step 5 makes last before the budget checks that follow it.
_REFACTOR_BUDGET_ISSUE = ("refactor-budget.sh", ("--issue", "0"))


def test_3771_k_after_the_full_tier_steps_4_to_7_run_in_order_with_the_tier_seconds_and_exit_0(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    waits = []
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            waits.append(args)
            now[0] += 7.2 if len(waits) == 1 else 101.5
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if base == "refactor-budget.sh":
            return 3, "", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    names = [c[0] for c in calls]
    tail = calls[names.index("full-tier-time.sh") + 1:]
    # The green record (#4337) written once the baseline passed is pinned by its own cases.
    tail = [c for c in tail if c[1][:2] != ("rev-parse", "HEAD^{tree}") and c[1][:1] != ("--record-green",)]
    assert tail == [
        ("gh", ("api", "repos/{owner}/{repo}", "-q", ".default_branch")),
        ("refactor-budget.sh", ("0",)),
        _REFACTOR_BUDGET_ISSUE,
        ("step-budget.sh", ()),
        ("adjudicate.sh", ("--check-budget",)),
        ("leaf-model.sh", ("develop-red",)),
        ("leaf-model.sh", ("revise-green",)),
        ("leaf-model.sh", ("verify-green",)),
        ("leaf-timeout.sh", ("8", "--full", "102")),
    ]
    assert code == 0


@pytest.mark.parametrize("value", ["x", "-1"])
def test_4760_bad_quality_repairs_stops_at_5_naming_it_exit_2_before_step_budget(monkeypatch, run_cli, tmp_path, value):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setenv("VERI_QUALITY_REPAIRS", value)

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append(base)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            now[0] += 7.2
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    assert (code, out.splitlines()[-1], "step-budget.sh" in calls) == (2, "stopped at 5 VERI_QUALITY_REPAIRS", False)


def test_5345_a_non_numeric_missing_reroute_budget_is_ignored_and_preflight_goes_on_to_step_budget(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setenv("VERI_MISSING_REROUTE_BUDGET", "abc")

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append(base)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            now[0] += 7.2
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    assert (code, "stopped at 5" in out, "step-budget.sh" in calls) == (0, False, True)


def test_3771_r_skip_verify_plan_stops_at_5_after_refactor_budget_issue_0_with_no_step_budget_call(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setenv("VERI_SKIP_VERIFY", "plan")

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            now[0] += 7.2
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    assert calls[-1] == _REFACTOR_BUDGET_ISSUE
    assert code == 2
    assert out.splitlines()[-1] == "stopped at 5 VERI_SKIP_VERIFY"


@pytest.mark.parametrize("effort, stops", [("minimal", True), ("LOW", True), (" low", True), ("high", False),
                                           ("max", False), ("", False), (None, False)])
def test_4013_a_veri_effort_verifier_outside_the_five_levels_stops_at_5_before_the_leaf_model_checks(
        effort, stops, monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    if effort is not None:
        monkeypatch.setenv("VERI_EFFORT_VERIFIER", effort)

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append(base)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            now[0] += 7.2
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    if stops:
        assert (code, out.splitlines()[-1], "leaf-model.sh" in calls) == (2, "stopped at 5 VERI_EFFORT_VERIFIER", False)
    else:
        assert (code, "VERI_EFFORT_VERIFIER" in out, "leaf-model.sh" in calls) == (0, False, True)
