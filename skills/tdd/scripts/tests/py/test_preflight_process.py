"""Cases for veri/preflight.py that start a real process: detach-command.sh itself, not a fake of it."""
import hashlib
import importlib
import os
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo, origin_head_at
from stub_script import write_stub
from test_run_dir_process import bare_repository, separate_git_dir, submodule


@pytest.fixture
def detached(tmp_path, monkeypatch):
    """preflight_support.detached in a scratch run directory; every script it names is really run, and its argv kept in `.seen`."""
    support = importlib.import_module("veri.preflight_support")
    (tmp_path / ".tdd").mkdir()
    seen = []

    def run_script(name, *args, cwd=None, env=None):
        seen.append((os.path.basename(name), *args))
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(support, "run_script", run_script)

    def call(name, cmd):
        return support.detached(name, cmd, support.Job(str(tmp_path), dict(os.environ, VERI_POLL="0.05")))

    call.seen = seen
    return call


@pytest.mark.process("the real detach-command.sh, starting and waiting on a detached sh")
def test_a_compound_tier_command_is_run_by_the_real_detach_command_through_a_shell_and_its_output_is_recorded_4856(
        tmp_path, detached):
    code = detached("probe", "echo two words && echo more")

    tdd = tmp_path / ".tdd"
    assert (code, (tdd / "probe.exit").read_text().strip(), (tdd / "probe.out").read_text()) == (0, "0",
                                                                                                 "two words\nmore\n")
    assert detached.seen[0] == ("detach-command.sh", "start", "probe", "sh", "-c", "echo two words && echo more")


@pytest.mark.process("the real detach-command.sh, starting and waiting on a detached sh that fails")
def test_a_tier_command_that_fails_comes_back_non_zero_from_the_real_detach_command(tmp_path, detached):
    code = detached("red", "sh -c 'exit 7'")

    assert (code, (tmp_path / ".tdd" / "red.exit").read_text().strip()) == (1, "7")


def set_up_in(repo, monkeypatch):
    """preflight.set_up in <repo>, a resume when its ledger is committed: git and detect-test-command.sh really run there,
    every other script answers 0 (issue-worktree.sh with <repo>, gh with an empty issue body); returns (exit code, fast
    command)."""
    preflight = importlib.import_module("veri.preflight")

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "issue-worktree.sh":
            return 0, str(repo) + "\n", ""
        if base in ("git", "detect-test-command.sh"):
            proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
            return proc.returncode, proc.stdout, proc.stderr
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    try:
        return 0, preflight.set_up(preflight.Invocation("12", "slug", str(SCRIPTS / "detect-test-command.sh")))[1]
    except preflight.Stop as stop:
        set_up_in.stop = stop
        return stop.code, None


@pytest.mark.process("git init, commit, checkout, update-ref and symbolic-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
def test_a_resumed_run_reads_its_fast_command_at_the_branch_base_never_a_claude_md_the_branch_committed_4263(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "ledger and an edited fast line", **{".tdd__issue-12.md": "- [x] step\n",
                                                          "CLAUDE.md": "veri: fast tests: true\n"})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")

    assert set_up_in(repo, monkeypatch) == (0, "pytest -q")


@pytest.mark.process("git init and commit run for real in a scratch repository with no origin/HEAD, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
def test_a_fresh_run_with_no_branch_base_stops_with_exit_2_never_reading_the_working_trees_fast_command_4263(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    record = repo / ".tdd" / "issue-12-branch-base"

    assert (set_up_in(repo, monkeypatch), record.exists()) == ((2, None), False)


@pytest.mark.process("git init, commit, clone --bare, update-ref and remote add run for real in a scratch repository with a"
                     " bare origin whose HEAD is detached, then preflight.set_up's git and detect-test-command.sh calls"
                     " in it")
def test_a_fresh_launch_with_no_origin_head_and_a_remote_naming_no_default_branch_stops_at_step_3_naming_the_ref_6052(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(repo), str(origin))
    git(origin, "update-ref", "--no-deref", "HEAD", base)
    git(repo, "remote", "add", "origin", str(origin))
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)
    stop = set_up_in.stop if answer[0] else None

    assert (answer, stop and stop.step, stop and "refs/remotes/origin/HEAD" in stop.what, record.exists()) == (
        (2, None), 3, True, False), stop and stop.what


@pytest.mark.process("git init, commit, clone --bare, fetch and remote set-head run for real in a scratch repository with"
                     " a bare origin whose default branch is trunk, then preflight.set_up's git and"
                     " detect-test-command.sh calls in it")
def test_a_fresh_launch_with_no_origin_head_records_the_merge_base_with_the_remotes_default_branch_6052(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo", branch="trunk")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(repo), str(origin))
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "fetch", "-q", "origin")
    git(repo, "remote", "set-head", "origin", "--delete")
    commit_all(repo, "the local default branch ahead of origin's", **{"ahead.txt": "local\n"})
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "the issue's work", **{"work.txt": "done\n"})
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)

    assert (answer, record.read_text() if record.exists() else None,
            git(repo, "for-each-ref", "refs/remotes/origin/HEAD")) == ((0, "pytest -q"), base + "\n", "")


