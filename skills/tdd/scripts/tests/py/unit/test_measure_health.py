"""In-process cases for veri/measure_health.py, the module measure-health.sh is a shim over: the inner calls are faked
through fused.run_script, so no script runs."""
import contextlib
import importlib
import io
import json
import os
import re

import pytest

FIGURES = {"commit": "a" * 40, "cores": 4, "unit_tests": 12, "unit_seconds": 0, "code_files": 7, "code_lines": 310}
LEFT_OUT = ("codebase-health.sh: functions_tested left out: the fast run recorded no coverage\n"
            "codebase-health.sh: build_bytes left out: no shipped folder is declared\n")


def test_6606_one_detached_measure_in_the_worktree_becomes_one_codebase_health_event_of_the_issue(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    started, waited, events = [], [], []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            started.append(([os.path.basename(a) for a in args[2:]], str(cwd)))
            (wt / ".tdd" / (args[1] + ".out")).write_text(LEFT_OUT + json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "detach-command.sh":
            waited.append((args[0], str(cwd)))
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:]), (env or {}).get("VERI_ISSUE")))
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert started == [(["codebase-health.sh"], str(wt))], err
    assert waited == [("wait", str(wt))]
    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()), "12")]
    assert code == 0, err


def test_6606_a_wait_slice_that_runs_out_exits_3_and_the_next_call_waits_on_the_same_measurement(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    started, waited, events = [], [], []
    slices = [3, 0]

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            started.append(args[1])
            (wt / ".tdd" / (args[1] + ".pid")).write_text("%d\n" % os.getpid())
            (wt / ".tdd" / (args[1] + ".out")).write_text("")
        elif base == "detach-command.sh":
            waited.append(args[1])
            status = slices.pop(0)
            if status == 0:
                (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
                (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
            return status, "", ""
        elif base == "event.sh":
            events.append(args[0])
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert (code, events) == (3, []), err

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert len(started) == 1, err
    assert waited == started * 2
    assert (code, events) == (0, ["codebase-health"]), err


def test_6606_a_measurement_past_its_600_second_total_is_given_up_with_one_stderr_line_and_no_event(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    waits, events = [], []
    slices = [3, 2]

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".pid")).write_text("%d\n" % os.getpid())
            (wt / ".tdd" / (args[1] + ".out")).write_text("")
        elif base == "detach-command.sh":
            waits.append(list(args[2:]))
            return slices.pop(0), "", ""
        elif base == "event.sh":
            events.append(args[0])
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(measure_health, ["12"], cwd=str(tmp_path))
    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    totals = [args[args.index("--total"):][:2] if "--total" in args else args for args in waits]
    assert totals == [["--total", "600"]] * 2, err
    assert (code, events) == (0, []), err
    assert len(err.splitlines()) == 1, err


def test_6606_the_line_detach_command_writes_on_giving_up_goes_to_the_wait_err_file_leaving_one_stderr_line(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    stopped = "detach-command.sh: still running past --total 600 seconds; stopped its process group\n"

    def fake(name, *args, cwd=None, env=None, err=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "wait":
            if err is None:
                return 2, "", stopped
            with open(os.path.join(str(cwd), err), "w") as f:
                f.write(stopped)
            return 2, "", ""
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert code == 0, err
    assert len(err.splitlines()) == 1, err
    assert (wt / ".tdd" / "issue-12-codebase-health.wait.err").read_text() == stopped


@pytest.mark.parametrize("status", [3, 1, 2])
def test_6606_a_measuring_command_that_exits_non_zero_is_one_stderr_line_naming_its_code_and_no_event(
        status, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text("")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("%d\n" % status)
        elif base == "detach-command.sh":
            return 1, "%d\n" % status, ""
        elif base == "event.sh":
            events.append(args[0])
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert (code, events) == (0, []), err
    assert len(err.splitlines()) == 1 and re.search(r"\b%d\b" % status, err), err


def test_6606_a_measurement_that_cannot_be_started_is_one_stderr_line_and_no_event(monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            return 1, "", "OSError: [Errno 28] No space left on device\n"
        if base == "detach-command.sh":
            return 2, "", ""
        if base == "event.sh":
            events.append(args[0])
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert (code, events) == (0, []), err
    assert len(err.splitlines()) == 1, err


def test_6606_the_codebase_health_event_is_written_in_the_runs_worktree_not_the_callers_directory(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    event = importlib.import_module("veri.event")
    wt = tmp_path / "run-tree"
    for tree in (tmp_path, wt):
        (tree / ".git").mkdir(parents=True)
        (tree / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "veri-home"))

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            with monkeypatch.context() as script:
                script.chdir(cwd or os.getcwd())
                for key, value in (env or {}).items():
                    script.setenv(key, value)
                return event.main(list(args)), "", ""
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    def written(tree):
        log = tree / ".tdd" / "events.jsonl"
        return [json.loads(line)["event"] for line in log.read_text().splitlines()] if log.exists() else []

    assert (written(wt), written(tmp_path)) == (["codebase-health"], []), err
    assert code == 0, err


@pytest.mark.parametrize("output", [None, LEFT_OUT, LEFT_OUT + '{"commit": \n'],
                         ids=["missing", "no-json-object", "cut-short-object"])
def test_6606_a_clean_measurement_with_no_figures_is_one_stderr_line_and_no_event(
        output, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            if output is not None:
                (wt / ".tdd" / (args[1] + ".out")).write_text(output)
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append(args[0])
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert (code, events) == (0, []), err
    assert len(err.splitlines()) == 1, err


def test_6606_an_event_that_event_sh_refuses_is_one_stderr_line_and_exit_0(monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    event = importlib.import_module("veri.event")
    wt = tmp_path / "run-tree"
    (wt / ".git").mkdir(parents=True)
    (wt / ".tdd").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "veri-home"))
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    refused = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(dict(FIGURES, undeclared=1)) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            said = io.StringIO()
            with monkeypatch.context() as script, contextlib.redirect_stderr(said):
                script.chdir(cwd)
                for key, value in (env or {}).items():
                    script.setenv(key, value)
                status = event.main(list(args))
            refused.append(status)
            return status, "", said.getvalue()
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert refused == [2], err
    assert code == 0, err
    assert len(err.splitlines()) == 1 and "codebase-health" in err, err
    assert not (wt / ".tdd" / "events.jsonl").exists()


def test_6606_full_seconds_is_the_last_all_tier_test_run_of_the_runs_journal_with_source_run(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    runs = [("all", 500), ("all", 532), ("fast", 60), ("changed", 7), ("affected", 90), ("target", 2)]
    (wt / ".tdd" / "events.jsonl").write_text("".join(
        json.dumps({"event": "test-run", "tier": tier, "suites": "", "seconds": seconds, "status": 0}) + "\n"
        for tier, seconds in runs))
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    expected = dict(FIGURES, full_seconds=532, full_source="run")
    assert events == [("codebase-health", sorted("%s=%s" % item for item in expected.items()))], err
    assert code == 0, err


def test_6606_a_reused_all_tier_test_run_after_an_unreused_one_is_passed_over_for_full_seconds(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    ran = {"event": "test-run", "tier": "all", "suites": "", "seconds": 532, "status": 0}
    (wt / ".tdd" / "events.jsonl").write_text("".join(
        json.dumps(record) + "\n" for record in (ran, dict(ran, seconds=0, reused=1))))
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    expected = dict(FIGURES, full_seconds=532, full_source="run")
    assert events == [("codebase-health", sorted("%s=%s" % item for item in expected.items()))], err
    assert code == 0, err


@pytest.mark.parametrize("journal", [
    [("fast", 60, {}), ("changed", 7, {}), ("affected", 90, {}), ("target", 2, {})],
    [("fast", 60, {}), ("all", 0, {"reused": 1})],
], ids=["no-all-tier-run", "only-a-reused-all-tier-run"])
def test_6606_with_no_run_to_take_and_no_workflow_the_event_has_the_figures_and_no_full_seconds_or_source(
        journal, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "events.jsonl").write_text("".join(
        json.dumps(dict({"event": "test-run", "tier": tier, "suites": "", "seconds": seconds, "status": 0}, **more))
        + "\n" for tier, seconds, more in journal))
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()))], err
    assert code == 0, err


def test_6606_with_no_run_to_take_full_seconds_is_the_all_tests_step_of_the_newest_green_push_of_ci_with_source_ci(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    workflows = wt / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non:\n  push:\n    branches: [trunk]\n")
    (workflows / "nightly.yml").write_text("name: Nightly\non:\n  schedule:\n    - cron: daily\n")
    (wt / "CLAUDE.md").write_text("veri: all tests: `make check-all`\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make check-all\ndefault_branch=trunk\n" % wt)
    (wt / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"event": "test-run", "tier": "all", "suites": "", "seconds": 0, "status": 0, "reused": 1}) + "\n")

    newest_first = [(7, "Nightly", "push", "trunk", "success", 11), (6, "CI", "pull_request", "trunk", "success", 22),
                    (5, "CI", "push", "topic", "success", 33), (4, "CI", "push", "trunk", "failure", 44),
                    (3, "CI", "push", "trunk", "success", 532), (2, "CI", "push", "trunk", "success", 400)]
    runs = [{"databaseId": number, "workflowName": workflow, "event": event, "headBranch": branch,
             "status": "completed", "conclusion": conclusion}
            for number, workflow, event, branch, conclusion, _ in newest_first]

    def jobs(number):
        seconds = next(run[-1] for run in newest_first if run[0] == number)
        steps = []
        for name, took in (("make install-dev", 30), ("make check-all", seconds), ("make check-all (report)", 5)):
            start, end = "2026-12-30T10:00:00Z", "2026-12-30T10:%02d:%02dZ" % divmod(took, 60)
            steps.append({"name": name, "status": "completed", "conclusion": "success", "startedAt": start,
                          "completedAt": end, "started_at": start, "completed_at": end})
        return [{"name": "gates", "status": "completed", "conclusion": "success", "steps": steps}]

    def gh(args):
        def option(*flags):
            return next((args[i + 1] for i, arg in enumerate(args[:-1]) if arg in flags), None)

        if args[:2] == ("run", "list"):
            wanted = {"workflowName": option("--workflow", "-w"), "event": option("--event", "-e"),
                      "headBranch": option("--branch", "-b")}
            status = option("--status", "-s")
            listed = [run for run in runs if all(run[key] == value for key, value in wanted.items() if value)
                      and status in (None, run["status"], run["conclusion"])]
            return 0, json.dumps(listed[:int(option("--limit", "-L") or 20)]), ""
        if args[:2] == ("run", "view"):
            number = next(int(arg) for arg in args[2:] if arg.isdigit())
            return 0, json.dumps({"jobs": jobs(number)}), ""
        path = next(filter(None, (re.search(r"actions/runs/(\d+)/jobs", arg) for arg in args)), None)
        if args[0] == "api" and path:
            return 0, json.dumps({"jobs": jobs(int(path.group(1)))}), ""
        if args[0] == "api" and "repos/{owner}/{repo}" in args:
            return 0, "trunk\n", ""
        return 1, "", "unexpected gh call\n"

    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        elif base == "detect-test-command.sh":
            return 0, "make check-all\n", ""
        elif base == "gh":
            return gh(args)
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    expected = dict(FIGURES, full_seconds=532, full_source="ci")
    assert events == [("codebase-health", sorted("%s=%s" % item for item in expected.items()))], err
    assert code == 0, err


GREEN_RUN = (0, json.dumps([{"databaseId": 3}]), "")
READ_FAILED = (1, "", "HTTP 502\n")


def jobs_with(step):
    return 0, json.dumps({"jobs": [{"steps": [
        {"name": step, "started_at": "2026-12-30T10:00:00Z", "completed_at": "2026-12-30T10:08:52Z"}]}]}), ""


@pytest.mark.parametrize("listed, viewed", [
    ((0, "[]\n", ""), jobs_with("make check-all")),
    (GREEN_RUN, jobs_with("make install-dev")),
    (READ_FAILED, jobs_with("make check-all")),
    (GREEN_RUN, READ_FAILED),
], ids=["no-green-run", "no-step-of-that-name", "run-list-read-fails", "jobs-read-fails"])
def test_6606_with_a_workflow_that_gives_no_answer_the_event_has_the_figures_and_no_full_seconds_or_source(
        listed, viewed, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    workflows = wt / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non:\n  push:\n    branches: [trunk]\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make check-all\ndefault_branch=trunk\n" % wt)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        elif base == "gh":
            return listed if args[:2] == ("run", "list") else viewed
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()))], err
    assert code == 0, err


NOT_JSON = 0, "<html>502 Bad Gateway</html>\n", ""


@pytest.mark.parametrize("listed, viewed", [
    (NOT_JSON, jobs_with("make check-all")),
    (GREEN_RUN, NOT_JSON),
    (GREEN_RUN, (0, json.dumps({"jobs": [{"name": "gates"}]}), "")),
    (GREEN_RUN, (0, json.dumps({"jobs": [{"steps": [{"name": "make check-all"}]}]}), "")),
], ids=["run-list-not-json", "jobs-not-json", "job-without-steps", "step-without-times"])
def test_6606_with_an_answer_of_the_wrong_shape_from_github_the_event_has_the_figures_and_no_full_seconds_or_source(
        listed, viewed, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    workflows = wt / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non:\n  push:\n    branches: [trunk]\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make check-all\ndefault_branch=trunk\n" % wt)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        elif base == "gh":
            return listed if args[:2] == ("run", "list") else viewed
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()))], err
    assert code == 0, err


