"""In-process cases for veri/stack_recover.py, the module stack-recover.sh is a shim over (PRD 033.3): git (git.out,
git.network), GitHub (github.gh_api), the stack branch stack-branch.sh names (stack_branch.named) and the sibling scripts
it runs (stack_fix.script) are injected in-process, so no case starts a process."""
import importlib
import os
import re

import pytest
from stack_recover_support import BASE, TIP, World


@pytest.fixture
def stack_recover():
    return importlib.import_module("veri.stack_recover")


def test_an_argument_exits_2_with_the_usage_line_and_the_shim_execs_the_module(monkeypatch, tmp_path, run_cli,
                                                                               stack_recover):
    world = World(monkeypatch, tmp_path)
    shim = os.path.join(os.path.dirname(os.path.dirname(stack_recover.__file__)), "stack-recover.sh")

    code, out, err = run_cli(stack_recover, ["--now"])

    with open(shim, encoding="utf-8") as f:
        text = f.read()
    assert (code, out, err, world.log) == (2, "", "usage: stack-recover.sh\n", []), err
    assert text.split("\n", 1)[0] == "#!" + "/bin/sh" and '"$(dirname "$0")/veri/stack_recover.py"' in text, text


def test_while_the_outage_file_exists_it_exits_2_in_one_stderr_line_before_any_read_or_lock(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, named=AssertionError("stack-branch.sh was read"))
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "github-outage").write_text("")

    code, out, err = run_cli(stack_recover, [])

    assert (code, out, err.count("\n"), world.log) == (2, "", 1, []), err
    assert "outage" in err and err.startswith("stack-recover: "), err


LINE = "CLAUDE.md: the line 'veri: stack branch:' names no branch"


@pytest.mark.parametrize("refused, code, said", [
    (False, 3, "stack-branch.sh exits 3"),
    (True, 2, "stack-branch.sh exits 2: " + LINE),
])
def test_stack_branch_sh_exiting_3_exits_3_and_exiting_2_exits_2_naming_it_locking_nothing(
        monkeypatch, tmp_path, run_cli, stack_recover, refused, code, said):
    named = importlib.import_module("veri.stack_branch").Refused(LINE) if refused else None
    world = World(monkeypatch, tmp_path, named=named)

    got, out, err = run_cli(stack_recover, [])

    assert (got, out, err.count("\n"), said in err, world.log) == (code, "", 1, True, []), err


@pytest.mark.parametrize("failing", ["take", "fetch"])
def test_takes_the_merge_lock_then_fetches_and_a_failed_take_or_fetch_exits_2_naming_it_the_lock_freed(
        monkeypatch, tmp_path, run_cli, stack_recover, failing):
    pid = str(os.getpid())
    world = World(monkeypatch, tmp_path, answers={"merge-lock.sh": (2, "")} if failing == "take" else None,
                  fetch=(128, "fatal: unable to access origin") if failing == "fetch" else (0, ""))

    code, out, err = run_cli(stack_recover, [])

    take, fetch, release = ("merge-lock.sh", "take", "--pid", pid), ("git", "fetch", "--prune", "origin"), (
        "merge-lock.sh", "release", "--pid", pid)
    assert (code, out, err.count("\n"), world.log) == (
        2, "", 1, [take] if failing == "take" else [take, fetch, release]), err
    assert ("merge-lock.sh take" if failing == "take" else "unable to access origin") in err, err


@pytest.mark.parametrize("refs", [
    {"refs/remotes/origin/stack": BASE},
    {"refs/heads/stack": BASE, "refs/remotes/origin/stack": BASE},
    {"refs/heads/stack": BASE, "refs/remotes/origin/stack": TIP},
], ids=["absent", "at-origin", "behind-origin"])
def test_a_local_stack_absent_at_origin_or_behind_it_exits_3_in_one_line_nothing_pushed_the_lock_freed(
        monkeypatch, tmp_path, run_cli, stack_recover, refs):
    world = World(monkeypatch, tmp_path, refs=refs)

    code, out, err = run_cli(stack_recover, [])

    assert (code, out, err.count("\n"), "nothing to push" in err, world.pushed, world.scripts[-1][:2]) == (
        3, "", 1, True, [], ("merge-lock.sh", "release")), err


@pytest.mark.parametrize("moved", ["diverged", "deleted"])
def test_origin_stack_not_an_ancestor_of_the_local_stack_or_gone_exits_1_naming_it_nothing_pushed_the_lock_freed(
        monkeypatch, tmp_path, run_cli, stack_recover, moved):
    if moved == "diverged":
        world = World(monkeypatch, tmp_path, ancestors=())
    else:
        world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP})

    code, out, err = run_cli(stack_recover, [])

    named = [TIP in err, BASE in err] if moved == "diverged" else [TIP in err, "origin/stack" in err]
    assert (code, out, err.count("\n"), named, world.pushed, world.scripts[-1][:2]) == (
        1, "", 1, [True, True], [], ("merge-lock.sh", "release")), err


NAMED = re.compile(r"ztrange|mario|ferreira|github\.com/\w|#[0-9]+|[\"'/](main|master)\b|[\"']stack[\"']"
                   r"|ready-for-agent|refactor-owed|author-read|[\"'](priority|bug|legacy|refactor)[\"']|gates",
                   re.IGNORECASE)


def test_stack_recover_and_its_shim_name_no_repository_issue_branch_label_or_person(stack_recover):
    shim = os.path.join(os.path.dirname(os.path.dirname(stack_recover.__file__)), "stack-recover.sh")
    named = []
    for path in (stack_recover.__file__, shim):
        with open(path, encoding="utf-8") as f:
            named += ["%s:%d: %s" % (os.path.basename(path), n, line) for n, line in enumerate(f, 1)
                      if NAMED.search(line)]

    assert named == []


def test_an_unusable_settle_window_tunable_exits_2_naming_it_before_any_read_or_lock(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, named=AssertionError("stack-branch.sh was read"))

    code, out, err = run_cli(stack_recover, [], env={"VERI_MERGE_SETTLE_READS": "zero"})

    assert (code, out, err.count("\n"), "VERI_MERGE_SETTLE_READS" in err, world.log) == (2, "", 1, True, []), err
