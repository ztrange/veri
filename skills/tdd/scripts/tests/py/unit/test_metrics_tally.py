"""veri/metrics_tally.py called directly: what `Tally.take` folds one event into."""
import collections
import importlib

import pytest


@pytest.fixture
def metrics_tally():
    return importlib.import_module("veri.metrics_tally")


@pytest.mark.parametrize("mark", [
    {"event": "step-start"},
    {"event": "step-done"},
    {"event": "pin"},
    {"event": "verdict", "phase": "pin", "verdict": "PASS"},
    {"event": "verify-refactor-skipped"},
    {"event": "reroute", "kind": "repair", "phase": "green"},
    {"event": "refactor", "pass": "1"},
    {"event": "revise", "phase": "refactor"},
    {"event": "step-over-budget", "spent": "900"},
    {"event": "step-split", "at": "2"},
], ids=lambda mark: mark["event"])
def test_an_event_naming_no_step_adds_no_step_mark_recovered_step_or_refactor_pass(mark, metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take(mark)

    assert (tally.spent, tally.recovered, tally.passes, tally.open_passes) == ({}, set(), {}, {})


@pytest.mark.parametrize("verdict", [
    {"phase": "green", "step": "one", "verdict": "UNTESTABLE"},
    {"phase": "green", "verdict": "PASS"},
    {"step": "one", "verdict": "PASS"},
], ids=["another word", "no step", "no phase"])
def test_a_verdict_of_another_word_or_naming_no_step_or_phase_is_no_first_verdict(verdict, metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "verdict", **verdict})

    assert tally.first_verdicts == {}


def test_a_pin_verdict_pass_after_a_pin_event_keeps_the_steps_kind_pin(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "pin", "step": "one"})
    tally.take({"event": "verdict", "phase": "pin", "step": "one", "verdict": "PASS"})

    assert tally.spent["one"][metrics_tally.KIND] == "pin"


def test_a_pin_verdict_reject_does_not_mark_its_step_already_satisfied(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "verdict", "phase": "pin", "step": "one", "verdict": "REJECT"})

    assert tally.spent.get("one", {}).get(metrics_tally.KIND) is None


def test_a_reroute_whose_kind_is_not_repair_adds_no_revise_phase_to_its_step(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "reroute", "step": "one", "phase": "green", "kind": "red", "budget": "2"})

    assert tally.spent.get("one", {}).get("revise phases", {}) == {}


def test_a_repair_reroute_keeps_the_revise_count_and_budget_its_step_and_phase_already_have(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "revise", "step": "one", "phase": "green", "budget": "3"})
    tally.take({"event": "reroute", "step": "one", "phase": "green", "kind": "repair", "budget": "2"})

    assert tally.spent["one"]["revise phases"] == {"green": (1, "3")}


@pytest.mark.parametrize("step", ["one", ""], ids=["step", "no step"])
@pytest.mark.parametrize("event, counted", [
    ("step-start", {}), ("step-done", {}), ("test-run", {}), ("structural-pass", {}), ("pin", {}),
    ("launch", {"attempts": 1}), ("exit", {"kills": 1}), ("usage", {}), ("verdict", {"PASS": 1}),
    ("verify-refactor-skipped", {}), ("verify-branch-skipped", {}), ("verify-diff-skipped", {}),
    ("verify-green-skipped", {}), ("verify-pin-skipped", {}), ("verify-red-skipped", {}), ("grading", {}),
    ("adjudicated", {}), ("revise", {}), ("reroute", {}), ("refactor", {}), ("step-over-budget", {}),
    ("step-split", {}), ("retry", {"retries": 1}), ("relaunch", {"no-verdict": 1}), ("bail", {}),
])
def test_take_counts_a_launch_verdict_kill_retry_or_no_verdict_relaunch_under_its_phase_and_step(
        event, counted, step, metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": event, "step": step, "phase": "green", "verdict": "PASS", "status": "2",
                "cause": "no-verdict"})

    by_phase, by_step = ({key: {column: row[column] for column in metrics_tally.STEP_COUNTS if row.get(column)}
                          for key, row in table.items()} for table in (tally.counts, tally.steps))
    in_phase = {column: n for column, n in counted.items() if column not in ("retries", "no-verdict")}
    assert (by_phase.get("green", {}), by_step.get(step, {})) == (in_phase, counted if step else {})


