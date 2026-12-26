"""In-process cases for veri/gh_calls.py, the module gh-calls.sh is a shim over."""
import importlib
import json
import time

import pytest


@pytest.mark.parametrize("argv", [["--minutes"], ["--minutes", "0"], ["--minutes", "1.5"], ["--minutes", "soon"], ["--hours"]],
                         ids=["no_value", "zero", "fraction", "word", "unknown_argument"])
def test_6311_a_bad_argument_prints_the_usage_line_to_stderr_and_exits_2(tmp_path, run_cli, argv):
    code, out, err = run_cli(importlib.import_module("veri.gh_calls"), argv, cwd=tmp_path)

    assert (code, out) == (2, "")
    assert "usage: gh-calls.sh [--minutes <n>]" in err


def test_6311_with_no_argument_the_last_line_is_the_accounts_used_limit_and_utc_reset_time(tmp_path, run_cli, fake_processes, monkeypatch):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    noted = {"ts": 1767227370, "issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(json.dumps(noted) + "\n")

    try:
        with monkeypatch.context() as clock:
            clock.setenv("TZ", "Etc/GMT-14")
            time.tzset()
            clock.setattr(time, "time", lambda: 1767227400.0)
            code, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)
    finally:
        time.tzset()

    last = out.rstrip("\n").split("\n")[-1]
    assert (code, [part for part in ("1234", "5000", "01:23") if part not in last]) == (0, []), last


