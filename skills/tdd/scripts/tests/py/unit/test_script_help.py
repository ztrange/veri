"""In-process cases for veri/script_help.py, the module script-help.sh is a shim over."""
import importlib
import pathlib
import re

import pytest


@pytest.fixture
def script_help():
    return importlib.import_module("veri.script_help")


def test_main_with_no_argument_exits_2_printing_one_usage_line_on_stderr(run_cli, script_help):
    code, out, err = run_cli(script_help, [])

    usage = "usage: script-help.sh <name> [--full]"
    shim = (pathlib.Path(__file__).resolve().parents[3] / "script-help.sh").read_text()
    assert (code, out, err) == (2, "", usage + "\n")
    assert [line for line in shim.splitlines() if line.startswith("# usage:")] == ["# " + usage]


def test_main_with_a_name_that_has_no_entry_in_scripts_md_exits_3_printing_nothing_on_stdout(run_cli, script_help):
    code, out, err = run_cli(script_help, ["no-such-script.sh"])

    assert (code, out, err) == (3, "", "")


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


def test_seam_settle_sh_prints_its_entry_then_the_seam_contract_table_4342(run_cli, script_help):
    catalogue = (pathlib.Path(__file__).resolve().parents[3] / ".." / "SCRIPTS.md").resolve()
    lines = catalogue.read_text().splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.startswith("- `$S/seam-settle.sh "))
    end = next(i for i in range(start + 1, len(lines)) if lines[i][:1] != " ")
    entry = "".join(lines[start:end]).rstrip("\n") + "\n"

    code, out, err = run_cli(script_help, ["seam-settle.sh", "--full"])

    expected = (entry + "\nSeam contracts (stage: the keys seam-settle.sh takes for it):\n"
                "red-half: test_path target_test\ngreen-half: test_path\nrefactor-half: (none)\n")
    assert (code, out) == (0, expected)


def test_seam_settle_sh_without_full_ends_its_output_with_the_seam_contract_table_6809(run_cli, script_help):
    code, out, err = run_cli(script_help, ["seam-settle.sh"])

    table = ("\n\nSeam contracts (stage: the keys seam-settle.sh takes for it):\n"
             "red-half: test_path target_test\ngreen-half: test_path\nrefactor-half: (none)\n")
    assert (code, out[-len(table):]) == (0, table)


def test_main_without_full_prints_the_first_sentence_and_the_exit_code_sentences_then_the_full_pointer_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh <n> [--dry-run]` reads the ledger of\n"
        "  run `<n>`. It keeps a cache of the steps. A **2** also means the\n"
        "  supervisor died. A 3 with no leaf running is normal. It waits 12 seconds, or 1.5 on a v3\n"
        "  host. Exit `0` is a pass. The caller reads its exit code. On `1` the call is\n"
        "  exiting. Pass `--depth 2` to look further. The run exits with `return 1` from\n"
        "  its trap. A failed write exits\n"
        "  non-zero. The log is kept.\n"
        "- `$S/other.sh` exits 0.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, err = run_cli(script_help, ["demo.sh"])

    body, _, closing = out.rstrip("\n").rpartition("\n")
    kept = ("`$S/demo.sh <n> [--dry-run]` reads the ledger of run `<n>`. "
            "A **2** also means the supervisor died. "
            "A 3 with no leaf running is normal. "
            "Exit `0` is a pass. "
            "On `1` the call is exiting. "
            "The run exits with `return 1` from its trap. "
            "A failed write exits non-zero.")
    assert (code, " ".join(body.split()).removeprefix("- "), "script-help.sh demo.sh --full" in closing) == (0, kept, True)


def test_main_without_full_ends_a_sentence_at_a_period_followed_by_closing_markup_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh <n>` reads the ledger. **It keeps a cache.** A 2 means the\n"
        "  supervisor died. **On 0 the call passed.** The log is kept. *A 3 means\n"
        "  nothing to do.* The file stays.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, err = run_cli(script_help, ["demo.sh"])

    body = out.rstrip("\n").rpartition("\n")[0]
    kept = ("`$S/demo.sh <n>` reads the ledger. "
            "A 2 means the supervisor died. "
            "**On 0 the call passed.** "
            "*A 3 means nothing to do.*")
    assert (code, " ".join(body.split()).removeprefix("- ")) == (0, kept)


