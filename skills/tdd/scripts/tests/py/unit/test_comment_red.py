"""In-process cases for veri/comment.py: the `red` comment."""
import importlib
import re

from comment_support import assert_posted_or_held, is_usage, rendered_text


def test_red_posts_the_red_heading_with_the_test_failure_and_matched_prediction_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-55"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "I wrote the case.\n"
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🔴 Red"
    for carried in ("tests/py/unit/test_widget.py", "test_widget_spins_clockwise",
                    "assert 'ccw' == 'cw'", "assert spin == 'cw' fires with 'ccw'",
                    "prediction matched"):
        assert carried in body, carried
    assert_posted_or_held(tmp_path, "red", url)


def test_red_posts_prediction_diverged_with_the_prediction_note_in_place_of_prediction_matched(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-56")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: KeyError: 'spin'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: DIVERGED\n"
        "PREDICTION_NOTE: the fixture lacked a spin key so a KeyError fired first\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert "prediction diverged" in body.splitlines()
    assert "prediction matched" not in body
    assert "the fixture lacked a spin key so a KeyError fired first" in body
    assert body.index("prediction diverged") < body.index("the fixture lacked a spin key")


def test_red_reads_the_prediction_by_its_first_word_with_trailing_punctuation_stripped(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-57")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    for prediction, diverged in (("DIVERGED.", True), ("DIVERGED, wrong key", True), ("MATCHED", False)):
        (tmp_path / ".tdd" / "develop-red.out").write_text(
            "TEST_PATH: tests/py/unit/test_widget.py\n"
            "TARGET_TEST: test_widget_spins_clockwise\n"
            "AGAINST_UNMODIFIED: FAILS\n"
            "FAIL_OUTPUT: KeyError: 'spin'\n"
            "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
            f"PREDICTION: {prediction}\n"
            "PREDICTION_NOTE: a KeyError fired first\n")

        posted.clear()

        code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

        body = rendered_text(tmp_path, posted)
        assert code == 0, prediction
        if diverged:
            assert "prediction diverged" in body.splitlines(), prediction
            assert "prediction matched" not in body, prediction
            assert "a KeyError fired first" in body, prediction
        else:
            assert "prediction matched" in body.splitlines(), prediction
            assert "prediction diverged" not in body, prediction


def test_red_note_file_text_follows_the_rendered_red_comment_after_a_blank_line(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-57")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note yankee\n")

    code, out, err = run_cli(comment, ["7", "red", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🔴 Red"
    assert "prediction matched\n\nthe conductor note yankee" in body


def test_the_posted_red_and_verify_red_headings_match_the_red_metrics_family_as_hand_composed_ones_do(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    metrics = importlib.import_module("metrics")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-59")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    (tmp_path / ".tdd" / "verdict-red.exit").write_text("0\n")
    (tmp_path / ".tdd" / "verify-red.reason").write_text("the case fails for the criterion\n")

    bodies = []
    assert run_cli(comment, ["7", "red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()
    assert run_cli(comment, ["7", "verify-red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()

    pattern = dict(metrics.COMMENT_FAMILIES)["🔴 Red"]
    families = [[name for name, rx in metrics.COMMENT_FAMILIES if re.search(rx, body.splitlines()[0])]
                for body in bodies]
    assert families == [["🔴 Red"], ["🔴 Red"]]
    assert [body.splitlines()[0] for body in bodies] == ["### 🔴 Red", "### 🔎 verify-red — PASS"]
    assert pattern


def test_red_exits_2_naming_the_missing_develop_red_report_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert ".tdd/develop-red.out" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_red_exits_2_naming_test_path_when_the_report_has_no_test_path_line_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert "TEST_PATH:" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_red_exits_2_naming_prediction_note_when_diverged_without_a_note_line_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: KeyError: 'spin'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: DIVERGED\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert "PREDICTION_NOTE:" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_red_exits_2_naming_the_missing_line_when_the_report_lacks_target_test_fail_output_or_predicted_failure(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    lines = {
        "TARGET_TEST": "TARGET_TEST: test_widget_spins_clockwise\n",
        "FAIL_OUTPUT": "FAIL_OUTPUT: assert 'ccw' == 'cw'\n",
        "PREDICTED_FAILURE": "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n",
    }
    for missing in lines:
        report = "TEST_PATH: tests/py/unit/test_widget.py\n" + "".join(
            text for key, text in lines.items() if key != missing) + "PREDICTION: MATCHED\n"
        (tmp_path / ".tdd" / "develop-red.out").write_text(report)

        code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

        assert code == 2, missing
        assert out == "", missing
        assert len(err.splitlines()) == 1, missing
        assert f"{missing}:" in err, missing
        assert posted == [], missing
        assert not (tmp_path / ".tdd" / "events.jsonl").exists(), missing


def test_the_red_metrics_family_pattern_matches_the_emoji_heading_text_each_red_and_verify_red_comment_posts(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    metrics = importlib.import_module("metrics")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-60")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    (tmp_path / ".tdd" / "verdict-red.exit").write_text("0\n")
    (tmp_path / ".tdd" / "verify-red.reason").write_text("the case fails for the criterion\n")

    bodies = []
    assert run_cli(comment, ["7", "red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()
    assert run_cli(comment, ["7", "verify-red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()

    pattern = dict(metrics.COMMENT_FAMILIES)["🔴 Red"]
    headings = [body.splitlines()[0] for body in bodies]
    assert headings == ["### 🔴 Red", "### 🔎 verify-red — PASS"]
    matched = [re.search(pattern, heading).group(0) for heading in headings]
    assert matched == ["🔴 Red", "🔎 verify-red"]
    assert all(heading.startswith("### " + text) for heading, text in zip(headings, matched, strict=True))
    assert not re.search(pattern, "### Red")
    assert not re.search(pattern, "### verify-red — PASS")


def test_red_with_an_unknown_flag_or_a_note_file_lacking_its_path_exits_2_with_usage_posting_nothing_unlike_the_valid_call(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-58")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note yankee\n")

    code, out, err = run_cli(comment, ["7", "red", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert rendered_text(tmp_path, posted).splitlines()[0] == "### 🔴 Red"
    posted.clear()
    events = (tmp_path / ".tdd" / "events.jsonl").read_text()

    for bad in (["--bogus", str(note)], ["--note-file"]):
        code, out, err = run_cli(comment, ["7", "red", *bad], cwd=tmp_path)

        assert code == 2 and is_usage(err), bad
    assert posted == []
    assert (tmp_path / ".tdd" / "events.jsonl").read_text() == events
