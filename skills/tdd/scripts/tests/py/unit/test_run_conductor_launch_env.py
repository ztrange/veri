"""In-process cases for veri/run_conductor.py, the module run-conductor.sh is a shim over."""
import importlib


def fake_the_boundaries(run_conductor, tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(run_conductor.event, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(importlib.import_module("run_mirror"), "state_labels", lambda event, issue: None)
    monkeypatch.setattr(run_conductor.github, "gh_issue_view", lambda issue, field: "")
    monkeypatch.setattr(run_conductor, "prompt", lambda base, issue, commit: b"prompt")
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "prompt", lambda base, issue, commit: b"prompt")
    monkeypatch.setattr(run_conductor, "sweep_dead_runs", lambda run_state: None)
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "sweep_dead_runs", lambda run_state: None)
    fake_processes.answers({}, default=(0, "", ""))


def test_3402_a_launch_with_veri_refactor_budget_18_leaves_a_record_under_dot_tdd_holding_veri_refactor_budget_18(tmp_path, monkeypatch, fake_processes):
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.setenv("VERI_REFACTOR_BUDGET", "18")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "SKILL.md").write_text("skill\n")
    for module, name, fake in (
            (importlib.import_module("event"), "toplevel", lambda: str(tmp_path)),
            (importlib.import_module("run_mirror"), "state_labels", lambda event, issue: None),
            (importlib.import_module("github"), "gh_issue_view", lambda issue, field: "")):
        monkeypatch.setattr(module, name, fake)
    fake_processes.answers({}, default=(0, "", ""))

    code = run_conductor.launch(str(tmp_path), "7", None)

    records = [p.read_text() for p in (tmp_path / ".tdd").rglob("*") if p.is_file()]
    assert (code, any("VERI_REFACTOR_BUDGET=18" in r.splitlines() for r in records)) == (0, True)


def test_3402_the_launch_record_holds_veri_variables_and_no_other_variable_of_the_launching_environment(tmp_path, monkeypatch, fake_processes):
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.setenv("VERI_REFACTOR_BUDGET", "18")
    monkeypatch.setenv("NOT_VERI_MARKER_3402", "leaked")
    fake_the_boundaries(run_conductor, tmp_path, monkeypatch, fake_processes)

    code = run_conductor.launch(str(tmp_path), "7", None)

    lines = [line for p in (tmp_path / ".tdd").rglob("issue-7-launch-env") for line in p.read_text().splitlines()]
    assert (code, "VERI_REFACTOR_BUDGET=18" in lines, [line for line in lines if not line.startswith("VERI_")]) == (0, True, [])


def test_3402_the_launch_record_excludes_veri_new_skill_and_keeps_another_veri_knob(tmp_path, monkeypatch, fake_processes):
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.setenv("VERI_NEW_SKILL", "1")
    monkeypatch.setenv("VERI_REFACTOR_BUDGET", "18")
    fake_the_boundaries(run_conductor, tmp_path, monkeypatch, fake_processes)

    code = run_conductor.launch(str(tmp_path), "7", None)

    lines = [line for p in (tmp_path / ".tdd").rglob("issue-7-launch-env") for line in p.read_text().splitlines()]
    assert (code, "VERI_REFACTOR_BUDGET=18" in lines, [line for line in lines if line.startswith("VERI_NEW_SKILL")]) == (0, True, [])
