"""veri/queued_merge.py's merged event in-process, every process boundary faked."""
import json

import pytest
from queued_merge_support import (
    PR,
    make_fake_processes,
    scenario,
)
from veri import queued_merge

from conftest import queued_merge_read


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def test_2749_queued_merge_that_cuts_a_tag_emits_merged_with_pr_tag_and_message_before_the_worktree_is_removed(
        fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/2749-prd-014-2"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"
    seen = {}

    def spied(answer):
        def wrapped(line, **kwargs):
            if "worktree remove" in line:
                seen["before_remove"] = events.read_text() if events.exists() else ""
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(spied)

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"])

    rows = [json.loads(r) for r in seen.get("before_remove", "").splitlines()]
    merged = [(r["issue"], r["pr"], r["tag"], r["message"]) for r in rows if r.get("event") == "merged"]
    assert (code, merged) == (0, [("2749", PR, "v0.11", "the capability")])


def test_5211_queued_merge_cleanup_writes_merged_through_one_record_merged_call_with_the_issue_and_the_pr(
        fake_processes, run_cli, tmp_path, monkeypatch):
    BRANCH = "tdd/5211-only-queued-merge-cleanup"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    seen = []

    def spy(*args, **kwargs):
        seen.append((args, kwargs))

    monkeypatch.setattr(queued_merge_read("event"), "record_merged", spy, raising=False)

    def renamed(answer):
        return fake_processes(lambda line, **kwargs: answer(line.replace(BRANCH, "feature"), **kwargs))

    scenario(renamed)

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"])

    called = [(str(a[1]), a[2]) for a, _ in seen if len(a) >= 3]
    assert (code, len(seen), called) == (0, 1, [("5211", PR)])


def test_2749_queued_merge_given_a_dash_for_the_message_emits_merged_with_the_pr_and_an_empty_tag_and_message(
        fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/2749-prd-014-2"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"
    seen = {}

    def spied(answer):
        def wrapped(line, **kwargs):
            if "worktree remove" in line:
                seen["before_remove"] = events.read_text() if events.exists() else ""
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(spied)

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "-"])

    rows = [json.loads(r) for r in seen.get("before_remove", "").splitlines()]
    merged = [(r["issue"], r["pr"], r["tag"], r["message"]) for r in rows if r.get("event") == "merged"]
    assert (code, merged) == (0, [("2749", PR, "", "")])


def test_6040_queued_merge_that_can_cut_no_tag_still_emits_one_merged_with_the_pr_and_an_empty_tag_and_message_before_the_worktree_is_removed(
        fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/6040-no-tag"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"
    seen = {}

    def spied(answer):
        def wrapped(line, **kwargs):
            if "worktree remove" in line:
                seen["before_remove"] = events.read_text() if events.exists() else ""
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(spied, tags="")

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"])

    rows = [json.loads(r) for r in seen.get("before_remove", "").splitlines()]
    merged = [(r["issue"], r["pr"], r["tag"], r["message"]) for r in rows if r.get("event") == "merged"]
    assert (code, merged) == (2, [("6040", PR, "", "")])


def test_6040_queued_merge_whose_pr_never_reads_merged_over_the_settle_window_writes_no_merged_event(
        fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/6040-not-landed"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"

    def renamed(answer):
        return fake_processes(lambda line, **kwargs: answer(line.replace(BRANCH, "feature"), **kwargs))

    scenario(renamed, merged=json.dumps({"state": "open", "merged": False}))

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"],
                         env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    rows = [json.loads(r) for r in events.read_text().splitlines()] if events.exists() else []
    assert (code, [r for r in rows if r.get("event") == "merged"]) == (1, [])


def test_6040_queued_merge_in_a_cloud_session_whose_tag_push_is_refused_emits_one_merged_with_the_pr_the_owed_tag_and_its_message(
        fake_processes, run_cli, tmp_path, monkeypatch):
    BRANCH = "tdd/6040-tag-refused"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"
    seen = {}
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    def refusing(answer):
        def wrapped(line, **kwargs):
            if line.endswith("push origin v0.11"):
                return 1, "", "remote: Write access not permitted through this proxy\n"
            if "worktree remove" in line:
                seen["before_remove"] = events.read_text() if events.exists() else ""
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(refusing)

    run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"])

    rows = [json.loads(r) for r in seen.get("before_remove", "").splitlines()]
    merged = [(r["issue"], r["pr"], r["tag"], r["message"]) for r in rows if r.get("event") == "merged"]
    assert merged == [("6040", PR, "v0.11", "the capability")]


def test_6040_queued_merge_outside_a_cloud_session_whose_tag_push_is_refused_emits_one_merged_with_the_pr_the_cut_tag_and_its_message(
        fake_processes, run_cli, tmp_path, monkeypatch):
    BRANCH = "tdd/6040-tag-refused-local"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"
    seen = {}
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)

    def refusing(answer):
        def wrapped(line, **kwargs):
            if line.endswith("push origin v0.11"):
                return 1, "", "! [remote rejected] v0.11 -> v0.11 (protected tag)\n"
            if "worktree remove" in line:
                seen["before_remove"] = events.read_text() if events.exists() else ""
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(refusing)

    run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"])

    rows = [json.loads(r) for r in seen.get("before_remove", "").splitlines()]
    merged = [(r["issue"], r["pr"], r["tag"], r["message"]) for r in rows if r.get("event") == "merged"]
    assert merged == [("6040", PR, "v0.11", "the capability")]


def test_6040_queued_merge_in_a_cloud_session_whose_tag_push_is_refused_on_a_run_branch_still_reports_cleanup_failed_tag(
        fake_processes, run_cli, tmp_path, monkeypatch):
    BRANCH = "tdd/6040-tag-refused-report"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    def refusing(answer):
        def wrapped(line, **kwargs):
            if line.endswith("push origin v0.11"):
                return 1, "", "remote: Write access not permitted through this proxy\n"
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    scenario(refusing)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"])

    assert (code, "merged, but cleanup failed: tag" in err) == (2, True), err
