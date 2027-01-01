"""conductor_launch.launch hands a cloud root session's scratch directory to the leaf's uid and gid."""
import contextlib
import importlib
import os
import tempfile

import pytest
import test_conductor_launch as launches

hub, launch_run, launching = launches.hub, launches.launch_run, launches.launching
main_tree, signals_restored = launches.main_tree, launches.signals_restored


def handed_to_claude(name, into):
    def claude(line, env, **kwargs):
        into.append(env[name])
        return 0, "", ""

    return claude


def chowns(monkeypatch):
    made = []
    monkeypatch.setattr(os, "chown", lambda path, uid, gid: made.append((path, uid, gid)))
    return made


def test_5922_a_root_cloud_launch_chowns_the_tmpdir_it_hands_conduct_to_1000_1000(launch_run, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    chowned, handed = chowns(monkeypatch), []

    code, _ = launch_run(handed_to_claude("TMPDIR", handed))

    assert (code, chowned) == (0, [(handed[0], 1000, 1000)])


def test_5922_a_root_launch_outside_a_cloud_session_leaves_the_tmpdir_ownership_alone(launch_run, monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    chowned = chowns(monkeypatch)

    code, _ = launch_run()

    assert (code, chowned) == (0, [])


def test_5922_a_cloud_launch_run_as_non_root_leaves_the_tmpdir_ownership_alone(launch_run, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    chowned = chowns(monkeypatch)

    code, _ = launch_run()

    assert (code, chowned) == (0, [])


def test_5922_the_tmpdir_owner_and_setpriv_reuid_both_follow_the_one_cloud_uid_name(
        launch_run, main_tree, monkeypatch, fake_processes, run_cli):
    run_leaf = importlib.import_module("veri.run_leaf")
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    chowned = chowns(monkeypatch)
    launch_run()
    (main_tree / "leaf.prompt").write_text("hello")
    monkeypatch.setenv("HOME", str(main_tree))
    monkeypatch.delenv("NODE_EXTRA_CA_CERTS", raising=False)
    leaf = fake_processes.answers({"setpriv": FileNotFoundError(2, "No such file or directory")})

    run_cli(run_leaf, [str(main_tree / "leaf.prompt")])

    (argv,) = [argv for argv, _ in leaf.seen if argv[0] == "setpriv"]
    given = dict(arg.split("=", 1) for arg in argv if arg.startswith(("--reuid=", "--regid=")))
    assert [(uid, gid) for _, uid, gid in chowned] == [(int(given["--reuid"]), int(given["--regid"]))]


@pytest.mark.parametrize("raised", [None, RuntimeError], ids=["returned", "raised"])
def test_6128_the_baselines_tmpdir_and_what_a_tier_left_in_it_are_gone_once_a_cloud_root_launch_ends(
        launch_run, main_tree, monkeypatch, raised):
    monkeypatch.setattr(tempfile, "tempdir", str(main_tree))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    chowns(monkeypatch)
    made = []

    def claude(line, env, **kwargs):
        made.append(env["VERI_BASELINE_TMPDIR"])
        with open(os.path.join(made[0], "left-by-a-tier"), "w") as left:
            left.write("x")
        if raised:
            raise raised
        return 0, "", ""

    with pytest.raises(raised) if raised else contextlib.nullcontext():
        launch_run(claude)

    assert not os.path.exists(made[0])
