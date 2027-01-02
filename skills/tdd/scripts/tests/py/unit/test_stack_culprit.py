"""In-process cases for veri/stack_culprit.py, the module stack-culprit.sh is a shim over (PRD 034.3b): git and the
alone runs are answered by fake_processes, GitHub's reads and comment by its public functions, and the stack's name and
the one-test-file command come from a CLAUDE.md under tmp_path, so no case starts a process."""
import functools
import importlib

import pytest

from gh_login import answer_user


@pytest.fixture
def culprit():
    return importlib.import_module("veri.stack_culprit")


def sha(n):
    return "%040x" % n


def log(*targets):
    """A `gh run view --log-failed` log naming each target as pytest's FAILED line, with gh's prefix and a BOM."""
    return "".join("tests\tRun make test\t﻿2026-11-16T10:00:%02d.1234567Z FAILED %s - assert 0\n" % (n, t)
                   for n, t in enumerate(targets))


class World:
    """The stack (subjects, oldest first, sha(1) up), what each read answers, which cases are red at which commits, and
    every alone run, worktree step and comment made."""

    def __init__(self, monkeypatch, culprit, fake_processes, tmp_path, subjects, red=None,
                 cases=("t/test_a.py::test_x",), reds=None, absent=(), tested=(), runs=None, failed_log=None,
                 fetch=0, stack=True, pulls=("pull",), comments=(), add=True, alone=None, removed=True, alone_at=None,
                 command='make test TESTS="$1"', checkout=True):
        self.alone, self.steps, self.posted, self.checked = [], [], [], []
        self.logs = []
        self.top = str(tmp_path)
        commits = [(sha(n + 1), subject) for n, subject in enumerate(subjects)]
        self.red = red or (commits[-1][0] if commits else sha(99))
        reds = reds or {}
        declared = [("stack branch", stack and "stack"), ("one test file", command)]
        (tmp_path / "CLAUDE.md").write_text("".join("veri: %s: %s\n" % line for line in declared if line[1]))
        monkeypatch.chdir(tmp_path)

        def git(line, **kwargs):
            argv = processes.argvs[-1]
            args = argv[3:] if argv[1] == "-C" else argv[1:]
            if args[0] == "check-ref-format":
                return 0, "", ""
            if args[0] == "symbolic-ref":
                return 0, "origin/trunk\n", ""
            if args[0] == "ls-remote":
                return 0, "ref: refs/heads/trunk\tHEAD\n", ""
            if args[0] == "fetch":
                return fetch, "", ""
            if args == ["rev-parse", "--show-toplevel"]:
                return 0, self.top + "\n", ""
            if args[:3] == ["rev-parse", "--verify", "--quiet"]:
                return 0, sha(0) + "\n", ""
            if args[0] == "log":
                return 0, "".join("%s %s\n" % commit for commit in commits), ""
            if args[:2] == ["checkout", "--detach"]:
                if checkout:
                    self.steps.append(("checkout", argv[2], args[-1]))
                    self.at = args[-1]
                return (0 if checkout else 1), "", ""
            if args[:2] == ["cat-file", "-e"]:
                return (1 if tuple(args[2].split(":", 1)) in absent else 0), "", ""
            if args[:3] == ["worktree", "add", "--detach"]:
                self.steps.append(("add", args[3], args[4]))
                return (0 if add else 1), "", ""
            assert args[:3] == ["worktree", "remove", "--force"], args
            self.steps.append(("remove", args[3]))
            return (0 if removed else 1), "", ""

        def run_alone(line, **kwargs):
            target = processes.argvs[-1][-1]
            self.alone.append((self.at, target))
            if alone_at and self.at in alone_at:
                code, output = alone_at[self.at]
            elif alone is not None:
                code, output = alone
            elif target in reds.get(self.at, ()):
                code, output = 1, "FAILED %s - AssertionError: red at %s\n" % (target, self.at[-2:])
            else:
                code, output = 0, "1 passed\n"
            return (-9 if code is None else code), output, ""

        processes = fake_processes.answers({"git ": git, "sh -c": run_alone, "gh api user": (1, "", "no login\n")})

        def workflow_runs(branch):
            if isinstance(runs, BaseException):
                raise runs
            return list(runs) if runs is not None else [
                (self.red, "https://github.com/o/r/actions/runs/42", "completed", "failure", "2026-11-16T10:00:00Z", 1, 7)]

        def run_failed_log(run_id, attempt=None):
            self.logs.append((run_id, attempt))
            if isinstance(failed_log, BaseException):
                raise failed_log
            return failed_log if failed_log is not None else log(*cases)

        def check_runs(commit):
            self.checked.append(commit)
            return [("completed", "success")] if commit in tested else [("completed", "failure")]

        def stack_pulls(head, base):
            if isinstance(pulls, BaseException):
                raise pulls
            return [type("P", (), {"number": 5, "html_url": "https://github.com/o/r/pull/5"})() for _ in pulls]

        def issue_comments(number):
            return [body if isinstance(body, dict) else
                    {"body": body, "author_association": "OWNER", "user": {"login": "owner"}} for body in comments]

        def comment_post(number, body):
            self.posted.append((number, body))

        monkeypatch.setattr(culprit.github_stack, "workflow_runs", workflow_runs)
        monkeypatch.setattr(culprit.github_stack, "run_failed_log", run_failed_log)
        monkeypatch.setattr(culprit.github_stack, "check_runs", check_runs)
        monkeypatch.setattr(culprit.github_stack, "stack_pulls", stack_pulls)
        monkeypatch.setattr(culprit.github, "issue_comments", issue_comments)
        monkeypatch.setattr(culprit.github, "gh_comment_post", comment_post)


