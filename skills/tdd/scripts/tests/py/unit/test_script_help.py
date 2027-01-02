"""In-process cases for veri/script_help.py, the module script-help.sh is a shim over."""
import importlib
import os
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
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/many.sh` reads.\n" + "".join(f"  {sentence}\n" for sentence in many)
        + "- `$S/small.sh` reads.\n  It keeps a long cache of every step that it has read.\n  Exit 0 is a pass.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    runs = [run_cli(script_help, [name]) for name in ("many.sh", "small.sh")]

    (many_body, many_closing), (_, small_closing) = [out.rstrip("\n").rpartition("\n")[::2] for _, out, _ in runs]
    assert [code for code, _, _ in runs] == [0, 0]
    assert len(runs[0][1]) <= 3000
    assert " ".join(many_body.split()).removeprefix("- ").startswith("`$S/many.sh` reads.")
    assert "script-help.sh many.sh --full" in many_closing and "left out" in many_closing.lower()
    assert "script-help.sh small.sh --full" in small_closing and "left out" not in small_closing.lower()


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
        "- `$S/huge.sh` reads.\n  Exit 2 means " + "very " * 700 + "late.\n"
        + "  It keeps a long cache of every step that it has read, so that a later call is quick.\n" * 3)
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
    assert cut == ["`$S/many.sh` reads.", *many[26:]]


def _is_exit_codes_line(line):
    head = "  Exit codes: "
    parts = [re.fullmatch(r"([0-3]) \S.*", part) for part in line.removeprefix(head).split("; ")]
    if not line.startswith(head) or not all(parts):
        return False
    codes = [part[1] for part in parts]
    return codes == sorted(set(codes))


def _not_printed_in_order(text, labelled):
    position = 0
    for label, sentence in labelled:
        found = text.find(sentence, position)
        if found < 0:
            yield label
        else:
            position = found + len(sentence)


def test_main_without_full_prints_the_last_sentence_of_each_own_exit_code_of_every_real_entry_6825(
        run_cli, script_help):
    lines = (pathlib.Path(__file__).resolve().parents[4] / "SCRIPTS.md").read_text().splitlines(keepends=True)
    entries = {}
    for start, line in enumerate(lines):
        if line.startswith("- `$S/"):
            end = next((i for i in range(start + 1, len(lines)) if lines[i][:1] != " "), len(lines))
            name = line.removeprefix("- `$S/").split()[0].split("`")[0]
            entries.setdefault(name, "".join(lines[start:end]).rstrip("\n"))
    first_sentence_ends = {
        "run-step.sh": "own scripts directory, in the worktree `.tdd/issue-<n>-preflight` names.",
        "red-half.sh": "`next-unchecked.sh` would print, in the worktree `.tdd/issue-<n>-preflight` names.",
        "green-half.sh": "one `record-refreshed` event per rewritten key.",
        "preflight.sh": "passes the ledger to `requirements-preflight.sh`.",
        "verify.sh": "parse the verdict.",
        "revise.sh": "k taken from the open step's `revise` events for the phase.",
    }
    named = set(first_sentence_ends)

    failures = {}
    for name, entry in entries.items():
        code, out, _ = run_cli(script_help, [name])
        if name == "seam-settle.sh":
            out = out.partition("\nSeam contracts (")[0] + "\n"
        own = entry.splitlines()[-1]
        if not _is_exit_codes_line(own):
            failures[name] = (code, [f"no exit codes line, but {own!r}"])
            continue
        verbatim = os.path.commonprefix([out, entry])
        call = re.match(r"- `[^`]*`", entry)[0]
        wrong = [] if "." in verbatim[len(call):] else ["first sentence"]
        first = verbatim.rstrip()
        if name in named:
            ending = first_sentence_ends[name]
            first = entry[:entry.find(ending) + len(ending)]
            if ending not in entry or not out.startswith(first + "\n"):
                wrong.append("first sentence on its own")
        wanted = [("exit codes line", " ".join(own.split()))]
        wrong += _not_printed_in_order(" ".join(out.split()), wanted)
        closing = out.rstrip("\n").rpartition("\n")[2]
        alone = "\n".join([first, *(sentence for _, sentence in wanted), closing]) + "\n"
        if len(out) > 3000 and (name in named or len(alone) <= 3000):
            wrong.append(f"{len(out)} characters")
        if code != 0 or wrong:
            failures[name] = (code, wrong)

    assert (named - entries.keys(), failures) == (set(), {})


