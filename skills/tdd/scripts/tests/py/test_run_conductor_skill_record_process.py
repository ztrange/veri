"""Cases for the skill commit record run-conductor.sh keeps or removes after claude exits."""
import importlib
import os
import pathlib
import shutil
import subprocess

import pytest

from run_conductor_process_clone_support import (
    caller_repository,
    claude_that_runs,
    commit_appended_line,
    git_as_veri,
    head_commit,
    repin_commits,
    skill_and_caller,
    skill_clone,
    tree_contents,
)
from run_conductor_process_support import (
    FakeProcess,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


def fake_after_conductor(monkeypatch, commit, branches, launches):
    """git faked as a process with no origin: `rev-parse HEAD` resolves to `commit` (None: nothing),
    `rev-parse --show-toplevel` answers a directory's physical path when it is a worktree of its own
    (a `.git` file in it) and the working directory's otherwise, `for-each-ref` lists the `branches`
    its patterns match; tar drops a SKILL.md, and each fake-claude launch records whether the
    record was there."""
    import fnmatch

    def answer(args, *_, **kwargs):
        args = list(args)
        code, out = 0, ""
        if args[:1] == ["git"]:
            where = args[2] if args[1:2] == ["-C"] else "."
            where = os.path.join(kwargs.get("cwd") or os.getcwd(), where)
            rest = args[3:] if args[1:2] == ["-C"] else args[1:]
            if rest == ["remote", "get-url", "origin"]:
                code = 2
            elif "--show-toplevel" in rest:
                if not os.path.isdir(where):
                    code = 128
                elif os.path.exists(os.path.join(where, ".git")):
                    out = os.path.realpath(where) + "\n"
                else:
                    out = os.path.realpath(os.getcwd()) + "\n"
            elif "for-each-ref" in rest:
                patterns = [word for word in rest if word.startswith("refs/")]
                out = "".join(branch + "\n" for branch in branches
                              if not patterns or any(fnmatch.fnmatchcase(branch, p) for p in patterns))
            elif rest[:1] == ["rev-parse"]:
                code, out = (0, commit + "\n") if commit and rest[1:] == ["HEAD"] else (128, "")
        elif args[:1] == ["fake-claude"]:
            launches.append(os.path.exists(".tdd/issue-4242-skill-commit"))
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out = out.encode()
        return subprocess.CompletedProcess(args, code, out, b"" if isinstance(out, bytes) else "")

    def popen(args, *_, **__):
        args = list(args)
        if args[:1] == ["tar"]:
            pathlib.Path(args[-1], "SKILL.md").write_text("# skill\n")
        return FakeProcess(args)

    monkeypatch.setattr(subprocess, "run", answer)
    monkeypatch.setattr(subprocess, "call", lambda *a, **k: answer(*a, **k).returncode)
    monkeypatch.setattr(subprocess, "check_call", lambda *a, **k: answer(*a, **k).returncode)
    monkeypatch.setattr(subprocess, "Popen", popen)


def test_main_after_claude_exits_keeps_the_record_when_the_run_worktree_is_its_own_toplevel_or_a_tdd_n_branch_exists_and_removes_it_otherwise_pinned_or_unpinned(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    scenarios = {
        "own-worktree-through-a-symlink": ("own", []),
        "plain-directory-with-a-run-branch": ("plain", ["refs/heads/tdd/4242-fix-it"]),
        "plain-directory-with-only-other-issues-branches": (
            "plain", ["refs/heads/tdd/42426-other", "refs/heads/tdd/4243-next", "refs/heads/main"]),
        "no-run-worktree-and-no-branch": (None, []),
    }
    answers = {}
    for launch in ("pinned", "unpinned"):
        for name, (worktree, branches) in scenarios.items():
            cwd = tmp_path / launch / name
            (cwd / ".tdd" / "wt").mkdir(parents=True)
            monkeypatch.chdir(cwd)
            if worktree == "own":
                real = tmp_path / launch / (name + "-real")
                real.mkdir()
                (real / ".git").write_text("gitdir: elsewhere\n")
                (cwd / ".tdd" / "wt" / "4242").symlink_to(real)
            elif worktree == "plain":
                (cwd / ".tdd" / "wt" / "4242").mkdir()
            if launch == "unpinned":
                (cwd / ".tdd" / "issue-4242-skill-commit").write_text("2222222\n")
            launches = []
            fake_after_conductor(monkeypatch, "1111111111111111111111111111111111111111"
                                 if launch == "pinned" else None, branches, launches)
            code = run_conductor.main(["4242"])
            capfdbinary.readouterr()
            answers[(launch, name)] = (code, launches, (cwd / ".tdd" / "issue-4242-skill-commit").exists())
    kept = {"own-worktree-through-a-symlink": True, "plain-directory-with-a-run-branch": True,
            "plain-directory-with-only-other-issues-branches": False, "no-run-worktree-and-no-branch": False}
    assert answers == {(launch, name): (0, [True], kept[name])
                       for launch in ("pinned", "unpinned") for name in scenarios}


def seeded_record(caller, commit):
    record = caller / ".tdd" / "issue-4242-skill-commit"
    record.parent.mkdir()
    record.write_text(commit + "\n")
    return record


def registered_worktrees(repository):
    listed = subprocess.run(["git", "-C", str(repository), "worktree", "list", "--porcelain"],
                            capture_output=True, text=True, check=True).stdout
    return [line[len("worktree "):] for line in listed.splitlines() if line.startswith("worktree ")]


@pytest.mark.process("real git worktree add registering .tdd/wt/<n> in a real caller repository, and git archive and tar materialising the recorded commit")
def test_cli_a_conductor_that_exits_with_tdd_wt_n_registered_as_a_worktree_keeps_the_skill_record_and_the_next_launch_runs_the_recorded_commit_866(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, "run_conductor_record_worktree")
    first = head_commit(skill)
    recorded = tree_contents(skill)
    worktree = caller / ".tdd" / "wt" / "4242"
    def add_worktree_then_seed_pid():
        pid_file = worktree / ".tdd" / "conductor.pid"
        seeded = pid_file.read_bytes() if pid_file.is_file() else None
        if worktree.exists():
            shutil.rmtree(worktree)
        subprocess.run(git_as_veri(caller) + ["worktree", "add", "-q", "--detach", str(worktree)], check=True)
        if seeded is not None:
            pid_file.parent.mkdir(exist_ok=True)
            pid_file.write_bytes(seeded)

    seen = claude_that_runs(monkeypatch, add_worktree_then_seed_pid)
    record = caller / ".tdd" / "issue-4242-skill-commit"

    first_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)
    kept = record.read_text() if record.is_file() else None
    registered = os.path.realpath(worktree) in [os.path.realpath(path) for path in registered_worktrees(caller)]
    commit_appended_line(skill, "scripts/supervise.sh", "a commit that landed after the run got past preflight")
    moved = head_commit(skill)
    resumed_code, _, resumed_stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "0"})

    assert len(seen) == 2
    assert (first_code, registered, kept, resumed_code, seen[1][0] == recorded, first in seen[1][1],
            moved in seen[1][1]) == (0, True, first + "\n", 0, True, True, False), stderr + resumed_stderr