@pytest.mark.parametrize("event", [
    "step-start", "step-done", "test-run", "structural-pass", "pin", "launch", "exit", "usage", "verdict",
    "verify-refactor-skipped", "verify-branch-skipped", "verify-diff-skipped", "verify-green-skipped",
    "verify-pin-skipped", "verify-red-skipped", "grading", "adjudicated", "revise", "reroute", "refactor",
    "step-over-budget", "step-split", "retry", "relaunch", "bail",
])
def test_take_keeps_a_rejected_attempts_seconds_as_rework_through_any_later_event_of_it_but_a_bail(
        event, metrics_tally):
    tally = metrics_tally.Tally({}, False)
    leaf = {"step": "one", "phase": "green", "attempt": "1", "actor": "developer"}
    tally.take({"event": "launch", **leaf})
    tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
    tally.take({"event": "verdict", "verdict": "REJECT", **leaf})

    tally.take({"event": event, **leaf})

    row = tally.lost()["green"]
    assert (row["rework wall s"], row["waste wall s"]) == ((0, 30) if event == "bail" else (30, 0))


def test_a_grading_whose_verdict_is_another_word_is_counted_as_neither_pass_nor_reject(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "grading", "verdict": "UNTESTABLE"})

    assert (tally.gradings["count"], tally.gradings["PASS"], tally.gradings["REJECT"]) == (1, 0, 0)


def test_a_revise_naming_no_phase_adds_no_revise_cycle(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "revise", "step": "one"})

    assert tally.revise_cycles == {}


