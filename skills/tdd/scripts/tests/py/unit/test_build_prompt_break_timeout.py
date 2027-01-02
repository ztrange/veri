"""In-process cases for the BREAK_TIMEOUT slot both prompt builders fill."""
import importlib

import pytest


@pytest.mark.parametrize(("builder", "template", "shared", "argv", "closing"), [
    ("veri.build_develop_prompt", "develop-legacy.md", "_develop-shared.md",
     ["legacy", "{spec}", "make test", "{ledger}"], []),
    ("veri.build_verify_prompt", "verify-diff.md", "_shared.md",
     ["--step", "s", "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", "{spec}", "4567def"],
     ["closing"]),
], ids=["develop-legacy", "verify-diff"])
def test_6849_a_rendered_prompt_fills_every_break_timeout_slot_with_600_when_no_preflight_record_lies_beside_the_spec(
        tmp_path, monkeypatch, run_cli, builder, template, shared, argv, closing):
    module = importlib.import_module(builder)
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / template).write_text("template {{BREAK_TIMEOUT}}\n{{INCLUDE:_planted.md}}\n{{SHARED}}\n")
    (prompts / shared).write_text("shared {{INCLUDE:_planted-shared.md}}\n")
    (prompts / "_planted.md").write_text("included {{BREAK_TIMEOUT}}\n")
    (prompts / "_planted-shared.md").write_text("nested {{BREAK_TIMEOUT}}\n")
    (prompts / "_verify-output-contract.md").write_text("closing\n")
    monkeypatch.setattr(module, "PROMPTS", str(prompts))
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    spec = tmp_path / "issue-12-spec.md"
    spec.write_text("the spec\n")
    ledger = tmp_path / "issue-12.md"
    ledger.write_text("# Plan for #12\n")

    code, out, err = run_cli(module, [arg.format(spec=spec, ledger=ledger) for arg in argv], cwd=tmp_path)

    assert (code, out.split()) == (
        0, ["template", "600", "included", "600", "shared", "nested", "600", *closing]), err


@pytest.mark.parametrize(("baseline", "full"), [(67, 6), (6, 67)], ids=["baseline-larger", "full-larger"])
@pytest.mark.parametrize(("builder", "template", "shared", "argv", "closing"), [
    ("veri.build_develop_prompt", "develop-legacy.md", "_develop-shared.md",
     ["legacy", "{spec}", "make test", "{ledger}"], []),
    ("veri.build_verify_prompt", "verify-diff.md", "_shared.md",
     ["--step", "s", "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", "{spec}", "4567def"],
     ["closing"]),
], ids=["develop-legacy", "verify-diff"])
def test_6849_the_break_timeout_slot_is_three_times_the_larger_of_the_preflight_records_baseline_and_full(
        tmp_path, monkeypatch, run_cli, builder, template, shared, argv, closing, baseline, full):
    module = importlib.import_module(builder)
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / template).write_text("{{BREAK_TIMEOUT}}\n{{SHARED}}\n")
    (prompts / shared).write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("closing\n")
    monkeypatch.setattr(module, "PROMPTS", str(prompts))
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    records = tmp_path / "records"
    records.mkdir()
    spec = records / "issue-12-spec.md"
    spec.write_text("the spec\n")
    (records / "issue-12-preflight").write_text(f"baseline={baseline}\nfull={full}\n")
    ledger = records / "issue-12.md"
    ledger.write_text("# Plan for #12\n")

    code, out, err = run_cli(module, [arg.format(spec=spec, ledger=ledger) for arg in argv], cwd=tmp_path)

    assert (code, out.split()) == (0, ["201", "shared", *closing]), err


def test_6849_the_break_timeout_slot_from_a_preflight_record_is_never_under_120(tmp_path, monkeypatch, run_cli):
    module = importlib.import_module("veri.build_develop_prompt")
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / "develop-legacy.md").write_text("{{BREAK_TIMEOUT}}\n{{SHARED}}\n")
    (prompts / "_develop-shared.md").write_text("shared\n")
    monkeypatch.setattr(module, "PROMPTS", str(prompts))
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    spec = tmp_path / "issue-12-spec.md"
    spec.write_text("the spec\n")
    (tmp_path / "issue-12-preflight").write_text("baseline=20\nfull=30\n")
    ledger = tmp_path / "issue-12.md"
    ledger.write_text("# Plan for #12\n")

    code, out, err = run_cli(module, ["legacy", str(spec), "make test", str(ledger)], cwd=tmp_path)

    assert (code, out.split()) == (0, ["120", "shared"]), err