def test_main_without_full_prints_the_last_sentence_holding_a_code_that_no_exit_word_states_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    earlier = "A 3 also means " + "very " * 700 + "late."
    after = [f"Exit 1 is case {number:03} of the run." for number in range(120)]
    sentences = ["`$S/demo.sh` reads.", *after, earlier, "A **3** means nothing to do.", "A 1 shows as `3` here.",
                 "Exit codes: 1 a case of the run; 3 nothing to do"]
    (tmp_path / "SCRIPTS.md").write_text("- " + "\n  ".join(sentences) + "\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, _ = run_cli(script_help, ["demo.sh"])

    assert (code, "A **3** means nothing to do." in out.splitlines(), len(out) <= 3000) == (0, True, True)


def test_main_without_full_keeps_the_last_exit_word_sentence_of_a_code_over_a_later_bare_number_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    earlier, stated = "Exit 3 is an old case.", "With nothing left the exit is 3."
    after = [f"Exit 1 is case {number:03} of the run." for number in range(120)]
    sentences = ["`$S/demo.sh` reads.", earlier, *after, stated, "It retries 3 times.",
                 "Exit codes: 1 a case of the run; 3 nothing left"]
    (tmp_path / "SCRIPTS.md").write_text("- " + "\n  ".join(sentences) + "\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, _ = run_cli(script_help, ["demo.sh"])

    lines = out.splitlines()
    assert (code, stated in lines, earlier in lines, len(out) <= 3000) == (0, True, False, True)


def test_main_without_full_fills_3000_characters_with_the_other_code_sentences_from_the_end_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))
    huge, early = f"It is non-zero {'z' * 3000}.", "It is non-zero early."
    own, late = "Exit 0 is a pass.", "It is non-zero late."

    def middle(padding):
        return f"It is non-zero {'x' * padding}."

    def run(padding):
        sentences = ["`$S/demo.sh` reads.", huge, early, middle(padding), own, late, "The log is kept."]
        (tmp_path / "SCRIPTS.md").write_text("- " + "\n  ".join(sentences) + "\n")
        return run_cli(script_help, ["demo.sh"])[1]

    padding = 1 + 3000 - (len(run(1)) - len(early + "\n"))
    fit, over = run(padding), run(padding + 1)

    first = "- `$S/demo.sh` reads."
    assert (len(fit), fit.splitlines()[:-1]) == (3000, [first, middle(padding), own, late])
    assert over.splitlines()[:-1] == [first, own, late]


def test_main_without_full_says_text_and_not_exit_codes_was_left_out_when_a_sentence_was_dropped_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    many = [f"Exit 1 is case {number:03} of the run." for number in range(120)]
    (tmp_path / "SCRIPTS.md").write_text(
        "- `$S/many.sh` reads.\n" + "".join(f"  {sentence}\n" for sentence in many)
        + "- `$S/small.sh` reads.\n  It keeps a long cache of every step that it has read.\n  Exit 0 is a pass.\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    dropped, plain = [run_cli(script_help, [name])[1].rstrip("\n").rpartition("\n")[2]
                      for name in ("many.sh", "small.sh")]

    said = dropped.lower()
    assert ("text" in said, "left out" in said, "code" in said,
            "Whole entry: script-help.sh many.sh --full" in dropped,
            plain) == (True, True, False, True, "Whole entry: script-help.sh small.sh --full")


