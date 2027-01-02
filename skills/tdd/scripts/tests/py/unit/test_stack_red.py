"""In-process cases for veri/stack_red.py, the module stack-red.sh is a shim over (PRD 034.3a): the stack's span and
GitHub's workflow-run read are injected in-process, so no case starts a process."""
import importlib
import os

import pytest


@pytest.fixture
def stack_red():
    return importlib.import_module("veri.stack_red")


def run(n, status="completed", conclusion="failure"):
    """Run <n>: created at second <n>, so a higher n is newer."""
    return ("%040x" % n, "https://github.com/o/r/actions/runs/%d" % n, status, conclusion, "2026-11-16T10:00:%02dZ" % n,
            1, 1)


class World:
    """The stack's span as stack_branch.ahead answers it, the runs github_stack.workflow_runs lists, and every branch read."""

    def __init__(self, monkeypatch, stack_red, runs, span=("stack", "trunk", [])):
        self.read = []

        def ahead(root):
            if isinstance(span, BaseException):
                raise span
            return span

        def workflow_runs(branch):
            self.read.append(branch)
            if isinstance(runs, BaseException):
                raise runs
            return list(runs)

        monkeypatch.setattr(stack_red.stack_branch, "ahead", ahead)
        monkeypatch.setattr(stack_red.github_stack, "workflow_runs", workflow_runs)


@pytest.mark.parametrize("conclusion", ["failure", "timed_out"])
def test_prints_the_head_sha_url_and_conclusion_of_a_red_latest_answer_on_one_line_and_exits_0(
        monkeypatch, run_cli, stack_red, conclusion):
    world = World(monkeypatch, stack_red, [run(1, conclusion="success"), run(2, conclusion=conclusion)])

    got = run_cli(stack_red, [])

    assert (got, world.read) == ((0, "%040x https://github.com/o/r/actions/runs/2 %s\n" % (2, conclusion), ""), ["stack"])


@pytest.mark.parametrize("newer", [run(3, "in_progress", None), run(3, "queued", None), run(3, conclusion="cancelled")])
def test_a_newer_run_in_progress_or_concluded_cancelled_is_skipped_for_the_newest_older_completed_one(
        monkeypatch, run_cli, stack_red, newer):
    World(monkeypatch, stack_red, [newer, run(1, conclusion="success"), run(2)])

    code, out, _ = run_cli(stack_red, [])

    assert (code, out.split()[:1]) == (0, ["%040x" % 2])


@pytest.mark.parametrize("runs, said", [
    ([run(1), run(2, conclusion="success")], "success"),
    ([run(1), run(2, conclusion="neutral")], "neutral"),
    ([run(1), run(2, conclusion="skipped"), run(3, "in_progress", None)], "skipped"),
    ([], "not answered"),
    ([run(1, "in_progress", None), run(2, "queued", None)], "not answered"),
    ([run(1, conclusion="cancelled"), run(2, conclusion="cancelled")], "not answered"),
])
def test_exits_3_printing_nothing_when_the_latest_answer_is_green_or_no_run_answered_saying_which_on_stderr(
        monkeypatch, run_cli, stack_red, runs, said):
    World(monkeypatch, stack_red, runs)

    code, out, err = run_cli(stack_red, [])

    assert (code, out, err.count("\n"), err.startswith("stack-red: "), said in err) == (3, "", 1, True, True), err


@pytest.mark.parametrize("given, said", [
    ("no answer", "the workflow runs of stack: HTTP 502"),
    ("fetch", "fetch origin got no answer"),
    ("refused", "CLAUDE.md: the line names the default branch"),
    ("unnamed", "names no stack branch"),
])
def test_exits_2_with_one_stderr_line_when_github_or_a_fetch_gives_no_answer_or_stack_branch_does_not_exit_0(
        monkeypatch, run_cli, stack_red, given, said):
    runs = stack_red.github.NoAnswer("", "the workflow runs of stack: HTTP 502") if given == "no answer" else [run(1)]
    span = {"no answer": ("stack", "trunk", []), "unnamed": None,
            "fetch": stack_red.stack_branch.Refused("fetch origin got no answer (exit 128): timeout"),
            "refused": stack_red.stack_branch.Refused("CLAUDE.md: the line names the default branch")}[given]
    World(monkeypatch, stack_red, runs, span=span)

    code, out, err = run_cli(stack_red, [])

    assert (code, out, err.count("\n"), err.startswith("stack-red: "), said in err) == (2, "", 1, True, True), err


def test_exits_2_naming_its_usage_when_given_an_argument(monkeypatch, run_cli, stack_red):
    World(monkeypatch, stack_red, [run(1)])

    code, out, err = run_cli(stack_red, ["stack"])

    assert (code, out, "usage: stack-red.sh" in err) == (2, "", True)


