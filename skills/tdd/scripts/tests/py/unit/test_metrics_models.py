"""In-process cases for veri/metrics.py: the models answered and requested and the by-model tables."""
import importlib

import pytest
from metrics_support import (
    ONE_STEP,
    cells,
    conductor,
    cost,
    leaf,
    no_records_on_origin,  # noqa: F401
    render,
    table,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_the_answered_models_are_comma_split_deduplicated_sorted_and_blank_names_dropped(tmp_path, monkeypatch, capsys, metrics):
    usage = {"event": "usage", "step": "1", "phase": "red", "actor": "developer"}
    write_log(tmp_path, ONE_STEP + [dict(usage, attempt="1", model="zeta,alpha"),
                                    dict(usage, attempt="2", model="alpha"),
                                    dict(usage, attempt="3", model=",mid,")])
    monkeypatch.setenv("VERI_MODEL", "")
    monkeypatch.setenv("VERI_MODEL_DEVELOPER", "opus")
    monkeypatch.delenv("VERI_MODEL_VERIFIER", raising=False)
    monkeypatch.delenv("VERI_MODEL_REVISE", raising=False)
    monkeypatch.chdir(tmp_path)

    assert ("Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER opus, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, "
            "VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: alpha, mid, zeta.\n") in render(metrics, capsys)


def test_the_models_requested_line_lists_veri_model_revise_with_its_value_or_unset(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "usage", "step": "1", "phase": "red", "attempt": "1",
                                     "actor": "developer", "model": "opus"}])
    monkeypatch.chdir(tmp_path)

    def requested():
        line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))
        return line[len("Models requested: "):line.index(";")].split(", ")

    monkeypatch.setenv("VERI_MODEL_REVISE", "opus")
    assert "VERI_MODEL_REVISE opus" in requested()

    monkeypatch.delenv("VERI_MODEL_REVISE")
    assert "VERI_MODEL_REVISE unset" in requested()


def test_4012_the_models_requested_line_lists_veri_model_revise_green_with_its_value_or_unset(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "usage", "step": "1", "phase": "green", "attempt": "2",
                                     "actor": "developer", "model": "sonnet"}])
    monkeypatch.chdir(tmp_path)

    def requested():
        line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))
        return line[len("Models requested: "):line.index(";")].split(", ")

    monkeypatch.setenv("VERI_MODEL_REVISE_GREEN", "sonnet")
    with_knob = requested()
    monkeypatch.delenv("VERI_MODEL_REVISE_GREEN")
    assert (with_knob[-2], requested()[-2]) == ("VERI_MODEL_REVISE_GREEN sonnet", "VERI_MODEL_REVISE_GREEN unset")


def test_4013_the_models_requested_line_reads_veri_effort_verifier_off_the_verifiers_launch_events_not_the_environment(
        tmp_path, monkeypatch, capsys, metrics):
    usage = {"event": "usage", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier", "model": "sonnet"}
    launch = {"event": "launch", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier",
              "name": "verify-green", "cmd": "x", "model": "sonnet"}
    monkeypatch.chdir(tmp_path)

    def requested(events):
        write_log(tmp_path, ONE_STEP + events)
        line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))
        return line[len("Models requested: "):line.index(";")].split(", ")[-1]

    monkeypatch.setenv("VERI_EFFORT_VERIFIER", "high")
    assert [requested([launch, usage]), requested([dict(launch, effort="low"), usage]),
            requested([dict(launch, effort="low"), dict(launch, attempt="2", effort="max"), usage])] == [
        "VERI_EFFORT_VERIFIER unset", "VERI_EFFORT_VERIFIER low", "VERI_EFFORT_VERIFIER low,max"]


def test_4013_a_launch_event_whose_effort_is_not_a_string_is_skipped_and_the_models_requested_line_still_printed(
        tmp_path, monkeypatch, capsys, metrics):
    usage = {"event": "usage", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier", "model": "sonnet"}
    launch = {"event": "launch", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier",
              "name": "verify-green", "cmd": "x", "model": "sonnet"}
    write_log(tmp_path, ONE_STEP + [dict(launch, effort=5), dict(launch, attempt="2", effort=["low"]),
                                    dict(launch, attempt="3", effort="max"), usage])
    monkeypatch.chdir(tmp_path)

    line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))

    assert line[len("Models requested: "):line.index(";")].split(", ")[-1] == "VERI_EFFORT_VERIFIER max"


