"""send_parts: a comment posted to its issue and journaled."""
import importlib
import json
import pathlib

import pytest

URL = "https://x/1\n"


def test_a_comment_is_posted_to_its_issue_and_journaled_with_the_url_as_github_answered_it(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((number, body)) or URL)

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert posted == [("7", "the body\n")]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "red", URL)]


def test_the_url_of_a_step_done_comment_is_journaled_without_its_trailing_newline(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: URL)

    code = comment_post.send_parts(comment_post.Comment("7", "step-done", "the body\n"))

    assert code == 0
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "step-done", "https://x/1")]


def test_of_five_saved_entries_three_are_landed_and_the_comment_is_queued_behind_the_other_two(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    queue = comment_post.github_queue
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or URL)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(queue, "sleep", lambda seconds: None)
    for n in range(1, 6):
        queue.queue_comment(str(tmp_path), queue.QueuedComment("7", "red", "saved %d\n" % n))

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert [body.splitlines()[0] for body in posted] == ["saved 1", "saved 2", "saved 3"]
    left = [json.loads(line)["body"].splitlines()[0] for line in queue.entries_of(str(tmp_path))]
    assert left == ["saved 4", "saved 5", "the body"]


@pytest.mark.parametrize("kind", ["done", "bailed", "stopped"])
def test_a_comment_that_ends_a_run_is_posted_after_all_five_saved_entries_are_landed(kind, monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    queue = comment_post.github_queue
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or URL)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(queue, "sleep", lambda seconds: None)
    for n in range(1, 6):
        queue.queue_comment(str(tmp_path), queue.QueuedComment("7", "red", "saved %d\n" % n))

    code = comment_post.send_parts(comment_post.Comment("7", kind, "the body\n"))

    assert code == 0
    assert [body.splitlines()[0] for body in posted] == ["saved 1", "saved 2", "saved 3", "saved 4", "saved 5", "the body"]
    assert not queue.entries_of(str(tmp_path))


def test_the_held_texts_are_posted_in_the_comment_after_its_own_text_and_the_held_file_is_left(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((number, body)) or URL)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "first held\n"), ("refactor", "second held\n")])

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert posted == [("7", "the body\n\nfirst held\n\nsecond held\n")]
    assert not held.exists()


def test_the_held_file_is_left_by_a_send_with_no_answer_and_removed_by_one_github_accepts(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(comment_post.github_queue, "down", lambda top: False)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "held\n")])
    before = held.read_text()

    def no_answer(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", no_answer)
    with pytest.raises(github.NoAnswer):
        comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))
    assert held.read_text() == before

    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: URL)
    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert not held.exists()


def test_a_comment_sent_to_a_target_is_posted_there_alone_and_the_held_file_is_left_for_the_issue(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((number, body)) or URL)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "held\n")])
    before = held.read_text()

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"), target="9")

    assert code == 0
    assert posted == [("9", "the body\n")]
    assert held.exists() and held.read_text() == before


def test_texts_too_long_together_are_sent_as_parts_cut_between_texts_the_held_first_and_the_own_last(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    event = importlib.import_module("event")
    queue = comment_post.github_queue
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    first, second, own = "green\n" * 5000, "tidy\n" * 6000, "own\n" * 10000
    held_comments.keep_held(str(held), [("green", first), ("refactor", second)])
    posted, held_at_each_post = [], []

    def post(number, body):
        posted.append(body)
        held_at_each_post.append(held.exists())
        return URL

    monkeypatch.setattr(github, "gh_issue_comment", post)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(queue, "sleep", lambda seconds: None)
    for n in range(1, 6):
        queue.queue_comment(str(tmp_path), queue.QueuedComment("7", "red", "saved %d\n" % n))
    append_at = event.append_at
    monkeypatch.setattr(event, "append_at", lambda place, name, fields:
                        append_at(place, name, fields) or (2 if "kind=green" in fields else 0))

    code = comment_post.send_parts(comment_post.Comment("7", "red", own))

    assert [body.splitlines()[0] for body in posted] == ["saved 1", "saved 2", "saved 3"]
    left = [json.loads(line)["body"] for line in queue.entries_of(str(tmp_path))]
    assert [body.splitlines()[0] for body in left] == ["saved 4", "saved 5", "green"]
    assert left[2].startswith(first + "\n" + second) and "own" not in left[2]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events if e["event"].startswith("comment")] == [
        ("comment-queued", "green")]
    assert held_at_each_post == [True] * 3 and not held.exists()
    assert code == 2


