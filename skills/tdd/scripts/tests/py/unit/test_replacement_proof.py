"""In-process cases for veri/replacement_proof.py, the module replacement-proof.sh is a shim over."""
import importlib
import json

import pytest

SEAM_DONE = ("- [x] wrap parse() in src/parse.py through bin/parse ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
             " ⟂ seam done ⟂ surround done\n")
REPLACEMENT_DONE = "- [x] the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
REPLACEMENT_OPEN = "- [ ] the new component writes a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
MIGRATE = "move the callers and delete the region ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧"
MIGRATE_DONE = f"- [x] {MIGRATE} ⟂ migrate done ⟂ contract-b done\n"
MIGRATE_OPEN = f"- [ ] {MIGRATE}\n"


@pytest.mark.parametrize("steps", [
    [SEAM_DONE, REPLACEMENT_DONE, MIGRATE_DONE],
    [SEAM_DONE, REPLACEMENT_DONE, REPLACEMENT_OPEN, MIGRATE_OPEN],
], ids=["no-open-migrate-step", "open-replacement-step"])
def test_6324_no_group_ready_to_prove_exits_2_with_one_stderr_line_and_runs_no_probe(
    tmp_path, run_cli, monkeypatch, steps
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda *row: probed.append(row) or "red")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    (records / "issue-7.md").write_text("".join(steps), encoding="utf-8")
    report = {"type": "result", "result": "MUTANT: component.py | return 1 | return 2\n"}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    (tmp_path / "component.py").write_text("def one():\n    return 1\n", encoding="utf-8")

    code, out, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out, len(err.splitlines())) == (2, "", 1)
    assert probed == []
