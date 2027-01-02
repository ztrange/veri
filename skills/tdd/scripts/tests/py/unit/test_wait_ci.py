"""In-process cases for veri/wait_ci.py, the module wait-ci.sh is a shim over."""
import importlib
import json
import os
import re
import sys

import pytest
from wait_ci_support import (
    PAGE_1,
    PAGE_2,
    PR,
    PULL,
    SHA,
    STATUS,
    UNREADABLE,
    USAGE,
    check_run,
    early_read,
    legacy,
    make_fake_processes,
)


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def test_main_refuses_a_missing_or_empty_pr_url_with_its_usage_and_no_process(monkeypatch, capsys, wait_ci, fake_processes):
    calls = fake_processes(lambda line, **_: (0, "", ""))

    observed = []
    for argv in ([], ["", "60"]):
        code = wait_ci.main(argv)
        captured = capsys.readouterr()
        observed.append((code, captured.out, captured.err))

    assert calls == []
    assert observed == [(2, "", USAGE), (2, "", USAGE)]


PULL_THRICE = [PULL, "date +%s", "sleep 10", PULL, "sleep 20", PULL, "date +%s"]


def one_poll(fake_processes, capsys, wait_ci, pull, conclusions, states):
    """main([PR, 60, 120, SHA]) over <pull> (None: gh fails), one check-run page of completed
    runs concluding <conclusions>, and a /status of <states>; (code, stdout, stderr, calls)."""
    runs = [{"status": "completed", "conclusion": c} for c in conclusions]
    bodies = {
        PAGE_1: json.dumps({"total_count": len(runs), "check_runs": runs}),
        PAGE_2: json.dumps({"total_count": len(runs), "check_runs": []}),
        STATUS: json.dumps({"state": "x", "statuses": [{"state": s} for s in states]}),
    }

    clock = []

    def answer(line, **_):
        if early_read(line, calls):
            return 0, "0\n", ""
        if line == "date +%s":
            clock.append(1000 * len(clock))
            return 0, f"{clock[-1]}\n", ""
        if line == PULL:
            return (1, "", "") if pull is None else (0, json.dumps(pull), "")
        if line in bodies:
            return 0, bodies[line], ""
        return 0, "", ""

    calls = fake_processes(answer)
    code = wait_ci.main([PR, "60", "120", SHA])
    captured = capsys.readouterr()
    return code, captured.out, captured.err, [c for c in calls if c != PAGE_2]


