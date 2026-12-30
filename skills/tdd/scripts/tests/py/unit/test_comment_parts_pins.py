"""Characterization pins of the posting of a comment, driven through comment.py's main."""
import importlib
import json
import types

import pytest

URL = "https://x/1"
OWN = "### ✅ Step done\n\nsecond step bravo\n"
PLAN_OWN = "### 🗺️ verify-plan — PASS\n\n"
STEP = ["7", "step-done"]
FILLER = "z" * 40_000
RATE_LIMITED = "API rate limit exceeded"
BAD_GATEWAY = "gh: HTTP 502: Bad Gateway"


@pytest.fixture
def run(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    posted, state = [], types.SimpleNamespace(answers=[], down=False, replay_reads=None)

    def post(number, body):
        posted.append((str(number), body))
        answer = state.answers.pop(0) if state.answers else URL
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def comments(number):
        if state.replay_reads is not None:
            raise github.NoAnswer("", state.replay_reads)
        return []

    monkeypatch.setattr(github, "gh_issue_comment", post)
    monkeypatch.setattr(github, "issue_comments", comments)
    monkeypatch.setattr(queue, "incident", lambda: state.down)
    monkeypatch.setattr(queue, "sleep", lambda seconds: None)

    def call(argv=STEP, cwd=tmp_path):
        return run_cli(comment, argv, cwd=cwd)

    call.posted, call.state, call.top = posted, state, tmp_path
    call.refusal = lambda said="": github.NoAnswer("", said)
    return call


def section(kind, filler=""):
    return {"kind": kind, "body": f"held {kind} {filler}\n"}


def hold(top, *sections):
    (top / ".tdd" / "held-comments.jsonl").write_text("".join(json.dumps(s) + "\n" for s in sections))


def held(top):
    path = top / ".tdd" / "held-comments.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else None


def lines(top, name):
    path = top / ".tdd" / name
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def events(top):
    return [(e["event"], e["kind"], e.get("url", e.get("key"))) for e in lines(top, "events.jsonl")]


def queued(top):
    return lines(top, "github-queue")


def save(top, *keys):
    (top / ".tdd" / "github-queue").write_text("".join(json.dumps(
        {"type": "comment", "issue": "7", "kind": "red", "body": f"saved {key}", "key": key}) + "\n" for key in keys))


def heads(posted):
    return [" ".join(body.split()[:2]) for _, body in posted]


def queued_output(entries):
    return "".join("queued %s\n" % e["key"] for e in entries)


def three_parts(top):
    sections = [section(kind, FILLER) for kind in ("green", "red", "refactor")]
    hold(top, *sections)
    return sections


def test_a_split_comment_posts_every_part_to_the_issue_in_order_and_journals_each(run):
    sections = three_parts(run.top)

    code, out, err = run()

    assert (code, out, err) == (0, "", "")
    assert run.posted == [("7", sections[0]["body"]), ("7", sections[1]["body"]),
                          ("7", OWN + "\n" + sections[2]["body"])]
    assert events(run.top) == [("comment", "green", URL), ("comment", "red", URL), ("comment", "step-done", URL)]
    assert held(run.top) is None


@pytest.mark.parametrize("fails_at, left", [(0, 0), (1, 1), (2, 2)], ids=["first", "second", "last"])
def test_a_part_getting_no_answer_ends_the_comment_with_exit_2_keeping_what_no_part_carried(run, fails_at, left):
    sections = three_parts(run.top)
    run.state.answers = [URL] * fails_at + [run.refusal()]

    code, out, err = run()

    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1
    assert len(run.posted) == fails_at + 1
    assert [kind for _, kind, _ in events(run.top)] == ["green", "red"][:fails_at]
    assert held(run.top) == sections[left:]
    assert queued(run.top) == []


@pytest.mark.parametrize("failed", [1, 3])
def test_an_earlier_part_whose_event_write_fails_stops_the_later_parts_and_its_code_is_the_exit_code(
        monkeypatch, run, failed):
    sections = three_parts(run.top)
    written = []
    monkeypatch.setattr(importlib.import_module("event"), "append_at",
                        lambda place, name, fields: written.append((name, fields)) or failed)

    code, out, err = run()

    assert (code, out) == (failed, "")
    assert heads(run.posted) == ["held green"]
    assert written == [("comment", ["kind=green", f"url={URL}"])]
    assert held(run.top) == sections[1:]


@pytest.mark.parametrize("failed", [1, 3])
def test_the_last_part_s_event_write_code_is_the_exit_code(monkeypatch, run, failed):
    three_parts(run.top)
    codes = [0, 0, failed]
    monkeypatch.setattr(importlib.import_module("event"), "append_at", lambda place, name, fields: codes.pop(0))

    code, _, _ = run()

    assert code == failed
    assert len(run.posted) == 3
    assert held(run.top) is None


def test_an_earlier_part_queued_with_a_failing_event_write_stops_the_later_parts_and_still_holds_the_queue(
        monkeypatch, run):
    sections = three_parts(run.top)
    run.state.answers = [run.refusal(RATE_LIMITED)]
    monkeypatch.setattr(importlib.import_module("event"), "append_at", lambda place, name, fields: 3)

    code, out, _ = run()

    assert code == 3
    assert [e["kind"] for e in queued(run.top)] == ["green"]
    assert out == queued_output(queued(run.top))
    assert held(run.top) == sections[1:]
    assert (run.top / ".tdd" / "github-queue-hold").exists()


def test_a_rate_limit_on_the_first_part_queues_it_and_every_later_part_without_another_post(run):
    three_parts(run.top)
    run.state.answers = [run.refusal(RATE_LIMITED)]

    code, out, _ = run()

    entries = queued(run.top)
    assert (code, len(run.posted)) == (0, 1)
    assert [(e["issue"], e["kind"]) for e in entries] == [("7", "green"), ("7", "red"), ("7", "step-done")]
    assert out == queued_output(entries)
    assert events(run.top) == [("comment-queued", e["kind"], e["key"]) for e in entries]
    assert held(run.top) is None
    assert (run.top / ".tdd" / "github-queue-hold").exists()


def test_a_part_queued_while_down_is_replayed_ahead_of_the_next_part_once_github_answers(run):
    three_parts(run.top)
    run.state.down = True
    run.state.answers = [run.refusal(BAD_GATEWAY)]

    code, out, err = run()

    assert code == 0
    assert heads(run.posted) == ["held green", "held green", "held red", "### ✅"]
    assert [kind for _, kind, _ in events(run.top)] == ["green", "red", "step-done"]
    assert [event for event, _, _ in events(run.top)] == ["comment-queued", "comment", "comment"]
    assert out.startswith("queued ") and out.count("\n") == 1
    assert err.startswith("replayed ")
    assert queued(run.top) == []
    assert not (run.top / ".tdd" / "github-queue-hold").exists()


def test_parts_behind_more_saved_comments_than_the_limit_are_all_queued_after_one_replay_of_three(run):
    three_parts(run.top)
    save(run.top, "a1", "b2", "c3", "d4", "e5")

    code, out, err = run()

    entries = queued(run.top)
    assert code == 0
    assert heads(run.posted) == ["saved a1", "saved b2", "saved c3"]
    assert [e["key"] for e in entries[:2]] == ["d4", "e5"]
    assert [e["kind"] for e in entries[2:]] == ["green", "red", "step-done"]
    assert out == queued_output(entries[2:])
    assert err == "replayed a1\nreplayed b2\nreplayed c3\n"


@pytest.mark.parametrize("saved, argv, landed", [
    (3, STEP, 3), (4, STEP, 3), (5, ["7", "verify-plan"], 3),
], ids=["step-done-all-three", "step-done-leaves-one", "verify-plan-leaves-two"])
def test_a_comment_that_does_not_end_the_run_lands_at_most_three_saved_comments(run, saved, argv, landed):
    save(run.top, *[f"k{n}" for n in range(saved)])

    code, _, _ = run(argv)

    assert code == 0
    assert heads(run.posted)[:landed] == [f"saved k{n}" for n in range(landed)]
    assert len(run.posted) == landed + (saved <= 3)
    assert len(queued(run.top)) == (0 if saved <= 3 else saved - 3 + 1)


@pytest.mark.parametrize("argv, event", [
    (["done"], {"event": "done", "pr": "p9"}),
    (["bailed", "--note-file", "note.txt"], {"event": "bail", "phase": "red", "classification": "process"}),
    (["stopped"], {"event": "stop", "mode": "graceful", "at": "develop-red"}),
], ids=["done", "bailed", "stopped"])
def test_a_comment_that_ends_the_run_lands_every_saved_comment(monkeypatch, run, argv, event):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(comment.metrics_module, "rendered", lambda issue: (0, "### 📊 Metrics\n", ""))
    (run.top / ".tdd" / "events.jsonl").write_text(json.dumps(event) + "\n")
    (run.top / "note.txt").write_text("note\n")
    save(run.top, "a1", "b2", "c3", "d4", "e5")

    code, out, _ = run(["7", *argv])

    assert (code, out) == (0, "")
    assert len(run.posted) == 6
    assert queued(run.top) == []


@pytest.mark.parametrize("reads, down", [(RATE_LIMITED, False), (BAD_GATEWAY, True)], ids=["rate-limit", "down"])
def test_a_replay_refused_by_a_rate_limit_or_while_down_queues_every_part_behind_it(run, reads, down):
    three_parts(run.top)
    save(run.top, "a1")
    run.state.replay_reads, run.state.down = reads, down

    code, out, err = run()

    entries = queued(run.top)
    assert (code, run.posted) == (0, [])
    assert [e["kind"] for e in entries] == ["red", "green", "red", "step-done"]
    assert out == queued_output(entries[1:])
    assert "a1" in err
    assert held(run.top) is None


@pytest.mark.parametrize("queue_text", [None, "not json\n"], ids=["refused-while-up", "unreadable-entry"])
def test_a_replay_that_cannot_be_queued_behind_exits_2_sending_no_part(run, queue_text):
    sections = three_parts(run.top)
    save(run.top, "a1")
    run.state.replay_reads = BAD_GATEWAY
    if queue_text:
        (run.top / ".tdd" / "github-queue").write_text(queue_text)
        run.state.down = True
    before = (run.top / ".tdd" / "github-queue").read_text()

    code, out, _ = run()

    assert (code, out, run.posted) == (2, "", [])
    assert (run.top / ".tdd" / "github-queue").read_text() == before
    assert events(run.top) == []
    assert held(run.top) == sections


@pytest.mark.parametrize("argv, kind, url", [
    (STEP, "step-done", URL), (["7", "verify-plan"], "verify-plan", URL + "\n"),
], ids=["step-done-stripped", "other-kind-kept"])
def test_the_journaled_url_loses_its_trailing_newline_only_for_step_done(run, argv, kind, url):
    run.state.answers = [URL + "\n"]

    code, _, _ = run(argv)

    assert code == 0
    assert events(run.top) == [("comment", kind, url)]


def test_a_non_step_done_comment_carries_the_held_texts_after_its_own(run):
    hold(run.top, section("green"))

    code, _, _ = run(["7", "verify-plan"])

    assert code == 0
    assert run.posted == [("7", PLAN_OWN + "\nheld green \n")]
    assert held(run.top) is None


def test_a_refused_comment_outside_an_outage_leaves_the_held_file(run):
    hold(run.top, section("green"))
    run.state.answers = [run.refusal(BAD_GATEWAY)]

    code, out, _ = run()

    assert (code, out) == (2, "")
    assert held(run.top) == [section("green")]
    assert queued(run.top) == []


@pytest.mark.parametrize("refused", [False, True], ids=["posted", "queued"])
def test_bailed_pr_sends_to_the_pull_request_alone_leaving_the_held_file(monkeypatch, run, refused):
    github = importlib.import_module("github")
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: types.SimpleNamespace(
        returncode=0, stdout=json.dumps([{"number": 12}]), stderr=""))
    (run.top / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-b\n")
    (run.top / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "red", "classification": "process"}) + "\n")
    (run.top / "note.txt").write_text("note\n")
    hold(run.top, section("green"))
    if refused:
        run.state.answers = [run.refusal(RATE_LIMITED)]

    code, _, _ = run(["7", "bailed", "--pr", "--note-file", "note.txt"])

    assert code == 0
    assert run.posted == [("12", "### ⛔ Bailed — red (process failure)\n\nnote\n")]
    assert [e["issue"] for e in queued(run.top)] == (["12"] if refused else [])
    assert held(run.top) == [section("green")]


@pytest.mark.parametrize("refused", [False, True], ids=["posted", "refused"])
def test_with_no_main_tree_a_comment_is_posted_or_exits_2_and_is_never_queued(run, refused):
    wt = run.top / ".tdd" / "wt" / "7"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: %s\n" % (run.top / "gone"))
    (wt / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    run.state.down = True
    if refused:
        run.state.answers = [run.refusal(RATE_LIMITED)]

    code, out, _ = run(cwd=wt)

    assert (code, out) == (2 if refused else 0, "")
    assert run.posted == [("7", OWN)]
    assert queued(run.top) == [] and queued(wt) == []
    assert [event for event, _, _ in events(wt)] == ([] if refused else ["comment"])
