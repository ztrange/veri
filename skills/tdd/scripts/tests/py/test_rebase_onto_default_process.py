"""Cases for rebase-onto-default.sh and veri/rebase_onto_default.py that start a real process."""
import importlib
import json
import os
import shutil
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from repo_builder import new_bare_repo, new_repo


@pytest.fixture
def rebase_onto_default():
    return importlib.import_module("veri.rebase_onto_default")


@pytest.mark.process("git: a real clone rebased onto an origin that moved")
def test_main_rebases_a_real_branch_behind_origin_main_exits_0_prints_the_pre_rebase_and_onto_shas_and_keeps_its_commit_on_top(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    new_bare_repo(origin)
    new_repo(seed)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    pre = git(clone, "rev-parse", "HEAD")
    onto = git(seed, "rev-parse", "HEAD")
    (clone / ".tdd").mkdir()  # a main clone's run state, ignored
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone, env={"VERI_STATE_LABEL_ISSUE": "1"})

    assert (code, out, err) == (0, f"{pre}\n{onto}\n", "")
    # a main working tree: the stage lines reach the issue's journal alone, never its .tdd/events.jsonl (#4866)
    journal, = tmp_path.glob("runs/*/1.jsonl")
    marks = [json.loads(line) for line in journal.read_text().splitlines()]
    assert ((clone / ".tdd" / "events.jsonl").exists(), [(m["event"], m["stage"], m.get("status"), m["issue"]) for m in marks]) == (
        False, [("stage-start", "rebase", None, "1"), ("stage-end", "rebase", "0", "1")])
    assert git(clone, "rev-parse", "HEAD~1") == onto
    assert git(clone, "log", "-1", "--format=%s") == "feat: a step's green commit (#1)"
    assert git(clone, "status", "--porcelain=v1", "--untracked-files=all") == ""


@pytest.mark.process("git: a real clone with tracked changes outside .tdd, refused before any rebase")
def test_main_refuses_with_2_naming_each_tracked_change_outside_tdd_and_starts_no_rebase_2576(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    new_bare_repo(origin)
    new_repo(seed)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / "file.txt").write_text("dirt\n")
    (clone / "work.txt").write_text("more dirt\n")
    pre = git(clone, "rev-parse", "HEAD")

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (code, out) == (2, "")
    assert "file.txt" in err and "work.txt" in err
    assert err.startswith("rebase-onto-default: ")
    assert git(clone, "rev-parse", "HEAD") == pre
    assert (clone / "file.txt").read_text() == "dirt\n"
    assert (clone / "work.txt").read_text() == "more dirt\n"


@pytest.mark.process("git: real clones left untouched by an up-to-date run and by an aborted conflicting rebase")
def test_main_leaves_head_the_tree_and_the_rebase_state_untouched_when_up_to_date_with_3_and_when_a_rebase_conflicts_with_1_under_either_backend(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message, *flags):
        for name, body in files.items():
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", *flags, "-m", message)

    def fixture(name, backend=None):
        root = tmp_path / name
        origin, seed, clone = root / "origin.git", root / "seed", root / "clone"
        root.mkdir()
        new_bare_repo(origin)
        new_repo(seed)
        commit(seed, {"file.txt": "base\n"}, "initial")
        git(seed, "push", "-q", str(origin), "main")
        subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True,
                       stderr=subprocess.DEVNULL)
        if backend:
            git(clone, "config", "rebase.backend", backend)
        git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
        return seed, origin, clone

    def untouched(clone, pre, code, out, err, want_code, want_out):
        assert code == want_code
        assert (err == "") == (want_code == 3)
        assert sorted(out.split()) == want_out
        assert git(clone, "rev-parse", "HEAD") == pre
        # The branch-base record is the run's own, ignored in a real run's .tdd/ (#4374).
        assert git(clone, "status", "--porcelain=v1", "--untracked-files=all", "--",
                   ".", ":!.tdd/issue-1-branch-base") == ""
        for d in ("rebase-merge", "rebase-apply"):
            assert not os.path.exists(git(clone, "rev-parse", "--path-format=absolute", "--git-path", d))

    seed, origin, clone = fixture("up-to-date")
    commit(clone, {"work.txt": "the run's work\n"}, "feat: a step's green commit (#1)")
    git(clone, "fetch", "-q", "origin")
    pre = git(clone, "rev-parse", "HEAD")
    untouched(clone, pre, *run_cli(rebase_onto_default, [], cwd=clone), 3, [])

    for backend in (None, "apply"):
        seed, origin, clone = fixture(f"conflict-{backend}", backend)
        commit(clone, {"work.txt": "the run's work\n", "file.txt": "the run's edit\n"},
               "feat: a step's green commit (#1)")
        commit(seed, {"file.txt": "another run's edit\n", "work.txt": "another run's work\n"},
               "feat: another run merged (#2)")
        git(seed, "push", "-q", str(origin), "main")
        pre = git(clone, "rev-parse", "HEAD")
        untouched(clone, pre, *run_cli(rebase_onto_default, [], cwd=clone), 1, ["file.txt", "work.txt"])