def test_a_refactor_verdict_with_no_verdict_word_records_an_empty_verdict_for_the_pass(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    tally.take({"event": "verdict", "phase": "refactor", "step": "one"})

    assert tally.open_passes["one"]["verdict"] == ""


def test_a_finished_step_with_a_green_pass_and_no_step_done_line_has_no_waste(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    for phase in ("red", "green"):
        leaf = {"step": "one", "phase": phase, "attempt": "1", "actor": "developer"}
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
        tally.take({"event": "usage", "total_cost_usd": "0.5", **leaf})
        tally.take({"event": "verdict", "verdict": "PASS", "step": "one", "phase": phase, "attempt": "1"})

    waste = {phase: (row["waste wall s"], row["waste $"]) for phase, row in tally.lost().items()}
    assert waste == {"red": (0, 0), "green": (0, 0)}


@pytest.mark.parametrize("phase", ["red", "red-repair", "pin", "green"])
@pytest.mark.parametrize("ending", [
    {"event": "stop", "mode": "now", "at": "unsettled"},
    {"event": "bail", "cause": "killed-stuck"},
], ids=lambda ending: ending["event"])
def test_an_attempt_a_stop_or_bail_ended_before_a_pass_is_waste_though_a_later_launch_finished_the_step(
        ending, phase, metrics_tally):
    tally = metrics_tally.Tally({}, False)

    def attempt(of_phase, number, secs, dollars):
        leaf = {"step": "one", "phase": of_phase, "attempt": number, "actor": "developer"}
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": secs, **leaf})
        tally.take({"event": "usage", "total_cost_usd": dollars, **leaf})

    def passed(of_phase, number):
        tally.take({"event": "verdict", "verdict": "PASS", "step": "one", "phase": of_phase, "attempt": number})

    tally.take({"event": "step-start", "step": "one"})
    attempt(phase, "1", "30", "0.5")
    tally.take(ending)
    tally.take({"event": "step-start", "step": "one"})
    attempt(phase, "2", "70", "2.0")
    passed(phase, "2")
    if phase in ("red", "red-repair"):
        attempt("green", "2", "110", "4.0")
        passed("green", "2")
    tally.take({"event": "step-done", "step": "one"})

    waste = {name: (row["waste wall s"], row["waste $"]) for name, row in tally.lost().items()}
    later = {"green": (0, 0)} if phase in ("red", "red-repair") else {}
    assert waste == {**later, phase: (30, 0.5)}


@pytest.mark.parametrize("phase, settling", [
    ("green", {"event": "verdict", "verdict": "PASS", "phase": "green", "attempt": "1"}),
    ("pin", {"event": "verdict", "verdict": "PASS", "phase": "pin", "attempt": "1"}),
    ("green", {"event": "verify-green-skipped", "reason": "switched-off"}),
    ("pin", {"event": "verify-pin-skipped", "reason": "switched-off"}),
], ids=["green PASS", "pin PASS", "verify-green-skipped", "verify-pin-skipped"])
def test_an_attempt_passed_or_its_verifier_skipped_before_a_stop_is_not_waste_with_no_step_done_line(
        phase, settling, metrics_tally):
    tally = metrics_tally.Tally({}, False)
    leaf = {"step": "one", "phase": phase, "attempt": "1", "actor": "developer"}

    tally.take({"event": "step-start", "step": "one"})
    tally.take({"event": "launch", **leaf})
    tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
    tally.take({"event": "usage", "total_cost_usd": "0.5", **leaf})
    tally.take({"step": "one", **settling})
    tally.take({"event": "stop", "mode": "now", "at": "unsettled"})

    waste = {name: (row["waste wall s"], row["waste $"]) for name, row in tally.lost().items()}
    assert waste == {phase: (0, 0)}


@pytest.mark.parametrize("ending", [
    {"event": "stop", "mode": "now", "at": "unsettled"},
    {"event": "bail", "cause": "killed-stuck"},
], ids=lambda ending: ending["event"])
def test_a_red_attempt_whose_verifier_was_skipped_is_still_waste_when_a_stop_or_bail_ends_the_launch(
        ending, metrics_tally):
    tally = metrics_tally.Tally({}, False)
    leaf = {"step": "one", "phase": "red", "attempt": "1", "actor": "developer"}

    tally.take({"event": "step-start", "step": "one"})
    tally.take({"event": "launch", **leaf})
    tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
    tally.take({"event": "usage", "total_cost_usd": "0.5", **leaf})
    tally.take({"event": "verify-red-skipped", "step": "one", "reason": "switched-off"})
    tally.take(ending)

    waste = {name: (row["waste wall s"], row["waste $"]) for name, row in tally.lost().items()}
    assert waste == {"red": (30, 0.5)}


@pytest.mark.parametrize("phase, settling", [
    ("green", {"event": "verdict", "verdict": "PASS", "phase": "green", "attempt": "1"}),
    ("pin", {"event": "verdict", "verdict": "PASS", "phase": "pin", "attempt": "1"}),
    ("green", {"event": "verify-green-skipped", "reason": "switched-off"}),
    ("pin", {"event": "verify-pin-skipped", "reason": "switched-off"}),
], ids=["green PASS", "pin PASS", "verify-green-skipped", "verify-pin-skipped"])
def test_another_steps_pass_or_skipped_verifier_leaves_a_steps_unpassed_attempt_waste_when_the_launch_ends(
        phase, settling, metrics_tally):
    tally = metrics_tally.Tally({}, False)

    def attempt(step, secs, dollars):
        leaf = {"step": step, "phase": phase, "attempt": "1", "actor": "developer"}
        tally.take({"event": "step-start", "step": step})
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": secs, **leaf})
        tally.take({"event": "usage", "total_cost_usd": dollars, **leaf})

    attempt("one", "30", "0.5")
    attempt("two", "70", "2.0")
    tally.take({"step": "two", **settling})
    tally.take({"event": "stop", "mode": "now", "at": "unsettled"})

    waste = {name: (row["waste wall s"], row["waste $"]) for name, row in tally.lost().items()}
    assert waste == {phase: (30, 0.5)}


def test_an_attempt_made_after_its_steps_green_pass_that_a_stop_interrupts_is_waste_and_those_before_are_not(
        metrics_tally):
    tally = metrics_tally.Tally({}, False)

    def attempt(phase, number, secs, dollars):
        leaf = {"step": "one", "phase": phase, "attempt": number, "actor": "developer"}
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": secs, **leaf})
        tally.take({"event": "usage", "total_cost_usd": dollars, **leaf})

    tally.take({"event": "step-start", "step": "one"})
    attempt("red", "1", "30", "0.5")
    attempt("green", "1", "50", "1.0")
    tally.take({"event": "verdict", "verdict": "PASS", "step": "one", "phase": "green", "attempt": "1"})
    attempt("green", "2", "70", "2.0")
    tally.take({"event": "stop", "mode": "now", "at": "unsettled"})

    waste = {phase: (row["waste wall s"], row["waste $"]) for phase, row in tally.lost().items()}
    assert waste == {"red": (0, 0), "green": (70, 2.0)}


def test_an_attempt_of_a_launch_that_died_before_the_next_conductor_start_is_waste_though_the_step_finished(
        metrics_tally):
    tally = metrics_tally.Tally({}, False)

    def attempt(number, secs, dollars):
        leaf = {"step": "one", "phase": "green", "attempt": number, "actor": "developer"}
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": secs, **leaf})
        tally.take({"event": "usage", "total_cost_usd": dollars, **leaf})

    tally.take({"event": "conductor-start"})
    tally.take({"event": "step-start", "step": "one"})
    attempt("1", "30", "0.5")
    tally.take({"event": "conductor-start"})
    tally.take({"event": "step-start", "step": "one"})
    attempt("2", "70", "2.0")
    tally.take({"event": "verdict", "verdict": "PASS", "step": "one", "phase": "green", "attempt": "2"})
    tally.take({"event": "step-done", "step": "one"})

    waste = {phase: (row["waste wall s"], row["waste $"]) for phase, row in tally.lost().items()}
    assert waste == {"green": (30, 0.5)}


def test_an_attempt_followed_by_a_preflight_refused_line_and_then_a_conductor_start_is_not_waste(metrics_tally):
    tally = metrics_tally.Tally({}, False)
    leaf = {"step": "one", "phase": "green", "attempt": "1", "actor": "developer"}

    tally.take({"event": "step-start", "step": "one"})
    tally.take({"event": "launch", **leaf})
    tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
    tally.take({"event": "usage", "total_cost_usd": "0.5", **leaf})
    tally.take({"event": "preflight-refused", "check": "baseline", "cause": "preflight-refused"})
    tally.take({"event": "conductor-start"})
    tally.take({"event": "step-done", "step": "one"})

    waste = {phase: (row["waste wall s"], row["waste $"]) for phase, row in tally.lost().items()}
    assert waste == {"green": (0, 0)}


@pytest.mark.parametrize("tail", [
    [],
    [{"event": "done"}, {"event": "conductor-start"}],
], ids=["launch still open", "done then conductor-start"])
def test_an_attempt_of_an_unfinished_step_in_a_launch_no_bail_stop_or_death_ended_is_not_waste(tail, metrics_tally):
    tally = metrics_tally.Tally({}, False)
    leaf = {"step": "one", "phase": "green", "attempt": "1", "actor": "developer"}

    tally.take({"event": "conductor-start"})
    tally.take({"event": "step-start", "step": "one"})
    tally.take({"event": "launch", **leaf})
    tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
    tally.take({"event": "usage", "total_cost_usd": "0.5", **leaf})
    for line in tail:
        tally.take(line)

    waste = {phase: (row["waste wall s"], row["waste $"]) for phase, row in tally.lost().items()}
    assert waste == {"green": (0, 0)}


@pytest.mark.parametrize("phase", ["refactor", "diff", "cover"])
def test_an_attempt_of_a_phase_that_commits_before_it_is_judged_is_not_waste_when_a_stop_ends_its_unfinished_step(
        phase, metrics_tally):
    tally = metrics_tally.Tally({}, False)
    leaf = {"step": "one", "phase": phase, "attempt": "1", "actor": "developer"}

    tally.take({"event": "step-start", "step": "one"})
    tally.take({"event": "launch", **leaf})
    tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
    tally.take({"event": "usage", "total_cost_usd": "0.5", **leaf})
    tally.take({"event": "stop", "mode": "now", "at": "unsettled"})

    waste = {name: (row["waste wall s"], row["waste $"]) for name, row in tally.lost().items()}
    assert waste == {phase: (0, 0)}


@pytest.mark.parametrize("phase, first_end, second_end, column", [
    ("refactor", [{"event": "verdict", "verdict": "REJECT"}], [{"event": "verdict", "verdict": "PASS"}], "rework"),
    ("green", [], [{"event": "verdict", "verdict": "PASS"}], "waste"),
], ids=["refactor rework", "green waste"])
def test_two_launches_attempts_with_one_step_phase_and_number_are_counted_apart(
        phase, first_end, second_end, column, metrics_tally):
    tally = metrics_tally.Tally({}, False)
    named = {"step": "one", "phase": phase, "attempt": "1"}

    def launch(secs, dollars, end):
        leaf = {**named, "actor": "developer"}
        tally.take({"event": "conductor-start"})
        tally.take({"event": "step-start", "step": "one"})
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": secs, **leaf})
        tally.take({"event": "usage", "total_cost_usd": dollars, **leaf})
        for line in end:
            tally.take({**line, **named})

    launch("30", "0.5", first_end)
    tally.take({"event": "stop", "mode": "now", "at": "unsettled"})
    launch("70", "2.0", second_end)
    tally.take({"event": "step-done", "step": "one"})

    row = tally.lost()[phase]
    assert (row[column + " wall s"], row[column + " $"]) == (30, 0.5)


def test_a_rejected_attempt_not_lost_is_rework_though_the_journal_has_no_step_done_line(metrics_tally):
    tally = metrics_tally.Tally({}, False)

    def attempt(number, secs, dollars, word):
        leaf = {"step": "one", "phase": "green", "attempt": number, "actor": "developer"}
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": secs, **leaf})
        tally.take({"event": "usage", "total_cost_usd": dollars, **leaf})
        tally.take({"event": "verdict", "verdict": word, "step": "one", "phase": "green", "attempt": number})

    tally.take({"event": "step-start", "step": "one"})
    attempt("1", "30", "0.5", "REJECT")
    attempt("2", "70", "2.0", "PASS")

    rework = {phase: (row["rework wall s"], row["rework $"]) for phase, row in tally.lost().items()}
    assert rework == {"green": (30, 0.5)}


def test_a_rejected_attempt_a_stop_threw_away_is_waste_and_not_rework_though_a_later_launch_finished_the_step(
        metrics_tally):
    tally = metrics_tally.Tally({}, False)

    def attempt(number, secs, dollars, word):
        leaf = {"step": "one", "phase": "green", "attempt": number, "actor": "developer"}
        tally.take({"event": "launch", **leaf})
        tally.take({"event": "exit", "status": "0", "secs": secs, **leaf})
        tally.take({"event": "usage", "total_cost_usd": dollars, **leaf})
        tally.take({"event": "verdict", "verdict": word, "step": "one", "phase": "green", "attempt": number})

    tally.take({"event": "conductor-start"})
    tally.take({"event": "step-start", "step": "one"})
    attempt("1", "30", "0.5", "REJECT")
    tally.take({"event": "stop", "mode": "now", "at": "unsettled"})
    tally.take({"event": "conductor-start"})
    tally.take({"event": "step-start", "step": "one"})
    attempt("2", "70", "2.0", "PASS")
    tally.take({"event": "step-done", "step": "one"})

    row = tally.lost()["green"]
    assert (row["waste wall s"], row["waste $"], row["rework wall s"], row["rework $"]) == (30, 0.5, 0, 0)


def test_an_attempt_with_two_reject_verdict_lines_in_one_launch_is_rework_once(metrics_tally):
    tally = metrics_tally.Tally({}, False)
    leaf = {"step": "one", "phase": "green", "attempt": "1", "actor": "developer"}

    tally.take({"event": "step-start", "step": "one"})
    tally.take({"event": "launch", **leaf})
    tally.take({"event": "exit", "status": "0", "secs": "30", **leaf})
    tally.take({"event": "usage", "total_cost_usd": "0.5", **leaf})
    for _ in range(2):
        tally.take({"event": "verdict", "verdict": "REJECT", "step": "one", "phase": "green", "attempt": "1"})

    rework = {phase: (row["rework wall s"], row["rework $"]) for phase, row in tally.lost().items()}
    assert rework == {"green": (30, 0.5)}


def test_green_rejects_add_appends_one_unrouted_row_per_reject_in_the_order_added():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()

    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})
    green.add("two", {"attempt": "3", "check": "scope", "reason": "extra file"})

    assert [tuple(row) for row in green.rows] == [
        ("one", "1", None, "tests", "red suite"),
        ("two", "3", None, "scope", "extra file"),
    ]