def matching_step(started_at="2026-12-30T10:00:00Z", completed_at="2026-12-30T10:08:52Z"):
    return 0, json.dumps({"jobs": [{"steps": [
        {"name": "make check-all", "started_at": started_at, "completed_at": completed_at}]}]}), ""


@pytest.mark.parametrize("viewed", [
    matching_step(started_at=None),
    matching_step(completed_at=None),
    (0, json.dumps({"jobs": None}), ""),
], ids=["started-at-null", "completed-at-null", "jobs-null"])
def test_6606_with_a_null_in_githubs_answer_the_event_has_the_figures_and_no_full_seconds_or_source(
        viewed, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    workflows = wt / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non:\n  push:\n    branches: [trunk]\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make check-all\ndefault_branch=trunk\n" % wt)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        elif base == "gh":
            return GREEN_RUN if args[:2] == ("run", "list") else viewed
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()))], err
    assert code == 0, err


@pytest.mark.parametrize("earlier, full", [
    ([("success", "2026-12-30T10:09:00Z")], {"full_seconds": 540, "full_source": "ci"}),
    ([], {}),
], ids=["after-a-job-that-ran-it", "alone"])
def test_6606_an_all_tests_step_of_ci_that_did_not_succeed_gives_no_full_seconds(
        earlier, full, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    workflows = wt / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non:\n  push:\n    branches: [trunk]\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make check-all\ndefault_branch=trunk\n" % wt)
    jobs = [{"conclusion": "success", "steps": [
        {"name": "make check-all", "status": "completed", "conclusion": conclusion,
         "started_at": "2026-12-30T10:00:00Z", "completed_at": completed_at}]}
        for conclusion, completed_at in earlier + [("skipped", "2026-12-30T10:00:00Z")]]
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        elif base == "gh":
            return GREEN_RUN if args[:2] == ("run", "list") else (0, json.dumps({"jobs": jobs}), "")
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert events == [("codebase-health", sorted("%s=%s" % item for item in dict(FIGURES, **full).items()))], err
    assert code == 0, err


def test_6606_an_unexpected_error_is_one_stderr_line_naming_it_no_event_and_exit_0_while_bad_arguments_still_exit_2(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    (tmp_path / ".tdd" / "issue-12-preflight").mkdir(parents=True)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "event.sh":
            events.append(args[0])
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert (code, events) == (0, []), err
    assert len(err.splitlines()) == 1 and "issue-12-preflight" in err, err
    assert run_cli(measure_health, ["twelve"], cwd=str(tmp_path))[0] == 2


def test_6606_with_no_gh_to_start_the_event_has_the_figures_and_no_full_seconds_or_source(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    workflows = wt / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non:\n  push:\n    branches: [trunk]\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make check-all\ndefault_branch=trunk\n" % wt)
    events = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        elif base == "gh":
            raise FileNotFoundError(2, "No such file or directory", "gh")
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()))], err
    assert code == 0, err


