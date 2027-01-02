"""In-process case for dispatch.issue_states, the one github read behind dispatch's stall check."""
import importlib
import json

import pytest
from veri import github_issues


@pytest.fixture(autouse=True)
def no_release_of_ready_parks(monkeypatch):
    dispatch = importlib.import_module("veri.dispatch")
    monkeypatch.setattr(dispatch, "release_ready_parks", lambda *args, **kw: [], raising=False)


@pytest.fixture
def graphql_driver(monkeypatch):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")


def test_issue_states_answers_open_and_closed_for_every_named_issue_from_one_github_read_issue_3551(monkeypatch):
    dispatch = importlib.import_module("veri.dispatch")
    reads = []

    def gh_issue_list(*args):
        reads.append(args)
        return json.dumps([{"number": 2517, "state": "CLOSED"}, {"number": 2483, "state": "CLOSED"},
                           {"number": 3551, "state": "OPEN"}])

    monkeypatch.setattr(github_issues, "gh_issue_list", gh_issue_list)

    states = dispatch.issue_states(["2517", "2483", "3551"])

    assert (states, len(reads)) == ({"2517": "CLOSED", "2483": "CLOSED", "3551": "OPEN"}, 1)


def test_issue_states_reads_closed_issues_beyond_the_default_page_and_omits_an_unlisted_one_issue_3551(monkeypatch):
    dispatch = importlib.import_module("veri.dispatch")
    everything = [{"number": n, "state": "OPEN" if n % 2 else "CLOSED"} for n in range(1, 601)]

    def gh_issue_list(*args):
        option = dict(zip(args[::2], args[1::2], strict=True))
        listed = [item for item in everything if option.get("--state", "open") == "all" or item["state"] == "OPEN"]
        return json.dumps(listed[:int(option.get("--limit", "30"))])

    monkeypatch.setattr(github_issues, "gh_issue_list", gh_issue_list)

    states = dispatch.issue_states(["500", "501", "99999"])

    assert states == {"500": "CLOSED", "501": "OPEN"}


class _StopWaiting(Exception):
    pass


@pytest.mark.usefixtures("graphql_driver")
def test_main_waits_out_a_403_secondary_rate_limit_on_the_stall_check_issue_states_read_and_goes_on_issue_3582(
        monkeypatch, capsys, tmp_path):
    import os
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []
    reads = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "list"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(
                argv, 1, "", "HTTP 403: You have exceeded a secondary rate limit. Please wait a few minutes "
                             "before you try again. (https://api.github.com/repos/o/r/issues)\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps([{"number": 7, "state": "OPEN"}]), "")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_main_exits_2_naming_the_issue_body_read_when_a_403_secondary_rate_limit_outlasts_the_retry_budget_issue_3582(
        monkeypatch, capsys, tmp_path):
    import itertools
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    ticks = itertools.count(1000, 100)
    waits = []
    body_reads = []

    def wait():
        waits.append(1)
        if len(waits) > 20:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:2] == ["gh", "api"], argv
        if argv[2] == "rate_limit":
            return subprocess.CompletedProcess(argv, 0, "1000\n", "")
        body_reads.append(argv)
        return subprocess.CompletedProcess(
            argv, 1, "", "HTTP 403: You have exceeded a secondary rate limit. Please wait a few minutes "
                         "before you try again. (https://api.github.com/repos/o/r/issues/12)\n")

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.watch_runs.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dispatch, "clock", lambda: next(ticks), raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "run_pr_paths", lambda: {}, raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, "issue 12's body" in capsys.readouterr().err) == (2, True)