@pytest.mark.process("git init, commit, checkout, update-ref and symbolic-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
def test_a_fresh_launch_records_the_merge_base_of_head_and_origin_head_and_reads_its_fast_command_there_4374(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "an edited fast line", **{"CLAUDE.md": "veri: fast tests: true\n"})
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)

    assert (answer, record.read_text() if record.exists() else None) == ((0, "pytest -q"), base + "\n")


@pytest.mark.process("git init, commit, checkout, update-ref and symbolic-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
@pytest.mark.parametrize("outage", [True, False])
def test_a_fresh_launch_under_a_git_operations_outage_records_the_merge_base_with_the_local_default_branch(
        tmp_path, monkeypatch, outage):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    local = commit_all(repo, "the local default branch ahead of origin's", **{"ahead.txt": "local\n"})
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "the issue's work", **{"work.txt": "done\n"})
    (repo / ".tdd").mkdir(exist_ok=True)
    if outage:
        (repo / ".tdd" / "github-outage").write_text(
            "Incident with Git\tGit Operations, Pull Requests\t2026-11-16 05:59\t42\n")
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)

    assert (answer, record.read_text() if record.exists() else None) == (
        (0, "pytest -q"), (local if outage else base) + "\n")


@pytest.mark.process("git init, commit, checkout, clone --bare and config run for real in a scratch repository whose"
                     " origin's upload-pack marks each ask, then preflight.set_up's git and detect-test-command.sh"
                     " calls in it and one git ls-remote to origin")
def test_a_fresh_launch_under_a_git_operations_outage_with_no_origin_head_never_asks_origin_for_its_default_branch(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(repo), str(origin))
    asked = tmp_path / "origin-asked"
    spy = tmp_path / "upload-pack"
    write_stub(spy, 'touch "%s"\nexec git upload-pack "$@"\n' % asked)
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "config", "remote.origin.uploadpack", str(spy))
    commit_all(repo, "the local default branch ahead of origin's", **{"ahead.txt": "local\n"})
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "the issue's work", **{"work.txt": "done\n"})
    (repo / ".tdd").mkdir(exist_ok=True)
    (repo / ".tdd" / "github-outage").write_text(
        "Incident with Git\tGit Operations, Pull Requests\t2026-11-16 05:59\t42\n")
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)
    during = (answer, record.exists(), asked.exists())
    answered = git(repo, "ls-remote", "--symref", "origin", "HEAD")

    assert (during, "ref: refs/heads/main\tHEAD" in answered, asked.exists()) == (((2, None), False, False), True, True)


@pytest.mark.process("git init, commit, update-ref, symbolic-ref and worktree add run for real in a scratch repository,"
                     " then preflight.set_up's git and detect-test-command.sh calls in its linked worktree")
def test_a_fresh_launch_from_a_linked_worktree_reads_the_git_operations_outage_from_the_main_working_tree(
        tmp_path, monkeypatch):
    repo, linked = new_repo(tmp_path / "repo"), tmp_path / "linked"
    commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    local = commit_all(repo, "the local default branch ahead of origin's", **{"ahead.txt": "local\n"})
    git(repo, "worktree", "add", "-q", "-b", "issue-12", str(linked))
    commit_all(linked, "the issue's work", **{"work.txt": "done\n"})
    (repo / ".tdd").mkdir(exist_ok=True)
    (repo / ".tdd" / "github-outage").write_text(
        "Incident with Git\tGit Operations, Pull Requests\t2026-11-16 05:59\t42\n")
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(linked, monkeypatch)

    assert (answer, record.read_text() if record.exists() else None) == ((0, "pytest -q"), local + "\n")


