import importlib
import json

import pytest
from test_metrics import render, write_log


@pytest.fixture
def journal(tmp_path, monkeypatch, capsys):
    metrics = importlib.import_module("veri.metrics")

    def read(events, *flags):
        write_log(tmp_path, events)
        monkeypatch.chdir(tmp_path)
        return render(metrics, capsys, ("108", *flags))

    return read


def verdict(step, phase, word, **more):
    return {"event": "verdict", "step": step, "phase": phase, "verdict": word, **more}


def green(step, reason, **more):
    return verdict(step, "green", "REJECT", reason=reason, **more)


def event(name, **more):
    return {"event": name, **more}


def green_section(out):
    lines = out.split("\n")
    at = lines.index("#### Green rejects") if "#### Green rejects" in lines else next(
        i for i, line in enumerate(lines) if line.startswith("Green rejects by route:"))
    end = next(i for i in range(at, len(lines)) if lines[i].startswith("Green rejects by route:"))
    end += 2 if lines[end + 1].startswith("Green rejects by check:") else 1
    return [line for line in lines[at:end]
            if line.startswith(("| ", "Green rejects by")) and not line.startswith("| ---")]


HEAD = "| step | attempt | route | check | reason |"


def rows(out):
    return [line for line in green_section(out) if line.startswith("| ") and line != HEAD]


def first_tries(out):
    keys = ("verified_steps", "first_try_pass", "revise_cycles")
    return {phase: tuple(row[key] for key in keys) for phase, row in json.loads(out)["phases"].items()}


def test_the_table_and_both_count_lines(journal):
    out = journal([green("1", "a|b", attempt="1", check="3"),
                   event("revise", step="1", phase="green"),
                   green("1", "c", attempt="2", check="1"),
                   event("reroute", step="1", kind="wrong-test"),
                   green("2", None, attempt="1"),
                   verdict("3", "red", "REJECT"),
                   verdict("3", "green", "PASS")])

    assert green_section(out) == [HEAD,
                                  "| 1 | 1 | revise | 3 | a\\|b |",
                                  "| 1 | 2 | wrong-test | 1 | c |",
                                  "| 2 | 1 | none |  | unknown |",
                                  "Green rejects by route: none 1, revise 1, wrong-test 1",
                                  "Green rejects by check: 1 1, 3 1, unnamed 1"]


def test_no_green_reject_prints_no_table_and_no_check_line(journal):
    out = journal([verdict("1", "green", "PASS"), event("bail", step="1")])

    assert ("#### Green rejects" in out, green_section(out)) == (False, ["Green rejects by route: none"])


@pytest.mark.parametrize("other", [event("revise", step="2", phase="green"), event("reroute", step="2", kind="k"),
                                   event("revise", phase="green"), event("retry", step="1"),
                                   event("stop", step="1")],
                         ids=["revise of another step", "reroute of another step", "revise of no step",
                              "another event of the step", "stop"])
def test_an_event_that_gives_no_route(journal, other):
    out = journal([green("1", "a", attempt="1"), other])

    assert rows(out) == ["| 1 | 1 | none |  | a |"]


@pytest.mark.parametrize("given, route", [
    (event("revise", step="1", phase="red"), "revise"),
    (event("reroute", step="1", kind="wrong-test"), "wrong-test"),
    (event("reroute", step="1"), ""),
    (event("reroute", step="1", kind=""), ""),
    (event("bail", step="9"), "bail"),
    (event("bail"), "bail")],
    ids=["revise", "reroute", "reroute with no kind", "empty kind", "bail of another step", "bail of no step"])
def test_the_first_route_stands_through_a_later_bail(journal, given, route):
    out = journal([green("1", "a", attempt="1"), given, event("bail")])

    assert rows(out) == ["| 1 | 1 | %s |  | a |" % route]


def test_one_event_routes_every_waiting_reject_past_those_already_routed(journal):
    out = journal([green("1", "a", attempt="1"), event("revise", step="1"),
                   green("2", "b", attempt="1"), green("2", "c", attempt="2"),
                   event("reroute", step="2", kind="k"),
                   green("3", "d", attempt="1"), green("4", "e", attempt="1"),
                   event("bail")])

    assert rows(out) == ["| 1 | 1 | revise |  | a |", "| 2 | 1 | k |  | b |", "| 2 | 2 | k |  | c |",
                         "| 3 | 1 | bail |  | d |", "| 4 | 1 | bail |  | e |"]


def test_a_green_reject_with_no_attempt_check_or_reason(journal):
    out = journal([verdict("1", "green", "REJECT")])

    assert green_section(out)[1:] == ["| 1 |  | none |  | unknown |", "Green rejects by route: none 1",
                                      "Green rejects by check: unnamed 1"]


def test_first_try_figures_of_each_phase(journal):
    out = journal([verdict("1", "red", "REJECT"), verdict("1", "red", "PASS"),
                   verdict("2", "red", "PASS"), verdict("2", "red", "REJECT"),
                   verdict("3", "red", "PASS"),
                   verdict("1", "green", "REJECT"),
                   event("revise", step="1", phase="green"), event("revise", step="2", phase="green"),
                   event("revise", phase="green"), event("revise", step="1"),
                   verdict("1", "pin", "PASS")], "--json")

    assert first_tries(out) == {"red": (3, 2, 0), "green": (1, 0, 3), "pin": (1, 1, 0)}


def test_a_phase_launched_and_revised_with_no_verdict_carries_its_revise_cycles(journal):
    out = journal([event("launch", step="1", phase="red", attempt="1"),
                   event("revise", step="1", phase="red"), event("revise", step="1", phase="red"),
                   event("launch", step="1", phase="green", attempt="1")], "--json")

    assert first_tries(out) == {"red": (0, 0, 2), "green": (0, 0, 0)}


def test_a_phase_with_only_revise_events_has_no_phase_entry(journal):
    out = journal([event("revise", step="1", phase="red")], "--json")

    assert first_tries(out) == {}