@pytest.mark.process("a real caller repository holding a local tdd/<n>-* branch and no worktree, and git archive and tar materialising the recorded commit")
def test_cli_a_conductor_that_exits_with_a_local_tdd_n_branch_and_no_worktree_keeps_the_skill_record_and_the_next_launch_runs_the_recorded_commit_866(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, "run_conductor_record_branch")
    first = head_commit(skill)
    recorded = tree_contents(skill)
    seen = claude_that_runs(
        monkeypatch, lambda: subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True))
    record = caller / ".tdd" / "issue-4242-skill-commit"

    first_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)
    kept = record.read_text() if record.is_file() else None
    branch = subprocess.run(git_as_veri(caller) + ["show-ref", "--verify", "-q", "refs/heads/tdd/4242-past-preflight"]).returncode
    worktrees = registered_worktrees(caller)
    commit_appended_line(skill, "scripts/supervise.sh", "a commit that landed after the run got past preflight")
    moved = head_commit(skill)
    resumed_code, _, resumed_stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "0"})

    assert len(seen) == 2
    assert (first_code, branch, len(worktrees), kept, resumed_code, seen[1][0] == recorded, first in seen[1][1],
            moved in seen[1][1]) == (0, 0, 1, first + "\n", 0, True, True, False), stderr + resumed_stderr


@pytest.mark.process("a real caller repository with no .tdd/wt/<n> worktree and no tdd/<n>-* branch, and git archive and tar materialising the pinned commit")
def test_cli_a_conductor_that_exits_0_or_non_zero_with_no_registered_tdd_wt_n_worktree_and_no_local_tdd_n_branch_leaves_no_skill_record_866(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_record_removed",
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the supervisor\n"})
    outcomes = []
    for code in (0, 1):
        parent = tmp_path / f"caller-{code}"
        parent.mkdir()
        caller = caller_repository(parent)
        claude_that_runs(monkeypatch, code=code)
        exited, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)
        outcomes.append((exited, (caller / ".tdd" / "issue-4242-skill-commit").exists()))

    assert outcomes == [(0, False), (1, False)]


