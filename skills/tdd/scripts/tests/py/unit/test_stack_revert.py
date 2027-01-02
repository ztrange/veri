"""In-process cases for veri/stack_revert.py, the module stack-revert.sh is a shim over (PRD 034.3d): git, the sibling
scripts and the fast tier are answered by fake_processes, GitHub's reads and writes by its public functions, and the
stack's name and the fast tier command come from a CLAUDE.md under tmp_path, so no case starts a process."""
import importlib
import re

import pytest
from veri import github_stack


@pytest.fixture
def revert():
    return importlib.import_module("veri.stack_revert")


def sha(n):
    return "%040x" % n


RED, REVERTED, TRUNK, ELSEWHERE = sha(90), sha(99), sha(50), sha(60)
STACK = [(sha(1), "feat: a (#11)", []), (sha(2), "feat: b (#12)", []), (sha(3), "docs: names none", []),
         (sha(4), "feat: c (#13)", []), (sha(5), "fix: b's case (#12)", [RED])]


class World:
    """The stack (oldest first), what each script, git command and GitHub call answers, and every call made. <reverted>
    is "ok", "conflict" or "failed"; <pushes> names each push's outcome in turn: None lands, "moved" is refused with
    origin's stack elsewhere, "stays" is refused with origin's stack where it was."""

    def __init__(self, monkeypatch, revert, fake_processes, tmp_path, stack=STACK, red_code=0, lock=0, add=True,
                 reverted="ok", fast=0, owed=0, pushes=(None,), moved_stacks=None, fetch=0, named=True, pulls=None,
                 edit_fails=(), tracking=1, removed=True):
        self.scripts, self.steps, self.pushed, self.posted, self.edited, self.reverts = [], [], [], [], [], []
        self.lock_held = False
        stacks = [list(stack)] + list(moved_stacks or [])
        pushes = list(pushes)
        fetches, origin_now = [], []
        top = tmp_path / "repo"
        top.mkdir(exist_ok=True)
        (top / "CLAUDE.md").write_text("veri: stack branch: stack\n" if named else "")
        self.top = str(top)
        self.path = self.top + "/.tdd/stack-revert-"

        def current():
            return stacks[min(len(fetches) - 1, len(stacks) - 1)]

        def git(line, **kwargs):
            args = self.processes.argvs[-1][1:]
            tree = None
            if args[0] == "-C":
                tree, args = args[1], args[2:]
            command, last = args[0], args[-1]
            if command == "check-ref-format":
                return 0, "", ""
            if command == "symbolic-ref":
                return 0, "origin/trunk\n", ""
            if command == "ls-remote":
                return 0, "ref: refs/heads/trunk\tHEAD\n", ""
            if command == "fetch":
                if "--prune" in args:
                    return 0, "", ""
                fetches.append(line)
                origin_now.clear()
                return fetch, "", "" if not fetch else "fatal: unable to access origin\n"
            if args == ["rev-parse", "--show-toplevel"]:
                return 0, self.top + "\n", ""
            if args == ["rev-parse", "HEAD"]:
                return 0, REVERTED + "\n", ""
            if command == "rev-parse":
                if last.removesuffix("^{commit}").endswith("/trunk"):
                    return 0, TRUNK + "\n", ""
                return 0, (origin_now[0] if origin_now else current()[-1][0]) + "\n", ""
            if command == "log" and "--format=%H %s" in args:
                return 0, "".join("%s %s\n" % row[:2] for row in current()), ""
            if command == "log":
                return 0, "".join("\x1f".join([row[0], row[1], *row[2]]) + "\x1e\n" for row in current()), ""
            if args[:2] == ["worktree", "add"]:
                path, commit = args[-2:]
                self.steps.append(("add", path, commit))
                worktree = tmp_path / path
                worktree.mkdir(parents=True, exist_ok=True)
                (worktree / "CLAUDE.md").write_text("veri: fast tests: make unit\n")
                return (0, "", "") if add else (128, "", "fatal: could not add the worktree\n")
            if args[:2] == ["worktree", "remove"]:
                self.steps.append(("remove", last))
                return (0 if removed else 128), "", ""
            if command == "checkout":
                self.steps.append(("checkout", tree, last))
                return 0, "", ""
            if args[:2] == ["revert", "--abort"]:
                return 0, "", ""
            if command == "revert":
                self.reverts.append(args[2:])
                return (0 if reverted == "ok" else 1), "", ""
            if command == "diff":
                return 0, "src/a.py\n" if reverted == "conflict" else "", ""
            if command == "commit":
                self.steps.append(("commit", args[3], args[5]))
                return 0, "", ""
            if command == "push":
                lease = args[1].split("=", 1)[1].split(":")[1]
                head, ref = args[3].split(":")
                self.pushed.append((head, ref.split("/", 2)[2], lease))
                outcome = pushes.pop(0) if pushes else None
                if outcome is None:
                    return 0, "", ""
                later = stacks[len(fetches)][-1][0] if len(fetches) < len(stacks) else ELSEWHERE
                origin_now.append(later if outcome == "moved" else lease)
                return 1, "", "! [rejected]\n"
            raise AssertionError("unexpected git command: %s" % line)

        def script(line, **kwargs):
            argv = self.processes.argvs[-1]
            call = (argv[0].rsplit("/", 1)[1],) + tuple(argv[1:])
            self.scripts.append(call)
            if call[0] == "merge-lock.sh":
                self.lock_held = call[1] == "take" and lock == 0
                return (lock if call[1] == "take" else 0), "", ""
            if call[0] == "stack-red.sh":
                said = "%s https://github.com/o/r/actions/runs/42 failure\n" % RED
                return red_code, said if red_code == 0 else "", ""
            return owed, "", ""

        def run(line, **kwargs):
            self.steps.append(("tier", kwargs.get("cwd")))
            return fast, "", ""

        def merged_pulls(base, repo=None):
            if isinstance(pulls, BaseException):
                raise pulls
            return [revert.github.Pull(number=number, url=None, html_url=None, draft=None, head_ref="", head_sha="",
                                       body=body, state="MERGED", labels=(), cross_repository=fork)
                    for number, body, fork in (pulls if pulls is not None else [(41, "Run.\n\nCloses #12\n", False)])]

        def pr_body_edit(number, body):
            if number in edit_fails:
                raise revert.github.NoAnswer("", "HTTP 403")
            self.edited.append((number, body))

        def stack_pulls(head, base):
            return [type("P", (), {"number": 5, "html_url": "https://github.com/o/r/pull/5"})() for _ in range(tracking)]

        self.processes = fake_processes.answers({"git ": git, "merge-lock.sh": script, "stack-red.sh": script,
                                                 "prose-owed.sh": script, "sh -c": run})
        monkeypatch.setattr(revert.github_pulls, "merged_pulls", merged_pulls)
        monkeypatch.setattr(revert.github_pulls, "pr_body_edit", pr_body_edit)
        monkeypatch.setattr(github_stack, "stack_pulls", stack_pulls)
        monkeypatch.setattr(revert.github, "gh_comment_post", lambda number, body: self.posted.append((number, body)))


