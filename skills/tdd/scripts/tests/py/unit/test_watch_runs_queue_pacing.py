"""In-process cases for veri/watch_runs.py: when it reads the queue, across rate limits and transient failures."""
import importlib
import json

import pytest
from watch_runs_support import real_conductor_processes  # noqa: F401


@pytest.fixture
def watch_runs():
    return importlib.import_module("veri.watch_runs")


@pytest.fixture
def fake_time(monkeypatch, watch_runs):
    """Installs a fake `time` over watch_runs and returns its clock and the function moving it."""
    def install(epoch=1_000_000, sleep_advances=False):
        now = [0]

        def advance(seconds):
            now[0] += seconds

        monkeypatch.setattr(watch_runs, "time", type("T", (), {
            "time": staticmethod(lambda: epoch + now[0]), "monotonic": staticmethod(lambda: float(now[0])),
            "sleep": staticmethod(advance if sleep_advances else lambda s: None)}))
        return now, advance

    return install


def test_main_with_target_waits_for_the_rate_limit_reset_without_a_gh_call_then_resumes_reading_the_queue_2958(
        monkeypatch, capsys, watch_runs, fake_processes, fake_time):
    epoch = 1_000_000
    reset = epoch + 32
    now, _ = fake_time(epoch)
    reads = []
    gh_calls = []
    ticks = []

    def gh(line, **kwargs):
        argv = fake.argvs[-1]
        gh_calls.append((now[0], list(argv)))
        body = str(reset) if "--jq" in argv else json.dumps(
            {"resources": {"core": {"remaining": 0, "reset": reset}}})
        return 0, body + "\n", ""

    def solvable():
        reads.append(now[0])
        if epoch + now[0] < reset:
            raise watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")
        return ["12"]

    fake = fake_processes.answers({"gh ": gh})

    def wait():
        now[0] += 2
        if now[0] > 200:
            raise RuntimeError("never printed slot-free")

    def live():
        ticks.append(now[0])
        return ["5"]

    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", live)

    code = watch_runs.main(["--target", "2"])

    after_refusal = [t for t in reads[1:]] + [t for t, argv in gh_calls if "rate_limit" not in argv]
    assert (code, capsys.readouterr().out) == (0, "slot-free 1/2 next 12\n")
    assert all(epoch + t >= reset for t in after_refusal) and len(reads) == 2
    assert [b - a for a, b in zip(ticks[1:], ticks[2:], strict=False)] == [2] * (len(ticks) - 2)


def test_main_with_target_waits_for_the_rate_limit_reset_after_an_http_429_refusal_as_after_a_403_2958(
        monkeypatch, capsys, watch_runs, fake_processes, fake_time):
    epoch = 1_000_000
    reset = epoch + 32
    now, _ = fake_time(epoch)
    reads = []

    def solvable():
        reads.append(now[0])
        if epoch + now[0] < reset:
            raise watch_runs.QueueUnreadable("gh: Too many requests: API rate limit exceeded (HTTP 429)\n")
        return ["12"]

    fake_processes.answers({"gh ": (0, str(reset) + "\n", "")})

    def wait():
        now[0] += 2
        if now[0] > 200:
            raise RuntimeError("never printed slot-free")

    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out) == (0, "slot-free 1/2 next 12\n")
    assert len(reads) == 2 and epoch + reads[1] >= reset


def test_main_with_target_exits_2_naming_the_rate_limit_and_the_missing_reset_when_no_reset_time_can_be_obtained_2958(
        monkeypatch, capsys, watch_runs, fake_processes):
    def solvable():
        raise watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")

    fake_processes.answers({"gh ": (1, "", "gh: unreachable\n")})
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", lambda: None)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])

    code = watch_runs.main(["--target", "2"])

    out, err = capsys.readouterr()
    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1 and "rate limit" in err.lower() and "reset" in err.lower()
    assert "HTTP 403" not in err and "user ID" not in err


