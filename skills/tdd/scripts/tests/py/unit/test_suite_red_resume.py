"""In-process cases for veri/suite_red_resume.py, the module suite-red-resume.sh is a shim over."""
import importlib
import json

import pytest


def test_check_lets_a_resume_after_a_suite_red_bail_go_on_unless_a_suite_is_red_on_the_default_branch_too_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7-ledger.md"
    ledger.write_text("- [ ] step\n")
    events = [{"ts": 1, "issue": "7", "event": "bail", "cause": "suite-red", "phase": ""}]
    (tmp_path / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py — FAIL a\ntest_b.py\n")
    default = tmp_path / "default-red"
    default.write_text("test_c.py — FAIL c\n")
    overlap = tmp_path / "default-overlap"
    overlap.write_text("test_b.py — FAIL other text\n")

    clean = run_cli(module, ["check", str(ledger), str(branch), str(default)])
    shared = run_cli(module, ["check", str(ledger), str(branch), str(overlap)])

    assert clean == (0, "test_a.py — FAIL a\ntest_b.py\n", "")
    assert shared[0] == 1 and "test_b.py" in shared[2] and "test_a.py" not in shared[2]


def test_check_exits_2_on_bad_usage_or_an_unreadable_file_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7-ledger.md"
    ledger.write_text("- [ ] step\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py — FAIL a\n")
    default = tmp_path / "default-red"
    default.write_text("none\n")
    events = tmp_path / "events.jsonl"

    events.write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    unreadable = run_cli(module, ["check", str(ledger), str(tmp_path / "missing"), str(default)])
    no_args = run_cli(module, [])
    default.write_text("")
    empty_default = run_cli(module, ["check", str(ledger), str(branch), str(default)])
    missing_default = run_cli(module, ["check", str(ledger), str(branch), str(tmp_path / "no-default")])
    default.write_text("none\n")
    none_default = run_cli(module, ["check", str(ledger), str(branch), str(default)])

    assert empty_default[0] == 2 and empty_default[1] == "" and str(default) in empty_default[2]
    assert missing_default[0] == 2 and missing_default[1] == "" and str(tmp_path / "no-default") in missing_default[2]
    assert none_default == (0, "test_a.py — FAIL a\n", "")
    assert unreadable[0] == 2 and unreadable[1] == ""
    assert no_args[0] == 2 and "usage" in no_args[2]


def test_check_names_an_unreadable_branch_red_file_and_exits_2_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7-ledger.md"
    ledger.write_text("- [ ] step\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py — FAIL a\n")
    default = tmp_path / "default-red"
    default.write_text("none\n")

    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    unreadable = run_cli(module, ["check", str(ledger), str(tmp_path / "missing"), str(default)])

    assert unreadable[0] == 2 and unreadable[1] == "" and str(tmp_path / "missing") in unreadable[2]

def test_insert_adds_one_suite_repair_step_before_the_first_unchecked_step_through_add_ledger_step_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] b ⟦criterion 2⟧\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py — FAIL a\ntest_b.py\n")
    step = "- [ ] fix the full-suite failure: test_a.py — FAIL a; test_b.py ⟦suite-repair⟧ ⟦criterion 2⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text().split("\n")[2:6] == ["- [x] a ⟦criterion 1⟧", step, "- [ ] b ⟦criterion 2⟧", "- [ ] c ⟦criterion 3⟧"]
    assert (tmp_path / "issue-7-added.md").read_text() == step + "\n"
    logged = [json.loads(line) for line in (tmp_path / "events.jsonl").read_text().splitlines()]
    assert [e["step"] for e in logged if e["event"] == "step-added"] == [step]


def test_insert_with_no_unchecked_step_adds_the_suite_repair_step_after_the_last_done_step_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [x] b ⟦criterion 2⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py\n")
    step = "- [ ] fix the full-suite failure: test_a.py ⟦suite-repair⟧ ⟦criterion 2⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text().split("\n")[2:5] == ["- [x] a ⟦criterion 1⟧", "- [x] b ⟦criterion 2⟧", step]
    assert (tmp_path / "issue-7-added.md").read_text() == step + "\n"
    logged = [json.loads(line) for line in (tmp_path / "events.jsonl").read_text().splitlines()]
    assert [e["step"] for e in logged if e["event"] == "step-added"] == [step]


def test_check_on_an_empty_branch_red_file_exits_2_naming_that_file_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7-ledger.md"
    ledger.write_text("- [ ] step\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("")
    default = tmp_path / "default-red"
    default.write_text("test_c.py — FAIL c\n")

    code, out, err = run_cli(module, ["check", str(ledger), str(branch), str(default)])

    assert (code, out) == (2, "")
    assert str(branch) in err


def test_insert_on_an_empty_or_unreadable_branch_red_file_exits_2_naming_it_and_adds_no_step_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] b ⟦criterion 2⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    (tmp_path / "issue-7-added.md").write_text("- [ ] earlier ⟦suite-repair⟧\n")
    before = (ledger.read_bytes(), (tmp_path / "issue-7-added.md").read_bytes())
    empty = tmp_path / "branch-red"
    empty.write_text("")
    missing = tmp_path / "no-such-branch-red"

    for branch in (empty, missing):
        code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

        assert code == 2
        assert str(branch) in err
        assert (ledger.read_bytes(), (tmp_path / "issue-7-added.md").read_bytes()) == before