def test_reverts_every_commit_of_n_by_kt5_newest_first_as_one_commit_on_the_tip_whose_subject_ends_n(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    world = World(monkeypatch, revert, fake_processes, tmp_path)

    code, out, err = run_cli(revert, ["12"], cwd=world.top)

    commits = [step for step in world.steps if step[0] == "commit"]
    assert (code, out, world.reverts, len(commits), commits[0][1].endswith("(#12)")) == (
        0, REVERTED + "\n", [[sha(5), sha(3), sha(2)]], 1, True), err
    assert world.pushed == [(REVERTED, "stack", sha(5))]
    added = [step for step in world.steps if step[0] == "add"]
    assert added == [("add", "%s%d" % (world.path, world_pid(world)), sha(5))]
    own = added[0][1]
    writes = [list(argv[1:4]) for argv in world.processes.argvs
              if argv[0] == "git" and {"revert", "commit"} & set(argv[1:4])]
    assert writes == [["-C", own, "revert"], ["-C", own, "commit"]]


def world_pid(world):
    added = [step for step in world.steps if step[0] == "add"][0][1]
    return int(added.rsplit("-", 1)[1])


@pytest.mark.parametrize("stack, reverted", [
    ([(sha(1), "feat: b (#12)", []), (sha(2), "fix: b more", []), (sha(3), "feat: c (#13)", [])], [sha(2), sha(1)]),
    ([(sha(1), "feat: b (#12)", []), (sha(2), "feat: c (#13)", []), (sha(3), "feat: d (#14)", []),
      (sha(4), "fix: b's case (#12)", [RED])], [sha(4), sha(1)]),
    ([(sha(1), "feat: a and b (#11, #12)", []), (sha(2), "feat: c (#13)", [])], [sha(1)]),
])
def test_a_commit_naming_no_issue_after_one_of_ns_and_a_hand_fix_above_other_issues_are_reverted_with_it(
        monkeypatch, run_cli, revert, fake_processes, tmp_path, stack, reverted):
    world = World(monkeypatch, revert, fake_processes, tmp_path, stack=stack)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, world.reverts) == (0, [reverted]), err