@pytest.fixture
def stacked(monkeypatch, culprit, fake_processes, tmp_path):
    """World over this case's own fakes: `stacked(subjects, ...)`."""
    return functools.partial(World, monkeypatch, culprit, fake_processes, tmp_path)


def test_runs_at_most_the_first_5_cases_the_failed_log_names_saying_on_stderr_how_many_it_did_not_run(
        run_cli, culprit, stacked):
    cases = ["t/test_%s.py::test_x" % c for c in "abcdefgh"]
    world = stacked(["feat: a (#1)"], cases=cases + cases[:1])

    code, _, err = run_cli(culprit, [sha(1)])

    assert ([target for _, target in world.alone], "3" in err and "not run" in err) == (cases[:5], True), err


@pytest.mark.parametrize("subjects, tested, ends", [
    (["feat: a (#1)", "feat: b (#2)", "fix: a again (#1)", "feat: c (#3)"], (), [1, 2, 3, 4]),
    (["feat: a (#1)", "feat: b (#2)", "fix: b (#2)", "docs: names none", "feat: c (#3)", "fix: c (#3)"], (1,), [4, 6]),
    (["feat: a (#1)", "feat: b (#2)", "fix: b (#2)", "feat: c (#3)"], (1, 3), [4]),
    (["feat: a (#1)", "feat: b (#2)", "fix: a again (#1)", "feat: c (#3)"], (2,), [1, 2, 3, 4]),
])
def test_tests_each_issue_end_oldest_first_from_the_newest_tested_kt5_end_at_or_below_the_red_sha_to_the_red_sha(
        run_cli, culprit, subjects, tested, ends, stacked):
    world = stacked(subjects, tested={sha(n) for n in tested})

    run_cli(culprit, [sha(len(subjects))])

    assert [commit for commit, _ in world.alone] == [sha(n) for n in ends]


@pytest.mark.parametrize("alone, reds", [(None, {}), (None, {sha(1): ("t/test_a.py::test_x",)}), ((None, ""), {}),
                                         ((3, ""), {})])
def test_runs_in_a_detached_worktree_of_its_own_under_the_trees_tdd_dir_removing_it_on_every_exit(
        run_cli, culprit, alone, reds, stacked):
    world = stacked(["feat: a (#1)", "feat: b (#2)"], reds=reds, alone=alone)

    run_cli(culprit, [sha(2)])

    kinds = [step[0] for step in world.steps]
    path = world.steps[0][1]
    assert (kinds[0], kinds[-1], path.startswith(world.top + "/.tdd/"), {step[1] for step in world.steps}) == (
        "add", "remove", True, {path})


def test_a_worktree_that_cannot_be_added_is_exit_2_running_nothing_and_removing_nothing(run_cli, culprit, stacked):
    world = stacked(["feat: a (#1)"], add=False)

    code, out, err = run_cli(culprit, [sha(1)])

    assert (code, out, world.alone, [step[0] for step in world.steps], "worktree" in err) == (2, "", [], ["add"], True)


X = "t/test_a.py::test_x"


