"""In-process cases for veri/mutation_parity.py, the module mutation-parity.sh is a shim over."""
import importlib
from types import SimpleNamespace


def test_a_row_whose_mutation_no_kept_case_catches_prints_an_unpinned_line_and_no_other_and_exits_1(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    suite_outputs = iter(["2 passed, 0 failed\n", "FAIL - old case\n1 passed, 1 failed\n"])

    def fake_run(command, **kwargs):
        stdout = next(suite_outputs) if command == ["./checks/gate.sh"] else ""
        return SimpleNamespace(stdout=stdout, stderr="", returncode=0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text("checks/gate.sh\told case\tredundant\tkept case\tgate.patch\n")

    code, _, err = run_cli(mutation_parity, [str(table)])

    assert (code, err) == (1, "UNPINNED: old case: no kept case fails when its mutation is applied\n")
