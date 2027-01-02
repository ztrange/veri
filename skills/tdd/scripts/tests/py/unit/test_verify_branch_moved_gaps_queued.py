"""The verify-branch stage when a secondary rate limit refuses the moved-gaps issue: the queued entry."""
import importlib
import json
import re
import subprocess

import pytest
from veri import github_issues
from verify_branch_support import BASE


def test_6569_when_a_secondary_rate_limit_refuses_the_moved_gaps_issue_it_is_queued_and_the_stage_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    refused, queued = [], []

    def create(title, body, *labels):
        refused.append((title, body, sorted(labels)))
        raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue",
                        lambda top, title, body, labels: queued.append((title, body, sorted(labels))))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, queued) == (0, refused)
    assert [(title, labels) for title, _, labels in queued] == [
        ("Replace the untested code #12 moved", ["candidate", "filed-by:main", "legacy"])]


def test_6569_when_a_secondary_rate_limit_refuses_the_label_post_the_moved_gaps_issue_is_queued_and_the_stage_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    queued = []

    def gh(*args, **kwargs):
        if "repos/{owner}/{repo}/labels" not in args:
            pytest.fail("gh %s" % (args,))
        return subprocess.CompletedProcess(args, 1, "", "gh: You have exceeded a secondary rate limit (HTTP 403)\n")

    monkeypatch.setattr(github, "run_gh", gh)
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue",
                        lambda top, title, body, labels: queued.append((title, body, sorted(labels))))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, [(title, "lib/gears.py | mesh | an empty train raises" in body, labels)
                   for title, body, labels in queued]) == (
        0, [("Replace the untested code #12 moved", True, ["candidate", "filed-by:main", "legacy"])])


def test_6569_when_a_secondary_rate_limit_refuses_the_body_replacement_of_the_runs_open_issue_it_is_queued_and_the_stage_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    own = json.dumps([{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
                       "body": "## Untested code\n"}])
    queued = []

    def gh(*args, **kwargs):
        if "PATCH" not in args:
            pytest.fail("gh %s" % (args,))
        return subprocess.CompletedProcess(args, 1, "", "gh: You have exceeded a secondary rate limit (HTTP 403)\n")

    monkeypatch.setattr(github, "run_gh", gh)
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: own)
    monkeypatch.setattr(github_queue, "queue_issue",
                        lambda top, title, body, labels: queued.append((title, body, sorted(labels))))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    marker = wt / ".tdd" / "issue-12-branch-verified"
    assert (code, [(title, "lib/gears.py | mesh | an empty train raises" in body, labels)
                   for title, body, labels in queued], marker.exists()) == (
        0, [("Replace the untested code #12 moved", True, ["candidate", "filed-by:main", "legacy"])], True)