@pytest.mark.parametrize("alone, code", [
    ((2, "collected 1 item\n\x1b[31mFAILED %s - assert 0\x1b[0m\n----\nSUITES FAILED\n" % X), 0),
    ((1, "FAILED %s - assert 0\n" % X), 0),
    ((2, "ERROR: not found: /w/%s\n(no match in any of [<Module test_a.py>])\nno tests ran in 0.3s\n" % X), 2),
    ((5, "collected 0 items\nno tests ran in 0.1s\n"), 2),
    ((0, "1 passed\n"), 3),
    ((2, "1 passed\n----\nSUITES FAILED\n"), 2),
    ((1, "FAILED t/test_a.py::test_other - assert 0\n"), 2),
    ((2, ""), 2), ((None, "FAILED %s - assert 0\n" % X), 2),
    ((1, "FAILED %s2 - assert 0\n" % X), 2),
    ((2, "ERROR t/test_a.py - ImportError: cannot import name x\n1 error in 0.2s\n"), 2),
])
def test_a_case_is_red_when_its_run_fails_naming_it_absent_when_not_found_and_any_other_failure_is_no_answer(
        run_cli, culprit, alone, code, stacked):
    stacked(["feat: a (#1)"], alone=alone)

    got, out, err = run_cli(culprit, [sha(1)])

    assert (got, bool(out)) == (code, code == 0), err


def test_a_case_whose_file_is_absent_at_an_end_is_not_red_there_so_a_case_the_culprit_added_blames_the_culprit(
        run_cli, culprit, stacked):
    case = "t/test_new.py::test_x"
    world = stacked(["feat: a (#1)", "feat: b (#2)"], cases=(case,), alone=(1, "FAILED %s - x" % case),
                    absent={(sha(1), "t/test_new.py")})

    code, out, err = run_cli(culprit, [sha(2)])

    assert (code, world.alone, sha(2) in out) == (0, [(sha(2), case)], True), err


A, B, C = "t/test_a.py::test_x", "t/test_b.py::test_y", "t/test_c.py::test_z"


@pytest.mark.parametrize("subjects, tested, reds, printed", [
    (["feat: a (#1)", "feat: b (#2)", "fix: b (#2)", "feat: c (#3)", "feat: d (#4)"], (1,),
     {sha(4): (A, C), sha(5): (A, B, C)}, ["issue: 3", "commit: " + sha(4), "before: " + sha(3),
                                          "case: %s\tFAILED %s - AssertionError: red at 04" % (A, A),
                                          "case: %s\tFAILED %s - AssertionError: red at 04" % (C, C)]),
    (["feat: a (#1)", "feat: b and c (#2, #3)"], (), {sha(2): (B,)},
     ["issue: 2 3", "commit: " + sha(2), "before: " + sha(1), "case: %s\tFAILED %s - AssertionError: red at 02" % (B, B)]),
    (["chore: names none", "feat: a (#1)"], (), {sha(1): (A,)},
     ["issue: none", "commit: " + sha(1), "before: origin/trunk", "case: %s\tFAILED %s - AssertionError: red at 01" % (A, A)]),
])
def test_at_the_first_red_issue_end_prints_the_red_sha_its_issue_that_commit_the_end_before_it_and_each_red_case_exit_0(
        run_cli, culprit, subjects, tested, reds, printed, stacked):
    stacked(subjects, cases=(A, B, C), reds=reds, tested={sha(n) for n in tested})

    code, out, err = run_cli(culprit, [sha(len(subjects))])

    assert (code, out.splitlines()) == (0, ["red: " + sha(len(subjects))] + printed), err


def test_the_first_fail_line_carries_no_local_path_of_the_worktree_or_the_home_directory(
        run_cli, culprit, stacked, tmp_path):
    home = __import__("os").path.expanduser("~")

    def alone():
        yield 2
        yield "collected 1\nFAILED %s - %s/g and %s/f missing\n" % (X, world.steps[0][1], home)

    world = stacked(["feat: a (#1)"], alone=alone())

    _, out, _ = run_cli(culprit, [sha(1)])

    assert (str(tmp_path) in out, home in out, "<worktree>/g and" in out, "~/f missing" in out) == (
        False, False, True, True), out


def test_when_no_issue_end_turns_a_case_red_it_prints_nothing_says_so_on_stderr_naming_the_cases_run_and_exits_3(
        run_cli, culprit, stacked):
    stacked(["feat: a (#1)", "feat: b (#2)"], cases=(A, B))

    code, out, err = run_cli(culprit, [sha(2)])

    assert (code, out, A in err, B in err, "no issue end" in err) == (3, "", True, True, True), err


RUN = "https://github.com/o/r/actions/runs/42"


