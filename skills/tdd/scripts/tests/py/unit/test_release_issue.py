"""In-process cases for release-issue.sh: a parked, bailed or preflight-refused issue goes back to the queue in one call."""
import importlib
import json
import subprocess

import pytest

from gh_login import answer_user


@pytest.fixture
def release(monkeypatch, tmp_path):
    """release_issue with every gh call faked, run in <tmp_path> holding a `.tdd/` as a clone's; returns (module, calls,
    labels) — set labels[:] per case."""
    (tmp_path / ".tdd").mkdir()
    release_issue = importlib.import_module("veri.release_issue")
    github = release_issue.github
    calls, labels = [], []
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: calls.append(("view", number, field)) or ("" if field == "comments" else "\n".join(labels)))
    monkeypatch.setattr(github, "issue_comments", lambda number: calls.append(("view", number, "comments")) or [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: calls.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: calls.append(("label", number, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: calls.append(("unlabel", number, label)))
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "delete", lambda issue, cwd: None, raising=False)
    return release_issue, calls, labels


def writes(calls):
    return [call for call in calls if call[0] != "view"]


def test_a_parked_issue_gets_the_opt_in_back_and_loses_its_claim_and_the_parked_label_last(release, run_cli):
    release_issue, calls, labels = release
    labels[:] = ["bug", "priority", "taken:main", "parked"]

    code, out, err = run_cli(release_issue, ["3284"])

    assert (code, err) == (0, "")
    assert writes(calls) == [
        ("ensure", "ready-for-agent"),
        ("label", "3284", "ready-for-agent"),
        ("unlabel", "3284", "taken:main"),
        ("unlabel", "3284", "parked"),
        ("unlabel", "3284", "bailed"),
    ]


def test_a_released_run_has_origins_refs_veri_runs_n_deleted_and_a_delete_that_fails_is_one_stderr_line_not_an_exit_code(
        run_cli, monkeypatch, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.release_issue")
    github = module.github
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "taken:main\nparked")
    for name in ("gh_label_ensure", "gh_issue_add_label", "gh_issue_remove_label"):
        monkeypatch.setattr(github, name, lambda *args: None)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/3284": (1, "", "fatal: unable to access origin\n"),
        "git push origin --delete refs/heads/veri-runs/3284": (0, "", ""),
    })

    code, out, err = run_cli(module, ["3284"])

    assert (code, "git push origin --delete refs/veri/runs/3284" in fake.calls, len(err.splitlines()),
            "refs/veri/runs/3284" in err) == (0, True, 1, True)


def test_a_cloud_sessions_refused_records_delete_is_recorded_owed_on_the_issue_not_lost(
        run_cli, monkeypatch, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    module = importlib.import_module("veri.release_issue")
    github = module.github
    writes_made = []
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "taken:main\nparked")
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda *args: None)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/3284": (1, "", "remote: Write access not permitted through this proxy\n"),
        "git push origin --delete refs/heads/veri-runs/3284": (0, "", ""),
    })

    code, out, err = run_cli(module, ["3284"])

    assert code == 0
    assert ("comment", "3284", "veri-owed: delete refs/veri/runs/3284") in writes_made
    assert ("ensure", "veri-owed") in writes_made
    assert ("label", "3284", "veri-owed") in writes_made
    assert (len(err.splitlines()), "refs/veri/runs/3284" in err, "owed" in err, "not deleted" in err) == (1, True, True, False)


def test_outside_a_cloud_session_a_refused_records_delete_posts_no_owed_comment_and_adds_no_owed_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    module = importlib.import_module("veri.release_issue")
    github = module.github
    writes_made = []
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "taken:main\nparked")
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda *args: None)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body)))
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/3284": (1, "", "remote: Write access not permitted through this proxy\n"),
        "git push origin --delete refs/heads/veri-runs/3284": (0, "", ""),
    })

    code, out, err = run_cli(module, ["3284"])

    owed = [w for w in writes_made if w[0] == "comment" or "veri-owed" in w]
    assert (code, owed, len(err.splitlines()), err.startswith("release-issue.sh: refs/veri/runs/3284 not deleted on origin: ")) == (
        0, [], 1, True)