def test_main_folds_one_poll_of_completed_runs_to_green_red_or_headless(monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    head = {"mergeable": True, "head": {"sha": SHA}}
    read_all = [PULL, PAGE_1, STATUS]
    cases = [
        (head, ["success", "neutral", "skipped"], [], (0, "", "", read_all)),
        (head, ["success"], ["success"], (0, "", "", read_all)),
        (head, ["success", "failure"], [], (1, "", "", read_all)),
        (head, ["SUCCESS"], [], (1, "", "", read_all)),
        (head, ["success"], ["failure"], (1, "", "", read_all)),
        (head, ["success"], ["success", "error"], (1, "", "", read_all)),
        ({"mergeable": True, "head": {"sha": None}}, ["success"], [], (2, "", UNREADABLE, PULL_THRICE)),
        ({"mergeable": True, "head": {"sha": ""}}, ["success"], [], (2, "", UNREADABLE, PULL_THRICE)),
    ]

    observed = []
    for n, (pull, conclusions, states, _) in enumerate(cases):
        (tmp_path / str(n) / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(tmp_path / str(n))
        recorded = []
        code, out, err, _ = one_poll(lambda answer: recorded.append(fake_processes(answer)) or recorded[-1],  # noqa: B023
                                     capsys, wait_ci, pull, conclusions, states)
        observed.append((code, out, err, *recorded))

    assert observed == [expected for *_, expected in cases]


def test_main_folds_an_absent_or_null_statuses_or_check_runs_key_as_empty(monkeypatch, capsys, wait_ci, fake_processes):
    head = json.dumps({"mergeable": True, "head": {"sha": SHA}})
    run = {"status": "completed", "conclusion": "success"}
    page_3 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=3"
    one_run = json.dumps({"total_count": 1, "check_runs": [run]})
    no_runs = json.dumps({"check_runs": []})
    scenarios = [
        {PAGE_1: one_run, PAGE_2: no_runs, STATUS: json.dumps({"state": "x"})},
        {PAGE_1: one_run, PAGE_2: no_runs, STATUS: json.dumps({"state": "x", "statuses": None})},
        {PAGE_1: json.dumps({"check_runs": [run] * 100}), PAGE_2: json.dumps({"total_count": 101}), page_3: no_runs,
         STATUS: json.dumps({"state": "x", "statuses": [{"state": "success"}]})},
    ]

    observed = []
    for bodies in scenarios:
        bodies = {PULL: head, "date +%s": "0\n", **bodies}
        fake_processes(lambda line, bodies=bodies, **_: (0, bodies.get(line, ""), ""))
        code = wait_ci.main([PR, "60", "120", SHA])
        captured = capsys.readouterr()
        observed.append((code, captured.out, captured.err))

    assert observed == [(0, "", "")] * 3


def test_main_folds_null_unfinished_skipped_absent_conflicting_or_foreign_checks_to_a_verdict(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    other = "def456" * 6 + "def4"
    def done(c):
        return {"status": "completed", "conclusion": c}
    conflict = f"wait-ci.sh: {PR} conflicts with its base branch; no workflow will start until it is rebased\n"
    pending = (3, "", "", True)
    cases = [
        (True, SHA, [done(None)], ["success"], pending),
        (True, SHA, [{"status": "queued", "conclusion": "failure"}, done("success")], [], pending),
        (True, SHA, [done("success")], ["whatever"], (0, "", "", False)),
        (True, SHA, [done("success")], ["pending"], pending),
        (True, SHA, [done("skipped"), done("skipped")], ["success"], pending),
        (True, SHA, [], ["success"], pending),
        (False, SHA, [], [], (2, "", conflict, False)),
        (False, SHA, [done("success")], [], (0, "", "", False)),
        (False, SHA, [], ["success"], pending),
        (None, SHA, [], [], pending),
        (True, SHA, [], [], pending),
        (True, other, [done("success")], ["success"], pending),
    ]

    observed = []
    for i, (mergeable, head, runs, states, _) in enumerate(cases):
        work = tmp_path / str(i)
        (work / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(work)
        bodies = {
            PULL: json.dumps({"mergeable": mergeable, "head": {"sha": head}}),
            f"gh api repos/o/r/commits/{head}/check-runs?page=1": json.dumps({"check_runs": runs}),
            f"gh api repos/o/r/commits/{head}/check-runs?page=2": json.dumps({"check_runs": []}),
            f"gh api repos/o/r/commits/{head}/status": json.dumps({"statuses": [{"state": s} for s in states]}),
            "date +%s": "1000\n",
        }
        def answer(line, bodies=bodies, **_):
            early_read(line, calls)  # noqa: B023 -- calls is bound after this def; answer runs in this iteration
            return 0, bodies.get(line, ""), ""

        calls = fake_processes(answer)
        code = wait_ci.main([PR, "0", "120", SHA])
        captured = capsys.readouterr()
        observed.append((code, captured.out, captured.err, "date +%s" in calls))

    assert observed == [expected for *_, expected in cases]


def test_main_reads_check_run_pages_to_the_empty_one_and_answers_2_when_gh_or_a_body_fails(
        monkeypatch, capsys, wait_ci, tmp_path, fake_processes):
    page_3 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=3"
    head = json.dumps({"mergeable": True, "head": {"sha": SHA}})
    one_run = json.dumps({"check_runs": [{"status": "completed", "conclusion": "success"}]})
    full = json.dumps({"check_runs": [{"status": "completed", "conclusion": "success"}] * 100})
    no_runs = json.dumps({"check_runs": []})
    green = json.dumps({"statuses": [{"state": "success"}]})
    gh_err = "gh: error connecting to api.github.com\n"
    failed = (1, "", gh_err)
    by_sha = f"wait-ci.sh: could not read the checks of {SHA}\n"
    traced = "Traceback (most recent call last):\n"
    def thrice(reads):
        return reads + ["date +%s", "sleep 10"] + reads + ["sleep 20"] + reads + ["date +%s"]
    cases = [
        ({PULL: head, PAGE_1: full, PAGE_2: '{"x": [1], "check_runs":  [  ], "total_count": 1}',
          page_3: failed, STATUS: green},
         (0, "", "", [PULL, PAGE_1, PAGE_2, STATUS])),
        ({PULL: head, PAGE_1: full, PAGE_2: failed, STATUS: green},
         (2, "", gh_err * 3 + by_sha, thrice([PULL, PAGE_1, PAGE_2]))),
        ({PULL: head, PAGE_1: no_runs, STATUS: failed},
         (2, "", gh_err * 3 + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: failed},
         (2, "", gh_err * 3 + UNREADABLE, PULL_THRICE)),
        ({PULL: head, PAGE_1: '{"check_runs": [{"status": ', PAGE_2: no_runs, STATUS: green},
         (2, "", traced + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: head, PAGE_1: one_run, PAGE_2: no_runs, STATUS: '[{"state": "success"}]'},
         (2, "", traced + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: head, PAGE_1: one_run, PAGE_2: no_runs, STATUS: '{"statuses": [{"context": "ci"}]}'},
         (2, "", traced + by_sha, thrice([PULL, PAGE_1, STATUS]))),
        ({PULL: '{"mergeable": true, "head": '},
         (2, "", traced + UNREADABLE, PULL_THRICE)),
        ({PULL: json.dumps({"mergeable": True, "head": {}})},
         (2, "", traced + UNREADABLE, PULL_THRICE)),
    ]

    observed = []
    for n, (bodies, _) in enumerate(cases):
        (tmp_path / str(n) / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(tmp_path / str(n))
        clock = []

        def answer(line, bodies=bodies, clock=clock, **kwargs):
            if early_read(line, calls):  # noqa: B023 -- calls is bound after this def; answer runs in this iteration
                return 0, "0\n", None
            if line == "date +%s":
                clock.append(1000 * len(clock))
                return 0, f"{clock[-1]}\n", None
            reply = "" if line.startswith("sleep ") else bodies.get(line, (1, "", f"unexpected: {line}\n"))
            code, out, err = (0, reply, "") if isinstance(reply, str) else reply
            if kwargs.get("stderr") is None:
                sys.stderr.write(err)
                err = None
            return code, out, err

        calls = fake_processes.answers({}, default=answer).calls
        try:
            code = wait_ci.main([PR, "60", "120", SHA])
        except Exception as e:
            code = f"raised {type(e).__name__}"
        captured = capsys.readouterr()
        err = captured.err
        if err.startswith(traced):
            err = traced + err.splitlines(keepends=True)[-1]
        if bodies.get(PAGE_1) != full:
            calls = [c for c in calls if c != PAGE_2]
        observed.append((code, captured.out, err, calls))

    assert observed == [expected for _, expected in cases]


PAGE = re.compile(r"gh api repos/o/r/commits/(.+)/check-runs\?page=(\d+)")


def world(fake_processes, heads, runs, statuses=(), tick=60):
    """Fakes gh and the clock: the n-th read of the pull answers heads[n] (None: gh fails),
    its check-run page runs[n], /status <statuses>, and each `date +%s` <tick> more seconds;
    answers the {"reads", "clock"} counts."""
    state = {"reads": 0, "clock": 0, "fresh": True}

    def answer(line, **_):
        if line == PULL:
            state["fresh"] = False
        if line == "date +%s" and state["fresh"]:
            return 0, "0\n", ""
        if line == "date +%s":
            state["clock"] += 1
            return 0, f"{(state['clock'] - 1) * tick}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            if heads is None:
                return 1, "", "gh: error connecting to api.github.com\n"
            head = heads[min(state["reads"], len(heads) - 1)]
            state["reads"] += 1
            return 0, json.dumps({"mergeable": True, "head": {"sha": head}}), ""
        found = PAGE.fullmatch(line)
        if found:
            rows = [] if found.group(2) != "1" else runs[min(state["reads"] - 1, len(runs) - 1)]
            return 0, json.dumps({"check_runs": rows}), ""
        if line.endswith("/status"):
            return 0, json.dumps({"statuses": list(statuses)}), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)
    return state


def test_main_keeps_its_bound_across_reads_calls_and_the_head_sha_it_was_given_and_names_a_pr_it_cannot_read(
        tmp_path, wait_ci, fake_processes, run_cli):
    pending, done = {"status": "in_progress", "conclusion": None}, {"status": "completed", "conclusion": "success"}
    old, new, given = "0123456789abcdef" * 2 + "01234567", "76543210fedcba98" * 2 + "76543210", "89abcdef" * 5
    past = "still pending past the deadline recorded for"

    def calls(name, heads, runs, *argvs):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        state = world(fake_processes, heads, runs)
        answers = []
        for argv in argvs:
            state["fresh"] = True
            code, out, err = run_cli(wait_ci, [PR, *argv], env={"VERI_POLL": "0"}, cwd=work)
            answers.append((code, UNREADABLE in err, past in err))
        return answers

    observed = {
        "late": calls("late-1800", [SHA], [[pending], [pending], [done]], ["1800"])
                + calls("late-60", [SHA], [[pending], [pending], [done]], ["60"]),
        "gh fails": calls("gh-fails", None, [[pending]], ["1800"]),
        "headless": calls("headless", [None], [[pending]], ["1800"]),
        "across": calls("across", ["fedcba9876543210" * 2 + "fedcba98"], [[pending]], ["120", "120"], ["120", "120"]),
        "total": calls("total", ["00112233445566778899aabbccddeeff00112233"], [[pending]],
                       ["240", "600"], ["240", "600"]),
        "stale head": calls("stale-head", [old], [[done]], ["60", "60", given]),
        "stale across": calls("stale-across", [old, old, new], [[done]], ["60", "60", given], ["60", "60", given]),
    }

    assert observed == {
        "late": [(0, False, False), (3, False, False)],
        "gh fails": [(2, True, False)],
        "headless": [(2, True, False)],
        "across": [(3, False, False), (2, False, True)],
        "total": [(3, False, False), (3, False, False)],
        "stale head": [(3, False, False)],
        "stale across": [(3, False, False), (3, False, False)],
    }


def test_main_reads_the_rollup_and_legacy_status_contexts_to_pending_green_red_or_unreadable(
        tmp_path, wait_ci, fake_processes, run_cli):
    def run(status, conclusion=None):
        return check_run("gates", SHA, status, conclusion)
    success, in_progress = run("completed", "success"), run("in_progress")

    def waited(name, runs, statuses=()):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        state = world(fake_processes, [SHA], [runs], statuses, tick=900)
        code, _, _ = run_cli(wait_ci, [PR, "1800", "1800"], env={"VERI_POLL": "0"}, cwd=work)
        return code, state["reads"], state["clock"] <= 3

    observed = {
        "pending": waited("pending", [success, in_progress]),
        "green": waited("green", [success, run("completed", "neutral"), run("completed", "skipped")]),
        "red": waited("red", [success, run("completed", "failure")]),
        "empty is never 0": waited("empty", []),
        "legacy PENDING": waited("legacy-pending", [success], [legacy("pending")]),
        "legacy EXPECTED": waited("legacy-expected", [success], [legacy("pending")]),
        "legacy FAILURE": waited("legacy-failure", [success], [legacy("failure")]),
        "legacy ERROR": waited("legacy-error", [success], [legacy("error")]),
        "legacy SUCCESS beside a pending run": waited("legacy-success-pending", [in_progress], [legacy("success")]),
        "legacy SUCCESS beside a green run": waited("legacy-success-green", [success], [legacy("success")]),
        "all skipped": waited("all-skipped", [run("completed", "skipped"), run("completed", "skipped")]),
        "legacy with no state": waited("stateless", [success], [{"context": "legacy"}])[:2],
    }

    assert observed == {
        "pending": (3, 2, True),
        "green": (0, 1, True),
        "red": (1, 1, True),
        "empty is never 0": (2, 3, True),
        "legacy PENDING": (3, 2, True),
        "legacy EXPECTED": (3, 2, True),
        "legacy FAILURE": (1, 1, True),
        "legacy ERROR": (1, 1, True),
        "legacy SUCCESS beside a pending run": (3, 2, True),
        "legacy SUCCESS beside a green run": (0, 1, True),
        "all skipped": (3, 2, True),
        "legacy with no state": (2, 3),
    }


def test_main_prints_the_names_of_the_failed_check_runs_as_one_comma_joined_line_on_exit_1_issue_1904(
        monkeypatch, capsys, wait_ci, fake_processes):
    def named(name, conclusion, status="completed"):
        return {"name": name, "status": status, "conclusion": conclusion}

    runs = [named("build", "failure"), named("lint", "success"), named("docs", "SKIPPED"),
            named("Test", "TIMED_OUT"), named("soft", "Neutral"), named("slow", None, "in_progress")]
    bodies = {
        PULL: json.dumps({"mergeable": True, "head": {"sha": SHA}}),
        PAGE_1: json.dumps({"total_count": len(runs), "check_runs": runs}),
        PAGE_2: json.dumps({"total_count": len(runs), "check_runs": []}),
        STATUS: json.dumps({"state": "x", "statuses": []}),
        "date +%s": "0\n",
    }
    fake_processes(lambda line, **_: (0, bodies.get(line, ""), ""))

    code = wait_ci.main([PR, "60", "120", SHA])
    captured = capsys.readouterr()

    assert (code, captured.out) == (1, "build,Test\n")


def test_main_prints_nothing_on_stdout_on_exit_0_2_or_3_issue_1904(
        monkeypatch, capsys, tmp_path, wait_ci, fake_processes):
    def named(name, conclusion, status="completed"):
        return {"name": name, "status": status, "conclusion": conclusion}

    cases = [
        (True, [named("build", "success"), named("docs", "skipped")], 0),
        (False, [], 2),
        (True, [named("build", "failure", "queued"), named("lint", "success")], 3),
    ]

    observed = []
    for i, (mergeable, runs, _) in enumerate(cases):
        work = tmp_path / str(i)
        (work / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(work)
        monkeypatch.setenv("VERI_POLL", "0")
        bodies = {
            PULL: json.dumps({"mergeable": mergeable, "head": {"sha": SHA}}),
            PAGE_1: json.dumps({"total_count": len(runs), "check_runs": runs}),
            PAGE_2: json.dumps({"total_count": len(runs), "check_runs": []}),
            STATUS: json.dumps({"state": "x", "statuses": []}),
                    "date +%s": "1000\n",
        }
        fake_processes(lambda line, bodies=bodies, **_: (0, bodies.get(line, ""), ""))
        code = wait_ci.main([PR, "0", "0", SHA])
        observed.append((code, capsys.readouterr().out))

    assert observed == [(code, "") for *_, code in cases]


@pytest.mark.parametrize("conclusions, code", [(["success"], 0), (["failure"], 1), ([None], 3)],
                         ids=["green", "red", "pending past the slice"])
def test_4230_wait_ci_runs_as_stage_ci_wait_of_the_runs_issue_ending_with_its_exit_code(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path, events, conclusions, code):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "12")

    returned = one_poll(fake_processes, capsys, wait_ci, {"mergeable": True, "head": {"sha": SHA}}, conclusions, [])[0]

    stages = [(r["event"], r["stage"], r.get("status"), r["issue"]) for r in events.records(tmp_path) if "stage" in r]
    assert (returned, stages) == (code, [("stage-start", "ci-wait", None, "12"),
                                         ("stage-end", "ci-wait", str(code), "12")])


def test_4866_wait_ci_run_from_a_main_working_tree_writes_its_ci_wait_stage_to_the_journal_only(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path):
    os.mkdir(tmp_path / ".git")
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "12")

    returned, _, err, _ = one_poll(fake_processes, capsys, wait_ci, {"mergeable": True, "head": {"sha": SHA}},
                                   ["success"], [])

    journal = tmp_path / "runs" / "acme-widgets" / "12.jsonl"
    stages = [(r["event"], r["stage"]) for r in map(json.loads, journal.read_text().splitlines())]
    assert (returned, (tmp_path / ".tdd" / "events.jsonl").exists(), stages, "cannot write" in err) == (
        0, False, [("stage-start", "ci-wait"), ("stage-end", "ci-wait")], False), err


def test_4230_wait_ci_fresh_window_is_no_wait_and_marks_no_stage(monkeypatch, wait_ci, fake_processes, tmp_path, events):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)

    returned = wait_ci.main(["--fresh-window", SHA])

    assert (returned, [r for r in events.records(tmp_path) if "stage" in r]) == (0, [])


@pytest.mark.parametrize("argv", [[PR, "x"], [PR, "60", "-1"], [PR, "60", "120", "nothex"]],
                         ids=["bad slice", "bad total", "bad head sha"])
def test_4230_wait_ci_refusing_its_arguments_exits_2_and_marks_no_stage(
        monkeypatch, capsys, wait_ci, fake_processes, tmp_path, events, argv):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    fake_processes(lambda line, **_: (0, "", ""))

    returned = wait_ci.main(argv)

    assert (returned, [r for r in events.records(tmp_path) if "stage" in r]) == (2, [])