@pytest.mark.process("git init, commit, checkout, update-ref and symbolic-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
def test_a_fresh_stacked_launch_records_the_merge_base_with_the_stack_it_was_cut_from_as_a_rebase_does_4374(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    claude = "veri: fast tests: pytest -q\nveri: stack branch: stack\n"
    commit_all(repo, "base", **{"CLAUDE.md": claude})
    origin_head_at(repo)
    stack = commit_all(repo, "the stack's work", **{"stacked.txt": "joined\n"})
    git(repo, "update-ref", "refs/remotes/origin/stack", stack)
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "an edited fast line", **{"CLAUDE.md": claude.replace("pytest -q", "true")})
    (repo / ".tdd").mkdir(exist_ok=True)
    (repo / ".tdd" / "issue-12-base").write_text("stack\n")
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)

    assert (answer, record.read_text() if record.exists() else None) == ((0, "pytest -q"), stack + "\n")


@pytest.mark.process("git init, commit, checkout and update-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
@pytest.mark.parametrize("outage", [True, False])
def test_a_fresh_stacked_launch_under_a_git_operations_outage_records_the_merge_base_with_the_local_stack(
        tmp_path, monkeypatch, outage):
    repo = new_repo(tmp_path / "repo")
    claude = "veri: fast tests: pytest -q\nveri: stack branch: stack\n"
    commit_all(repo, "base", **{"CLAUDE.md": claude})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "stack")
    remote = commit_all(repo, "the stack's work origin holds", **{"stacked.txt": "joined\n"})
    git(repo, "update-ref", "refs/remotes/origin/stack", remote)
    local = commit_all(repo, "the local stack ahead of origin's", **{"ahead.txt": "local\n"})
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "the issue's work", **{"work.txt": "done\n"})
    (repo / ".tdd").mkdir(exist_ok=True)
    (repo / ".tdd" / "issue-12-base").write_text("stack\n")
    if outage:
        (repo / ".tdd" / "github-outage").write_text(
            "Incident with Git\tGit Operations, Pull Requests\t2026-11-16 05:59\t42\n")
    record = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)

    assert (answer, record.read_text() if record.exists() else None) == (
        (0, "pytest -q"), (local if outage else remote) + "\n")


@pytest.mark.process("git init, commit, checkout and update-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
@pytest.mark.parametrize("outage", [True, False])
def test_a_fresh_stacked_launch_under_a_git_operations_outage_asks_origin_nothing_for_the_default_branch(
        tmp_path, monkeypatch, outage):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\nveri: stack branch: stack\n"})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "stack")
    stack = commit_all(repo, "the stack's work", **{"stacked.txt": "joined\n"})
    git(repo, "update-ref", "refs/remotes/origin/stack", stack)
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "the issue's work", **{"work.txt": "done\n"})
    (repo / ".tdd").mkdir(exist_ok=True)
    (repo / ".tdd" / "issue-12-base").write_text("stack\n")
    if outage:
        (repo / ".tdd" / "github-outage").write_text(
            "Incident with Git\tGit Operations, Pull Requests\t2026-11-16 05:59\t42\n")
    gitmod = importlib.import_module("veri.preflight").stack_branch.git
    network, asked = gitmod.network, []

    def spy(*args, **kwargs):
        asked.append(args)
        return network(*args, **kwargs)

    monkeypatch.setattr(gitmod, "network", spy)

    answer = set_up_in(repo, monkeypatch)

    assert (answer, [args for args in asked if "ls-remote" in args] != []) == ((0, "pytest -q"), not outage)


@pytest.mark.process("git init, commit, checkout, update-ref and symbolic-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
def test_a_resume_reads_its_fast_command_at_the_recorded_base_never_at_the_merge_base_of_a_rewritten_origin_head_4374(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "issue-12")
    rewritten = commit_all(repo, "a leaf's fast line", **{"CLAUDE.md": "veri: fast tests: true\n"})
    commit_all(repo, "ledger", **{".tdd__issue-12.md": "- [x] step\n"})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    git(repo, "update-ref", "refs/remotes/origin/main", rewritten)

    assert set_up_in(repo, monkeypatch) == (0, "pytest -q")


@pytest.mark.process("git init, commit, checkout, update-ref and symbolic-ref run for real in a scratch repository, then"
                     " preflight.set_up's git and detect-test-command.sh calls in it")
@pytest.mark.parametrize("record", ["missing", "unreadable", "origin/main", "off-branch", "deadbeef"])
def test_a_resume_whose_branch_base_record_is_missing_unreadable_not_hex_or_not_an_ancestor_stops_with_exit_2_naming_it_4374(
        tmp_path, monkeypatch, record):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "side")
    side = commit_all(repo, "off the branch", **{"side": "x\n"})
    git(repo, "checkout", "-q", "-b", "issue-12", base)
    commit_all(repo, "ledger", **{".tdd__issue-12.md": "- [x] step\n"})
    path = repo / ".tdd" / "issue-12-branch-base"
    if record == "unreadable":
        path.mkdir()
    elif record != "missing":
        path.write_text((side if record == "off-branch" else record) + "\n")

    code = set_up_in(repo, monkeypatch)
    what = set_up_in.stop.what if code[0] else None

    assert (code, what and str(path) in what) == ((2, None), True)


