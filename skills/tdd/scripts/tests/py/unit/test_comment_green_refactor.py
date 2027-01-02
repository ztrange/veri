"""In-process cases for veri/comment.py: the `green` and `refactor` comments."""
import importlib

from comment_support import assert_posted_or_held, rendered_text


def test_green_posts_the_green_heading_with_the_implementation_and_suite_output_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-77"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-green.out").write_text(
        "I made it spin.\n"
        "IMPL_PATH: src/widget.py, src/spin.py\n"
        "SUITE: GREEN 42 passed in 1.3s\n")

    code, out, err = run_cli(comment, ["7", "green"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🟢 Green"
    for carried in ("src/widget.py, src/spin.py", "GREEN 42 passed in 1.3s"):
        assert carried in body, carried
    assert_posted_or_held(tmp_path, "green", url)


def test_green_exits_2_naming_the_missing_develop_green_report_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(comment, ["7", "green"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert ".tdd/develop-green.out" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_green_exits_2_naming_the_missing_line_when_the_report_lacks_impl_path_or_suite_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    lines = {
        "IMPL_PATH": "IMPL_PATH: src/widget.py\n",
        "SUITE": "SUITE: GREEN 42 passed in 1.3s\n",
    }
    for missing in lines:
        (tmp_path / ".tdd" / "develop-green.out").write_text(
            "I made it spin.\n" + "".join(text for key, text in lines.items() if key != missing))

        code, out, err = run_cli(comment, ["7", "green"], cwd=tmp_path)

        assert code == 2, missing
        assert out == "", missing
        assert len(err.splitlines()) == 1, missing
        assert f"{missing}:" in err, missing
        assert ".tdd/develop-green.out" in err, missing
        assert posted == [], missing
        assert not (tmp_path / ".tdd" / "events.jsonl").exists(), missing


def test_green_note_file_text_follows_the_rendered_green_comment_after_a_blank_line(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-green.out").write_text(
        "IMPL_PATH: src/widget.py\nSUITE: GREEN 42 passed in 1.3s\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note xray\n")

    code, out, err = run_cli(comment, ["7", "green", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.startswith("### 🟢 Green")
    assert "GREEN 42 passed in 1.3s\n\nthe conductor note xray" in body


def test_refactor_posts_the_refactor_heading_with_each_transform_in_order_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-88"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Tidied up.\n"
        "RESULT: extracted spin_once from Widget.spin\n"
        "RESULT: renamed tmp to angle in spin.py\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🛠️ Refactor"
    first = "extracted spin_once from Widget.spin"
    second = "renamed tmp to angle in spin.py"
    assert first in body and second in body
    assert body.index(first) < body.index(second)
    assert_posted_or_held(tmp_path, "refactor", url)


def test_refactor_comment_carries_each_transform_value_without_the_result_label(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-89")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Tidied up.\n"
        "RESULT: extracted spin_once from Widget.spin\n"
        "RESULT: renamed tmp to angle in spin.py\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert "extracted spin_once from Widget.spin" in body
    assert "renamed tmp to angle in spin.py" in body
    assert "RESULT:" not in body


def test_refactor_comment_carries_the_transforms_and_leaves_out_the_leafs_other_lines(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-90")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Tidied up.\n"
        "RESULT: extracted spin_once from Widget.spin\n"
        "All suites green afterwards.\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert "extracted spin_once from Widget.spin" in body
    assert "Tidied up." not in body
    assert "All suites green afterwards." not in body


def test_refactor_comment_says_no_refactor_warranted_when_the_leaf_reports_nothing_left_to_tidy(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-91")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Looked it over.\n"
        "RESULT: nothing left to tidy\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🛠️ Refactor"
    assert "no refactor warranted" in body.splitlines()


def test_refactor_comment_flags_each_overfit_flags_line_and_none_of_another_class_or_none(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-92")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "RESULT: renamed tmp to angle in spin.py\n"
        "CANDIDATES: none\n"
        "FLAGS: overfit: spin returns 4 for any input; add a case spinning 5\n"
        "FLAGS: overfit: clamp hardcodes 0; add a case clamping -3\n"
        "FLAGS: beyond-spec: spin also logs\n"
        "FLAGS: none\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    lines = rendered_text(tmp_path, posted).splitlines()
    flagged = [line for line in lines if line.startswith("triangulation flagged: ")]
    assert flagged == [
        "triangulation flagged: overfit: spin returns 4 for any input; add a case spinning 5",
        "triangulation flagged: overfit: clamp hardcodes 0; add a case clamping -3",
    ]


def test_refactor_comment_flags_an_overfit_flags_line_in_the_pipe_report_format(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-93")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "RESULT: renamed tmp to angle in spin.py\n"
        "FLAGS: overfit | spin.py:12 | test_spin_returns_four\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    lines = rendered_text(tmp_path, posted).splitlines()
    assert "triangulation flagged: overfit | spin.py:12 | test_spin_returns_four" in lines


def test_refactor_exits_2_naming_the_missing_develop_refactor_report_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert ".tdd/develop-refactor.out" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_refactor_note_file_text_follows_the_rendered_refactor_comment_after_a_blank_line(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text("RESULT: renamed tmp to angle in spin.py\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note whiskey\n")

    code, out, err = run_cli(comment, ["7", "refactor", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.startswith("### 🛠️ Refactor")
    assert "renamed tmp to angle in spin.py\n\nthe conductor note whiskey" in body
