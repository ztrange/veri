"""In-process cases for veri/comment.py: the `bailed` comment, on the issue and on the pull request."""
import importlib
import json
import os

import pytest
from comment_support import rendered_text


def test_bailed_posts_the_heading_from_the_last_bail_event_then_the_note_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-55"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "plan", "classification": "system"}) + "\n"
        + json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question zulu\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert posted == [("7", "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n")]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e.get("kind"), e.get("url")) for e in events[2:]] == [("comment", "bailed", url)]


@pytest.mark.parametrize("cause, reason", [
    ("no-seam", "parse_all() never reaches parse(): see /Users/someone/src/parse.py:12 and /home/someone/x.py"),
    ("uncovered", "no test went red mutating /private/var/folders/ab/cd/T/tmp1/src/route.py or /tmp/x/route.py"),
])
def test_bailed_publishes_a_leafs_reason_with_no_absolute_local_path_4106(monkeypatch, run_cli, tmp_path, cause, reason):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-56")
    monkeypatch.setenv("HOME", "/Users/someone-else")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "cause": cause, "phase": "develop-seam", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text(f"Bailed `{cause}`: {reason}\nand {os.path.expanduser('~')}/notes.md\n")

    code, _, _ = run_cli(comment, ["7", "bailed", "--note-file", str(note)], cwd=tmp_path)

    body = posted[0] if posted else ""
    assert (code, [p for p in ("/Users/", "/home/", "/private/", "/var/folders/", "/tmp/") if p in body]) == (0, [])
    assert f"Bailed `{cause}`" in body and "~/notes.md" in body


_LEAKY = "zulu leak: see /Users/someone/x.py and /tmp/y\n"


_LEDGER = "# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n"


_NOTED = {
    "red": {"develop-red.out": "TEST_PATH: t.py\nTARGET_TEST: test_a\nFAIL_OUTPUT: boom\nPREDICTED_FAILURE: boom\n"},
    "green": {"develop-green.out": "IMPL_PATH: a.py\nSUITE: GREEN 1 passed\n"},
    "refactor": {"develop-refactor.out": "RESULT: nothing left to tidy\n"},
    "resuming": {"issue-7.md": _LEDGER},
    "stopped": {"events.jsonl": json.dumps({"event": "stop", "mode": "graceful", "at": "step-1"}) + "\n"},
    "step-done": {"issue-7.md": _LEDGER},
}


@pytest.mark.parametrize("argv, files", [
    *[([kind, "--note-file"], files) for kind, files in _NOTED.items()],
    *[([f"verify-{phase}"], {f"verdict-{phase}.exit": "0\n", f"verify-{phase}.reason": _LEAKY})
      for phase in ("red", "green", "refactor")],
    (["verify-revised", "green"], {"verify-green.reason": _LEAKY}),
], ids=lambda value: value[0] if isinstance(value, list) else "files")
def test_every_comment_verb_publishes_its_note_or_reason_with_no_absolute_local_path_4270(
        monkeypatch, run_cli, tmp_path, argv, files):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-60")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    monkeypatch.setenv("HOME", "/Users/someone-else")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    for name, text in files.items():
        (tmp_path / ".tdd" / name).write_text(text)
    note = tmp_path / "note.txt"
    note.write_text(_LEAKY)
    if argv[-1] == "--note-file":
        argv = argv + [str(note)]

    code, _, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    body = rendered_text(tmp_path, posted)
    assert (code, [p for p in ("/Users/someone", "/tmp/y") if p in body]) == (0, []), err
    assert "zulu leak" in body


def test_bailed_exits_2_naming_the_missing_bail_event_and_posts_nothing_when_the_journal_has_none(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "start"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--note-file", str(note)], cwd=tmp_path)

    assert code == 2
    assert "bail" in err
    assert posted == []


def test_bailed_pr_posts_the_bailed_comment_on_the_pr_found_by_the_current_branch_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    url = "https://github.com/o/r/pull/12#issuecomment-77"
    looked_up, posted = [], []

    def gh_api(path, stderr=None):
        looked_up.append(path)
        pulls = [{"number": 12, "html_url": "https://github.com/o/r/pull/12"},
                 {"number": 13, "html_url": "https://github.com/o/r/pull/13"}]
        return types.SimpleNamespace(returncode=0, stdout=json.dumps(pulls), stderr="")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question zulu\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert looked_up == ["repos/{owner}/{repo}/pulls?head={owner}:tdd/7-the-branch"]
    assert posted == [("12", "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n")]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e.get("kind"), e.get("url")) for e in events[1:]] == [("comment", "bailed", url)]


def test_3650_bailed_pr_from_a_linked_worktree_posts_on_the_pr_of_the_worktrees_branch(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    looked_up, posted = [], []

    def gh_api(path, stderr=None):
        looked_up.append(path)
        return types.SimpleNamespace(returncode=0, stdout=json.dumps([{"number": 12}]), stderr="")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    admin = tmp_path / "main" / ".git" / "worktrees" / "wt"
    admin.mkdir(parents=True)
    (admin / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".git").write_text(f"gitdir: {admin}\n")
    (wt / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=wt)

    assert code == 0
    assert looked_up == ["repos/{owner}/{repo}/pulls?head={owner}:tdd/7-the-branch"]
    assert [number for number, _ in posted] == ["12"]


def test_bailed_pr_exits_2_naming_the_branch_and_posts_nothing_when_no_pr_has_it_as_head(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_api",
                        lambda path, stderr=None: types.SimpleNamespace(returncode=0, stdout="[]", stderr=""))
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 2
    assert "tdd/7-the-branch" in err
    assert posted == []


def test_done_bailed_and_stopped_in_a_run_with_no_journal_exit_2_naming_the_missing_event_and_post_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-9")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    note = tmp_path / "note.md"
    note.write_text("n\n")

    answers = [run_cli(comment, argv, cwd=tmp_path)
               for argv in (["7", "done"], ["7", "bailed", "--note-file", str(note)], ["7", "stopped"])]

    assert ([(code, out) for code, out, _ in answers], [err for _, _, err in answers], posted) == (
        [(2, ""), (2, ""), (2, "")],
        ["comment.sh: no done event in .tdd/events.jsonl, so there is no pr-url to post\n",
         "comment.sh: no bail event in .tdd/events.jsonl\n",
         "comment.sh: no stop event in .tdd/events.jsonl\n"],
        [])
