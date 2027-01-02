"""In-process cases for veri/stack_fix.py, the module stack-fix.sh is a shim over (PRD 034.3c): git, the sibling
scripts, the alone runs and the fast tier are answered by fake_processes, GitHub's reads and comments by its public
functions, and the commands and the stack's name come from a CLAUDE.md under tmp_path, so no case starts a process."""
import importlib
import re

import pytest

CASE = "t/test_a.py::test_x"


@pytest.fixture
def fix():
    return importlib.import_module("veri.stack_fix")


def sha(n):
    return "%040x" % n


RED, ONTO, HEAD = sha(3), sha(3), sha(9)


def culprit_text(red=RED, issue="12", cases=(CASE,)):
    return "red: %s\nissue: %s\ncommit: %s\nbefore: %s\n%s" % (
        red, issue, sha(2), sha(1), "".join("case: %s\tFAILED %s - assert 0\n" % (c, c) for c in cases))


class World:
    """The stack (three commits on trunk, the red one its tip), the fix worktree's commits above it, what each script,
    git command, alone run and GitHub call answers, and every call made."""

    def __init__(self, monkeypatch, fix, fake_processes, tmp_path, red_now=RED, red_code=0, stack_subjects=None,
                 fixes=None, changed=(("M", "src/a.py"),), dirty="", has=True, alone=(0, "1 passed\n"), red_case=None,
                 fast=(0, ""), owed=0, push=0, moved=ONTO, ancestor=True, pulls=1, lock=0, culprit=None, stack=True,
                 fetch=0, origin_stack=True, log_fails=False, one_file='make test TESTS="$1"', fast_command="make unit",
                 head_after=None):
        self.scripts, self.pushed, self.posted, self.runs, self.cwds = [], [], [], [], []
        self.culprit = tmp_path / "culprit"
        self.culprit.write_text(culprit_text() if culprit is None else culprit)
        top = tmp_path / ".tdd" / "fix"
        top.mkdir(parents=True)
        self.top = str(top)
        declared = [("stack branch", stack and "stack"), ("one test file", one_file), ("fast tests", fast_command)]
        (top / "CLAUDE.md").write_text("".join("veri: %s: %s\n" % line for line in declared if line[1]))
        commits = [(sha(1), "feat: a (#11)"), (sha(2), "feat: b (#12)"), (sha(3), "feat: c (#13)")]
        if stack_subjects is not None:
            commits = stack_subjects
        fixes = [(HEAD, "fix: b's case (#12)", [RED])] if fixes is None else fixes
        self.lock_held = False
        refetched = []

        def logged(rows):
            return "".join("\x1f".join([row[0], row[1], *(row[2] if row[2:] else [])]) + "\x1e\n" for row in rows)

        def git(line, **kwargs):
            args = self.processes.argvs[-1][1:]
            if args[0] == "-C":
                args = args[2:]
            command, last = args[0], args[-1]
            if command == "check-ref-format":
                return 0, "", ""
            if command == "symbolic-ref":
                return 0, "origin/trunk\n", ""
            if command == "ls-remote":
                return 0, "ref: refs/heads/trunk\tHEAD\n", ""
            if command == "fetch":
                if "--prune" not in args:
                    return fetch, "", ""
                refetched.append(line)
                return (128 if moved is None else 0), "", ""
            if args == ["rev-parse", "--show-toplevel"]:
                return 0, self.top + "\n", ""
            if command == "rev-parse":
                ref = last.removesuffix("^{commit}")
                if ref == "HEAD":
                    return 0, (head_after if head_after and self.runs else HEAD) + "\n", ""
                if ref.endswith("/stack"):
                    found = (moved if refetched else ONTO) if origin_stack else ""
                    return (0, found + "\n", "") if found else (1, "", "")
                return 0, sha(1) + "\n", ""
            if command == "merge-base":
                return {True: 0, False: 1, None: 128}[ancestor], "", ""
            if command == "log" and "--format=%H %s" in args:
                return 0, "".join("%s %s\n" % row[:2] for row in commits), ""
            if command == "log":
                if log_fails:
                    return 128, "", "fatal: bad revision\n"
                return 0, logged(commits if last.startswith("refs/remotes/origin/trunk") else fixes), ""
            if command == "diff":
                return 0, "".join("\t".join(row) + "\n" for row in changed), ""
            if command == "status":
                return 0, dirty, ""
            if command == "cat-file":
                return (0 if has else 1), "", ""
            if command == "push":
                lease = args[1].split("=", 1)[1].split(":")[1]
                head, ref = args[3].split(":")
                self.pushed.append((head, ref.split("/", 2)[2], lease))
                return push, "", ""
            return 0, "", ""

        def script(line, **kwargs):
            argv = self.processes.argvs[-1]
            call = (argv[0].rsplit("/", 1)[1],) + tuple(argv[1:])
            self.scripts.append(call)
            name = call[0]
            if name == "merge-lock.sh":
                self.lock_held = call[1] == "take" and lock == 0
                return (lock if call[1] == "take" else 0), "", ""
            if name == "stack-red.sh":
                said = "%s https://github.com/o/r/actions/runs/42 failure\n" % red_now
                return red_code, said if red_code == 0 else "", ""
            return owed, "", ""

        def run(line, **kwargs):
            command, target = self.processes.argvs[-1][2], (self.processes.argvs[-1][4:] or [None])[0]
            self.runs.append((command, target))
            self.cwds.append(kwargs.get("cwd"))
            if target is None:
                code, output = fast
            elif target == red_case:
                code, output = 1, "FAILED %s\n" % target
            else:
                code, output = alone
            return (-9 if code is None else code), output, ""

        def stack_pulls(head, base):
            return [type("P", (), {"number": 5, "html_url": "https://github.com/o/r/pull/5"})() for _ in range(pulls)]

        self.processes = fake_processes.answers({"git ": git, "merge-lock.sh": script, "stack-red.sh": script,
                                                 "prose-owed.sh": script, "sh -c": run, "gh ": (0, "", "")})
        monkeypatch.setattr(fix.github_stack, "stack_pulls", stack_pulls)
        monkeypatch.setattr(fix.github, "gh_comment_post", lambda number, body: self.posted.append((number, body)))

    def argv(self, n="12", red=RED):
        return [n, red, str(self.culprit)]

    def git_calls(self):
        """Each git command run, its arguments from the subcommand on."""
        return [argv[3:] if argv[1] == "-C" else argv[1:] for argv in self.processes.argvs if argv[0] == "git"]


