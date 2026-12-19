"""In-process cases for veri/stack_recover.py, the module stack-recover.sh is a shim over (PRD 033.3): git (git.out,
git.network), GitHub (github.gh_api), the stack branch stack-branch.sh names (stack_branch.named) and the sibling scripts
it runs (stack_fix.script) are injected in-process, so no case starts a process."""
import importlib
import json
import os
import re
import subprocess

import pytest

BASE = "1" * 40  # origin/<stack> as fetched
TIP = "9" * 40  # the local <stack>'s tip
URL = "https://github.com/owner/repo/pull/50"  # the stack's tracking pull request
DRAFT = "https://github.com/owner/repo/pull/70"  # the draft pull request GitHub opens for a run's branch


@pytest.fixture
def stack_recover():
    return importlib.import_module("veri.stack_recover")


class World:
    """A repository at <tmp_path> (a main working tree, so no outage file but the one a case writes) whose stack
    branch is <named> (stack_branch.named; an exception is raised). Its refs are <refs> (a ref name to a sha), by default
    the local stack at TIP and origin's at BASE, plus origin's run branches <branches> (a name to a sha). A sha is an
    ancestor of another when the pair is in <ancestors> (by default BASE of TIP), or the two are equal. `git log` of a
    range answers <commits>, newest first as git does, oldest first with --reverse, and fails when <log_fails>; `git show` of a commit's Veri-Joined trailer answers <trailers>' entry, else
    nothing. origin (git.network) fetches with <fetch>, an (exit code, stderr) pair, and answers every push with
    <pushes>' entry for the ref it writes (`refs/heads/<name>`, or the name a delete names), else (0, ""). GitHub reads
    each pull request of <pulls> (its number to its record, or to a list of raw answers given in turn), every other one
    as merged, and finds no pull request in a listing (`[]`, or nothing under --jq/-q); a pull request it is asked to
    create (`gh api -X POST …/pulls` or `gh pr create`) is opened as DRAFT. The sibling scripts, run from any <cwd>,
    answer <answers>' entry, (exit code, stdout): merge-lock.sh (0, ""), stack-pr.sh (0, URL), any other, so
    rebase-onto-default.sh, (0, ""). Every git, script and GitHub call is kept, in order, in <log>: ("git", *args),
    (script, *args), ("gh", path) for a gh_api read and ("gh", *args) for any other gh call; the pushes, deletes among
    them, in <pushed>, and the scripts in <scripts>."""

    def __init__(self, monkeypatch, tmp_path, named="stack", refs=None, branches=None, ancestors=((BASE, TIP),),
                 commits=(), trailers=None, fetch=(0, ""), pushes=None, pulls=None, answers=None, log_fails=False):
        (tmp_path / ".git").mkdir(exist_ok=True)
        monkeypatch.chdir(tmp_path)
        self.log, self.pushed, self.scripts = [], [], []
        refs = dict({"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE} if refs is None else refs)
        refs.update({"refs/remotes/origin/" + name: sha for name, sha in (branches or {}).items()})
        trailers, pushes, pulls = trailers or {}, pushes or {}, pulls or {}
        answers = dict({"stack-pr.sh": (0, URL + "\n")}, **(answers or {}))
        git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")

        def out(*args, cwd=None):
            self.log.append(("git",) + args)
            if args[:1] == ("rev-parse",):
                if args[-1] in refs:
                    return refs[args[-1]]
                raise git.GitFailed(args, 1, "")
            if args[:2] == ("merge-base", "--is-ancestor"):
                if args[2] == args[3] or (args[2], args[3]) in ancestors:
                    return ""
                raise git.GitFailed(args, 1, "")
            if args[:1] == ("log",):
                if log_fails:
                    raise git.GitFailed(args, 128, "fatal: bad revision")
                return "\n".join(commits if "--reverse" in args else reversed(commits))
            if args[:1] == ("show",):
                return trailers.get(args[-1], "")
            raise git.GitFailed(args, 128, "not faked")

        def network(*args, cwd=None):
            self.log.append(("git",) + args)
            if args[:1] == ("fetch",):
                return subprocess.CompletedProcess(["git", *args], fetch[0], "", fetch[1])
            self.pushed.append(args)
            if "--delete" in args:
                written = args[args.index("--delete") + 1]
            else:
                written = args[-1].split(":", 1)[1]
            code, said = pushes.get(written, (0, ""))
            return subprocess.CompletedProcess(["git", *args], code, "", said)

        def read(path):
            number = re.fullmatch(r"repos/[^/]+/[^/]+/pulls/(\d+)", path)
            if not number and re.search(r"/pulls(\?|$)", path):
                return "[]"
            said = pulls.get(int(number[1]), {"state": "closed", "merged": True}) if number else {}
            return said.pop(0) if isinstance(said, list) else json.dumps(said)

        def gh_api(path, stderr=None):
            self.log.append(("gh", path))
            return subprocess.CompletedProcess(["gh", "api", path], 0, read(path), "")

        def run_gh(*args, stderr=None):
            self.log.append(("gh",) + args)
            quiet = "--jq" in args or "-q" in args
            if args[:2] == ("pr", "create"):
                said = DRAFT + "\n"
            elif args[:1] == ("api",) and "draft=true" in args:
                said = DRAFT + "\n" if quiet else json.dumps({"html_url": DRAFT, "number": 70, "draft": True})
            elif args[:1] == ("api",) and "POST" in args:
                said = json.dumps({"html_url": DRAFT, "number": 70, "draft": True, "state": "open"})
            elif args[:2] == ("pr", "list"):
                said = "" if quiet else "[]\n"
            elif args[:1] == ("api",):
                said = "" if quiet else read(next(arg for arg in args[1:] if not arg.startswith("-")))
            else:
                said = ""
            return subprocess.CompletedProcess(["gh", *args], 0, said, "")

        def answer(root):
            if isinstance(named, BaseException):
                raise named
            return named

        def script(name, *args, limit=None, cwd=None):
            self.log.append((name,) + args)
            self.scripts.append((name,) + args)
            return answers.get(name, (0, ""))

        monkeypatch.setattr(git, "out", out)
        monkeypatch.setattr(git, "network", network)
        monkeypatch.setattr(github, "gh_api", gh_api)
        monkeypatch.setattr(github, "run_gh", run_gh)
        monkeypatch.setattr(importlib.import_module("veri.stack_branch"), "named", answer)
        monkeypatch.setattr(importlib.import_module("veri.stack_fix"), "script", script)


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


A, B, C = "a" * 40, "b" * 40, "c" * 40  # origin/<stack>..<stack>, oldest first: A and C joined offline, B not
OA = "0" * 40  # origin/tdd/11-a as fetched; origin has no tdd/12-b
PR11, PR12 = "https://github.com/owner/repo/pull/11", "https://github.com/owner/repo/pull/12"
JOINED = {A: PR11 + " tdd/11-a\n", C: PR12 + " tdd/12-b\n"}


def joined_world(monkeypatch, tmp_path, trailers=JOINED, **kwargs):
    """A local stack three commits above origin's, A, B and C, two of them joined offline: A for tdd/11-a, on origin at
    OA, and C for tdd/12-b, which origin lacks."""
    return World(monkeypatch, tmp_path, commits=(A, B, C), trailers=trailers, branches={"tdd/11-a": OA}, **kwargs)


@pytest.mark.parametrize("case", ["pushed", "refused", "garbled"])
def test_each_joined_commit_is_pushed_to_its_branch_oldest_first_leased_on_origin_as_fetched_and_a_refused_lease_or_a_garbled_trailer_exits_1_the_stack_not_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover, case):
    trailers = dict(JOINED, **{B: "not-a-url tdd/13-c\n"}) if case == "garbled" else JOINED
    pushes = {"refs/heads/tdd/11-a": (1, " ! [rejected]  a -> tdd/11-a (stale info)\n")} if case == "refused" else None
    world = joined_world(monkeypatch, tmp_path, trailers=trailers, pushes=pushes)

    code, out, err = run_cli(stack_recover, [])

    first = ("push", "--force-with-lease=tdd/11-a:" + OA, "origin", A + ":refs/heads/tdd/11-a")
    second = ("push", "--force-with-lease=tdd/12-b:", "origin", C + ":refs/heads/tdd/12-b")
    if case == "pushed":
        assert world.pushed[:2] == [first, second], err
    else:
        named = "tdd/11-a" if case == "refused" else B
        assert (code, out, err.count("\n"), named in err, world.pushed, world.scripts[-1][:2]) == (
            1, "", 1, True, [first] if case == "refused" else [], ("merge-lock.sh", "release")), err


@pytest.mark.parametrize("case, code", [("pushed", None), ("no joins", None), ("refused", 1), ("failed", 2)])
def test_then_the_stack_is_pushed_leased_on_origin_stack_as_fetched_never_forced_a_refused_lease_exit_1_another_failure_exit_2(
        monkeypatch, tmp_path, run_cli, stack_recover, case, code):
    said = {"refused": (1, " ! [rejected]  stack -> stack (stale info)\n"), "failed": (128, "fatal: the remote hung up\n")}
    world = joined_world(monkeypatch, tmp_path, trailers={} if case == "no joins" else JOINED,
                         pushes={"refs/heads/stack": said[case]} if case in said else None)

    got, out, err = run_cli(stack_recover, [])

    stack = ("push", "--force-with-lease=stack:" + BASE, "origin", TIP + ":refs/heads/stack")
    pushes = [args for args in world.pushed if "--delete" not in args]
    assert (pushes[-1], [arg for args in pushes for arg in args if arg in ("--force", "-f")]) == (stack, []), err
    if code:
        assert (got, out, err.count("\n"), "stack" in err, len(pushes)) == (code, "", 1, True, 3), err


def test_a_joined_pull_request_not_reading_merged_over_the_settle_window_exits_2_naming_it_and_its_last_state_the_stack_left_as_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path, pulls={12: {"state": "open", "merged": False}})

    code, out, err = run_cli(stack_recover, [], env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    reads = [call for call in world.log if call[0] == "gh"]
    assert (code, out, err.count("\n"), PR12 in err, "'open'" in err, reads) == (
        2, "", 1, True, True, [("gh", "repos/owner/repo/pulls/11"), ("gh", "repos/owner/repo/pulls/12"),
                               ("gh", "repos/owner/repo/pulls/12")]), err
    assert ([args for args in world.pushed if "--delete" in args], world.pushed[-1][-1], world.scripts[-1][:2]) == (
        [], TIP + ":refs/heads/stack", ("merge-lock.sh", "release")), err


def deletes(n, branch, sha):
    """The two deletes a joined run's cleanup pushes: its branch, leased on the commit pushed to it, and its records."""
    return [("git", "push", "--force-with-lease=%s:%s" % (branch, sha), "origin", "--delete", branch),
            ("git", "push", "origin", "--delete", "refs/veri/runs/%d" % n)]


def test_once_every_joined_pull_request_reads_merged_frees_the_lock_deletes_each_runs_branch_and_records_runs_stack_pr_sh_and_prints_the_tip_and_its_url(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path)

    code, out, err = run_cli(stack_recover, [])

    release = ("merge-lock.sh", "release", "--pid", str(os.getpid()))
    tail = [call for call in world.log[world.log.index(release):] if not any("veri-runs/" in arg for arg in call)]
    assert (code, out, tail) == (
        0, "%s %s\n" % (TIP, URL), [release] + deletes(11, "tdd/11-a", A) + deletes(12, "tdd/12-b", C) + [
            ("stack-pr.sh",)]), err


def test_once_every_joined_pull_request_reads_merged_deletes_each_runs_origin_branch_veri_runs_n_too(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path)

    code, out, err = run_cli(stack_recover, [])

    removed = sorted(args[-1] for args in world.pushed if "--delete" in args and "veri-runs/" in args[-1])
    assert (code, removed) == (0, ["refs/heads/veri-runs/11", "refs/heads/veri-runs/12"]), err


def test_5494_a_cloud_cleanups_refused_delete_of_branch_veri_runs_n_records_it_owed_on_issue_n_with_the_label(
        monkeypatch, tmp_path, run_cli, stack_recover):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    writes = []
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    refused = (1, "remote: Write access not permitted through this proxy\n")
    joined_world(monkeypatch, tmp_path, pushes={"refs/heads/veri-runs/11": refused})

    run_cli(stack_recover, [])

    assert writes == [("comment", "11", "veri-owed: delete refs/heads/veri-runs/11"), ("label", "11", "veri-owed")]


def test_5600_a_cloud_cleanups_delete_of_branch_veri_runs_n_answered_remote_ref_does_not_exist_records_nothing_owed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    writes = []
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    gone = (1, "error: unable to delete 'refs/heads/veri-runs/11': remote ref does not exist\n")
    joined_world(monkeypatch, tmp_path, pushes={"refs/heads/veri-runs/11": gone})

    run_cli(stack_recover, [])

    assert writes == []


def test_5494_outside_a_cloud_session_a_refused_delete_of_branch_veri_runs_n_records_no_veri_owed_comment_or_label(
        monkeypatch, tmp_path, run_cli, stack_recover):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    writes = []
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body.split("\n")[0])))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    refused = (1, "remote: Write access not permitted through this proxy\n")
    joined_world(monkeypatch, tmp_path, pushes={"refs/heads/veri-runs/11": refused})

    run_cli(stack_recover, [])

    assert writes == []