def test_6606_a_call_after_the_wait_is_over_starts_a_new_measurement(monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    started = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            started.append(args[1])
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(measure_health, ["12"], cwd=str(tmp_path))
    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert len(started) == 2, err
    assert code == 0, err


def test_6717_a_call_that_finds_another_conductors_running_measurement_stops_it_before_starting_its_own(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    pid_file = importlib.import_module("pid_file")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    group_of, running_at_each_start = {}, []
    wrappers = iter([900001, 900002])

    def signal_each(pids, sig):
        if not pids:
            raise ProcessLookupError()
        if sig:
            for pid in pids:
                del group_of[pid]

    def killpg(group, sig):
        signal_each([pid for pid in group_of if group_of[pid] == group], sig)

    def kill(pid, sig):
        if pid < 0:
            killpg(-pid, sig)
        else:
            signal_each([pid] if pid in group_of else [], sig)

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            running_at_each_start.append(list(group_of))
            wrapper = next(wrappers)
            command = wrapper + 10
            group_of.update({wrapper: wrapper, command: wrapper})
            (wt / ".tdd" / (args[1] + ".pid")).write_text("%d\nthen\n" % wrapper)
            (wt / ".tdd" / (args[1] + ".out")).write_text("")
        elif base == "detach-command.sh":
            past_total = "--total" in args and args[args.index("--total") + 1] == "0"
            if args[0] == "stop" or past_total:
                killpg(int((wt / ".tdd" / (args[1] + ".pid")).read_text().split()[0]), 15)
                return 2, "", ""
            return 3, "", ""
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", killpg)
    monkeypatch.setattr(pid_file, "ps_field", lambda field, pid: "then")
    monkeypatch.setenv("VERI_STOP_KILL_GRACE", "0")

    (wt / ".tdd" / "conductor.pid").write_text("111\nfirst\n")
    run_cli(measure_health, ["12"], cwd=str(tmp_path))
    (wt / ".tdd" / "conductor.pid").write_text("222\nresumed\n")
    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert running_at_each_start == [[], []], err
    assert list(group_of) == [900002, 900012], err
    assert code == 3, err


def test_6717_a_call_that_finds_another_conductors_ended_measurement_starts_one_new_one_and_writes_its_one_event(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    output, exit_file = (wt / ".tdd" / ("issue-12-codebase-health" + suffix) for suffix in (".out", ".exit"))
    started, events = [], []

    def end(figures):
        output.write_text(json.dumps(figures) + "\n")
        exit_file.write_text("0\n")

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            started.append(args[1])
            exit_file.unlink(missing_ok=True)
            output.write_text("")
            if len(started) > 1:
                end(FIGURES)
        elif base == "detach-command.sh":
            return 0 if exit_file.exists() else 3, "", ""
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    (wt / ".tdd" / "conductor.pid").write_text("111\nfirst\n")
    run_cli(measure_health, ["12"], cwd=str(tmp_path))
    end(dict(FIGURES, commit="b" * 40))
    (wt / ".tdd" / "conductor.pid").write_text("222\nresumed\n")
    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert len(started) == 2, err
    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()))], err
    assert code == 0, err