@pytest.mark.parametrize("push_answer", [(0, "", ""), (1, "", "error: unable to delete 'refs/veri/runs/3284': remote ref does not exist\n")],
                         ids=["deleted", "absent"])
def test_in_a_cloud_session_a_records_delete_that_succeeds_or_finds_the_ref_absent_records_nothing_owed(
        run_cli, monkeypatch, fake_processes, tmp_path, push_answer):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    module = importlib.import_module("veri.release_issue")
    github = module.github
    writes_made = []
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "taken:main\nparked")
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda *args: None)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body)))
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/3284": push_answer,
        "git push origin --delete refs/heads/veri-runs/3284": (0, "", ""),
    })

    code, out, err = run_cli(module, ["3284"])

    owed = [w for w in writes_made if w[0] == "comment" or "veri-owed" in w]
    assert (code, owed, err) == (0, [], "")


def test_a_bailed_issue_is_released_the_same_way(release, run_cli):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main", "bailed"]

    code, out, err = run_cli(release_issue, ["3369"])

    assert code == 0
    assert ("label", "3369", "ready-for-agent") in calls
    assert ("unlabel", "3369", "taken:main") in calls
    assert writes(calls)[-2:] == [("unlabel", "3369", "parked"), ("unlabel", "3369", "bailed")]


def test_an_issue_neither_parked_nor_bailed_is_nothing_to_do_and_nothing_is_written(release, run_cli):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]

    code, out, err = run_cli(release_issue, ["3323"])

    assert code == 3
    assert writes(calls) == []
    assert "neither parked, bailed nor preflight-refused" in err