def test_a_held_text_too_long_alone_is_sent_as_consecutive_pieces_within_the_limit_that_join_to_it(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or URL)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    text = "".join("line %05d\n" % n for n in range(10000))
    own = "own\n" * 10000
    held_comments.keep_held(str(held), [("green", text)])

    code = comment_post.send_parts(comment_post.Comment("7", "red", own))

    assert code == 0
    assert max(len(body) for body in posted) <= 65536
    assert "".join(posted[:-1]) == text
    assert posted[-1] == own


def test_a_part_with_no_answer_after_an_accepted_one_leaves_held_only_the_texts_no_accepted_part_carried(
        monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(comment_post.github_queue, "down", lambda top: False)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    sections = [(kind, f"{kind} {'z' * 40_000}\n") for kind in ("green", "red", "refactor")]
    held_comments.keep_held(str(held), sections)
    posted = []

    def post(number, body):
        posted.append(body)
        if len(posted) > 1:
            raise github.NoAnswer("")
        return URL

    monkeypatch.setattr(github, "gh_issue_comment", post)

    with pytest.raises(github.NoAnswer):
        comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert posted[0] == sections[0][1]
    assert held_comments.held_sections(str(held)) == sections[1:]


def test_a_part_after_one_queued_behind_saved_entries_is_queued_too_and_lands_no_further_entry(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    queue = comment_post.github_queue
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "green\n" * 6000)])
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or URL)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(queue, "sleep", lambda seconds: None)
    for n in range(1, 6):
        queue.queue_comment(str(tmp_path), queue.QueuedComment("7", "red", "saved %d\n" % n))

    code = comment_post.send_parts(comment_post.Comment("7", "red", "own\n" * 10000))

    assert code == 0
    assert [body.splitlines()[0] for body in posted] == ["saved 1", "saved 2", "saved 3"]
    left = [json.loads(line)["body"].splitlines()[0] for line in queue.entries_of(str(tmp_path))]
    assert left == ["saved 4", "saved 5", "green", "own"]


def test_the_code_of_an_earlier_part_whose_comment_event_is_not_written_is_returned_over_the_last_parts_0(
        monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    event = importlib.import_module("event")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "green\n" * 6000)])
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: URL)
    monkeypatch.setattr(event, "append_at", lambda place, name, fields: 2 if "kind=green" in fields else 0)

    code = comment_post.send_parts(comment_post.Comment("7", "red", "own\n" * 10000))

    assert code == 2


def test_no_later_part_is_sent_once_the_first_of_three_parts_has_failed(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    event = importlib.import_module("event")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    first = "green\n" * 8000
    held_comments.keep_held(str(held), [("green", first), ("refactor", "tidy\n" * 10000)])
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or URL)
    monkeypatch.setattr(event, "append_at", lambda place, name, fields: 2 if "kind=green" in fields else 0)

    comment_post.send_parts(comment_post.Comment("7", "red", "own\n" * 10000))

    assert posted == [first]


def test_the_code_of_the_last_part_whose_comment_event_is_not_written_is_returned(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    event = importlib.import_module("event")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: URL)
    monkeypatch.setattr(event, "append_at", lambda place, name, fields: 2)

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 2


def test_each_earlier_part_of_a_split_comment_is_posted_to_the_comments_own_issue(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "green\n" * 8000), ("refactor", "tidy\n" * 10000)])
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(number) or URL)

    comment_post.send_parts(comment_post.Comment("7", "red", "own\n" * 10000))

    assert posted == ["7", "7", "7"]
