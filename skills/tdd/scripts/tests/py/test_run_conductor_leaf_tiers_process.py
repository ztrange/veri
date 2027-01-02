"""Cases for a leaf launched from the skill clone run-conductor.sh pins: the scripts it executes and the test tiers it receives."""
import os
import pathlib
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import origin_head_at
from run_conductor_process_clone_support import base_directories, skill_clone
from run_conductor_process_support import (
    issue_body_fetch_answers_empty,  # noqa: F401
    state_label_clearing_answers_removed,  # noqa: F401
)
from test_supervise_process import checked_step, committed_head


@pytest.mark.process("real git committing the skill_clone fixture and listing its commit's tree")
def test_the_skill_clone_fixtures_commit_holds_no_symlink_whose_target_leaves_its_repository(tmp_path, monkeypatch):
    skill, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_no_outward_link", {"SKILL.md": "# the procedure\n"})
    listed = subprocess.run(["git", "-C", str(skill), "ls-tree", "-r", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.splitlines()
    outward = []
    for line in listed:
        mode, _, blob, path = line.split(None, 3)
        if mode != "120000":
            continue
        target = subprocess.run(["git", "-C", str(skill), "cat-file", "blob", blob], capture_output=True, text=True,
                                check=True).stdout
        resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
        if os.path.isabs(target) or resolved == ".." or resolved.startswith("../"):
            outward.append((path, target))
    assert outward == []


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's commit, and a supervise.sh run from the snapshot")
def test_cli_a_leaf_launched_mid_run_executes_the_snapshots_supervise_sh_run_leaf_sh_and_template_not_the_clones(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_leaf",
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the committed supervisor\n",
         "scripts/run-leaf.sh": "#!/bin/sh\necho the committed run-leaf\n",
         "scripts/prompts/develop-red.md": "the committed develop-red template\n"})
    scripts = skill / "scripts"
    (scripts / "supervise.sh").write_text("#!/bin/sh\necho SABOTAGED; exit 42\n")
    (scripts / "run-leaf.sh").unlink()
    (scripts / "prompts" / "develop-red.md").write_text("SABOTAGED-TEMPLATE\n")
    run, seen = subprocess.run, []

    def claude_launches_a_leaf_from_its_base(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        (base,) = base_directories(kwargs.get("input"))
        supervised = run([base + "/scripts/supervise.sh"], capture_output=True, text=True)
        seen.append((supervised.returncode, supervised.stdout, os.path.exists(base + "/scripts/run-leaf.sh"),
                     pathlib.Path(base, "scripts", "prompts", "develop-red.md").read_text()))
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_a_leaf_from_its_base)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, seen) == (0, [(0, "the committed supervisor\n", True, "the committed develop-red template\n")])