def test_a_preflight_refused_issue_is_released_to_the_queue_3627(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", REFUSAL, login="veri-operator")])

    code, out, err = run_cli(release_issue, ["3621"])

    assert (code, err) == (0, "")
    assert ("label", "3621", "ready-for-agent") in calls
    assert ("unlabel", "3621", "taken:main") in calls


def test_another_lanes_claim_is_refused_and_nothing_is_written(release, run_cli):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:mu", "parked"]

    code, out, err = run_cli(release_issue, ["7"])

    assert code == 2
    assert writes(calls) == []
    assert "taken:mu" in err


def test_the_lane_comes_from_veri_label(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    labels[:] = ["taken:mu", "parked"]

    code, out, err = run_cli(release_issue, ["7"])

    assert code == 0
    assert ("label", "7", "ready-for-agent:mu") in calls
    assert ("unlabel", "7", "taken:mu") in calls


def test_no_answer_before_the_marker_comes_off_exits_2_and_leaves_the_marker(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["taken:main", "parked"]

    def refuse(number, label):
        if label.startswith("taken:"):
            raise release_issue.github.NoAnswer("")
        calls.append(("unlabel", number, label))

    monkeypatch.setattr(release_issue.github, "gh_issue_remove_label", refuse)

    code, out, err = run_cli(release_issue, ["7"])

    assert code == 2
    assert "no answer from gh" in err
    assert ("unlabel", "7", "parked") not in calls


def test_no_answer_reading_the_labels_exits_2_and_writes_nothing(release, run_cli, monkeypatch):
    release_issue, calls, labels = release

    def refuse(number, field):
        raise release_issue.github.NoAnswer("")

    monkeypatch.setattr(release_issue.github, "gh_issue_view", refuse)

    code, out, err = run_cli(release_issue, ["7"])

    assert code == 2
    assert writes(calls) == []


@pytest.mark.parametrize("argv", [[], ["7", "8"], ["x7"], ["0"], ["-1"]])
def test_bad_arguments_exit_2_and_call_nothing(release, run_cli, argv):
    release_issue, calls, labels = release

    code, out, err = run_cli(release_issue, argv)

    assert code == 2
    assert calls == []
    assert "usage: release-issue.sh [--session <id>] <issue-number>" in err


def test_a_refusal_comment_alone_does_not_make_an_issue_preflight_refused_3627(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    refusal = [authored("OWNER", REFUSAL, login="veri-operator")]
    state = {"comments": refusal}

    def comments_of(number):
        if state["comments"] is None:
            raise release_issue.github.NoAnswer("")
        return state["comments"]

    monkeypatch.setattr(release_issue.github, "issue_comments", comments_of)

    outcomes = {}
    for name, label_set, comments in [
        ("refused", ["bug", "taken:main"], refusal),
        ("already opted in", ["bug", "taken:main", "ready-for-agent"], refusal),
        ("unclaimed", ["bug"], refusal),
        ("comments unreadable", ["bug", "taken:main"], None),
    ]:
        labels[:] = label_set
        state["comments"] = comments
        calls.clear()
        code, out, err = run_cli(release_issue, ["3621"])
        outcomes[name] = (code, writes(calls) != [])

    assert outcomes == {
        "refused": (0, True),
        "already opted in": (3, False),
        "unclaimed": (3, False),
        "comments unreadable": (2, False),
    }


def test_a_preflight_release_cut_short_by_a_silent_gh_is_finished_by_running_it_again_3627(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    silent = {"claim": True}
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", REFUSAL, login="veri-operator")])
    monkeypatch.setattr(release_issue.github, "gh_issue_add_label", lambda number, label: labels.append(label))

    def remove(number, label):
        if label == "taken:main" and silent["claim"]:
            raise release_issue.github.NoAnswer("")
        if label in labels:
            labels.remove(label)

    monkeypatch.setattr(release_issue.github, "gh_issue_remove_label", remove)

    first, _, _ = run_cli(release_issue, ["3621"])
    silent["claim"] = False
    code, out, err = run_cli(release_issue, ["3621"])

    assert first == 2
    assert (code, err) == (0, "")
    assert sorted(labels) == ["bug", "ready-for-agent"]


def test_a_preflight_refused_issue_claimed_by_another_lane_exits_2_and_nothing_is_written_3627(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:mu"]
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", REFUSAL, login="veri-operator")])

    code, out, err = run_cli(release_issue, ["3621"])

    assert code == 2
    assert writes(calls) == []
    assert "taken:mu" in err


def test_a_claimed_unopted_issue_with_only_other_comments_still_exits_3_and_nothing_is_written_3627(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", "### Plan\nstep 1 done", login="veri-operator")])

    code, out, err = run_cli(release_issue, ["3621"])

    assert code == 3
    assert writes(calls) == []


def test_a_preflight_refused_claim_is_released_through_the_real_rest_adapter_3687(run_cli, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()  # a clone's, where the release marker goes
    release_issue = importlib.import_module("veri.release_issue")
    github = release_issue.github
    issue = "repos/{owner}/{repo}/issues/3241"
    comments = issue + "/comments"
    calls = []

    def fake_gh(*args, stderr=None):
        calls.append(args)
        out = "[]"
        if args == ("api", issue):
            out = json.dumps({"body": "## Problem\n\nthe body", "labels": [{"name": "taken:mu"}]})
        elif args[:2] == ("api", comments + "?per_page=100&page=1"):
            out = json.dumps([{"author_association": "OWNER", "user": {"login": "veri-operator"},
                               "body": "### ⛔ Preflight refused — requirements clash"}])
        return subprocess.CompletedProcess(args, 0, out, "")

    monkeypatch.setattr(github, "run_gh", fake_gh)
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "delete", lambda issue, cwd: None)
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")

    code, out, err = run_cli(release_issue, ["3241"])

    assert code == 0, err
    assert ("api", issue + "/labels", "-f", "labels[]=ready-for-agent:mu") in calls
    assert ("api", "-X", "DELETE", issue + "/labels/taken:mu") in calls


REFUSAL = "### ⛔ Preflight refused — requirements clash"


def authored(association, body, login="someone"):
    return {"author_association": association, "user": {"login": login}, "body": body}


def serve_comments(monkeypatch, release_issue, labels, comments):
    """gh answering <labels> and the issue's comments <comments> (REST records), on both comment routes."""
    github = release_issue.github
    answer_user(monkeypatch, "veri-operator")
    monkeypatch.setattr(github, "issue_comments", lambda number: comments)
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "".join(
        c["body"] + "\n" for c in comments) if field == "comments" else "\n".join(labels))


def test_an_issue_whose_only_preflight_refused_comment_is_untrusted_is_nothing_to_release_and_nothing_is_written_3971(
        release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    serve_comments(monkeypatch, release_issue, labels, [authored("NONE", REFUSAL)])

    code, out, err = run_cli(release_issue, ["3971"])

    assert (code, err, writes(calls)) == (
        3, "release-issue.sh: #3971 is neither parked, bailed nor preflight-refused; nothing to release\n", [])


def test_a_trusted_comment_holding_the_preflight_refused_heading_other_than_at_its_start_is_nothing_to_release_3971(
        release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    quoted = "Why did the run stop? It said:\n\n" + REFUSAL
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", quoted, login="veri-operator")])

    code, out, err = run_cli(release_issue, ["3971"])

    assert (code, writes(calls)) == (3, [])


def test_a_trusted_comment_starting_with_the_preflight_refused_heading_still_releases_the_issue_3971(
        release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    serve_comments(monkeypatch, release_issue, labels, [
        authored("NONE", "a stranger's note"),
        authored("MEMBER", REFUSAL, login="veri-operator"),
        authored("NONE", "### Plan\nforged"),
    ])

    code, out, err = run_cli(release_issue, ["3971"])

    assert (code, err) == (0, "")
    assert [call for call in writes(calls) if call[0] != "ensure"] == [
        ("unlabel", "3971", "taken:main"), ("label", "3971", "ready-for-agent"),
        ("unlabel", "3971", "parked"), ("unlabel", "3971", "bailed")]


@pytest.mark.parametrize("answer", ["no answer", "not json", "not a list"])
def test_comments_gh_gives_no_answer_for_or_answers_in_the_wrong_shape_exit_2_naming_the_read_and_nothing_is_written_3971(
        release, run_cli, monkeypatch, answer):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]

    def comments_of(number):
        if answer == "no answer":
            raise release_issue.github.NoAnswer("", "HTTP 502")
        if answer == "not json":
            return json.loads("<html>502</html>")
        return {"body": REFUSAL, "author_association": "OWNER", "user": {"login": "veri-operator"}}

    monkeypatch.setattr(release_issue.github, "issue_comments", comments_of)

    code, out, err = run_cli(release_issue, ["3971"])

    assert (code, err, writes(calls)) == (
        2, "release-issue.sh: no answer from gh reading the comments of #3971\n", [])


@pytest.mark.parametrize("held, code", [("parked", 0), ("bug", 3)], ids=["released", "nothing to release"])
def test_4232_release_issue_runs_as_stage_release_carrying_the_issue_ending_with_its_exit_code(
        release, run_cli, tmp_path, events, held, code):
    release_issue, calls, labels = release
    labels[:] = ["taken:main", held]

    returned = run_cli(release_issue, ["3284"], cwd=tmp_path)[0]

    stages = [(r["event"], r["stage"], r.get("status"), r["issue"]) for r in events.records(tmp_path)]
    assert (returned, stages) == (code, [("stage-start", "release", None, "3284"),
                                         ("stage-end", "release", str(code), "3284")])


def test_4866_release_issue_run_from_a_main_working_tree_writes_its_release_stage_to_the_journal_only(
        release, run_cli, tmp_path):
    release_issue, calls, labels = release
    labels[:] = ["taken:main", "parked"]
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    returned, _, err = run_cli(release_issue, ["3284"], cwd=tmp_path)

    journal = tmp_path / "runs" / "acme-widgets" / "3284.jsonl"
    stages = [(r["event"], r["stage"]) for r in map(json.loads, journal.read_text().splitlines())]
    assert (returned, (tmp_path / ".tdd" / "events.jsonl").exists(), stages, "cannot write" in err) == (
        0, False, [("stage-start", "release"), ("stage-end", "release")], False), err


def test_a_successful_release_turns_the_runs_unwired_pending_record_into_its_accepted_one_and_a_refused_one_does_not_4121(
        release, run_cli, tmp_path):
    release_issue, calls, labels = release
    (tmp_path / ".git").mkdir()
    run = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    run.mkdir(parents=True)
    pending, accepted = run / "issue-7-unwired-pending", run / "issue-7-unwired-accepted"
    pending.write_text("pkg/helper.go\n")
    accepted.write_text("pkg/a.go\n")
    labels[:] = ["taken:main"]
    refused = run_cli(release_issue, ["7"], cwd=tmp_path)[0]
    kept = (pending.exists(), accepted.read_text())
    labels[:] = ["taken:main", "bailed"]
    released = run_cli(release_issue, ["7"], cwd=tmp_path)[0]
    assert (refused, kept, released, pending.exists(), accepted.read_text()) == (
        3, (True, "pkg/a.go\n"), 0, False, "pkg/a.go\npkg/helper.go\n")


def test_a_release_gh_does_not_answer_on_a_marker_removal_exits_2_and_accepts_no_unwired_file_4121(
        release, run_cli, tmp_path, monkeypatch):
    release_issue, calls, labels = release
    github = release_issue.github

    def unlabel(number, label):
        if label == "bailed":
            raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_remove_label", unlabel)
    (tmp_path / ".git").mkdir()
    run = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    run.mkdir(parents=True)
    pending, accepted = run / "issue-7-unwired-pending", run / "issue-7-unwired-accepted"
    pending.write_text("pkg/helper.go\n")
    accepted.write_text("pkg/a.go\n")
    labels[:] = ["taken:main", "bailed"]
    code = run_cli(release_issue, ["7"], cwd=tmp_path)[0]
    assert (code, pending.read_text(), accepted.read_text()) == (2, "pkg/helper.go\n", "pkg/a.go\n")


def test_a_release_run_from_inside_the_runs_own_worktree_accepts_its_pending_unwired_files_4121(
        release, run_cli, tmp_path):
    release_issue, calls, labels = release
    gitdir = tmp_path / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    worktree = tmp_path / ".tdd" / "wt" / "7"
    (worktree / ".tdd").mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: %s\n" % gitdir)
    pending, accepted = worktree / ".tdd" / "issue-7-unwired-pending", worktree / ".tdd" / "issue-7-unwired-accepted"
    pending.write_text("pkg/helper.go\n")
    labels[:] = ["taken:main", "bailed"]
    code = run_cli(release_issue, ["7"], cwd=worktree)[0]
    assert (code, pending.exists(), accepted.read_text() if accepted.exists() else None) == (0, False, "pkg/helper.go\n")


def test_a_released_run_has_origins_veri_runs_n_branch_deleted_along_with_its_records_ref(
        run_cli, monkeypatch, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.release_issue")
    github = module.github
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "taken:main\nparked")
    for name in ("gh_label_ensure", "gh_issue_add_label", "gh_issue_remove_label"):
        monkeypatch.setattr(github, name, lambda *args: None)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/3284": (0, "", ""),
        "git push origin --delete refs/heads/veri-runs/3284": (0, "", ""),
    })

    code, out, err = run_cli(module, ["3284"])

    assert (code, "git push origin --delete refs/heads/veri-runs/3284" in fake.calls) == (0, True)


def test_a_cloud_sessions_refused_branch_delete_is_recorded_owed_on_the_issue_and_the_release_still_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    module = importlib.import_module("veri.release_issue")
    github = module.github
    writes_made = []
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "taken:main\nparked")
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda *args: None)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/3284": (0, "", ""),
        "git push origin --delete refs/heads/veri-runs/3284": (1, "", "remote: Write access not permitted through this proxy\n"),
    })

    code, out, err = run_cli(module, ["3284"])

    assert code == 0
    assert ("comment", "3284", "veri-owed: delete refs/heads/veri-runs/3284") in writes_made
    assert ("label", "3284", "veri-owed") in writes_made


def test_outside_a_cloud_session_a_refused_branch_delete_is_one_stderr_line_naming_it_and_records_nothing_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    module = importlib.import_module("veri.release_issue")
    github = module.github
    writes_made = []
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "" if field == "comments" else "taken:main\nparked")
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda *args: None)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body)))
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/3284": (0, "", ""),
        "git push origin --delete refs/heads/veri-runs/3284": (1, "", "remote: Write access not permitted through this proxy\n"),
    })

    code, out, err = run_cli(module, ["3284"])

    owed = [w for w in writes_made if w[0] == "comment" or "veri-owed" in w]
    assert (code, owed, len(err.splitlines()), "veri-runs/3284" in err) == (0, [], 1, True)