GIT_READS = {"check-ref-format", "symbolic-ref", "ls-remote", "fetch", "rev-parse", "merge-base", "log", "diff",
             "status", "cat-file", "push"}


def test_pushes_the_fix_worktrees_head_to_the_stack_under_the_merge_lock_leased_to_the_fetched_tip_printing_its_sha(
        monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path)

    code, out, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, out, world.pushed, world.lock_held) == (0, HEAD + "\n", [(HEAD, "stack", ONTO)], False), err
    names = [call[:2] for call in world.scripts]
    assert names.index(("merge-lock.sh", "take")) < names.index(("stack-red.sh",)) and names[-1] == (
        "merge-lock.sh", "release")
    steps = [" ".join([argv[0].rsplit("/", 1)[-1], *(a for a in argv[1:] if a in ("take", "release", "push"))])
             for argv in world.processes.argvs]
    assert steps.index("merge-lock.sh take") < steps.index("git push") < steps.index("merge-lock.sh release")


def test_a_red_sha_that_is_not_the_commit_stack_red_prints_is_exit_1_naming_the_commit_red_now_nothing_pushed(
        monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path, red_now=sha(7))

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, world.pushed, sha(7) in err, world.lock_held) == (1, [], True, False), err


@pytest.mark.parametrize("n, text", [
    ("13", culprit_text()),
    ("12", culprit_text(issue="none")),
    ("12", culprit_text(red=sha(5))),
    ("1", culprit_text(issue="11 12")),
])
def test_exits_1_pushing_nothing_when_n_is_not_the_issue_the_culprit_file_names_for_the_red_sha(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, n, text):
    world = World(monkeypatch, fix, fake_processes, tmp_path, culprit=text,
                  fixes=[(HEAD, "fix: b's case (#%s)" % n, [RED])])

    code, _, err = run_cli(fix, world.argv(n=n), cwd=world.top)

    assert (code, world.pushed, world.lock_held) == (1, [], False), err


@pytest.mark.parametrize("text", ["", "issue: 12\ncase: %s\tFAILED\n" % CASE, "red: %s\ncase: %s\tx\n" % (RED, CASE),
                                  "red: %s\nissue: 12\n" % RED])
def test_a_culprit_file_without_its_red_issue_or_case_lines_is_exit_2_pushing_nothing(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, text):
    world = World(monkeypatch, fix, fake_processes, tmp_path, culprit=text)

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, world.pushed) == (2, []), err