@pytest.mark.parametrize("exit", [2, 3])
def test_stack_pr_sh_exiting_2_or_3_exits_2_naming_it_printing_nothing_the_pushes_and_deletes_kept(
        monkeypatch, tmp_path, run_cli, stack_recover, exit):
    world = joined_world(monkeypatch, tmp_path, answers={"stack-pr.sh": (exit, "")})

    code, out, err = run_cli(stack_recover, [])

    removed = [("git",) + args for args in world.pushed if "--delete" in args and not any("veri-runs/" in a for a in args)]
    assert (code, out, err.count("\n"), "stack-pr.sh exits %d" % exit in err, removed) == (
        2, "", 1, True, deletes(11, "tdd/11-a", A) + deletes(12, "tdd/12-b", C)), err


GONE = "error: unable to delete '%s': remote ref does not exist\n"


@pytest.mark.parametrize("pushes, code, named", [
    ({"tdd/11-a": (1, "error: failed to push some refs\n")}, 2, "tdd/11-a"),
    ({"refs/veri/runs/12": (128, "fatal: the remote end hung up\n")}, 2, "refs/veri/runs/12"),
    ({"tdd/11-a": (1, GONE % "tdd/11-a"), "refs/veri/runs/12": (1, GONE % "refs/veri/runs/12")}, 0, None),
], ids=["branch", "records", "already-gone"])
def test_a_failed_delete_exits_2_naming_it_printing_nothing_and_still_runs_stack_pr_sh_while_a_ref_already_gone_is_deleted(
        monkeypatch, tmp_path, run_cli, stack_recover, pushes, code, named):
    world = joined_world(monkeypatch, tmp_path, pushes=pushes)

    got, out, err = run_cli(stack_recover, [])

    assert (got, out, world.scripts[-1]) == (code, "" if code else "%s %s\n" % (TIP, URL), ("stack-pr.sh",)), err
    if named:
        assert [line for line in err.splitlines() if named in line] != [], err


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


