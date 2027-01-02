"""add_ledger_step.py: the events, added file and run files an insertion writes or leaves, and ledger growth."""
import importlib
import json

import pytest
from add_ledger_step_support import (
    LEDGER,
    verified_plan,  # noqa: F401
)


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


def test_main_replaces_an_added_step_at_the_growth_budget_leaving_the_added_count_unchanged_issue_1631(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(
        "# Plan for #42\n\n"
        "- [ ] a one ⟦criterion 1⟧\n"
        "- [ ] extra one ⟦added⟧ ⟦criterion 1⟧\n"
        "- [ ] extra two ⟦added⟧ ⟦criterion 1⟧\n".encode()
    )

    code = add_ledger_step.main([str(ledger), "instead-of", "extra two", "reworded"])
    capsys.readouterr()

    text = ledger.read_bytes().decode()
    assert (code, text.count("⟦added⟧"), "extra two" in text, "reworded" in text, "## Owed steps" in text) == (0, 2, False, True, False)


def test_main_records_one_step_added_event_per_inserted_line_on_exit_0_and_none_on_exit_2_2130(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    events = tmp_path / "events.jsonl"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first", "second"])
    assert code == 0
    inserted = [line for line in ledger.read_text().split("\n") if "⟦added⟧" in line]
    recorded = [json.loads(raw) for raw in events.read_text().splitlines()] if events.exists() else []
    assert [(e["event"], e["actor"]) for e in recorded] == [("step-added", "add-ledger-step")] * 2
    assert [line in e.values() for e, line in zip(recorded, inserted, strict=True)] == [True, True]

    before = events.read_bytes()
    assert run_cli(add_ledger_step, [str(ledger), "sideways", "b two", "t"])[0] == 2
    assert events.read_bytes() == before


def test_main_writes_each_inserted_step_to_the_tracked_added_file_beside_the_ledger_on_exit_0_and_none_on_exit_2_2130(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    added = tmp_path / "issue-42-added.md"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first", "second"])
    assert code == 0
    inserted = [line for line in ledger.read_text().split("\n") if "⟦added⟧" in line]
    assert len(inserted) == 2
    recorded = added.read_text() if added.exists() else ""
    assert [line in recorded.split("\n") for line in inserted] == [True, True]

    before = added.read_bytes()
    assert run_cli(add_ledger_step, [str(ledger), "sideways", "b two", "t"])[0] == 2
    assert added.read_bytes() == before


def test_main_writes_the_step_added_record_with_an_integer_ts_and_an_awake_reading_2265(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    monkeypatch.delenv("VERI_AWAKE_CLOCK", raising=False)
    monkeypatch.setattr("time.clock_gettime", lambda *_: 4242)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first"])

    assert code == 0
    inserted = [line for line in ledger.read_text().split("\n") if "⟦added⟧" in line]
    record = json.loads((tmp_path / "events.jsonl").read_text().splitlines()[-1])
    assert (record["event"], record["actor"], record["step"]) == ("step-added", "add-ledger-step", inserted[0])
    assert isinstance(record.get("ts"), int)
    assert record["awake"] == 4242


def test_stop_reason_and_metrics_read_a_run_log_holding_an_add_ledger_step_insertion_2265(tmp_path, monkeypatch, run_cli, add_ledger_step):
    run = tmp_path / ".tdd" / "wt" / "42"
    ledger = run / ".tdd" / "issue-42.md"
    events = run / ".tdd" / "events.jsonl"
    ledger.parent.mkdir(parents=True)
    ledger.write_bytes(LEDGER)
    marks = [
        {"ts": 100, "awake": 10, "issue": "42", "event": "step-start", "step": "1"},
        {"ts": 130, "awake": 40, "issue": "42", "event": "step-done", "step": "1"}]
    events.write_text("".join(json.dumps(mark) + "\n" for mark in marks))
    monkeypatch.setenv("VERI_SLEEP_GAP", str(2**50))
    assert run_cli(add_ledger_step, [str(ledger), "after", "b two", "first"])[0] == 0
    with open(events, "a") as f:
        f.write(json.dumps({"ts": 2**40, "awake": 2**40, "issue": "42", "event": "done", "pr": "https://github.com/o/r/pull/9"}) + "\n")

    stopped = run_cli(importlib.import_module("veri.stop_reason"), ["42"], cwd=tmp_path)
    measured = run_cli(importlib.import_module("veri.metrics"), ["42"], cwd=run)

    assert stopped[:2] == (0, "done https://github.com/o/r/pull/9\n")
    assert "KeyError" not in stopped[2]
    assert measured[0] == 0
    assert "the log carries no awake-clock reading" not in measured[1]


def test_main_exits_2_leaving_the_ledger_the_added_file_and_the_events_log_byte_identical_when_the_awake_clock_fails_2322(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    added = tmp_path / "issue-42-added.md"
    events = tmp_path / "events.jsonl"
    ledger.write_bytes(LEDGER)
    added.write_text("- [ ] earlier ⟦added⟧\n")
    events.write_bytes(b'{"ts": 1, "awake": 1, "event": "step-start"}\n')
    before = (ledger.read_bytes(), added.read_bytes(), events.read_bytes())
    monkeypatch.setenv("VERI_AWAKE_CLOCK", str(tmp_path / "no-such-clock"))

    code, _, stderr = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first"])

    assert (code, "Traceback" in stderr) == (2, False)
    assert (ledger.read_bytes(), added.read_bytes(), events.read_bytes()) == before


def test_2749_a_growing_call_emits_a_plan_event_with_the_new_step_total_and_the_issue_from_the_file_name(tmp_path, run_cli, add_ledger_step):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-2749.md"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "t"])

    events = [json.loads(row) for row in (tdd / "events.jsonl").read_text().splitlines()]
    plans = [(e["event"], e["issue"], e["steps"]) for e in events if e["event"] == "plan"]
    assert (code, plans) == (0, [("plan", "2749", "4")])


def test_2749_a_growing_call_given_a_relative_ledger_path_writes_the_plan_event_to_the_ledgers_own_events_file(tmp_path, monkeypatch, run_cli, add_ledger_step):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "issue-2749.md").write_bytes(LEDGER)
    monkeypatch.chdir(tdd)

    code, _, _ = run_cli(add_ledger_step, ["issue-2749.md", "after", "b two", "t"])

    path = tdd / "events.jsonl"
    events = [json.loads(row) for row in path.read_text().splitlines()] if path.exists() else []
    plans = [(e["event"], e["steps"]) for e in events if e["event"] == "plan"]
    assert (code, plans, (tdd / ".tdd").exists()) == (0, [("plan", "4")], False)


def test_3314_a_batch_with_one_text_holding_the_refactor_pending_delimiter_exits_2_inserting_none_of_it(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    for texts in (["fine step", "a ⟂ b", "other step"], ["a ⟂ b", "fine step"], ["fine step", "a ⟂ b"]):
        code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", *texts], cwd=tmp_path)
        assert (texts, code, out, " ⟂ " in err, ledger.read_bytes()) == (texts, 2, "", True, LEDGER), err


def test_3314_texts_without_the_refactor_pending_delimiter_are_inserted_with_exit_0_each_marked_added_and_counted_by_ledger_growth(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    plan = tmp_path / "plan.md"
    ledger.write_bytes(LEDGER)
    plan.write_bytes(LEDGER)
    growth = importlib.import_module("veri.ledger_growth")

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "do X", "do Y⟂Z"], cwd=tmp_path)
    lines = ledger.read_bytes().decode().split("\n")
    within = run_cli(growth, [str(plan), str(ledger)], cwd=tmp_path)

    assert (code, lines[4:6], within[0]) == (
        0, ["- [ ] do X ⟦added⟧ ⟦criterion 2⟧", "- [ ] do Y⟂Z ⟦added⟧ ⟦criterion 2⟧"], 0), (err, within)


def test_4547_instead_of_on_the_open_step_leaves_no_verdict_exit_file_of_the_replaced_step(tmp_path, add_ledger_step):
    """#4547: a `.tdd/verdict-<phase>.exit` names no step, so the one the replaced open step's verifier left would be
    read as the replacement's verdict."""
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    for phase in ("red", "green"):
        (tmp_path / ("verdict-%s.exit" % phase)).write_text("1\n")

    assert add_ledger_step.main([str(ledger), "instead-of", "b two", "b two"]) == 0

    assert sorted(p.name for p in tmp_path.glob("verdict-*.exit")) == []


def test_4547_instead_of_on_a_step_after_the_open_one_leaves_the_open_steps_verdict_exit_file(tmp_path, add_ledger_step):
    """#4547: the exit file is the open step's, so replacing a later step must not erase its verdict."""
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "verdict-green.exit").write_text("1\n")

    assert add_ledger_step.main([str(ledger), "instead-of", "c three", "c three"]) == 0

    assert (tmp_path / "verdict-green.exit").read_text() == "1\n"


def test_4547_instead_of_leaves_the_rejected_wait_record_naming_the_open_step_when_it_replaces_a_later_one(
        tmp_path, add_ledger_step):
    """#4547: only the replaced step's `<stage>-rejected` record goes; the open step's own record stays."""
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    record = tmp_path / "issue-42-green-half-rejected-wait"
    record.write_text('{"conductor": null, "at": "verdict-green", "values": {}, "step": "b two ⟦criterion 2⟧"}')

    assert add_ledger_step.main([str(ledger), "instead-of", "c three", "c three"]) == 0

    assert record.exists()


def test_4953_main_inserts_added_steps_past_the_verified_plans_step_count_one_call_after_another_each_with_exit_0_and_writes_no_owed_steps(
        tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    texts = ["grown %d" % i for i in range(5)]

    codes = [run_cli(add_ledger_step, [str(ledger), "after", "c three", text])[0] for text in texts]

    text = ledger.read_bytes().decode()
    assert (codes, text.count("⟦added⟧"), "## Owed steps" in text) == ([0] * 5, 5, False)


def test_4953_main_inserts_the_same_steps_with_exit_0_when_the_retired_growth_knobs_are_set_malformed_or_to_zero(
        tmp_path, run_cli, add_ledger_step):
    percent = "VERI_STEP_GROWTH" + "_PERCENT"
    ledger = tmp_path / "issue-42.md"
    outcomes = []
    for env in (None, {percent: "abc"}, {percent: "0"}, {"VERI_STEP_GROWTH": "18"}):
        ledger.write_bytes(LEDGER)
        code = run_cli(add_ledger_step, [str(ledger), "after", "c three", "grown one", "grown two"], env=env)[0]
        outcomes.append((code, ledger.read_bytes().decode()))

    grown = LEDGER.decode() + "- [ ] grown one ⟦added⟧ ⟦criterion 3⟧\n- [ ] grown two ⟦added⟧ ⟦criterion 3⟧\n"
    assert outcomes == [(0, grown)] * 4


def test_5472_instead_of_with_the_same_text_leaves_the_inserted_step_a_fresh_green_revise_budget(tmp_path, add_ledger_step):
    revise = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.write_bytes(LEDGER)
    step = "b two ⟦criterion 2⟧"
    mark = {"event": "revise", "actor": "conductor", "step": step, "phase": "green", "attempt": "1", "budget": "2"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"))))

    code = add_ledger_step.add(add_ledger_step.Request(str(ledger), "instead-of", "b two", ("b two", "other")))

    assert code == 0
    assert revise.spent(str(tmp_path), "b two ⟦added⟧ ⟦criterion 2⟧", "green") == 0