def test_main_renders_a_by_model_table_per_role_and_model_and_states_the_requested_model_knobs(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    columns = ["attempts", "PASS", "REJECT", "kills", "wall s", "API s", "turns",
               "input", "output", "cache read", "cache creation", "$"]

    def by_model(out):
        return {(row["role"], row["model"]): [row[c] for c in columns] for row in table(out, "#### By model")}

    def used(api_ms, model=None):
        return dict(cost(9, "0.5", [1000, 2000, 3000, 4000], api_ms), **({} if model is None else {"model": model}))

    opus, haiku, sonnet = "claude-opus-5-5", "claude-haiku-4-5-20251001", "claude-sonnet-5-5"
    for knob in ("VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(knob, raising=False)

    modeled = report("modeled", conductor("1", 9000, "step-start")
                     + leaf("1", 9010, "developer", "red", 1, 90, usage=used(70000, opus))
                     + leaf("1", 9110, "verifier", "red", 1, 20, usage=used(15000, haiku), verdict="PASS")
                     + leaf("1", 9200, "developer", "green", 1, 100, usage=used(80000, opus))
                     + leaf("1", 9310, "verifier", "green", 1, 20, usage=used(10000, haiku), verdict="REJECT")
                     + conductor("1", 9400, "usage", **used(5000, opus))
                     + conductor("1", 9400, "step-done"))
    assert by_model(modeled) == {
        ("developer", opus): ["2", "0", "0", "0", "190", "150", "18", "2000", "4000", "6000", "8000", "1.00"],
        ("verifier", haiku): ["2", "1", "1", "0", "40", "25", "18", "2000", "4000", "6000", "8000", "1.00"]}

    monkeypatch.setenv("VERI_MODEL", "")
    monkeypatch.setenv("VERI_MODEL_DEVELOPER", opus)
    monkeypatch.setenv("VERI_MODEL_VERIFIER", sonnet)
    knobbed = report("knobbed", conductor("1", 9000, "step-start")
                     + [dict(e, model=opus) if e["event"] == "launch" else e
                        for e in leaf("1", 9010, "developer", "red", 1, 90, usage=used(70000, opus))]
                     + [dict(e, model=sonnet) if e["event"] == "launch" else e
                        for e in leaf("1", 9110, "verifier", "red", 1, 20, usage=used(15000, haiku), verdict="PASS")]
                     + conductor("1", 9400, "step-done"))
    assert ("Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER %s, VERI_MODEL_VERIFIER %s, VERI_MODEL_REVISE unset, "
            "VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: %s, %s.\n" % (opus, sonnet, haiku, opus)) in knobbed.split("#### ")[0]

    unmodeled = report("unmodeled", conductor("1", 9000, "step-start")
                       + [dict(e, model="") if e["event"] == "launch" else e
                          for e in leaf("1", 9010, "developer", "red", 1, 90, usage=used(70000))]
                       + [dict(e, model="") if e["event"] == "launch" else e
                          for e in leaf("1", 9110, "verifier", "red", 1, 20, usage=used(15000), verdict="PASS")]
                       + conductor("1", 9400, "step-done"))
    assert "Models requested:" not in unmodeled
    assert {key: row[0] for key, row in by_model(unmodeled).items()} == {
        ("developer", "not recorded"): "1", ("verifier", "not recorded"): "1"}


def test_issue_2743_a_leaf_is_reported_at_the_dollars_its_usage_event_records_for_each_model_family_the_table_holds(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("s", 990, "step-start")
              + leaf("s", 1000, "developer", "red", 1, 100, usage=dict(cost(3, "110.25", (1, 1, 1, 1)), model="opus"))
              + leaf("s", 1200, "developer", "green", 1, 100,
                     usage=dict(cost(3, "32.20", (1, 1, 1, 1)), model="claude-opus-5-5"))
              + conductor("s", 1340, "step-done"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### By phase", ["$"]) == {"red": ["110.25"], "green": ["32.20"]}


def test_main_prints_the_adjudicate_leafs_cost_under_a_role_of_its_own_in_the_by_model_table(tmp_path, monkeypatch, capsys, metrics):
    opus = "claude-opus-5-5"
    spend = dict(cost(4, "0.75", [100, 200, 300, 400], 5000), model=opus)
    write_log(tmp_path, conductor("1", 100, "step-start")
              + leaf("1", 110, "adjudicator", "adjudicate", 1, 30, usage=spend)
              + conductor("1", 160, "step-done"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {(row["role"], row["model"]): row for row in table(out, "#### By model")}
    assert ("adjudicator", opus) in rows, sorted(rows)
    assert rows[("adjudicator", opus)]["$"].lstrip("$") == "0.75"


def named(name, events):
    return [dict(e, name=name) if e["event"] == "launch" else e for e in events]


def test_4012_revise_green_by_model_counts_each_models_leaves_and_the_first_green_verdict_of_the_step_after_each(
        tmp_path, monkeypatch, capsys, metrics):
    opus, sonnet = "claude-opus-5-5", "claude-sonnet-5-5"
    events = (conductor("1", 100, "step-start")
              + named("develop-green", leaf("1", 110, "developer", "green", 1, 10, usage=dict(model=sonnet)))
              + leaf("1", 130, "verifier", "green", 1, 10, verdict="REJECT")
              + named("revise-green", leaf("1", 150, "developer", "green", 2, 10, usage=dict(model=opus)))
              + leaf("1", 170, "verifier", "red", 9, 10, verdict="REJECT")
              + leaf("1", 190, "verifier", "green", 2, 10, verdict="PASS")
              + leaf("1", 210, "verifier", "green", 3, 10, verdict="REJECT")
              + conductor("1", 230, "step-done")
              + conductor("2", 300, "step-start")
              + named("revise-green", leaf("2", 310, "developer", "green", 1, 10, usage=dict(model=sonnet)))
              + leaf("2", 330, "verifier", "green", 1, 10, verdict="REJECT")
              + named("revise-green-2", leaf("2", 350, "developer", "green", 2, 10, usage=dict(model=sonnet)))
              + leaf("2", 370, "verifier", "green", 2, 10, verdict="PASS")
              + named("revise-green", leaf("2", 390, "developer", "green", 3, 10, usage=dict(model=opus)))
              + conductor("2", 410, "step-done"))
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### Revise-green, by model")

    assert rows == [{"model": opus, "leaves": "2", "PASS": "1", "REJECT": "0"},
                    {"model": sonnet, "leaves": "2", "PASS": "1", "REJECT": "1"}]


def test_4012_no_revise_green_by_model_section_when_no_revise_green_leaf_ran(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("1", 100, "step-start")
              + named("develop-green", leaf("1", 110, "developer", "green", 1, 10, usage=dict(model="opus")))
              + leaf("1", 130, "verifier", "green", 1, 10, verdict="PASS")
              + conductor("1", 150, "step-done"))
    monkeypatch.chdir(tmp_path)

    assert "Revise-green" not in render(metrics, capsys)
