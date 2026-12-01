"""In-process cases for veri/production_frozen.py, the module production-frozen.sh is a shim over."""
import importlib


def test_main_lists_a_changed_test_named_veri_module_as_production_in_the_veri_tree_4846(
        tmp_path, monkeypatch, capsys):
    production_frozen = importlib.import_module("veri.production_frozen")
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    module = "skills/tdd/scripts/veri/test_budget.py"
    monkeypatch.setattr(production_frozen, "changed_paths", lambda base: [module.encode(), b""])

    code = production_frozen.main(["base"])

    assert (code, capsys.readouterr().out) == (1, f"production changed while frozen: {module}\n")
