"""Cases for the wall and awake seconds, PR and lane a done or metrics mark records in the run journal."""
import pytest


def test_done_records_pr_and_wall_seconds_capped_by_the_awake_span_of_a_run_of_one_launch(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 2000, "awake": 500, "event": "conductor-start"}\n'
        '{"ts": 2000, "awake": 500, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("pr"), done.get("wall_seconds"), done.get("awake_seconds")) == (
        0, "https://x/pull/1", "40", "40")


def test_4332_a_metrics_cut_records_the_pr_wall_awake_and_lane_as_done_does(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 2000, "awake": 500, "event": "conductor-start"}\n'
        '{"ts": 2000, "awake": 500, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "metrics-cut", ["pr=https://x/pull/1"], ts=2100)

    cut = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, cut.get("event"), cut.get("pr"), cut.get("wall_seconds"), cut.get("awake_seconds"),
            cut.get("lane")) == (0, "metrics-cut", "https://x/pull/1", "40", "40", "ready-for-agent")


@pytest.mark.parametrize("name", ["done", "metrics-cut"])
def test_6232_a_mark_after_a_relaunch_with_no_ending_before_it_sums_both_launches(tmp_path, monkeypatch, name):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 1600, "event": "step"}\n'
        '{"ts": 5000, "awake": 5000, "event": "conductor-start"}\n'
        '{"ts": 5010, "awake": 5010, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), name, ["pr=https://x/pull/1"], ts=5100)

    mark = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, mark.get("event"), mark.get("wall_seconds"), mark.get("awake_seconds")) == (0, name, "700", "700")


def test_done_without_a_resume_skips_unparseable_lines_and_leaves_out_awake_seconds_when_a_mark_lacks_an_awake_reading(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        'not json\n'
        '[1, 2]\n'
        '{"ts": 1000, "awake": 100, "event": "conductor-start"}\n'
        '{"ts": 1500, "event": "step"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), "awake_seconds" in done) == (0, "1100", False)


def test_done_figures_for_a_ts_less_mark_an_opening_without_ts_or_awake_an_unreadable_ending_and_a_missing_or_empty_log(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    reading = {}
    monkeypatch.setattr(event, "awake_reading", lambda: reading["value"])

    def done(name, log, now):
        clone = tmp_path / name
        (clone / ".git").mkdir(parents=True)
        (clone / ".tdd").mkdir()
        if log is not None:
            (clone / ".tdd" / "events.jsonl").write_text(log)
        reading["value"] = now
        assert event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100) == 0
        last = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
        return last.get("wall_seconds"), last.get("awake_seconds")

    first = '{"ts": 1000, "awake": 100, "event": "conductor-start"}\n'
    assert {
        "ts_less_mark": done("a", first + '{"event": "note"}\n', b"540"),
        "opening_without_ts": done("b", '{"awake": 100, "event": "conductor-start"}\n', b"540"),
        "opening_without_ts_or_awake": done("c", '{"event": "resume"}\n' + first, b"540"),
        "ending_unreadable": done("d", first, b"-5"),
        "missing_log": done("e", None, b"540"),
        "empty_log": done("f", "", b"540"),
    } == {
        "ts_less_mark": ("440", "440"),
        "opening_without_ts": ("440", "440"),
        "opening_without_ts_or_awake": (None, None),
        "ending_unreadable": ("1100", None),
        "missing_log": ("0", "0"),
        "empty_log": ("0", "0"),
    }


def test_done_still_records_wall_and_awake_seconds_when_the_log_holds_a_line_of_non_utf8_bytes(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_bytes(
        b'\xff\xfe not utf-8\n'
        b'{"ts": 1000, "awake": 100, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_bytes().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "440", "440")


def test_done_records_lane_equal_to_the_veri_label_metrics_prints_on_its_lane_line(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setenv("VERI_LABEL", "needs-agent")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("lane")) == (0, "needs-agent")


def test_done_records_lane_ready_for_agent_when_veri_label_is_set_to_an_empty_string(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setenv("VERI_LABEL", "")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("lane")) == (0, "ready-for-agent")


@pytest.mark.parametrize("ending", ["done", "bail", "stop", "preflight-refused"])
def test_6232_a_done_mark_after_a_relaunch_hours_after_an_ending_leaves_out_the_whole_stop(tmp_path, monkeypatch, ending):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        f'{{"ts": 1600, "awake": 1600, "event": "{ending}"}}\n'
        '{"ts": 2000, "awake": 2000, "event": "comment"}\n'
        '{"ts": 3000, "awake": 3000, "event": "resume"}\n'
        '{"ts": 4000, "awake": 4000, "event": "stop"}\n'
        '{"ts": 20000, "awake": 20000, "event": "conductor-start"}\n'
        '{"ts": 20010, "awake": 20010, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"20100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=20100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6232_a_resume_after_an_ending_with_no_later_conductor_start_starts_the_next_launch(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 1600, "event": "bail"}\n'
        '{"ts": 3000, "awake": 3000, "event": "comment"}\n'
        '{"ts": 5000, "awake": 5000, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6232_a_launch_holding_a_line_with_no_awake_reading_counts_wall_while_each_other_launch_counts_the_smaller_span(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1200, "event": "step"}\n'
        '{"ts": 1600, "awake": 1100, "event": "step"}\n'
        '{"ts": 5000, "awake": 50, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"90")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), "awake_seconds" in done) == (0, "640", False)


def test_6232_a_launch_whose_last_line_has_no_reading_ends_at_its_last_line_that_carries_one(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 1600, "event": "step"}\n'
        '{"event": "step-added", "actor": "add-ledger-step", "step": "x"}\n'
        '{"ts": 5000, "awake": 5000, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6232_a_done_mark_after_a_relaunch_where_the_awake_clock_reads_lower_sums_each_launch_span(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 88030, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 88630, "event": "step"}\n'
        '{"ts": 5000, "awake": 53, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"153")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


@pytest.mark.parametrize("awakes", [(50000, 50900, 260, 264, 364), (50000, 50900, 51200, 51204, 51304)],
                         ids=["awake-clock-restarts", "awake-clock-never-restarts"])
def test_6429_a_skill_repin_directly_before_a_conductor_start_counts_with_the_launch_that_follows(
        tmp_path, monkeypatch, awakes):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        f'{{"ts": 1000, "awake": {awakes[0]}, "event": "conductor-start"}}\n'
        f'{{"ts": 1900, "awake": {awakes[1]}, "event": "test-run"}}\n'
        f'{{"ts": 2200, "awake": {awakes[2]}, "event": "skill-repin"}}\n'
        f'{{"ts": 2204, "awake": {awakes[3]}, "event": "conductor-start"}}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: str(awakes[4]).encode())

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2304)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "1004", "1004")


def test_6429_a_skill_repin_not_followed_by_a_conductor_start_stays_in_its_launch(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1200, "awake": 1200, "event": "step"}\n'
        '{"ts": 1500, "awake": 1500, "event": "skill-repin"}\n'
        '{"ts": 1600, "awake": 1600, "event": "step"}\n'
        '{"ts": 5000, "awake": 5000, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6429_a_launch_whose_closing_awake_reading_is_lower_than_its_opening_one_counts_wall_and_no_awake_span(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 50000, "event": "conductor-start"}\n'
        '{"ts": 1900, "awake": 50900, "event": "test-run"}\n'
        '{"ts": 2200, "awake": 260, "event": "comment"}\n'
        '{"ts": 2504, "awake": 564, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"664")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2604)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), "awake_seconds" in done) == (0, "1300", False)