def test_main_with_target_and_max_wait_exits_2_at_once_naming_the_rate_limit_and_reset_when_the_reset_lies_beyond_the_deadline_2958(
        monkeypatch, capsys, watch_runs, fake_processes, fake_time):
    epoch = 1_000_000
    reset = epoch + 300
    now, _ = fake_time(epoch)

    fake_processes.answers({"gh ": (0, str(reset) + "\n", "")})

    def solvable():
        raise watch_runs.QueueUnreadable("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n")

    def wait():
        now[0] += 2
        if now[0] > 200:
            raise RuntimeError("never exited")

    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])

    code = watch_runs.main(["--target", "2", "--max-wait", "10"])

    out, err = capsys.readouterr()
    assert (code, out, now[0]) == (2, "", 2)
    assert len(err.splitlines()) == 1 and "rate limit" in err.lower() and str(reset) in err
    assert "HTTP 403" not in err and "user ID" not in err


def test_main_with_target_below_it_and_nothing_solvable_reads_the_queue_at_most_once_a_minute_while_checking_processes_every_2_seconds_2958(
        monkeypatch, capsys, watch_runs, fake_time):
    now, _ = fake_time()
    reads = []
    checks = []

    def wait():
        now[0] += 2

    def live():
        checks.append(now[0])
        return ["5"]

    def solvable():
        reads.append(now[0])
        return []

    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", live)
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2", "--max-wait", "600"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")
    assert [b - a for a, b in zip(checks[1:], checks[2:], strict=False)] == [2] * (len(checks) - 2) and len(checks) > 290
    assert all(b - a >= 60 for a, b in zip(reads, reads[1:], strict=False)) and len(reads) <= 11


def test_main_with_target_reads_the_queue_at_most_once_per_the_interval_VERI_WATCH_QUEUE_INTERVAL_sets_2958(
        monkeypatch, capsys, watch_runs, fake_time):
    monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", "120")
    now, _ = fake_time()
    reads = []

    def wait():
        now[0] += 2

    def solvable():
        reads.append(now[0])
        return []

    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2", "--max-wait", "600"])

    assert (code, capsys.readouterr().out) == (3, "timeout\n")
    assert all(b - a >= 120 for a, b in zip(reads, reads[1:], strict=False)) and len(reads) <= 6


def test_main_exits_2_naming_VERI_WATCH_QUEUE_INTERVAL_before_any_listing_or_queue_read_when_it_is_not_a_whole_number_of_at_least_1_2958(
        monkeypatch, capsys, watch_runs):
    calls = []
    now = [0.0]

    def wait():
        calls.append("wait")
        now[0] += 4

    monkeypatch.setattr(watch_runs, "live_conductors", lambda: calls.append("live") or [])
    monkeypatch.setattr(watch_runs, "solvable_issues", lambda: calls.append("read") or [])
    monkeypatch.setattr(watch_runs, "clock", lambda: now[0], raising=False)
    monkeypatch.setattr(watch_runs, "wait", wait)

    outcomes = []
    for value in ("0", "-1", "abc", "", "1.5", "60s"):
        monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", value)
        calls.clear()
        now[0] = 0.0
        try:
            code = watch_runs.main(["--target", "2", "--max-wait", "10"])
        except ValueError:
            code = "raised"
        captured = capsys.readouterr()
        outcomes.append((value, code, captured.out, "VERI_WATCH_QUEUE_INTERVAL" in captured.err, calls[:]))

    assert outcomes == [(value, 2, "", True, []) for value, *_ in outcomes]


def test_main_with_target_waits_the_interval_before_the_next_queue_read_when_the_reported_reset_is_already_past_2958(
        monkeypatch, capsys, watch_runs, fake_time):
    epoch = 1_000_000
    now, _ = fake_time(epoch)
    reads = []

    def wait():
        now[0] += 2
        if now[0] > 300:
            raise StopIteration

    def solvable():
        reads.append(now[0])
        raise watch_runs.QueueUnreadable("gh: API rate limit exceeded (HTTP 403)\n")

    monkeypatch.setattr(watch_runs.github, "rate_limit_reset", lambda run: epoch - 100)
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    with pytest.raises(StopIteration):
        watch_runs.main(["--target", "2", "--max-wait", "100000"])

    assert len(reads) >= 2 and all(b - a >= 60 for a, b in zip(reads, reads[1:], strict=False))


def test_5448_main_with_target_reads_the_queue_again_after_a_bounded_pause_when_one_read_fails_transiently(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def wait():
        advance(2)
        if now[0] > 600:
            raise RuntimeError("never printed slot-free")

    def solvable():
        reads.append(now[0])
        if len(reads) == 1:
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        return ["12"]

    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 2)
    assert 0 < reads[1] - reads[0] <= 300