def test_6849_the_break_timeout_slot_from_a_preflight_record_is_never_over_600(tmp_path, monkeypatch, run_cli):
    module = importlib.import_module("veri.build_develop_prompt")
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / "develop-legacy.md").write_text("{{BREAK_TIMEOUT}}\n{{SHARED}}\n")
    (prompts / "_develop-shared.md").write_text("shared\n")
    monkeypatch.setattr(module, "PROMPTS", str(prompts))
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    spec = tmp_path / "issue-12-spec.md"
    spec.write_text("the spec\n")
    (tmp_path / "issue-12-preflight").write_text("baseline=92\nfull=492\n")
    ledger = tmp_path / "issue-12.md"
    ledger.write_text("# Plan for #12\n")

    code, out, err = run_cli(module, ["legacy", str(spec), "make test", str(ledger)], cwd=tmp_path)

    assert (code, out.split()) == (0, ["600", "shared"]), err


@pytest.mark.parametrize(("builder", "template", "shared", "argv", "closing"), [
    ("veri.build_develop_prompt", "develop-legacy.md", "_develop-shared.md",
     ["legacy", "{spec}", "make test", "{ledger}"], []),
    ("veri.build_verify_prompt", "verify-diff.md", "_shared.md",
     ["--step", "s", "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", "{spec}", "4567def"],
     ["closing"]),
], ids=["develop-legacy", "verify-diff"])
def test_6849_the_break_timeout_slot_is_the_set_mutation_probe_timeout_in_place_of_what_the_preflight_record_gives(
        tmp_path, monkeypatch, run_cli, builder, template, shared, argv, closing):
    module = importlib.import_module(builder)
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / template).write_text("{{BREAK_TIMEOUT}}\n{{SHARED}}\n")
    (prompts / shared).write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("closing\n")
    monkeypatch.setattr(module, "PROMPTS", str(prompts))
    monkeypatch.setenv("VERI_MUTATION_PROBE_TIMEOUT", "45")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    spec = tmp_path / "issue-12-spec.md"
    spec.write_text("the spec\n")
    (tmp_path / "issue-12-preflight").write_text("baseline=67\nfull=6\n")
    ledger = tmp_path / "issue-12.md"
    ledger.write_text("# Plan for #12\n")

    code, out, err = run_cli(module, [arg.format(spec=spec, ledger=ledger) for arg in argv], cwd=tmp_path)

    assert (code, out.split()) == (0, ["45", "shared", *closing]), err


def test_6849_a_mutation_probe_timeout_set_to_the_empty_string_leaves_the_break_timeout_slot_to_the_preflight_record_or_600(
        tmp_path, monkeypatch, run_cli):
    module = importlib.import_module("veri.build_develop_prompt")
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / "develop-legacy.md").write_text("slot=[{{BREAK_TIMEOUT}}]\n{{SHARED}}\n")
    (prompts / "_develop-shared.md").write_text("shared\n")
    monkeypatch.setattr(module, "PROMPTS", str(prompts))
    monkeypatch.setenv("VERI_MUTATION_PROBE_TIMEOUT", "")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    spec = tmp_path / "issue-12-spec.md"
    spec.write_text("the spec\n")
    ledger = tmp_path / "issue-12.md"
    ledger.write_text("# Plan for #12\n")
    argv = ["legacy", str(spec), "make test", str(ledger)]

    without_record = run_cli(module, argv, cwd=tmp_path)
    (tmp_path / "issue-12-preflight").write_text("baseline=67\nfull=6\n")
    with_record = run_cli(module, argv, cwd=tmp_path)

    assert [(code, out.split()) for code, out, _ in (without_record, with_record)] == [
        (0, ["slot=[600]", "shared"]), (0, ["slot=[201]", "shared"])], (without_record[2], with_record[2])
