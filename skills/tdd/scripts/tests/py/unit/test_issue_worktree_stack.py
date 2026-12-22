"""In-process cases for veri/issue_worktree.py in a repository whose CLAUDE.md names a stack branch (PRD 034.1b)."""
import importlib
import os

import pytest

STACK_TIP = "5555555555555555555555555555555555555555"
LOCAL_STACK_TIP = "6666666666666666666666666666666666666666"


@pytest.fixture(autouse=True)
def case_works_in_its_scratch_tree(tmp_path, monkeypatch):
    """issue_worktree.py runs git with no cwd; from the case's own tmp_path the git guard sees every call."""
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def issue_worktree():
    return importlib.import_module("veri.issue_worktree")


class Origin:
    """origin as the fake git sees it: which branches it holds, and how each network call answers."""

    def __init__(self, stack=True, push=(0, "", ""), fetch=(0, "", ""), listing=None, created_meanwhile=False):
        self.stack = stack
        self.push = push
        self.fetch = fetch
        self.listing = listing
        self.created_meanwhile = created_meanwhile


def stacked_world(fake_processes, tmp_path, origin, stack_line="veri: stack branch: stack\n",
                  stack_sha=(0, STACK_TIP + "\n", ""), local_stack_sha=(0, LOCAL_STACK_TIP + "\n", ""), extra=None):
    """A main clone at <tmp_path>/repo whose CLAUDE.md holds <stack_line>, origin/HEAD naming trunk, no branch for
    issue 7 anywhere, <origin> answering the stack's ls-remote, push and fetch, and `git rev-parse` of origin/stack
    answering <stack_sha>, and of the local stack <local_stack_sha>.
    <extra> adds or overrides answers. Returns (fake, worktree path)."""
    main_tree = tmp_path / "repo"
    main_tree.mkdir()
    (main_tree / "CLAUDE.md").write_text(stack_line)
    path = "%s/.tdd/wt/7" % main_tree
    registry = "worktree %s\nHEAD 1111111111111111111111111111111111111111\nbranch refs/heads/trunk\n\n" % main_tree

    def ls_stack(line, **_):
        if origin.listing is not None:
            return origin.listing
        return 0, ("%s\trefs/heads/stack\n" % STACK_TIP) if origin.stack else "", ""

    def push(line, **_):
        if origin.created_meanwhile:
            origin.stack = True
        elif origin.push[0] == 0:
            origin.stack = True
        return origin.push

    def ls_after_push(line, **_):
        origin.listing = None
        return ls_stack(line)

    fake = fake_processes.answers({
        "git worktree list --porcelain": (0, registry, ""),
        "git show-ref --verify --quiet": (1, "", ""),
        "git for-each-ref": (0, "", ""),
        "git remote get-url origin": (0, "/srv/origin.git\n", ""),
        "git ls-remote --heads origin refs/heads/tdd/7-*": (0, "", ""),
        "git check-ref-format --branch": lambda line, **_: (0, line.rsplit(" ", 1)[-1] + "\n", ""),
        "git symbolic-ref --quiet --short refs/remotes/origin/HEAD": (0, "origin/trunk\n", ""),
        "git ls-remote --symref origin HEAD": (0, "ref: refs/heads/trunk\tHEAD\n", ""),
        "git ls-remote --heads origin refs/heads/stack": ls_stack,
        "git fetch -q origin +refs/heads/trunk:refs/remotes/origin/trunk": lambda line, **_: origin.fetch,
        "git push origin refs/remotes/origin/trunk:refs/heads/stack": push,
        "git fetch -q origin +refs/heads/stack:refs/remotes/origin/stack": lambda line, **_: origin.fetch,
        "git worktree add": (0, "", ""),
        "git fetch -q origin trunk": (0, "", ""),
        "git rev-parse --verify --quiet refs/remotes/origin/stack^{commit}": stack_sha,
        "git rev-parse --verify --quiet refs/heads/stack^{commit}": local_stack_sha,
        **(extra or {}),
    })
    return fake, path


def added(fake):
    return [c for c in fake.calls if c.startswith("git worktree add")]


def pushes(fake):
    return [c for c in fake.calls if c.startswith("git push")]


def test_cuts_a_new_runs_branch_from_origin_stack_as_just_fetched(fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True))

    code = issue_worktree.main(["7", "slug"])

    fetched = fake.calls.index("git fetch -q origin +refs/heads/stack:refs/remotes/origin/stack")
    cut = fake.calls.index("git worktree add -q --no-track -b tdd/7-slug %s origin/stack" % path)
    assert (code, capsys.readouterr().out, fetched < cut, pushes(fake)) == (0, path + "\n", True, [])


def test_with_no_stack_on_origin_pushes_it_at_the_default_branchs_tip_unforced_then_cuts_from_it(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=False))

    code = issue_worktree.main(["7", "slug"])

    order = [c for c in fake.calls if c.startswith(("git fetch", "git push", "git worktree add"))]
    assert (code, capsys.readouterr().out, order) == (0, path + "\n", [
        "git fetch -q origin +refs/heads/trunk:refs/remotes/origin/trunk",
        "git push origin refs/remotes/origin/trunk:refs/heads/stack",
        "git fetch -q origin +refs/heads/stack:refs/remotes/origin/stack",
        "git worktree add -q --no-track -b tdd/7-slug %s origin/stack" % path])


