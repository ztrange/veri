"""Cases for the environment run-conductor.sh hands the claude it launches."""
import importlib
import os
import shutil
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from repo_builder import new_repo
from run_conductor_process_clone_support import git_as_veri, head_commit, load_run_conductor
from run_conductor_process_support import (
    after_update_veri,
    answering_the_claims_start_time,
    fake_claude_env,
    fake_claude_exiting,
    fake_claude_launch,
    fake_pin,
    fake_snapshot,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    runs_update_veri,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


def test_main_strips_claudes_environment_through_veri_session_env_so_a_name_added_to_its_session_vars_is_absent_from_the_launch(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_PLANTED_621", "planted")
    monkeypatch.setenv("VERI_KEPT_621", "kept")
    session_env = importlib.import_module("session_env")
    monkeypatch.setattr(session_env, "SESSION_VARS", session_env.SESSION_VARS + ("VERI_PLANTED_621",))
    if "veri.session_env" in sys.modules:
        monkeypatch.setattr(sys.modules["veri.session_env"], "SESSION_VARS",
                            sys.modules["veri.session_env"].SESSION_VARS + ("VERI_PLANTED_621",))
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.chdir(tmp_path)
    fake_claude_launch(monkeypatch)
    run, environments = subprocess.run, []

    def claude_records_its_environment(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            environments.append(dict(kwargs.get("env") or os.environ))
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", claude_records_its_environment)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert code == 0
    assert [("VERI_PLANTED_621" in env, env.get("VERI_KEPT_621")) for env in environments] == [(False, "kept")]


def test_main_given_a_claude_bin_whose_path_carries_the_session_id_runs_that_binary_and_hands_it_on_in_claudes_environment_1244(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    stub = "/private/tmp/claude-501/veri/sess-1244/scratchpad/claude"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sess-1244")
    monkeypatch.setenv("CLAUDE_BIN", stub)
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.chdir(tmp_path)
    launches = fake_claude_launch(monkeypatch)
    run, environments = subprocess.run, []

    def claude_records_its_environment(args, *a, **kwargs):
        if list(args)[:1] != ["git"] and not runs_update_veri(args):
            environments.append((kwargs.get("env") or os.environ).get("CLAUDE_BIN"))
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", claude_records_its_environment)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert (code, [launch["argv"][0] for launch in after_update_veri(launches)], environments) == (0, [stub], [stub])


def test_main_records_the_skill_repin_event_then_hands_claude_no_veri_new_skill_every_other_veri_variable_and_an_ambient_veri_skill_commit_unpinned_or_veri_skill_unpinned_pinned(
        tmp_path, monkeypatch, capfdbinary, events):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "1")
    monkeypatch.setenv("VERI_KEPT", "kept")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sess-1077")
    for name in ("VERI_ISSUE", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1111111111111111111111111111111111111111"
    run_conductor = importlib.import_module("veri.run_conductor")
    names = ("VERI_NEW_SKILL", "CLAUDE_CODE_SESSION_ID", "VERI_KEPT", "VERI_SKILL_COMMIT", "VERI_SKILL_UNPINNED")
    answers = {}
    for name in ("pinned", "unpinned"):
        cwd = tmp_path / name
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        if name == "pinned":
            monkeypatch.setenv("VERI_SKILL_UNPINNED", "ambient")
            monkeypatch.delenv("VERI_SKILL_COMMIT", raising=False)
            (cwd / ".tdd").mkdir()
            (cwd / ".tdd" / "issue-4242-skill-commit").write_text("2222222\n")
            calls = fake_pin(monkeypatch, commit, set())
            fake_snapshot(monkeypatch, calls, 0, 0)
        else:
            monkeypatch.setenv("VERI_SKILL_COMMIT", "ambient")
            monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)
            fake_claude_launch(monkeypatch)
        answering_the_claims_start_time(monkeypatch)
        events.refuse_event_sh()
        run, started = subprocess.run, []

        def records_each_environment(args, *a, run=run, started=started, **kwargs):
            program = os.path.basename(str(list(args)[0]))
            if program == "fake-claude":
                env = kwargs.get("env") if kwargs.get("env") is not None else os.environ
                started.append((program, {n: env.get(n) for n in names}))
            return run(args, *a, **kwargs)

        monkeypatch.setattr(subprocess, "run", records_each_environment)
        code = run_conductor.main(["4242"])
        capfdbinary.readouterr()
        answers[name] = (code, events.records(cwd / ".tdd" / "wt" / "4242"), started)
    assert answers == {
        "pinned": (0, [
            {"issue": "4242", "actor": "", "phase": "", "step": "", "event": "skill-repin", "attempt": "",
             "skill_commit": "", "commit": commit},
        ], [
            ("fake-claude", {"VERI_NEW_SKILL": None, "CLAUDE_CODE_SESSION_ID": None, "VERI_KEPT": "kept",
                             "VERI_SKILL_COMMIT": commit, "VERI_SKILL_UNPINNED": "ambient"}),
        ]),
        "unpinned": (0, [], [
            ("fake-claude", {"VERI_NEW_SKILL": None, "CLAUDE_CODE_SESSION_ID": None, "VERI_KEPT": "kept",
                             "VERI_SKILL_COMMIT": "ambient", "VERI_SKILL_UNPINNED": "1"}),
        ]),
    }


def test_main_a_conductor_launch_pins_claudes_shell_to_the_bash_on_path_under_a_zsh_login_shell_2204(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("SHELL", "/bin/zsh")
    monkeypatch.delenv("CLAUDE_CODE_SHELL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    shells = []
    run = subprocess.run

    def claude_reports_its_shell(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        env = kwargs.get("env") or os.environ
        shells.append((env.get("SHELL"), env.get("CLAUDE_CODE_SHELL")))
        return subprocess.CompletedProcess(args, 0, None, None)

    fake_claude_exiting(monkeypatch, 0, 0)
    fake = subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda args, *a, **kw: claude_reports_its_shell(args, *a, **kw)
                        if list(args)[:1] == ["fake-claude"] else fake(args, *a, **kw))
    bash = shutil.which("bash")

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert (code, shells) == (0, [(bash, bash)])


def test_main_a_parent_environment_asking_for_the_five_minute_cache_ttl_reaches_the_leaf_but_not_the_conductor_1738(
        tmp_path, monkeypatch, capfdbinary):
    from test_run_leaf_process import _FakeLeaf
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("FORCE_PROMPT_CACHING_5M", "1")
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_leaf = importlib.import_module("veri.run_leaf")
    seen = {"conductor": [], "leaf": []}
    fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run

    def conductor_run(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            seen["conductor"].append(kwargs["env"].get("FORCE_PROMPT_CACHING_5M"))
        return answer(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", conductor_run)

    conductor_code = run_conductor.main(["4242"])
    capfdbinary.readouterr()

    (cwd / "prompt.txt").write_text("do the step\n")

    def leaf_popen(argv, *a, **kwargs):
        seen["leaf"].append(kwargs["env"].get("FORCE_PROMPT_CACHING_5M"))
        return _FakeLeaf([], argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", leaf_popen)
    leaf_code = run_leaf.main(["prompt.txt"])
    capfdbinary.readouterr()

    assert (conductor_code, leaf_code, seen) == (0, 0, {"conductor": [None], "leaf": ["1"]})


@pytest.mark.parametrize("remote_id", ["cse_6802dev", None], ids=["set", "unset"])
def test_main_hands_claude_the_dev_sessions_remote_id_as_veri_dev_session_only_when_there_is_one_6802(
        tmp_path, monkeypatch, capfdbinary, remote_id):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_DEV_SESSION", "CLAUDE_CODE_REMOTE_SESSION_ID"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sess-6802")
    if remote_id:
        monkeypatch.setenv("CLAUDE_CODE_REMOTE_SESSION_ID", remote_id)
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.chdir(tmp_path)
    fake_claude_launch(monkeypatch)
    run, environments = subprocess.run, []

    def claude_records_its_environment(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            environments.append(dict(kwargs.get("env") or os.environ))
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", claude_records_its_environment)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert code == 0
    assert [(env.get("VERI_DEV_SESSION"), "CLAUDE_CODE_REMOTE_SESSION_ID" in env)
            for env in environments] == [(remote_id, False)]


HANDLES = {"CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "parent-session",
           "CLAUDE_CODE_HOST_SESSION_ID": "parent-host-session", "CLAUDE_CODE_MESSAGING_SOCKET": "/tmp/parent.sock",
           "CLAUDE_CODE_MESSAGING_TOKEN": "parent-token", "CLAUDE_PID": "4141", "CLAUDE_CODE_CHILD_SESSION": "1",
           "CLAUDE_CODE_ENTRYPOINT": "cli"}


@pytest.mark.process("a leaf detached through detach-leaf.sh, supervise.sh and run-leaf.sh from the conductor's environment")
def test_cli_hands_claude_an_environment_without_the_session_handles_or_any_value_carrying_the_session_id_with_veri_variables_and_veri_gh_driver_through_to_a_detached_leaf_no_veri_new_skill_on_a_repin_and_the_pinned_clone_and_ref_only_when_pinned(
        tmp_path, monkeypatch, run_cli, events):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_GH_DRIVER", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED",
                 "VERI_SKILL_COMMIT", "CLAUDE_CODE_REMOTE_SESSION_ID", "CLAUDE_AUTO_BACKGROUND_TASKS", *HANDLES):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    base = str(SCRIPTS.parent)
    scenarios = {
        "handles": (dict(HANDLES, CLAUDE_AUTO_BACKGROUND_TASKS="true", VERI_MODEL_VERIFIER="probe-verifier-model"),
                    True, True, False, False),
        "session-id-carrier": ({"CLAUDE_CODE_SESSION_ID": "sess-933-fake", "FAKE_CARRIER": "x-sess-933-fake-y"},
                               True, True, False, False),
        "remote-session-id": ({"CLAUDE_CODE_SESSION_ID": "sess-966-fake",
                               "CLAUDE_CODE_REMOTE_SESSION_ID": "remote-unrelated-value"}, True, True, False, False),
        "repin": ({"VERI_NEW_SKILL": "1"}, True, True, True, False),
        "gh-driver": ({"VERI_GH_DRIVER": "graphql"}, True, True, False, True),
        "unpinned": ({}, False, False, False, False),
    }
    watched = (*HANDLES, "CLAUDE_AUTO_BACKGROUND_TASKS", "CLAUDE_CODE_REMOTE_SESSION_ID", "FAKE_CARRIER",
               "VERI_MODEL_VERIFIER", "VERI_NEW_SKILL", "VERI_GH_DRIVER", "VERI_SKILL_CLONE", "VERI_SKILL_REF",
               "VERI_SKILL_UNPINNED")
    answers = {}
    for name, (env, origin, resolves, recorded, detaches) in scenarios.items():
        cwd = tmp_path / name
        (cwd / ".tdd").mkdir(parents=True)
        if recorded:
            (cwd / ".tdd" / "issue-4242-skill-commit").write_text("0" * 40 + "\n")
        leaf = None
        if detaches:
            leaf = tmp_path / (name + "-leaf")
            leaf.mkdir()
            (leaf / "leaf.prompt").write_text("the leaf prompt\n")
        for var in watched:
            monkeypatch.delenv(var, raising=False)
        launches = fake_claude_env(monkeypatch, origin, resolves, leaf)
        code, _, _ = run_cli(run_conductor, ["4242"], env=env, cwd=cwd)
        answers[name] = {
            "code": code,
            "seen": [{var: seen[var] for var in watched if var in seen} for seen in launches],
            "repins": [record["event"] for record in events.records(cwd / ".tdd" / "wt" / "4242")],
            "leaf": (leaf / "leaf-driver").read_text() if leaf is not None and (leaf / "leaf-driver").exists() else None,
        }
    pinned = {"VERI_SKILL_CLONE": base, "VERI_SKILL_REF": "refs/remotes/origin/HEAD"}
    assert answers == {
        "handles": {"code": 0, "seen": [dict(pinned, VERI_MODEL_VERIFIER="probe-verifier-model")], "repins": [],
                    "leaf": None},
        "session-id-carrier": {"code": 0, "seen": [pinned], "repins": [], "leaf": None},
        "remote-session-id": {"code": 0, "seen": [pinned], "repins": [], "leaf": None},
        "repin": {"code": 0, "seen": [pinned], "repins": ["skill-repin"], "leaf": None},
        "gh-driver": {"code": 0, "seen": [dict(pinned, VERI_GH_DRIVER="graphql")], "repins": [], "leaf": "graphql\n"},
        "unpinned": {"code": 0, "seen": [{"VERI_SKILL_UNPINNED": "1"}], "repins": [], "leaf": None},
    }


@pytest.mark.process("real git init, commit and clone of a checkout under test whose origin is a local bare repository or an https address nothing listens on, the skill clone's real git fetch of that checkout, and git archive and tar materialising the fetched commit")
def test_cli_a_launch_from_a_skill_clone_whose_origin_is_a_checkout_under_test_with_an_unreachable_origin_exits_and_hands_claude_its_environment_as_with_a_reachable_origin(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
    run, seen = subprocess.run, []

    def claude_reads_its_environment(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        seen.append({name: value for name, value in kwargs["env"].items() if name.startswith("VERI_SKILL_")})
        return subprocess.CompletedProcess(args, 0, None, None)

    answers = {}
    for name in ("reachable", "unreachable"):
        variant = tmp_path / name
        checkout = variant / "checkout"
        (checkout / "scripts" / "veri").mkdir(parents=True)
        (checkout / "SKILL.md").write_text("---\nname: tdd\n---\n# the procedure\n")
        (checkout / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
        new_repo(checkout)
        subprocess.run(git_as_veri(checkout) + ["add", "-A"], check=True)
        subprocess.run(git_as_veri(checkout) + ["commit", "-q", "-m", "the checkout under test"], check=True)
        remote = variant / "remote.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(checkout), str(remote)], check=True)
        origin = str(remote) if name == "reachable" else "https://127.0.0.1:1/veri.git"
        subprocess.run(git_as_veri(checkout) + ["remote", "add", "origin", origin], check=True)
        skill = variant / "skill"
        subprocess.run(["git", "clone", "-q", str(checkout), str(skill)], check=True)
        (checkout / "SKILL.md").write_text("---\nname: tdd\n---\n# the procedure, advanced\n")
        subprocess.run(git_as_veri(checkout) + ["commit", "-q", "-am", "the checkout under test advances"], check=True)
        tip = head_commit(checkout)
        run_conductor = load_run_conductor("run_conductor_checkout_" + name, skill)
        caller = variant / "caller"
        caller.mkdir()
        monkeypatch.setattr(subprocess, "run", claude_reads_its_environment)
        seen.clear()
        code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)
        monkeypatch.setattr(subprocess, "run", run)
        answers[name] = (code, [{"VERI_SKILL_CLONE": env.get("VERI_SKILL_CLONE") == str(skill),
                                 "VERI_SKILL_COMMIT": env.get("VERI_SKILL_COMMIT") == tip,
                                 "VERI_SKILL_REF": env.get("VERI_SKILL_REF"),
                                 "VERI_SKILL_UNPINNED": env.get("VERI_SKILL_UNPINNED")} for env in seen], stderr)

    assert answers["unreachable"][:2] == answers["reachable"][:2], answers["unreachable"][2]
    assert answers["reachable"][:2] == (0, [{"VERI_SKILL_CLONE": True, "VERI_SKILL_COMMIT": True,
                                             "VERI_SKILL_REF": "refs/remotes/origin/HEAD",
                                             "VERI_SKILL_UNPINNED": None}]), answers["reachable"][2]
