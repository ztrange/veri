"""In-process cases for the flake verb of veri/suite_red_resume.py."""
import importlib
import json


def test_flake_at_resume_writes_one_suite_flake_event_naming_each_red_file_and_exits_0_2906(run_cli, events, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    (tmp_path / ".git").mkdir()
    red = tmp_path / "red"
    red.write_text("backend/a.test.ts — FAIL a\nscripts/b.test.mjs\n")
    alone = tmp_path / "alone-red"
    alone.write_text("none\n")

    code, _, _ = run_cli(module, ["flake", "resume", str(red), str(alone)], cwd=tmp_path)

    flakes = [e for e in events.records(tmp_path) if e["event"] == "suite-flake"]
    assert code == 0 and len(flakes) == 1
    assert "at=resume" in flakes[0].values() or flakes[0].get("at") == "resume"
    assert "backend/a.test.ts" in json.dumps(flakes[0]) and "scripts/b.test.mjs" in json.dumps(flakes[0])


def test_flake_at_suite_repair_writes_one_suite_flake_event_carrying_that_call_site_and_naming_each_red_file_2906(run_cli, events, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    (tmp_path / ".git").mkdir()
    red = tmp_path / "red"
    red.write_text("src/c.test.tsx — FAIL c\nscripts/d.test.mjs\n")
    alone = tmp_path / "alone-red"
    alone.write_text("none\n")

    code, _, _ = run_cli(module, ["flake", "suite-repair", str(red), str(alone)], cwd=tmp_path)

    flakes = [e for e in events.records(tmp_path) if e["event"] == "suite-flake"]
    assert code == 0 and len(flakes) == 1
    assert "at=suite-repair" in flakes[0].values() or flakes[0].get("at") == "suite-repair"
    assert "src/c.test.tsx" in json.dumps(flakes[0]) and "scripts/d.test.mjs" in json.dumps(flakes[0])


def test_flake_with_a_file_still_red_alone_exits_1_names_it_on_stderr_and_writes_no_event_2906(run_cli, events, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    (tmp_path / ".git").mkdir()
    red = tmp_path / "red"
    red.write_text("backend/a.test.ts — FAIL a\nscripts/b.test.mjs\n")
    alone = tmp_path / "alone-red"
    alone.write_text("scripts/b.test.mjs\n")

    code, _, err = run_cli(module, ["flake", "resume", str(red), str(alone)], cwd=tmp_path)

    flakes = [e for e in events.records(tmp_path) if e["event"] == "suite-flake"]
    assert code == 1 and flakes == []
    assert "scripts/b.test.mjs" in err and "backend/a.test.ts" not in err


def test_flake_with_a_red_file_naming_no_test_file_exits_1_and_writes_no_event_2906(run_cli, events, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    (tmp_path / ".git").mkdir()
    red = tmp_path / "red"
    red.write_text("")
    alone = tmp_path / "alone-red"
    alone.write_text("none\n")

    code, _, _ = run_cli(module, ["flake", "resume", str(red), str(alone)], cwd=tmp_path)

    flakes = [e for e in events.records(tmp_path) if e["event"] == "suite-flake"]
    assert code == 1 and flakes == []


def test_flake_with_the_wrong_argument_count_exits_2_and_its_usage_line_names_flake_2946(run_cli):
    module = importlib.import_module("veri.suite_red_resume")

    code, out, err = run_cli(module, ["flake", "only-one-arg"])

    assert (code, out) == (2, "")
    assert "suite-red-resume.sh flake" in err


def test_5252_flake_returns_the_exit_code_of_the_suite_flake_event_write_when_it_fails(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("backend/a.test.ts — FAIL a\n")
    alone = tmp_path / "alone-red"
    alone.write_text("none\n")
    monkeypatch.setattr(module.event, "append_at", lambda place, name, pairs: 2)

    code, _, _ = run_cli(module, ["flake", "resume", str(red), str(alone)], cwd=tmp_path)

    assert code == 2