@pytest.mark.parametrize("trailer", ["https://example.test/pull/11 tdd/11-a", PR11 + " tdd/11-a extra", PR11,
                                     PR11 + " tdd/11-a\n" + PR12 + " tdd/12-b"])
def test_a_trailer_whose_url_is_no_repositorys_pull_request_or_that_is_not_two_words_exits_1_naming_the_commit_nothing_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover, trailer):
    world = joined_world(monkeypatch, tmp_path, trailers=dict(JOINED, **{A: trailer + "\n"}))

    code, out, err = run_cli(stack_recover, [])

    assert (code, out, err.count("\n"), A in err, world.pushed) == (1, "", 1, True, []), err


def test_a_joined_branch_naming_no_run_has_its_branch_deleted_and_no_records_ref(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, commits=(A,), trailers={A: PR11 + " feature-a\n"})

    code, out, err = run_cli(stack_recover, [])

    assert (code, [args for args in world.pushed if "--delete" in args]) == (
        0, [("push", "--force-with-lease=feature-a:" + A, "origin", "--delete", "feature-a")]), err


def test_an_unusable_settle_window_tunable_exits_2_naming_it_before_any_read_or_lock(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, named=AssertionError("stack-branch.sh was read"))

    code, out, err = run_cli(stack_recover, [], env={"VERI_MERGE_SETTLE_READS": "zero"})

    assert (code, out, err.count("\n"), "VERI_MERGE_SETTLE_READS" in err, world.log) == (2, "", 1, True, []), err


