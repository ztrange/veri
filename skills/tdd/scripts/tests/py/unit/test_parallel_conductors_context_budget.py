"""In-process cases for veri/parallel_conductors.py stopping and relaunching a conductor over its context budget."""
import importlib
import os
import signal
import subprocess

import pytest

from parallel_conductors_support import FakeSupervisor, _boundaries, _gh_and_work


@pytest.fixture
def parallel_conductors():
    return importlib.import_module("veri.parallel_conductors")


def _sigterm_ends_the_live_conductor(monkeypatch, supervisors, events=None, sent=None):
    def recording_kill(pid, sig):
        if sent is not None:
            sent.append((pid, sig))
        live = [s for s in supervisors if s.pid == pid and s.returncode is None]
        if not live:
            raise ProcessLookupError(pid)
        if events is not None:
            events.append("kill %d" % pid)
        if sig == signal.SIGTERM:
            live[0].exit(143)

    monkeypatch.setattr(os, "kill", recording_kill)


@pytest.mark.parametrize("budget, kills, launched, restarted", [
    ("100", [(FakeSupervisor.pid, signal.SIGTERM)], ["7", "7"], ["restarted 7"]),
    ("101", [], ["7"], []),
], ids=["over-budget", "at-budget-disarms"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_user_line_after_the_step_done_call_stops_a_conductor_over_the_context_budget_and_relaunches_it_past_the_cap(
        budget, kills, launched, restarted, capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.setenv("VERI_CONDUCTOR_CTX_BUDGET", budget)
    monkeypatch.setenv("VERI_MAX_ISSUES", "1")
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    log = work / ".tdd" / "conductor-7.log"
    step_done = (b'{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 b'"skills/tdd/scripts/event.sh step-done 3"}}],"usage":{"cache_creation_input_tokens":1,'
                 b'"cache_read_input_tokens":100}}}\n')
    later = b'{"type":"assistant","message":{"usage":{"cache_creation_input_tokens":0,"cache_read_input_tokens":500}}}\n'
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":"ok"}]}}\n'
    launches, sleeps = [], [0]

    def on_launch(sup):
        launches.append(sup.args[-1])
        if len(launches) == 1:
            log.write_bytes(step_done)
        else:
            log.write_bytes(b"")
            sup.exit(0)

    def on_sleep(supervisors):
        first = supervisors[0]
        if first.returncode is not None:
            return
        sleeps[0] += 1
        if sleeps[0] == 1:
            with open(log, "ab") as f:
                f.write(user)
        elif sleeps[0] == 2:
            with open(log, "ab") as f:
                f.write(later + user)
        elif sleeps[0] >= 5:
            first.exit(0)

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n8\n"))
    sent = []

    _sigterm_ends_the_live_conductor(monkeypatch, supervisors, sent=sent)

    code = parallel_conductors.main([])
    out, _ = capsys.readouterr()

    assert ([s for s in sent if s[1] == signal.SIGTERM], launches,
            [line for line in out.splitlines() if line.startswith("restarted ")]) == (kills, launched, restarted)
    assert code in (0, 1, 2, 3)


# Observed running parallel-conductors.sh at 79a9520bf with a conductor at context 50000 after its
# step-done call: VERI_CONDUCTOR_CTX_BUDGET=0100000 stops and relaunches it; every run exits 0.
@pytest.mark.parametrize("budget, kills, launched, restarted, contexts", [
    ("0100000", [], ["7"], [], ["context 7 50000", "context 7 500"]),
    ("08", [(FakeSupervisor.pid, signal.SIGTERM)], ["7", "7"], ["restarted 7"], ["context 7 50000"]),
    ("09", [(FakeSupervisor.pid, signal.SIGTERM)], ["7", "7"], ["restarted 7"], ["context 7 50000"]),
], ids=["0100000-is-decimal-#1127", "08-stops-over-8-tokens-with-no-base-error-#1127",
        "09-stops-over-9-tokens-with-no-base-error-#1127"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_veri_conductor_ctx_budget_with_a_leading_zero_is_read_as_bash_s_bare_arithmetic_reads_it(
        budget, kills, launched, restarted, contexts, capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.setenv("VERI_CONDUCTOR_CTX_BUDGET", budget)
    monkeypatch.setenv("VERI_MAX_ISSUES", "1")
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    log = work / ".tdd" / "conductor-7.log"
    step_done = (b'{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 b'"skills/tdd/scripts/event.sh step-done 3"}}],"usage":{"cache_creation_input_tokens":100,'
                 b'"cache_read_input_tokens":49900}}}\n')
    later = b'{"type":"assistant","message":{"usage":{"cache_creation_input_tokens":0,"cache_read_input_tokens":500}}}\n'
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":"ok"}]}}\n'
    launches, sleeps = [], [0]

    def on_launch(sup):
        launches.append(sup.args[-1])
        if len(launches) == 1:
            log.write_bytes(step_done)
        else:
            log.write_bytes(b"")
            sup.exit(0)

    def on_sleep(supervisors):
        first = supervisors[0]
        if first.returncode is not None:
            return
        sleeps[0] += 1
        if sleeps[0] == 1:
            with open(log, "ab") as f:
                f.write(user)
        elif sleeps[0] == 2:
            with open(log, "ab") as f:
                f.write(later + user)
        elif sleeps[0] >= 5:
            first.exit(0)

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n8\n"))
    sent = []

    _sigterm_ends_the_live_conductor(monkeypatch, supervisors, sent=sent)

    code = parallel_conductors.main([])
    out, err = capsys.readouterr()

    assert ([s for s in sent if s[1] == signal.SIGTERM], launches,
            [line for line in out.splitlines() if line.startswith("restarted ")],
            [line for line in out.splitlines() if line.startswith("context ")], code,
            [line for line in err.splitlines() if "value too great for base" in line]) == (
        kills, launched, restarted, contexts, 0, [])


@pytest.mark.parametrize("budget, read, kills, launched, restarted, contexts", [
    ("100000", 100000, [], ["7"], [], ["context 7 100000", "context 7 500"]),
    ("100000", 100001, [(FakeSupervisor.pid, signal.SIGTERM)], ["7", "7"], ["restarted 7"], ["context 7 100001"]),
    (None, 120000, [], ["7"], [], ["context 7 120000", "context 7 500"]),
    (None, 120001, [(FakeSupervisor.pid, signal.SIGTERM)], ["7", "7"], ["restarted 7"], ["context 7 120001"]),
], ids=["100000-at-budget-#1127", "100000-over-budget-#1127", "unset-at-120000-#1127", "unset-over-120000-#1127"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_veri_conductor_ctx_budget_of_100000_or_unset_stops_a_conductor_exactly_when_its_context_is_over_it_1127(
        budget, read, kills, launched, restarted, contexts, capsys, monkeypatch, tmp_path, parallel_conductors):
    if budget is not None:
        monkeypatch.setenv("VERI_CONDUCTOR_CTX_BUDGET", budget)
    monkeypatch.setenv("VERI_MAX_ISSUES", "1")
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    log = work / ".tdd" / "conductor-7.log"
    step_done = (b'{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 b'"skills/tdd/scripts/event.sh step-done 3"}}],"usage":{"cache_creation_input_tokens":0,'
                 b'"cache_read_input_tokens":%d}}}\n' % read)
    later = b'{"type":"assistant","message":{"usage":{"cache_creation_input_tokens":0,"cache_read_input_tokens":500}}}\n'
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":"ok"}]}}\n'
    launches, sleeps = [], [0]

    def on_launch(sup):
        launches.append(sup.args[-1])
        if len(launches) == 1:
            log.write_bytes(step_done)
        else:
            log.write_bytes(b"")
            sup.exit(0)

    def on_sleep(supervisors):
        first = supervisors[0]
        if first.returncode is not None:
            return
        sleeps[0] += 1
        if sleeps[0] == 1:
            with open(log, "ab") as f:
                f.write(user)
        elif sleeps[0] == 2:
            with open(log, "ab") as f:
                f.write(later + user)
        elif sleeps[0] >= 5:
            first.exit(0)

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n8\n"))
    sent = []

    _sigterm_ends_the_live_conductor(monkeypatch, supervisors, sent=sent)

    code = parallel_conductors.main([])
    out, err = capsys.readouterr()

    assert ([s for s in sent if s[1] == signal.SIGTERM], launches,
            [line for line in out.splitlines() if line.startswith("restarted ")],
            [line for line in out.splitlines() if line.startswith("context ")], code, err) == (
        kills, launched, restarted, contexts, 0, "")


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_stopped_conductor_s_context_is_no_longer_watched_and_the_conductor_beside_it_is_never_stopped(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.setenv("VERI_PARALLEL", "2")
    monkeypatch.setenv("VERI_CONDUCTOR_CTX_BUDGET", "50")
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    logs = {n: work / ".tdd" / ("conductor-%s.log" % n) for n in ("7", "8")}
    step_done = (b'{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 b'"skills/tdd/scripts/event.sh step-done 3"}}],"usage":{"cache_creation_input_tokens":1,'
                 b'"cache_read_input_tokens":100}}}\n')
    beside = b'{"type":"assistant","message":{"usage":{"cache_creation_input_tokens":0,"cache_read_input_tokens":900}}}\n'
    later = b'{"type":"assistant","message":{"usage":{"cache_creation_input_tokens":0,"cache_read_input_tokens":500}}}\n'
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":"ok"}]}}\n'
    launches, sleeps = [], [0]

    def on_launch(sup):
        n = sup.args[-1]
        launches.append(n)
        sup.pid = 1000 + int(n) + 100 * (launches.count(n) - 1)
        if launches.count(n) > 1:
            logs[n].write_bytes(b"")
            sup.exit(0)
        else:
            logs[n].write_bytes(step_done if n == "7" else beside)

    def on_sleep(supervisors):
        sleeps[0] += 1
        if sleeps[0] == 1:
            for n in ("7", "8"):
                with open(logs[n], "ab") as f:
                    f.write(user)
        elif sleeps[0] == 2:
            with open(logs["7"], "ab") as f:
                f.write(later + step_done + user)
            with open(logs["8"], "ab") as f:
                f.write(beside + user)
        elif sleeps[0] == 3:
            supervisors[0].exit(143)
            supervisors[1].exit(0)

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n8\n"))
    sent = []

    _sigterm_ends_the_live_conductor(monkeypatch, supervisors, sent=sent)

    code = parallel_conductors.main([])
    out, _ = capsys.readouterr()

    assert ([s for s in sent if s[1] == signal.SIGTERM],
            [line for line in out.splitlines() if line.startswith(("context ", "restarted "))]) == (
        [(1007, signal.SIGTERM)], ["context 7 101", "context 8 900", "context 8 900", "restarted 7"])
    assert code in (0, 1, 2, 3)


@pytest.mark.parametrize("env, step_done_tokens, events, launched", [
    ({"VERI_CONDUCTOR_CTX_BUDGET": "100000"}, 150000, ["kill 1007", "end 8"], ["7", "8", "7"]),
    ({}, 110000, ["end 7", "end 8"], ["7", "8"]),
], ids=["over-budget", "default-budget"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_conductor_over_veri_conductor_ctx_budget_is_stopped_only_once_its_step_done_call_s_result_appears_a_default_budget_of_120000_stops_none_and_the_conductor_beside_it_runs_to_its_own_end(
        env, step_done_tokens, events, launched, monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    logs = {n: work / ".tdd" / ("conductor-%s.log" % n) for n in ("7", "8")}
    usage = '"usage":{"cache_creation_input_tokens":0,"cache_read_input_tokens":%d}'
    step_done = ('{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 '"skills/tdd/scripts/event.sh step-done"}}],%s}}\n' % (usage % step_done_tokens)).encode()
    later = ('{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":"make test"}}],%s}}\n'
             % (usage % 150000)).encode()
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":""}]}}\n'
    launches, events_seen, kills_before_result, ticks = [], [], [], [0]

    def on_launch(sup):
        n = sup.args[-1]
        launches.append(n)
        sup.pid = 1000 + int(n) + 100 * (launches.count(n) - 1)
        if launches.count(n) > 1:
            logs[n].write_bytes(b"")
            sup.exit(0)
        else:
            logs[n].write_bytes(step_done if n == "7" else b"")

    def on_sleep(live):
        ticks[0] += 1
        if ticks[0] == 1:
            kills_before_result.extend(events_seen)
            with open(logs["7"], "ab") as f:
                f.write(user)
        elif ticks[0] == 2:
            with open(logs["7"], "ab") as f:
                f.write(later + user)
        else:
            for sup in live:
                if sup.returncode is None:
                    events_seen.append("end %s" % sup.args[-1])
                    sup.exit(0)

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n8\n"))

    _sigterm_ends_the_live_conductor(monkeypatch, supervisors, events_seen)
    code, out, err = run_cli(parallel_conductors, [],
                             env=dict(env, VERI_PARALLEL="2", VERI_GH_JSON=str(gh)), cwd=work)
    assert (kills_before_result, events_seen, launches) == ([], events, launched)
    assert code in (0, 1, 2, 3)


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_conductor_stopped_over_veri_conductor_ctx_budget_is_launched_again_for_the_same_issue_before_a_not_yet_launched_solvable_issue_takes_its_slot_and_prints_restarted_naming_its_issue(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    log = work / ".tdd" / "conductor-7.log"
    step_done = (b'{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 b'"skills/tdd/scripts/event.sh step-done"}}],"usage":{"cache_creation_input_tokens":0,'
                 b'"cache_read_input_tokens":150000}}}\n')
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":""}]}}\n'
    launches = []

    def on_launch(sup):
        launches.append(sup.args[-1])
        if launches == ["7"]:
            log.write_bytes(step_done)
        else:
            sup.exit(0)

    def on_sleep(live):
        if live[0].returncode is None:
            with open(log, "ab") as f:
                f.write(user)

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n8\n"))

    _sigterm_ends_the_live_conductor(monkeypatch, supervisors)
    code, out, err = run_cli(parallel_conductors, [],
                             env={"VERI_CONDUCTOR_CTX_BUDGET": "100000", "VERI_GH_JSON": str(gh)}, cwd=work)
    assert (launches, [line for line in out.splitlines() if line.startswith("restarted ")]) == (
        ["7", "7", "8"], ["restarted 7"])


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_with_veri_parallel_1_a_conductor_over_the_context_budget_is_stopped_only_after_its_step_done_result_and_relaunched_for_the_same_issue_while_each_launch_carries_the_caller_s_tunables_as_they_were_and_the_outer_supervisor_the_run_timeout_and_no_retries(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    logs = {n: work / ".tdd" / ("conductor-%s.log" % n) for n in ("7", "8")}
    usage = '"usage":{"cache_creation_input_tokens":0,"cache_read_input_tokens":%d}'
    step_done = ('{"type":"assistant","message":{"content":[{"type":"tool_use","input":{"command":'
                 '"skills/tdd/scripts/event.sh step-done"}}],%s}}\n')
    user = b'{"type":"user","message":{"content":[{"type":"tool_result","content":""}]}}\n'
    launches, launched_with, events, kills_before_result, ticks = [], [], [], [], [0]
    alive_ticks = [0]

    def on_launch(sup):
        n = sup.args[-1]
        launches.append(n)
        sup.pid = 1000 + int(n) + 100 * (launches.count(n) - 1)
        if launches == ["7"]:
            logs[n].write_bytes((step_done % (usage % 150000)).encode())
        elif n == "8" and launches.count("8") <= 2:
            logs[n].write_bytes((step_done % (usage % 50000)).encode() + user)
        else:
            logs[n].write_bytes(b"")
            sup.exit(0)

    def on_sleep(live):
        ticks[0] += 1
        if ticks[0] == 1:
            kills_before_result.extend(events)
            with open(logs["7"], "ab") as f:
                f.write(user)
        eight = [s for s in live if s.args[-1] == "8" and s.returncode is None]
        if eight:
            alive_ticks[0] += 1
            if alive_ticks[0] > 3:
                eight[0].exit(0)

    supervisors = _boundaries(monkeypatch, tmp_path, on_launch, on_sleep, solvable=(0, "7\n8\n"))
    _sigterm_ends_the_live_conductor(monkeypatch, supervisors, events)
    faked_popen = subprocess.Popen

    def recording_popen(args, *rest, **kwargs):
        launched_with.append((list(args), dict(kwargs.get("env") or os.environ)))
        return faked_popen(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", recording_popen)
    code, out, err = run_cli(parallel_conductors, [], env={
        "VERI_PARALLEL": "1", "VERI_CONDUCTOR_CTX_BUDGET": "100000", "VERI_RUN_TIMEOUT": "60",
        "VERI_HEARTBEAT": "111", "VERI_POLL": "0.05", "VERI_STUCK_RETRIES": "3", "VERI_GH_JSON": str(gh)}, cwd=work)
    assert (launches, kills_before_result, events) == (["7", "7", "8"], [], ["kill 1007"])
    assert [line for line in out.splitlines() if line.startswith("restarted ")] == ["restarted 7"]
    for args, env in launched_with:
        assert args[3:11] == ["-u", "VERI_HEARTBEAT", "-u", "VERI_TIMEOUT", "-u", "VERI_STUCK_RETRIES", "-u", "VERI_POLL"]
        assert args[11:-2] == ["VERI_HEARTBEAT=111", "VERI_STUCK_RETRIES=3", "VERI_POLL=0.05"]
        assert (env["VERI_HEARTBEAT"], env["VERI_TIMEOUT"], env["VERI_STUCK_RETRIES"]) == ("60", "60", "0")