@pytest.mark.process("git: a real clone whose conflicting rebase is resolved by hand, then re-recorded with --resolved")
def test_main_resolved_re_records_the_branch_base_as_the_onto_sha_a_hand_resolved_conflicting_rebase_landed_on_and_exits_0_4553(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    new_bare_repo(origin)
    new_repo(seed)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    old_base = git(clone, "rev-parse", "HEAD")
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")
    (clone / ".tdd").mkdir()
    record = clone / ".tdd" / "issue-1-branch-base"
    record.write_text(f"{old_base}\n")  # preflight's record at the cut
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "file.txt", "the run's edit\n", "feat: a step's green commit (#1)")
    commit(seed, "file.txt", "another run's edit\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    onto = git(seed, "rev-parse", "HEAD")

    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 1
    # The develop-rebase leaf redoes the rebase onto <onto-sha> and resolves it.
    subprocess.run(["git", "-C", str(clone), "rebase", onto], text=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (clone / "file.txt").write_text("both edits\n")
    git(clone, "add", "file.txt")
    git(clone, "-c", "core.editor=true", "rebase", "--continue")
    assert git(clone, "rev-parse", "HEAD~1") == onto
    assert record.read_text() == f"{old_base}\n"

    code, out, err = run_cli(rebase_onto_default, ["--resolved", onto], cwd=clone)

    assert (code, err) == (0, "")
    assert record.read_text() == f"{onto}\n"


@pytest.mark.process("rebase-onto-default.sh run through a symlink to the skill directory, from the caller's clone")
def test_main_run_through_a_symlink_from_another_directory_rebases_the_callers_clone_and_never_the_skills_repository(
        monkeypatch, tmp_path):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    skill = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    new_bare_repo(origin)
    new_repo(seed)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    git(clone, "fetch", "-q", "origin")
    pre = git(clone, "rev-parse", "HEAD")
    onto = git(clone, "rev-parse", "origin/main")
    skill_head = git(skill, "rev-parse", "HEAD")
    (tmp_path / "linked-skill").symlink_to(skill, target_is_directory=True)

    done = subprocess.run([str(tmp_path / "linked-skill" / "scripts" / "rebase-onto-default.sh")],
                          cwd=clone, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    assert (done.returncode, done.stdout, done.stderr) == (0, f"{pre}\n{onto}\n", "")
    assert git(clone, "rev-parse", "HEAD~1") == onto
    assert git(skill, "rev-parse", "HEAD") == skill_head


@pytest.mark.process("rebase-onto-default.sh run for real, in a directory that is no git repository")
def test_rebase_onto_default_sh_forwards_the_modules_exit_code_as_its_own(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "rebase-onto-default.sh")], cwd=tmp_path, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
                              "PYTHONDONTWRITEBYTECODE": "1", "GIT_CEILING_DIRECTORIES": str(tmp_path.parent)})

    assert (ran.returncode, ran.stdout) == (2, "")
    assert ran.stderr.endswith("rebase-onto-default: refs/remotes/origin/HEAD is not set — no default branch to rebase onto\n")


@pytest.mark.process("git: a real clone of a stacked run whose local stack branch is ahead of origin's, rebased with and"
                     " without a .tdd/github-outage naming Git Operations")
@pytest.mark.parametrize("outage", [True, False])
def test_a_stacked_rebase_under_a_git_operations_outage_asks_origin_nothing_and_lands_on_the_local_stack(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, outage):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    new_bare_repo(origin)
    new_repo(seed)
    commit(seed, "CLAUDE.md", "veri: stack branch: stack\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    git(seed, "checkout", "-q", "-b", "stack")
    commit(seed, "stacked.txt", "joined\n", "feat: a join origin's stack holds")
    git(seed, "push", "-q", str(origin), "stack")
    remote = git(seed, "rev-parse", "HEAD")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "stack", "origin/stack")
    commit(clone, "ahead.txt", "local\n", "feat: a join the local stack holds alone")
    local = git(clone, "rev-parse", "HEAD")
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run", "origin/main")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit")
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-1-base").write_text("stack\n")
    if outage:
        (clone / ".tdd" / "github-outage").write_text(
            "Incident with Git\tGit Operations, Pull Requests\t2026-11-16 05:59\t42\n")
    gitmod = rebase_onto_default.stack_branch.git
    asked = []

    def spy(real):
        def spied(*args, **kwargs):
            asked.append(args)
            return real(*args, **kwargs)
        return spied

    monkeypatch.setattr(rebase_onto_default, "git", spy(rebase_onto_default.git))
    monkeypatch.setattr(gitmod, "git", spy(gitmod.git))
    monkeypatch.setattr(gitmod, "network", spy(gitmod.network))
    onto = local if outage else remote

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone)

    record = clone / ".tdd" / "issue-1-branch-base"
    assert (code, out.splitlines()[-1:], record.read_text() if record.exists() else None,
            git(clone, "rev-parse", "HEAD~1"), [a for a in asked if {"fetch", "ls-remote"} & set(a)] == []) == (
        0, [onto], onto + "\n", onto, outage)