@pytest.mark.process("a real develop-prompt builder, supervise.sh and run-leaf.sh run from a launched claude, the leaf's prompt read off a stub claude")
def test_cli_2748_the_develop_red_leaf_launched_alone_receives_the_affected_tier(tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_tier_develop_red", {"SKILL.md": "# the procedure\n"})
    every = "make ALL-TIER-7781"
    tiers = tmp_path / "tiers"
    tiers.mkdir()
    (tiers / "spec.md").write_text("spec\n")
    (tiers / ".gitignore").write_text(".tdd/\n*.received\n*.prompt\n")
    stub = tmp_path / "tier-claude"
    stub.write_text('#!/bin/sh\nwhile [ "$#" -gt 0 ]; do\n  [ "$1" = "-p" ] && { case "$2" in --*|"") cat > "$VERI_TEST_LEAF_PROMPT_OUT" ;; *) printf \'%s\\n\' "$2" > "$VERI_TEST_LEAF_PROMPT_OUT"; shift ;; esac; }\n'
                    '  shift\ndone\nprintf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"done"}\'\n')
    stub.chmod(0o755)
    run, launched = subprocess.run, {}

    def claude_launches_develop_red(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        run([str(SCRIPTS / "build-develop-prompt.sh"), "red", "spec.md", "the step", every], cwd=tiers, check=True,
            stdout=open(tiers / "develop-red.prompt", "w"))
        env = dict(os.environ, CLAUDE_BIN=str(stub), VERI_TEST_LEAF_PROMPT_OUT=str(tiers / "develop-red.received"), VERI_POLL="0.02")
        launched["exit"] = run([str(SCRIPTS / "supervise.sh"), "develop-red", str(SCRIPTS / "run-leaf.sh"), "develop-red.prompt"],
                               cwd=tiers, env=env, capture_output=True).returncode
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_develop_red)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    received = tiers / "develop-red.received"
    text = received.read_text() if received.exists() else ""
    assert (code, launched.get("exit"), "affected-suites.sh" in text, "FAST-TIER" in text) == (0, 0, True, False), stderr


@pytest.mark.process("a real develop-prompt builder, supervise.sh and run-leaf.sh run from a launched claude, the leaf's prompt read off a stub claude")
def test_cli_2748_the_develop_green_leaf_launched_alone_receives_the_fast_and_affected_tier(tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_tier_develop_green", {"SKILL.md": "# the procedure\n"})
    fast, every = "make FAST-TIER-7781", "make ALL-TIER-7781"
    tiers = tmp_path / "tiers"
    tiers.mkdir()
    (tiers / "spec.md").write_text("spec\n")
    (tiers / ".gitignore").write_text(".tdd/\n*.received\n*.prompt\n")
    stub = tmp_path / "tier-claude"
    stub.write_text('#!/bin/sh\nwhile [ "$#" -gt 0 ]; do\n  [ "$1" = "-p" ] && { case "$2" in --*|"") cat > "$VERI_TEST_LEAF_PROMPT_OUT" ;; *) printf \'%s\\n\' "$2" > "$VERI_TEST_LEAF_PROMPT_OUT"; shift ;; esac; }\n'
                    '  shift\ndone\nprintf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"done"}\'\n')
    stub.chmod(0o755)
    run, launched = subprocess.run, {}

    def claude_launches_develop_green(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        run([str(SCRIPTS / "build-develop-prompt.sh"), "green", "spec.md", "the step", every, "t.test.sh", "the case", fast], cwd=tiers, check=True,
            stdout=open(tiers / "develop-green.prompt", "w"))
        env = dict(os.environ, CLAUDE_BIN=str(stub), VERI_TEST_LEAF_PROMPT_OUT=str(tiers / "develop-green.received"), VERI_POLL="0.02")
        launched["exit"] = run([str(SCRIPTS / "supervise.sh"), "develop-green", str(SCRIPTS / "run-leaf.sh"), "develop-green.prompt"],
                               cwd=tiers, env=env, capture_output=True).returncode
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_develop_green)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    received = tiers / "develop-green.received"
    text = received.read_text() if received.exists() else ""
    assert (code, launched.get("exit"), "affected-suites.sh" in text, fast in text) == (0, 0, True, True), stderr


@pytest.mark.process("a real develop-prompt builder, supervise.sh and run-leaf.sh run from a launched claude, the leaf's prompt read off a stub claude")
def test_cli_2748_the_develop_refactor_leaf_launched_alone_receives_the_affected_tier(tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_tier_develop_refactor", {"SKILL.md": "# the procedure\n"})
    every = "make ALL-TIER-7781"
    tiers = tmp_path / "tiers"
    tiers.mkdir()
    (tiers / "spec.md").write_text("spec\n")
    (tiers / ".gitignore").write_text(".tdd/\n*.received\n*.prompt\n")
    stub = tmp_path / "tier-claude"
    stub.write_text('#!/bin/sh\nwhile [ "$#" -gt 0 ]; do\n  [ "$1" = "-p" ] && { case "$2" in --*|"") cat > "$VERI_TEST_LEAF_PROMPT_OUT" ;; *) printf \'%s\\n\' "$2" > "$VERI_TEST_LEAF_PROMPT_OUT"; shift ;; esac; }\n'
                    '  shift\ndone\nprintf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"done"}\'\n')
    stub.chmod(0o755)
    run, launched = subprocess.run, {}

    def claude_launches_develop_refactor(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        run([str(SCRIPTS / "build-develop-prompt.sh"), "refactor", "spec.md", "the step", every, "src/a.sh"], cwd=tiers, check=True,
            stdout=open(tiers / "develop-refactor.prompt", "w"))
        env = dict(os.environ, CLAUDE_BIN=str(stub), VERI_TEST_LEAF_PROMPT_OUT=str(tiers / "develop-refactor.received"), VERI_POLL="0.02")
        launched["exit"] = run([str(SCRIPTS / "supervise.sh"), "develop-refactor", str(SCRIPTS / "run-leaf.sh"), "develop-refactor.prompt"],
                               cwd=tiers, env=env, capture_output=True).returncode
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_develop_refactor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    received = tiers / "develop-refactor.received"
    text = received.read_text() if received.exists() else ""
    assert (code, launched.get("exit"), "affected-suites.sh" in text, "FAST-TIER" in text) == (0, 0, True, False), stderr


@pytest.mark.process("the real verify.sh run from a launched claude, the leaf's prompt read off a stub claude")
def test_cli_2748_the_verify_red_leaf_given_fast_cmd_launched_alone_receives_the_fast_and_affected_tier(tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_tier_verify_red", {"SKILL.md": "# the procedure\n"})
    fast = "make FAST-TIER-7781"
    tiers = tmp_path / "tiers"
    tiers.mkdir()
    (tiers / "spec.md").write_text("spec\n")
    (tiers / ".gitignore").write_text(".tdd/\n*.received\n*.prompt\n")
    head = committed_head(tiers)
    step = checked_step(tiers, head)
    origin_head_at(tiers)
    stub = tmp_path / "tier-claude"
    stub.write_text('#!/bin/sh\nwhile [ "$#" -gt 0 ]; do\n  [ "$1" = "-p" ] && { case "$2" in --*|"") cat > "$VERI_TEST_LEAF_PROMPT_OUT" ;; *) printf \'%s\\n\' "$2" > "$VERI_TEST_LEAF_PROMPT_OUT"; shift ;; esac; }\n'
                    '  shift\ndone\nprintf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"VERDICT: PASS\\nREASON: ok"}\'\n')
    stub.chmod(0o755)
    run, launched = subprocess.run, {}

    def claude_launches_verify_red(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        env = dict(os.environ, CLAUDE_BIN=str(stub), VERI_TEST_LEAF_PROMPT_OUT=str(tiers / "verify-red.received"), VERI_POLL="0.02", **step)
        launched["exit"] = run([str(SCRIPTS / "verify.sh"), "--branch-base", head, "--step", "the step", "--fast-cmd", fast, "red", "spec.md", "t.test.sh", "the case"],
                               cwd=tiers, env=env, capture_output=True).returncode
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_verify_red)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    received = tiers / "verify-red.received"
    text = received.read_text() if received.exists() else ""
    assert (code, launched.get("exit"), "affected-suites.sh" in text, fast in text) == (0, 0, True, True), stderr


@pytest.mark.process("the real verify.sh run from a launched claude, the leaf's prompt read off a stub claude")
def test_cli_2748_the_verify_green_leaf_given_fast_cmd_launched_alone_receives_the_fast_and_affected_tier(tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_tier_verify_green", {"SKILL.md": "# the procedure\n"})
    fast = "make FAST-TIER-7781"
    tiers = tmp_path / "tiers"
    tiers.mkdir()
    (tiers / "spec.md").write_text("spec\n")
    (tiers / ".gitignore").write_text(".tdd/\n*.received\n*.prompt\n")
    head = committed_head(tiers)
    step = checked_step(tiers, head)
    origin_head_at(tiers)
    stub = tmp_path / "tier-claude"
    stub.write_text('#!/bin/sh\nwhile [ "$#" -gt 0 ]; do\n  [ "$1" = "-p" ] && { case "$2" in --*|"") cat > "$VERI_TEST_LEAF_PROMPT_OUT" ;; *) printf \'%s\\n\' "$2" > "$VERI_TEST_LEAF_PROMPT_OUT"; shift ;; esac; }\n'
                    '  shift\ndone\nprintf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"VERDICT: PASS\\nREASON: ok"}\'\n')
    stub.chmod(0o755)
    run, launched = subprocess.run, {}

    def claude_launches_verify_green(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        env = dict(os.environ, CLAUDE_BIN=str(stub), VERI_TEST_LEAF_PROMPT_OUT=str(tiers / "verify-green.received"), VERI_POLL="0.02", **step)
        launched["exit"] = run([str(SCRIPTS / "verify.sh"), "--branch-base", head, "--step", "the step", "--fast-cmd", fast, "green", "spec.md", "t.test.sh", "the case"],
                               cwd=tiers, env=env, capture_output=True).returncode
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_verify_green)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    received = tiers / "verify-green.received"
    text = received.read_text() if received.exists() else ""
    assert (code, launched.get("exit"), "affected-suites.sh" in text, fast in text) == (0, 0, True, True), stderr


@pytest.mark.process("the real verify.sh run from a launched claude, the leaf's prompt read off a stub claude")
def test_cli_2748_the_verify_refactor_leaf_given_fast_cmd_launched_alone_receives_the_fast_and_affected_tier(tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_tier_verify_refactor", {"SKILL.md": "# the procedure\n"})
    fast = "make FAST-TIER-7781"
    tiers = tmp_path / "tiers"
    tiers.mkdir()
    (tiers / "spec.md").write_text("spec\n")
    (tiers / ".gitignore").write_text(".tdd/\n*.received\n*.prompt\n")
    head = committed_head(tiers)
    step = checked_step(tiers, head)
    origin_head_at(tiers)
    stub = tmp_path / "tier-claude"
    stub.write_text('#!/bin/sh\nwhile [ "$#" -gt 0 ]; do\n  [ "$1" = "-p" ] && { case "$2" in --*|"") cat > "$VERI_TEST_LEAF_PROMPT_OUT" ;; *) printf \'%s\\n\' "$2" > "$VERI_TEST_LEAF_PROMPT_OUT"; shift ;; esac; }\n'
                    '  shift\ndone\nprintf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"VERDICT: PASS\\nREASON: ok"}\'\n')
    stub.chmod(0o755)
    run, launched = subprocess.run, {}

    def claude_launches_verify_refactor(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        env = dict(os.environ, CLAUDE_BIN=str(stub), VERI_TEST_LEAF_PROMPT_OUT=str(tiers / "verify-refactor.received"), VERI_POLL="0.02", **step)
        launched["exit"] = run([str(SCRIPTS / "verify.sh"), "--branch-base", head, "--step", "the step", "--fast-cmd", fast, "--step-green", "abc1234", "refactor", "spec.md", "t.test.sh", "abc1234"],
                               cwd=tiers, env=env, capture_output=True).returncode
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_verify_refactor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    received = tiers / "verify-refactor.received"
    text = received.read_text() if received.exists() else ""
    assert (code, launched.get("exit"), "affected-suites.sh" in text, fast in text) == (0, 0, True, True), stderr


@pytest.mark.process("the real verify.sh run from a launched claude, a stub claude that records any prompt it receives")
def test_cli_2748_the_verify_refactor_leaf_without_fast_cmd_launched_alone_exits_2_and_reaches_no_claude(tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_tier_verify_refactor_bare", {"SKILL.md": "# the procedure\n"})
    tiers = tmp_path / "tiers"
    tiers.mkdir()
    (tiers / "spec.md").write_text("spec\n")
    (tiers / ".gitignore").write_text(".tdd/\n*.received\n*.prompt\n")
    head = committed_head(tiers)
    step = checked_step(tiers, head)
    origin_head_at(tiers)
    stub = tmp_path / "tier-claude"
    stub.write_text('#!/bin/sh\nwhile [ "$#" -gt 0 ]; do\n  [ "$1" = "-p" ] && { case "$2" in --*|"") cat > "$VERI_TEST_LEAF_PROMPT_OUT" ;; *) printf \'%s\\n\' "$2" > "$VERI_TEST_LEAF_PROMPT_OUT"; shift ;; esac; }\n'
                    '  shift\ndone\nprintf \'%s\\n\' \'{"type":"result","subtype":"success","is_error":false,"result":"VERDICT: PASS\\nREASON: ok"}\'\n')
    stub.chmod(0o755)
    run, launched = subprocess.run, {}

    def claude_launches_bare_verify_refactor(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        env = dict(os.environ, CLAUDE_BIN=str(stub), VERI_TEST_LEAF_PROMPT_OUT=str(tiers / "verify-refactor-bare.received"), VERI_POLL="0.02", **step)
        launched["exit"] = run([str(SCRIPTS / "verify.sh"), "--branch-base", head, "--step", "the step", "--step-green", "abc1234", "refactor", "spec.md", "t.test.sh", "abc1234"],
                               cwd=tiers, env=env, capture_output=True).returncode
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_launches_bare_verify_refactor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, launched.get("exit"), (tiers / "verify-refactor-bare.received").exists()) == (0, 2, False), stderr