def test_check_with_an_empty_branch_red_file_and_an_unreadable_default_red_file_exits_2_naming_the_branch_file_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7-ledger.md"
    ledger.write_text("- [ ] step\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("")
    missing = tmp_path / "no-such-default-red"

    code, out, err = run_cli(module, ["check", str(ledger), str(branch), str(missing)])

    assert (code, out) == (2, "")
    assert str(branch) in err
    assert str(missing) not in err


def test_check_on_an_empty_or_unreadable_default_red_file_exits_2_naming_it_while_none_means_no_suite_red_2226(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7-ledger.md"
    ledger.write_text("- [ ] step\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py — FAIL a\n")
    empty = tmp_path / "default-empty"
    empty.write_text("")
    none = tmp_path / "default-none"
    none.write_text("none\n")
    missing = tmp_path / "no-such-default-red"

    for default in (empty, missing):
        code, out, err = run_cli(module, ["check", str(ledger), str(branch), str(default)])

        assert (code, out) == (2, "")
        assert str(default) in err
    assert run_cli(module, ["check", str(ledger), str(branch), str(none)]) == (0, "test_a.py — FAIL a\n", "")


def test_usage_names_the_insert_verb_beside_check_on_stderr_with_exit_2_for_no_arguments_or_an_unknown_verb_2226(run_cli):
    module = importlib.import_module("veri.suite_red_resume")

    for argv in ([], ["bogus", "a", "b"]):
        code, out, err = run_cli(module, argv)

        assert (code, out) == (2, "")
        assert "suite-red-resume.sh check <ledger-file> <branch-red-file> <default-red-file>" in err
        assert "suite-red-resume.sh insert <ledger-file> <branch-red-file>" in err


def test_check_goes_on_whatever_the_last_bail_was_when_every_branch_red_suite_is_green_on_the_default_branch_2470(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py — FAIL a\n")
    default = tmp_path / "default-red"
    default.write_text("test_c.py — FAIL c\n")
    outcomes = {}
    for name, events in {
        "revise-exhausted": [{"ts": 1, "issue": "7", "event": "bail", "cause": "revise-exhausted", "phase": ""}],
        "no-bail": [{"ts": 1, "issue": "7", "event": "start"}],
        "no-log": None,
    }.items():
        run = tmp_path / name
        run.mkdir()
        ledger = run / "issue-7-ledger.md"
        ledger.write_text("- [ ] step\n")
        if events is not None:
            (run / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
        outcomes[name] = run_cli(module, ["check", str(ledger), str(branch), str(default)])

    assert outcomes == {name: (0, "test_a.py — FAIL a\n", "") for name in outcomes}


def test_check_still_refuses_naming_each_suite_red_on_the_default_branch_too_after_a_revise_exhausted_bail_2470(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7-ledger.md"
    ledger.write_text("- [ ] step\n")
    events = [{"ts": 1, "issue": "7", "event": "bail", "cause": "revise-exhausted", "phase": ""}]
    (tmp_path / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    branch = tmp_path / "branch-red"
    branch.write_text("test_a.py — FAIL a\ntest_b.py\ntest_d.py\n")
    default = tmp_path / "default-red"
    default.write_text("test_b.py — FAIL b\ntest_d.py — FAIL d\n")

    code, out, err = run_cli(module, ["check", str(ledger), str(branch), str(default)])

    assert (code, out) == (1, "")
    assert "test_b.py" in err and "test_d.py" in err and "test_a.py" not in err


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


def test_insert_adds_no_suite_repair_step_when_the_red_is_only_a_stale_grade_of_the_unit_the_first_unchecked_skill_edit_step_names_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ regrade `{unit}` against SC48\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert (code, ledger.read_text()) == (0, text)


def test_insert_still_adds_the_suite_repair_step_before_the_skill_edit_step_when_a_branch_red_suite_is_red_for_another_reason_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    skill_edit = f"- [ ] ⟦skill-edit⟧ regrade `{unit}` against SC48"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{skill_edit}\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:2] == [step, skill_edit]


def test_insert_still_adds_the_suite_repair_step_when_the_stale_graded_unit_has_no_pending_skill_edit_step_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [x] ⟦skill-edit⟧ regrade `{unit}` against SC48\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_prd_016_short_names.py ⟦suite-repair⟧ ⟦criterion 3⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][0] == step


def test_insert_still_adds_the_suite_repair_step_when_the_first_unchecked_skill_edit_step_names_a_different_unit_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    stale = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", stale)], []))
    ledger = tmp_path / "issue-7.md"
    skill_edit = "- [ ] ⟦skill-edit⟧ regrade `skills/tdd/RESUME.md` against RS28"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{skill_edit}\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_prd_016_short_names.py ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:2] == [step, skill_edit]


def test_flake_with_the_wrong_argument_count_exits_2_and_its_usage_line_names_flake_2946(run_cli):
    module = importlib.import_module("veri.suite_red_resume")

    code, out, err = run_cli(module, ["flake", "only-one-arg"])

    assert (code, out) == (2, "")
    assert "suite-red-resume.sh flake" in err


def test_usage_names_flake_beside_check_and_insert_each_with_its_arguments_for_a_no_argument_call_2946(run_cli):
    module = importlib.import_module("veri.suite_red_resume")

    code, out, err = run_cli(module, [])

    assert (code, out) == (2, "")
    assert "suite-red-resume.sh check <ledger-file> <branch-red-file> <default-red-file>" in err
    assert "suite-red-resume.sh insert <ledger-file> <branch-red-file>" in err
    assert "suite-red-resume.sh flake <at> <red-file> <alone-red-file>" in err
    assert "suite-red-resume.sh rebased-tip <ledger-file> <red-file> <pre-rebase-sha>" in err


def test_insert_with_a_red_naming_a_case_no_graded_unit_pins_alongside_cases_that_do_adds_the_suite_repair_step_and_no_skill_edit_step_3009(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py — FAIL SCRIPTS.md synopsis\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py — FAIL SCRIPTS.md synopsis; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧ ⟦criterion 1⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")] == [step]
    assert "⟦skill-edit⟧" not in ledger.read_text()


def test_insert_with_a_red_whose_every_case_pins_one_graded_unit_adds_one_skill_edit_step_naming_it_and_no_suite_repair_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {unit} synopsis\ntest_prd_016_short_names.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    unchecked = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0
    assert len(unchecked) == 1 and "⟦skill-edit⟧" in unchecked[0] and f"`{unit}`" in unchecked[0]
    assert "⟦suite-repair⟧" not in ledger.read_text()


def test_insert_with_a_red_pinned_by_two_listed_units_at_once_adds_one_skill_edit_step_naming_one_of_them_and_no_suite_repair_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SCRIPTS.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {units[0]} and {units[1]} agree\ntest_prd_016_short_names.py — FAIL {units[0]} and {units[1]} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    unchecked = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0
    assert len(unchecked) == 1 and "⟦skill-edit⟧" in unchecked[0]
    assert any(f"`{u}`" in unchecked[0] for u in units)
    assert "⟦suite-repair⟧" not in ledger.read_text()



def test_insert_with_graded_reds_where_only_one_names_the_stale_unit_adds_the_suite_repair_step_and_no_skill_edit_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {unit} synopsis\ntest_prd_016_short_names.py — FAIL some other reason\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    unchecked = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0
    assert len(unchecked) == 1 and "⟦suite-repair⟧" in unchecked[0]
    assert "⟦skill-edit⟧" not in ledger.read_text()

def test_insert_after_a_done_repair_skill_edit_step_with_a_red_naming_a_case_no_graded_unit_pins_exits_1_and_adds_no_suite_repair_step_3009(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure by editing `skills/tdd/SCRIPTS.md`: test_prd_015_prose_signed.py — FAIL synopsis ⟦skill-edit⟧\n"
    )
    before = ledger.read_text()
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_unrelated_parser.py — FAIL parser broke\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 1
    assert "⟦suite-repair⟧" not in ledger.read_text()
    assert ledger.read_text() == before


def test_insert_after_a_done_repair_skill_edit_step_with_a_second_red_pinning_that_same_graded_unit_exits_1_and_adds_no_second_skill_edit_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        f"- [x] fix the full-suite failure by editing `{unit}`: test_prd_015_prose_signed.py — FAIL {unit} synopsis ⟦skill-edit⟧\n"
    )
    before = ledger.read_text()
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_016_short_names.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 1
    assert ledger.read_text().count("⟦skill-edit⟧") == 1
    assert ledger.read_text() == before


def test_insert_appends_a_step_that_ledger_steps_has_mark_skill_edit_finds_so_graded_changed_does_not_bail_it_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {unit} synopsis\n")

    run_cli(module, ["insert", str(ledger), str(branch)])
    steps = importlib.import_module("veri.ledger_steps")
    monkeypatch.setattr(steps, "read_ledger_stdin", lambda: ledger.read_text())
    code, _, _ = run_cli(steps, ["has-mark", "skill-edit"])

    assert code == 0


def test_usage_names_the_test_only_verb_beside_the_others_with_its_arguments_for_a_no_argument_call_3113(run_cli):
    module = importlib.import_module("veri.suite_red_resume")

    code, out, err = run_cli(module, [])

    assert (code, out) == (2, "")
    assert "suite-red-resume.sh test-only <base-sha> <alone-cmd> <suite>..." in err


def test_the_test_only_exit_0_branch_in_suite_repair_md_ticks_the_step_with_a_ledger_and_a_step_title_3113():
    import pathlib
    import re

    skill = (pathlib.Path(__file__).resolve().parents[4] / "SUITE-REPAIR.md").read_text()
    branch = skill.split("suite-red-resume.sh test-only", 1)[1].split("**Exit 1:**", 1)[0]

    tick = re.search(r"\$S/tick-ledger\.sh([^\n]*)", branch).group(1)

    assert '.tdd/issue-<n>.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"' in tick, tick


def test_insert_with_a_red_from_suites_outside_the_grade_suites_naming_one_listed_unit_adds_a_skill_edit_step_and_a_red_naming_none_keeps_the_suite_repair_step_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    named = tmp_path / "issue-7.md"
    named.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    unnamed = tmp_path / "issue-8.md"
    unnamed.write_text("# Plan for #8\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_other_a.py — FAIL `{unit}` synopsis\ntest_other_b.py — FAIL {unit} name\n")
    stray = tmp_path / "stray-red"
    stray.write_text(f"test_other_a.py — FAIL {unit} synopsis\ntest_other_b.py — FAIL parser broke\n")

    named_code, _, _ = run_cli(module, ["insert", str(named), str(branch)])
    unnamed_code, _, _ = run_cli(module, ["insert", str(unnamed), str(stray)])

    named_steps = [line for line in named.read_text().split("\n") if line.startswith("- [ ]")]
    unnamed_steps = [line for line in unnamed.read_text().split("\n") if line.startswith("- [ ]")]
    assert named_code == 0 and len(named_steps) == 1
    assert named_steps[0].startswith(f"- [ ] fix the full-suite failure by editing `{unit}`: ")
    assert "⟦skill-edit⟧" in named_steps[0] and "⟦suite-repair⟧" not in named.read_text()
    assert unnamed_code == 0 and len(unnamed_steps) == 1 and "⟦suite-repair⟧" in unnamed_steps[0]
    assert "⟦skill-edit⟧" not in unnamed.read_text()


def test_insert_with_reds_outside_the_grade_suites_naming_two_different_listed_units_across_the_reds_adds_the_suite_repair_step_and_no_skill_edit_step_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SCRIPTS.md", "skills/tdd/SKILL.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_other_a.py — FAIL `{units[0]}` synopsis\ntest_other_b.py — FAIL {units[1]} sentence\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1 and "⟦suite-repair⟧" in steps[0]
    assert "⟦skill-edit⟧" not in ledger.read_text()


def test_insert_with_reds_outside_the_grade_suites_all_naming_one_listed_unit_while_the_first_unchecked_step_is_a_skill_edit_step_naming_it_adds_no_step_and_leaves_the_ledger_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] fix the full-suite failure by editing `{unit}`: test_other_a.py — FAIL {unit} synopsis ⟦skill-edit⟧\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_other_a.py — FAIL `{unit}` synopsis\ntest_other_b.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text


def test_insert_with_reds_outside_the_grade_suites_not_naming_the_listed_unit_of_the_first_unchecked_skill_edit_step_adds_the_suite_repair_step_before_it_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    ledger = tmp_path / "issue-7.md"
    skill_edit = f"- [ ] fix the full-suite failure by editing `{unit}`: test_older.py — FAIL {unit} synopsis ⟦skill-edit⟧"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{skill_edit}\n- [ ] c ⟦criterion 3⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_other_a.py — FAIL parser broke\ntest_other_b.py — FAIL lexer broke\n")
    step = "- [ ] fix the full-suite failure: test_other_a.py — FAIL parser broke; test_other_b.py — FAIL lexer broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:2] == [step, skill_edit]


def test_insert_with_a_red_mixing_a_grade_suite_with_an_outside_suite_both_naming_one_listed_unit_adds_the_suite_repair_step_and_no_skill_edit_step_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL `{unit}` synopsis\ntest_other_b.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1 and "⟦suite-repair⟧" in steps[0]
    assert "⟦skill-edit⟧" not in ledger.read_text().replace("⟦suite-repair⟧", "")


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_the_one_stale_graded_unit_is_named_by_the_first_unchecked_skill_edit_step_3306(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SUITE-REPAIR.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{unit}`\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text


def test_insert_still_adds_the_suite_repair_step_before_two_pending_skill_edit_steps_when_a_branch_red_suite_beside_the_graded_ones_is_red_for_another_reason_3306(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    first = f"- [ ] ⟦skill-edit⟧ sign `{units[0]}`"
    second = f"- [ ] ⟦skill-edit⟧ sign `{units[1]}`"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{first}\n{second}\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_016_short_names.py\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_016_short_names.py; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:3] == [step, first, second]


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_two_consecutive_pending_skill_edit_steps_together_name_the_two_stale_graded_units_3306(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text


def test_insert_still_adds_the_suite_repair_step_before_the_first_of_two_separated_pending_skill_edit_steps_when_a_branch_red_suite_is_red_for_another_reason_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    first = f"- [ ] ⟦skill-edit⟧ sign `{units[0]}`"
    middle = "- [ ] b ⟦criterion 2⟧"
    second = f"- [ ] ⟦skill-edit⟧ sign `{units[1]}`"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{first}\n{middle}\n{second}\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_prd_016_short_names.py; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")] == [step, first, middle, second]


def test_insert_adds_no_step_and_exits_2_naming_both_skill_edit_steps_and_reorder_ledger_steps_when_a_plain_step_separates_the_two_stale_graded_units_steps_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] b ⟦criterion 2⟧\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))
    assert code == 2
    lines = err.strip().splitlines()
    assert len(lines) == 1
    assert all(unit in lines[0] for unit in units)
    assert "reorder-ledger-steps.sh" in lines[0]


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_two_adjacent_pending_skill_edit_steps_together_explain_a_red_of_both_stale_graded_suites_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n- [ ] b ⟦criterion 2⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))


def test_rebased_tip_returns_insert_exit_2_unchanged_and_writes_no_rebase_lease_when_a_plain_step_separates_the_two_stale_graded_units_steps_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] b ⟦criterion 2⟧\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, err = run_cli(module, ["rebased-tip", str(ledger), str(branch), "abc1234"])

    assert code == 2
    assert "reorder-ledger-steps.sh" in err
    assert ledger.read_text() == text
    assert not (tmp_path / "rebase-lease").exists()


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_the_branch_red_lists_the_stale_graded_suites_by_full_path_and_two_adjacent_skill_edit_steps_sign_their_units_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n- [ ] b ⟦criterion 2⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py\nskills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_the_red_is_the_stale_graded_suites_plus_the_scripts_md_rows_suite_and_pending_skill_edit_steps_cover_all_three_units_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    graded = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in graded], []))
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [])
    ledger = tmp_path / "issue-7.md"
    text = (
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        f"- [ ] ⟦skill-edit⟧ sign `{graded[0]}`\n"
        f"- [ ] ⟦skill-edit⟧ sign `{graded[1]}`\n"
        "- [ ] ⟦skill-edit⟧ add the SC99 row to `skills/tdd/SCRIPTS.md`\n"
        "- [ ] b ⟦criterion 2⟧\n"
    )
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(
        "skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_scripts_md_rows.py — FAIL no SC99 row\n"
    )

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0, err
    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))


def test_insert_adds_the_repair_step_for_a_scripts_md_rows_red_only_when_no_pending_skill_edit_step_owns_skills_tdd_scripts_md_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    graded = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in graded], []))
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [])
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(
        "skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_scripts_md_rows.py — FAIL no SC99 row\n"
    )
    head = "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n" + "".join(f"- [ ] ⟦skill-edit⟧ sign `{unit}`\n" for unit in graded)
    owned = tmp_path / "owned.md"
    owned_text = head + "- [ ] ⟦skill-edit⟧ add the SC99 row to `skills/tdd/SCRIPTS.md`\n- [ ] b ⟦criterion 2⟧\n"
    owned.write_text(owned_text)
    unowned = tmp_path / "unowned.md"
    unowned.write_text(head + "- [ ] b ⟦criterion 2⟧\n")

    owned_code, _, owned_err = run_cli(module, ["insert", str(owned), str(branch)])
    unowned_code, _, unowned_err = run_cli(module, ["insert", str(unowned), str(branch)])

    assert owned_code == 0, owned_err
    assert owned.read_text() == owned_text
    assert unowned_code == 0, unowned_err
    assert unowned.read_text().count("⟦suite-repair⟧") == 1


def test_insert_still_adds_the_suite_repair_step_for_a_red_mixing_the_stale_graded_suites_with_a_non_graded_suite_no_pending_skill_edit_step_owns_3420(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    graded = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in graded], []))
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [])
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        + "".join(f"- [ ] ⟦skill-edit⟧ sign `{unit}`\n" for unit in graded)
        + "- [ ] b ⟦criterion 2⟧\n"
    )
    branch = tmp_path / "branch-red"
    branch.write_text(
        "skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_unrelated.py — FAIL broken\n"
    )

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0, err
    assert ledger.read_text().count("⟦suite-repair⟧") == 1


def _quoting_skill_edit_case(run_cli, tmp_path, monkeypatch, steps):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n" + steps.replace("UNIT", unit))
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\n")
    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])
    return code, ledger.read_text()


def test_4709_a_first_unchecked_step_only_quoting_skill_edit_in_its_prose_is_no_pending_skill_edit_step(run_cli, tmp_path, monkeypatch):
    code, text = _quoting_skill_edit_case(
        run_cli, tmp_path, monkeypatch, "- [ ] document the `⟦skill-edit⟧` mark for `UNIT` ⟦criterion 2⟧\n")

    assert code == 0 and "⟦suite-repair⟧" in text


def test_4709_a_later_unchecked_step_only_quoting_skill_edit_in_its_prose_is_no_separated_skill_edit_step(run_cli, tmp_path, monkeypatch):
    code, text = _quoting_skill_edit_case(
        run_cli, tmp_path, monkeypatch,
        "- [ ] b ⟦criterion 2⟧\n- [ ] document the `⟦skill-edit⟧` mark for `UNIT` ⟦criterion 3⟧\n")

    assert code == 0 and "⟦suite-repair⟧" in text


def _pre_existing_case(run_cli, tmp_path, fake_processes, runs, argv, add_code=0):
    """Answer git's worktree calls and the one-file command. `runs` maps each red file to its run on the rebased tip
    and on the pre-rebase sha, each `(exit, output)`; a file whose sha run is None is absent from that sha."""
    module = importlib.import_module("veri.suite_red_resume")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `run-one "$1"`\n')
    fake = None

    def add(line, **kwargs):
        if add_code:
            return (add_code, "", "fatal: invalid reference\n")
        for name, (_, at_sha) in runs.items():
            if at_sha is not None:
                path = tmp_path / fake.argvs[-1][-2] / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("")
        return (0, "", "")

    def one_file(line, **kwargs):
        tip, at_sha = runs[fake.argvs[-1][-1]]
        return (*(at_sha if kwargs.get("cwd") else tip), "")

    fake = fake_processes.answers({"git worktree add": add, "sh -c": one_file, "git": (0, "", "")})
    code, out, err = run_cli(module, ["pre-existing", *argv], cwd=tmp_path)
    return code, out, err, [(argv_, kwargs.get("cwd")) for argv_, kwargs in fake.seen]


def _red(*cases):
    return (2, "".join(f"FAILED {case} - assert 1 == 2\n" for case in cases) + "== 1 failed in 0.1s ==\n")


def test_5127_pre_existing_exits_0_printing_each_case_red_on_the_tip_and_on_the_pre_rebase_sha_and_removes_its_worktree(run_cli, tmp_path, fake_processes):
    code, out, _, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x"), _red("tests/test_a.py::test_x", "tests/test_a.py::test_y")),
         "tests/test_b.py": (_red("tests/test_b.py::test_z"), _red("tests/test_b.py::test_z"))},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (0, "tests/test_a.py::test_x\ntests/test_b.py::test_z\n")
    assert ["git", "worktree", "add", "--detach", ".tdd/pre-rebase-abc1234", "abc1234"] in [args for args, _ in calls]
    assert [(args, cwd) for args, cwd in calls if args[:2] == ["sh", "-c"]] == [
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_a.py"], None),
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_a.py"], ".tdd/pre-rebase-abc1234"),
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_b.py"], None),
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_b.py"], ".tdd/pre-rebase-abc1234")]
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_5127_pre_existing_exits_1_naming_a_new_red_case_in_a_file_already_red_on_the_pre_rebase_sha(run_cli, tmp_path, fake_processes):
    code, _, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x", "tests/test_a.py::test_new"), _red("tests/test_a.py::test_x"))},
        ["abc1234", "tests/test_a.py"])

    assert code == 1
    assert "tests/test_a.py::test_new is not red on abc1234" in err and "test_x is not red" not in err
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_5127_pre_existing_exits_1_naming_a_red_case_of_a_file_green_on_the_pre_rebase_sha(run_cli, tmp_path, fake_processes):
    code, _, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x"), _red("tests/test_a.py::test_x")),
         "tests/test_b.py": (_red("tests/test_b.py::test_z"), (0, "== 3 passed in 0.1s ==\n"))},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert code == 1
    assert "tests/test_b.py::test_z is not red on abc1234" in err and "test_x is not red" not in err
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_pre_existing_exits_3_naming_each_file_as_passing_alone_when_every_named_file_passes_alone_on_the_rebased_tip_5167(run_cli, tmp_path, fake_processes):
    green = (0, "== 3 passed in 0.1s ==\n")
    code, out, err, _ = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (green, green), "tests/test_b.py": (green, green)},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (3, "")
    for name in ("tests/test_a.py", "tests/test_b.py"):
        assert any(name in line and "alone" in line and "pass" in line for line in err.splitlines()), err

def test_pre_existing_exits_3_when_every_file_passes_alone_on_the_rebased_tip_whatever_its_run_on_the_pre_rebase_sha_5167(run_cli, tmp_path, fake_processes):
    green = (0, "== 3 passed in 0.1s ==\n")
    code, out, err, _ = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (green, (2, "make: *** [test] Error 2\n")), "tests/test_b.py": (green, _red("tests/test_b.py::test_z"))},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (3, ""), err
    assert "no failing case" not in err



def test_pre_existing_exits_1_naming_the_case_red_alone_beside_a_file_passing_alone_on_the_rebased_tip_5167(run_cli, tmp_path, fake_processes):
    green = (0, "== 3 passed in 0.1s ==\n")
    code, out, err, _ = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (green, green), "tests/test_b.py": (_red("tests/test_b.py::test_z"), green)},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (1, "")
    assert "tests/test_b.py::test_z is not red on abc1234" in err


def test_5127_pre_existing_counts_a_red_file_the_pre_rebase_sha_does_not_hold_as_new_without_running_it_there(run_cli, tmp_path, fake_processes):
    code, _, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x"), _red("tests/test_a.py::test_x")),
         "tests/test_new.py": (_red("tests/test_new.py::test_n"), None)},
        ["abc1234", "tests/test_a.py", "tests/test_new.py"])

    assert code == 1
    assert "tests/test_new.py::test_n is not red on abc1234" in err
    assert ("tests/test_new.py", ".tdd/pre-rebase-abc1234") not in [
        (args[-1], cwd) for args, cwd in calls if args[:2] == ["sh", "-c"]]


@pytest.mark.parametrize("broken", [
    (5, "== no tests ran in 0.01s ==\n"),
    (2, "ERROR tests/test_a.py\n== 1 error in 0.1s ==\n"),
    (2, "make: *** [test] Error 2\n"),
], ids=["no-cases-collected", "collection-error", "refused-leg"])
@pytest.mark.parametrize("where", ["tip", "pre-rebase"])
def test_5127_pre_existing_exits_2_on_a_run_that_names_no_failing_case_never_counting_it_red(run_cli, tmp_path, fake_processes, broken, where):
    red = _red("tests/test_a.py::test_x")
    runs = {"tests/test_a.py": (broken, red) if where == "tip" else (red, broken)}
    code, out, err, calls = _pre_existing_case(run_cli, tmp_path, fake_processes, runs, ["abc1234", "tests/test_a.py"])

    assert (code, out) == (2, "")
    assert "tests/test_a.py" in err and "no failing case" in err
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_5127_pre_existing_exits_2_when_git_cannot_add_the_pre_rebase_worktree_running_no_test(run_cli, tmp_path, fake_processes):
    code, out, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes, {"tests/test_a.py": (_red("tests/test_a.py::test_x"), None)},
        ["abc1234", "tests/test_a.py"], add_code=128)

    assert (code, out) == (2, "")
    assert "git worktree add" in err and "invalid reference" in err
    assert [args for args, _ in calls if args[:2] == ["sh", "-c"]] == []


def test_5127_pre_existing_exits_2_on_a_non_hex_sha_no_test_file_or_no_one_file_command(run_cli, tmp_path, fake_processes):
    bad_sha = _pre_existing_case(run_cli, tmp_path, fake_processes, {}, ["HEAD~1", "tests/test_a.py"])
    no_file = _pre_existing_case(run_cli, tmp_path, fake_processes, {}, ["abc1234"])
    (tmp_path / "CLAUDE.md").unlink()
    module = importlib.import_module("veri.suite_red_resume")
    no_line = run_cli(module, ["pre-existing", "abc1234", "test_a.py"], cwd=tmp_path)

    assert (bad_sha[0], bad_sha[3]) == (2, [])
    assert (no_file[0], no_file[3]) == (2, [])
    assert no_line[0] == 2 and "veri: one test file:" in no_line[2]


def test_insert_names_the_listed_unit_the_red_line_names_as_a_whole_path_not_one_inside_a_longer_path_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("skills/tdd/scripts/tests/py/README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: ")


def test_insert_still_names_the_root_readme_when_the_red_line_names_it_while_a_longer_listed_path_ends_in_it_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `README.md`: ")


def test_insert_adds_the_root_readme_step_when_the_pending_skill_edit_step_names_only_a_longer_path_ending_in_it_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    pending = "- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: x ⟦skill-edit⟧"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{pending}\n")
    branch = tmp_path / "branch-red"
    branch.write_text("README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 2
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `README.md`: ") and steps[1] == pending


def test_insert_pins_the_stale_graded_unit_a_grade_suite_red_names_as_a_whole_path_not_one_it_ends_in_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py — FAIL skills/tdd/scripts/tests/py/README.md synopsis\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: ")


def test_insert_leaves_the_ledger_when_the_red_and_the_pending_skill_edit_step_name_only_a_longer_path_ending_in_a_listed_unit_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    text = "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: x ⟦skill-edit⟧\n"
    ledger.write_text(text)
    branch = tmp_path / "branch-red"
    branch.write_text("skills/tdd/scripts/tests/py/README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0 and ledger.read_text() == text


def test_insert_exit_2_names_only_the_separated_skill_edit_step_naming_the_unit_as_a_whole_path_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    text = ("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] b ⟦criterion 2⟧\n- [ ] ⟦skill-edit⟧ sign `README.md`\n"
            "- [ ] ⟦skill-edit⟧ sign `skills/tdd/scripts/tests/py/README.md`\n")
    ledger.write_text(text)
    branch = tmp_path / "branch-red"
    branch.write_text("README.md — prose-owed: owes a grade\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 2 and ledger.read_text() == text
    assert "sign `README.md`" in err and "tests/py/README.md" not in err


@pytest.mark.parametrize("red, units, named", [
    ("skills/tdd/SKILL.md#Inputs — prose-owed: owes a grade", ["skills/tdd/SKILL.md", "skills/tdd/SKILL.md#Inputs"], "skills/tdd/SKILL.md#Inputs"),
    ("skills/tdd/SKILL.md#Inputs — prose-owed: owes a grade", ["skills/tdd/SKILL.md#Inputs", "skills/tdd/SKILL.md"], "skills/tdd/SKILL.md#Inputs"),
    ("README.md.orig — prose-owed: owes a grade", ["README.md"], None),
    ("x.README.md — prose-owed: owes a grade", ["README.md"], None),
])
def test_insert_names_the_longest_listed_unit_the_red_line_names_as_a_whole_path_on_both_sides_5244(run_cli, tmp_path, monkeypatch, red, units, named):
    module = importlib.import_module("veri.suite_red_resume")
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(red + "\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    want = f"- [ ] fix the full-suite failure by editing `{named}`: " if named else "- [ ] fix the full-suite failure: "
    assert steps[0].startswith(want)


def test_insert_pins_no_owed_unit_that_a_grade_suite_red_names_only_inside_a_longer_path_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", "README.md")], []))
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py — FAIL skills/tdd/scripts/tests/py/README.md synopsis\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure: ") and " ⟦suite-repair⟧" in steps[0]


def test_5252_flake_returns_the_exit_code_of_the_suite_flake_event_write_when_it_fails(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("backend/a.test.ts — FAIL a\n")
    alone = tmp_path / "alone-red"
    alone.write_text("none\n")
    monkeypatch.setattr(module.event, "append_at", lambda place, name, pairs: 2)

    code, _, _ = run_cli(module, ["flake", "resume", str(red), str(alone)], cwd=tmp_path)

    assert code == 2


def test_5599_insert_adds_a_skill_edit_step_for_the_unit_a_ticked_skill_edit_step_edited_when_bare_prose_audit_suites_reading_its_file_are_red(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SKILL.md#Green — minimum implementation (developer leaf), then verify-green (blind)"
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] edit the green section `{unit}` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("unit/test_skill_event_marks.py\nunit/test_skill_green_split.py\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(added) == 1
    assert f"by editing `{unit}`" in added[0] and "⟦skill-edit⟧" in added[0]
    assert "⟦suite-repair⟧" not in ledger.read_text()


def test_5599_insert_still_adds_the_suite_repair_step_when_the_bare_red_suites_name_no_file_a_ticked_skill_edit_step_changed(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SKILL.md#Green — minimum implementation (developer leaf), then verify-green (blind)"
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] edit the green section `{unit}` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    suite = tmp_path / "test_unrelated_parser.py"
    suite.write_text("def test_parses():\n    assert parse('a') == 'a'\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"{suite}\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(added) == 1
    assert added[0].endswith("⟦suite-repair⟧ ⟦criterion 1⟧") or "⟦suite-repair⟧" in added[0]
    assert "by editing" not in added[0]


def test_5599_insert_adds_no_step_and_exits_2_naming_the_red_suites_and_both_units_when_two_ticked_skill_edit_steps_edited_units_of_the_file_the_bare_red_suites_read(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    first = "skills/tdd/SKILL.md#Green — minimum implementation (developer leaf), then verify-green (blind)"
    second = "skills/tdd/SKILL.md#Red — one failing test"
    ledger = tmp_path / "issue-7.md"
    before = (f"# Plan for #7\n\n- [x] edit the green section `{first}` ⟦skill-edit⟧ ⟦criterion 1⟧\n"
              f"- [x] edit the red section `{second}` ⟦skill-edit⟧ ⟦criterion 2⟧\n")
    ledger.write_text(before)
    branch = tmp_path / "branch-red"
    branch.write_text("unit/test_skill_event_marks.py\nunit/test_skill_green_split.py\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 2
    assert ledger.read_text() == before
    lines = [line for line in err.splitlines() if line.strip()]
    assert len(lines) == 1
    assert all(name in lines[0] for name in ("unit/test_skill_event_marks.py", "unit/test_skill_green_split.py", first, second))


def test_5599_insert_narrows_to_the_heading_unit_holding_the_skill_md_line_the_red_names_and_adds_one_skill_edit_step_for_it(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    skill = tmp_path / "skills" / "tdd" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# title\n\n## Red — one failing test\nred text\n\n## Green — minimum implementation\ngreen text\nmore green\n")
    red_unit = "skills/tdd/SKILL.md#Red — one failing test"
    green_unit = "skills/tdd/SKILL.md#Green — minimum implementation"
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] edit red `{red_unit}` ⟦skill-edit⟧ ⟦criterion 1⟧\n"
                      f"- [x] edit green `{green_unit}` ⟦skill-edit⟧ ⟦criterion 2⟧\n")
    suite = tmp_path / "test_prose_audit.py"
    suite.write_text("def test_audit():\n    open('SKILL.md')\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"{suite} — FAIL SKILL.md:7 calls add-ledger-step.sh with no cause\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)], cwd=tmp_path)

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(added) == 1
    assert f"by editing `{green_unit}`" in added[0] and "⟦skill-edit⟧" in added[0]
    assert "⟦suite-repair⟧" not in ledger.read_text()


def test_5989_test_only_without_full_exits_1_naming_a_red_suite_that_is_no_test_file_though_it_passes_alone(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, _, err = run_cli(module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)"], cwd=tmp_path)

    assert code == 1
    assert "make check (nilaway)" in err


def test_5989_test_only_with_full_exits_0_when_full_passes_on_a_test_only_diff_though_alone_would_fail(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if "make check test" in line else 1, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_full_exits_1_naming_a_red_test_file_still_red_alone_though_full_passes(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if "make check test" in line else 1, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 1
    assert "pkg/a_test.go is still red alone" in err


def test_5989_test_only_with_full_exits_1_naming_the_full_command_as_still_red_when_it_fails_though_alone_would_pass(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (1 if "make check test" in line else 0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 1
    assert any("make check test" in line and "still red" in line for line in err.splitlines()), err


def test_5989_test_only_with_full_exits_1_naming_the_production_file_the_diff_touches_though_full_passes(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a.go\npkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 1
    assert "pkg/a.go is a production file" in err
    assert "pkg/a_test.go" not in err


def test_5989_test_only_with_full_given_no_command_exits_2_printing_the_usage_that_names_full(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, out, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert "suite-red-resume.sh test-only <base-sha> <alone-cmd> <suite>... [--full <full-cmd>]" in err


def test_5989_test_only_with_a_red_file_listing_a_test_file_judges_by_alone_and_never_runs_the_flag_or_its_value(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("pkg/a_test.go — --- FAIL: TestX\n")
    fake = fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if fake.argvs[-1][-1] == "pkg/a_test.go" else 1, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file", str(red)], cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_a_red_file_listing_no_test_file_and_no_full_exits_1_saying_no_failing_case_though_the_test_file_suite_passes_alone(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file", str(red)], cwd=tmp_path)

    assert code == 1, err
    assert "names no failing case" in err


def test_5989_test_only_with_a_red_file_that_cannot_be_read_exits_2_naming_it(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "absent-red-file"
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, out, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file", str(red)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert str(red) in err


def test_5989_test_only_with_full_and_a_red_file_listing_no_test_file_exits_1_naming_the_full_command_as_still_red_though_the_test_file_suite_passes_alone(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (1 if "make check test" in line else 0, "", ""),
    })

    code, _, err = run_cli(
        module,
        ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 1, err
    assert any("make check test" in line and "still red" in line for line in err.splitlines()), err


def test_5989_test_only_with_full_and_a_red_file_listing_no_test_file_and_no_suite_exits_1_naming_the_full_command_as_still_red(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (1 if "make check test" in line else 0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 1, err
    assert any("make check test" in line and "still red" in line for line in err.splitlines()), err


def test_5989_test_only_with_full_and_a_red_file_listing_a_test_file_exits_0_judged_by_alone_though_full_would_fail(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("pkg/a_test.go — --- FAIL: TestX\n")
    fake = fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (
            0 if "make check test" not in line and fake.argvs[-1][-1] == "pkg/a_test.go" else 1, "", ""),
    })

    code, _, err = run_cli(
        module,
        ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_full_and_a_red_file_listing_no_test_file_exits_0_when_full_passes_though_alone_would_fail_on_the_test_file_suite(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if "make check test" in line else 1, "", ""),
    })

    code, _, err = run_cli(
        module,
        ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_red_file_given_no_file_exits_2_printing_the_usage_that_names_red_file(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, out, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert ("suite-red-resume.sh test-only <base-sha> <alone-cmd> <suite>... "
            "[--full <full-cmd>] [--red-file <red-file>]") in err
