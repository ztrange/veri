"""In-process cases for the order and number of the conductors veri/parallel_conductors.py launches."""
import importlib
import json
import os
import signal
import subprocess
import threading

import pytest

from parallel_conductors_support import _boundaries, _event_log, _gh_and_work


@pytest.fixture
def parallel_conductors():
    return importlib.import_module("veri.parallel_conductors")


def _exit_every_live_conductor(live):
    for sup in live:
        if sup.returncode is None:
            sup.exit(0)


@pytest.mark.parametrize("env, words, run_timeout", [
    ({"VERI_HEARTBEAT": "5", "VERI_POLL": "2"}, ["VERI_HEARTBEAT=5", "VERI_POLL=2"], "14400"),
    ({"VERI_POLL": "3", "VERI_STUCK_RETRIES": "4", "VERI_TIMEOUT": "", "VERI_HEARTBEAT": "6",
      "VERI_RUN_TIMEOUT": "60"},
     ["VERI_HEARTBEAT=6", "VERI_TIMEOUT=", "VERI_STUCK_RETRIES=4", "VERI_POLL=3"], "60"),
    ({}, [], "14400"),
], ids=["two-set", "all-set", "none-set"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_each_issue_launches_as_supervise_env_run_conductor_with_the_caller_s_four_tunables_as_words_and_the_run_timeout_in_supervise_s_environment(
        env, words, run_timeout, capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.delenv("VERI_POLL", raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    log = work / ".tdd" / "conductor-7.log"
    earlier = b'{"type":"assistant","cache_read_input_tokens":1,"cache_creation_input_tokens":1}\n'
    log.write_bytes(earlier)
    kept_at_launch = []

    def on_launch(sup):
        kept_at_launch.append(log.read_bytes() if log.exists() else None)
        with open(log, "ab") as f:
            f.write(b'{"type":"assistant","cache_read_input_tokens":5,"cache_creation_input_tokens":5}\n')
        sup.exit(0)

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None)
    faked_popen = subprocess.Popen
    launches = []

    def recording_popen(args, *rest, **kwargs):
        launches.append((list(args), dict(kwargs), dict(kwargs.get("env") or os.environ)))
        return faked_popen(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", recording_popen)

    parallel_conductors.main([])
    out, _ = capsys.readouterr()

    scripts = os.path.dirname(os.path.dirname(os.path.abspath(parallel_conductors.__file__)))
    assert [argv for argv, _, _ in launches] == [
        [os.path.join(scripts, "supervise.sh"), "conductor-7", "env",
         "-u", "VERI_HEARTBEAT", "-u", "VERI_TIMEOUT", "-u", "VERI_STUCK_RETRIES", "-u", "VERI_POLL",
         *words, os.path.join(scripts, "run-conductor.sh"), "7"]]
    _, kwargs, launch_env = launches[0]
    assert (launch_env.get("VERI_HEARTBEAT"), launch_env.get("VERI_TIMEOUT"),
            launch_env.get("VERI_STUCK_RETRIES")) == (run_timeout, run_timeout, "0")
    assert (kwargs.get("stdout"), kwargs.get("stderr")) == (subprocess.DEVNULL, None)
    assert kept_at_launch == [earlier]
    assert log.read_bytes().startswith(earlier)
    assert [line for line in out.splitlines() if line.startswith("context 7 ")] == ["context 7 10"]


@pytest.mark.parametrize("env, answers, exits, launched, slots, stopped, code", [
    ({"VERI_PARALLEL": "2"}, [(0, "7\n8\n")], {}, ["7", "8"], 2, "stopped: nothing solvable", 0),
    ({}, [(0, "7\n8\n"), (0, "7\n9\n"), (3, "")], {}, ["7", "9"], 1, "stopped: nothing solvable", 0),
    ({"VERI_PARALLEL": "3", "VERI_MAX_ISSUES": "2"}, [(0, "7\n8\n9\n")], {}, ["7", "8"], 2,
     "stopped: VERI_MAX_ISSUES reached", 0),
    ({}, [(2, "")], {}, [], 0, "stopped: solvable-issues.sh could not answer", 2),
    ({}, [(3, "")], {}, [], 0, "stopped: nothing solvable", 3),
    ({"VERI_PARALLEL": "2"}, [(0, "7\n"), (2, "")], {"7": 2}, ["7"], 1, None, 2),
    ({}, [(0, "7\n"), (3, "")], {"7": 2}, ["7"], 1, None, 1),
], ids=["two-slots", "afresh-first-unlaunched", "max-issues-cap", "plumbing", "nothing-launched",
        "plumbing-beats-failure", "failure"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_slots_fill_from_a_fresh_solvable_issues_answer_up_to_the_cap_and_the_exit_code_ranks_plumbing_failure_nothing_launched_then_done(
        env, answers, exits, launched, slots, stopped, code, capsys, monkeypatch, tmp_path, parallel_conductors):
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    lock = threading.Lock()
    lives, numbers, in_flight_at_launch, sleeps = {}, [], [], [0]

    def on_launch(sup):
        n = sup.args[-1]
        with lock:
            in_flight_at_launch.append(1 + sum(1 for s in lives if s.returncode is None))
            lives[sup] = sleeps[0] + 5
            numbers.append(n)
        (work / ".tdd" / ("conductor-%s.log" % n)).write_bytes(b"")

    def on_sleep(supervisors):
        with lock:
            sleeps[0] += 1
            for sup, until in lives.items():
                if sup.returncode is None and sleeps[0] >= until:
                    sup.exit(exits.get(sup.args[-1], 0))

    _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=answers, through_gh=True)

    returned = parallel_conductors.main([])
    out, _ = capsys.readouterr()

    assert (numbers, max(in_flight_at_launch, default=0), returned) == (launched, slots, code)
    if stopped is not None:
        assert [line for line in out.splitlines() if line.startswith("stopped: ")] == [stopped]
    assert (work / ".tdd" / "parallel.exit").read_text() == "%d\n" % code


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_finished_sweep_in_launch_order_restarts_past_a_stop_prints_parked_alone_stops_at_the_first_bail_or_kill(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    step_done = (b'{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 b'"skills/tdd/scripts/event.sh step-done 3"}}],"usage":{"cache_creation_input_tokens":1,'
                 b'"cache_read_input_tokens":100}}}\n')
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":"ok"}]}}\n'

    applied = []

    def run(name, argv, env, solvable, exits):
        for var in applied:
            monkeypatch.delenv(var, raising=False)
        applied.clear()
        applied.extend(env)
        for var, value in env.items():
            monkeypatch.setenv(var, value)
        root = tmp_path / name
        gh = root / "gh"
        gh.mkdir(parents=True)
        (gh / "prs.json").write_text(json.dumps([
            {"isCrossRepository": False, "body": "Closes #4", "isDraft": True, "url": "https://github.com/o/r/pull/104"},
            {"isCrossRepository": False, "body": "Closes #6", "isDraft": True, "url": "https://github.com/o/r/pull/106"},
        ]))
        monkeypatch.setenv("VERI_GH_JSON", str(gh))
        work = root / "repo"
        (work / ".tdd" / "parked").mkdir(parents=True)
        (work / ".tdd" / "parked" / "4.md").write_text("parked\n")
        for n in ("4", "6"):
            (work / ".tdd" / "wt" / n / ".tdd").mkdir(parents=True)
            (work / ".tdd" / "wt" / n / ".tdd" / "events.jsonl").write_text('{"event": "red"}\n{"event": "bail"}\n')
        monkeypatch.chdir(work)
        launches = []

        def on_launch(sup):
            n = sup.args[-1]
            launches.append(n)
            sup.pid = 5000 + len(launches)
            log = work / ".tdd" / ("conductor-%s.log" % n)
            if n == "3" and launches.count("3") == 1:
                log.write_bytes(step_done + user)
            else:
                log.write_bytes(b"")
                if n not in exits:
                    sup.exit(0)

        def on_sleep(supervisors):
            for sup in supervisors:
                if sup.returncode is None and sup.args[-1] in exits:
                    sup.exit(exits[sup.args[-1]])

        supervisors = _boundaries(monkeypatch, root, on_launch, on_sleep, solvable=(0, solvable))

        def terminating_kill(pid, sig):
            live = [s for s in supervisors if s.pid == pid and s.returncode is None]
            if not live:
                raise ProcessLookupError(pid)
            if sig == signal.SIGTERM:
                live[0].exit(143)

        monkeypatch.setattr(os, "kill", terminating_kill)
        code = parallel_conductors.main(argv)
        out, _ = capsys.readouterr()
        return code, launches, [line for line in out.splitlines()
                                if line.startswith(("parked ", "restarted ", "#", "stopped: "))]

    assert run("sweep", [], {"VERI_PARALLEL": "4", "VERI_MAX_ISSUES": "4", "VERI_CONDUCTOR_CTX_BUDGET": "100"},
               "4 5 6 3 9\n", {"4": 0, "5": 2, "6": 0}) == (1, ["4", "5", "6", "3", "3"], [
        "parked 4",
        "restarted 3",
        "#5 — killed after 14400s",
        "#6 — bailed https://github.com/o/r/pull/106",
        "stopped: #5 killed",
    ])


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_schedule_launches_one_conductor_at_a_time_in_the_queue_s_printed_order_never_relaunches_a_finished_issue_takes_a_newly_solvable_one_next_and_caps_launches_only_under_veri_max_issues(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    in_flight_at_launch = []
    numbers = []

    def on_launch(sup):
        in_flight_at_launch.append(1 + sum(1 for s in supervisors if s is not sup and s.returncode is None))
        numbers.append(sup.args[-1])

    queue = [(0, "7\n8\n", (8,)), (0, "7\n8\n", (8,)), (0, "7\n8\n9\n", (8,)), (0, "7\n8\n9\n10\n", (8,))]

    seen = []
    for cap in ("3", None):
        env = {}
        if cap:
            env["VERI_MAX_ISSUES"] = cap
        supervisors = _boundaries(monkeypatch, tmp_path, on_launch, _exit_every_live_conductor, solvable=queue)
        del numbers[:], in_flight_at_launch[:]
        code, out, err = run_cli(parallel_conductors, [], env=env, cwd=work)
        seen.append((cap, code, list(numbers), set(in_flight_at_launch),
                     [line for line in out.splitlines() if line.startswith("stopped: ")]))
        monkeypatch.delenv("VERI_MAX_ISSUES", raising=False)
    assert seen == [
        ("3", 0, ["8", "7", "9"], {1}, ["stopped: VERI_MAX_ISSUES reached"]),
        (None, 0, ["8", "7", "9", "10"], {1}, ["stopped: nothing solvable"]),
    ]


@pytest.mark.parametrize("parks", [False, True], ids=["done", "parked"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_with_veri_parallel_1_it_exits_0_once_nothing_is_left_to_take_after_launching_conductors_and_when_every_issue_still_solvable_is_parked(
        parks, monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    numbers = []

    def on_launch(sup):
        n = sup.args[-1]
        numbers.append(n)
        if parks:
            (work / ".tdd" / "parked").mkdir(exist_ok=True)
            (work / ".tdd" / "parked" / ("%s.md" % n)).write_text("Which test command should this run use?\n")

    _boundaries(monkeypatch, tmp_path, on_launch, _exit_every_live_conductor, solvable=(0, "7\n8\n"))
    code, out, err = run_cli(parallel_conductors, [], env={"VERI_PARALLEL": "1", "VERI_GH_JSON": str(gh)}, cwd=work)
    assert (code, numbers, [line for line in out.splitlines() if line.startswith(("parked ", "stopped: "))]) == (
        0, ["7", "8"],
        (["parked 7", "parked 8"] if parks else []) + ["stopped: nothing solvable"])
    assert (work / ".tdd" / "parallel.exit").read_text() == "0\n"


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_veri_parallel_2_starts_two_solvable_issues_conductors_before_either_ends(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    starts = []

    def on_launch(sup):
        starts.append((sup.args[-1], sorted(s.args[-1] for s in supervisors if s is not sup and s.returncode is None)))

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, _exit_every_live_conductor, solvable=(0, "7\n8\n"))
    code, out, err = run_cli(parallel_conductors, [], env={"VERI_PARALLEL": "2", "VERI_GH_JSON": str(gh)}, cwd=work)
    assert (code, starts) == (0, [("7", []), ("8", ["7"])])


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_veri_parallel_2_prints_each_conductor_s_assistant_events_as_context_issue_cache_read_plus_cache_creation_attributed_to_its_own_issue_and_a_non_assistant_event_carrying_cache_usage_prints_none(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    usage = '"usage":{"input_tokens":7,"cache_creation_input_tokens":%d,"cache_read_input_tokens":%d,"output_tokens":120}'
    events = {
        "7": ('{"type":"assistant","message":{"role":"assistant",%s}}\n' % (usage % (3438, 50000))),
        "8": ('{"type":"assistant","message":{"role":"assistant",%s}}\n' % (usage % (2000, 60000))),
    }
    user = '{"type":"user","message":{"role":"user",%s}}\n' % (usage % (9, 900))

    def on_launch(sup):
        n = sup.args[-1]
        (work / ".tdd" / ("conductor-%s.log" % n)).write_text(events[n] + user)

    _boundaries(monkeypatch, tmp_path, on_launch, _exit_every_live_conductor, solvable=(0, "7\n8\n"))
    code, out, err = run_cli(parallel_conductors, [], env={"VERI_PARALLEL": "2", "VERI_GH_JSON": str(gh)}, cwd=work)
    assert sorted(line for line in out.splitlines() if line.startswith("context ")) == [
        "context 7 53438", "context 8 62000"]


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_cli_prints_parked_for_a_conductor_that_halts_writing_its_parked_file_and_never_stops_launches_or_reports_a_bail_for_it_the_first_bail_stops_launches_while_running_conductors_finish_continue_on_bail_keeps_launching_and_the_first_kill_stops_launches(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    applied = []

    def run(name, argv, env, solvable, prs, bailed, parked, exits, slow=()):
        for var in applied:
            monkeypatch.delenv(var, raising=False)
        applied.clear()
        root = tmp_path / name
        gh = root / "gh"
        gh.mkdir(parents=True)
        (gh / "prs.json").write_text(json.dumps([
            {"isCrossRepository": False, "body": "Closes #%s" % n, "isDraft": n in bailed, "url": "https://example.test/pull/%s" % n}
            for n in prs]))
        work = root / "repo"
        (work / ".tdd" / "parked").mkdir(parents=True)
        for n in bailed:
            _event_log(work, n, '{"event": "red"}\n{"event": "bail"}\n')
        launches = []

        def on_launch(sup):
            n = sup.args[-1]
            launches.append(n)
            sup.pid = 5000 + len(launches)
            if n in parked:
                (work / ".tdd" / "parked" / ("%s.md" % n)).write_text("Which test command?\n")
            if n not in slow:
                sup.exit(exits.get(n, 0))

        def on_sleep(supervisors):
            for sup in supervisors:
                if sup.returncode is None:
                    sup.exit(exits.get(sup.args[-1], 0))

        _boundaries(monkeypatch, root, on_launch, on_sleep, solvable=(0, solvable))
        code, out, err = run_cli(parallel_conductors, argv, cwd=work, env=dict(env, VERI_GH_JSON=str(gh)))
        applied.extend(dict(env, VERI_GH_JSON=""))
        return code, launches, [line for line in out.splitlines() if line.startswith(("parked ", "#", "stopped: "))]

    for flag in ([], ["--continue-on-bail"]):
        name = "park" + "".join(flag)
        assert run(name, flag, {}, "7\n8\n", ["7", "8"], {"7"}, {"7"}, {}) == (0, ["7", "8"], [
            "parked 7",
            "#8 — done https://example.test/pull/8",
            "stopped: nothing solvable",
        ])

    bail_prs = ["11", "12", "13"]
    assert run("bail-stop", [], {"VERI_PARALLEL": "2"}, "11\n12\n13\n", bail_prs, {"11"}, set(), {}, slow={"12"}) == (
        1, ["11", "12"], [
            "#11 — bailed https://example.test/pull/11",
            "#12 — done https://example.test/pull/12",
            "stopped: #11 bailed",
        ])
    assert run("bail-continue", ["--continue-on-bail"], {"VERI_PARALLEL": "2"}, "11\n12\n13\n", bail_prs, {"11"},
               set(), {}, slow={"12"}) == (1, ["11", "12", "13"], [
        "#11 — bailed https://example.test/pull/11",
        "#12 — done https://example.test/pull/12",
        "#13 — done https://example.test/pull/13",
        "stopped: nothing solvable",
    ])

    assert run("kill-stop", [], {"VERI_RUN_TIMEOUT": "60"}, "7\n8\n", ["8"], set(), set(), {"7": 2}) == (
        1, ["7"], [
            "#7 — killed after 60s",
            "stopped: #7 killed",
        ])


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_run_from_a_subdirectory_of_the_repo_writes_parallel_exit_under_the_repo_root_and_leaves_no_tdd_in_the_subdirectory_1895(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    sub = work / "skills"
    sub.mkdir()

    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), _exit_every_live_conductor, solvable=(0, "7\n"))
    code, out, err = run_cli(parallel_conductors, [], env={"VERI_GH_JSON": str(gh)}, cwd=sub)

    assert (code, (work / ".tdd" / "parallel.exit").exists(), (sub / ".tdd").exists()) == (0, True, False)


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_run_from_a_subdirectory_of_the_repo_follows_each_conductor_log_at_the_repo_root_1895(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    sub = work / "skills"
    sub.mkdir()
    event = b'{"type":"assistant","message":{"role":"assistant","usage":{"input_tokens":7,"cache_creation_input_tokens":3438,"cache_read_input_tokens":50000,"output_tokens":120}}}\n'

    def on_launch(sup):
        (work / ".tdd" / ("conductor-%s.log" % sup.args[-1])).write_bytes(event)

    _boundaries(monkeypatch, tmp_path, on_launch, _exit_every_live_conductor, solvable=(0, "7\n"))
    code, out, err = run_cli(parallel_conductors, [], env={"VERI_GH_JSON": str(gh)}, cwd=sub)

    assert [line for line in out.splitlines() if line.startswith("context ")] == ["context 7 53438"]
