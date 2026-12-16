"""fused.launch of a leaf whose name the worktree's `.tdd/leaf.owner` names waits for that owner's process to exit."""
import importlib
import os
import time

import pytest


def test_5595_a_same_name_relaunch_whose_owner_process_outlives_the_wait_stops_with_exit_2_and_keeps_the_leafs_files(
        tmp_path, monkeypatch):
    fused = importlib.import_module("veri.fused")
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "leaf.owner").write_text("%d verify-trace-rows\n" % os.getpid())
    (tdd / "verify-trace-rows.exit").write_text("0\n")
    (tdd / "verify-trace-rows.pid").write_text("%d\n" % os.getpid())
    (tdd / "verify-trace-rows.out").write_text("an answer with no verdict\n")
    before = {p.name: p.read_text() for p in tdd.iterdir()}
    calls = []

    def fake_call(name, *args, **kw):
        calls.append(os.path.basename(name))
        return (3, "", "") if name.endswith("stop-requested.sh") else (0, "", "")

    now = [0.0]

    def clock():
        now[0] += 10_000
        return now[0]
    monkeypatch.setattr(fused, "call", fake_call)
    monkeypatch.setattr(time, "monotonic", clock)
    monkeypatch.setattr(time, "time", clock)
    monkeypatch.setattr(time, "sleep", lambda seconds: now.__setitem__(0, now[0] + 10_000))

    with pytest.raises(fused.Stop) as stop:
        fused.launch("1", str(tmp_path), "verify-trace-rows", "build-verify-prompt.sh", env={}, out="o", err="e")

    assert stop.value.code == 2
    assert "verify-trace-rows" in stop.value.what and str(os.getpid()) in stop.value.what
    assert "detach-leaf.sh" not in calls
    assert {p.name: p.read_text() for p in tdd.iterdir()} == before


def test_5595_a_same_name_relaunch_waits_for_the_owner_process_to_exit_then_clears_the_files_and_launches(
        tmp_path, monkeypatch):
    fused = importlib.import_module("veri.fused")
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    owner = os.getpid()
    (tdd / "leaf.owner").write_text("%d verify-trace-rows\n" % owner)
    (tdd / "verify-trace-rows.exit").write_text("0\n")
    (tdd / "verify-trace-rows.pid").write_text("%d\n" % owner)
    calls = []
    seen_at_launch = []

    def fake_call(name, *args, **kw):
        calls.append(os.path.basename(name))
        if name.endswith("detach-leaf.sh"):
            seen_at_launch.extend(sorted(p.name for p in tdd.iterdir()))
        return (3, "", "") if name.endswith("stop-requested.sh") else (0, "", "")

    now = [0.0]
    probes = []
    real_kill = os.kill

    def kill(pid, sig):
        if pid != owner:
            return real_kill(pid, sig)
        probes.append(now[0])
        if len(probes) > 3:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(fused, "call", fake_call)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "sleep", lambda seconds: now.__setitem__(0, now[0] + 1.0))

    fused.launch("1", str(tmp_path), "verify-trace-rows", "build-verify-prompt.sh", env={}, out="o", err="e")

    assert calls[-1] == "detach-leaf.sh"
    assert seen_at_launch == ["leaf.owner"]
    assert len(probes) > 3


def test_5595_a_same_name_relaunch_over_a_live_owner_with_no_exit_file_is_refused_at_once_without_waiting(
        tmp_path, monkeypatch):
    fused = importlib.import_module("veri.fused")
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "leaf.owner").write_text("%d verify-trace-rows\n" % os.getpid())
    (tdd / "verify-trace-rows.pid").write_text("%d\n" % os.getpid())
    before = {p.name: p.read_text() for p in tdd.iterdir()}
    calls = []
    slept = []

    def fake_call(name, *args, **kw):
        calls.append(os.path.basename(name))
        return (3, "", "") if name.endswith("stop-requested.sh") else (0, "", "")

    monkeypatch.setattr(fused, "call", fake_call)
    monkeypatch.setattr(time, "sleep", lambda seconds: slept.append(seconds))

    with pytest.raises(fused.Stop) as stop:
        fused.launch("1", str(tmp_path), "verify-trace-rows", "build-verify-prompt.sh", env={}, out="o", err="e")

    assert stop.value.code == 2
    assert "verify-trace-rows" in stop.value.what and str(os.getpid()) in stop.value.what
    assert slept == []
    assert "detach-leaf.sh" not in calls
    assert {p.name: p.read_text() for p in tdd.iterdir()} == before