@pytest.mark.process("a real caller repository holding only a local tdd/<n>6-* branch of another issue, and git archive and tar materialising the pinned commit")
def test_cli_a_local_branch_for_another_issue_whose_number_starts_with_n_tdd_n6_does_not_count_as_a_run_past_preflight_the_skill_record_is_removed_866(
        tmp_path, monkeypatch, run_cli):
    _, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, "run_conductor_record_other_issue")
    claude_that_runs(
        monkeypatch, lambda: subprocess.run(git_as_veri(caller) + ["branch", "tdd/42426-other-issue"], check=True))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    branch = subprocess.run(git_as_veri(caller) + ["show-ref", "--verify", "-q", "refs/heads/tdd/42426-other-issue"]).returncode
    assert (code, branch, (caller / ".tdd" / "issue-4242-skill-commit").exists()) == (0, 0, False), stderr


@pytest.mark.process("a real caller repository left with no worktree and no tdd/<n>-* branch, and git archive and tar materialising the tip at each launch")
def test_cli_after_a_launch_that_left_no_worktree_and_no_tdd_n_branch_the_next_launch_without_veri_new_skill_pins_the_default_branchs_tip_at_that_moment_not_the_earlier_launchs_commit_866(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, "run_conductor_record_repinned_by_tip")
    first = head_commit(skill)
    seen = claude_that_runs(monkeypatch)

    first_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller)
    commit_appended_line(skill, "scripts/supervise.sh", "a commit that landed after the run stopped at preflight")
    moved = head_commit(skill)
    tip = tree_contents(skill)
    second_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert len(seen) == 2
    assert (first_code, second_code, first in seen[0][1], seen[1][0] == tip, moved in seen[1][1], first in seen[1][1]) == (
        0, 0, True, True, True, False), stderr


@pytest.mark.process("a real caller repository holding an unregistered .tdd/wt/<n> with only .tdd/events.jsonl written by the real event.sh, and git archive and tar materialising the fresh tip")
def test_cli_an_unregistered_tdd_wt_n_holding_only_tdd_events_jsonl_as_veri_new_skill_1_leaves_it_does_not_count_as_a_run_past_preflight_with_no_worktree_and_no_branch_the_skill_record_is_removed_866(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, "run_conductor_record_events_only")
    record = seeded_record(caller, head_commit(skill))
    claude_that_runs(monkeypatch)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "1"})

    worktree = caller / ".tdd" / "wt" / "4242"
    left = sorted(str(path.relative_to(worktree)) for path in worktree.rglob("*") if path.is_file())
    registered = os.path.realpath(worktree) in [os.path.realpath(path) for path in registered_worktrees(caller)]
    assert (code, left, registered, record.exists()) == (0, [".tdd/events.jsonl"], False, False), stderr


@pytest.mark.process("a recorded commit the skill clone cannot resolve, with no worktree and no tdd/<n>-* branch in a real caller repository")
def test_cli_with_no_worktree_and_no_tdd_n_branch_an_unresolvable_recorded_skill_commit_still_exits_2_before_launching_any_conductor_866(
        tmp_path, monkeypatch, run_cli):
    _, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, "run_conductor_record_unresolvable")
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    subprocess.run(["git", "init", "-q", str(foreign)], check=True)
    subprocess.run(git_as_veri(foreign) + ["commit", "-q", "--allow-empty", "-m", "elsewhere"], check=True)
    missing = head_commit(foreign)
    seeded_record(caller, missing)
    seen = claude_that_runs(monkeypatch)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "0"})

    assert (code, seen) == (2, []), stderr


@pytest.mark.process("a real caller repository with no worktree and no tdd/<n>-* branch, git archive and tar materialising the fresh tip, and the real event.sh appending the skill-repin event")
def test_cli_with_no_worktree_and_no_tdd_n_branch_veri_new_skill_1_still_re_pins_the_record_to_the_fresh_tip_for_the_conductors_run_and_writes_its_skill_repin_event_866(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, "run_conductor_record_repin_no_run")
    record = seeded_record(caller, head_commit(skill))
    commit_appended_line(skill, "scripts/supervise.sh", "a commit the operator asks the run to take")
    moved = head_commit(skill)
    during = []
    seen = claude_that_runs(monkeypatch, lambda: during.append(record.read_text()))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "1"})

    repins = repin_commits(caller / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl")
    assert len(seen) == 1
    assert (code, during, moved in seen[0][1], repins) == (0, [moved + "\n"], True, [moved]), stderr