@pytest.mark.parametrize("argv", [["x12", RED, "f"], ["12", RED[:12], "f"], ["12", RED, "/no/such/file"], ["12", RED]])
def test_bad_arguments_or_an_unreadable_culprit_file_are_exit_2_before_the_lock(monkeypatch, run_cli, fix, fake_processes, tmp_path,
                                                                                 argv):
    world = World(monkeypatch, fix, fake_processes, tmp_path)

    code, _, err = run_cli(fix, argv, cwd=world.top)

    assert (code, world.pushed, world.scripts) == (2, [], []), err


@pytest.mark.parametrize("trailers, subject, code", [
    ([sha(1)], "fix: b's earlier fix (#12)", 1),
    ([sha(1)], "fix: c's fix (#13)", 0),
    ([], "fix: b again (#12)", 0),
])
def test_exits_1_pushing_nothing_when_a_commit_of_the_stack_already_carries_a_stack_fix_trailer_and_names_n(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, trailers, subject, code):
    stack = [(sha(1), "feat: a (#11)"), (sha(2), "feat: b (#12)"), (sha(4), subject, trailers), (sha(3), "feat: c (#13)")]
    world = World(monkeypatch, fix, fake_processes, tmp_path, stack_subjects=stack)

    got, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (got, len(world.pushed), world.lock_held) == (code, 1 - code, False), err


def test_exits_3_pushing_nothing_when_stack_red_exits_3(monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path, red_code=3)

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, world.pushed, world.lock_held) == (3, [], False), err


@pytest.mark.parametrize("given", ["red 2", "red 1", "lock", "log", "no stack", "refused", "no origin stack"])
def test_exits_2_pushing_nothing_on_no_answer_from_stack_red_the_lock_the_reads_or_the_fetch(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, given):
    kwargs = {"red 2": {"red_code": 2}, "red 1": {"red_code": 1}, "lock": {"lock": 2}, "log": {"log_fails": True},
              "no stack": {"stack": False}, "refused": {"fetch": 128}, "no origin stack": {"origin_stack": False}}[given]
    world = World(monkeypatch, fix, fake_processes, tmp_path, **kwargs)

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, world.pushed, world.lock_held) == (2, [], False), err


@pytest.mark.parametrize("fixes, ancestor, code", [
    ([(HEAD, "fix: b's case (#12)", [RED]), (sha(10), "fix: b's other case (#12)", [RED])], True, 0),
    ([(HEAD, "fix: b's case", [RED])], True, 1),
    ([(HEAD, "fix: b's case (#12) and more", [RED])], True, 1),
    ([(HEAD, "fix: b's case (#13)", [RED])], True, 1),
    ([(HEAD, "fix: b's case (#12)", [])], True, 1),
    ([(HEAD, "fix: b's case (#12)", [sha(5)])], True, 1),
    ([(sha(10), "fix: b's case (#12)", [RED]), (HEAD, "fix: more (#12)", [])], True, 1),
    ([], True, 1),
    ([(HEAD, "fix: b's case (#12)", [RED])], False, 1),
    ([(HEAD, "fix: b's case (#12)", [RED])], None, 2),
])
def test_exits_1_pushing_nothing_unless_each_fix_commit_ends_its_subject_n_and_carries_stack_fix_red_sha_above_the_fetched_stack(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, fixes, ancestor, code):
    world = World(monkeypatch, fix, fake_processes, tmp_path, fixes=fixes, ancestor=ancestor)

    got, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (got, len(world.pushed), world.lock_held) == (code, 1 if code == 0 else 0, False), err


@pytest.mark.parametrize("changed, named", [
    (("A", "tests/helpers.py"), "tests/helpers.py"),
    (("M", "pkg/test/data.json"), "pkg/test/data.json"),
    (("D", "spec/a_spec.rb"), "spec/a_spec.rb"),
    (("M", "web/__tests__/b.js"), "web/__tests__/b.js"),
    (("M", "src/test_util.py"), "src/test_util.py"),
    (("M", "src/util_test.go"), "src/util_test.go"),
    (("A", "src/util.test.js"), "src/util.test.js"),
    (("M", "src/util.spec.ts"), "src/util.spec.ts"),
    (("R100", "src/a.py", "tests/a.py"), "tests/a.py"),
    (("R087", "tests/a.py", "src/a.py"), "tests/a.py"),
    (("M", "chk/a_check.py"), "chk/a_check.py"),
    (("M", "src/contest.py"), None),
    (("M", "latest/testing.py"), None),
    (("R100", "src/a.py", "src/b.py"), None),
])
def test_a_test_file_the_diff_adds_changes_deletes_or_renames_is_exit_1_naming_it_and_so_is_a_named_cases_file(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, changed, named):
    text = culprit_text(cases=("chk/a_check.py::test_c",))
    world = World(monkeypatch, fix, fake_processes, tmp_path, changed=(("M", "src/b.py"), changed), culprit=text)

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, len(world.pushed), named is None or named in err) == ((1, 0, True) if named else (0, 1, True)), err


