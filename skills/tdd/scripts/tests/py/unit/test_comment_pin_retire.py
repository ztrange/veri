"""In-process cases for veri/comment.py: the `pin` and `retire` comments."""
import importlib
import json

import pytest


def pin_fixture(monkeypatch, tmp_path, ledger):
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body))
                        or "https://github.com/o/r/issues/7#issuecomment-5")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(ledger)
    (tmp_path / ".tdd" / "verify-pin.reason").write_text("the criterion already holds on the before-state kilo\n")
    return posted


def test_pin_posts_already_satisfied_naming_the_last_done_step_with_the_verify_pin_reason(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [x] pinned step lima\n"
                         "- [ ] third step charlie\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")

    code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert [(n, b.splitlines()[0]) for n, b in posted] == [("7", "### 📌 Already satisfied — pinned step lima")]
    assert "the criterion already holds on the before-state kilo" in posted[0][1]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment", "pin")]


def test_pin_with_verify_pin_switched_off_carries_the_skipped_line_where_the_reason_would_be(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("skipped\n")

    code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)

    assert code == 0
    assert posted[0][1].splitlines()[0] == "### 📌 Already satisfied — pinned step lima"
    assert "verify-pin — SKIPPED (switched off)" in posted[0][1]
    assert "before-state kilo" not in posted[0][1]


def test_pin_adds_neither_sentence_when_the_record_holds_answer_0_or_answers_for_another_step(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")

    for step, answer in (("pinned step lima", 0), ("first step alpha", 1), ("first step alpha", 2)):
        (tmp_path / ".tdd" / "fails-at-base.record").write_text(f"{step}\ntests/test_oscar.py::test_papa\n{answer}\n")
        code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)
        assert (code, err) == (0, "")

    assert [body for _, body in posted] == [
        "### 📌 Already satisfied — pinned step lima\n\nthe criterion already holds on the before-state kilo\n"] * 3


def test_pin_puts_the_check_answer_sentence_ahead_of_the_verify_pin_reason(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")

    for answer in (1, 2):
        (tmp_path / ".tdd" / "fails-at-base.record").write_text(f"pinned step lima\ntests/test_oscar.py::test_papa\n{answer}\n")
        code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)
        assert (code, err) == (0, "")

    for (_, body), sentence in zip(posted, ("passed before the run too", "gave no result"), strict=True):
        assert body.index(sentence) < body.index("the criterion already holds on the before-state kilo")


def test_retire_posts_the_retirement_naming_the_last_retired_step_with_the_verify_pin_reason(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n"
                         "- [x] retired step mike ⟂ retired already holds\n- [x] later step november\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert [(n, b.splitlines()[0]) for n, b in posted] == [
        ("7", "### 🪦 Retired — retired step mike ⟂ retired already holds")]
    assert "the criterion already holds on the before-state kilo" in posted[0][1]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment", "retire")]


def test_6739_retire_names_the_discarded_test_and_says_it_passed_at_once_and_was_discarded(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "issue-7-discarded").write_text(
        "retired step mike\ntests/test_oscar.py::test_papa\n1\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    body = posted[0][1]
    assert "tests/test_oscar.py::test_papa" in body
    assert "passed at once" in body and "discarded" in body


@pytest.mark.parametrize(("answer", "said"), [
    (1, "was there before the run"),
    (0, "was written by this run"),
    (2, "could not be told"),
])
def test_6739_retire_says_where_the_code_of_the_discarded_test_came_from_by_the_recorded_answer(
        monkeypatch, run_cli, tmp_path, answer, said):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "issue-7-discarded").write_text(
        f"retired step mike\ntests/test_oscar.py::test_papa\n{answer}\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    origins = ("was there before the run", "was written by this run", "could not be told")
    assert [origin for origin in origins if origin in posted[0][1]] == [said]


def test_6739_retire_names_no_discarded_test_when_the_discard_record_is_another_steps(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n"
                         "- [x] holding step november ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "issue-7-discarded").write_text(
        "retired step mike\ntests/test_oscar.py::test_papa\n1\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    body = posted[0][1]
    assert "tests/test_oscar.py::test_papa" not in body and "discarded" not in body


def test_6739_retire_with_verify_pin_switched_off_carries_the_skipped_line_where_the_reason_would_be(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("skipped\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert posted[0][1].splitlines()[:3] == [
        "### 🪦 Retired — retired step mike ⟂ retired already holds", "", "verify-pin — SKIPPED (switched off)"]
    assert "before-state kilo" not in posted[0][1]


def test_retire_with_no_retired_step_in_the_ledger_exits_2_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert code == 2
    assert err.count("\n") == 1 and "retired" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()