@pytest.mark.parametrize("push", [(1, "", " ! [rejected] (fetch first)\n"), (124, "", "no answer after 600s\n")])
def test_a_refused_or_unanswered_push_of_the_stack_exits_2_with_no_branch_and_no_worktree(
        fake_processes, tmp_path, capsys, issue_worktree, push):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=False, push=push))

    code = issue_worktree.main(["7", "slug"])

    out, err = capsys.readouterr()
    assert (code, out, added(fake), "stack" in err) == (2, "", [], True)


def test_a_push_refused_because_another_machine_created_the_stack_fetches_it_and_cuts_from_it(
        fake_processes, tmp_path, capsys, issue_worktree):
    origin = Origin(stack=False, push=(1, "", " ! [rejected] stack (fetch first)\n"), created_meanwhile=True)
    fake, path = stacked_world(fake_processes, tmp_path, origin)

    code = issue_worktree.main(["7", "slug"])

    after_push = [c for c in fake.calls[fake.calls.index("git push origin refs/remotes/origin/trunk:refs/heads/stack") + 1:]
                  if c.startswith(("git fetch", "git worktree add"))]
    assert (code, capsys.readouterr().out, after_push[-2:]) == (0, path + "\n", [
        "git fetch -q origin +refs/heads/stack:refs/remotes/origin/stack",
        "git worktree add -q --no-track -b tdd/7-slug %s origin/stack" % path])


@pytest.mark.parametrize("claude_md", ["# no stack named here\n", "The `veri: stack branch:` line is not stated here.\n"])
def test_with_no_stack_branch_named_the_cut_is_from_origin_default_and_nothing_is_pushed(
        fake_processes, tmp_path, capsys, issue_worktree, claude_md):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=False), stack_line=claude_md)

    code = issue_worktree.main(["7", "slug"])

    assert (code, capsys.readouterr().out, pushes(fake), added(fake)) == (
        0, path + "\n", [], ["git worktree add -q --no-track -b tdd/7-slug %s origin/trunk" % path])


def test_an_issue_a_pull_request_merged_into_the_stack_closes_is_refused_as_claimed_with_no_open_pull_request_naming_it(
        fake_processes, tmp_path, monkeypatch, capsys, issue_worktree):
    fixtures = tmp_path / "gh"
    fixtures.mkdir()
    (fixtures / "prs.json").write_text("[]")
    (fixtures / "stack-prs.json").write_text('[{"body": "Closes #7", "state": "MERGED", "baseRefName": "stack", "isCrossRepository": false, "url": "https://x/pull/3"}]')
    monkeypatch.setenv("VERI_GH_JSON", str(fixtures))
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True))

    code = issue_worktree.main(["7", "slug"])

    out, err = capsys.readouterr()
    assert (code, out, added(fake), "claimed" in err) == (2, "", [], True), err



def test_a_stacked_cut_records_the_base_it_cut_from_in_the_runs_own_state(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True))

    code = issue_worktree.main(["7", "slug"])

    with open(path + "/.tdd/issue-7-base") as recorded:
        assert (code, recorded.read()) == (0, "stack\n")


def test_a_stacked_cut_records_origin_stacks_sha_as_read_for_the_cut_beside_the_unchanged_base_name(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True))

    code = issue_worktree.main(["7", "slug"])

    with open(path + "/.tdd/issue-7-base-sha") as sha, open(path + "/.tdd/issue-7-base") as name:
        assert (code, sha.read(), name.read()) == (0, STACK_TIP + "\n", "stack\n")


def test_an_unstacked_cut_records_no_base_sha(fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=False), stack_line="# no stack named here\n")

    code = issue_worktree.main(["7", "slug"])

    assert (code, os.path.exists(path + "/.tdd/issue-7-base-sha")) == (0, False)


def test_a_stacked_cut_whose_read_of_origin_stack_gets_no_answer_exits_2_with_no_worktree(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True), stack_sha=(128, "", "fatal: broken\n"))

    code = issue_worktree.main(["7", "slug"])

    assert (code, added(fake), os.path.exists(path)) == (2, [], False)


def git_operations_outage(tmp_path, components="Git Operations, Pull Requests"):
    """The main clone's `.tdd/github-outage`, naming <components> in its status line's second field."""
    (tmp_path / "repo" / ".tdd").mkdir(exist_ok=True)
    (tmp_path / "repo" / ".tdd" / "github-outage").write_text(
        "Incident with Git\t%s\t2026-11-16 05:59\t42\nhttps://example.invalid/o/r/pull/7\n" % components)


def talks_to_origin(fake):
    return [c for c in fake.calls if c.startswith(("git ls-remote", "git fetch", "git push"))]