@pytest.mark.usefixtures("graphql_driver")
def test_main_waits_out_a_403_marked_only_by_a_retry_after_header_on_the_stall_check_issue_states_read_and_goes_on_issue_3582(
        monkeypatch, capsys, tmp_path):
    import os
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []
    reads = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "list"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 403: Forbidden (https://api.github.com/repos/o/r/issues)\nretry-after: 30\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps([{"number": 7, "state": "OPEN"}]), "")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


@pytest.mark.usefixtures("graphql_driver")
def test_main_waits_out_a_403_marked_only_by_a_mixed_case_retry_after_header_on_the_stall_check_issue_states_read_and_goes_on_issue_3582(
        monkeypatch, capsys, tmp_path):
    import os
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []
    reads = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "list"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 403: Forbidden (https://api.github.com/repos/o/r/issues)\nRetry-After: 30\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps([{"number": 7, "state": "OPEN"}]), "")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


@pytest.mark.usefixtures("graphql_driver")
def test_main_waits_out_a_429_marked_only_by_a_retry_after_header_on_the_stall_check_issue_states_read_and_goes_on_issue_3582(
        monkeypatch, capsys, tmp_path):
    import os
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []
    reads = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "list"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 429: Too Many Requests (https://api.github.com/repos/o/r/issues)\nretry-after: 30\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps([{"number": 7, "state": "OPEN"}]), "")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


@pytest.mark.usefixtures("graphql_driver")
def test_main_waits_out_a_403_marked_only_by_an_x_ratelimit_remaining_zero_header_on_the_stall_check_issue_states_read_and_goes_on_issue_3582(
        monkeypatch, capsys, tmp_path):
    import os
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []
    reads = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "list"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 403: Forbidden (https://api.github.com/repos/o/r/issues)\nx-ratelimit-remaining: 0\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps([{"number": 7, "state": "OPEN"}]), "")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


@pytest.mark.usefixtures("graphql_driver")
def test_main_waits_out_a_429_marked_only_by_an_x_ratelimit_remaining_zero_header_on_the_stall_check_issue_states_read_and_goes_on_issue_3582(
        monkeypatch, capsys, tmp_path):
    import os
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    tdd = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / "restart-pending").write_text("")
    events = tdd / "events.jsonl"
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    lives = [["7"], []]
    ticks = [1000, 1000, 1000, 1003]
    waits = []
    reads = []

    def wait():
        waits.append(1)
        if len(waits) > 8:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "list"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 429: Too Many Requests (https://api.github.com/repos/o/r/issues)\nx-ratelimit-remaining: 0\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps([{"number": 7, "state": "OPEN"}]), "")

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, capsys.readouterr().out) == (0, "stalled 7\n")


def test_issue_paths_waits_out_a_403_secondary_rate_limit_on_a_graphql_issue_body_read_and_goes_on_issue_3582(
        monkeypatch):
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    reads = []

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "view"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(
                argv, 1, "", "HTTP 403: You have exceeded a secondary rate limit. Please wait a few minutes "
                             "before you try again. (https://api.github.com/graphql)\n")
        return subprocess.CompletedProcess(argv, 0, "touches `skills/tdd/a.py`\n", "")

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)

    try:
        paths = dispatch.issue_paths("12")
    except dispatch.watch_runs.QueueUnreadable as failure:
        paths = str(failure)

    assert paths == ["skills/tdd/a.py"]


def test_issue_paths_waits_out_a_403_secondary_rate_limit_on_a_rest_issue_body_read_and_goes_on_issue_3582(
        monkeypatch):
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    reads = []

    def run(argv, *args, **kw):
        assert argv[:2] == ["gh", "api"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(
                argv, 1, "", "HTTP 403: You have exceeded a secondary rate limit. Please wait a few minutes "
                             "before you try again. (https://api.github.com/repos/o/r/issues/12)\n")
        return subprocess.CompletedProcess(argv, 0, json.dumps({"body": "touches `skills/tdd/a.py`"}), "")

    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)

    try:
        paths = dispatch.issue_paths("12")
    except dispatch.watch_runs.QueueUnreadable as failure:
        paths = str(failure)

    assert paths == ["skills/tdd/a.py"]


def test_issue_paths_waits_out_a_429_marked_only_by_retry_after_on_a_graphql_issue_body_read_and_goes_on_issue_3582(
        monkeypatch):
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    reads = []

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "view"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 429\nretry-after: 30\n")
        return subprocess.CompletedProcess(argv, 0, "touches `skills/tdd/a.py`\n", "")

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)

    try:
        paths = dispatch.issue_paths("12")
    except dispatch.watch_runs.QueueUnreadable as failure:
        paths = str(failure)

    assert paths == ["skills/tdd/a.py"]


def test_issue_paths_waits_out_a_403_marked_only_by_x_ratelimit_remaining_zero_on_a_graphql_issue_body_read_and_goes_on_issue_3582(
        monkeypatch):
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    reads = []

    def run(argv, *args, **kw):
        assert argv[:3] == ["gh", "issue", "view"], argv
        reads.append(argv)
        if len(reads) <= 2:
            return subprocess.CompletedProcess(argv, 1, "", "HTTP 403\nx-ratelimit-remaining: 0\n")
        return subprocess.CompletedProcess(argv, 0, "touches `skills/tdd/a.py`\n", "")

    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", lambda seconds: None)

    try:
        paths = dispatch.issue_paths("12")
    except dispatch.watch_runs.QueueUnreadable as failure:
        paths = str(failure)

    assert paths == ["skills/tdd/a.py"]


def test_main_exits_2_on_the_first_issue_body_read_with_no_sleep_when_a_403_carries_only_a_permissions_message_issue_3582(
        monkeypatch, capsys, tmp_path):
    import itertools
    import subprocess
    dispatch = importlib.import_module("veri.dispatch")
    ticks = itertools.count(1000, 100)
    waits = []
    sleeps = []
    body_reads = []

    def wait():
        waits.append(1)
        if len(waits) > 20:
            raise _StopWaiting

    def run(argv, *args, **kw):
        assert argv[:2] == ["gh", "api"], argv
        if argv[2] == "rate_limit":
            return subprocess.CompletedProcess(argv, 0, "1000\n", "")
        body_reads.append(argv)
        return subprocess.CompletedProcess(
            argv, 1, "", "HTTP 403: Resource not accessible by integration "
                         "(https://api.github.com/repos/o/r/issues/12)\n")

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.watch_runs.github.subprocess, "run", run)
    monkeypatch.setattr(dispatch.github.time, "sleep", sleeps.append)
    monkeypatch.setattr(dispatch, "clock", lambda: next(ticks), raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "run_pr_paths", lambda: {}, raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = "looping"

    assert (code, len(body_reads), sleeps, waits) == (2, 1, [], [])