@pytest.mark.process("git, rebase-onto-default.sh and push-branch.sh: a real pushed run branch carrying an unpushed "
                     "commit whose rebase conflicts, resolved by hand and re-recorded with --resolved, then pushed")
def test_5049_after_a_conflicted_rebase_resolved_by_hand_the_push_rebased_from_the_head_read_before_it_lands(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    push_branch = importlib.import_module("veri.push_branch")
    monkeypatch.setattr(importlib.import_module("veri.pointer_comment"), "after_push", lambda: None)
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    landed_env = {"VERI_ISSUE": "1", "VERI_ACTOR": "conductor", "VERI_PUSH_BACKOFF": "0", "VERI_PUSH_RETRIES": "0"}

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    new_bare_repo(origin)
    new_repo(seed)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")
    (clone / ".tdd").mkdir()
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    assert run_cli(push_branch, [], env=landed_env, cwd=clone)[0] == 0
    commit(clone, "file.txt", "the run's edit\n", "docs: regrade the prose the branch signed (#1)")
    commit(seed, "file.txt", "another run's edit\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    onto = git(seed, "rev-parse", "HEAD")
    pre = git(clone, "rev-parse", "HEAD")  # DRAFT-PR.md's `git rev-parse HEAD   # → <pre-rebase-sha>`
    assert run_cli(rebase_onto_default, [], cwd=clone, env={"VERI_STATE_LABEL_ISSUE": "1"})[0] == 1
    # The develop-rebase leaf redoes the rebase onto <onto-sha> and resolves it.
    subprocess.run(["git", "-C", str(clone), "rebase", onto], text=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (clone / "file.txt").write_text("both edits\n")
    git(clone, "add", "file.txt")
    git(clone, "-c", "core.editor=true", "rebase", "--continue")
    assert run_cli(rebase_onto_default, ["--resolved", onto], cwd=clone)[0] == 0
    tip = git(clone, "rev-parse", "HEAD")

    code, out, err = run_cli(push_branch, ["--rebased-from=%s" % pre], env=landed_env, cwd=clone)

    assert (code, git(origin, "rev-parse", "tdd/1-a-run")) == (0, tip), err


@pytest.mark.process("rebase-onto-default.sh refusing a bare --resolved as a real process")
def test_rebase_onto_default_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "rebase-onto-default.sh"), "--resolved"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (2, "")
    assert ran.stderr == ("rebase-onto-default: --resolved takes one <onto-sha>\n"
                          "usage: rebase-onto-default.sh [--graded-only] | --resolved <onto-sha>\n")


@pytest.mark.process("rebase-onto-default.sh over a git stand-in that moves origin's main right after the first fetch")
def test_rebase_onto_default_sh_fetches_again_and_rebases_onto_origin_main_that_moved_after_its_first_fetch_6932(
        monkeypatch, tmp_path):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    real = shutil.which("git")

    def git(repo, *args):
        return subprocess.run([real, "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    new_bare_repo(origin)
    new_repo(seed)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([real, "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    pre = git(clone, "rev-parse", "HEAD")
    before = git(origin, "rev-parse", "main")
    stand_in = tmp_path / "bin" / "git"
    stand_in.parent.mkdir()
    merged = tmp_path / "merged"
    stand_in.write_text(f"""#!/bin/sh
"{real}" "$@"; rc=$?
for a in "$@"; do
  if [ "$a" = fetch ] && [ ! -e "{merged}" ]; then
    : > "{merged}"
    (cd "{seed}" && echo c >> file.txt && "{real}" commit -qam "another run merges" &&
      "{real}" push -q "{origin}" main) >/dev/null 2>&1
  fi
done
exit $rc
""")
    stand_in.chmod(0o755)
    monkeypatch.setenv("PATH", f"{stand_in.parent}{os.pathsep}{os.environ['PATH']}")

    done = subprocess.run([str(SCRIPTS / "rebase-onto-default.sh"), "--graded-only"], cwd=clone, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    newest = git(origin, "rev-parse", "main")
    assert newest != before
    assert (done.returncode, done.stdout, done.stderr) == (0, f"{pre}\n{newest}\n", "")
    assert git(clone, "rev-parse", "HEAD~1") == newest
    assert git(clone, "log", "-1", "--format=%s") == "feat: a step's green commit (#1)"