def test_main_without_full_prints_an_entry_shorter_than_its_short_form_whole_without_the_closing_line_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    entry = ("- `$S/demo.sh <n>` reads the ledger of run `<n>`.\n"
             + "".join(f"  Exit `{code}` means the step numbered by `<n>` ended in state {code} and the\n"
                       "  caller reads the ledger again before it launches anything else.\n"
                       for code in (0, 1, 2, 3))
             + "  It logs.\n")
    (tmp_path / "SCRIPTS.md").write_text(entry + "- `$S/other.sh` exits 0.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, err = run_cli(script_help, ["demo.sh"])

    assert (code, out) == (0, entry)


def test_main_without_full_ends_no_sentence_at_a_full_stop_in_a_code_span_or_before_a_lowercase_word_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh <n>` reads one file, e.g. the ledger. A name, e.g. a step,\n"
        "  makes it exit 2. It prints `Done. Then\n"
        "  stop` and exits 0. It runs `wait. Then 2` first. It keeps a long cache of\n"
        "  every step it has read, so that a later call does not read the ledger again,\n"
        "  and drops that cache when the ledger changes under it.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, err = run_cli(script_help, ["demo.sh"])

    body = out.rstrip("\n").rpartition("\n")[0]
    kept = ("`$S/demo.sh <n>` reads one file, e.g. the ledger. "
            "A name, e.g. a step, makes it exit 2. "
            "It prints `Done. Then stop` and exits 0.")
    assert (code, " ".join(body.split()).removeprefix("- ")) == (0, kept)


def test_main_without_full_cuts_a_short_form_over_3000_characters_at_a_sentence_and_says_exit_codes_left_out_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    many = [f"Exit 1 is case {number:03} of the run." for number in range(120)]
    huge = "Exit 2 means " + "very " * 700 + "late."
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/many.sh` reads.\n" + "".join(f"  {sentence}\n" for sentence in many)
        + f"- `$S/huge.sh` reads.\n  Exit 0 is a pass.\n  {huge}\n  A 3 is idle.\n"
        + "- `$S/small.sh` reads.\n  It keeps a long cache of every step that it has read.\n  Exit 0 is a pass.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    runs = [run_cli(script_help, [name]) for name in ("many.sh", "huge.sh", "small.sh")]

    (many_body, many_closing), (huge_body, huge_closing), (_, small_closing) = [
        out.rstrip("\n").rpartition("\n")[::2] for _, out, _ in runs]
    kept = " ".join(many_body.split()).removeprefix("- ")
    count = kept.count("Exit 1")
    length = len(runs[0][1].rstrip("\n"))
    assert [code for code, _, _ in runs] == [0, 0, 0]
    assert length <= 3000 < length + 1 + len(many[0])
    assert kept == " ".join(["`$S/many.sh` reads.", *many[:count]])
    assert " ".join(huge_body.split()).removeprefix("- ") == "`$S/huge.sh` reads. Exit 0 is a pass."
    for name, closing in (("many.sh", many_closing), ("huge.sh", huge_closing)):
        assert f"script-help.sh {name} --full" in closing
        assert "exit codes" in closing.lower() and "left out" in closing.lower()
    assert "script-help.sh small.sh --full" in small_closing and "left out" not in small_closing.lower()


def test_main_without_full_prints_the_call_and_the_left_out_line_when_the_first_sentence_alone_does_not_fit_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh <n> [--dry-run]` reads `<n>` and " + "very " * 700 + "late.\n"
        "  Exit 0 is a pass.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, err = run_cli(script_help, ["demo.sh"])

    body, _, closing = out.rstrip("\n").rpartition("\n")
    assert (code, body.removeprefix("- ")) == (0, "`$S/demo.sh <n> [--dry-run]`")
    assert "script-help.sh demo.sh --full" in closing
    assert "exit codes" in closing.lower() and "left out" in closing.lower()


def test_main_without_full_prints_at_most_3000_characters_for_every_entry_of_the_real_scripts_md_6809(
        run_cli, script_help):
    catalogue = pathlib.Path(__file__).resolve().parents[4] / "SCRIPTS.md"
    names = sorted({line.removeprefix("- `$S/").split()[0].split("`")[0]
                    for line in catalogue.read_text().splitlines() if line.startswith("- `$S/")})

    runs = {name: run_cli(script_help, [name])[:2] for name in names}

    assert "seam-settle.sh" in runs
    assert {name: (code, len(out)) for name, (code, out) in runs.items()
            if code != 0 or not 0 < len(out) <= 3000} == {}


def test_main_without_full_prints_a_3000_character_output_and_cuts_one_of_3001_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    def entry(name, padding):
        return (f"- `$S/{name}` reads.\n  Exit 1 means {'x' * padding}.\n"
                "  It keeps a long cache of every step that it has read, so that a later call is quick.\n")

    catalogue = tmp_path / "SCRIPTS.md"
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))
    catalogue.write_text(entry("cal.sh", 1))
    padding = 1 + 3000 - len(run_cli(script_help, ["cal.sh"])[1])
    catalogue.write_text(entry("fit.sh", padding) + entry("big.sh", padding + 1))

    fit, big = [run_cli(script_help, [name])[1] for name in ("fit.sh", "big.sh")]

    assert (len(fit), "Exit 1" in fit) == (3000, True)
    body, _, closing = big.rstrip("\n").rpartition("\n")
    assert (len(big) <= 3000, body) == (True, "- `$S/big.sh` reads.")
    assert "left out" in closing.lower()


