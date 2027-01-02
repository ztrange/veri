"""In-process cases for veri/comment.py: held texts carried by the next posted comment (#6257)."""
import importlib
import json

import pytest
from comment_support import _offline_step_done, _queue_one, _queued


@pytest.mark.parametrize("argv, own", [
    (["step-done"], "### ✅ Step done\n\nsecond step bravo\n"),
    (["verify-red"], "### 🔎 verify-red — REJECT\n\nthe reject reason zulu\n"),
    (["bailed", "--note-file", "note.txt"], "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n"),
], ids=["step-done", "verify-red-reject", "bailed"])
def test_6257_a_posted_comment_begins_with_its_own_text_followed_by_every_held_body_in_held_order(
        monkeypatch, run_cli, tmp_path, argv, own):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    (tmp_path / ".tdd" / "verdict-red.exit").write_text("1\n")
    (tmp_path / ".tdd" / "verify-red.reason").write_text("the reject reason zulu\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    (tmp_path / "note.txt").write_text("the bail question zulu\n")
    held = ["### 🟢 Green\n\nheld first yankee\n", "### 🔴 Red\n\nheld second alpha\n"]
    (tmp_path / ".tdd" / "held-comments.jsonl").write_text(
        "".join(json.dumps({"kind": kind, "body": body}) + "\n" for kind, body in zip(("green", "red"), held, strict=True)))

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    assert code == 0, err
    assert len(posted) == 1
    assert posted[0].startswith(own)
    after_own = posted[0][len(own):]
    assert [after_own.count(body) for body in held] == [1, 1]
    assert after_own.index(held[0]) < after_own.index(held[1])


def test_6257_held_bodies_github_accepted_leave_the_held_file_and_the_next_comment_carries_none_of_them(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text(json.dumps({"kind": "green", "body": "### 🟢 Green\n\nheld first yankee\n"}) + "\n")

    first_code, _, first_err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)
    left = held_file.read_text() if held_file.exists() else ""
    second_code, _, second_err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (first_code, second_code) == (0, 0), first_err + second_err
    assert "held first yankee" in posted[0]
    assert left == ""
    assert "held first yankee" not in posted[1]


def test_6257_a_comment_neither_accepted_nor_queued_exits_2_leaving_the_held_file_as_it_was(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")

    def no_answer(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", no_answer)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held = json.dumps({"kind": "green", "body": "### 🟢 Green\n\nheld first yankee\n"}) + "\n"
    held_file.write_text(held)

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert _queued(tmp_path) is None
    assert held_file.read_text() == held


@pytest.mark.parametrize("refused_call", ["gh_issue_comment", "issue_comments"], ids=["own-post", "replay-ahead"])
def test_6257_a_queued_comment_takes_the_held_bodies_with_it_and_empties_the_held_file(
        monkeypatch, run_cli, tmp_path, refused_call):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path)

    def rate_limited(*_):
        raise github.NoAnswer("", "API rate limit exceeded")

    monkeypatch.setattr(github, refused_call, rate_limited)
    if refused_call == "issue_comments":
        _queue_one(tmp_path, "a1")
    held = ["### 🟢 Green\n\nheld first yankee\n", "### 🔴 Red\n\nheld second alpha\n"]
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text(
        "".join(json.dumps({"kind": kind, "body": body}) + "\n" for kind, body in zip(("green", "red"), held, strict=True)))

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    body = _queued(tmp_path)[-1]["body"]
    assert body.startswith("### ✅ Step done\n\nsecond step bravo\n")
    assert 0 <= body.find(held[0]) < body.find(held[1])
    assert (held_file.read_text() if held_file.exists() else "") == ""


def test_6257_bailed_pr_posts_its_own_text_alone_and_leaves_the_held_file_for_the_issue(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: types.SimpleNamespace(
        returncode=0, stdout=json.dumps([{"number": 12}]), stderr=""))
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question zulu\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held = json.dumps({"kind": "green", "body": "### 🟢 Green\n\nheld first yankee\n"}) + "\n"
    held_file.write_text(held)

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    assert posted == [("12", "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n")]
    assert (held_file.read_text() if held_file.exists() else "") == held


def test_6257_a_comment_too_long_for_github_is_cut_between_sections_and_its_own_text_is_posted_last(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    filler = "z" * 32_680
    (tmp_path / "note.txt").write_text(f"own {filler}\n")
    headings = {"green": "### 🟢 Green", "red": "### 🔴 Red", "refactor": "### 🛠️ Refactor"}
    held = {kind: f"{heading}\n\n{kind} {filler}\n" for kind, heading in headings.items()}
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text("".join(json.dumps({"kind": kind, "body": body}) + "\n" for kind, body in held.items()))

    code, out, err = run_cli(comment, ["7", "step-done", "--note-file", "note.txt"], cwd=tmp_path)

    assert code == 0, err
    assert [body.strip("\n").split("\n")[0] for body in posted] == [*headings.values(), "### ✅ Step done"]
    own = f"### ✅ Step done\n\nsecond step bravo\n\nown {filler}\n"
    assert [body.strip("\n") for body in posted] == [section.strip("\n") for section in (*held.values(), own)]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment", kind) for kind in (*headings, "step-done")]


def test_6257_a_later_comment_getting_no_answer_leaves_held_only_the_texts_no_accepted_comment_carried(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []

    def accepts_only_the_first(number, body):
        if posted:
            raise github.NoAnswer("")
        posted.append(body)
        return "https://github.com/o/r/issues/7#issuecomment-1"

    monkeypatch.setattr(github, "gh_issue_comment", accepts_only_the_first)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    filler = "z" * 40_000
    held = [{"kind": kind, "body": f"held {kind} {filler}\n"} for kind in ("green", "red", "refactor")]
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text("".join(json.dumps(section) + "\n" for section in held))

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert [body.split()[:2] for body in posted] == [["held", "green"]]
    assert [json.loads(line) for line in held_file.read_text().splitlines()] == held[1:]


def test_6257_one_held_text_too_long_for_github_goes_out_in_consecutive_pieces_each_within_the_limit(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    held = "### 🟢 Green\n\n" + "".join(f"suite output line {n:05d}\n" for n in range(5_500))
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text(json.dumps({"kind": "green", "body": held}) + "\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    assert max(len(body) for body in posted) <= 65_536
    own = "### ✅ Step done\n\nsecond step bravo\n"
    assert posted[-1].startswith(own)
    assert "".join([*posted[:-1], posted[-1].removeprefix(own).removeprefix("\n")]) == held
    assert not held_file.exists() or held_file.read_text() == ""


@pytest.mark.parametrize("kind, report, rendered", [
    ("red", "TEST_PATH: t.py\nTARGET_TEST: test_spin\nFAIL_OUTPUT: boom\nPREDICTED_FAILURE: bang\n",
     "### 🔴 Red\n\nTest: t.py :: test_spin\n\nFailing output: boom\n\nPREDICTED_FAILURE: bang\n\n"
     "prediction matched\n"),
    ("green", "IMPL_PATH: spin.py\nSUITE: GREEN\n", "### 🟢 Green\n\nImplementation: spin.py\n\nSuite: GREEN\n"),
    ("refactor", "RESULT: nothing left to tidy\n", "### 🛠️ Refactor\n\nno refactor warranted\n"),
], ids=["red", "green", "refactor"])
def test_6257_a_red_green_or_refactor_text_is_held_and_journaled_instead_of_posted(
        monkeypatch, run_cli, tmp_path, kind, report, rendered):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / f"develop-{kind}.out").write_text(report)
    (tmp_path / "note.txt").write_text("see /home/elsewhere/run-conductor.sh\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    earlier = {"kind": "verify-red", "body": "held before\n"}
    held_file.write_text(json.dumps(earlier) + "\n")

    code, out, err = run_cli(comment, ["7", kind, "--note-file", "note.txt"], cwd=tmp_path)

    assert code == 0, err
    assert posted == []
    assert [json.loads(line) for line in held_file.read_text().splitlines()] == [
        earlier, {"kind": kind, "body": f"{rendered}\nsee <path>/run-conductor.sh\n"}]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment-held", kind)]


@pytest.mark.parametrize("argv, verdict, rendered", [
    (["verify-red"], "0", "### 🔎 verify-red — PASS\n\nfine\n"),
    (["verify-red"], "skipped", "### 🔎 verify-red — SKIPPED (switched off)\n\n"),
    (["verify-green"], "0", "### 🔎 verify-green — PASS\n\nfine\n"),
    (["verify-green"], "skipped", "### 🔎 verify-green — SKIPPED (switched off)\n\n"),
    (["verify-refactor"], "0", "### 🔎 verify-refactor — PASS\n\nfine\n"),
    (["verify-refactor"], "skipped", "### 🔎 verify-refactor — SKIPPED (switched off)\n\n"),
    (["verify-refactor", "--skipped"], "0", "### 🔎 verify-refactor — SKIPPED (nothing landed)"),
], ids=["red-pass", "red-skipped", "green-pass", "green-skipped", "refactor-pass", "refactor-skipped",
        "refactor-nothing-landed"])
def test_6257_a_pass_or_skipped_verify_text_is_held_and_journaled_instead_of_posted(
        monkeypatch, run_cli, tmp_path, argv, verdict, rendered):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    phase = argv[0].removeprefix("verify-")
    (tmp_path / ".tdd" / f"verdict-{phase}.exit").write_text(verdict + "\n")
    (tmp_path / ".tdd" / f"verify-{phase}.reason").write_text("fine\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    earlier = {"kind": "red", "body": "held before\n"}
    held_file.write_text(json.dumps(earlier) + "\n")

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    assert code == 0, err
    assert posted == []
    assert [json.loads(line) for line in held_file.read_text().splitlines()] == [
        earlier, {"kind": argv[0], "body": rendered}]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment-held", argv[0])]
