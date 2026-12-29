"""In-process cases for veri/awake_clock.py."""
import importlib
import time


def test_6584_awake_seconds_reads_clock_uptime_raw_and_not_clock_monotonic_where_time_has_both(monkeypatch):
    monkeypatch.delenv("VERI_AWAKE_CLOCK", raising=False)
    monkeypatch.setattr(time, "CLOCK_UPTIME_RAW", "uptime-raw", raising=False)
    monkeypatch.setattr(time, "CLOCK_MONOTONIC", "monotonic")
    monkeypatch.setattr(time, "clock_gettime", {"uptime-raw": 111.9, "monotonic": 222.9}.__getitem__)

    awake_clock = importlib.import_module("veri.awake_clock")

    assert awake_clock.awake_seconds() == 111