def test_6569_a_rate_limited_moved_gaps_issue_is_queued_in_the_main_tree_of_the_runs_worktree_not_of_the_current_directory(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    main, caller = tmp_path / "main", tmp_path / "caller"
    wt = main / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (main / ".git").mkdir()
    (caller / ".git").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (main / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")

    def refused(*a):
        raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(caller))[0]
    queue = main / ".tdd" / "github-queue"
    titles = [json.loads(line)["title"] for line in queue.read_text().splitlines()] if queue.exists() else []
    assert (code, titles, (caller / ".tdd" / "github-queue").exists()) == (
        0, ["Replace the untested code #12 moved"], False)


def test_6594_a_direct_moved_gaps_write_drops_the_queued_entry_from_the_main_tree_of_the_runs_worktree_not_of_the_current_directory(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    main, caller = tmp_path / "main", tmp_path / "caller"
    wt = main / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (main / ".git").mkdir()
    (caller / ".git").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (main / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/40")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    github_queue.queue_issue(str(main), "Replace the untested code #12 moved", "## queued\n", ["legacy"])

    code, _, err = run_cli(verify_branch, ["12"], cwd=str(caller))

    assert (code, (main / ".tdd" / "github-queue").exists()) == (0, False), err


def test_6569_when_the_moved_gaps_issue_is_queued_the_file_names_a_queued_issue_for_each_gap_no_other_issue_holds(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\n"
        "MOVED_GAP: lib/brakes.py | clamp | a worn pad is reported\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])

    def refused(*a):
        raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [["#None" in line, "queued" in line.lower(), re.findall(r"#(\d+)", line)]
             for behaviour in ("an empty train raises", "a slack spring is refused", "a worn pad is reported")
             for line in lines if behaviour in line]
    assert (code, named) == (0, [[False, False, ["40"]], [False, True, []], [False, True, []]])


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_later_passs_direct_write_of_the_moved_gaps_issue_drops_the_rate_limit_queued_entry_so_a_replay_keeps_its_body(
        monkeypatch, run_cli, tmp_path, already_open):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    issues = [{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
               "body": "## Untested code\n"}] if already_open else []
    limited, tip = [True], ["a" * 40]

    def refuse_while_limited():
        if limited[0]:
            raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    def create(title, body, *labels):
        refuse_while_limited()
        issues.append({"number": 40, "title": title, "url": "/issues/40", "body": body})
        return "/issues/40"

    def edit(number, body_file):
        refuse_while_limited()
        with open(body_file) as handle:
            issues[0]["body"] = handle.read()

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: json.dumps(issues))
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip[0] + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    monkeypatch.setattr(fused, "call", fused.run_script)

    def review(gap):
        (wt / ".tdd" / "verify-branch.reason").write_text("MOVED_GAP: %s\nVERDICT: PASS\n" % gap)
        return run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]

    first = review("lib/gears.py | mesh | an empty train raises")
    limited[0], tip[0] = False, "b" * 40
    second = review("lib/springs.py | recoil | a slack spring is refused")
    github_queue.replay(str(tmp_path))
    assert (first, second, [("lib/gears.py" in issue["body"], "lib/springs.py" in issue["body"])
                            for issue in issues]) == (0, 0, [(False, True)])


def test_6594_a_later_pass_with_no_moved_gap_left_drops_the_rate_limit_queued_entry_so_a_replay_files_nothing(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    issues = []
    limited, tip = [True], ["a" * 40]

    def create(title, body, *labels):
        if limited[0]:
            raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")
        issues.append({"number": 40, "title": title, "url": "/issues/40", "body": body})
        return "/issues/40"

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: json.dumps(issues))
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip[0] + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    monkeypatch.setattr(fused, "call", fused.run_script)

    def review(reason):
        (wt / ".tdd" / "verify-branch.reason").write_text(reason + "VERDICT: PASS\n")
        return run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]

    first = review("MOVED_GAP: lib/gears.py | mesh | an empty train raises\n")
    limited[0], tip[0] = False, "b" * 40
    second = review("")
    github_queue.replay(str(tmp_path))
    assert (first, second, [issue["title"] for issue in issues]) == (0, 0, [])


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_direct_moved_gaps_write_refused_for_another_reason_than_a_secondary_rate_limit_keeps_the_queued_entry(
        monkeypatch, run_cli, tmp_path, already_open):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    title = "Replace the untested code #12 moved"
    found = [{"number": 40, "title": title, "url": "/issues/40", "body": "## Untested code\n"}] if already_open else []

    def refused(*args, **kwargs):
        raise github.NoAnswer("", "gh: Validation Failed (HTTP 422)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: json.dumps(found))
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github, "gh_issue_edit", refused)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    github_queue.queue_issue(str(tmp_path), title, "## queued\n", ["legacy"])
    queue = tmp_path / ".tdd" / "github-queue"
    before = queue.read_text()

    code, _, err = run_cli(verify_branch, ["12"], cwd=str(tmp_path))

    assert (code, queue.read_text() if queue.exists() else None) == (2, before), err