def carry_on_origin(repo, issue, text):
    """Give <repo> a bare origin whose refs/veri/runs/<issue> holds `.tdd/issue-<issue>-branch-base` as <text>, or
    no such ref when <text> is None."""
    origin = repo.parent / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], cwd=repo.parent, check=True, capture_output=True)
    git(repo, "remote", "add", "origin", str(origin))
    if text is None:
        return

    def plumb(*args, data):
        return subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True, text=True,
                              check=True).stdout.strip()

    blob = plumb("hash-object", "-w", "--stdin", data=text)
    inner = plumb("mktree", data="100644 blob %s\tissue-%s-branch-base\n" % (blob, issue))
    outer = plumb("mktree", data="040000 tree %s\t.tdd\n" % inner)
    records = git(repo, "commit-tree", outer, "-m", "records")
    git(repo, "push", "-q", "origin", "%s:refs/veri/runs/%s" % (records, issue))


@pytest.mark.process("git init, commit, checkout, update-ref, symbolic-ref and a push to a bare origin run for real in a"
                     " scratch repository, then preflight.set_up's git, fetch and detect-test-command.sh calls in it")
@pytest.mark.parametrize("carried", ["base", "origin/main", "off-branch", None])
def test_a_resume_with_no_local_record_restores_the_carried_branch_base_only_when_hex_and_an_ancestor_of_head_4374(
        tmp_path, monkeypatch, carried):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "side")
    side = commit_all(repo, "off the branch", **{"side": "x\n"})
    git(repo, "checkout", "-q", "-b", "issue-12", base)
    rewritten = commit_all(repo, "a leaf's fast line", **{"CLAUDE.md": "veri: fast tests: true\n"})
    commit_all(repo, "ledger", **{".tdd__issue-12.md": "- [x] step\n"})
    git(repo, "update-ref", "refs/remotes/origin/main", rewritten)
    carry_on_origin(repo, "12", None if carried is None else {"base": base, "off-branch": side}.get(carried, carried) + "\n")
    path = repo / ".tdd" / "issue-12-branch-base"

    answer = set_up_in(repo, monkeypatch)
    named = str(path) in set_up_in.stop.what if answer[0] else None

    assert (answer, named, path.read_text() if path.exists() else None) == (
        ((0, "pytest -q"), None, base + "\n") if carried == "base" else ((2, None), True, None))


@pytest.mark.process("git init, commit, checkout, update-ref, symbolic-ref and a push to a bare origin run for real in a"
                     " scratch repository, then preflight.set_up's git, fetch and detect-test-command.sh calls in it")
def test_a_resume_whose_local_record_is_unreadable_stops_with_exit_2_never_restoring_the_carried_one_4374(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    origin_head_at(repo)
    git(repo, "checkout", "-q", "-b", "issue-12")
    commit_all(repo, "ledger", **{".tdd__issue-12.md": "- [x] step\n"})
    carry_on_origin(repo, "12", base + "\n")
    path = repo / ".tdd" / "issue-12-branch-base"
    path.mkdir()

    answer = set_up_in(repo, monkeypatch)

    assert (answer, answer[0] and str(path) in set_up_in.stop.what, path.is_dir()) == ((2, None), True, True)


def step_one_in(repo, monkeypatch):
    """preflight.check_environment run from <repo>: git really runs there, every other call answers 0; returns its result,
    None when steps 1 and 2 passed."""
    preflight = importlib.import_module("veri.preflight")

    def run_script(name, *args, cwd=None, env=None):
        if os.path.basename(name) != "git":
            return 0, "", ""
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    monkeypatch.chdir(repo)
    return preflight.check_environment()


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in it")
def test_step_1_passes_when_the_only_untracked_path_is_a_worktree_registered_directly_under_the_root_4840(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"README": "x\n"})
    git(repo, "worktree", "add", "-q", ".claude-wt-x", "-b", "x")

    assert step_one_in(repo, monkeypatch) is None


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in it")
def test_step_1_passes_when_the_only_untracked_content_is_a_registered_worktree_below_an_untracked_parent_4840(
        tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"README": "x\n"})
    (repo / "sub").mkdir()
    git(repo, "worktree", "add", "-q", "sub/wt", "-b", "x")

    assert step_one_in(repo, monkeypatch) is None


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in it")
def test_step_1_still_refuses_an_untracked_directory_that_is_no_registered_worktree_beside_one_that_is_4840(
        tmp_path, monkeypatch, capsys):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"README": "x\n"})
    git(repo, "worktree", "add", "-q", ".claude-wt-x", "-b", "x")
    (repo / "junk").mkdir()
    (repo / "junk" / "notes.txt").write_text("x\n")

    code = step_one_in(repo, monkeypatch)

    assert (code, capsys.readouterr().out.splitlines()[-1]) == (1, "stopped at 1 git status --porcelain")


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then preflight step 1's git"
                     " calls in a subdirectory of it")