def test_6311_when_gh_api_rate_limit_gives_no_answer_the_last_line_says_the_figure_could_not_be_read_and_exits_0(
        tmp_path, run_cli, fake_processes, monkeypatch):
    fake_processes.answers({"gh api rate_limit": (1, "", "error connecting to api.github.com\n")})
    noted = {"ts": 1767227370, "issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(json.dumps(noted) + "\n")
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    code, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    last = out.rstrip("\n").split("\n")[-1]
    assert (code, "could not be read" in last) == (0, True), last


def test_6311_with_no_argument_the_first_line_counts_the_calls_noted_in_the_last_60_minutes_and_exits_0(
        tmp_path, run_cli, fake_processes, monkeypatch):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    noted = {"issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    (tmp_path / "gh-calls").mkdir()
    for date, stamps in {"2025-12-31": [1767222000, 1767224700], "2026-01-01": [1767227370]}.items():
        lines = "".join(json.dumps({"ts": ts, **noted}) + "\n" for ts in stamps)
        (tmp_path / "gh-calls" / (date + ".jsonl")).write_text(lines)
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    code, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    first = out.split("\n")[0]
    assert (code, first.split()[:1]) == (0, ["2"]), first


@pytest.mark.parametrize("body", ["", "<html>Bad gateway</html>\n"], ids=["empty", "non_json"])
def test_6311_when_gh_api_rate_limit_exits_0_without_json_the_last_line_says_the_figure_could_not_be_read_and_exits_0(
        tmp_path, run_cli, fake_processes, monkeypatch, body):
    fake_processes.answers({"gh api rate_limit": (0, body, "")})
    noted = {"ts": 1767227370, "issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(json.dumps(noted) + "\n")
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    code, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    last = out.rstrip("\n").split("\n")[-1]
    assert (code, "could not be read" in last) == (0, True), last


@pytest.mark.parametrize("stamps", [None, [1767222000]], ids=["no_directory", "only_older_lines"])
def test_6311_with_no_call_noted_in_the_last_60_minutes_it_says_so_on_stderr_prints_nothing_on_stdout_and_exits_3(
        tmp_path, run_cli, fake_processes, monkeypatch, stamps):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    noted = {"issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    if stamps:
        (tmp_path / "gh-calls").mkdir()
        (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text("".join(json.dumps({"ts": ts, **noted}) + "\n" for ts in stamps))
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    code, out, err = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    assert (code, out, "call" in err) == (3, "", True), err


def test_6311_minutes_n_makes_the_first_line_count_the_calls_noted_in_the_last_n_minutes(
        tmp_path, run_cli, fake_processes, monkeypatch):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    noted = {"issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    (tmp_path / "gh-calls").mkdir()
    for date, stamps in {"2025-12-31": [1767221400, 1767222900], "2026-01-01": [1767227370]}.items():
        lines = "".join(json.dumps({"ts": ts, **noted}) + "\n" for ts in stamps)
        (tmp_path / "gh-calls" / (date + ".jsonl")).write_text(lines)
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    _, out, _ = run_cli(importlib.import_module("veri.gh_calls"), ["--minutes", "90"], cwd=tmp_path)

    first = out.split("\n")[0]
    assert first.split()[:1] == ["2"], first


def test_6311_a_cut_off_line_and_an_empty_line_are_left_out_of_the_count_and_it_exits_0(
        tmp_path, run_cli, fake_processes, monkeypatch):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    noted = {"ts": 1767227370, "issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    whole = json.dumps(noted) + "\n"
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(whole + '{"ts": 1767227\n' + "\n" + whole)
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    code, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    first = out.split("\n")[0]
    assert (code, first.split()[:1]) == (0, ["2"]), first


def test_6311_a_json_line_that_is_no_object_with_a_ts_is_left_out_of_the_count_and_it_exits_0(
        tmp_path, run_cli, fake_processes, monkeypatch):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    noted = {"ts": 1767227370, "issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 0}
    whole = json.dumps(noted) + "\n"
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(whole + "{}\n" + "5\n" + whole)
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    code, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    first = out.split("\n")[0]
    assert (code, first.split()[:1]) == (0, ["2"]), first


def test_6311_after_the_total_each_kind_of_call_has_a_line_with_its_count_largest_first_equal_counts_in_name_order(
        tmp_path, run_cli, fake_processes, monkeypatch):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    issue = "repos/{owner}/{repo}/issues/{n}"
    calls = [("GET", "rate_limit"), ("PATCH", issue), ("GET", issue), ("", "pr view"),
             ("PATCH", issue), ("", "pr view"), ("GET", issue), ("", "pr view")]
    noted = {"ts": 1767227370, "issue": "", "script": "probe.py", "exit": 0}
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(
        "".join(json.dumps({**noted, "method": method, "path": path}) + "\n" for method, path in calls))
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    _, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    expected = [("pr view", 3), ("GET " + issue, 2), ("PATCH " + issue, 2), ("GET rate_limit", 1)]
    lines = out.splitlines()[1:1 + len(expected)]
    shown = [(kind, str(count) in line.replace(kind, "").split())
             for (kind, count), line in zip(expected, lines, strict=False) if kind in line]
    assert shown == [(kind, True) for kind, _ in expected], out


def test_6311_after_the_kinds_each_script_has_a_line_with_its_count_largest_first_equal_counts_in_name_order(
        tmp_path, run_cli, fake_processes, monkeypatch):
    core = {"limit": 5000, "used": 1234, "remaining": 3766, "reset": 1767230625}
    fake_processes.answers({"gh api rate_limit": (0, json.dumps({"resources": {"core": core}, "rate": core}), "")})
    scripts = ["probe-d.py", "probe-b.sh", "probe-c.py", "probe-a.py", "probe-c.py", "probe-b.sh", "probe-a.py", "probe-c.py"]
    noted = {"ts": 1767227370, "issue": "", "method": "GET", "path": "rate_limit", "exit": 0}
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(
        "".join(json.dumps({**noted, "script": script}) + "\n" for script in scripts))
    monkeypatch.setattr(time, "time", lambda: 1767227400.0)

    _, out, _ = run_cli(importlib.import_module("veri.gh_calls"), [], cwd=tmp_path)

    expected = [("probe-c.py", 3), ("probe-a.py", 2), ("probe-b.sh", 2), ("probe-d.py", 1)]
    lines = out.splitlines()[2:2 + len(expected)]
    shown = [(script, str(count) in line.replace(script, "").split())
             for (script, count), line in zip(expected, lines, strict=False) if script in line]
    assert shown == [(script, True) for script, _ in expected], out
