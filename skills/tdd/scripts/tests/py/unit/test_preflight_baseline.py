"""preflight_baseline's CI check."""
import importlib
import re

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


def listed_after_ci_green(tmp_path, preflight_baseline, fake_processes, files):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    for name, text in files.items():
        (workflows / name).write_text(text)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "")).calls
    preflight_baseline.ci_green(str(tmp_path))
    return [re.search(r"--workflow (.+?) --event", c).group(1) for c in calls if c.startswith("gh run list")]


def test_ci_green_with_two_workflows_triggered_on_push_lists_no_runs_so_the_baseline_runs_issue_5289(
        tmp_path, preflight_baseline, fake_processes):
    listed = listed_after_ci_green(tmp_path, preflight_baseline, fake_processes, {
        "lint.yml": "name: Lint\non: [push]\njobs: {}\n", "test.yml": "name: Test\non: [push]\njobs: {}\n"})

    assert listed == []


@pytest.mark.parametrize("declared, expected", [
    ('name: "My CI"\n', "My CI"), ("name: 'My CI'\n", "My CI"), ("", "release.yml")])
def test_ci_green_names_the_push_workflow_without_quotes_or_by_its_file_when_it_has_no_name_issue_5289(
        tmp_path, preflight_baseline, fake_processes, declared, expected):
    listed = listed_after_ci_green(tmp_path, preflight_baseline, fake_processes, {
        "release.yml": declared + "on: [push]\njobs: {}\n"})

    assert listed == [expected]


def test_ci_green_ignores_a_file_that_is_not_a_workflow_issue_5289(tmp_path, preflight_baseline, fake_processes):
    listed = listed_after_ci_green(tmp_path, preflight_baseline, fake_processes, {
        "a-notes.txt": "name: Notes\non: [push]\n", "release.yml": "name: Release\non: [push]\njobs: {}\n"})

    assert listed == ["Release"]


def test_ci_green_finds_a_push_workflow_whose_on_block_also_has_lines_without_push_issue_5289(
        tmp_path, preflight_baseline, fake_processes):
    listed = listed_after_ci_green(tmp_path, preflight_baseline, fake_processes, {
        "release.yml": "name: Release\non:\n  push:\n    branches: [main]\n  pull_request:\njobs: {}\n"})

    assert listed == ["Release"]


def test_push_workflow_name_is_none_for_a_lone_pull_request_workflow_with_a_trailing_push_comment_issue_5362(
        tmp_path, preflight_baseline):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("name: Checks\non:\n  pull_request: # also push later\njobs:\n  a: {}\n")

    assert preflight_baseline.push_workflow_name(str(tmp_path)) is None


def test_push_workflow_name_still_names_a_lone_workflow_whose_on_is_push_with_a_trailing_comment_issue_5362(
        tmp_path, preflight_baseline):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("name: Checks\non:\n  push: # main only\njobs:\n  a: {}\n")

    assert preflight_baseline.push_workflow_name(str(tmp_path)) == "Checks"


def test_push_workflow_name_ignores_a_trailing_comment_on_the_on_line_itself_issue_5362(tmp_path, preflight_baseline):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non: [push] # pull_request later\njobs:\n  a: {}\n")
    (workflows / "checks.yml").write_text("name: Checks\non: pull_request # push later\njobs:\n  a: {}\n")

    assert preflight_baseline.push_workflow_name(str(tmp_path)) == "CI"