def test_step_1_run_from_a_subdirectory_passes_a_worktree_registered_under_the_root_4840(tmp_path, monkeypatch):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"src__main.py": "x\n"})
    git(repo, "worktree", "add", "-q", ".claude-wt-x", "-b", "x")

    assert step_one_in(repo / "src", monkeypatch) is None


@pytest.mark.process("rebase-onto-default.sh, push-branch.sh --rebased-from and git against a bare origin, all "
                     "real, in a handed-back worktree of a pushed run branch")
@pytest.mark.parametrize("reached_origin", ["pushed, then an unpushed local commit",
                                            "push-branch.sh, then a commit BAIL.md step 5 pushed with git push -u"])
def test_5049_a_resume_rebase_over_a_moved_main_pushes_the_rebased_branch_without_a_refusal(
        tmp_path, monkeypatch, run_cli, reached_origin):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)
    (other / "base.txt").write_text("base\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "base"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    (wt / "work.txt").write_text("work\n")
    for args in (["checkout", "-q", "-b", "tdd/12-x"], ["add", "-A"], ["add", "-f", ".tdd/issue-12.md"],
                 ["commit", "-q", "-m", "work"]):
        run(*args, cwd=wt)
    (wt / "later.txt").write_text("later\n")
    if reached_origin.startswith("pushed"):
        run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
        for args in (["add", "-A"], ["commit", "-q", "-m", "chore: a conductor commit never pushed (#12)"]):
            run(*args, cwd=wt)
    else:
        monkeypatch.setattr(importlib.import_module("veri.pointer_comment"), "after_push", lambda: None)
        pushed = run_cli(importlib.import_module("veri.push_branch"), [], cwd=str(wt),
                         env={**identity, "VERI_ISSUE": "12", "VERI_ACTOR": "conductor", "VERI_PUSH_RETRIES": "0"})
        assert pushed[0] == 0, pushed
        for args in (["add", "-A"], ["commit", "-q", "-m", "chore: the bail's ledger commit (#12)"],
                     ["push", "-q", "-u", "origin", "tdd/12-x"]):
            run(*args, cwd=wt)
    pre = run("rev-parse", "HEAD", cwd=wt).strip()
    (other / "moved.txt").write_text("moved\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "main moved"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "push-branch.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    events = wt / ".tdd" / "events.jsonl"
    tip = run("rev-parse", "HEAD", cwd=wt).strip()
    assert tip != pre
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            events.is_file() and "push-rejected" in events.read_text()) == (0, tip, False), out + err


@pytest.mark.process("preflight then resume-start with git and rebase-onto-default.sh real against a bare origin, the "
                     "develop-rebase leaf stubbed by a real git rebase that settles the conflict")
def test_5336_a_landed_blocker_behind_a_conflicting_sibling_is_in_head_before_the_retried_steps_first_leaf(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    resume_start = importlib.import_module("veri.resume_start")
    fused = importlib.import_module("veri.fused")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity, "GIT_EDITOR": "true"}

    def run(*args, cwd, check=True):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=check,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)
    (other / "shared.txt").write_text("base\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "base"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    (wt / "shared.txt").write_text("the done step's edit\n")
    for args in (["checkout", "-q", "-b", "tdd/12-x"], ["add", "-A"], ["add", "-f", ".tdd/issue-12.md"],
                 ["commit", "-q", "-m", "one (#12)"], ["push", "-q", "-u", "origin", "tdd/12-x"]):
        run(*args, cwd=wt)
    pre = run("rev-parse", "HEAD", cwd=wt).strip()
    (other / "test_blocker.py").write_text("def test_blocker():\n    pass\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "the coverage blocker (#11)"]):
        run(*args, cwd=other)
    blocker = run("rev-parse", "HEAD", cwd=other).strip()
    (other / "shared.txt").write_text("a sibling's edit\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "a sibling"], ["push", "-q", "origin", "HEAD:main"]):
        run(*args, cwd=other)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})
    assert "pre_rebase_sha=" + pre in out, out + err
    assert run("rev-parse", "HEAD", cwd=wt).strip() == pre

    (wt / ".tdd" / "issue-12-run-start").write_text("run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("## Acceptance criteria\n\n- [x] first\n- [ ] second\n")
    calls = []

    def leaf(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        calls.append((what,) + args[:2])
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            run("rebase", "origin/main", cwd=wt, check=False)
            (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
            run("add", "shared.txt", cwd=wt)
            run("-c", "core.editor=true", "rebase", "--continue", cwd=wt)
            (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
            return 0, "", ""
        if what == "extract-result.sh":
            return 0, "REBASE: RESOLVED\n", ""
        if what == "gh":
            return 0, "https://github.com/o/r/pull/77\n", ""
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        if what in ("next-unchecked.sh", "ledger-steps.sh"):
            return 0, "two ⟦criterion 2⟧\n", ""
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", leaf)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=identity)

    names = [c[0] for c in calls]
    assert code == 0, out + err
    assert subprocess.run(["git", "merge-base", "--is-ancestor", blocker, "HEAD"], cwd=wt, timeout=60).returncode == 0
    assert (wt / "test_blocker.py").is_file()
    assert "bail.sh" not in names
    assert names.index("rebase-onto-default.sh") < names.index("next-unchecked.sh")


@pytest.mark.process("git init, commit, clone and push run for real in scratch repositories, then preflight with git, "
                     "rebase-onto-default.sh and worktree-setup.sh real in a handed-back worktree")
def test_a_resume_rebase_that_changes_the_setup_line_runs_the_new_command_before_the_baseline_suite_6279(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    other = new_repo(tmp_path / "other")
    base = commit_all(other, "base", **{"CLAUDE.md": "veri: setup: `echo old >> setup-log`\n",
                                        ".gitignore": "".join(line + "\n" for line in (*rule, "setup-log"))})
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(other), str(origin))
    wt = tmp_path / ".tdd" / "wt" / "12"
    git(tmp_path, "clone", "-q", str(origin), str(wt))
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    git(wt, "add", "-f", ".tdd/issue-12.md")
    git(wt, "commit", "-q", "-m", "ledger")
    commit_all(other, "a longer setup line",
               **{"CLAUDE.md": "veri: setup: `echo old >> setup-log && echo new >> setup-log`\n"})
    git(other, "push", "-q", str(origin), "main")
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    log, at_baseline = wt / "setup-log", []

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "worktree-setup.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "detach-command.sh" and args[0] == "start":
            at_baseline.append(log.read_text())
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    assert (code, at_baseline[:1]) == (0, ["old\nold\nnew\n"]), out + err


@pytest.mark.process("git init, commit, clone and push run for real in scratch repositories, then preflight with git, "
                     "rebase-onto-default.sh and worktree-setup.sh real in a handed-back worktree")
@pytest.mark.parametrize("moved_main", [{"other.txt": "x\n"}, None], ids=["rebased-same-line", "nothing-rebased"])
def test_a_resume_that_leaves_the_setup_line_unchanged_runs_the_setup_command_once_6279(
        tmp_path, monkeypatch, run_cli, moved_main):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    other = new_repo(tmp_path / "other")
    base = commit_all(other, "base", **{"CLAUDE.md": "veri: setup: `echo old >> setup-log`\n",
                                        ".gitignore": "".join(line + "\n" for line in (*rule, "setup-log"))})
    origin = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(other), str(origin))
    wt = tmp_path / ".tdd" / "wt" / "12"
    git(tmp_path, "clone", "-q", str(origin), str(wt))
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    git(wt, "add", "-f", ".tdd/issue-12.md")
    git(wt, "commit", "-q", "-m", "ledger")
    if moved_main:
        commit_all(other, "main moves", **moved_main)
        git(other, "push", "-q", str(origin), "main")
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    log, at_baseline = wt / "setup-log", []

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "worktree-setup.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "detach-command.sh" and args[0] == "start":
            at_baseline.append(log.read_text())
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)
    code, out, err = run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    assert (code, at_baseline[:1], (wt / "other.txt").is_file()) == (0, ["old\n"], bool(moved_main)), out + err


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch")
def test_6423_a_resume_that_stops_at_rerecord_rebased_after_its_rebase_leaves_a_branch_the_next_resume_publishes(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    trace = tmp_path / "push-trace"
    rerecord = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what == "push-branch.sh" and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=dict(env or os.environ, GIT_TRACE=str(trace)))
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "tests-frozen.sh" and args[0] == "rerecord-rebased":
            return rerecord.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    move_main("moved.txt")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), rerecord) == (1, held, [0]), out + err

    move_main("moved-again.txt")
    code, out, err = resume()

    events = wt / ".tdd" / "events.jsonl"
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            trace.is_file() and "--force-with-lease=tdd/12-x:" + held in trace.read_text(),
            events.is_file() and "push-rejected" in events.read_text()) == (
                0, run("rev-parse", "HEAD", cwd=wt).strip(), True, False), out + err


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch")
def test_6423_a_resume_that_stops_at_the_second_worktree_setup_after_its_rebase_leaves_a_branch_the_next_resume_publishes(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    trace = tmp_path / "push-trace"
    # Each resume calls it twice: before the rebase, then after it.
    setups = [0, 1, 0, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what == "push-branch.sh" and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=dict(env or os.environ, GIT_TRACE=str(trace)))
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "worktree-setup.sh":
            return setups.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    move_main("moved.txt")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), setups) == (1, held, [0, 0]), out + err

    move_main("moved-again.txt")
    code, out, err = resume()

    events = wt / ".tdd" / "events.jsonl"
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            trace.is_file() and "--force-with-lease=tdd/12-x:" + held in trace.read_text(),
            events.is_file() and "push-rejected" in events.read_text()) == (
                0, run("rev-parse", "HEAD", cwd=wt).strip(), True, False), out + err


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch")
def test_6423_a_resume_that_stops_at_a_red_fast_tier_after_its_rebase_leaves_a_branch_the_next_resume_publishes(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    trace = tmp_path / "push-trace"
    fast_tier = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what == "push-branch.sh" and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=dict(env or os.environ, GIT_TRACE=str(trace)))
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "detach-command.sh" and args[:2] == ("wait", "preflight-fast-12"):
            return fast_tier.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    move_main("moved.txt")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), fast_tier) == (1, held, [0]), out + err

    move_main("moved-again.txt")
    code, out, err = resume()

    events = wt / ".tdd" / "events.jsonl"
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            trace.is_file() and "--force-with-lease=tdd/12-x:" + held in trace.read_text(),
            events.is_file() and "push-rejected" in events.read_text()) == (
                0, run("rev-parse", "HEAD", cwd=wt).strip(), True, False), out + err


