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