@pytest.mark.parametrize("reds, code, answer", [
    ({sha(2): (A,)}, 0, "issue: 2\ncommit: %s\n" % sha(2)),
    ({}, 3, "no issue end from origin/trunk to %s turns a case red; cases run: %s\n" % (sha(2), A)),
])
def test_on_exit_0_or_3_it_comments_once_on_the_tracking_pull_request_with_what_it_printed_and_the_red_runs_url(
        run_cli, culprit, reds, code, answer, stacked):
    world = stacked(["feat: a (#1)", "feat: b (#2)"], reds=reds)

    got, out, err = run_cli(culprit, [sha(2)])

    (number, body), = world.posted
    assert (got, number, sha(2) in body, RUN in body, out in body, answer in out + err, answer in body,
            world.top in body) == (code, 5, True, True, True, True, True, False), err


@pytest.mark.parametrize("reds", [{sha(2): (A,)}, {}])
def test_a_second_call_with_the_same_answer_for_the_same_red_sha_adds_no_comment(run_cli, culprit, reds, stacked):
    first = stacked(["feat: a (#1)", "feat: b (#2)"], reds=reds)
    run_cli(culprit, [sha(2)])
    second = stacked(["feat: a (#1)", "feat: b (#2)"], reds=reds,
                     comments=("an earlier comment", first.posted[0][1]))

    code, _, err = run_cli(culprit, [sha(2)])

    assert (code, second.posted) == (0 if reds else 3, []), err


def test_a_comment_holding_the_same_answer_from_an_untrusted_author_does_not_stop_its_own(
        monkeypatch, run_cli, culprit, stacked):
    first = stacked(["feat: a (#1)", "feat: b (#2)"], reds={sha(2): (A,)})
    run_cli(culprit, [sha(2)])
    second = stacked(["feat: a (#1)", "feat: b (#2)"], reds={sha(2): (A,)},
                     comments=({"body": first.posted[0][1], "author_association": "NONE", "user": {"login": "stranger"}},))
    answer_user(monkeypatch, "operator")

    run_cli(culprit, [sha(2)])

    assert second.posted == first.posted


@pytest.mark.parametrize("pulls", [(), ("one", "two")])
def test_with_no_one_tracking_pull_request_open_it_posts_nothing_says_so_on_stderr_and_keeps_its_exit(
        run_cli, culprit, pulls, stacked):
    world = stacked(["feat: a (#1)", "feat: b (#2)"], reds={sha(2): (A,)}, pulls=pulls)

    code, out, err = run_cli(culprit, [sha(2)])

    assert (code, bool(out), world.posted, "no comment" in err) == (0, True, [], True), err


def test_a_tracking_pull_request_read_with_no_answer_is_exit_2_after_the_answer_is_printed(run_cli, culprit, stacked):
    world = stacked(["feat: a (#1)", "feat: b (#2)"], reds={sha(2): (A,)},
                    pulls=culprit.github.NoAnswer("", "HTTP 502"))

    code, out, err = run_cli(culprit, [sha(2)])

    assert (code, bool(out), world.posted, "HTTP 502" in err) == (2, True, [], True), err


def no_answer(culprit, what):
    return culprit.github.NoAnswer("", what)


@pytest.mark.parametrize("given", ["log no answer", "log garbled", "log names none", "not on the stack", "not a sha",
                                   "runs no answer", "no red run", "green run", "checks no answer", "fetch",
                                   "unnamed", "no command", "checkout"])
def test_exits_2_with_nothing_on_stdout_when_no_answer_can_be_had(monkeypatch, run_cli, culprit, given, stacked):
    red = sha(9) if given == "not on the stack" else "zz" if given == "not a sha" else sha(2)
    runs = {"runs no answer": no_answer(culprit, "HTTP 502"), "no red run": [],
            "green run": [(sha(2), "https://github.com/o/r/actions/runs/42", "completed", "success",
                           "2026-11-16T10:00:00Z", 1, 7)]}.get(given)
    failed_log = {"log no answer": no_answer(culprit, "HTTP 502"), "log garbled": "not a gh log line\n",
                  "log names none": log()}.get(given)
    world = stacked(["feat: a (#1)", "feat: b (#2)"], red=red, runs=runs, failed_log=failed_log,
                    fetch=128 if given == "fetch" else 0, stack=given != "unnamed",
                    command=None if given == "no command" else 'make test TESTS="$1"', checkout=given != "checkout")
    if given == "checks no answer":
        monkeypatch.setattr(culprit.github_stack, "check_runs", lambda commit: (_ for _ in ()).throw(no_answer(culprit, "x")))

    code, out, err = run_cli(culprit, [red])

    assert (code, out, err.count("\n") >= 1, world.alone) == (2, "", True, []), err
    assert [step[0] for step in world.steps] in ([], ["add", "remove"]), world.steps