def test_the_fast_tier_and_prose_owed_run_on_the_reverted_tip_in_its_own_worktree_before_the_push(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    world = World(monkeypatch, revert, fake_processes, tmp_path)

    run_cli(revert, ["12"], cwd=world.top)

    kinds = [step[0] for step in world.steps]
    tier_run_in = world.steps[kinds.index("tier")][1]
    assert (kinds.index("commit") < kinds.index("tier"), tier_run_in.startswith(world.path)) == (True, True)
    assert [call for call in world.scripts if call[0] == "prose-owed.sh"] == [("prose-owed.sh", tier_run_in)]
    ran = [next((word for word in ("commit", "push") if word in argv[1:4]), argv[0].rsplit("/", 1)[-1])
           for argv in world.processes.argvs]
    assert ran.index("commit") < ran.index("prose-owed.sh") < ran.index("push")


def test_when_origin_moved_it_starts_again_from_the_fetch_reverting_onto_the_new_tip(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    moved = STACK + [(sha(6), "feat: d (#14)", [])]
    world = World(monkeypatch, revert, fake_processes, tmp_path, pushes=("moved", None), moved_stacks=[moved])

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    own = "%s%d" % (world.path, world_pid(world))
    assert (code, world.pushed, [step for step in world.steps if step[0] in ("add", "checkout")]) == (
        0, [(REVERTED, "stack", sha(5)), (REVERTED, "stack", sha(6))],
        [("add", own, sha(5)), ("checkout", own, sha(6))]), err


def test_origin_moving_on_every_attempt_is_exit_2(monkeypatch, run_cli, revert, fake_processes, tmp_path):
    world = World(monkeypatch, revert, fake_processes, tmp_path, pushes=["moved"] * 10)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, world.edited, world.posted, world.lock_held) == (2, [], [], False), err


@pytest.mark.parametrize("given", [{"reverted": "conflict"}, {"fast": 1}, {"owed": 1}])
def test_a_revert_conflict_a_red_fast_tier_or_a_unit_owing_a_grade_is_exit_1_nothing_pushed_the_lock_freed(
        monkeypatch, run_cli, revert, fake_processes, tmp_path, given):
    world = World(monkeypatch, revert, fake_processes, tmp_path, **given)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, world.pushed, world.lock_held, world.edited, world.posted) == (1, [], False, [], []), err
    assert world.scripts[-1][:2] == ("merge-lock.sh", "release")


def test_exits_3_when_stack_red_exits_3_or_no_commit_of_the_stack_belongs_to_n(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    for kwargs, n in (({"red_code": 3}, "12"), ({}, "77")):
        world = World(monkeypatch, revert, fake_processes, tmp_path, **kwargs)

        code, _, err = run_cli(revert, [n], cwd=world.top)

        assert (code, world.pushed, world.reverts, world.lock_held) == (3, [], [], False), err


@pytest.mark.parametrize("given", ["red 2", "red 1", "lock", "span", "no stack", "add", "revert fails", "push",
                                   "tier no answer"])
def test_exits_2_on_no_answer_from_git_github_stack_red_or_the_lock_nothing_pushed(
        monkeypatch, run_cli, revert, fake_processes, tmp_path, given):
    kwargs = {"red 2": {"red_code": 2}, "red 1": {"red_code": 1}, "lock": {"lock": 2},
              "span": {"fetch": 128}, "no stack": {"named": False}, "add": {"add": False},
              "revert fails": {"reverted": "failed"},
              "push": {"pushes": ("stays",)}, "tier no answer": {"fast": -9}}[given]
    world = World(monkeypatch, revert, fake_processes, tmp_path, **kwargs)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, [push for push in world.pushed if given != "push"], world.lock_held) == (2, [], False), err


@pytest.mark.parametrize("argv", [[], ["x"], ["12", "13"], ["0"]])
def test_bad_arguments_are_exit_2_before_the_lock(monkeypatch, run_cli, revert, fake_processes, tmp_path, argv):
    world = World(monkeypatch, revert, fake_processes, tmp_path)

    code, _, err = run_cli(revert, argv, cwd=world.top)

    assert (code, world.scripts) == (2, []), err


@pytest.mark.parametrize("given", [{}, {"reverted": "conflict"}, {"red_code": 2}])
def test_its_own_worktree_is_removed_on_every_exit_after_it_was_added_and_a_failed_removal_is_said(
        monkeypatch, run_cli, revert, fake_processes, tmp_path, given):
    world = World(monkeypatch, revert, fake_processes, tmp_path, **given)

    run_cli(revert, ["12"], cwd=world.top)

    added = [step[1] for step in world.steps if step[0] == "add"]
    assert [step[1] for step in world.steps if step[0] == "remove"] == added
    world = World(monkeypatch, revert, fake_processes, tmp_path, removed=False)
    code, _, err = run_cli(revert, ["12"], cwd=world.top)
    assert (code, "worktree remove" in err and world.path in err) == (0, True), err


