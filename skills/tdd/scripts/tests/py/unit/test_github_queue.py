"""github-queue.sh replay (#4803): the queued issue writes posted in file order once GitHub answers again."""
import contextlib
import fcntl
import importlib
import json
import subprocess
import threading

import pytest
from veri import github_issues

BODY = "## Acceptance criteria\n\n- [ ] first criterion alpha\n- [ ] second criterion bravo\n"


def lock_is_free(root):
    """Whether `.tdd/github-queue.lock` can be taken right now by another open file."""
    with open(root / ".tdd" / "github-queue.lock", "a") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        fcntl.flock(handle, fcntl.LOCK_UN)
        return True


class Hub:
    """A fake GitHub: comments per issue, issue bodies, and the calls that get no answer once a first comment landed."""

    def __init__(self, monkeypatch, tmp_path):
        self.github = importlib.import_module("github")
        self.tick = importlib.import_module("tick_issue_criterion")
        self.queue = importlib.import_module("veri.github_queue")
        self.root = tmp_path
        self.comments, self.posted, self.edited, self.dead = {}, [], [], set()
        self.bodies = {"7": BODY}
        self.during = None
        (tmp_path / ".git").mkdir()
        (tmp_path / ".tdd").mkdir()
        for module, name in ((self.github, "gh_issue_comment"), (self.github, "issue_comments"),
                             (self.github, "gh_issue_view"), (self.tick, "gh_issue_view"),
                             (self.tick, "gh_issue_edit")):
            monkeypatch.setattr(module, name, getattr(self, name))
        monkeypatch.setattr(importlib.import_module("veri.author_trust"),
                            "trusted_comment", lambda c: c.get("trusted", True))
        monkeypatch.setattr(self.queue, "incident", lambda: False)
        monkeypatch.setattr(self.queue, "sleep", lambda seconds: None, raising=False)

    def gate(self, what):
        if self.during:
            self.during()
        if what in self.dead and self.posted:
            raise self.github.NoAnswer("")

    def gh_issue_comment(self, number, body):
        self.gate("post")
        self.posted.append((str(number), body))
        return "https://x/%d" % len(self.posted)

    def issue_comments(self, number):
        self.gate("comments")
        return self.comments.get(str(number), [])

    def gh_issue_view(self, number, field):
        self.gate("view")
        return self.bodies[str(number)]

    def gh_issue_edit(self, number, body_file):
        self.gate("edit")
        with open(body_file) as f:
            self.bodies[str(number)] = f.read()
        self.edited.append(str(number))

    def enqueue(self, *entries):
        with open(self.root / ".tdd" / "github-queue", "a") as f:
            for e in entries:
                f.write(json.dumps(e) + "\n")

    def left(self):
        path = self.root / ".tdd" / "github-queue"
        return [json.loads(line)["key"] for line in path.read_text().splitlines()] if path.exists() else None


def comment(key, issue="7", text="hello"):
    return {"type": "comment", "issue": issue, "kind": "step-done",
            "body": "%s\n\n<!-- veri-queued %s -->" % (text, key), "key": key}


def tick(key, k, issue="7"):
    return {"type": "tick", "issue": issue, "criterion": k, "key": key}


@pytest.fixture
def hub(monkeypatch, tmp_path):
    return Hub(monkeypatch, tmp_path)


