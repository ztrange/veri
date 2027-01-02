"""In-process cases for veri/wait_ci.py: a pull request with no checks under VERI_CI_ON_PR."""
import importlib
import json

import pytest
from wait_ci_support import FULL_SHA, PR, PULL, check_run, kept, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_exits_0_on_the_first_poll_of_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_0_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    reads = []
    served(fake_processes, bodies, lambda line: reads.append(line) if line == PULL else None)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out, len(reads), err.count("\n"), "no checks" in err, "VERI_CI_ON_PR=0" in err,
            sorted(p.name for p in kept(work / ".tdd"))) == (0, "", 1, 1, True, True, [])


def test_main_exits_0_for_a_no_checks_pr_when_the_claude_md_line_says_ci_on_pr_0_and_the_variable_is_unset_and_a_workflow_triggers_on_pull_request(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / "CLAUDE.md").write_text("veri: ci on pr: 0\n")
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out) == (0, "")


def test_main_exits_2_with_one_stderr_line_naming_a_claude_md_ci_on_pr_line_that_is_neither_0_nor_1(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: maybe\n")
    served(fake_processes, sha_bodies([], [], "pending"))

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "veri: ci on pr:" in err and "maybe" in err, len(err.splitlines())) == (2, "", True, 1)


@pytest.mark.parametrize("ci_on_pr", [None, "1"])
def test_main_still_ends_its_slice_with_3_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_or_1_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli, ci_on_pr):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)
    env = {"VERI_POLL": "0"}
    if ci_on_pr:
        env["VERI_CI_ON_PR"] = ci_on_pr

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env=env, cwd=work)

    assert (code, out) == (3, "")


def test_main_still_ends_1_naming_the_failed_check_run_when_ci_on_pr_is_0_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("build", FULL_SHA, "completed", "failure")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                           env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out) == (1, "build\n")


def test_main_still_ends_its_slice_with_3_on_a_pending_check_run_when_ci_on_pr_is_0_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("build", FULL_SHA, "in_progress")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                           env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out) == (3, "")


def test_main_still_reads_a_mismatched_head_as_pending_with_3_when_ci_on_pr_is_0_and_no_checks_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", "0123456789abcdef0123456789abcdef01234567"],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "0"}, cwd=work)

    assert (code, out, "says none will come" in err) == (3, "", False)


def test_main_refuses_a_ci_on_pr_other_than_0_1_or_empty_with_2_naming_the_value_issue_2502(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "maybe"}, cwd=work)

    assert (code, out, "maybe" in err) == (2, "", True)