def test_a_git_operations_outage_cut_runs_no_ls_remote_or_fetch_and_cuts_from_the_local_stack(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True))
    git_operations_outage(tmp_path)

    code = issue_worktree.main(["7", "slug"])

    assert (code, capsys.readouterr().out, talks_to_origin(fake), added(fake)) == (
        0, path + "\n", [], ["git worktree add -q --no-track -b tdd/7-slug %s stack" % path])


def test_a_git_operations_outage_cut_with_origins_issue_branch_held_by_another_lane_asks_origin_nothing_and_exits_2(
        fake_processes, tmp_path, capsys, monkeypatch, issue_worktree):
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_view", lambda number, field: "taken:other\n",
                        raising=False)
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True), extra={
        "git show-ref --verify --quiet refs/remotes/origin/tdd/7-slug": (0, "", ""),
        "git for-each-ref --format=%(refname) refs/remotes/origin/tdd/7-*": (0, "refs/remotes/origin/tdd/7-slug\n", ""),
        "git ls-remote --heads origin refs/heads/tdd/7-*": (0, "1234\trefs/heads/tdd/7-slug\n", "")})
    git_operations_outage(tmp_path)

    code = issue_worktree.main(["7", "slug"])

    err = capsys.readouterr().err
    assert (code, talks_to_origin(fake), added(fake), "Git Operations" in err, "origin/tdd/7-slug" in err) == (
        2, [], [], True, True)


def test_a_git_operations_outage_cut_records_the_local_stacks_sha_as_its_base_sha(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True))
    git_operations_outage(tmp_path)

    code = issue_worktree.main(["7", "slug"])

    with open(path + "/.tdd/issue-7-base-sha") as sha, open(path + "/.tdd/issue-7-base") as name:
        assert (code, sha.read(), name.read()) == (0, LOCAL_STACK_TIP + "\n", "stack\n")


def test_a_git_operations_outage_cut_with_no_local_stack_exits_2_naming_it_with_no_worktree(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True), local_stack_sha=(1, "", ""))
    git_operations_outage(tmp_path)

    code = issue_worktree.main(["7", "slug"])

    err = capsys.readouterr().err
    assert (code, added(fake), talks_to_origin(fake), "Git Operations" in err, "local stack" in err) == (
        2, [], [], True, True)


@pytest.mark.parametrize("components", ["Issues, Git Operations", "API Requests, Git Operations"])
def test_an_outage_naming_issues_or_api_requests_beside_git_operations_keeps_every_origin_call_of_the_cut(
        fake_processes, tmp_path, capsys, issue_worktree, components):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=True))
    git_operations_outage(tmp_path, components)

    code = issue_worktree.main(["7", "slug"])

    assert (code, talks_to_origin(fake), added(fake)) == (0, [
        "git ls-remote --heads origin refs/heads/tdd/7-*",
        "git ls-remote --symref origin HEAD",
        "git ls-remote --heads origin refs/heads/stack",
        "git fetch -q origin +refs/heads/stack:refs/remotes/origin/stack"],
        ["git worktree add -q --no-track -b tdd/7-slug %s origin/stack" % path])


def test_a_git_operations_outage_cut_with_no_stack_branch_named_exits_2_naming_both_with_no_worktree(
        fake_processes, tmp_path, capsys, issue_worktree):
    fake, path = stacked_world(fake_processes, tmp_path, Origin(stack=False), stack_line="# no stack named here\n")
    git_operations_outage(tmp_path)

    code = issue_worktree.main(["7", "slug"])

    err = capsys.readouterr().err
    assert (code, added(fake), talks_to_origin(fake), "Git Operations" in err, "no stack branch" in err) == (
        2, [], [], True, True)


def test_a_cloud_root_cut_hands_the_runs_tdd_dir_and_the_files_seeded_before_and_written_after_it_to_uid_1000_issue_5983(
        fake_processes, tmp_path, monkeypatch, capsys, issue_worktree):
    path = "%s/.tdd/wt/7" % (tmp_path / "repo")

    def check_out(line, **_):
        os.makedirs(path)
        return 0, "", ""

    shared = tmp_path / "repo" / ".git"

    def sharing(line, **_):
        if "core.sharedrepository" in line.lower():
            return 0, "", ""
        if "--git-common-dir" in line:
            return 0, "%s\n" % shared, ""
        raise AssertionError("unexpected command: %r" % (line,))

    fake, _ = stacked_world(fake_processes, tmp_path, Origin(stack=True),
                            extra={"git worktree add": check_out, "": sharing})
    shared.mkdir()
    os.makedirs(path + "/.tdd")
    seeded = ["events.jsonl", "conductor.pid", "issue-7-timeout"]
    for name in seeded:
        with open("%s/.tdd/%s" % (path, name), "w") as f:
            f.write("seeded\n")
    handed = set()

    def chown(target, uid, gid, **_):
        if (uid, gid) == (1000, 1000) and os.path.lexists(target):
            handed.add(str(target))

    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setattr(os, "lchown", chown)

    code = issue_worktree.main(["7", "slug"])

    owed = [path + "/.tdd"] + ["%s/.tdd/%s" % (path, name)
                               for name in seeded + ["issue-7-base", "issue-7-base-sha"]]
    assert (code, [p[len(path) + 1:] for p in owed if p not in handed]) == (0, [])