@pytest.mark.process("two preflights and a bare push-branch.sh with git and rebase-onto-default.sh real against a bare "
                     "origin, in a handed-back worktree of a pushed run branch")
def test_6423_a_bail_push_after_a_stopped_resume_keeps_every_commit_and_tick_through_the_next_resume(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    (tmp_path / "bin").mkdir()
    write_stub(tmp_path / "bin" / "gh", "exit 1\n")
    monkeypatch.setenv("PATH", str(tmp_path / "bin") + os.pathsep + os.environ["PATH"])
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n- [ ] three ⟦criterion 3⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    ledger.write_text(ledger.read_text().replace("- [ ] two", "- [x] two"))
    run("add", "-f", ".tdd/issue-12.md", cwd=wt)
    run("commit", "-q", "-m", "tick two, never pushed", cwd=wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    rerecord = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "push-branch.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "tests-frozen.sh" and args[0] == "rerecord-rebased":
            return rerecord.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    def subjects(rev, cwd):
        return set(run("log", "--format=%s", rev, cwd=cwd).splitlines())

    def ticks(text):
        return {line for line in text.splitlines() if line.startswith("- [x]")}

    held_subjects, held_ticks = subjects("HEAD", wt), ticks(ledger.read_text())
    move_main("moved.txt")
    code, out, err = resume()
    assert (code, rerecord) == (1, [0]), out + err

    metrics = "metrics: what bailing on #12 cost (#12)"
    (wt / ".tdd" / "issue-12-metrics.md").write_text("cost\n")
    run("add", "-f", ".tdd/issue-12-metrics.md", cwd=wt)
    run("commit", "-q", "-m", metrics, "--", ".tdd/issue-12-metrics.md", cwd=wt)
    bail_push = subprocess.run([str(SCRIPTS / "push-branch.sh")], cwd=wt, env=env, capture_output=True, text=True,
                               timeout=60)

    move_main("moved-again.txt")
    code, out, err = resume()

    published = subjects("tdd/12-x", origin)
    assert (bail_push.returncode, code, held_subjects - published, metrics in published,
            held_ticks - ticks(run("show", "tdd/12-x:.tdd/issue-12.md", cwd=origin)),
            "moved-again.txt" in published) == (0, 0, set(), True, set(), True), bail_push.stderr + out + err


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch another writer moves between them")
def test_6423_after_a_stopped_resume_another_writers_commit_still_refuses_the_next_resumes_push(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def commit_and_push(repo, name, ref):
        (repo / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:" + ref]):
            run(*args, cwd=repo)

    commit_and_push(other, "base.txt", "main")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    rerecord = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "push-branch.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "tests-frozen.sh" and args[0] == "rerecord-rebased":
            return rerecord.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    commit_and_push(other, "moved.txt", "main")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), rerecord) == (1, held, [0]), out + err

    writer = tmp_path / "writer"
    run("clone", "-q", "-b", "tdd/12-x", str(origin), str(writer), cwd=tmp_path)
    commit_and_push(writer, "theirs.txt", "tdd/12-x")
    theirs = run("rev-parse", "HEAD", cwd=writer).strip()
    commit_and_push(other, "moved-again.txt", "main")
    code, out, err = resume()

    assert (code, "another writer moved the branch" in err,
            run("rev-parse", "tdd/12-x", cwd=origin).strip()) == (1, True, theirs), out + err


@pytest.mark.process("git makes a submodule or --separate-git-dir checkout, then check_readiness's git calls run in it")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_check_readiness_skips_the_permission_rows_on_the_checkouts_own_record_6671(
        tmp_path, monkeypatch, capsys, make_checkout):
    readiness = importlib.import_module("veri.preflight_readiness")
    checkout = make_checkout(tmp_path)
    (checkout / ".tdd").mkdir()
    origin = hashlib.sha256(git(checkout, "remote", "get-url", "origin").encode()).hexdigest()
    version = readiness.ready_check.PERMISSIONS_CHECK_VERSION
    (checkout / ".tdd" / "permissions-checked").write_text(
        f"login=octo\norigin={origin}\nversion={version}\ndate=2026-01-02\n")
    ready_checks = []

    def run_script(name, *args, cwd=None, env=None):
        if os.path.basename(name) == "ready-check.sh":
            ready_checks.append(args)
            return 0, "", ""
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(readiness.preflight_support, "run_script", run_script)
    monkeypatch.chdir(checkout)

    answer = readiness.check_readiness('{"login": "octo"}')

    assert (answer, ready_checks) == (None, [("--no-suites", "--no-permissions")])
    assert "permission rows skipped: checked 2026-01-02\n" in capsys.readouterr().out


@pytest.mark.process("git makes a bare repository and its linked worktree, then check_readiness's git calls run in it")
def test_check_readiness_runs_the_permission_rows_and_leaves_a_bare_repositorys_record_alone_6671(
        tmp_path, monkeypatch, capsys):
    readiness = importlib.import_module("veri.preflight_readiness")
    bare = bare_repository(tmp_path)
    linked = tmp_path / "linked"
    git(bare, "worktree", "add", "-q", str(linked), "-b", "r")
    (bare / ".tdd").mkdir()
    origin = hashlib.sha256(git(linked, "remote", "get-url", "origin").encode()).hexdigest()
    version = readiness.ready_check.PERMISSIONS_CHECK_VERSION
    record = f"login=octo\norigin={origin}\nversion={version}\ndate=2026-01-02\n"
    (bare / ".tdd" / "permissions-checked").write_text(record)
    passing = "".join(f"ok    {name}\n" for name in readiness.ready_check.permission_row_names())
    ready_checks = []

    def run_script(name, *args, cwd=None, env=None):
        if os.path.basename(name) == "ready-check.sh":
            ready_checks.append(args)
            return 0, passing, ""
        proc = subprocess.run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
        return proc.returncode, proc.stdout, proc.stderr

    monkeypatch.setattr(readiness.preflight_support, "run_script", run_script)
    monkeypatch.chdir(linked)

    answer = readiness.check_readiness('{"login": "octo"}')

    assert (answer, ready_checks) == (None, [("--no-suites",)])
    assert (bare / ".tdd" / "permissions-checked").read_text() == record
    assert "permission rows skipped" not in capsys.readouterr().out
