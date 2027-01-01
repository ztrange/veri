"""In-process cases for veri/script_help.py, the module script-help.sh is a shim over."""
import importlib
import pathlib

import pytest


@pytest.fixture
def script_help():
    return importlib.import_module("veri.script_help")


def test_main_with_no_argument_exits_2_printing_one_usage_line_on_stderr(run_cli, script_help):
    code, out, err = run_cli(script_help, [])

    assert (code, out, len(err.splitlines())) == (2, "", 1)
    assert err.startswith("usage: script-help.sh <name>")


def test_main_with_a_name_that_has_no_entry_in_scripts_md_exits_3_printing_nothing_on_stdout(run_cli, script_help):
    code, out, err = run_cli(script_help, ["no-such-script.sh"])

    assert (code, out) == (3, "")


def test_main_with_a_name_prints_exactly_that_scripts_entry_and_exits_0(run_cli, script_help):
    catalogue = (pathlib.Path(__file__).resolve().parents[3] / ".." / "SCRIPTS.md").resolve()
    lines = catalogue.read_text().splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.startswith("- `$S/tick-ledger.sh"))
    end = next((i for i in range(start + 1, len(lines)) if lines[i][:1] not in (" ", "\n") or lines[i] == ""), len(lines))
    expected = "".join(lines[start:end]).rstrip("\n") + "\n"

    code, out, err = run_cli(script_help, ["tick-ledger.sh", "--full"])

    assert (code, out) == (0, expected)


def test_main_with_the_name_of_the_last_entry_in_scripts_md_prints_that_entry_in_full_and_exits_0(run_cli, script_help):
    catalogue = (pathlib.Path(__file__).resolve().parents[3] / ".." / "SCRIPTS.md").resolve()
    lines = catalogue.read_text().splitlines(keepends=True)
    start = max(i for i, line in enumerate(lines) if line.startswith("- `$S/"))
    name = lines[start].removeprefix("- `$S/").split()[0].rstrip("`")
    expected = "".join(lines[start:]).rstrip("\n") + "\n"

    code, out, err = run_cli(script_help, [name, "--full"])

    assert (code, out) == (0, expected)


def test_main_with_only_a_prefix_of_a_catalogued_script_name_exits_3_printing_nothing_on_stdout(run_cli, script_help):
    code, out, err = run_cli(script_help, ["tick-ledger"])

    assert (code, out) == (3, "")


def test_main_with_a_name_prints_one_column_0_bullet_naming_that_script_and_no_other_entry(run_cli, script_help):
    code, out, err = run_cli(script_help, ["tick-ledger.sh", "--full"])

    bullets = [line for line in out.splitlines() if line[:1] not in (" ", "")]
    assert code == 0
    assert len(bullets) == 1 and bullets[0].startswith("- `$S/tick-ledger.sh")


def test_seam_settle_sh_prints_its_entry_then_the_seam_contract_table_4342(run_cli, script_help):
    code, out, err = run_cli(script_help, ["seam-settle.sh", "--full"])

    entry, _, table = out.partition("\n\n")
    assert (code, entry.startswith("- `$S/seam-settle.sh <n> <stage> key=value…`")) == (0, True)
    assert table == ("Seam contracts (stage: the keys seam-settle.sh takes for it):\n"
                     "red-half: test_path target_test\ngreen-half: test_path\nrefactor-half: (none)\n")


def test_seam_settle_sh_without_full_ends_its_output_with_the_seam_contract_table_6809(run_cli, script_help):
    code, out, err = run_cli(script_help, ["seam-settle.sh"])

    table = ("\n\nSeam contracts (stage: the keys seam-settle.sh takes for it):\n"
             "red-half: test_path target_test\ngreen-half: test_path\nrefactor-half: (none)\n")
    assert (code, out[-len(table):]) == (0, table)
