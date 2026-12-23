"""run_conductor.launch hands a cloud root session's scratch directory to the leaf's uid and gid."""
import importlib

from test_run_conductor_launch_env import fake_the_boundaries


def test_5922_a_root_cloud_launch_chowns_the_tmpdir_it_hands_conduct_to_1000_1000(tmp_path, monkeypatch, fake_processes):
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_the_boundaries(run_conductor, tmp_path, monkeypatch, fake_processes)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(run_conductor.os, "geteuid", lambda: 0)
    chowned = []
    monkeypatch.setattr(run_conductor.os, "chown", lambda path, uid, gid: chowned.append((path, uid, gid)))
    handed = []
    monkeypatch.setattr(run_conductor, "conduct", lambda text, issue, env, claim=None, title="": handed.append(env["TMPDIR"]) or 0)
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "conduct", lambda text, issue, env, claim=None, title="": handed.append(env["TMPDIR"]) or 0)

    code = run_conductor.launch(str(tmp_path), "7", None)

    assert (code, chowned) == (0, [(handed[0], 1000, 1000)])


def test_5922_a_root_launch_outside_a_cloud_session_leaves_the_tmpdir_ownership_alone(tmp_path, monkeypatch, fake_processes):
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_the_boundaries(run_conductor, tmp_path, monkeypatch, fake_processes)
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.setattr(run_conductor.os, "geteuid", lambda: 0)
    chowned = []
    monkeypatch.setattr(run_conductor.os, "chown", lambda path, uid, gid: chowned.append((path, uid, gid)))
    monkeypatch.setattr(run_conductor, "conduct", lambda text, issue, env, claim=None, title="": 0)
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "conduct", lambda text, issue, env, claim=None, title="": 0)

    code = run_conductor.launch(str(tmp_path), "7", None)

    assert (code, chowned) == (0, [])


def test_5922_a_cloud_launch_run_as_non_root_leaves_the_tmpdir_ownership_alone(tmp_path, monkeypatch, fake_processes):
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_the_boundaries(run_conductor, tmp_path, monkeypatch, fake_processes)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(run_conductor.os, "geteuid", lambda: 1000)
    chowned = []
    monkeypatch.setattr(run_conductor.os, "chown", lambda path, uid, gid: chowned.append((path, uid, gid)))
    monkeypatch.setattr(run_conductor, "conduct", lambda text, issue, env, claim=None, title="": 0)
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "conduct", lambda text, issue, env, claim=None, title="": 0)

    code = run_conductor.launch(str(tmp_path), "7", None)

    assert (code, chowned) == (0, [])


def test_5922_the_tmpdir_owner_and_setpriv_reuid_both_follow_the_one_cloud_uid_name(tmp_path, monkeypatch, fake_processes):
    run_conductor = importlib.import_module("veri.run_conductor")
    run_leaf = importlib.import_module("veri.run_leaf")
    fake_the_boundaries(run_conductor, tmp_path, monkeypatch, fake_processes)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(run_conductor.os, "geteuid", lambda: 0)
    monkeypatch.setattr(run_leaf, "CLOUD_UID", 4321)
    chowned = []
    monkeypatch.setattr(run_conductor.os, "chown", lambda path, uid, gid: chowned.append((uid, gid)))
    monkeypatch.setattr(run_conductor, "conduct", lambda text, issue, env, claim=None, title="": 0)
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "conduct", lambda text, issue, env, claim=None, title="": 0)

    run_conductor.launch(str(tmp_path), "7", None)
    argv, _ = run_leaf.launch_spec({"PATH": "/usr/bin", "CLAUDE_CODE_REMOTE": "true"}, run_leaf.LeafCommand("claude"),
                                   run_leaf.LeafHost("/tmp/gitcfg", "/opt/bash", "900", euid=0))

    assert (chowned, "--reuid=4321" in argv, "--regid=4321" in argv) == ([(4321, 4321)], True, True)
