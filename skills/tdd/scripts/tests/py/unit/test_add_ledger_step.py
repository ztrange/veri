"""In-process cases for veri/add_ledger_step.py, the module add-ledger-step.sh is a shim over."""
import importlib

import pytest
from add_ledger_step_support import (
    LEDGER,
    NOT_DURABLE,
    USAGE,
    settled,
    verified_plan,  # noqa: F401
)


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


def test_main_refuses_bad_arguments_with_exit_2_and_inserts_after_the_anchor(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    for argv in ([], ["l.md", "after", "anchor"], ["l.md", "after", "", "t"]):
        code = add_ledger_step.main(argv)
        captured = capsys.readouterr()
        assert (argv, code, captured.out, captured.err) == (argv, 2, "", USAGE)

    code = add_ledger_step.main([str(ledger), "sideways", "b two", "t"])
    captured = capsys.readouterr()
    assert (code, captured.out, captured.err) == (
        2, "", "add-ledger-step.sh: position must be after, before or instead-of: sideways\n"
    )
    assert ledger.read_bytes() == LEDGER

    code = add_ledger_step.main([str(ledger), "after", "b two", "t"])
    captured = capsys.readouterr()
    assert code == 0
    assert ledger.read_bytes().decode().split("\n")[3:5] == [
        "- [ ] b two ⟦criterion 2⟧",
        "- [ ] t ⟦added⟧ ⟦criterion 2⟧",
    ]


def test_main_inserts_beside_the_one_dash_step_holding_the_anchor_leaving_prose_and_star_lines_alone(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(
        "# Plan for #42\n"
        "\n"
        "a lamp glows in this prose line\n"
        "* [ ] a lamp glows\n"
        "- [ ] a lamp glows ⟦criterion 2⟧\n".encode()
    )
    code = add_ledger_step.main([str(ledger), "after", "a lamp glows", "a lamp dims"])
    captured = capsys.readouterr()
    assert (code, settled(captured.err)) == (0, NOT_DURABLE)
    assert ledger.read_bytes().decode() == (
        "# Plan for #42\n"
        "\n"
        "a lamp glows in this prose line\n"
        "* [ ] a lamp glows\n"
        "- [ ] a lamp glows ⟦criterion 2⟧\n"
        "- [ ] a lamp dims ⟦added⟧ ⟦criterion 2⟧\n"
    )


def test_main_puts_the_texts_above_below_or_in_place_of_the_anchor_and_gives_none_a_criterion_the_anchor_lacks(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    head = "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n"
    anchor = "- [ ] b two ⟦criterion 2⟧\n"
    added = "- [ ] t ⟦added⟧ ⟦criterion 2⟧\n- [ ] u ⟦added⟧ ⟦criterion 2⟧\n"
    tail = "- [ ] c three ⟦criterion 3⟧\n"
    got = {}
    for where in ("before", "after", "instead-of"):
        ledger.write_bytes(LEDGER)
        code = add_ledger_step.main([str(ledger), where, "b two", "t", "u"])
        got[where] = (code, settled(capsys.readouterr().err), ledger.read_bytes().decode())
    assert got == {
        "before": (0, NOT_DURABLE, head + added + anchor + tail),
        "after": (0, NOT_DURABLE, head + anchor + added + tail),
        "instead-of": (0, NOT_DURABLE, head + added + tail),
    }

    ledger.write_bytes("# Plan for #42\n\n- [ ] b two\n".encode())
    code = add_ledger_step.main([str(ledger), "after", "b two", "t"])
    assert (code, ledger.read_bytes().decode()) == (0, "# Plan for #42\n\n- [ ] b two\n- [ ] t ⟦added⟧\n")


def test_main_inherits_the_last_criterion_unvalidated_and_writes_empty_multiline_and_indented_inserts_verbatim(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    head = "# Plan for #42\n\n"
    cases = {
        "unvalidated": ("- [ ] b two ⟦criterion abc⟧\n", "t"),
        "empty text": ("- [ ] b two ⟦criterion 2⟧\n", ""),
        "newline": ("- [ ] b two ⟦criterion 2⟧\n", "x\ny"),
        "indented": ("  - [ ] b two ⟦criterion 4⟧\n", "t"),
    }
    got = {}
    for name, (anchor, text) in cases.items():
        ledger.write_bytes((head + anchor).encode())
        code = add_ledger_step.main([str(ledger), "after", "b two", text])
        got[name] = (code, settled(capsys.readouterr().err), ledger.read_bytes().decode())
    assert got == {
        "unvalidated": (0, NOT_DURABLE, head + "- [ ] b two ⟦criterion abc⟧\n- [ ] t ⟦added⟧ ⟦criterion abc⟧\n"),
        "empty text": (0, NOT_DURABLE, head + "- [ ] b two ⟦criterion 2⟧\n- [ ]  ⟦added⟧ ⟦criterion 2⟧\n"),
        "newline": (0, NOT_DURABLE, head + "- [ ] b two ⟦criterion 2⟧\n- [ ] x\ny ⟦added⟧ ⟦criterion 2⟧\n"),
        "indented": (0, NOT_DURABLE, head + "  - [ ] b two ⟦criterion 4⟧\n- [ ] t ⟦added⟧ ⟦criterion 4⟧\n"),
    }


def test_main_refuses_position_then_anchor_each_with_2(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"

    def run(*argv):
        code = add_ledger_step.main([str(ledger), *argv])
        captured = capsys.readouterr()
        return (code, captured.out, settled(captured.err), ledger.read_bytes() if ledger.exists() else None)

    assert run("afterr", "b two", "t") == (
        2, "", "add-ledger-step.sh: position must be after, before or instead-of: afterr\n", None
    )

    ledger.write_bytes(LEDGER)
    anchors = ("nothing", "⟦criterion", "*", "t[w]o")
    assert {anchor: run("after", anchor, "t") for anchor in anchors} == {
        anchor: (2, "", f"add-ledger-step.sh: anchor matches no single step: {anchor}\n", LEDGER)
        for anchor in anchors
    }


def test_main_counts_only_steps_ending_in_added_and_inserts_repair_texts_unmarked_and_uncounted(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    uncounted = (
        "# Plan for #42\n"
        "\n"
        "Steps the run grew carry ⟦added⟧\n"
        "- [x] say a step marked ⟦added⟧ is counted ⟦criterion 1⟧\n"
        "- [ ] fix the CI failure: x.test.sh ⟦ci-repair⟧ ⟦criterion 2⟧\n"
        "- [x] fix the full-suite failure: y.test.sh ⟦suite-repair⟧ ⟦criterion 2⟧ ⟂ refactor pending\n"
        "- [ ] port status case a ⟦replaces-case⟧ ⟦criterion 1⟧\n"
        "- [ ] collapse to single hyphen ⟦criterion 2⟧\n"
        "\n"
        "## Owed steps\n"
        "\n"
        "- an earlier edge case ⟦added⟧\n"
    )
    unadded = (
        "# Plan for #42\n"
        "\n"
        "- [x] an extra edge case ⟦criterion 1⟧\n"
        "- [ ] collapse to single hyphen ⟦criterion 2⟧\n"
    )
    got = {}
    for name, seed, texts in (
        ("uncounted lines, one added text", uncounted,
         ["one more edge case", "fix the CI failure: z.test.sh ⟦ci-repair⟧"]),
        ("repair texts at a budget of 0", unadded,
         ["fix the CI failure: x.test.sh ⟦ci-repair⟧", "mid-text: y.test.sh ⟦suite-repair⟧"]),
    ):
        ledger.write_bytes(seed.encode())
        code = add_ledger_step.main([str(ledger), "after", "collapse to single hyphen", *texts])
        captured = capsys.readouterr()
        got[name] = (code, captured.out, settled(captured.err), ledger.read_bytes().decode())
    anchor = "- [ ] collapse to single hyphen ⟦criterion 2⟧\n"
    repairs = (
        "- [ ] fix the CI failure: x.test.sh ⟦ci-repair⟧ ⟦criterion 2⟧\n"
        "- [ ] mid-text: y.test.sh ⟦suite-repair⟧ ⟦criterion 2⟧\n"
    )
    assert got == {
        "uncounted lines, one added text": (0, "", NOT_DURABLE, uncounted.replace(
            anchor,
            anchor
            + "- [ ] one more edge case ⟦added⟧ ⟦criterion 2⟧\n"
            + "- [ ] fix the CI failure: z.test.sh ⟦ci-repair⟧ ⟦criterion 2⟧\n",
        )),
        "repair texts at a budget of 0": (0, "", NOT_DURABLE, unadded + repairs),
    }
    records = importlib.import_module("veri.ledger").ledger_steps(ledger.read_bytes().decode())[-2:]
    assert [(state, kind, text) for _, state, kind, _, _, _, text in records] == [
        ("open", "step", "fix the CI failure: x.test.sh ⟦ci-repair⟧ ⟦criterion 2⟧"),
        ("open", "step", "mid-text: y.test.sh ⟦suite-repair⟧ ⟦criterion 2⟧"),
    ]


def test_main_reads_and_rewrites_the_ledger_as_bytes_line_by_line_in_place(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    unterminated = LEDGER.removesuffix("- [ ] c three ⟦criterion 3⟧\n".encode()).removesuffix(b"\n")
    crlf = LEDGER.replace(b"\n", b"\r\n")
    latin = LEDGER.replace(b"# Plan for #42", b"# Plan for #42 \xff")
    got = {}
    for name, seed, anchor in (
        ("anchor on an unterminated last line", unterminated, "b two"),
        ("insert before an unterminated last line", unterminated, "a one"),
        ("crlf", crlf, "a one"),
        ("non-utf-8", latin, "a one"),
    ):
        ledger.write_bytes(seed)
        code = add_ledger_step.main([str(ledger), "after", anchor, "t"])
        captured = capsys.readouterr()
        got[name] = (code, captured.out, settled(captured.err), ledger.read_bytes())
    step = "- [ ] t ⟦added⟧ ⟦criterion 1⟧\n".encode()
    assert got == {
        "anchor on an unterminated last line": (
            0, "", NOT_DURABLE, unterminated + b"\n" + "- [ ] t ⟦added⟧ ⟦criterion 2⟧\n".encode()
        ),
        "insert before an unterminated last line": (
            0, "", NOT_DURABLE, unterminated.replace(
                "a one ⟦criterion 1⟧\n".encode(), "a one ⟦criterion 1⟧\n".encode() + step
            ) + b"\n",
        ),
        "crlf": (
            0, "", NOT_DURABLE, crlf.replace("a one ⟦criterion 1⟧\r\n".encode(), "a one ⟦criterion 1⟧\r\n".encode() + step)
        ),
        "non-utf-8": (
            0, "", NOT_DURABLE, latin.replace("a one ⟦criterion 1⟧\n".encode(), "a one ⟦criterion 1⟧\n".encode() + step)
        ),
    }


def test_main_writes_a_non_utf_8_byte_of_a_text_back_unchanged_when_it_inserts(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    text = b"t \xff".decode(errors="surrogateescape")
    ledger.write_bytes(LEDGER)
    code = add_ledger_step.main([str(ledger), "after", "b two", text])
    captured = capsys.readouterr()
    assert (code, captured.out, settled(captured.err), ledger.read_bytes()) == (
        0, "", NOT_DURABLE, LEDGER.replace(
            "b two ⟦criterion 2⟧\n".encode(),
            "b two ⟦criterion 2⟧\n- [ ] t ".encode() + b"\xff" + " ⟦added⟧ ⟦criterion 2⟧\n".encode(),
        ),
    )


def test_main_returns_2_naming_the_anchor_for_a_missing_or_directory_ledger_and_raises_on_a_failed_write(tmp_path, monkeypatch, capsys, add_ledger_step):
    missing = tmp_path / "nofile.md"
    directory = tmp_path / "dir.md"
    directory.mkdir()
    got = {}
    for name, path in (("missing", missing), ("directory", directory)):
        code = add_ledger_step.main([str(path), "after", "b two", "t"])
        captured = capsys.readouterr()
        got[name] = (code, captured.out, captured.err.splitlines()[-1:], sorted(p.name for p in tmp_path.iterdir()))
    assert got == {
        name: (2, "", ["add-ledger-step.sh: anchor matches no single step: b two"], ["dir.md"])
        for name in ("missing", "directory")
    }

    ledger = tmp_path / "issue-42.md"
    real_open = open

    def unwritable(file, mode="r", *args, **kwargs):
        if str(file) == str(ledger) and any(c in mode for c in "wa"):
            raise PermissionError(13, "Permission denied", str(file))
        return real_open(file, mode, *args, **kwargs)

    ledger.write_bytes(LEDGER)
    monkeypatch.setattr("builtins.open", unwritable)
    with pytest.raises(PermissionError):
        add_ledger_step.main([str(ledger), "after", "b two", "t"])
    monkeypatch.setattr("builtins.open", real_open)
    assert ledger.read_bytes() == LEDGER


def test_main_leaves_the_ledger_byte_identical_and_no_temporary_file_beside_it_when_the_swap_fails_inserting(tmp_path, monkeypatch, add_ledger_step):
    ledger = tmp_path / "issue-42.md"

    def refuse_swap(src, dst):
        raise OSError(28, "No space left on device")

    ledger.write_bytes(LEDGER)
    with monkeypatch.context() as swap:
        swap.setattr("os.replace", refuse_swap)
        with pytest.raises(OSError):
            add_ledger_step.main([str(ledger), "after", "b two", "t"])
    assert (ledger.read_bytes(), sorted(p.name for p in tmp_path.iterdir())) == (LEDGER, ["issue-42.md"])


def test_add_refuses_an_empty_path_position_or_anchor_with_the_usage_line_and_exit_2(tmp_path, capsys, add_ledger_step):
    for args in (("", "after", "b two"), (str(tmp_path / "l.md"), "", "b two"), (str(tmp_path / "l.md"), "after", "")):
        code = add_ledger_step.add(add_ledger_step.Request(*args, ("t",)))
        captured = capsys.readouterr()
        assert (args, code, captured.out, captured.err) == (args, 2, "", USAGE)