def test_6717_a_call_on_a_head_whose_codebase_health_event_is_in_the_journal_starts_no_measurement_and_writes_no_event(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "events.jsonl").write_text(json.dumps(dict({"event": "codebase-health"}, **FIGURES)) + "\n")
    started, events = [], []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "git" and "rev-parse" in args and str(wt) in (str(cwd), *args):
            return 0, FIGURES["commit"] + "\n", ""
        if base == "detach-command.sh" and args[0] == "start":
            started.append(args[1])
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append(args[0])
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert (started, events) == ([], []), err
    assert code == 0, err


def test_6717_a_head_no_codebase_health_event_names_is_measured_once_beside_an_earlier_commits_event(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "events.jsonl").write_text(
        json.dumps(dict({"event": "codebase-health"}, **dict(FIGURES, commit="b" * 40))) + "\n")
    started, events = [], []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "git" and "rev-parse" in args and str(wt) in (str(cwd), *args):
            return 0, FIGURES["commit"] + "\n", ""
        if base == "detach-command.sh" and args[0] == "start":
            started.append(args[1])
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        elif base == "event.sh":
            events.append((args[0], sorted(args[1:])))
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert len(started) == 1, err
    assert events == [("codebase-health", sorted("%s=%s" % item for item in FIGURES.items()))], err
    assert code == 0, err


def test_6717_an_untracked_list_git_cannot_give_before_the_measurement_leads_to_no_file_being_removed(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    measure_health = importlib.import_module("veri.measure_health")
    wt = tmp_path / "run-tree"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / "notes.txt").write_text("here before the measurement\n")
    listings = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "git" and "ls-files" in args:
            listings.append(args)
            return (128, "", "fatal: index file corrupt\n") if len(listings) == 1 else (0, "notes.txt\0", "")
        if base == "detach-command.sh" and args[0] == "start":
            (wt / ".tdd" / (args[1] + ".out")).write_text(json.dumps(FIGURES) + "\n")
            (wt / ".tdd" / (args[1] + ".exit")).write_text("0\n")
        return 3 if base == "stop-requested.sh" else 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(measure_health, ["12"], cwd=str(tmp_path))

    assert (wt / "notes.txt").exists(), err
    assert code == 0, err
