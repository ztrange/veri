"""preflight_baseline's CI check."""
import importlib

import pytest


@pytest.fixture
def preflight_baseline():
    return importlib.import_module("veri.preflight_baseline")


def test_ci_green_lists_the_push_runs_of_the_workflow_triggered_on_push_not_one_named_ci_issue_5289(
        tmp_path, preflight_baseline, fake_processes):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    (workflows / "release.yml").write_text("name: Release\non: [push]\njobs: {}\n")
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "")).calls

    preflight_baseline.ci_green(str(tmp_path))

    listed = [c.split(" ")[c.split(" ").index("--workflow") + 1:][:3] for c in calls if c.startswith("gh run list")]
    assert listed == [["Release", "--event", "push"]]


def test_ci_green_with_no_workflow_triggered_on_push_answers_false_and_lists_no_runs_issue_5289(
        tmp_path, preflight_baseline, fake_processes):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "")).calls

    green = preflight_baseline.ci_green(str(tmp_path))

    assert (green, [c for c in calls if c.startswith("gh run list")]) == (False, [])
