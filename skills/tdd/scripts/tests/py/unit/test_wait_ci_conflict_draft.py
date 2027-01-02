"""In-process cases for veri/wait_ci.py: a conflicting pull request and a draft one."""
import importlib
import json

import pytest
from wait_ci_support import (
    COMMITS,
    FULL_SHA,
    OPEN_PULL,
    PR,
    PULL,
    check_run,
    kept,
    make_fake_processes,
    served,
    sha_bodies,
)


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_names_a_conflicting_pr_at_its_first_read_only_while_its_head_has_no_check_and_otherwise_decides_by_its_checks_issue_688(
        tmp_path, wait_ci, fake_processes, run_cli):
    def run(status, conclusion=None):
        return check_run("gates", FULL_SHA, status, conclusion)
    other = "0123456789abcdef" * 2 + "01234567"
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    past = f"wait-ci.sh: checks of {PR} still pending past the deadline recorded for {FULL_SHA}\n"

    def waited(name, mergeable, runs, *argvs):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        bodies = sha_bodies([runs] if runs else [], [], "pending")
        bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": mergeable,
                                   "head": {"sha": FULL_SHA}})
        reads = []
        served(fake_processes, bodies, lambda line: reads.append(line) if line == PULL else None)
        answers = []
        for argv in argvs:
            code, out, err = run_cli(wait_ci, [PR, *argv], env={"VERI_POLL": "0"}, cwd=work)
            answers.append((code, out, err))
        return answers, len(reads)

    observed = {
        "conflicting, no check": waited("conflict", False, [], ["540", "600", FULL_SHA]),
        "conflicting, no check, another head given": waited("conflict-stale", False, [], ["540", "600", other]),
        "unknown, no check": waited("unknown", None, [], ["540", "600", FULL_SHA]),
        "conflicting, green": waited("conflict-green", False, [run("completed", "success")],
                                     ["540", "600", FULL_SHA])[0],
        "conflicting, red": waited("conflict-red", False,
                                   [run("completed", "success"), run("completed", "failure")],
                                   ["540", "600", FULL_SHA])[0],
        "conflicting, pending": waited("conflict-pending", False, [run("in_progress")], ["540", "600", FULL_SHA])[0],
        "conflicting, pending across the deadline": waited("conflict-across", False, [run("in_progress")],
                                                           ["120", "120", FULL_SHA], ["120", "120", FULL_SHA])[0],
    }

    assert observed == {
        "conflicting, no check": ([(2, "", conflict)], 1),
        "conflicting, no check, another head given": ([(2, "", conflict)], 1),
        "unknown, no check": ([(3, "", "")], 10),
        "conflicting, green": [(0, "", "")],
        "conflicting, red": [(1, "gates\n", "")],
        "conflicting, pending": [(3, "", "")],
        "conflicting, pending across the deadline": [(3, "", ""), (2, "", past)],
    }


def test_main_names_a_conflicting_pr_at_its_first_read_when_its_head_has_only_skipped_check_runs_issue_2141(
        tmp_path, wait_ci, fake_processes, run_cli):
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "skipped")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": False,
                               "head": {"sha": FULL_SHA}})
    reads = []
    served(fake_processes, bodies, lambda line: reads.append(line) if line == PULL else None)

    answer = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (answer, len(reads)) == ((2, "", conflict), 1)


def test_main_ends_its_slice_with_3_when_mergeability_is_unknown_and_its_head_has_only_skipped_check_runs_issue_2141(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    bodies = sha_bodies([[check_run("gates", FULL_SHA, "completed", "skipped")]], [], "pending")
    bodies[PULL] = json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": None,
                               "head": {"sha": FULL_SHA}})
    served(fake_processes, bodies)

    answer = run_cli(wait_ci, [PR, "540", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert answer == (3, "", "")


def test_main_exits_2_naming_draft_and_records_no_deadline_on_a_draft_pr_issue_2147(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)

    def answer(line):
        if line == PULL:
            return json.dumps({"number": 1, "state": "open", "draft": True, "head": {"sha": FULL_SHA}})
        return sha_bodies([[check_run("gates", FULL_SHA, "in_progress")]], [], "pending").get(line)

    served(fake_processes, {}, answer)
    code, _, err = run_cli(wait_ci, [PR, "120", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, "draft" in err, sorted(p.name for p in kept(work / ".tdd"))) == (2, True, [])


def test_main_on_a_non_draft_pr_still_records_its_deadline_and_ends_0_green_1_red_2_past_it_3_pending_issue_2147(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-deadline-{FULL_SHA}"
    base = f"gh api repos/o/r/commits/{FULL_SHA}"
    state = {"runs": []}

    def answer(line):
        if line == PULL:
            return OPEN_PULL
        if line == f"{base}/check-runs?page=1":
            return json.dumps({"total_count": 1, "check_runs": state["runs"]})
        if line == f"{base}/check-runs?page=2":
            return json.dumps({"total_count": 1, "check_runs": []})
        if line == f"{base}/status":
            return json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []})

    served(fake_processes, {}, answer)
    observed = []
    for conclusion in (None, "success", "failure"):
        state["runs"] = [check_run("gates", FULL_SHA, "completed" if conclusion else "in_progress", conclusion)]
        code, _, _ = run_cli(wait_ci, [PR, "120", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, mark.exists()))
    mark.write_text("0\n")
    state["runs"] = [check_run("gates", FULL_SHA, "in_progress")]
    code, _, _ = run_cli(wait_ci, [PR, "120", "600", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    observed.append((code, mark.exists()))

    assert observed == [(3, True), (0, True), (1, True), (2, True)]


def test_main_writes_no_deadline_mark_for_a_draft_pr_whose_reads_fail_and_ends_2_unreadable_issue_3089(
        tmp_path, wait_ci, fake_processes, run_cli):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    reads = []

    def answer(line):
        if line == PULL:
            return json.dumps({"number": 1, "state": "open", "draft": True, "head": {"sha": FULL_SHA}})
        if line == f"{COMMITS}/status":
            reads.append(line)
            return (1, "", "gh: HTTP 503: Service Unavailable\n")

    served(fake_processes, sha_bodies([[]], [], "pending"), answer)
    code, _, _ = run_cli(wait_ci, [PR, "1800", "6000", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(reads), sorted(p.name for p in kept(work / ".tdd"))) == (2, 3, [])