@pytest.mark.parametrize("alone, has, code", [
    ((0, "1 passed\n"), True, 0),
    ((1, "FAILED %s - assert 0\n" % CASE), True, 1),
    ((4, "ERROR: not found: %s\n" % CASE), True, 1),
    ((5, "collected 0 items\n"), True, 1),
    ((1, "1 failed\n"), True, 1),
    ((0, "1 passed\n"), False, 1),
    ((2, "FAILED %s - assert 0\nmake: *** [test] Error 1\n" % CASE), True, 1),
    ((2, "ERROR: not found: %s\nmake: *** [test] Error 4\n" % CASE), True, 1),
    ((0, "no tests ran in 0.01s\n"), True, 1),
    ((2, "make: *** [test] Error 2\n"), True, 2),
    ((3, ""), True, 2),
    ((None, ""), True, 2),
])
def test_each_named_case_runs_alone_at_head_a_red_absent_or_uncollected_one_is_exit_1_naming_it_no_answer_exit_2(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, alone, has, code):
    world = World(monkeypatch, fix, fake_processes, tmp_path, alone=alone, has=has)

    got, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (got, len(world.pushed), code == 0 or CASE in err) == (code, 1 if code == 0 else 0, True), err
    assert (world.runs[:1], world.cwds[:1]) == (([('make test TESTS="$1"', CASE)], [world.top]) if has else ([], []))


def test_runs_every_named_case_alone_and_names_the_red_one(monkeypatch, run_cli, fix, fake_processes, tmp_path):
    second = "t/test_b.py::test_y"
    world = World(monkeypatch, fix, fake_processes, tmp_path, culprit=culprit_text(cases=(CASE, second)),
                  red_case=second)

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, world.pushed, [target for _, target in world.runs[:2]], second in err) == (1, [], [CASE, second], True), err


@pytest.mark.parametrize("given", ["no one-file command", "dirty"])
def test_no_one_file_command_is_exit_2_and_uncommitted_changes_exit_1_since_the_runs_would_not_test_head(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, given):
    world = World(monkeypatch, fix, fake_processes, tmp_path, one_file=None if given == "no one-file command" else 'make t "$1"',
                  dirty=" M src/a.py\n" if given == "dirty" else "")

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, world.pushed, world.runs) == ({"dirty": 1}.get(given, 2), [], []), err


@pytest.mark.parametrize("given, code", [
    ({"fast": (1, "")}, 1),
    ({"fast": (2, "")}, 1),
    ({"fast": (None, "")}, 2),
    ({"fast_command": None}, 2),
    ({"owed": 1}, 1),
    ({"owed": 2}, 2),
    ({"head_after": sha(30)}, 2),
])
def test_a_red_fast_tier_or_a_unit_owing_a_grade_at_head_is_exit_1_and_no_answer_from_either_exit_2(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, given, code):
    world = World(monkeypatch, fix, fake_processes, tmp_path, **given)

    got, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (got, world.pushed, world.lock_held) == (code, [], False), err


def test_the_fast_tier_and_prose_owed_run_at_head_in_the_fix_worktree(monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path)

    run_cli(fix, world.argv(), cwd=world.top)

    assert (world.cwds[world.runs.index(("make unit", None))], ("prose-owed.sh", world.top) in world.scripts) == (world.top, True)


@pytest.mark.parametrize("given", [
    {"red_now": sha(7)}, {"red_code": 2}, {"fixes": []}, {"changed": (("M", "tests/a.py"),)},
    {"alone": (1, "FAILED %s\n" % CASE)}, {"alone": (None, "")}, {"fast": (1, "")}, {"owed": 1},
    {"push": 1, "moved": sha(20)}, {"push": 1}, {"log_fails": True},
])
def test_every_exit_1_or_2_after_the_lock_pushes_nothing_frees_the_lock_and_keeps_the_fix_worktree_and_its_commits(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, given):
    world = World(monkeypatch, fix, fake_processes, tmp_path, **given)
    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    landed = [push for push in world.pushed if given.get("push") is None]
    git_calls = [call for call in world.git_calls() if call[0] not in GIT_READS]
    assert (code in (1, 2), landed, world.scripts[0][:2], world.scripts[-1][:2], git_calls) == (
        True, [], ("merge-lock.sh", "take"), ("merge-lock.sh", "release"), []), err