@pytest.mark.parametrize("issues, code", [(20, 3), (21, 2)])
def test_it_tests_at_most_20_issue_ends_and_with_more_exits_2_saying_so_running_nothing(
        run_cli, culprit, issues, code, stacked):
    world = stacked(["feat: part (#%d)" % n for n in range(1, issues + 1)])

    got, out, err = run_cli(culprit, [sha(issues)])

    assert (got, out, len(world.alone), "more than 20" in err) == (code, "", 20 if code == 3 else 0, code == 2), err


@pytest.mark.parametrize("reds, code", [({sha(1): (A,)}, 0), ({}, 3), ("no answer", 2)])
def test_a_failed_removal_of_its_own_worktree_is_said_on_stderr_naming_the_path_its_exit_unchanged(
        run_cli, culprit, reds, code, stacked):
    world = stacked(["feat: a (#1)"], reds={} if reds == "no answer" else reds, removed=False,
                    alone=(2, "") if reds == "no answer" else None)

    got, _, err = run_cli(culprit, [sha(1)])

    path = world.steps[0][1]
    assert (got, [line for line in err.splitlines() if path in line and "remove" in line] != []) == (code, True), err


@pytest.mark.parametrize("how", ["file missing", "not found"])
def test_a_case_absent_at_the_red_sha_itself_is_exit_2_the_ci_id_and_the_local_command_disagree(
        run_cli, culprit, how, stacked):
    world = stacked(["feat: a (#1)", "feat: b (#2)"],
                    absent={(sha(2), "t/test_a.py")} if how == "file missing" else (),
                    alone=(2, "ERROR: not found: /w/%s\nno tests ran in 0.1s\n" % X) if how == "not found" else None)

    code, out, err = run_cli(culprit, [sha(2)])

    assert (code, out, world.posted, sha(2) in err) == (2, "", [], True), err


@pytest.mark.parametrize("output", ["ERROR: not found: /w/%s\nno tests ran in 0.3s\n" % X,
                                    "collected 0 items\nno tests ran in 0.1s\n"])
def test_a_case_reported_not_found_or_not_collected_at_an_earlier_end_is_not_red_there(
        run_cli, culprit, output, stacked):
    world = stacked(["feat: a (#1)", "feat: b (#2)"], alone=(0, "1 passed\n"),
                    alone_at={sha(1): (2, output)})

    code, out, err = run_cli(culprit, [sha(2)])

    assert (code, out, len(world.alone)) == (3, "", 2), err


def test_a_collection_error_line_at_an_earlier_end_is_no_answer_exit_2_never_absent(run_cli, culprit, stacked):
    world = stacked(["feat: a (#1)", "feat: b (#2)"], alone=(0, "1 passed\n"),
                    alone_at={sha(1): (2, "ERROR t/test_a.py - ImportError: cannot import name x\n1 error in 0.2s\n")})

    code, out, err = run_cli(culprit, [sha(2)])

    assert (code, out, world.alone) == (2, "", [(sha(1), X)]), err


def test_reads_the_failed_log_of_the_attempt_that_answered_not_of_the_re_run_still_going(
        monkeypatch, run_cli, culprit, stacked):
    going = (sha(2), "https://github.com/o/r/actions/runs/42", "in_progress", None, "2026-11-16T10:00:00Z", 3, 7)
    world = stacked(["feat: a (#1)", "feat: b (#2)"], runs=[going],
                    reds={sha(2): ["t/test_a.py::test_x"]})
    monkeypatch.setattr(culprit.github_stack, "run_attempt",
                        lambda run_id, attempt: ("completed", {2: "cancelled", 1: "failure"}[attempt]))

    code, _, _ = run_cli(culprit, [sha(2)])

    assert (code, world.logs) == (0, [("42", 1)])


def test_a_trusted_comment_holding_the_published_form_of_a_path_naming_answer_adds_no_comment_4270(
        monkeypatch, run_cli, culprit, stacked):
    monkeypatch.setenv("HOME", "/Users/someone-else")
    alone = (2, "collected 1\nFAILED %s - /Users/someone/x.py missing\n" % X)
    first = stacked(["feat: a (#1)"], alone=alone)
    run_cli(culprit, [sha(1)])
    second = stacked(["feat: a (#1)"], alone=alone, comments=(first.posted[0][1],))

    code, _, err = run_cli(culprit, [sha(1)])

    assert ("<path> missing" in first.posted[0][1], code, second.posted) == (True, 0, []), err