def test_main_without_full_never_cuts_the_exit_word_sentence_whose_code_sits_only_in_a_code_span_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    earlier, stated = "Exit `3` is an old case.", "With nothing left the exit is `3`."
    spanned, bare = "It ends with `exit 2`.", "It is non-zero for `3` files."
    after = [f"Exit 1 is case {number:03} of the run." for number in range(120)]
    sentences = ["`$S/demo.sh` reads.", earlier, bare, *after, stated, spanned,
                 "Exit codes: 1 a case of the run; 2 an end; 3 nothing left"]
    (tmp_path / "SCRIPTS.md").write_text("- " + "\n  ".join(sentences) + "\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, _ = run_cli(script_help, ["demo.sh"])

    lines = out.splitlines()
    assert (code, [sentence for sentence in (earlier, stated, spanned, bare) if sentence in lines],
            len(out) <= 3000) == (0, [stated, spanned], True)


def test_main_without_full_keeps_the_closing_line_plain_when_the_uncuttable_sentences_pass_3000_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    stated = "Exit codes: 2 " + "very " * 700 + "late"
    filler = ["It keeps a long cache of every step that it has read, so that a later call is quick."] * 3
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    def run(*earlier):
        sentences = ["`$S/huge.sh` reads.", *earlier, *filler, stated]
        (tmp_path / "SCRIPTS.md").write_text("- " + "\n  ".join(sentences) + "\n")
        return run_cli(script_help, ["huge.sh"])[1].splitlines()

    nothing_dropped, one_dropped = run(), run("Exit 2 was an old case.")

    kept = ["- `$S/huge.sh` reads.", stated]
    closing = "Whole entry: script-help.sh huge.sh --full"
    assert (nothing_dropped, one_dropped) == ([*kept, closing], [*kept, "Text left out. " + closing])


def test_main_without_full_keeps_a_codes_own_sentence_over_a_later_regex_digit_or_setting_value_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    own = ["Exit 0 = PASS.", "Exit 1 = REJECT."]
    later = ["A sha that is not `^[0-9a-f]{7,40}$` exits 2.",
             "A `VERI_CI_ON_PR` other than `1` or empty is an **exit 2**."]
    after = [f"Exit 2 is case {number:03} of the run." for number in range(120)]
    sentences = ["`$S/demo.sh` reads.", *after, *own, *later,
                 "Exit codes: 0 PASS; 1 REJECT; 2 bad sha, bad setting or a case of the run"]
    (tmp_path / "SCRIPTS.md").write_text("- " + "\n  ".join(sentences) + "\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    code, out, _ = run_cli(script_help, ["demo.sh"])

    lines = out.splitlines()
    assert (code, [sentence for sentence in own if sentence in lines], len(out) <= 3000) == (0, own, True)


def test_main_without_full_takes_own_exit_codes_only_from_the_entrys_last_exit_codes_line_6825(
        run_cli, script_help, tmp_path, monkeypatch):
    aside = "`lsof` exits 1 when " + "very " * 700 + "idle."
    unlisted = "Exit 2 means " + "very " * 700 + "late."
    (tmp_path / "SCRIPTS.md").write_text(
        f"- `$S/lined.sh` reads.\n  {aside}\n  Exit codes: 0 done; 3 nothing to do\n"
        f"- `$S/bare.sh` reads.\n  {unlisted}\n")
    monkeypatch.setattr(script_help, "__file__", str(tmp_path / "scripts" / "veri" / "script_help.py"))

    runs = [run_cli(script_help, [name])[:2] for name in ("lined.sh", "bare.sh")]

    assert runs == [
        (0, "- `$S/lined.sh` reads.\nExit codes: 0 done; 3 nothing to do\n"
            "Text left out. Whole entry: script-help.sh lined.sh --full\n"),
        (0, "- `$S/bare.sh` reads.\nText left out. Whole entry: script-help.sh bare.sh --full\n")]
