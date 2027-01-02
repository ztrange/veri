"""In-process cases for veri/restart_conductor.py: the environment a relaunched conductor gets."""
import contextlib
import importlib
import os
import tempfile

import pytest
from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


def launched_envs(fake):
    """The environment each faked launch ran with: its env kwarg, else the watcher's own."""
    return [os.environ if kwargs.get("env") is None else kwargs["env"] for _, kwargs in fake.seen]


def test_3402_a_veri_value_in_the_watchers_environment_but_not_in_the_launch_record_is_absent_from_the_relaunched_process(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd" / "issue-7-launch-env").write_text("VERI_STEP_GROWTH=18\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.setenv("VERI_REFACTOR_BUDGET", "99")
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get("VERI_STEP_GROWTH"), seen.get("VERI_REFACTOR_BUDGET")) for seen in launched_envs(fake)]

    assert launched == [("18", None)]


def test_3402_a_launch_record_line_with_no_equals_sign_is_ignored_and_the_lines_around_it_still_reach_the_relaunched_process(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd" / "issue-7-launch-env").write_text("VERI_STEP_GROWTH=18\nVERI_STRAY_LINE\nVERI_REFACTOR_BUDGET=3\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get("VERI_STEP_GROWTH"), seen.get("VERI_REFACTOR_BUDGET"), "VERI_STRAY_LINE" in seen) for seen in launched_envs(fake)]

    assert launched == [("18", "3", False)]


def test_3402_a_relaunched_conductor_keeps_the_watchers_non_veri_environment(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd" / "issue-7-launch-env").write_text("VERI_STEP_GROWTH=18\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.setenv("PATH", "/watcher/bin:/usr/bin")
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get("PATH"), seen.get("VERI_STEP_GROWTH")) for seen in launched_envs(fake)]

    assert launched == [("/watcher/bin:/usr/bin", "18")]


@pytest.mark.parametrize("word", ["TOKEN", "KEY", "SECRET", "PASSWORD"])
def test_6021_a_credential_shaped_veri_name_reaches_the_relaunched_process_from_the_watchers_environment_never_from_the_launch_record(tmp_path, monkeypatch, fake_processes, word):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    own, recorded_only = f"VERI_OAUTH_{word}", f"VERI_STALE_{word}"
    (main / ".tdd" / "issue-7-launch-env").write_text(f"{own}=stale\n{recorded_only}=stale\n")
    fake = fake_processes.answers({"": (0, "", "")})

    monkeypatch.setenv(own, "x")
    monkeypatch.delenv(recorded_only, raising=False)
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [(seen.get(own), seen.get(recorded_only)) for seen in launched_envs(fake)]

    assert launched == [("x", None)]


def test_6021_every_tunable_the_launch_record_holds_reaches_the_relaunched_process_with_its_recorded_value(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    recorded = {"VERI_HEARTBEAT": "11", "VERI_MODEL": "sonnet", "VERI_REFACTOR_BUDGET": "3",
                "VERI_REPLAN_BUDGET": "4", "VERI_TIMEOUT": "1234"}
    (main / ".tdd" / "issue-7-launch-env").write_text("".join(f"{name}={value}\n" for name, value in recorded.items()))
    fake = fake_processes.answers({"": (0, "", "")})

    for name in recorded:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERI_TIMEOUT", "99")
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    launched = [{name: seen.get(name) for name in recorded} for seen in launched_envs(fake)]

    assert launched == [recorded]


def test_6021_a_resume_that_prints_the_launch_env_file_leaves_the_restarters_oauth_token_out_of_the_conductor_log(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text("procedure\n")
    record = main / ".tdd" / "issue-7-launch-env"
    marker = "marker-oauth-6021"
    record.write_text(f"VERI_OAUTH_TOKEN={marker}\nVERI_REPLAN_BUDGET=4\n")

    def resuming_conductor_cats_the_record(text, issue, env, claim=None, title=""):
        print(record.read_text(), end="")
        return 0

    def resume(line, stdout=None, env=None, **kwargs):
        with monkeypatch.context() as launched:
            launched.setattr(os, "environ", dict(env))
            launched.chdir(main)
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stdout):
                conductor_launch.launch(str(skill), "7", None)
        return 0, "", ""

    fake_processes.answers({"detach-leaf": resume})
    monkeypatch.setattr(conductor_launch.github, "gh_issue_view", lambda issue, field: "")
    monkeypatch.setattr(conductor_launch.pinned_scripts, "cloud_root", lambda: False)
    monkeypatch.setattr(conductor_launch, "conduct", resuming_conductor_cats_the_record)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("VERI_OAUTH_TOKEN", marker)
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    lines = (main / ".tdd" / "conductor-7.log").read_text().splitlines()

    assert ([line for line in lines if marker in line], "VERI_REPLAN_BUDGET=4" in lines) == ([], True)


def test_6021_a_relaunch_keeps_the_settings_veri_reads_outside_the_tunables_table(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    run_pins = importlib.import_module("veri.run_pins")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    (main / ".tdd").mkdir(exist_ok=True)
    launched_with = {"VERI_LEAF_TOOLS": "Read,Grep", "VERI_EVENT_STRICT": "1", "VERI_SKILL_REF": "origin/next"}
    run_pins.write_launch_env(str(main), "7", launched_with)
    fake = fake_processes.answers({"": (0, "", "")})

    for name in launched_with:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")

    relaunched = [{name: seen.get(name) for name in launched_with} for seen in launched_envs(fake)]

    assert relaunched == [launched_with]


def test_6438_a_relaunch_hands_run_conductor_veri_new_skill_0_when_the_restarters_own_environment_asks_for_a_new_skill(tmp_path, monkeypatch, fake_processes):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    start = main / ".tdd" / "wt" / "7"
    start.mkdir(parents=True)
    (start / ".git").write_text(f"gitdir: {gitdir}\n")
    fake = fake_processes.answers({"": (0, "", "")})
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.chdir(start)

    restart_conductor.detach_leaf("7")
    monkeypatch.setenv("VERI_NEW_SKILL", "1")
    restart_conductor.detach_leaf("7")

    assert [seen.get("VERI_NEW_SKILL") for seen in launched_envs(fake)] == ["0", "0"]