def test_after_the_push_it_comments_once_on_the_tracking_pull_request_and_once_on_issue_n_naming_red_pushed_and_cases(
        monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path)

    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, [number for number, _ in world.posted]) == (0, [5, 12]), err
    for _, body in world.posted:
        assert (RED in body, HEAD in body, CASE in body, world.top in body, str(tmp_path) in body) == (True, True, True, False, False)


@pytest.mark.parametrize("pulls, fails", [(0, False), (2, False), (1, True)])
def test_a_tracking_pull_request_it_cannot_tell_or_a_comment_that_fails_is_said_on_stderr_the_push_still_exit_0(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, pulls, fails):
    world = World(monkeypatch, fix, fake_processes, tmp_path, pulls=pulls)
    if fails:
        def refuse(number, body):
            raise fix.github.NoAnswer("", "HTTP 502")
        monkeypatch.setattr(fix.github, "gh_comment_post", refuse)

    code, out, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (code, out, [number for number, _ in world.posted], "comment" in err) == (0, HEAD + "\n", [] if fails else [12], True), err


def test_it_makes_no_wait_ci_call_and_writes_nothing_but_the_push_and_its_two_comments_so_no_freeze_is_lifted(
        monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path)
    code, _, err = run_cli(fix, world.argv(), cwd=world.top)

    writes = [line for line in world.processes.calls if line.startswith("gh ")]
    writes += [call for call in world.git_calls() if call[0] not in GIT_READS]
    assert (code, sorted({call[0] for call in world.scripts}), len(world.pushed), len(world.posted), writes) == (
        0, ["merge-lock.sh", "prose-owed.sh", "stack-red.sh"], 1, 2, []), err


def test_the_push_is_one_compare_and_swap_leased_to_the_fetched_tip_never_a_force_or_a_plus_refspec(
        monkeypatch, run_cli, fix, fake_processes, tmp_path):
    red = sha(2)
    world = World(monkeypatch, fix, fake_processes, tmp_path, red_now=red, culprit=culprit_text(red=red),
                  fixes=[(HEAD, "fix: b's case (#12)", [red])])
    code, out, err = run_cli(fix, world.argv(red=red), cwd=world.top)

    calls = [tuple(call) for call in world.git_calls() if call[0] == "push"]
    assert (code, calls) == (0, [("push", "--force-with-lease=refs/heads/stack:%s" % ONTO, "origin",
                                  "%s:refs/heads/stack" % HEAD)]), err
    assert not any(arg in ("--force", "-f") or arg.startswith("+") for arg in calls[0])


def test_a_push_names_no_repository_issue_branch_label_person_or_ci_job_beyond_the_ones_it_was_given(
        monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path)

    code, out, err = run_cli(fix, world.argv(), cwd=world.top)

    emitted = "\n".join([out, err] + [str(call) for call in world.scripts] + [str(call) for call in world.posted]
                        + [str(call) for call in world.pushed]).replace(world.top, "<top>")
    assert (code, re.findall(r"ztrange|gates|#[0-9]+", emitted)) == (0, [])


def test_nothing_is_commented_when_nothing_is_pushed(monkeypatch, run_cli, fix, fake_processes, tmp_path):
    world = World(monkeypatch, fix, fake_processes, tmp_path, fast=(1, ""))

    run_cli(fix, world.argv(), cwd=world.top)

    assert world.posted == []


@pytest.mark.parametrize("push, origin_after, code", [
    (1, sha(20), 1),
    (1, ONTO, 2),
    (124, sha(20), 1),
    (124, ONTO, 2),
    (124, HEAD, 0),
    (1, "no answer", 2),
])
def test_the_push_is_leased_to_the_fetched_tip_never_forced_and_a_refusal_because_origin_moved_is_exit_1(
        monkeypatch, run_cli, fix, fake_processes, tmp_path, push, origin_after, code):
    moved = None if origin_after == "no answer" else origin_after
    world = World(monkeypatch, fix, fake_processes, tmp_path, push=push, moved=moved)

    got, out, err = run_cli(fix, world.argv(), cwd=world.top)

    assert (got, out, world.pushed, world.lock_held) == (
        code, HEAD + "\n" if code == 0 else "", [(HEAD, "stack", ONTO)], False), err