def test_after_the_push_each_merged_pull_requests_closes_n_line_becomes_reverted_from_the_stack_by_the_revert(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    pulls = [(41, "Run.\n\nCloses #12\n", False), (42, "Closes #13\n", False), (43, "Closes #12\n", True),
             (44, "Closes #120\nCloses #12", False)]
    world = World(monkeypatch, revert, fake_processes, tmp_path, pulls=pulls)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, world.edited) == (0, [(41, "Run.\n\nReverted from stack by %s\n" % REVERTED),
                                        (44, "Closes #120\nReverted from stack by %s" % REVERTED)]), err


@pytest.mark.parametrize("given", [{"edit_fails": (41,)}, {"pulls": "no answer"}])
def test_a_body_it_cannot_edit_or_read_is_exit_2_naming_the_pull_request_the_revert_left_pushed(
        monkeypatch, run_cli, revert, fake_processes, tmp_path, given):
    kwargs = dict(given)
    if kwargs.get("pulls") == "no answer":
        kwargs["pulls"] = revert.github.NoAnswer("", "HTTP 502")
    world = World(monkeypatch, revert, fake_processes, tmp_path, **kwargs)

    code, out, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, out, len(world.pushed), "41" in err or "pull requests" in err) == (2, REVERTED + "\n", 1, True), err


def test_it_comments_once_on_issue_n_and_once_on_the_tracking_pull_request_naming_red_revert_and_the_hand_fix(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    world = World(monkeypatch, revert, fake_processes, tmp_path)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, sorted(number for number, _ in world.posted)) == (0, [5, 12]), err
    for _, body in world.posted:
        assert (RED in body, REVERTED in body, sha(5) in body, world.top in body) == (True, True, True, False), body


def test_with_no_hand_fix_pushed_the_comment_says_so(monkeypatch, run_cli, revert, fake_processes, tmp_path):
    world = World(monkeypatch, revert, fake_processes, tmp_path, stack=STACK[:4])

    run_cli(revert, ["12"], cwd=world.top)

    assert all("no hand fix" in body for _, body in world.posted) and world.posted, world.posted


def test_it_adds_removes_or_changes_no_label_and_writes_nothing_else(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    world = World(monkeypatch, revert, fake_processes, tmp_path)
    writes = []
    for name in ("gh_api", "run_gh", "gh_issue_edit", "gh_issue_comment", "gh_issue_add_label", "gh_issue_remove_label",
                 "gh_api_add_label", "gh_label_create", "gh_label_ensure", "gh_comment_edit", "pr_open"):
        home = github_stack if name == "pr_open" else revert.github
        monkeypatch.setattr(home, name, lambda *args, _name=name, **kwargs: writes.append(_name))

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, writes, len(world.edited), len(world.posted)) == (0, [], 1, 2), err


def test_an_issue_whose_newest_commit_on_the_stack_is_its_revert_is_exit_3_never_a_revert_of_its_revert(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    stack = STACK + [(sha(6), "revert: take issue 12's commits off the stack (#12)", [])]
    world = World(monkeypatch, revert, fake_processes, tmp_path, stack=stack, pulls=[])

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, world.reverts, world.pushed, sha(6) in err, world.posted) == (3, [], [], True, []), err


def test_an_already_reverted_issue_still_has_its_closes_lines_reworded_so_a_rerun_after_a_failed_edit_lifts_the_claim(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    stack = STACK + [(sha(6), "revert: take issue 12's commits off the stack (#12)", [])]
    world = World(monkeypatch, revert, fake_processes, tmp_path, stack=stack)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, world.edited, world.pushed) == (3, [(41, "Run.\n\nReverted from stack by %s\n" % sha(6))], []), err


def test_an_issue_rejoined_after_its_revert_has_only_its_commits_after_that_revert_reverted(
        monkeypatch, run_cli, revert, fake_processes, tmp_path):
    stack = STACK + [(sha(6), "revert: take issue 12's commits off the stack (#12)", []), (sha(7), "feat: c again (#13)", []),
                     (sha(8), "feat: b again (#12)", []), (sha(9), "docs: names none", [])]
    world = World(monkeypatch, revert, fake_processes, tmp_path, stack=stack)

    code, _, err = run_cli(revert, ["12"], cwd=world.top)

    assert (code, world.reverts, len(world.pushed)) == (0, [[sha(9), sha(8)]], 1), err
    assert all(sha(5) not in body for _, body in world.posted), world.posted


def test_the_module_names_no_repository_issue_branch_label_person_or_ci_job(revert):
    with open(revert.__file__, encoding="utf-8") as f:
        named = [line for line in f if re.search(r"ztrange|gates|#[0-9]+", line)]

    assert named == []