def test_main_without_full_takes_no_standalone_number_above_3_for_an_exit_code_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh <n>` reads the ledger. It keeps 4 files. A 3 means nothing to do.\n"
        "  It tries 5 times and waits 9 seconds. The exit log keeps 4 lines. The\n"
        "  log is kept for a later call, so that the ledger is not read again.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, err = run_cli(script_help, ["demo.sh"])

    body = out.rstrip("\n").rpartition("\n")[0]
    kept = "`$S/demo.sh <n>` reads the ledger. A 3 means nothing to do."
    assert (code, " ".join(body.split()).removeprefix("- ")) == (0, kept)


def test_main_without_full_prints_the_short_form_of_an_entry_exactly_as_long_and_one_shorter_whole_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    def entry(padding):
        return f"- `$S/demo.sh` reads.\n  Exit 1 is a failure.\n  {'X' * padding}."

    catalogue = tmp_path / "SCRIPTS.md"
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    def run(text):
        catalogue.write_text(text + "\n")
        return run_cli(script_help, ["demo.sh"])[:2]

    short = run(entry(500))[1]
    padding = len(short.removesuffix("\n")) - len(entry(0))

    assert "X" not in short
    assert run(entry(padding)) == (0, short)
    assert run(entry(padding - 1)) == (0, entry(padding - 1) + "\n")


def test_main_without_full_keeps_a_sentence_whose_exit_word_sits_only_in_a_code_span_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh <n>` reads the ledger. It ends with `exit 2`. Pass `--depth 2` to\n"
        "  look further. The `exit` status is then `1`. The log is kept for a later call,\n"
        "  so that the ledger is not read again.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, err = run_cli(script_help, ["demo.sh"])

    body = out.rstrip("\n").rpartition("\n")[0]
    kept = "`$S/demo.sh <n>` reads the ledger. It ends with `exit 2`. The `exit` status is then `1`."
    assert (code, " ".join(body.split()).removeprefix("- ")) == (0, kept)


def test_main_without_full_says_whole_entry_before_the_full_command_in_the_closing_line_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh` reads.\n  Exit 0 is a pass.\n"
        "  It keeps a long cache of every step that it has read, so that a later call is quick.\n"
        "- `$S/huge.sh` reads.\n  Exit 2 means " + "very " * 700 + "late.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    closings = {name: run_cli(script_help, [name])[1].rstrip("\n").rpartition("\n")[2]
                for name in ("demo.sh", "huge.sh")}

    assert {name: bool(re.search(rf"Whole entry\b.*script-help\.sh {re.escape(name)} --full", closing))
            for name, closing in closings.items()} == {"demo.sh": True, "huge.sh": True}


def test_main_without_full_prints_each_kept_sentence_on_its_own_line_6809(
        run_cli, script_help, tmp_path, monkeypatch):
    many = [f"Exit 1 is case {number:03} of the run." for number in range(120)]
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/demo.sh <n>` reads the ledger. A 2 means it died. It keeps a long cache of every step that it has"
        " read, so that a later call is quick. Exit 0 is a pass.\n"
        "- `$S/many.sh` reads. " + " ".join(many) + "\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    demo, cut = [run_cli(script_help, [name])[1].removeprefix("- ").splitlines()[:-1] for name in ("demo.sh", "many.sh")]

    assert demo == ["`$S/demo.sh <n>` reads the ledger.", "A 2 means it died.", "Exit 0 is a pass."]
    assert len(cut) > 2
    assert cut == ["`$S/many.sh` reads.", *many[:len(cut) - 1]]