def test_a_failed_read_of_the_joined_range_exits_2_naming_it_nothing_pushed_the_lock_freed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path, log_fails=True)

    code, out, err = run_cli(stack_recover, [])

    assert (code, out, err.count("\n"), "origin/stack..stack" in err and "nothing pushed" in err, world.pushed,
            world.scripts[-1][:2]) == (2, "", 1, True, [], ("merge-lock.sh", "release")), err


@pytest.mark.parametrize("interrupt", [KeyboardInterrupt, SystemExit])
def test_an_interrupt_after_the_merge_lock_was_taken_frees_the_lock_before_it_ends_the_recovery(
        monkeypatch, tmp_path, stack_recover, interrupt):
    world = joined_world(monkeypatch, tmp_path)

    def interrupted(*args, cwd=None):
        raise interrupt()

    monkeypatch.setattr(importlib.import_module("veri.git"), "network", interrupted)

    with pytest.raises(interrupt):
        stack_recover.main([])

    assert [ran[:2] for ran in world.scripts] == [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]


def test_a_pull_request_read_answering_no_json_or_no_json_object_is_read_again_within_the_settle_window(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path, pulls={11: ["not json", "[1]", json.dumps({"merged": True})]})

    code, out, err = run_cli(stack_recover, [], env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    reads = [call[1].rsplit("/", 1)[1] for call in world.log if call[0] == "gh"]
    assert (code, out, reads) == (0, "%s %s\n" % (TIP, URL), ["11", "11", "11", "12"]), err


def test_an_issue_join_whose_branch_exists_locally_pushes_its_commit_to_it_then_the_stack_reads_no_pull_request_and_exits_0_printing_the_tip(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, commits=(A,), trailers={A: "issue#11 tdd/11-a\n"},
                  refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE, "refs/heads/tdd/11-a": A})

    code, out, err = run_cli(stack_recover, [])

    written = [args[-1] for args in world.pushed if "--delete" not in args]
    reads = [call for call in world.log if call[0] == "gh"]
    assert (code, out.split()[:1], written, reads) == (
        0, [TIP], [A + ":refs/heads/tdd/11-a", TIP + ":refs/heads/stack"], []), err


def test_an_issue_join_whose_branch_does_not_exist_locally_pushes_nothing_to_it_still_pushes_the_stack_and_exits_0(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, commits=(A,), trailers={A: "issue#11 tdd/11-a\n"})

    code, out, err = run_cli(stack_recover, [])

    written = [args[-1] for args in world.pushed if "--delete" not in args]
    assert (code, written) == (0, [TIP + ":refs/heads/stack"]), err


D = "d" * 40  # the local tip of tdd/7-x, a run with a branch-base record that origin/<stack> has not joined