def test_4803_replay_posts_the_queued_comments_in_file_order_removes_them_and_exits_0(hub, run_cli):
    hub.enqueue(comment("a1", text="first"), comment("b2", issue="8", text="second"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [(n, b.split("\n")[0]) for n, b in hub.posted] == [("7", "first"), ("8", "second")]
    assert hub.posted[0][1].endswith("<!-- veri-queued a1 -->")
    assert hub.left() is None


def test_4803_replay_posts_a_queued_body_through_github_published_so_no_local_path_leaves_the_machine(hub, run_cli):
    hub.enqueue(comment("a1", text="see /home/someone/run/.tdd/issue-7.md"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert "/home/someone" not in hub.posted[0][1]
    assert "<path>" in hub.posted[0][1]


def test_4803_replay_skips_a_comment_whose_key_a_trusted_comment_already_carries(hub, run_cli):
    hub.comments["7"] = [{"body": "landed\n\n<!-- veri-queued a1 -->", "trusted": True}]
    hub.enqueue(comment("a1"), comment("b2"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [b.endswith("b2 -->") for _, b in hub.posted] == [True]
    assert hub.left() is None


def test_6342_replay_of_a_comment_entry_holding_a_head_reads_and_posts_to_that_branchs_pull_request(
        hub, run_cli, monkeypatch):
    reads = []

    def read(number):
        reads.append(str(number))
        return hub.issue_comments(number)

    def gh_api(path, stderr=None):
        assert "/pulls?" in path and "head={owner}:tdd/7-a-run" in path, path
        return subprocess.CompletedProcess([path], 0, json.dumps([{"number": 99}]), "")

    monkeypatch.setattr(hub.github, "issue_comments", read)
    monkeypatch.setattr(hub.github, "gh_api", gh_api)
    hub.comments["99"] = [{"body": "landed\n\n<!-- veri-queued a1 -->", "trusted": True}]
    hub.enqueue({**comment("a1"), "head": "tdd/7-a-run"}, {**comment("b2"), "head": "tdd/7-a-run"})

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [(n, b.split()[-2]) for n, b in hub.posted] == [("99", "b2")]
    assert set(reads) == {"99"}
    assert hub.left() is None


def test_6342_replay_drops_a_comment_entry_whose_head_no_pull_request_has_naming_it_and_lands_the_next(
        hub, run_cli, monkeypatch):
    monkeypatch.setattr(hub.github, "gh_api",
                        lambda path, stderr=None: subprocess.CompletedProcess([path], 0, "[]", ""))
    hub.enqueue({**comment("a1"), "head": "tdd/7-gone"}, comment("b2", issue="8"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [(n, b.split()[-2]) for n, b in hub.posted] == [("8", "b2")]
    assert len(err.splitlines()) == 1 and "a1" in err and "tdd/7-gone" in err, err
    assert hub.left() is None


def test_6342_replay_of_two_entries_with_one_key_posts_the_comment_once_as_the_first_now_carries_it(
        hub, run_cli, monkeypatch):
    def post(number, body):
        hub.comments.setdefault(str(number), []).append({"body": body, "trusted": True})
        return hub.gh_issue_comment(number, body)

    monkeypatch.setattr(hub.github, "gh_issue_comment", post)
    hub.enqueue(comment("a1"), comment("a1"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [(n, b.endswith("<!-- veri-queued a1 -->")) for n, b in hub.posted] == [("7", True)]
    assert hub.left() is None


def test_6342_replay_reads_an_issues_comments_once_and_still_skips_a_key_a_trusted_comment_carries(
        hub, run_cli, monkeypatch):
    reads = []

    def read(number):
        reads.append(str(number))
        return hub.issue_comments(number)

    monkeypatch.setattr(hub.github, "issue_comments", read)
    hub.comments["7"] = [{"body": "landed\n\n<!-- veri-queued b2 -->", "trusted": True}]
    hub.enqueue(comment("a1"), comment("b2"), comment("c3"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [b.split()[-2] for _, b in hub.posted] == ["a1", "c3"]
    assert hub.left() is None
    assert reads == ["7"]


def test_6342_replay_of_three_comments_sleeps_a_random_2_to_6_seconds_only_between_the_entries(
        hub, run_cli, monkeypatch):
    events, ranges, draws = [], [], iter([3.5, 5.25])

    def uniform(low, high):
        ranges.append((low, high))
        return next(draws)

    def post(number, body):
        events.append(("post", body.split()[-2]))
        return hub.gh_issue_comment(number, body)

    monkeypatch.setattr(hub.github, "gh_issue_comment", post)
    monkeypatch.setattr(hub.queue, "uniform", uniform, raising=False)
    monkeypatch.setattr(hub.queue, "sleep", lambda seconds: events.append(("sleep", seconds)), raising=False)
    hub.enqueue(comment("a1"), comment("b2"), comment("c3"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert events == [("post", "a1"), ("sleep", 3.5), ("post", "b2"), ("sleep", 5.25), ("post", "c3")]
    assert ranges == [(2, 6), (2, 6)]


def test_6342_replay_sleeps_neither_before_nor_after_a_comment_it_skips_only_between_two_that_land(
        hub, run_cli, monkeypatch):
    events = []

    def post(number, body):
        events.append(body.split()[-2])
        return hub.gh_issue_comment(number, body)

    monkeypatch.setattr(hub.github, "gh_issue_comment", post)
    monkeypatch.setattr(hub.queue, "sleep", lambda seconds: events.append("sleep"), raising=False)
    hub.comments["7"] = [{"body": "landed\n\n<!-- veri-queued %s -->" % k, "trusted": True}
                         for k in ("s0", "s2", "s4")]
    hub.enqueue(comment("s0"), comment("a1"), comment("s2"), comment("c3"), comment("s4"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert events == ["a1", "sleep", "c3"]
    assert hub.left() is None


def test_6342_replay_lands_all_of_five_saved_comments_in_one_call(hub, run_cli):
    hub.enqueue(*(comment(k) for k in ("a1", "b2", "c3", "d4", "e5")))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [b.split()[-2] for _, b in hub.posted] == ["a1", "b2", "c3", "d4", "e5"]
    assert hub.left() is None


def test_6342_replay_lands_the_saved_entries_although_the_queue_hold_ends_in_the_future(hub, run_cli, monkeypatch):
    monkeypatch.setattr(hub.queue, "now", lambda: 1000000.0)
    (hub.root / ".tdd" / "github-queue-hold").write_text("1000300\n")
    hub.enqueue(comment("a1"), tick("t1", 2), comment("b2"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert [b.split()[-2] for _, b in hub.posted] == ["a1", "b2"]
    assert "- [x] second criterion bravo" in hub.bodies["7"]
    assert hub.left() is None


def test_4803_replay_posts_a_comment_whose_key_only_an_untrusted_comment_carries(hub, run_cli):
    hub.comments["7"] = [{"body": "forged <!-- veri-queued a1 -->", "trusted": False}]
    hub.enqueue(comment("a1"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert len(hub.posted) == 1


def test_4803_replay_ticks_a_queued_criterion_through_tick_issue_criterion(hub, run_cli):
    hub.enqueue(tick("t1", 2))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert "- [x] second criterion bravo" in hub.bodies["7"]
    assert "- [ ] first criterion alpha" in hub.bodies["7"]
    assert hub.left() is None


def test_4803_replay_counts_a_tick_whose_criterion_is_already_ticked_as_done(hub, run_cli):
    hub.bodies["7"] = BODY.replace("- [ ] second", "- [x] second")
    hub.enqueue(tick("t1", 2), comment("b2"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert hub.edited == []
    assert len(hub.posted) == 1
    assert hub.left() is None


def test_4803_replay_with_no_queue_exits_3(hub, run_cli):
    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert (code, hub.posted) == (3, [])


@pytest.mark.parametrize("dead", ["post", "comments", "view", "edit"])
def test_4803_replay_stops_at_the_first_entry_with_no_answer_naming_it_and_keeps_it_and_the_rest(hub, run_cli, dead):
    first = tick("t0", 1) if dead in ("view", "edit") else comment("c0", issue="8" if dead == "comments" else "7")
    hub.enqueue(comment("a1"), first, comment("b2"), tick("t3", 2))
    hub.dead = {dead}

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 2
    assert hub.left() == [first["key"], "b2", "t3"]
    assert first["key"] in err and err.count("\n") == 1
    assert len(hub.posted) == 1 and hub.posted[0][1].endswith("a1 -->")


def test_6342_a_saved_comment_refused_by_a_rate_limit_in_a_replay_holds_the_queue_for_2_to_10_minutes(
        hub, run_cli, monkeypatch):
    def rate_limited(number, body):
        raise hub.github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(hub.github, "gh_issue_comment", rate_limited)
    monkeypatch.setattr(hub.queue, "now", lambda: 1000000.75)
    monkeypatch.setattr(hub.queue, "uniform", lambda low, high: low + (high - low) / 4)
    hub.enqueue(comment("a1"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert (code, hub.left()) == (2, ["a1"]), err
    hold = hub.root / ".tdd" / "github-queue-hold"
    assert hold.exists()
    assert hold.read_text().strip() in ("1000240", "1000241")


def test_6342_a_saved_tick_whose_body_read_in_tick_issue_criterion_is_rate_limited_holds_the_queue(
        hub, run_cli, monkeypatch):
    def rate_limited(number, field):
        raise hub.github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(hub.tick, "gh_issue_view", rate_limited)
    monkeypatch.setattr(hub.queue, "now", lambda: 1000000.75)
    monkeypatch.setattr(hub.queue, "uniform", lambda low, high: low + (high - low) / 4)
    hub.enqueue(tick("t1", 2))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert (code, hub.left(), hub.edited) == (2, ["t1"], []), err
    hold = hub.root / ".tdd" / "github-queue-hold"
    assert hold.exists()
    assert hold.read_text().strip() in ("1000240", "1000241")
    assert run_cli(hub.tick, ["7", "second criterion bravo"], cwd=hub.root)[0] == 2


def test_6342_a_saved_tick_whose_body_edit_in_github_gh_issue_edit_is_rate_limited_holds_the_queue(
        hub, run_cli, monkeypatch):
    def rate_limited(*args, stderr=None):
        return subprocess.CompletedProcess(args, 1, "", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(hub.tick, "gh_issue_edit", hub.github.gh_issue_edit)
    monkeypatch.setattr(hub.github, "run_gh", rate_limited)
    monkeypatch.setattr(hub.queue, "now", lambda: 1000000.75)
    monkeypatch.setattr(hub.queue, "uniform", lambda low, high: low + (high - low) / 4)
    hub.enqueue(tick("t1", 2))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert (code, hub.left()) == (2, ["t1"]), err
    hold = hub.root / ".tdd" / "github-queue-hold"
    assert hold.exists()
    assert hold.read_text().strip() in ("1000240", "1000241")


def test_6342_a_head_lookup_refused_by_a_rate_limit_keeps_the_entry_and_the_later_ones_and_holds_the_queue(
        hub, run_cli, monkeypatch):
    def rate_limited(*args, stderr=None):
        said = "gh: You have exceeded a secondary rate limit (HTTP 403)"
        return subprocess.CompletedProcess(args, 1, json.dumps({"message": said}),
                                           said if stderr == subprocess.PIPE else None)

    monkeypatch.setattr(hub.github, "run_gh", rate_limited)
    monkeypatch.setattr(hub.queue, "now", lambda: 1000000.75)
    monkeypatch.setattr(hub.queue, "uniform", lambda low, high: low + (high - low) / 4)
    hub.enqueue({**comment("a1"), "head": "tdd/7-a-run"}, comment("b2", issue="8"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert (code, "no answer replaying a1" in err, hub.left(), hub.posted) == (2, True, ["a1", "b2"], []), err
    hold = hub.root / ".tdd" / "github-queue-hold"
    assert hold.exists()
    assert hold.read_text().strip() in ("1000240", "1000241")


def test_4803_replay_holds_the_queue_lock_while_it_posts(hub, run_cli):
    hub.enqueue(comment("a1"))
    seen = []
    hub.during = lambda: seen.append(lock_is_free(hub.root))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert seen and not any(seen)
    assert lock_is_free(hub.root)


def test_4803_an_append_waits_for_the_queue_lock_before_it_writes(hub):
    appender = threading.Thread(target=hub.queue.queue_tick, args=(str(hub.root), "7", 2))
    with open(hub.root / ".tdd" / "github-queue.lock", "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        appender.start()
        appender.join(0.2)
        waiting = appender.is_alive()
        written_while_held = hub.left()
        fcntl.flock(handle, fcntl.LOCK_UN)
    appender.join(10)

    assert waiting and not written_while_held
    assert not appender.is_alive()
    assert hub.left() is not None and len(hub.left()) == 1


def test_4803_replay_with_any_other_argument_exits_2_with_the_usage(hub, run_cli):
    code, out, err = run_cli(hub.queue, ["replay", "extra"], cwd=hub.root)

    assert code == 2 and "usage: github-queue.sh replay" in err


def test_4803_replay_of_an_unreadable_line_exits_2_keeping_the_queue(hub, run_cli):
    (hub.root / ".tdd" / "github-queue").write_text("not json\n")

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 2
    assert (hub.root / ".tdd" / "github-queue").read_text() == "not json\n"


@pytest.mark.parametrize("separator", [" ", " ", "\u0085"])
def test_4803_a_queued_body_holding_a_unicode_line_separator_replays_whole(hub, run_cli, separator):
    hub.queue.queue_comment(str(hub.root), hub.queue.QueuedComment("7", "step-done", "one%stwo" % separator))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert hub.posted[0][1].startswith("one%stwo" % separator)
    assert hub.left() is None


def test_4803_replay_names_a_tick_whose_criterion_left_the_body_on_stderr_and_drops_it(hub, run_cli):
    hub.enqueue(tick("t1", 5), comment("b2"))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert "t1" in err and "criterion 5" in err and "#7" in err
    assert hub.edited == [] and len(hub.posted) == 1
    assert hub.left() is None


@pytest.mark.parametrize("answer, counted", [((0, []), False), ((1, ["an incident"]), True)])
def test_4803_incident_counts_only_a_status_read_that_reports_one(monkeypatch, answer, counted):
    monkeypatch.setattr(importlib.import_module("github_status"), "default_read", lambda: answer)

    assert importlib.import_module("veri.github_queue").incident() is counted


def test_4803_replay_of_a_queue_of_blank_lines_only_removes_the_file_and_exits_0(hub, run_cli):
    (hub.root / ".tdd" / "github-queue").write_text("\n\n")

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert not (hub.root / ".tdd" / "github-queue").exists()
    assert hub.posted == []


def test_4803_a_queued_comment_is_redacted_on_disk_so_no_local_path_sits_in_the_queue(hub):
    hub.queue.queue_comment(str(hub.root), hub.queue.QueuedComment("7", "step-done", "see /home/someone/run/.tdd/issue-7.md"))

    on_disk = (hub.root / ".tdd" / "github-queue").read_text()
    assert "/home/someone" not in on_disk
    assert "<path>" in on_disk


def test_4803_incident_counts_a_status_read_that_gets_no_answer_as_no_incident(monkeypatch):
    status = importlib.import_module("github_status")

    def no_answer():
        raise status.NoAnswer("")

    monkeypatch.setattr(status, "default_read", no_answer)

    assert importlib.import_module("veri.github_queue").incident() is False


def test_4803_a_first_entry_of_an_unknown_type_blocks_the_queue_and_replay_exits_2_keeping_it(hub, run_cli):
    hub.enqueue({"type": "label", "issue": "7", "key": "u1"}, comment("b2"))

    assert hub.queue.blocked(str(hub.root)) is True
    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert (code, hub.posted, hub.left()) == (2, [], ["u1", "b2"])
    assert "unreadable entry" in err


def test_4803_replay_with_no_main_working_tree_exits_2_naming_it(hub, run_cli, monkeypatch):
    monkeypatch.setattr(hub.queue, "root", lambda start=None: None)

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert (code, hub.posted) == (2, [])
    assert "no main working tree" in err


def test_4803_a_rewrite_whose_write_fails_leaves_the_queue_as_it_was(hub, monkeypatch):
    hub.enqueue(comment("a1"), comment("b2"), comment("c3"))
    before = (hub.root / ".tdd" / "github-queue").read_text()
    real_open = open

    class Failing:
        def __init__(self, handle):
            self.handle = handle

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.handle.close()

        def write(self, text):
            raise OSError("disk full")

    def failing_open(path, mode="r", *args, **kw):
        handle = real_open(path, mode, *args, **kw)
        return Failing(handle) if mode == "w" else handle

    monkeypatch.setattr(hub.queue, "open", failing_open, raising=False)

    with pytest.raises(OSError):
        hub.queue.replay(str(hub.root))

    assert (hub.root / ".tdd" / "github-queue").read_text() == before


def test_6345_replay_files_a_queued_issue_no_open_issue_has_the_exact_title_of_with_its_labels_in_the_create_call(
        hub, run_cli, monkeypatch):
    title = "Refactor candidates left by #7"
    near = [{"number": 70, "title": title + "0", "url": "https://github.com/o/r/issues/70"}]
    created, labelled_later = [], []

    def create(title, body, *labels):
        created.append((title, body, sorted(labels)))
        return "https://github.com/o/r/issues/71\n"

    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(near))
    monkeypatch.setattr(hub.github, "gh_issue_create", create)
    monkeypatch.setattr(hub.github, "gh_issue_edit", hub.gh_issue_edit)
    monkeypatch.setattr(hub.github, "gh_issue_add_label", lambda *args: labelled_later.append(args))
    hub.enqueue({"type": "issue", "title": title, "body": "## skills\n- one row\n",
                 "labels": ["refactor", "refactor-owed"], "key": "i1"})

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert created == [(title, "## skills\n- one row\n", ["refactor", "refactor-owed"])]
    assert (labelled_later, hub.edited) == ([], [])
    assert hub.left() is None


def test_6345_replay_replaces_the_body_of_the_open_issue_with_the_queued_exact_title_and_files_no_second_one(
        hub, run_cli, monkeypatch):
    title = "Refactor candidates left by #7"
    found = [{"number": 70, "title": title + "0", "url": "https://github.com/o/r/issues/70"},
             {"number": 72, "title": title, "url": "https://github.com/o/r/issues/72"}]
    created = []

    def create(*args):
        created.append(args)
        return "https://github.com/o/r/issues/73\n"

    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(found))
    monkeypatch.setattr(hub.github, "gh_issue_create", create)
    monkeypatch.setattr(hub.github, "gh_issue_edit", hub.gh_issue_edit)
    monkeypatch.setattr(hub.github, "gh_issue_add_label", lambda *args: None)
    hub.enqueue({"type": "issue", "title": title, "body": "## skills\n- one row\n",
                 "labels": ["refactor", "refactor-owed"], "key": "i1"})

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 0, err
    assert created == []
    assert hub.edited == ["72"]
    assert hub.bodies["72"] == "## skills\n- one row\n"
    assert hub.left() is None


def offline_joined_log(tip, joined, own, landed):
    """A fake `git.out` answering close-landed's three log reads: <joined> the `(sha, short, subject, trailer, onto)`
    commit of `<tip>..` outside origin, <own> the authored records of `<onto>..<join>`, <landed> those of
    `<tip>..origin/<default>`."""
    def records(rows):
        return "".join("\x1e" + "\x1f".join(row) + "\n" for row in rows).rstrip("\n")

    def out(*args, cwd=None):
        revs = [a for a in args if not a.startswith("-")][1:]
        if "^refs/remotes/origin/main" in revs:
            return records([joined])
        if revs == ["%s..refs/remotes/origin/main" % tip]:
            return records(landed)
        if revs == ["%s..%s" % (joined[4], joined[0])]:
            return records(own)
        raise AssertionError("unexpected git %r" % (args,))
    return out


def test_close_landed_comments_on_the_issue_a_veri_joined_issue_trailer_names_without_reading_a_pull_request(
        hub, monkeypatch, run_cli):
    git = importlib.import_module("git")
    tip, join = "a" * 40, "b" * 40
    author = ("Dev", "dev@example.invalid")
    own = [(*author, "100", "feat: alpha", "c" * 40, "ccccccc", "feat: alpha"),
           (*author, "200", "feat: bravo\n\nVeri-Joined: issue#12 tdd/12-a-run", join, "bbbbbbb", "feat: bravo")]
    landed = [(*author, "50", "fix: unrelated", "f" * 40, "fffffff", "fix: unrelated"),
              (*author, "100", "feat: alpha", "d" * 40, "ddddddd", "feat: alpha"),
              (*author, "200", "feat: bravo\n\nVeri-Joined: issue#12 tdd/12-a-run", "e" * 40, "eeeeeee",
               "feat: bravo")]
    joined = (join, "bbbbbbb", "feat: bravo", "issue#12 tdd/12-a-run", tip)
    monkeypatch.setattr(git, "out", offline_joined_log(tip, joined, own, landed))
    monkeypatch.setattr(git, "network", lambda *a, **k: __import__("subprocess").CompletedProcess(a, 0, "", ""))
    monkeypatch.setattr(git, "default_branch", lambda *a, **k: "main")
    pulls = []

    def gh_api(path, stderr=None):
        pulls.append(path)
        return __import__("subprocess").CompletedProcess([path], 0, json.dumps({"merged": True}), "")
    monkeypatch.setattr(hub.github, "gh_api", gh_api)

    code, out, err = run_cli(hub.queue, ["close-landed", tip], cwd=hub.root)

    assert code == 0, err
    assert pulls == []
    assert [n for n, _ in hub.posted] == ["12"]
    assert hub.posted[0][1].startswith("### ✅ Landed\n\n- ddddddd feat: alpha\n- eeeeeee feat: bravo\n")


def test_close_landed_refuses_a_veri_joined_issue_trailer_naming_another_issue_than_its_branchs_and_queues_nothing(
        hub, monkeypatch, run_cli):
    git = importlib.import_module("git")
    tip, join = "a" * 40, "b" * 40
    author = ("Dev", "dev@example.invalid")
    message = "feat: bravo\n\nVeri-Joined: issue#99 tdd/12-a-run"
    own = [(*author, "200", message, join, "bbbbbbb", "feat: bravo")]
    landed = [(*author, "200", message, "e" * 40, "eeeeeee", "feat: bravo")]
    joined = (join, "bbbbbbb", "feat: bravo", "issue#99 tdd/12-a-run", tip)
    monkeypatch.setattr(git, "out", offline_joined_log(tip, joined, own, landed))
    monkeypatch.setattr(git, "network", lambda *a, **k: __import__("subprocess").CompletedProcess(a, 0, "", ""))
    monkeypatch.setattr(git, "default_branch", lambda *a, **k: "main")

    code, out, err = run_cli(hub.queue, ["close-landed", tip], cwd=hub.root)

    assert code == 2, (out, err)
    assert "bbbbbbb" in err
    assert hub.left() is None
    assert hub.posted == []


def test_6594_dropping_the_queued_issue_of_a_title_leaves_other_titles_comments_and_ticks_unchanged_and_in_order(hub):
    top, title = str(hub.root), "Replace the untested code #12 moved"
    hub.queue.queue_issue(top, title + "0", "a longer title's\n", ["ready-for-agent"])
    hub.queue.queue_comment(top, hub.queue.QueuedComment("12", "step-done", title))
    hub.queue.queue_issue(top, title, "the older body\n", ["ready-for-agent"])
    hub.queue.queue_tick(top, "12", 1)
    hub.queue.queue_issue(top, title + " again", "another longer title's\n", ["ready-for-agent"])
    queue = hub.root / ".tdd" / "github-queue"
    before = queue.read_text().splitlines()

    hub.queue.drop_issue(top, title)

    assert queue.read_text().splitlines() == before[:2] + before[3:]


def test_6594_dropping_the_queued_issue_of_a_title_rewrites_the_queue_only_while_holding_the_queue_lock(
        hub, monkeypatch):
    top, title = str(hub.root), "Replace the untested code #12 moved"
    hub.queue.queue_issue(top, title, "the older body\n", ["ready-for-agent"])
    hub.queue.queue_tick(top, "12", 1)
    real_rewrite, free_at_rewrite = hub.queue.rewrite, []

    def rewrite(top, lines):
        free_at_rewrite.append(lock_is_free(hub.root))
        real_rewrite(top, lines)

    monkeypatch.setattr(hub.queue, "rewrite", rewrite)

    hub.queue.drop_issue(top, title)

    assert free_at_rewrite == [False]
    assert len(hub.left()) == 1


def test_6594_dropping_a_queued_issue_does_nothing_when_the_queue_is_emptied_before_the_lock_is_taken(
        hub, monkeypatch):
    top, title = str(hub.root), "Replace the untested code #12 moved"
    hub.queue.queue_issue(top, title, "the older body\n", ["ready-for-agent"])
    real_locked = hub.queue.locked

    @contextlib.contextmanager
    def locked_after_another_writer_emptied_the_queue(top):
        with real_locked(top):
            (hub.root / ".tdd" / "github-queue").unlink()
            yield

    monkeypatch.setattr(hub.queue, "locked", locked_after_another_writer_emptied_the_queue)

    hub.queue.drop_issue(top, title)

    assert hub.left() is None


def test_6345_replay_keeps_a_refused_issue_entry_and_every_later_one_in_order_exits_2_naming_it_by_its_title(
        hub, run_cli, monkeypatch):
    title = "Refactor candidates left by #7"

    def refuse(*args):
        raise hub.github.NoAnswer("HTTP 403: You have exceeded a secondary rate limit")

    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(hub.github, "gh_issue_create", refuse)
    hub.enqueue({"type": "issue", "title": title, "body": "## skills\n- one row\n",
                 "labels": ["refactor", "refactor-owed"], "key": "i1"}, comment("b2"), tick("t3", 2))

    code, out, err = run_cli(hub.queue, ["replay"], cwd=hub.root)

    assert code == 2
    assert (hub.left(), hub.posted, hub.edited) == (["i1", "b2", "t3"], [], [])
    assert title in err and err.count("\n") == 1
    assert "#None" not in err