def test_session_flag_releases_a_claimed_issue_whose_pointer_comment_names_that_session(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    pointer = "### 📍 Run state\n\nbranch: tdd/7-x\nsession: sess-abc\n"
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", pointer, login="veri-operator")])

    code, out, err = run_cli(release_issue, ["--session", "sess-abc", "7"])

    assert code == 0
    assert ("label", "7", "ready-for-agent") in writes(calls)
    assert ("unlabel", "7", "taken:main") in writes(calls)


def test_session_flag_naming_another_session_than_the_pointer_comments_exits_1_and_writes_nothing(release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    pointer = "### 📍 Run state\n\nbranch: tdd/7-x\nsession: sess-abc\n"
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", pointer, login="veri-operator")])

    code, out, err = run_cli(release_issue, ["--session", "sess-other", "7"])

    assert (code, writes(calls)) == (1, [])


@pytest.mark.parametrize("held, given, released", [
    ("cse_01AbC", ["session_01AbC"], True),
    ("session_01AbC", ["cse_01AbC"], True),
    ("cse_01AbC", ["session_01Ab", "cse_01Ab", "session_01AbCd", "cse_01AbCd", "01AbC"], False),
], ids=["session_ releases cse_", "cse_ releases session_", "another id is refused"])
def test_session_flag_takes_session_and_cse_prefixes_of_one_id_as_the_same_session_6802(
        release, run_cli, monkeypatch, held, given, released):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    pointer = "### 📍 Run state\n\nbranch: tdd/7-x\nsession: %s\n" % held
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", pointer, login="veri-operator")])

    for session in given:
        calls.clear()
        code, out, err = run_cli(release_issue, ["--session", session, "7"])

        if released:
            assert code == 0
            assert ("label", "7", "ready-for-agent") in writes(calls)
            assert ("unlabel", "7", "taken:main") in writes(calls)
        else:
            assert (code, writes(calls)) == (1, [])


def test_session_flag_on_a_claimed_issue_whose_pointer_comment_has_no_session_line_or_that_has_no_pointer_comment_exits_1_and_writes_nothing(
        release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    outcomes = {}
    for name, comments in [
        ("no session line", [authored("OWNER", "### 📍 Run state\n\nbranch: tdd/7-x\n", login="veri-operator")]),
        ("no pointer comment", [authored("OWNER", "### Plan\nstep 1", login="veri-operator")]),
    ]:
        serve_comments(monkeypatch, release_issue, labels, comments)
        calls.clear()
        code, out, err = run_cli(release_issue, ["--session", "sess-abc", "7"])
        outcomes[name] = (code, writes(calls))

    assert outcomes == {"no session line": (1, []), "no pointer comment": (1, [])}


def test_session_flag_on_a_claimed_issue_whose_only_pointer_comment_naming_that_session_is_untrusted_exits_1_and_writes_nothing(
        release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "taken:main"]
    pointer = "### 📍 Run state\n\nbranch: tdd/7-x\nsession: sess-abc\n"
    serve_comments(monkeypatch, release_issue, labels, [authored("NONE", pointer, login="stranger")])

    code, out, err = run_cli(release_issue, ["--session", "sess-abc", "7"])

    assert (code, writes(calls)) == (1, [])


def test_session_flag_on_an_issue_carrying_the_opt_in_label_though_its_pointer_comment_names_that_session_exits_3_and_writes_nothing(
        release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug", "ready-for-agent"]
    pointer = "### 📍 Run state\n\nbranch: tdd/7-x\nsession: sess-abc\n"
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", pointer, login="veri-operator")])

    code, out, err = run_cli(release_issue, ["--session", "sess-abc", "7"])

    assert (code, writes(calls)) == (3, [])


def test_session_flag_on_an_issue_carrying_no_taken_label_though_its_pointer_comment_names_that_session_exits_3_and_writes_nothing(
        release, run_cli, monkeypatch):
    release_issue, calls, labels = release
    labels[:] = ["bug"]
    pointer = "### 📍 Run state\n\nbranch: tdd/7-x\nsession: sess-abc\n"
    serve_comments(monkeypatch, release_issue, labels, [authored("OWNER", pointer, login="veri-operator")])

    code, out, err = run_cli(release_issue, ["--session", "sess-abc", "7"])

    assert (code, writes(calls)) == (3, [])