def test_after_a_clean_push_and_cleanup_the_branch_of_each_run_with_a_branch_base_record_not_joined_on_origin_stack_and_no_live_conductor_is_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git = importlib.import_module("veri.git")
    faked_out, faked_network = git.out, git.network

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        if args[:2] == ("worktree", "list"):
            world.log.append(("git",) + args)
            return "worktree %s\nHEAD %s\nbranch refs/heads/stack\n\nworktree %s\nHEAD %s\nbranch refs/heads/tdd/7-x\n" % (
                tmp_path, TIP, run, D)
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)

    code, out_, err = run_cli(stack_recover, [])

    stack = world.pushed.index(("push", "--force-with-lease=stack:" + BASE, "origin", TIP + ":refs/heads/stack"))
    branch = [args for args in world.pushed[stack + 1:]
              if "--delete" not in args and args[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    assert (code, branch != []) == (0, True), (err, world.pushed)


def test_a_runs_branch_is_read_from_its_own_worktree_so_with_the_main_tree_on_stack_the_runs_branch_is_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "stack": TIP, "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git = importlib.import_module("veri.git")
    faked_out, faked_network = git.out, git.network

    def head_of(cwd):
        inside = cwd is not None and os.path.realpath(cwd) == os.path.realpath(run)
        return "tdd/7-x" if inside else "stack"

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return head_of(cwd)
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/" + head_of(cwd)
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)

    code, out_, err = run_cli(stack_recover, [])

    stack = world.pushed.index(("push", "--force-with-lease=stack:" + BASE, "origin", TIP + ":refs/heads/stack"))
    written = [args[-1].rsplit(":", 1)[-1].removeprefix("refs/heads/") for args in world.pushed[stack + 1:]
               if "--delete" not in args]
    assert (code, "tdd/7-x" in written, "stack" in written) == (0, True, False), (err, world.pushed)


@pytest.mark.parametrize("failing", ["stack push", "cleanup"])
def test_when_the_stack_push_or_its_cleanup_does_not_exit_clean_a_run_with_a_branch_base_record_not_joined_and_no_live_conductor_is_left_untouched(
        monkeypatch, tmp_path, run_cli, stack_recover, failing):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D},
                  pushes={"refs/heads/stack": (128, "fatal: the remote hung up\n")} if failing == "stack push" else None,
                  answers={"stack-pr.sh": (2, "")} if failing == "cleanup" else None)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        return subprocess.CompletedProcess(["gh", *args], 0, "", "")

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)

    code, out_, err = run_cli(stack_recover, [])

    branch = [args for args in world.pushed
              if "--delete" not in args and args[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    scripts = [ran[0] for ran in world.scripts if ran[0] not in ("merge-lock.sh", "stack-pr.sh")]
    reads = [call for call in world.log if call[0] == "gh"]
    assert (code != 0, branch, scripts, reads) == (True, [], [], []), (err, world.log)


J = "e" * 40  # a commit on origin/<stack> whose Veri-Joined trailer names tdd/7-x
K = "f" * 40  # a newer commit on origin/<stack> with no Veri-Joined trailer
ON_ORIGIN = {K: "", J: "issue#7 tdd/7-x"}  # origin/<stack>'s commits, newest first, to their Veri-Joined trailers


def test_a_run_with_a_branch_base_record_whose_branch_a_veri_joined_trailer_on_origin_stack_names_is_left_alone(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D},
                  trailers={sha: said + "\n" if said else "" for sha, said in ON_ORIGIN.items()})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        if args[:1] == ("log",) and "origin/stack..stack" not in args:
            world.log.append(("git",) + args)
            shas = list(ON_ORIGIN)[::-1] if "--reverse" in args else list(ON_ORIGIN)
            form = next((arg.split("=", 1)[1] for arg in args if arg.startswith(("--format=", "--pretty="))), "%H")
            return "\n".join(re.sub(r"%\(trailers[^)]*\)", ON_ORIGIN[sha], form.replace("%H", sha)) for sha in shas)
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        return subprocess.CompletedProcess(["gh", *args], 0, "", "")

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)

    code, out_, err = run_cli(stack_recover, [])

    branch = [args for args in world.pushed
              if "--delete" not in args and args[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    scripts = [ran[0] for ran in world.scripts if ran[0] not in ("merge-lock.sh", "stack-pr.sh")]
    reads = [call for call in world.log if call[0] == "gh"]
    assert (code, branch, scripts, reads) == (0, [], [], []), (err, world.log)


PR7 = "https://github.com/owner/repo/pull/77"  # the draft pull request GitHub opens for tdd/7-x


def test_a_not_joined_run_whose_branch_already_has_a_pull_request_gets_none_opened_and_no_opened_line(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network
    existing = {"html_url": PR7, "number": 77, "draft": True, "state": "open",
                "head": {"ref": "tdd/7-x", "label": "owner:tdd/7-x", "repo": {"full_name": "owner/repo"}},
                "base": {"ref": "stack", "repo": {"full_name": "owner/repo"}}}
    opens = []

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        if "POST" in args or args[:2] == ("pr", "create"):
            opens.append(args)
            return subprocess.CompletedProcess(["gh", *args], 0, PR7 + "\n", "")
        if args[:2] in (("pr", "list"), ("pr", "view")):
            said = PR7 if "-q" in args or "--jq" in args else json.dumps([existing] if args[1] == "list" else existing)
            return subprocess.CompletedProcess(["gh", *args], 0, said + "\n", "")
        if args[:1] == ("api",) and "pulls" in args[-1] and not re.search(r"/pulls/\d+$", args[-1]):
            return subprocess.CompletedProcess(["gh", *args], 0, json.dumps([existing]) + "\n", "")
        return subprocess.CompletedProcess(["gh", *args], 0, "[]\n", "")

    def gh_api(path, stderr=None):
        return run_gh("api", path, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out_, err = run_cli(stack_recover, [])

    opened = [line for line in out_.splitlines() if line.startswith("opened ")]
    assert (code, opened, opens) == (0, [], []), (out_, err, world.log)


def test_a_not_joined_run_with_no_live_conductor_and_no_pull_request_gets_its_draft_opened_onto_the_stack_and_an_opened_line(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network
    created = {"html_url": PR7, "number": 77, "draft": True, "state": "open"}
    opens = []

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        quiet = "-q" in args or "--jq" in args
        if "POST" in args or args[:2] == ("pr", "create") or (args[:1] == ("api",) and any(
                arg.startswith(("draft=", "head=")) for arg in args)):
            opens.append(args)
            said = PR7 if quiet or args[:2] == ("pr", "create") else json.dumps(created)
            return subprocess.CompletedProcess(["gh", *args], 0, said + "\n", "")
        if args[:2] in (("pr", "list"), ("pr", "view")):
            return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")
        if args[:1] == ("api",) and re.search(r"/pulls/\d+$", args[-1]):
            return subprocess.CompletedProcess(["gh", *args], 0, json.dumps({"state": "closed", "merged": True}), "")
        return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")

    def gh_api(path, stderr=None):
        return run_gh("api", path, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out_, err = run_cli(stack_recover, [])

    def named(args, field, flag):
        for i, arg in enumerate(args):
            if arg.startswith(field + "="):
                return arg.split("=", 1)[1]
            if arg == flag and i + 1 < len(args):
                return args[i + 1]
        return None

    opened = [line for line in out_.splitlines() if line.startswith("opened ")]
    asked = [(named(args, "base", "--base"), named(args, "head", "--head"),
              "draft=true" in args or "--draft" in args,
              (named(args, "body", "--body") or "").startswith("<!-- veri:run-body -->\nCloses #7"))
             for args in opens]
    assert (code, opened, asked) == (0, ["opened %s issue#7" % PR7], [("stack", "tdd/7-x", True, True)]), (
        out_, err, world.log)


def test_a_not_joined_run_with_no_live_conductor_and_no_pull_request_gets_a_draft_titled_with_its_issues_title_from_github_and_a_body_stating_its_ledgers_step_count(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    ledger = ("# Plan for #7 — a title\n\n- [x] the first step ⟦criterion 1⟧\n"
              "- [ ] the second step ⟦criterion 1⟧\n- [ ] the third step ⟦criterion 2⟧\n")
    (run / ".tdd" / "issue-7.md").write_text(ledger)
    title = "Recovered runs reopen their claim"
    issue = {"number": 7, "title": title, "state": "open", "body": ""}
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network = git.out, git.network
    opens = []

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        if args[:1] == ("show",) and args[-1].endswith(":.tdd/issue-7.md"):
            world.log.append(("git",) + args)
            return ledger
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        world.log.append(("gh",) + args)
        quiet = "-q" in args or "--jq" in args
        if "POST" in args or args[:2] == ("pr", "create") or (args[:1] == ("api",) and any(
                arg.startswith(("draft=", "head=")) for arg in args)):
            opens.append(args)
            said = PR7 if quiet or args[:2] == ("pr", "create") else json.dumps(
                {"html_url": PR7, "number": 77, "draft": True, "state": "open"})
            return subprocess.CompletedProcess(["gh", *args], 0, said + "\n", "")
        if args[:2] == ("issue", "view") or any(re.search(r"issues/7$", arg) for arg in args):
            return subprocess.CompletedProcess(["gh", *args], 0, (title if quiet else json.dumps(issue)) + "\n", "")
        if args[:2] in (("pr", "list"), ("pr", "view")):
            return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")
        if args[:1] == ("api",) and re.search(r"/pulls/\d+$", args[-1]):
            return subprocess.CompletedProcess(["gh", *args], 0, json.dumps({"state": "closed", "merged": True}), "")
        return subprocess.CompletedProcess(["gh", *args], 0, "" if quiet else "[]\n", "")

    def gh_api(path, stderr=None):
        return run_gh("api", path, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out_, err = run_cli(stack_recover, [])

    def named(args, field, flag):
        for i, arg in enumerate(args):
            if arg.startswith(field + "="):
                return arg.split("=", 1)[1]
            if arg == flag and i + 1 < len(args):
                return args[i + 1]
        return None

    asked = [(title in (named(args, "title", "--title") or ""),
              "3 steps planned" in (named(args, "body", "--body") or "")) for args in opens]
    assert (code, asked) == (0, [(True, True)]), (out_, err, world.log)


def test_a_not_joined_run_with_no_live_conductor_has_its_rebase_onto_default_sh_run_in_its_worktree_after_its_branchs_push_and_exits_0_when_it_exits_0(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    run = tmp_path / ".tdd" / "wt" / "7"
    (tmp_path / ".git" / "worktrees" / "7").mkdir(parents=True)
    (tmp_path / ".git" / "worktrees" / "7" / "HEAD").write_text("ref: refs/heads/tdd/7-x\n")
    run.mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / "7"))
    git, stack_fix = importlib.import_module("veri.git"), importlib.import_module("veri.stack_fix")
    faked_out, faked_network, faked_script = git.out, git.network, stack_fix.script
    rebases = []

    def out(*args, cwd=None):
        if args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                    ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/7-x"
        if args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/7-x"
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def script(name, *args, limit=None, cwd=None):
        if name == "rebase-onto-default.sh":
            rebases.append((len(world.log), None if cwd is None else os.path.realpath(cwd)))
        return faked_script(name, *args, limit=limit, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    pushes = [i for i, call in enumerate(world.log) if call[:2] == ("git", "push") and "--delete" not in call
              and call[-1].rsplit(":", 1)[-1] in ("tdd/7-x", "refs/heads/tdd/7-x")]
    after = [at > pushes[0] if pushes else None for at, _ in rebases]
    assert (code, [where for _, where in rebases], after) == (0, [os.path.realpath(run)], [True]), (
        out_, err, world.log)


def test_stack_fix_script_starts_the_sibling_script_with_the_cwd_it_is_given_as_its_working_directory(
        tmp_path, fake_processes):
    stack_fix = importlib.import_module("veri.stack_fix")
    run = tmp_path / ".tdd" / "wt" / "7"
    run.mkdir(parents=True)
    fake = fake_processes.answers({"rebase-onto-default.sh": (0, "", "")})

    code, said = stack_fix.script("rebase-onto-default.sh", cwd=str(run))

    started = [(os.path.basename(argv[0]), None if kwargs.get("cwd") is None else os.path.realpath(kwargs["cwd"]))
               for argv, kwargs in fake.seen]
    assert (code, started) == (0, [("rebase-onto-default.sh", os.path.realpath(run))])


def test_a_runs_rebase_onto_default_sh_exiting_other_than_0_is_named_with_its_issue_and_exit_the_other_runs_still_pushed_opened_and_rebased_and_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    tips = {"7": D, "8": "e" * 40}
    refs = {"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE}
    for issue, sha in tips.items():
        refs.update({"refs/heads/tdd/%s-x" % issue: sha, "tdd/%s-x" % issue: sha})
    world = World(monkeypatch, tmp_path, refs=refs)
    (tmp_path / ".tdd").mkdir()
    for issue in tips:
        (tmp_path / ".tdd" / ("issue-%s-branch-base" % issue)).write_text(BASE + "\n")
        (tmp_path / ".git" / "worktrees" / issue).mkdir(parents=True)
        (tmp_path / ".git" / "worktrees" / issue / "HEAD").write_text("ref: refs/heads/tdd/%s-x\n" % issue)
        (tmp_path / ".tdd" / "wt" / issue).mkdir(parents=True)
        (tmp_path / ".tdd" / "wt" / issue / ".git").write_text(
            "gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / issue))
    git, stack_fix = importlib.import_module("veri.git"), importlib.import_module("veri.stack_fix")
    faked_out, faked_network, faked_script = git.out, git.network, stack_fix.script
    rebases = []

    def run_of(cwd):
        name = os.path.basename(os.path.normpath(str(cwd))) if cwd is not None else None
        return name if name in tips else None

    def out(*args, cwd=None):
        issue = run_of(cwd)
        if issue and args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                              ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/%s-x" % issue
        if issue and args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/%s-x" % issue
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def script(name, *args, limit=None, cwd=None):
        if name == "rebase-onto-default.sh":
            rebases.append(run_of(cwd))
            if len(rebases) == 1:
                world.log.append((name,) + args)
                return 1, ""
        return faked_script(name, *args, limit=limit, cwd=cwd)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    failed = rebases[0] if rebases else None
    pushed = sorted({args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "") for args in world.pushed
                     if "--delete" not in args and args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "")
                     in ("tdd/7-x", "tdd/8-x")})
    opened = sorted(line.rsplit(" ", 1)[-1] for line in out_.splitlines() if line.startswith("opened "))
    named = [line for line in err.splitlines() if "rebase-onto-default.sh" in line
             and re.search(r"\b%s\b" % failed, line) and re.search(r"\b1\b", line)]
    assert (code, sorted(rebases), pushed, opened, named != []) == (
        2, ["7", "8"], ["tdd/7-x", "tdd/8-x"], ["issue#7", "issue#8"], True), (out_, err, world.log)


def test_a_not_joined_run_whose_conductor_is_live_is_named_live_on_stderr_and_nothing_of_it_is_pushed_opened_or_rebased_the_exit_unchanged(
        monkeypatch, tmp_path, run_cli, stack_recover):
    tips = {"7": D, "8": "e" * 40}
    refs = {"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE}
    for issue, sha in tips.items():
        refs.update({"refs/heads/tdd/%s-x" % issue: sha, "tdd/%s-x" % issue: sha})
    world = World(monkeypatch, tmp_path, refs=refs)
    (tmp_path / ".tdd").mkdir()
    for issue in tips:
        (tmp_path / ".tdd" / ("issue-%s-branch-base" % issue)).write_text(BASE + "\n")
        (tmp_path / ".git" / "worktrees" / issue).mkdir(parents=True)
        (tmp_path / ".git" / "worktrees" / issue / "HEAD").write_text("ref: refs/heads/tdd/%s-x\n" % issue)
        (tmp_path / ".tdd" / "wt" / issue / ".tdd").mkdir(parents=True)
        (tmp_path / ".tdd" / "wt" / issue / ".git").write_text(
            "gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / issue))
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid").write_text("4242\n")
    git, stack_fix = importlib.import_module("veri.git"), importlib.import_module("veri.stack_fix")
    pid_file = importlib.import_module("veri.pid_file")
    faked_out, faked_network, faked_script = git.out, git.network, stack_fix.script
    rebases = []

    def run_of(cwd):
        name = os.path.basename(os.path.normpath(str(cwd))) if cwd is not None else None
        return name if name in tips else None

    def reading(path):
        return ("4242", None) if run_of(path) == "7" else (None, "no conductor.pid")

    def out(*args, cwd=None):
        issue = run_of(cwd)
        if issue and args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                              ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/%s-x" % issue
        if issue and args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/%s-x" % issue
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def script(name, *args, limit=None, cwd=None):
        if name == "rebase-onto-default.sh":
            rebases.append(run_of(cwd))
        return faked_script(name, *args, limit=limit, cwd=cwd)

    monkeypatch.setattr(pid_file, "_reading", reading)
    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    pushed = sorted({args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "") for args in world.pushed
                     if "--delete" not in args and args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "")
                     in ("tdd/7-x", "tdd/8-x")})
    opened = sorted(line.rsplit(" ", 1)[-1] for line in out_.splitlines() if line.startswith("opened "))
    live = [line for line in err.splitlines() if line.endswith("issue#7 live: left to its own next rebase")]
    assert (code, sorted(rebases), pushed, opened, len(live)) == (0, ["8"], ["tdd/8-x"], ["issue#8"], 1), (
        out_, err, world.log)


def test_a_branch_base_record_whose_run_worktree_has_been_removed_does_not_crash_it_and_the_other_not_joined_runs_are_still_pushed_opened_and_rebased(
        monkeypatch, tmp_path, run_cli, stack_recover):
    tips = {"8": D, "9": "e" * 40}
    refs = {"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE}
    for issue, sha in tips.items():
        refs.update({"refs/heads/tdd/%s-x" % issue: sha, "tdd/%s-x" % issue: sha})
    world = World(monkeypatch, tmp_path, refs=refs)
    (tmp_path / ".tdd").mkdir()
    for issue in ("7", *tips):
        (tmp_path / ".tdd" / ("issue-%s-branch-base" % issue)).write_text(BASE + "\n")
    for issue in tips:
        (tmp_path / ".git" / "worktrees" / issue).mkdir(parents=True)
        (tmp_path / ".git" / "worktrees" / issue / "HEAD").write_text("ref: refs/heads/tdd/%s-x\n" % issue)
        (tmp_path / ".tdd" / "wt" / issue).mkdir(parents=True)
        (tmp_path / ".tdd" / "wt" / issue / ".git").write_text(
            "gitdir: %s\n" % (tmp_path / ".git" / "worktrees" / issue))
    git, stack_fix = importlib.import_module("veri.git"), importlib.import_module("veri.stack_fix")
    faked_out, faked_network, faked_script = git.out, git.network, stack_fix.script
    rebases = []

    def run_of(cwd):
        name = os.path.basename(os.path.normpath(str(cwd))) if cwd is not None else None
        return name if name in tips else None

    def out(*args, cwd=None):
        if cwd is not None and not os.path.isdir(cwd):
            raise git.GitFailed(args, None, "No such file or directory: %r" % cwd)
        issue = run_of(cwd)
        if issue and args in (("rev-parse", "--abbrev-ref", "HEAD"), ("symbolic-ref", "--short", "HEAD"),
                              ("branch", "--show-current")):
            world.log.append(("git",) + args)
            return "tdd/%s-x" % issue
        if issue and args == ("symbolic-ref", "HEAD"):
            world.log.append(("git",) + args)
            return "refs/heads/tdd/%s-x" % issue
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args[:1] == ("push",) and "--delete" not in args and ":" not in args[-1]:
            world.log.append(("git",) + args)
            world.pushed.append(args)
            return subprocess.CompletedProcess(["git", *args], 0, "", "")
        return faked_network(*args, cwd=cwd)

    def script(name, *args, limit=None, cwd=None):
        if name == "rebase-onto-default.sh":
            rebases.append(run_of(cwd))
        return faked_script(name, *args, limit=limit, cwd=cwd)

    listed = os.listdir
    monkeypatch.setattr(os, "listdir", lambda path=".": sorted(listed(path)))
    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(stack_fix, "script", script)

    code, out_, err = run_cli(stack_recover, [])

    pushed = sorted({args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "") for args in world.pushed
                     if "--delete" not in args and args[-1].rsplit(":", 1)[-1].replace("refs/heads/", "")
                     in ("tdd/8-x", "tdd/9-x")})
    opened = sorted(line.rsplit(" ", 1)[-1] for line in out_.splitlines() if line.startswith("opened "))
    assert (code, sorted(rebases), pushed, opened) == (0, ["8", "9"], ["tdd/8-x", "tdd/9-x"], ["issue#8", "issue#9"]), (
        out_, err, world.log)


def _one_not_joined_run(monkeypatch, tmp_path, push=(0, ""), listing=(0, "[]"), create=(0, PR7)):
    """A World with one not-joined run, issue 7 on tdd/7-x with no live conductor, whose plain push answers <push>
    (exit code, stderr), whose `pulls?head=` listing answers <listing> (exit code, stdout) and whose draft creation
    answers <create> (exit code, stdout)."""
    world = World(monkeypatch, tmp_path, refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE,
                                               "refs/heads/tdd/7-x": D, "tdd/7-x": D})
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(BASE + "\n")
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked_out, faked_network, faked_gh = git.out, git.network, github.run_gh
    world.creates = []

    def out(*args, cwd=None):
        if args == ("symbolic-ref", "--short", "HEAD"):
            return "tdd/7-x"
        if args[:1] == ("show",) and args[-1].endswith(":.tdd/issue-7.md"):
            return "# Plan for #7\n\n- [ ] the step ⟦criterion 1⟧\n"
        return faked_out(*args, cwd=cwd)

    def network(*args, cwd=None):
        if args == ("push", "origin", "tdd/7-x"):
            world.log.append(("git",) + args)
            return subprocess.CompletedProcess(["git", *args], push[0], "", push[1])
        return faked_network(*args, cwd=cwd)

    def run_gh(*args, stderr=None):
        if args[:1] == ("api",) and "pulls?head=" in args[-1]:
            world.log.append(("gh",) + args)
            return subprocess.CompletedProcess(["gh", *args], listing[0], listing[1], "")
        if any(arg == "draft=true" for arg in args):
            world.creates.append(args)
            return subprocess.CompletedProcess(["gh", *args], create[0], create[1], "")
        return faked_gh(*args, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "network", network)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: run_gh("api", path, stderr=stderr))
    return world


def _rebased(world):
    return [call for call in world.scripts if call[0] == "rebase-onto-default.sh"]


def test_a_run_whose_push_fails_gets_no_draft_and_no_rebase_and_the_recovery_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path, push=(1, "rejected"))

    code, out_, err = run_cli(stack_recover, [])

    assert (code, world.creates, _rebased(world), "opened" in out_, "issue#7" in err) == (
        2, [], [], False, True), (out_, err, world.log)


def test_a_run_whose_draft_creation_fails_prints_no_opened_line_and_the_recovery_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path, create=(1, ""))

    code, out_, err = run_cli(stack_recover, [])

    assert (code, len(world.creates), "opened" in out_, "issue#7" in err) == (2, 1, False, True), (
        out_, err, world.log)


def test_an_empty_pull_request_listing_is_no_answer_so_the_run_gets_no_draft_and_the_recovery_exits_2(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path, listing=(0, ""))

    code, out_, err = run_cli(stack_recover, [])

    assert (code, world.creates, "opened" in out_, "Traceback" in err, "issue#7" in err) == (
        2, [], False, False, True), (out_, err, world.log)


def test_a_run_whose_push_draft_and_listing_answer_gets_its_opened_line_and_its_rebase(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = _one_not_joined_run(monkeypatch, tmp_path)

    code, out_, err = run_cli(stack_recover, [])

    assert (code, out_.splitlines()[-1], len(_rebased(world))) == (0, "opened %s issue#7" % PR7, 1), (
        out_, err, world.log)
    assert ("gh", "api", "repos/{owner}/{repo}/pulls?head={owner}:tdd/7-x") in world.log