def test_green_rejects_add_of_a_line_with_no_attempt_gives_a_row_with_an_empty_attempt():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()

    green.add("one", {"check": "tests", "reason": "red suite"})

    assert [row[1] for row in green.rows] == [""]


def test_green_rejects_add_of_a_line_with_no_check_gives_a_row_with_an_empty_check():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()

    green.add("one", {"attempt": "1", "reason": "red suite"})

    assert [row[3] for row in green.rows] == [""]


def test_green_rejects_add_of_a_line_with_no_reason_gives_a_row_whose_reason_is_none():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()

    green.add("one", {"attempt": "1", "check": "tests"})

    assert [row[4] for row in green.rows] == [None]


def test_green_rejects_settle_of_a_revise_of_their_step_gives_both_rows_the_route_revise():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})
    green.add("one", {"attempt": "2", "check": "scope", "reason": "extra file"})

    green.settle("revise", "one", {"event": "revise", "step": "one", "phase": "green"})

    assert [row[2] for row in green.rows] == ["revise", "revise"]


def test_green_rejects_settle_of_a_revise_of_one_step_leaves_another_steps_route_none():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})
    green.add("two", {"attempt": "1", "check": "scope", "reason": "extra file"})

    green.settle("revise", "one", {"event": "revise", "step": "one", "phase": "green"})

    assert [(row[0], row[2]) for row in green.rows] == [("one", "revise"), ("two", None)]


