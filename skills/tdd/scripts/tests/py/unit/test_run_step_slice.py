"""In-process cases for veri/run_step.py: the time slice that stops a call between stages (#5415)."""
import importlib
import os

import pytest
from run_step_support import STAGES, Stages, make_step


@pytest.fixture
def step(monkeypatch, run_cli, tmp_path):
    return make_step(monkeypatch, run_cli, tmp_path)


def test_5415_an_elapsed_slice_after_a_stage_stops_with_3_on_waiting_on_the_next_stage_never_calling_it(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Slow(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "1")

    code, out, err, stages = step(stages=Slow())

    assert code == 3, err
    assert out.splitlines()[-1] == "waiting on green-half"
    assert stages.names() == ["red-half.sh"]


def test_5415_an_elapsed_slice_when_the_last_stage_finishes_ends_as_an_unelapsed_call_does_on_step_closes_next_line(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class SlowClose(Stages):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "step-close.sh":
                now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "1")

    code, out, err, stages = step(stages=SlowClose())

    assert code == 0, err
    assert out.splitlines()[-1] == "next=cycle"
    assert "waiting on" not in out
    assert stages.names() == list(STAGES)


def test_5415_a_bare_recall_after_the_slice_exit_3_resumes_at_the_stage_it_named_never_at_red_half(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Slow(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "1")
    first_code, first_out, _, _ = step(stages=Slow())

    code, out, err, stages = step(stages=Stages(), argv=("12",))

    assert first_code == 3
    assert first_out.splitlines()[-1] == "waiting on green-half"
    assert stages.names()[0] == "green-half.sh"
    assert "red-half.sh" not in stages.names()


@pytest.mark.parametrize("raw", ["0", "abc"])
def test_5415_a_slice_that_is_not_a_whole_number_of_1_or_more_is_exit_2_naming_it_calling_no_stage(
        step, monkeypatch, raw):
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", raw)

    code, out, err, stages = step()

    assert code == 2
    assert "VERI_RUN_STEP_SLICE" in err
    assert stages.names() == []


def test_5415_a_slice_larger_than_the_elapsed_time_is_honoured_and_stops_no_stage(step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Slow(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "60000")

    code, out, err, stages = step(stages=Slow())

    assert code == 0, err
    assert "waiting on" not in out
    assert stages.names() == list(STAGES)


@pytest.mark.parametrize("jump, stops", [(1019.0, False), (1020.0, True)])
def test_5415_an_unset_slice_defaults_to_1020_seconds(step, monkeypatch, jump, stops):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Jump(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += jump if os.path.basename(name) == "red-half.sh" else 0.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.delenv("VERI_RUN_STEP_SLICE", raising=False)

    code, out, err, stages = step(stages=Jump())

    assert (code, out.splitlines()[-1] == "waiting on green-half") == ((3, True) if stops else (0, False)), (out, err)
