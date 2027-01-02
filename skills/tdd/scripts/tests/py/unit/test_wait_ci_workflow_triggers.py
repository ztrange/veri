"""In-process cases for veri/wait_ci.py: a pull request with no checks, decided by the head tree's workflow triggers."""
import importlib
import json

import pytest
from wait_ci_support import FULL_SHA, PR, PULL, make_fake_processes, served, sha_bodies


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


NOT_FOUND = (1, '{"message":"Not Found"}\n', "gh: Not Found (HTTP 404)\n")


def test_main_keeps_its_wait_with_3_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_only_a_pull_request_target_workflow_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: pull_request_target\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out) == (3, "")


def test_main_exits_0_warning_no_check_will_come_when_ci_on_pr_is_unset_and_a_push_only_workflow_mentions_pull_request_in_a_step_and_a_comment_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    answers = {}
    for name, on in (("inline", "on: push\n"), ("map", "on:\n  push:\n    branches: [main]\n")):
        work = tmp_path / ("work-" + name)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        workflow = ("name: CI\n# runs on push, not on pull_request\n%sjobs:\n  t:\n    steps:\n"
                    "      - run: echo pull_request\n" % on)

        def workflows(line, workflow=workflow):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(workflow.encode()).decode()})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[name] = (code, out, "no check will come" in err)

    assert answers == {"inline": (0, "", True), "map": (0, "", True)}


def test_main_keeps_its_wait_with_3_on_a_no_checks_pr_whose_only_workflow_holds_pull_request_in_a_form_not_read_as_a_mapping_in_full_issue_4570(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    forms = {
        "double-quoted-on": ("base64", "\"on\":\n  pull_request:\n"),
        "single-quoted-on": ("base64", "'on':\n  pull_request:\n"),
        "json": ("base64", "{\"on\": {\"pull_request\": {}}, \"jobs\": {}}\n"),
        "flow-root": ("base64", "{on: pull_request, jobs: {}}\n"),
        "flow-root-list": ("base64", "{on: [pull_request], jobs: {}}\n"),
        "over-1-mb": ("none", ""),
    }
    answers = {}
    for name, (encoding, workflow) in forms.items():
        work = tmp_path / ("work-" + name)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        content = base64.b64encode(workflow.encode()).decode() if encoding == "base64" else workflow

        def workflows(line, encoding=encoding, content=content):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": encoding, "content": content})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, _ = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[name] = (code, out)

    assert answers == {name: (3, "") for name in forms}


def test_main_exits_0_warning_no_check_will_come_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_no_workflows_directory_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})

    def workflows(line):
        return NOT_FOUND if ".github/workflows" in line else None

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "no check will come" in err) == (0, "", True)


def test_main_counts_a_trigger_list_holding_pull_request_as_triggering_and_a_push_only_list_as_not_when_ci_on_pr_is_unset_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    answers = {}
    for trigger in ("[push, pull_request]", "[push]"):
        work = tmp_path / ("work-" + trigger.strip("[]").replace(", ", "-"))
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        workflow = "name: CI\non: %s\njobs: {}\n" % trigger

        def workflows(line, workflow=workflow):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(workflow.encode()).decode()})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[trigger] = (code, out, "no check will come" in err)

    assert answers == {"[push, pull_request]": (3, "", False), "[push]": (0, "", True)}


def test_main_counts_an_on_map_holding_a_pull_request_key_as_triggering_and_the_same_map_without_it_as_not_when_ci_on_pr_is_unset_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    answers = {}
    for name, on in (("with", "on:\n  push:\n    branches: [main]\n  pull_request:\n    branches: [main]\n"),
                     ("without", "on:\n  push:\n    branches: [main]\n")):
        work = tmp_path / ("work-" + name)
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                                   "head": {"sha": FULL_SHA}})
        workflow = "name: CI\n%sjobs: {}\n" % on

        def workflows(line, workflow=workflow):
            if ".github/workflows" not in line:
                return None
            if line.split("?")[0].endswith("ci.yml"):
                return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(workflow.encode()).decode()})
            return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

        served(fake_processes, bodies, workflows)
        code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        answers[name] = (code, out, "no check will come" in err)

    assert answers == {"with": (3, "", False), "without": (0, "", True)}


def test_main_exits_0_warning_no_check_will_come_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_only_workflow_call_and_schedule_workflows_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    files = {"call.yml": "name: Call\non:\n  workflow_call:\njobs: {}\n",
             "nightly.yml": "name: Nightly\non:\n  schedule:\n    - cron: '0 0 * * *'\njobs: {}\n"}

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        path = line.split("?")[0]
        for name, text in files.items():
            if path.endswith(name):
                return json.dumps({"name": name, "type": "file", "encoding": "base64",
                                   "content": base64.b64encode(text.encode()).decode()})
        return json.dumps([{"name": n, "type": "file", "path": ".github/workflows/" + n} for n in files])

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "no check will come" in err) == (0, "", True)


def test_main_keeps_its_wait_with_3_on_a_mergeable_pr_with_no_checks_when_ci_on_pr_is_1_and_the_head_tree_has_no_pull_request_workflow_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: push\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_ON_PR": "1"}, cwd=work)

    assert (code, out, "no check will come" in err) == (3, "", False)


def test_main_still_exits_2_naming_the_conflict_on_a_conflicting_pr_with_no_checks_when_ci_on_pr_is_unset_and_the_head_tree_has_no_pull_request_workflow_issue_2885(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": False,
                               "head": {"sha": FULL_SHA}})
    workflow = "name: CI\non: push\njobs: {}\n"

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        if line.split("?")[0].endswith("ci.yml"):
            return json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                               "content": base64.b64encode(workflow.encode()).decode()})
        return json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}])

    served(fake_processes, bodies, workflows)

    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, err) == (2, "", conflict)


def test_main_exits_0_on_a_no_checks_pr_whose_push_only_workflow_sits_beside_a_gitkeep_and_a_readme_issue_4570(
        tmp_path, wait_ci, fake_processes, run_cli):
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True,
                               "head": {"sha": FULL_SHA}})
    contents = {"ci.yml": "on: push\n", ".gitkeep": "", "README.md": "# workflows\n"}

    def workflows(line):
        if ".github/workflows" not in line:
            return None
        name = line.split("?")[0].rsplit("/", 1)[-1]
        if name in contents:
            return json.dumps({"name": name, "type": "file", "encoding": "base64",
                               "content": base64.b64encode(contents[name].encode()).decode()})
        return json.dumps([{"name": n, "type": "file", "path": ".github/workflows/" + n} for n in contents])

    served(fake_processes, bodies, workflows)
    code, out, err = run_cli(wait_ci, [PR, "60", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, out, "no check will come" in err) == (0, "", True)