def test_green_rejects_settle_of_a_launch_of_the_rejects_step_leaves_its_route_none():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})

    green.settle("launch", "one", {"event": "launch", "step": "one", "phase": "green"})

    assert [row[2] for row in green.rows] == [None]


def test_green_rejects_settle_of_a_bail_naming_a_third_step_gives_rejects_of_any_step_the_route_bail():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})
    green.add("two", {"attempt": "1", "check": "scope", "reason": "extra file"})

    green.settle("bail", "three", {"event": "bail", "step": "three", "phase": "green"})

    assert [(row[0], row[2]) for row in green.rows] == [("one", "bail"), ("two", "bail")]


def test_green_rejects_settle_of_a_reroute_with_a_kind_gives_the_reject_of_its_step_that_kind_as_the_route():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})

    green.settle("reroute", "one", {"event": "reroute", "step": "one", "kind": "test-defect"})

    assert [row[2] for row in green.rows] == ["test-defect"]


def test_green_rejects_settle_of_a_reroute_with_no_kind_gives_the_reject_of_its_step_an_empty_route():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})

    green.settle("reroute", "one", {"event": "reroute", "step": "one"})

    assert [row[2] for row in green.rows] == [""]


def test_green_rejects_settle_of_a_reroute_of_one_step_leaves_another_steps_route_none():
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})
    green.add("two", {"attempt": "1", "check": "scope", "reason": "extra file"})

    green.settle("reroute", "one", {"event": "reroute", "step": "one", "kind": "test-defect"})

    assert [(row[0], row[2]) for row in green.rows] == [("one", "test-defect"), ("two", None)]


