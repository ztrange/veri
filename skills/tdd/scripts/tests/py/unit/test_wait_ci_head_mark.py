"""In-process cases for veri/wait_ci.py: the head mark of a sha the pull request never reports, and --fresh-window."""
import importlib
import json

import pytest
from wait_ci_support import FULL_SHA, PR, PULL, SHA, check_run, kept, make_fake_processes


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def head_world(fake_processes, clock, reported):
    """A PR whose pull read reports head <reported["sha"]>, its checks pending, the clock at <clock["now"]>."""
    def answer(line, **_):
        if line == "date +%s":
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        sha = reported["sha"]
        if line == PULL:
            return 0, json.dumps({"number": 1, "state": "open", "draft": False, "mergeable": True, "head": {"sha": sha}}), ""
        base = f"gh api repos/o/r/commits/{sha}"
        if line == f"{base}/status":
            return 0, json.dumps({"state": "pending", "sha": sha, "total_count": 0, "statuses": []}), ""
        if line == f"{base}/check-runs?page=1":
            return 0, json.dumps({"total_count": 1, "check_runs": [check_run("gates", sha, "in_progress")]}), ""
        if line.startswith(f"{base}/check-runs?page="):
            return 0, json.dumps({"total_count": 1, "check_runs": []}), ""
        return 1, "", f"unexpected: {line}\n"

    return fake_processes(answer)


def test_main_given_a_head_sha_the_pr_never_reports_writes_a_head_mark_and_exits_2_naming_both_shas_600_seconds_later_issue_3978(
        tmp_path, wait_ci, fake_processes, run_cli):
    other = "fedcba9876543210fedcba9876543210fedcba98"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    clock = {"now": 1000}
    head_world(fake_processes, clock, {"sha": other})

    first = run_cli(wait_ci, [PR, "0", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    mark = (work / ".tdd" / f"ci-head-{FULL_SHA}").read_text()
    clock["now"] = 1600
    later = run_cli(wait_ci, [PR, "540", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (first[0], mark, later[0], FULL_SHA in later[2] and other in later[2]) == (3, "1000\n", 2, True)


def test_main_removes_the_head_mark_on_a_read_of_the_expected_head_and_a_later_mismatch_starts_a_new_one_issue_3978(
        tmp_path, wait_ci, fake_processes, run_cli):
    other = "fedcba9876543210fedcba9876543210fedcba98"
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    mark = work / ".tdd" / f"ci-head-{FULL_SHA}"
    clock = {"now": 1000}
    reported = {"sha": other}
    head_world(fake_processes, clock, reported)
    argv = [PR, "0", "3600", FULL_SHA]

    observed = []
    for at, sha in ((1000, other), (1300, FULL_SHA), (1500, other), (2000, other)):
        clock["now"], reported["sha"] = at, sha
        code, _, _ = run_cli(wait_ci, argv, env={"VERI_POLL": "0"}, cwd=work)
        observed.append((code, mark.read_text() if mark.exists() else None))

    assert observed == [(3, "1000\n"), (3, None), (3, "1500\n"), (3, "1500\n")]


@pytest.mark.parametrize("value", ["-5", "5x", "soon"])
def test_main_exits_2_naming_ci_head_wait_before_any_read_when_it_is_not_a_non_negative_whole_number_issue_3978(
        tmp_path, wait_ci, fake_processes, run_cli, value):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    calls = head_world(fake_processes, {"now": 1000}, {"sha": "fedcba9876543210fedcba9876543210fedcba98"})

    code, out, err = run_cli(wait_ci, [PR, "0", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_HEAD_WAIT": value}, cwd=work)

    assert (code, out, "VERI_CI_HEAD_WAIT" in err, [c for c in calls if c.startswith("gh ")]) == (2, "", True, [])


@pytest.mark.parametrize("value", ["-5", "5x", "soon"])
def test_main_exits_2_naming_ci_ceiling_and_its_value_when_it_is_not_a_non_negative_whole_number_issue_5290(
        tmp_path, wait_ci, fake_processes, run_cli, value):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    calls = head_world(fake_processes, {"now": 1000}, {"sha": "fedcba9876543210fedcba9876543210fedcba98"})

    code, out, err = run_cli(wait_ci, [PR, "0", "120", FULL_SHA],
                             env={"VERI_POLL": "0", "VERI_CI_CEILING": value}, cwd=work)

    assert (code, out, "VERI_CI_CEILING" in err and value in err and "Traceback" not in err,
            [c for c in calls if c.startswith("gh ")]) == (2, "", True, [])


def test_main_fresh_window_removes_one_shas_marks_reads_no_checks_and_exits_0(wait_ci, fake_processes, run_cli, tmp_path):
    other = "f" * 40
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    for kind in ("deadline", "queued", "none"):
        (tdd / f"ci-{kind}-{SHA}").write_text("1000\n")
        (tdd / f"ci-{kind}-{other}").write_text("1000\n")
    calls = fake_processes(lambda line, **_: (1, "", f"unexpected: {line}\n"))

    code, out, _ = run_cli(wait_ci, ["--fresh-window", SHA], cwd=tmp_path)

    assert (code, out, calls, sorted(p.name for p in kept(tdd))) == (
        0, "", [], sorted(f"ci-{k}-{other}" for k in ("deadline", "queued", "none")))


def test_main_fresh_window_removes_the_head_mark_of_its_sha_and_no_other_issue_3978(wait_ci, fake_processes, run_cli, tmp_path):
    other = "f" * 40
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    for sha in (SHA, other):
        (tdd / f"ci-head-{sha}").write_text("1000\n")
    fake_processes(lambda line, **_: (1, "", f"unexpected: {line}\n"))

    code, _, _ = run_cli(wait_ci, ["--fresh-window", SHA], cwd=tmp_path)

    assert (code, sorted(p.name for p in kept(tdd))) == (0, [f"ci-head-{other}"])


def test_main_fresh_window_with_some_marks_absent_exits_0_and_a_wrong_argument_count_removes_nothing(wait_ci, fake_processes, run_cli, tmp_path):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    fake_processes(lambda line, **_: (1, "", f"unexpected: {line}\n"))
    (tdd / f"ci-queued-{SHA}").write_text("1000\n")

    partial = run_cli(wait_ci, ["--fresh-window", SHA], cwd=tmp_path)
    left_after_partial = sorted(p.name for p in kept(tdd))
    for kind in ("deadline", "queued", "none"):
        (tdd / f"ci-{kind}-{SHA}").write_text("1000\n")
    extra = run_cli(wait_ci, ["--fresh-window", SHA, "extra"], cwd=tmp_path)

    assert (partial[0], "Traceback" in partial[2], left_after_partial, extra[0],
            sorted(p.name for p in kept(tdd))) == (
        0, False, [], 2, sorted(f"ci-{k}-{SHA}" for k in ("deadline", "queued", "none")))