def on(n, head, status="completed", conclusion="failure", attempt=1, workflow=1):
    """Run <n> (created at second <n>) of workflow <workflow> on the head commit sha(<head>), at its attempt <attempt>."""
    return ("%040x" % head, "https://github.com/o/r/actions/runs/%d" % n, status, conclusion,
            "2026-11-16T10:00:%02dZ" % n, attempt, workflow)


@pytest.mark.parametrize("runs, expected", [
    ([on(1, 7), on(2, 5, conclusion="success"), on(3, 7, "in_progress", None)], (0, 1)),
    ([on(1, 7), on(2, 5, conclusion="success"), on(3, 7, conclusion="cancelled"), on(4, 7, "queued", None)], (0, 1)),
    ([on(1, 7, conclusion="success"), on(2, 5), on(3, 7, "in_progress", None)], (3, None)),
    ([on(1, 5, conclusion="success"), on(2, 6), on(3, 7, "in_progress", None)], (0, 2)),
    ([on(1, 5), on(2, 6, conclusion="success"), on(3, 7, "in_progress", None)], (3, None)),
])
def test_a_newest_run_not_completed_is_answered_by_the_newest_completed_run_on_its_own_head_else_the_branchs(
        monkeypatch, run_cli, stack_red, runs, expected):
    World(monkeypatch, stack_red, runs)

    code, out, err = run_cli(stack_red, [])

    code_wanted, n = expected
    assert (code, out.split()[1:2]) == (code_wanted, ["https://github.com/o/r/actions/runs/%d" % n] if n else []), err


def attempts(monkeypatch, stack_red, answers):
    """github_stack.run_attempt swapped for an in-process fake answering (status, conclusion) per (run id, attempt), or
    raising what it is given; every read recorded."""
    read = []

    def run_attempt(run_id, attempt):
        read.append((run_id, attempt))
        answer = answers[(run_id, attempt)]
        if isinstance(answer, BaseException):
            raise answer
        return answer

    monkeypatch.setattr(stack_red.github_stack, "run_attempt", run_attempt, raising=False)
    return read


@pytest.mark.parametrize("previous, code", [(("completed", "failure"), 0), (("completed", "success"), 3)])
def test_a_re_run_in_progress_is_answered_by_its_own_previous_attempt_never_by_an_older_run_on_the_branch(
        monkeypatch, run_cli, stack_red, previous, code):
    World(monkeypatch, stack_red, [on(1, 5, conclusion="success"), on(3, 7, "in_progress", None, attempt=2)])
    read = attempts(monkeypatch, stack_red, {("3", 1): previous})

    got, out, err = run_cli(stack_red, [])

    assert (got, out, read) == (code, "%040x https://github.com/o/r/actions/runs/3 failure\n" % 7 if code == 0 else "",
                                [("3", 1)]), err


@pytest.mark.parametrize("previous", [None, ("in_progress", None)])
def test_a_re_runs_previous_attempt_that_cannot_be_read_is_exit_2_never_green(monkeypatch, run_cli, stack_red, previous):
    World(monkeypatch, stack_red, [on(1, 5, conclusion="success"), on(2, 7, "in_progress", None, attempt=3)])
    attempts(monkeypatch, stack_red, {("2", 2): previous or stack_red.github.NoAnswer("", "HTTP 502")})

    code, out, err = run_cli(stack_red, [])

    assert (code, out, err.count("\n"), err.startswith("stack-red: ")) == (2, "", 1, True), err


def test_a_re_run_walks_its_earlier_attempts_past_a_cancelled_one_to_the_first_that_answered(
        monkeypatch, run_cli, stack_red):
    World(monkeypatch, stack_red, [on(1, 5, conclusion="success"), on(3, 7, "in_progress", None, attempt=3)])
    read = attempts(monkeypatch, stack_red, {("3", 2): ("completed", "cancelled"), ("3", 1): ("completed", "failure")})

    code, out, err = run_cli(stack_red, [])

    assert (code, out, read) == (0, "%040x https://github.com/o/r/actions/runs/3 failure\n" % 7, [("3", 2), ("3", 1)]), err


def test_a_listed_run_cancelled_at_a_later_attempt_keeps_the_answer_of_its_earlier_attempt(
        monkeypatch, run_cli, stack_red):
    World(monkeypatch, stack_red, [on(1, 5, conclusion="success"), on(3, 7, conclusion="cancelled", attempt=2)])
    attempts(monkeypatch, stack_red, {("3", 1): ("completed", "failure")})

    code, out, err = run_cli(stack_red, [])

    assert (code, out) == (0, "%040x https://github.com/o/r/actions/runs/3 failure\n" % 7), err