@pytest.mark.parametrize("event, route", [("revise", "revise"), ("reroute", "")], ids=["revise", "reroute-no-kind"])
def test_green_rejects_settle_of_a_later_bail_keeps_the_route_already_given(event, route):
    green = importlib.import_module("veri.metrics_verdict_figures").GreenRejects()
    green.add("one", {"attempt": "1", "check": "tests", "reason": "red suite"})
    green.settle(event, "one", {"event": event, "step": "one"})

    green.settle("bail", "one", {"event": "bail", "step": "one"})

    assert [row[2] for row in green.rows] == [route]


def test_first_try_figures_counts_the_steps_of_each_phase_as_its_verified_steps():
    figures = importlib.import_module("veri.metrics_verdict_figures")
    first_verdicts = {("red", "one"): "REJECT", ("red", "two"): "REJECT", ("green", "one"): "REJECT"}

    tries = figures.first_try_figures(first_verdicts, {})

    assert tries == {"red": {"verified_steps": 2, "first_try_pass": 0, "revise_cycles": 0},
                     "green": {"verified_steps": 1, "first_try_pass": 0, "revise_cycles": 0}}


def test_first_try_figures_counts_as_first_try_pass_the_steps_whose_first_verdict_is_pass():
    figures = importlib.import_module("veri.metrics_verdict_figures")
    first_verdicts = {("red", "one"): "PASS", ("red", "two"): "REJECT", ("red", "three"): "PASS"}

    tries = figures.first_try_figures(first_verdicts, {})

    assert tries["red"]["first_try_pass"] == 2


def test_first_try_figures_gives_a_phase_with_verdicts_its_count_of_revise_cycles():
    figures = importlib.import_module("veri.metrics_verdict_figures")
    first_verdicts = {("red", "one"): "PASS"}

    tries = figures.first_try_figures(first_verdicts, collections.Counter({"red": 2}))

    assert tries["red"] == {"verified_steps": 1, "first_try_pass": 1, "revise_cycles": 2}


def test_first_try_figures_gives_a_phase_with_revise_cycles_and_no_verdict_a_row_of_its_own():
    figures = importlib.import_module("veri.metrics_verdict_figures")

    tries = figures.first_try_figures({}, collections.Counter({"red": 2}))

    assert tries == {"red": {"verified_steps": 0, "first_try_pass": 0, "revise_cycles": 2}}
