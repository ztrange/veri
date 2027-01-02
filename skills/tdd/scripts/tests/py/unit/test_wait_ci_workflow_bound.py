"""In-process cases for veri/ci_wait_bound.py and wait_ci.py: the pull_request workflow whose runs bound the wait."""
import importlib
import re

import pytest
from wait_ci_support import FULL_SHA, PR, check_run, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


@pytest.fixture
def ci_wait_bound():
    return importlib.import_module("veri.ci_wait_bound")


def test_ci_bound_in_a_tree_with_no_pull_request_workflow_lists_no_runs_and_bounds_the_wait_at_the_cap_issue_5289(
        monkeypatch, capsys, tmp_path, ci_wait_bound, fake_processes):
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "release.yml").write_text("name: Release\non: [push]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    bound = ci_wait_bound.ci_bound("o/r")

    assert ([c for c in calls if c.startswith("gh run list")], bound, "bounding the wait at 540 s" in capsys.readouterr().err) \
        == ([], "540", True)


def test_ci_bound_lists_the_runs_of_the_workflow_triggered_on_pull_request_not_one_named_ci_issue_5289(
        monkeypatch, tmp_path, ci_wait_bound, fake_processes):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    (workflows / "release.yml").write_text("name: Release\non: [push]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    ci_wait_bound.ci_bound("o/r")

    listed = [c.split(" ")[c.split(" ").index("--workflow") + 1] for c in calls if c.startswith("gh run list")]
    assert set(listed) == {"Checks"}


def test_main_with_the_total_omitted_exits_2_when_gh_run_list_cannot_find_the_workflow_issue_5289(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")

    def run_list(line):
        if line.startswith("gh run list "):
            return 1, "", "could not find any workflows named Checks\n"

    served(fake_processes, bodies, run_list)
    code, _, _ = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert code == 2


def listed_workflows(calls):
    return [re.search(r"--workflow (.+?) --(?:status|event)", c).group(1) for c in calls if c.startswith("gh run list")]


@pytest.mark.parametrize("declared, listed", [
    ('name: "My CI"', "My CI"),
    ("name: 'My CI'", "My CI"),
    ("name: My CI", "My CI"),
    ("", "checks.yml"),
])
def test_ci_bound_names_the_pull_request_workflow_without_quotes_or_by_its_file_when_it_has_no_name_issue_5289(
        monkeypatch, tmp_path, ci_wait_bound, fake_processes, declared, listed):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("%s\non: [pull_request]\njobs: {}\n" % declared)
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    ci_wait_bound.ci_bound("o/r")

    assert set(listed_workflows(calls)) == {listed}


def test_ci_bound_ignores_a_file_that_is_not_a_workflow_issue_5289(monkeypatch, tmp_path, ci_wait_bound, fake_processes):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "a-notes.txt").write_text("name: Notes\non: [pull_request]\n")
    (workflows / "checks.yml").write_text("name: Checks\non: [pull_request]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)
    calls = fake_processes.answers({}, default=lambda line, **kwargs: (0, "[]", "" if kwargs.get("stderr") else None)).calls

    ci_wait_bound.ci_bound("o/r")

    assert set(listed_workflows(calls)) == {"Checks"}


def test_main_with_the_total_omitted_exits_2_naming_both_when_two_workflows_trigger_on_pull_request_issue_5289(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "lint.yml").write_text("name: Lint\non: [pull_request]\njobs: {}\n")
    (work / ".github" / "workflows" / "test.yml").write_text("name: Test\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    lines = []
    served(fake_processes, bodies, lambda line: lines.append(line))

    code, _, err = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, "lint.yml" in err and "test.yml" in err, [c for c in lines if c.startswith("gh run list")]) \
        == (2, True, [])


def test_main_with_the_total_omitted_starts_its_stderr_with_the_workflow_lookup_refusal_when_it_cannot_find_the_workflow_issue_5351(
        tmp_path, wait_ci, fake_processes, run_cli):
    from veri import ci_on_pr
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "lint.yml").write_text("name: Lint\non: [pull_request]\njobs: {}\n")
    (work / ".github" / "workflows" / "test.yml").write_text("name: Test\non: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")
    served(fake_processes, bodies, lambda line: None)

    code, _, err = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, err.startswith("wait-ci.sh: " + ci_on_pr.WORKFLOW_LOOKUP_REFUSAL)) == (2, True), err


def test_main_with_the_total_omitted_exits_2_when_a_workflow_on_pull_request_has_no_name_and_gh_cannot_find_it_issue_5289(
        tmp_path, wait_ci, fake_processes, run_cli):
    from veri import ci_on_pr
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".github" / "workflows").mkdir(parents=True)
    (work / ".github" / "workflows" / "checks.yml").write_text("on: [pull_request]\njobs: {}\n")
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "success")]], [], "success")

    lines = []

    def run_list(line):
        lines.append(line)
        if line.startswith("gh run list "):
            return 1, "", "could not find any workflows named checks.yml\n"

    served(fake_processes, bodies, run_list)
    code, _, err = run_cli(wait_ci, [PR, "60"], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, err.startswith("wait-ci.sh: " + ci_on_pr.WORKFLOW_LOOKUP_REFUSAL), listed_workflows(lines)) \
        == (2, True, ["checks.yml"])


def test_pull_request_workflow_name_finds_the_one_real_pull_request_workflow_when_another_mentions_it_only_in_an_on_block_comment_issue_5351(
        tmp_path, monkeypatch, ci_wait_bound):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "a.yml").write_text("name: A\non:\n  pull_request:\njobs: {}\n")
    (workflows / "b.yml").write_text(
        "name: B\non:\n  # A pull_request run presents a subject\n  workflow_run:\n    workflows: [A]\njobs: {}\n")
    monkeypatch.chdir(tmp_path)

    assert ci_wait_bound.pull_request_workflow_name() == "A"