def test_a_run_whose_earlier_attempts_were_all_cancelled_falls_to_the_same_head_rule(monkeypatch, run_cli, stack_red):
    World(monkeypatch, stack_red, [on(1, 7), on(2, 5, conclusion="success"), on(3, 7, "in_progress", None, attempt=2)])
    attempts(monkeypatch, stack_red, {("3", 1): ("completed", "cancelled")})

    code, out, err = run_cli(stack_red, [])

    assert (code, out) == (0, "%040x https://github.com/o/r/actions/runs/1 failure\n" % 7), err


def test_a_later_green_workflow_on_the_same_head_does_not_hide_a_red_one(monkeypatch, run_cli, stack_red):
    World(monkeypatch, stack_red, [on(1, 7, workflow=11), on(2, 7, conclusion="success", workflow=12)])

    code, out, err = run_cli(stack_red, [])

    assert (code, out) == (0, "%040x https://github.com/o/r/actions/runs/1 failure\n" % 7), err


def test_a_green_workflow_beside_one_that_gives_no_answer_is_exit_2(monkeypatch, run_cli, stack_red):
    World(monkeypatch, stack_red, [on(1, 7, "in_progress", None, attempt=2, workflow=12),
                                   on(2, 7, conclusion="success", workflow=11)])
    attempts(monkeypatch, stack_red, {("1", 1): stack_red.github.NoAnswer("", "HTTP 502")})

    code, out, err = run_cli(stack_red, [])

    assert (code, out, err.startswith("stack-red: ")) == (2, "", True), err


class Outage:
    """An outage's main working tree: `.git` a directory, `.tdd/github-outage` present, `.tdd/stack-local-red` holding
    <red> when given; the stack the CLAUDE.md names as stack_branch.named answers it, and GitHub refusing any read."""

    def __init__(self, tmp_path, monkeypatch, stack_red, red=None, named="stack"):
        self.clone = str(tmp_path / "clone")
        os.makedirs(os.path.join(self.clone, ".git"))
        os.makedirs(os.path.join(self.clone, ".tdd"))
        open(os.path.join(self.clone, ".tdd", "github-outage"), "w").close()
        self.red = os.path.join(self.clone, ".tdd", "stack-local-red")
        if red is not None:
            with open(self.red, "w") as f:
                f.write(red)
        self.asked = []

        def name(root, remote=True):
            self.asked.append(remote)
            if isinstance(named, BaseException):
                raise named
            return named

        def online(*args):
            raise AssertionError("GitHub or origin read during an outage: %r" % (args,))

        monkeypatch.setattr(stack_red.stack_branch, "named", name)
        monkeypatch.setattr(stack_red.stack_branch, "ahead", online)
        monkeypatch.setattr(stack_red.github_stack, "workflow_runs", online)


def test_during_an_outage_a_stack_local_red_file_prints_its_sha_path_and_local_and_exits_0_with_no_github_call(
        tmp_path, monkeypatch, run_cli, stack_red):
    world = Outage(tmp_path, monkeypatch, stack_red, red="abc1234\nFAILED tests/a.py::b\n")

    got = run_cli(stack_red, [], cwd=world.clone)

    assert (got, world.asked) == ((0, "abc1234 %s local\n" % world.red, ""), [False])


def test_during_an_outage_with_no_stack_local_red_file_it_exits_3_printing_nothing_with_no_github_call(
        tmp_path, monkeypatch, run_cli, stack_red):
    world = Outage(tmp_path, monkeypatch, stack_red)

    code, out, err = run_cli(stack_red, [], cwd=world.clone)

    assert (code, out, err.count("\n"), err.startswith("stack-red: "), world.asked) == (3, "", 1, True, [False]), err


@pytest.mark.parametrize("red, named", [
    ("", "stack"),
    ("not a sha\n", "stack"),
    ("abc1234\n", None),
    ("abc1234\n", "refused"),
])
def test_during_an_outage_an_unreadable_stack_local_red_or_no_stack_named_is_exit_2_with_no_github_call(
        tmp_path, monkeypatch, run_cli, stack_red, red, named):
    if named == "refused":
        named = stack_red.stack_branch.Refused("CLAUDE.md: the line names the default branch")
    world = Outage(tmp_path, monkeypatch, stack_red, red=red, named=named)

    code, out, err = run_cli(stack_red, [], cwd=world.clone)

    assert (code, out, err.count("\n"), err.startswith("stack-red: ")) == (2, "", 1, True), err