def test_5448_main_with_target_exits_2_with_the_failure_line_when_the_queue_read_keeps_failing_transiently(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    line = "read tcp: read: connection reset by peer\n"

    def solvable():
        if now[0] < 3600:
            raise watch_runs.QueueUnreadable(line)
        return ["12"]

    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err) == (2, "", line)


def test_5448_main_with_target_exits_2_once_a_transient_failure_outlasts_VERI_DISPATCH_TRANSIENT_BOUND(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    line = "read tcp: read: connection reset by peer\n"

    def solvable():
        if now[0] < 200:
            raise watch_runs.QueueUnreadable(line)
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err) == (2, "", line)


def test_5448_main_with_target_does_not_count_a_rate_limit_pause_toward_the_transient_bound(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def wait():
        advance(2)
        if now[0] > 600:
            raise RuntimeError("never printed slot-free")

    def solvable():
        reads.append(now[0])
        if len(reads) == 1:
            raise watch_runs.QueueUnreadable("gh: API rate limit exceeded (HTTP 403)\n")
        if len(reads) == 2:
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs.github, "rate_limit_reset", lambda run: 1_000_100)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 3)
    assert reads[1] - reads[0] > 30
    assert 0 < reads[2] - reads[1] <= 300


def test_5448_main_with_target_keeps_watching_on_a_transient_failure_after_a_rate_limit_pause_that_follows_one(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def wait():
        advance(2)
        if now[0] > 600:
            raise RuntimeError("never printed slot-free")

    def solvable():
        reads.append(now[0])
        if len(reads) in (1, 3):
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        if len(reads) == 2:
            raise watch_runs.QueueUnreadable("gh: API rate limit exceeded (HTTP 403)\n")
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setattr(watch_runs, "wait", wait)
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)
    monkeypatch.setattr(watch_runs.github, "rate_limit_reset", lambda run: 1_000_100)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 4)
    assert reads[2] - reads[1] > 30


def test_5448_main_with_target_restarts_the_transient_bound_after_a_successful_queue_read(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def solvable():
        reads.append(now[0])
        if len(reads) == 11:
            return []
        if len(reads) == 22:
            return ["12"]
        raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", "1")
    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    assert (code, capsys.readouterr().out, len(reads)) == (0, "slot-free 1/2 next 12\n", 22)
    assert reads[9] - reads[0] < 30 and reads[20] - reads[11] < 30 < reads[20] - reads[0]


def test_5448_main_with_target_exits_2_at_once_without_a_second_queue_read_when_the_read_is_refused(
        monkeypatch, capsys, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []
    line = "gh: HTTP 404: Not Found (https://api.github.com/repos/o/r/pulls)\n"

    def solvable():
        reads.append(now[0])
        if len(reads) == 1:
            raise watch_runs.QueueUnreadable(line)
        return ["12"]

    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", lambda: ["5"])
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err, len(reads)) == (2, "", line, 1)


def test_5448_main_with_target_reads_the_queue_again_after_a_transient_failure_that_follows_a_no_read_stretch_longer_than_the_bound(
        monkeypatch, capsys, tmp_path, watch_runs, fake_time):
    now, advance = fake_time(sleep_advances=True)
    reads = []

    def live():
        return ["5", "6"] if 3 <= now[0] < 500 else ["5"]

    def solvable():
        reads.append(now[0])
        if len(reads) < 3:
            raise watch_runs.QueueUnreadable("read tcp: read: connection reset by peer\n")
        return ["12"]

    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "30")
    monkeypatch.setenv("VERI_WATCH_QUEUE_INTERVAL", "1")
    monkeypatch.setattr(watch_runs, "wait", lambda: advance(2))
    monkeypatch.setattr(watch_runs, "live_conductors", live)
    monkeypatch.setattr(watch_runs.run_dir, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(watch_runs, "run_state", lambda issue: "running")
    monkeypatch.setattr(watch_runs, "solvable_issues", solvable)

    code = watch_runs.main(["--target", "2"])

    captured = capsys.readouterr()
    assert (code, captured.out, captured.err, len(reads)) == (0, "slot-free 1/2 next 12\n", "", 3)
    assert reads[1] - reads[0] > 30
