"""In-process cases for veri/add_ledger_step.py, the module add-ledger-step.sh is a shim over."""
import importlib
import json
import os
import types

import pytest

from conftest import SCRIPTS

USAGE = (
    "usage: add-ledger-step.sh [--planned] [--criterion <k>] <ledger-file> after|before|instead-of <anchor-substring> <text> [<text> …]  (--planned goes with --criterion <k>)\n"
)

LEDGER = (
    "# Plan for #42\n"
    "\n"
    "- [x] a one ⟦criterion 1⟧\n"
    "- [ ] b two ⟦criterion 2⟧\n"
    "- [ ] c three ⟦criterion 3⟧\n"
).encode()


NOT_DURABLE = "not durable"


def settled(err):
    return NOT_DURABLE if err.count("\n") == 1 and NOT_DURABLE in err.lower() else err


# The commit `ledger-growth.sh plan-sha` prints, faked at the git boundary for every case below: its ledger holds
# PLAN.steps planned steps, or (None) the ledger as it stood when add-ledger-step.sh first read that file in the case.
PLAN = types.SimpleNamespace(steps=None, held={})
PLAN_LOG = "beef plan: scope #42 into 3 steps (#42)\n"


def show_plan(line, cwd=None, **_):
    if PLAN.steps is not None:
        return 0, "".join("- [ ] planned step %d\n" % i for i in range(PLAN.steps)), ""
    path = os.path.join(cwd, line.rsplit(":./", 1)[1])
    if path not in PLAN.held:
        with open(path, "rb") as f:
            PLAN.held[path] = f.read()
    return 0, PLAN.held[path], ""


PLAN_COMMIT = {"git log --format=%H %s": (0, PLAN_LOG, ""), "git show beef:./": show_plan}


@pytest.fixture(autouse=True)
def verified_plan(fake_processes, monkeypatch):
    monkeypatch.setattr(PLAN, "steps", None)
    monkeypatch.setattr(PLAN, "held", {})
    return fake_processes.answers(PLAN_COMMIT)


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


def test_main_refuses_a_ledger_whose_step_carries_two_criterion_tags_naming_the_step_and_writing_nothing_1116(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    seeds = {
        "the anchor": (
            "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n"
            "- [ ] reject an empty title ⟦criterion 1⟧ ⟦criterion 2⟧\n"
        ).encode(),
        "another step": (
            "# Plan for #42\n\n- [x] reject an empty title ⟦criterion 1⟧ ⟦criterion 2⟧\n"
            "- [ ] b two ⟦criterion 2⟧\n"
        ).encode(),
    }
    anchors = {"the anchor": "reject an empty title", "another step": "b two"}
    got = {}
    for name, seed in seeds.items():
        ledger.write_bytes(seed)
        code = add_ledger_step.main([str(ledger), "after", anchors[name], "t"])
        out, err = capsys.readouterr()
        lines = err.splitlines()
        got[name] = (
            code,
            out,
            len(lines),
            bool(lines) and "reject an empty title" in lines[0],
            bool(lines) and "one step serves one criterion" in lines[0].lower(),
            ledger.read_bytes() == seed,
        )
    assert got == {name: (2, "", 1, True, True, True) for name in seeds}


def test_main_given_a_criterion_no_step_carries_tags_every_inserted_line_with_it_and_returns_0_1292(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    code = add_ledger_step.main(["--criterion", "7", str(ledger), "after", "b two", "t", "u"])
    assert (code, settled(capsys.readouterr().err), ledger.read_bytes().decode()) == (
        0,
        NOT_DURABLE,
        "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
        "- [ ] t ⟦added⟧ ⟦criterion 7⟧\n- [ ] u ⟦added⟧ ⟦criterion 7⟧\n- [ ] c three ⟦criterion 3⟧\n",
    )


def test_main_refuses_a_criterion_that_is_not_a_whole_number_of_at_least_1_with_2_and_one_stderr_line_naming_it_writing_nothing_1292(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    got = {}
    for value in ("0", "two", "-1", ""):
        ledger.write_bytes(LEDGER)
        code = add_ledger_step.main(["--criterion", value, str(ledger), "after", "b two", "t"])
        out, err = capsys.readouterr()
        got[value] = (
            code,
            out,
            err.count("\n"),
            err.startswith("add-ledger-step.sh: ") and err.endswith(f" {value}\n"),
            ledger.read_bytes() == LEDGER,
        )
    assert got == {value: (2, "", 1, True, True) for value in ("0", "two", "-1", "")}


def test_main_refusing_too_few_arguments_prints_a_usage_line_naming_the_optional_leading_criterion_1224(capsys, add_ledger_step):
    for argv in ([], ["l.md", "after", "anchor"], ["--criterion", "2", "l.md", "after", "anchor"]):
        code = add_ledger_step.main(argv)
        out, err = capsys.readouterr()
        assert (argv, code, out, err.count("\n"), err.startswith("usage: add-ledger-step.sh [--planned] [--criterion <k>] <ledger-file> ")) == (argv, 2, "", 1, True)


def test_main_refusing_too_few_arguments_prints_a_usage_line_naming_planned_alongside_criterion_1579(capsys, add_ledger_step):
    code = add_ledger_step.main([])
    out, err = capsys.readouterr()
    assert (code, out, err.count("\n"), "--planned" in err, "--criterion" in err) == (2, "", 1, True, True)


def test_main_planned_without_criterion_or_with_a_criterion_a_step_already_serves_refuses_with_2_and_one_stderr_line_writing_nothing_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n- [x] c1\n- [ ] c2\n- [ ] c3\n\n## Blocked by\n")
    got = {}
    for name, flags in (("none", []), ("served", ["--criterion", "2"])):
        ledger.write_bytes(LEDGER)
        code = add_ledger_step.main(["--planned", *flags, str(ledger), "after", "b two", "t"])
        out, err = capsys.readouterr()
        got[name] = (code, out, err.count("\n"), ledger.read_bytes() == LEDGER, "already serves" in err or name == "none")
    assert got == {name: (2, "", 1, True, True) for name in ("none", "served")}


def test_main_planned_criterion_k_beyond_the_spec_files_checkboxes_refuses_with_2_naming_k_writing_nothing_and_filing_no_owed_step_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n- [x] one\n- [ ] two\n- [ ] three\n\n## Blocked by\n")
    code = add_ledger_step.main(["--planned", "--criterion", "5", str(ledger), "after", "b two", "t"])
    out, err = capsys.readouterr()
    assert (code, out, err.count("\n"), "criterion 5" in err, ledger.read_bytes() == LEDGER) == (2, "", 1, True, True)


def test_main_planned_criterion_k_ticked_in_the_spec_file_refuses_with_2_naming_k_writing_nothing_and_filing_no_owed_step_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    boxes = "".join(f"- [ ] c{n}\n" for n in range(1, 7)) + "- [x] c7\n"
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n" + boxes + "\n## Blocked by\n")
    code = add_ledger_step.main(["--planned", "--criterion", "7", str(ledger), "after", "b two", "t"])
    out, err = capsys.readouterr()
    assert (code, out, err.count("\n"), "criterion 7" in err, ledger.read_bytes() == LEDGER) == (2, "", 1, True, True)


def test_main_planned_criterion_k_unticked_in_the_spec_file_and_served_by_no_step_still_inserts_unmarked_steps_and_returns_0_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    boxes = "".join(f"- [x] c{n}\n" for n in range(1, 7)) + "- [ ] c7\n"
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n" + boxes + "\n## Blocked by\n")
    code = add_ledger_step.main(["--planned", "--criterion", "7", str(ledger), "after", "b two", "t", "u"])
    assert (code, settled(capsys.readouterr().err), ledger.read_bytes().decode()) == (
        0,
        NOT_DURABLE,
        "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
        "- [ ] t ⟦criterion 7⟧\n- [ ] u ⟦criterion 7⟧\n- [ ] c three ⟦criterion 3⟧\n",
    )


def test_main_planned_criterion_k_with_no_spec_file_beside_the_ledger_refuses_with_2_naming_that_file_writing_nothing_and_filing_no_owed_step_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    code = add_ledger_step.main(["--planned", "--criterion", "7", str(ledger), "after", "b two", "t"])
    out, err = capsys.readouterr()
    assert (code, out, err.count("\n"), str(tmp_path / "issue-42-spec.md") in err, ledger.read_bytes() == LEDGER) == (2, "", 1, True, True)


def test_main_planned_criterion_k_with_a_directory_in_place_of_the_spec_file_refuses_with_2_naming_that_path_writing_nothing_and_filing_no_owed_step_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").mkdir()
    code = add_ledger_step.main(["--planned", "--criterion", "7", str(ledger), "after", "b two", "t"])
    out, err = capsys.readouterr()
    assert (code, out, err.count("\n"), str(tmp_path / "issue-42-spec.md") in err, ledger.read_bytes() == LEDGER) == (2, "", 1, True, True)


def test_main_planned_criterion_k_ticked_with_a_capital_x_in_the_spec_file_refuses_with_2_naming_k_writing_nothing_and_filing_no_owed_step_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    boxes = "".join(f"- [ ] c{n}\n" for n in range(1, 7)) + "- [X] c7\n"
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n" + boxes + "\n## Blocked by\n")
    code = add_ledger_step.main(["--planned", "--criterion", "7", str(ledger), "after", "b two", "t"])
    out, err = capsys.readouterr()
    assert (code, out, err.count("\n"), "criterion 7" in err, ledger.read_bytes() == LEDGER) == (2, "", 1, True, True)


def test_main_planned_criterion_k_ticked_in_an_indented_box_in_the_spec_file_refuses_with_2_naming_k_writing_nothing_and_filing_no_owed_step_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    """A box ledger.STEP_RE counts as criterion k is ticked by the same pattern, indented or not."""
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    boxes = "".join(f"- [ ] c{n}\n" for n in range(1, 7)) + "  - [x] c7\n"
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n" + boxes + "\n## Blocked by\n")
    code = add_ledger_step.main(["--planned", "--criterion", "7", str(ledger), "after", "b two", "t"])
    out, err = capsys.readouterr()
    assert (code, out, err.count("\n"), "criterion 7 is already ticked" in err, ledger.read_bytes() == LEDGER) == (2, "", 1, True, True)


def test_main_accepts_criterion_k_before_planned_the_same_as_planned_before_criterion_k_1579(tmp_path, monkeypatch, capsys, add_ledger_step):
    got = {}
    for name, flags in (("planned first", ["--planned", "--criterion", "7"]), ("criterion first", ["--criterion", "7", "--planned"])):
        ledger = tmp_path / name / "issue-42.md"
        ledger.parent.mkdir()
        ledger.write_bytes(LEDGER)
        (ledger.parent / "issue-42-spec.md").write_text("## Acceptance criteria\n\n" + "".join(f"- [x] c{n}\n" for n in range(1, 7)) + "- [ ] c7\n\n## Blocked by\n")
        code = add_ledger_step.main([*flags, str(ledger), "after", "b two", "t"])
        got[name] = (code, settled(capsys.readouterr().err), ledger.read_bytes().decode())
    inserted = (
        0,
        NOT_DURABLE,
        "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
        "- [ ] t ⟦criterion 7⟧\n- [ ] c three ⟦criterion 3⟧\n",
    )
    assert got == {"planned first": inserted, "criterion first": inserted}


def test_main_still_refuses_a_second_suite_repair_while_the_one_this_run_inserted_is_pending_3420(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [ ] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "this run already inserted a suite-repair step" in err
    assert "fix the full-suite failure: first.test.sh" in err


def test_main_inserts_a_suite_repair_when_the_only_suite_repair_step_the_ledger_holds_is_a_retired_one_3420(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(
        (
            "# Plan for #42\n"
            "\n"
            "- [x] a one ⟦criterion 1⟧\n"
            "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧ ⟂ retired\n"
            "- [ ] b two ⟦criterion 2⟧\n"
        ).encode()
    )

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, settled(err)) == (0, NOT_DURABLE)
    assert "- [ ] fix the full-suite failure: second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_inserts_a_suite_repair_after_the_last_resume_when_the_ledger_holds_one_from_before_it_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 2, "issue": "42", "event": "resume"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_inserts_a_suite_repair_when_the_only_step_added_after_the_last_resume_is_for_a_non_repair_step_or_this_repair_itself_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] c three ⟦added⟧ ⟦criterion 2⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "resume"},
        {"ts": 2, "issue": "42", "event": "step-added", "step": "b two", "anchor": "b two", "added": "1"},
        {"ts": 3, "issue": "42", "event": "step-added", "step": "c three", "anchor": "c three", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "c three", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_refuses_a_second_suite_repair_inserted_after_the_last_resume_whose_step_added_event_names_only_its_anchor_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    events = [
        {"ts": 1, "issue": "42", "event": "resume"},
        {"ts": 2, "issue": "42", "event": "step-added", "step": "b two", "anchor": "b two", "added": "1"},
        {"ts": 3, "issue": "42", "event": "step-added", "step": "first.test.sh", "anchor": "first.test.sh", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "first.test.sh", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "fix the full-suite failure: first.test.sh" in err


def test_main_refuses_a_third_suite_repair_naming_the_one_this_run_inserted_after_the_last_resume_not_an_earlier_runs_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] fix the full-suite failure: second.test.sh ⟦suite-repair⟧ ⟦criterion 2⟧\n"
        "- [ ] c three ⟦criterion 3⟧\n"
    ).encode()
    ledger.write_bytes(before)
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 2, "issue": "42", "event": "resume"},
        {"ts": 3, "issue": "42", "event": "step-added", "anchor": "b two", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "c three", "fix the full-suite failure: third.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "second.test.sh" in err and "first.test.sh" not in err


def test_main_inserts_a_suite_repair_when_the_one_in_the_ledger_was_added_before_the_second_of_two_resumes_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "resume"},
        {"ts": 2, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 3, "issue": "42", "event": "resume"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_refuses_a_second_suite_repair_in_a_first_run_whose_events_hold_step_added_and_no_resume_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "fix the full-suite failure: first.test.sh" in err


def test_main_inserts_a_suite_repair_when_the_only_earlier_step_this_run_merely_quotes_the_mark_in_its_prose_1613_and_3618_says_durable_on_stderr_not_stdout(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", "")))
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(
        (
            "# Plan for #42\n"
            "\n"
            "- [x] a one ⟦criterion 1⟧\n"
            "- [x] explain why ⟦suite-repair⟧ ends a repair step ⟦added⟧ ⟦criterion 1⟧\n"
            "- [ ] b two ⟦criterion 2⟧\n"
        ).encode()
    )

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: real.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out) == (0, "")
    assert err in ("", "add-ledger-step.sh: the added step is durable (committed in abc1234)\n")
    assert "durable" in err
    assert b"fix the full-suite failure: real.test.sh" in ledger.read_bytes()


def test_main_inserts_a_text_that_only_quotes_the_suite_repair_mark_when_this_run_already_inserted_a_suite_repair_1613(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode())

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "explain why ⟦suite-repair⟧ steps are capped per run"],
    )

    assert (code, settled(err)) == (0, NOT_DURABLE)
    assert "- [ ] explain why ⟦suite-repair⟧ steps are capped per run ⟦added⟧ ⟦criterion 2⟧\n" in ledger.read_text()


def test_main_inserts_a_suite_repair_after_the_last_resume_when_the_step_after_this_runs_anchor_only_quotes_the_mark_1613(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] explain why ⟦suite-repair⟧ steps are capped per run ⟦added⟧ ⟦criterion 2⟧\n"
        "- [ ] c three ⟦criterion 3⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 2, "issue": "42", "event": "resume"},
        {"ts": 3, "issue": "42", "event": "step-added", "anchor": "b two", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "c three", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


UNQUOTED_REPLACES_STEP = (
    "tests/py/test_tick_ledger.py calls veri.tick_ledger.main(argv) for a ticked step, an unmatched matcher and `[]` "
    "and asserts return codes 0, 3 and 2 — every exit inside 0–3: replaces the tick-ledger.sh half of the foreign "
    "ledger-transform code case in skills/tdd/scripts/tests/tick-ledger.test.sh, the clear-refactor-pending.sh case "
    "staying with its assertion unmodified ⟦replaces-case⟧"
)


def test_main_refuses_a_replaces_case_step_with_unreadable_case_names_1538(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    code = add_ledger_step.main([str(ledger), "after", "b two", UNQUOTED_REPLACES_STEP])
    captured = capsys.readouterr()

    assert "tick-ledger.sh half of the foreign ledger-transform code case" in captured.out + captured.err
    assert (code, ledger.read_bytes()) == (1, LEDGER)


def test_main_reads_an_inserted_or_replaced_step_carrying_a_kind_mark_with_that_kind_1614(tmp_path, run_cli, add_ledger_step):
    from veri.ledger import ledger_steps

    for kind in ("full-suite", "human-owed", "diff-checked"):
        for where in ("after", "instead-of"):
            ledger = tmp_path / f"issue-42-{kind}-{where}.md"
            ledger.write_bytes(LEDGER)

            code, out, err = run_cli(
                add_ledger_step,
                [str(ledger), where, "b two", f"check it ⟦{kind}⟧"],
            )

            kinds = {record[6]: record[2] for record in ledger_steps(ledger.read_text())}
            added = [kinds[text] for text in kinds if text.startswith("check it")]
            assert (kind, where, code, added) == (kind, where, 0, [kind])


def test_main_exits_2_naming_the_log_and_the_unreadable_line_when_a_suite_repair_would_follow_an_events_line_that_is_not_utf_8_leaving_the_ledger_1619(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    log = ledger.parent / "events.jsonl"
    log.write_bytes(json.dumps({"ts": 1, "issue": "42", "event": "resume"}).encode() + b"\n\xff\xfe broken\n")

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (2, "", before)
    assert str(log) in err and "broken" in err


def test_main_names_the_log_and_the_unreadable_line_as_its_whole_error_message(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    log = ledger.parent / "events.jsonl"
    log.write_text(json.dumps({"ts": 1, "issue": "42", "event": "resume"}) + "\n{not json\n")

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (2, "", before)
    assert err == f"add-ledger-step.sh: cannot read {log}, line: {{not json\n"


def test_main_replaces_an_added_step_at_the_growth_budget_leaving_the_added_count_unchanged_issue_1631(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(
        "# Plan for #42\n\n"
        "- [ ] a one ⟦criterion 1⟧\n"
        "- [ ] extra one ⟦added⟧ ⟦criterion 1⟧\n"
        "- [ ] extra two ⟦added⟧ ⟦criterion 1⟧\n".encode()
    )

    code = add_ledger_step.main([str(ledger), "instead-of", "extra two", "reworded"])
    capsys.readouterr()

    text = ledger.read_bytes().decode()
    assert (code, text.count("⟦added⟧"), "extra two" in text, "reworded" in text, "## Owed steps" in text) == (0, 2, False, True, False)


def test_shim_header_describes_planned_and_its_exit_2_refusals_and_no_longer_lists_a_criterion_no_step_carries_1579():
    header = "\n".join(line for line in (SCRIPTS / "add-ledger-step.sh").read_text().split("\n") if line.startswith("#"))
    exit2 = header[header.index("# Exit:"):]
    planned = [line for line in header.split("\n") if "--planned" in line]

    assert (
        any("⟦added⟧" in line for line in planned),
        "--planned without --criterion" in exit2,
        "already serves" in exit2,
        "unticked in the issue body" in exit2,
        "readable spec file" in exit2,
        "no ledger step carries" in exit2,
    ) == (True, True, True, True, True, False)


def test_main_refuses_a_replaces_case_step_with_an_unquoted_name_after_a_quoted_one_or_a_trailing_parenthetical_with_one_line_naming_it_1538(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    shapes = []
    for text in (
        "x: replaces 'a', b in t/x.test.sh ⟦replaces-case⟧",
        "x: replaces 'a' (from #12) in t/x.test.sh ⟦replaces-case⟧",
    ):
        ledger.write_bytes(LEDGER)
        code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])
        shapes.append((code, err.count("\n"), text in err, "Traceback" in err, ledger.read_bytes() == LEDGER))

    assert shapes == [(1, 1, True, False, True)] * 2


def test_main_refuses_a_replaces_case_step_mixing_quoted_and_unquoted_names_with_one_line_naming_it_1882(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    text = "x: replaces 'a', b, 'c' in t/x.test.sh ⟦replaces-case⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])

    assert (code, err.count("\n"), text in err, ledger.read_bytes() == LEDGER) == (1, 1, True, True)


def test_main_records_one_step_added_event_per_inserted_line_on_exit_0_and_none_on_exit_2_2130(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    events = tmp_path / "events.jsonl"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first", "second"])
    assert code == 0
    inserted = [line for line in ledger.read_text().split("\n") if "⟦added⟧" in line]
    recorded = [json.loads(raw) for raw in events.read_text().splitlines()] if events.exists() else []
    assert [(e["event"], e["actor"]) for e in recorded] == [("step-added", "add-ledger-step")] * 2
    assert [line in e.values() for e, line in zip(recorded, inserted, strict=True)] == [True, True]

    before = events.read_bytes()
    assert run_cli(add_ledger_step, [str(ledger), "sideways", "b two", "t"])[0] == 2
    assert events.read_bytes() == before


def test_main_writes_each_inserted_step_to_the_tracked_added_file_beside_the_ledger_on_exit_0_and_none_on_exit_2_2130(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    added = tmp_path / "issue-42-added.md"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first", "second"])
    assert code == 0
    inserted = [line for line in ledger.read_text().split("\n") if "⟦added⟧" in line]
    assert len(inserted) == 2
    recorded = added.read_text() if added.exists() else ""
    assert [line in recorded.split("\n") for line in inserted] == [True, True]

    before = added.read_bytes()
    assert run_cli(add_ledger_step, [str(ledger), "sideways", "b two", "t"])[0] == 2
    assert added.read_bytes() == before


def test_main_writes_the_step_added_record_with_an_integer_ts_and_an_awake_reading_2265(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    monkeypatch.delenv("VERI_AWAKE_CLOCK", raising=False)
    monkeypatch.setattr("time.clock_gettime", lambda *_: 4242)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first"])

    assert code == 0
    inserted = [line for line in ledger.read_text().split("\n") if "⟦added⟧" in line]
    record = json.loads((tmp_path / "events.jsonl").read_text().splitlines()[-1])
    assert (record["event"], record["actor"], record["step"]) == ("step-added", "add-ledger-step", inserted[0])
    assert isinstance(record.get("ts"), int)
    assert record["awake"] == 4242


def test_stop_reason_and_metrics_read_a_run_log_holding_an_add_ledger_step_insertion_2265(tmp_path, monkeypatch, run_cli, add_ledger_step):
    run = tmp_path / ".tdd" / "wt" / "42"
    ledger = run / ".tdd" / "issue-42.md"
    events = run / ".tdd" / "events.jsonl"
    ledger.parent.mkdir(parents=True)
    ledger.write_bytes(LEDGER)
    marks = [
        {"ts": 100, "awake": 10, "issue": "42", "event": "step-start", "step": "1"},
        {"ts": 130, "awake": 40, "issue": "42", "event": "step-done", "step": "1"}]
    events.write_text("".join(json.dumps(mark) + "\n" for mark in marks))
    monkeypatch.setenv("VERI_SLEEP_GAP", str(2**50))
    assert run_cli(add_ledger_step, [str(ledger), "after", "b two", "first"])[0] == 0
    with open(events, "a") as f:
        f.write(json.dumps({"ts": 2**40, "awake": 2**40, "issue": "42", "event": "done", "pr": "https://github.com/o/r/pull/9"}) + "\n")

    stopped = run_cli(importlib.import_module("veri.stop_reason"), ["42"], cwd=tmp_path)
    measured = run_cli(importlib.import_module("veri.metrics"), ["42"], cwd=run)

    assert stopped[:2] == (0, "done https://github.com/o/r/pull/9\n")
    assert "KeyError" not in stopped[2]
    assert measured[0] == 0
    assert "the log carries no awake-clock reading" not in measured[1]


def test_main_exits_2_leaving_the_ledger_the_added_file_and_the_events_log_byte_identical_when_the_awake_clock_fails_2322(tmp_path, monkeypatch, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    added = tmp_path / "issue-42-added.md"
    events = tmp_path / "events.jsonl"
    ledger.write_bytes(LEDGER)
    added.write_text("- [ ] earlier ⟦added⟧\n")
    events.write_bytes(b'{"ts": 1, "awake": 1, "event": "step-start"}\n')
    before = (ledger.read_bytes(), added.read_bytes(), events.read_bytes())
    monkeypatch.setenv("VERI_AWAKE_CLOCK", str(tmp_path / "no-such-clock"))

    code, _, stderr = run_cli(add_ledger_step, [str(ledger), "after", "b two", "first"])

    assert (code, "Traceback" in stderr) == (2, False)
    assert (ledger.read_bytes(), added.read_bytes(), events.read_bytes()) == before


def test_main_refuses_an_added_skill_edit_step_whose_spec_requirements_restate_the_units_list_exactly_naming_the_unit_and_leaving_the_ledger(tmp_path, run_cli, add_ledger_step):
    unit = "skills/foo/SKILL.md"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", f"⟦skill-edit⟧ regrade `{unit}` against A1"],
        cwd=tmp_path,
    )

    assert (code, out, unit in err, "row" in err, ledger.read_bytes()) == (2, "", True, True, LEDGER), err


def test_main_accepts_an_added_skill_edit_step_whose_spec_requirements_add_a_row_the_units_list_lacks_inserting_it_marked_added(tmp_path, run_cli, add_ledger_step):
    unit = "skills/foo/SKILL.md"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    step = f"⟦skill-edit⟧ regrade `{unit}` against A1"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)

    inserted = [line for line in ledger.read_text().splitlines() if f"regrade `{unit}`" in line]
    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None) == (0, 1, True), err


def test_main_accepts_an_added_skill_edit_step_whose_spec_requirements_reword_one_row_and_drop_another_inserting_it_marked_added(tmp_path, run_cli, add_ledger_step):
    unit = "skills/foo/SKILL.md"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is navy. | because |\n"
        "| A2 | (dropped) | shape |\n")
    step = f"⟦skill-edit⟧ regrade `{unit}` against A1"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)

    inserted = [line for line in ledger.read_text().splitlines() if f"regrade `{unit}`" in line]
    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None) == (0, 1, True), err


def test_4307_accepts_an_added_skill_edit_step_on_a_backticked_heading_unit_whose_unit_file_exists_inserting_it_marked_added(tmp_path, run_cli, add_ledger_step):
    heading = "Before the Red of a `⟦suite-repair⟧` step — is the suite still red?"
    unit = f"skills/foo/SKILL.md#{heading}"
    (tmp_path / "skills/foo").mkdir(parents=True)
    (tmp_path / "skills/foo/SKILL.md").write_text(f"#### {heading}\n\nThe widget is blue.\n")
    (tmp_path / "skills/foo/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    step = f"⟦skill-edit⟧ regrade `{unit}` against A1"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)

    inserted = [line for line in ledger.read_text().splitlines() if f"regrade `{unit}`" in line]
    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None) == (0, 1, True), err


def test_main_refuses_a_text_already_holding_a_criterion_tag_naming_it_and_inserting_none_of_the_batch_2713(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    tag = "⟦criterion 1⟧"

    for flags in ([], ["--criterion", "3"]):
        for texts in (["some step " + tag], ["fine step", "some step " + tag], ["some step " + tag, "fine step"]):
            code, out, err = run_cli(add_ledger_step, [*flags, str(ledger), "after", "b two", *texts])
            assert (flags, texts, code, out, tag in err, ledger.read_bytes()) == (flags, texts, 2, "", True, LEDGER)


def test_2749_a_growing_call_emits_a_plan_event_with_the_new_step_total_and_the_issue_from_the_file_name(tmp_path, run_cli, add_ledger_step):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-2749.md"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "t"])

    events = [json.loads(row) for row in (tdd / "events.jsonl").read_text().splitlines()]
    plans = [(e["event"], e["issue"], e["steps"]) for e in events if e["event"] == "plan"]
    assert (code, plans) == (0, [("plan", "2749", "4")])


def test_2749_a_growing_call_given_a_relative_ledger_path_writes_the_plan_event_to_the_ledgers_own_events_file(tmp_path, monkeypatch, run_cli, add_ledger_step):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "issue-2749.md").write_bytes(LEDGER)
    monkeypatch.chdir(tdd)

    code, _, _ = run_cli(add_ledger_step, ["issue-2749.md", "after", "b two", "t"])

    path = tdd / "events.jsonl"
    events = [json.loads(row) for row in path.read_text().splitlines()] if path.exists() else []
    plans = [(e["event"], e["steps"]) for e in events if e["event"] == "plan"]
    assert (code, plans, (tdd / ".tdd").exists()) == (0, [("plan", "4")], False)


def test_2937_a_skill_edit_step_naming_no_backticked_unit_path_exits_2_with_one_stderr_line_naming_it_leaving_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### skills/vgroom/SKILL.md\n")

    try:
        code, out, err = run_cli(
            add_ledger_step,
            [str(ledger), "after", "b two", "⟦skill-edit⟧ regrade skills/vgroom/SKILL.md against A1"],
            cwd=tmp_path,
        )
    except TypeError as crash:
        pytest.fail(f"crashed with TypeError: {crash}")

    lines = err.splitlines()
    assert (code, out, len(lines), "backtick" in err, "TypeError" in err or "Traceback" in err, ledger.read_bytes()) == (2, "", 1, True, False, LEDGER), err


def test_3709_a_skill_edit_step_with_leading_whitespace_and_no_unit_is_refused_like_the_unspaced_one(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### skills/vgroom/SKILL.md\n")
    step = "⟦skill-edit⟧ regrade skills/vgroom/SKILL.md against A1"

    plain = run_cli(add_ledger_step, [str(ledger), "after", "b two", step], cwd=tmp_path)
    spaced = run_cli(add_ledger_step, [str(ledger), "after", "b two", "  \t" + step], cwd=tmp_path)

    assert (plain[0], plain[1], "backtick" in plain[2]) == (2, "", True), plain
    assert (spaced[0], spaced[1], "backtick" in spaced[2], ledger.read_bytes()) == (2, "", True, LEDGER), spaced


def test_3314_a_batch_with_one_text_holding_the_refactor_pending_delimiter_exits_2_inserting_none_of_it(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    for texts in (["fine step", "a ⟂ b", "other step"], ["a ⟂ b", "fine step"], ["fine step", "a ⟂ b"]):
        code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", *texts], cwd=tmp_path)
        assert (texts, code, out, " ⟂ " in err, ledger.read_bytes()) == (texts, 2, "", True, LEDGER), err


def test_3314_texts_without_the_refactor_pending_delimiter_are_inserted_with_exit_0_each_marked_added_and_counted_by_ledger_growth(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    plan = tmp_path / "plan.md"
    ledger.write_bytes(LEDGER)
    plan.write_bytes(LEDGER)
    growth = importlib.import_module("veri.ledger_growth")

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "do X", "do Y⟂Z"], cwd=tmp_path)
    lines = ledger.read_bytes().decode().split("\n")
    within = run_cli(growth, [str(plan), str(ledger)], cwd=tmp_path)

    assert (code, lines[4:6], within[0]) == (
        0, ["- [ ] do X ⟦added⟧ ⟦criterion 2⟧", "- [ ] do Y⟂Z ⟦added⟧ ⟦criterion 2⟧"], 0), (err, within)


def test_main_refuses_a_diff_checked_step_that_would_carry_no_criterion_naming_the_tag_and_still_accepts_one_with_it_3438(tmp_path, monkeypatch, capsys, add_ledger_step):
    from veri.ledger import ledger_steps

    ledger = tmp_path / "issue-42.md"
    untagged = "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [ ] b two\n".encode()
    ledger.write_bytes(untagged)
    code = add_ledger_step.main([str(ledger), "after", "b two", "x ⟦diff-checked⟧"])
    refused = (code, capsys.readouterr().err, ledger.read_bytes() == untagged)
    assert (refused[0], "needs a ⟦criterion k⟧ tag" in refused[1], refused[2]) == (2, True, True)

    ledger.write_bytes(LEDGER)
    code = add_ledger_step.main([str(ledger), "after", "b two", "x ⟦diff-checked⟧"])
    capsys.readouterr()
    record = [r for r in ledger_steps(ledger.read_text()) if "x ⟦diff-checked⟧" in r[6]]
    assert (code, [(r[2], r[4], r[5]) for r in record]) == (0, [("diff-checked", "1", "2")])


def test_6741_main_inserts_an_early_code_diff_checked_text_with_no_criterion_tag_before_a_step_that_has_none(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    untagged = "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [ ] b two\n".encode()
    ledger.write_bytes(untagged)

    other = run_cli(add_ledger_step, [str(ledger), "before", "b two", "x ⟦diff-checked⟧"])
    other = (other[0], ledger.read_bytes() == untagged)
    code, out, err = run_cli(add_ledger_step, [str(ledger), "before", "b two", "x ⟦early-code⟧ ⟦diff-checked⟧"])

    assert (other, code, out, ledger.read_text().split("\n")[3:5]) == (
        (2, True), 0, "", ["- [ ] x ⟦early-code⟧ ⟦diff-checked⟧ ⟦added⟧", "- [ ] b two"]), err


def test_main_adds_a_step_that_only_mentions_the_skill_edit_mark_in_its_prose_as_a_plain_step_3544(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### .tdd/issue-1.md\n")
    text = "document the ⟦skill-edit⟧ marker in `.tdd/issue-1.md`"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ] " + text)]
    assert (code, settled(err), added) == (0, NOT_DURABLE, ["- [ ] " + text + " ⟦added⟧ ⟦criterion 2⟧"])


def test_main_refuses_a_trailing_skill_edit_step_whose_unit_file_is_missing_naming_the_unit_without_a_traceback_3544(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### .tdd/issue-1.md\n")
    text = "regrade `.tdd/issue-1.md` ⟦skill-edit⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    assert (code, ".tdd/issue-1.md" in err, "Traceback" in err or "FileNotFoundError" in err, ledger.read_bytes()) == (2, True, False, LEDGER), err


def test_main_refuses_a_skill_edit_step_whose_only_backticked_token_is_not_a_path_saying_no_unit_path_was_found_leaving_the_ledger_3564(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### skills/tdd/SCRIPTS.md\n")
    text = "⟦skill-edit⟧ regrade `parked` rows in skills/tdd/SCRIPTS.md"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    assert (code, out, "no unit path" in err, ledger.read_bytes()) == (2, "", True, LEDGER), err


def test_main_takes_a_bare_md_file_after_a_non_path_backticked_token_as_the_unit_naming_it_and_not_the_token_3564(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### README.md\n")
    text = "⟦skill-edit⟧ regrade `parked` rows in `README.md`"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)

    assert (code, "README.md: the unit file does not exist" in err, "no unit path" in err, "parked:" in err, ledger.read_bytes()) == (2, True, False, False, LEDGER), err


def test_main_takes_the_first_path_shaped_backticked_token_as_the_unit_skipping_an_earlier_non_path_one_3564(tmp_path, run_cli, add_ledger_step):
    unit = "skills/tdd/SCRIPTS.md"
    (tmp_path / "skills/tdd").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    (tmp_path / "skills/tdd/REQUIREMENTS.md").write_text(
        f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text(
        f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n"
        "| A2 | The widget is round. | shape |\n")
    text = f"⟦skill-edit⟧ regrade `parked` rows in `{unit}`"
    only_non_path = "⟦skill-edit⟧ regrade `parked` rows in the scripts doc"

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text], cwd=tmp_path)
    inserted = [line for line in ledger.read_text().splitlines() if f"`{unit}`" in line]
    refused, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", only_non_path], cwd=tmp_path)

    assert (code, len(inserted), "⟦added⟧" in inserted[0] if inserted else None, refused) == (0, 1, True, 2), err


def test_main_refuses_a_restating_skill_edit_step_naming_the_path_shaped_unit_and_never_an_earlier_non_path_token_3564(tmp_path, run_cli, add_ledger_step):
    unit = "skills/tdd/SCRIPTS.md"
    (tmp_path / "skills/tdd").mkdir(parents=True)
    (tmp_path / unit).write_text("The widget is blue.\n")
    rows = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    (tmp_path / "skills/tdd/REQUIREMENTS.md").write_text(f"## {unit}\n\n{rows}")
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text(f"## Problem\n\nText.\n\n## Requirements\n\n### {unit}\n\n{rows}")

    code, out, err = run_cli(
        add_ledger_step, [str(ledger), "after", "b two", f"⟦skill-edit⟧ regrade `parked` rows in `{unit}`"], cwd=tmp_path)

    assert (code, out, f"{unit}: the issue's Requirements restate" in err, "parked" in err, ledger.read_bytes()) == (2, "", True, False, LEDGER), err


def test_main_takes_a_slash_only_backticked_token_after_a_non_path_one_as_the_unit_naming_it_3564(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "l.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "l-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### scripts/foo.sh\n")

    code, out, err = run_cli(
        add_ledger_step, [str(ledger), "after", "b two", "⟦skill-edit⟧ regrade `parked` rows in `scripts/foo.sh`"], cwd=tmp_path)

    assert (code, out, "scripts/foo.sh: the unit file does not exist" in err, "parked" in err, "no unit path" in err, ledger.read_bytes()) == (2, "", True, False, False, LEDGER), err


def test_spec_criteria_reads_the_section_as_tick_issue_criterion_does_last_heading_unfenced_crlf_tolerant(tmp_path, run_cli, add_ledger_step):
    fence = "`" * 3
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    spec = tmp_path / "issue-42-spec.md"
    got = {}
    for name, text in {
        "crlf": "## Acceptance criteria\r\n\r\n- [x] c1\r\n- [ ] c2\r\n",
        "fenced": f"## Acceptance criteria\n\n- [x] c1\n{fence}\n- [ ] fake\n{fence}\n- [ ] c2\n",
        "second heading": "## Acceptance criteria\n\n- [ ] old\n\n## Notes\n\n## Acceptance criteria\n\n- [x] c1\n- [ ] c2\n",
        "h1 ends": "## Acceptance criteria\n\n- [x] c1\n- [ ] c2\n\n# Other\n\n- [ ] stray\n",
    }.items():
        spec.write_text(text)
        got[name] = [
            run_cli(add_ledger_step, ["--planned", "--criterion", k, str(ledger), "after", "b two", "d four"])[::2]
            for k in ("1", "3")
        ]
    refusals = [
        (2, "criterion 1 is already ticked in the issue body\n"),
        (2, "criterion 3 is not in the issue body (2 criteria)\n"),
    ]
    assert {n: [(c, e.split("--planned: ", 1)[-1]) for c, e in v] for n, v in got.items()} == {
        n: refusals for n in ("crlf", "fenced", "second heading", "h1 ends")}
    assert ledger.read_bytes() == LEDGER


def test_add_refuses_an_empty_path_position_or_anchor_with_the_usage_line_and_exit_2(tmp_path, capsys, add_ledger_step):
    for args in (("", "after", "b two"), (str(tmp_path / "l.md"), "", "b two"), (str(tmp_path / "l.md"), "after", "")):
        code = add_ledger_step.add(add_ledger_step.Request(*args, ("t",)))
        captured = capsys.readouterr()
        assert (args, code, captured.out, captured.err) == (args, 2, "", USAGE)


LINT_LEDGER = (
    "# Plan for #42\n"
    "\n"
    "- [x] a one ⟦criterion 1⟧\n"
    "- [x] make `ruff check .` pass: E501 line too long ⟦diff-checked⟧ ⟦lint-repair⟧ ⟦added⟧ ⟦criterion 1⟧\n"
    "- [x] b two ⟦criterion 2⟧\n"
).encode()


def test_4123_a_second_lint_repair_in_one_run_exits_1_naming_the_first_and_leaves_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LINT_LEDGER)

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "make `ruff check .` pass: F401 unused import ⟦diff-checked⟧ ⟦lint-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", LINT_LEDGER)
    assert "this run already inserted a lint-repair step" in err and "E501 line too long" in err


def test_4123_a_lint_repair_is_inserted_beside_a_suite_repair_this_run_and_a_suite_repair_beside_a_lint_repair(tmp_path, run_cli, add_ledger_step):
    for earlier, text in (("fix the full-suite failure: first.test.sh ⟦suite-repair⟧", "make `ruff check .` pass: F401 ⟦diff-checked⟧ ⟦lint-repair⟧"),
                          ("make `ruff check .` pass: E501 ⟦diff-checked⟧ ⟦lint-repair⟧ ⟦added⟧", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧")):
        ledger = tmp_path / "issue-42.md"
        ledger.write_bytes(("# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n"
                            f"- [x] {earlier} ⟦criterion 1⟧\n- [x] b two ⟦criterion 2⟧\n").encode())

        code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])

        assert (code, settled(err)) == (0, NOT_DURABLE), (earlier, err)
        assert text in ledger.read_text()


def test_4123_a_lint_repair_step_carries_added(tmp_path, monkeypatch, run_cli, add_ledger_step):
    text = "make `ruff check .` pass: E501 line too long ⟦diff-checked⟧ ⟦lint-repair⟧"
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "a one", text])

    assert (code, settled(err)) == (0, NOT_DURABLE)
    assert f"- [ ] {text} ⟦added⟧ ⟦criterion 1⟧\n" in ledger.read_text()


def test_4547_instead_of_on_the_open_step_leaves_no_verdict_exit_file_of_the_replaced_step(tmp_path, add_ledger_step):
    """#4547: a `.tdd/verdict-<phase>.exit` names no step, so the one the replaced open step's verifier left would be
    read as the replacement's verdict."""
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    for phase in ("red", "green"):
        (tmp_path / ("verdict-%s.exit" % phase)).write_text("1\n")

    assert add_ledger_step.main([str(ledger), "instead-of", "b two", "b two"]) == 0

    assert sorted(p.name for p in tmp_path.glob("verdict-*.exit")) == []


def test_4547_instead_of_on_a_step_after_the_open_one_leaves_the_open_steps_verdict_exit_file(tmp_path, add_ledger_step):
    """#4547: the exit file is the open step's, so replacing a later step must not erase its verdict."""
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "verdict-green.exit").write_text("1\n")

    assert add_ledger_step.main([str(ledger), "instead-of", "c three", "c three"]) == 0

    assert (tmp_path / "verdict-green.exit").read_text() == "1\n"


def test_4547_instead_of_leaves_the_rejected_wait_record_naming_the_open_step_when_it_replaces_a_later_one(
        tmp_path, add_ledger_step):
    """#4547: only the replaced step's `<stage>-rejected` record goes; the open step's own record stays."""
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    record = tmp_path / "issue-42-green-half-rejected-wait"
    record.write_text('{"conductor": null, "at": "verdict-green", "values": {}, "step": "b two ⟦criterion 2⟧"}')

    assert add_ledger_step.main([str(ledger), "instead-of", "c three", "c three"]) == 0

    assert record.exists()


def test_4709_main_adds_a_step_only_quoting_diff_checked_in_its_prose_after_an_untagged_anchor(tmp_path, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes("# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [ ] b two\n".encode())

    code = add_ledger_step.main([str(ledger), "after", "b two", "document the `⟦diff-checked⟧` mark in `a.md`"])

    err = capsys.readouterr().err
    assert (code, "- [ ] document the `⟦diff-checked⟧` mark in `a.md` ⟦added⟧" in ledger.read_text()) == (0, True), err


def test_main_before_inserts_an_untagged_diff_checked_text_with_the_anchor_criterion_and_refuses_a_tagged_one_4728(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    text = "make `test_split_rounds_half_cents` observe the rounding ⟦diff-checked⟧"

    refused = run_cli(add_ledger_step, [str(ledger), "before", "c three", text + " ⟦criterion 3⟧"])
    refused = (refused[0], refused[1], "⟦criterion 3⟧" in refused[2], ledger.read_bytes() == LEDGER)
    code, out, _ = run_cli(add_ledger_step, [str(ledger), "before", "c three", text])

    assert (refused, code, out, ledger.read_text().split("\n")[4:6]) == (
        (2, "", True, True),
        0,
        "",
        ["- [ ] " + text + " ⟦added⟧ ⟦criterion 3⟧", "- [ ] c three ⟦criterion 3⟧"],
    )


def test_4760_main_appends_a_quality_repair_step_with_no_added(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    text = "fix POSSIBLE-BUG: test_a.py::test_b expects 1, code yields 2 ⟦diff-checked⟧ ⟦quality-repair⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "c three", text])

    assert (code, out, settled(err), ledger.read_bytes().decode()) == (
        0, "", NOT_DURABLE, LEDGER.decode() + f"- [ ] {text} ⟦criterion 3⟧\n")


def test_4953_main_inserts_added_steps_past_the_verified_plans_step_count_one_call_after_another_each_with_exit_0_and_writes_no_owed_steps(
        tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    texts = ["grown %d" % i for i in range(5)]

    codes = [run_cli(add_ledger_step, [str(ledger), "after", "c three", text])[0] for text in texts]

    text = ledger.read_bytes().decode()
    assert (codes, text.count("⟦added⟧"), "## Owed steps" in text) == ([0] * 5, 5, False)


def test_4953_main_inserts_the_same_steps_with_exit_0_when_the_retired_growth_knobs_are_set_malformed_or_to_zero(
        tmp_path, run_cli, add_ledger_step):
    percent = "VERI_STEP_GROWTH" + "_PERCENT"
    ledger = tmp_path / "issue-42.md"
    outcomes = []
    for env in (None, {percent: "abc"}, {percent: "0"}, {"VERI_STEP_GROWTH": "18"}):
        ledger.write_bytes(LEDGER)
        code = run_cli(add_ledger_step, [str(ledger), "after", "c three", "grown one", "grown two"], env=env)[0]
        outcomes.append((code, ledger.read_bytes().decode()))

    grown = LEDGER.decode() + "- [ ] grown one ⟦added⟧ ⟦criterion 3⟧\n- [ ] grown two ⟦added⟧ ⟦criterion 3⟧\n"
    assert outcomes == [(0, grown)] * 4


def test_5472_instead_of_with_the_same_text_leaves_the_inserted_step_a_fresh_green_revise_budget(tmp_path, add_ledger_step):
    revise = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.write_bytes(LEDGER)
    step = "b two ⟦criterion 2⟧"
    mark = {"event": "revise", "actor": "conductor", "step": step, "phase": "green", "attempt": "1", "budget": "2"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"))))

    code = add_ledger_step.add(add_ledger_step.Request(str(ledger), "instead-of", "b two", ("b two", "other")))

    assert code == 0
    assert revise.spent(str(tmp_path), "b two ⟦added⟧ ⟦criterion 2⟧", "green") == 0


def test_5609_a_diff_checked_branch_repair_text_after_an_anchor_with_no_criterion_tag_exits_0_inserting_it_with_none(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes("# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [x] regrade `skills/x/SKILL.md` ⟦skill-edit⟧\n".encode())
    text = "fix what verify-branch rejected: x ⟦diff-checked⟧ ⟦branch-repair⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "regrade", text])
    inserted = [row for row in ledger.read_text().split("\n") if "branch-repair" in row]

    assert (code, len(inserted), any("⟦criterion" in row for row in inserted)) == (0, 1, False), err


def test_6039_a_diff_checked_suite_repair_text_after_an_anchor_with_no_criterion_tag_exits_0_inserting_it_with_none(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    untagged = "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [x] b two\n"
    ledger.write_bytes(untagged.encode())
    text = "fix the static-analysis finding ⟦suite-repair⟧ ⟦diff-checked⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])

    assert (code, out, ledger.read_bytes().decode()) == (0, "", untagged + f"- [ ] {text}\n"), err


def test_6039_a_second_diff_checked_suite_repair_in_one_run_exits_1_naming_the_first_and_leaves_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    first = "fix the static-analysis finding in first.go ⟦suite-repair⟧ ⟦diff-checked⟧"
    before = f"# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [x] b two\n- [x] {first}\n".encode()
    ledger.write_bytes(before)
    text = "fix the static-analysis finding in second.go ⟦suite-repair⟧ ⟦diff-checked⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])

    assert (code, out, ledger.read_bytes()) == (1, "", before), err
    assert "this run already inserted a suite-repair step" in err and first in err


def test_6094_a_diff_checked_text_before_an_untagged_repair_anchor_exits_0_inserting_it_with_no_criterion_tag(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    head = "# Plan for #42\n\n- [x] a step ⟦criterion 1⟧\n"
    text = "update case a.py::t ⟦diff-checked⟧"

    got, expected = {}, {}
    for mark in ("ci-repair", "suite-repair", "branch-repair"):
        anchor = f"- [ ] fix the failure ⟦{mark}⟧\n"
        ledger.write_bytes((head + anchor).encode())
        code, _, _ = run_cli(add_ledger_step, [str(ledger), "before", "fix the failure", text])
        got[mark] = (code, ledger.read_bytes().decode())
        expected[mark] = (0, head + f"- [ ] {text} ⟦added⟧\n" + anchor)

    assert got == expected


def test_6094_a_diff_checked_text_before_an_untagged_anchor_that_is_no_repair_step_exits_2_leaving_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    text = "update case a.py::t ⟦diff-checked⟧"
    quoting = [f"explain why ⟦{mark}⟧ ends a repair step" for mark in ("ci-repair", "suite-repair", "branch-repair")]

    got, expected = {}, {}
    for anchor in ("fix the failure", *quoting):
        before = f"# Plan for #42\n\n- [x] a step ⟦criterion 1⟧\n- [ ] {anchor}\n".encode()
        ledger.write_bytes(before)
        code, _, err = run_cli(add_ledger_step, [str(ledger), "before", anchor, text])
        got[anchor] = (code, "needs a ⟦criterion k⟧ tag" in err, ledger.read_bytes())
        expected[anchor] = (2, True, before)

    assert got == expected


def test_6094_a_diff_checked_text_before_a_repair_anchor_carries_the_anchor_criterion_tag_or_the_given_one(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    head = "# Plan for #42\n\n- [x] a step ⟦criterion 1⟧\n"
    text = "update case a.py::t ⟦diff-checked⟧"

    got, expected = {}, {}
    for mark in ("ci-repair", "suite-repair", "branch-repair"):
        for tag, flags, k in ((" ⟦criterion 2⟧", [], "2"),
                              (" ⟦criterion 2⟧", ["--criterion", "3"], "3"),
                              ("", ["--criterion", "3"], "3")):
            anchor = f"- [ ] fix the failure ⟦{mark}⟧{tag}\n"
            ledger.write_bytes((head + anchor).encode())
            code, _, _ = run_cli(add_ledger_step, [*flags, str(ledger), "before", "fix the failure", text])
            got[mark, tag, k] = (code, ledger.read_bytes().decode())
            expected[mark, tag, k] = (0, head + f"- [ ] {text} ⟦added⟧ ⟦criterion {k}⟧\n" + anchor)

    assert got == expected


def test_6094_a_diff_checked_text_before_a_ticked_repair_anchor_with_no_criterion_tag_exits_2_leaving_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    text = "update case a.py::t ⟦diff-checked⟧"

    got, expected = {}, {}
    for mark in ("ci-repair", "suite-repair", "branch-repair"):
        before = f"# Plan for #42\n\n- [x] a step ⟦criterion 1⟧\n- [x] fix the failure ⟦{mark}⟧\n".encode()
        ledger.write_bytes(before)
        code, _, err = run_cli(add_ledger_step, [str(ledger), "before", "fix the failure", text])
        got[mark] = (code, "needs a ⟦criterion k⟧ tag" in err, ledger.read_bytes())
        expected[mark] = (2, True, before)

    assert got == expected


def test_6185_main_under_a_live_conductor_that_is_not_an_ancestor_commits_the_added_step(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", "")))
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it ⟦quality-repair⟧"])

    paths = [str(ledger), str(tmp_path / "issue-42-added.md")]
    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, writes) == (0, [["git", "add", "--", *paths], ["git", "commit", "-q", "-m", "plan: step added while the conductor is live", "--", *paths]])
    assert "fix it ⟦quality-repair⟧" in ledger.read_text()


def test_6357_main_under_a_live_conductor_commits_the_added_step_when_the_verify_pid_files_process_has_ended(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())

    def kill(pid, sig):
        if pid == 111:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, "Fri Dec 25 01:02:50 2026\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    paths = [str(ledger), str(ledger.parent / "issue-42-added.md")]
    add = ["git", "add", "--", *paths]
    commit = ["git", "commit", "-q", "-m", "plan: step added while the conductor is live", "--", *paths]
    got = {}
    for name, pid in (("answers no signal", 111), ("another start time", 222)):
        ledger.write_bytes(LEDGER)
        (ledger.parent / "verify-red.pid").write_text(f"{pid}\nFri Dec 25 01:00:00 2026\n")
        before = len(git.argvs)
        code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])
        writes = [argv for argv in git.argvs[before:] if argv[:2] in (["git", "add"], ["git", "commit"])]
        got[name] = (code, writes, ledger.read_bytes().decode().split("\n")[4])

    kept = (0, [add, commit], "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧")
    assert got == {"answers no signal": kept, "another start time": kept}


def test_6357_main_under_a_live_conductor_refuses_with_2_changing_nothing_while_a_verify_pid_files_process_is_live(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, "Fri Dec 25 01:00:00 2026\n", "")))
    got = {}
    for phase in ("red", "green"):
        tdd = tmp_path / phase / ".tdd"
        tdd.mkdir(parents=True)
        ledger = tdd / "issue-42.md"
        ledger.write_bytes(LEDGER)
        (tdd / f"verify-{phase}.pid").write_text("111\nFri Dec 25 01:00:00 2026\n")

        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

        got[phase] = (code, ledger.read_bytes(), sorted(os.listdir(tdd)), f"verify-{phase}" in err, "again" in err)

    commits = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    kept = {phase: (2, LEDGER, sorted(["issue-42.md", f"verify-{phase}.pid"]), True, True) for phase in ("red", "green")}
    assert (got, commits) == (kept, [])


def test_6687_main_under_a_live_conductor_refuses_with_2_changing_nothing_while_a_live_verify_pid_has_a_recorded_exit_file(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)
    (ledger.parent / "verify-red.pid").write_text(f"111\n{started}\n")
    (ledger.parent / "verify-red.exit").write_text("0\n")

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, ledger.read_bytes(), sorted(os.listdir(ledger.parent)), "verify-red" in err, writes) == (
        2, LEDGER, ["issue-42.md", "verify-red.exit", "verify-red.pid"], True, [])


def test_6091_add_given_a_request_and_no_options_inserts_marked_added_steps_with_the_anchor_criterion(tmp_path, capsys, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)

    code = add_ledger_step.add(add_ledger_step.Request(str(ledger), "before", "b two", ("t", "u")))

    captured = capsys.readouterr()
    assert (code, captured.out, settled(captured.err)) == (0, "", NOT_DURABLE)
    assert ledger.read_bytes().decode().split("\n")[3:6] == [
        "- [ ] t ⟦added⟧ ⟦criterion 2⟧",
        "- [ ] u ⟦added⟧ ⟦criterion 2⟧",
        "- [ ] b two ⟦criterion 2⟧",
    ]
    events = [json.loads(line)["event"] for line in (ledger.parent / "events.jsonl").read_text().splitlines()]
    assert (events.count("step-added"), events.count("plan")) == (2, 1)


def test_6091_add_given_a_request_and_options_tags_with_the_criterion_and_leaves_only_planned_steps_unmarked(tmp_path, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n" + "".join(f"- [ ] c{n}\n" for n in range(1, 5)))
    got = {}
    for name, options in (("criterion", add_ledger_step.Options(criterion="4")),
                          ("planned", add_ledger_step.Options(criterion="4", planned=True))):
        ledger.write_bytes(LEDGER)
        code = add_ledger_step.add(add_ledger_step.Request(str(ledger), "after", "c three", ("new",)), options)
        got[name] = (code, ledger.read_bytes().decode().split("\n")[5])

    assert got == {
        "criterion": (0, "- [ ] new ⟦added⟧ ⟦criterion 4⟧"),
        "planned": (0, "- [ ] new ⟦criterion 4⟧"),
    }


def test_6091_add_given_a_request_checks_a_skill_edit_unit_unless_options_say_regrade(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### gone.md\n")
    monkeypatch.chdir(tmp_path)
    request = add_ledger_step.Request(str(ledger), "after", "b two", ("⟦skill-edit⟧ regrade `gone.md`",))

    refused = add_ledger_step.add(request)
    assert (refused, "gone.md" in capsys.readouterr().err, ledger.read_bytes()) == (2, True, LEDGER)

    code = add_ledger_step.add(request, add_ledger_step.Options(regrade=True))
    assert (code, "regrade `gone.md`" in ledger.read_text()) == (0, True)


def test_6091_add_given_a_request_commits_under_a_live_conductor_unless_options_say_not_to(tmp_path, monkeypatch, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", "")))
    ledger = tmp_path / "issue-42.md"
    request = add_ledger_step.Request(str(ledger), "after", "b two", ("t",))
    got = {}
    for name, given in (("default", ()), ("off", (add_ledger_step.Options(commit=False),))):
        ledger.write_bytes(LEDGER)
        before = len(git.argvs)
        code = add_ledger_step.add(request, *given)
        got[name] = (code, sum(argv[:2] == ["git", "commit"] for argv in git.argvs[before:]))

    assert got == {"default": (0, 1), "off": (0, 0)}


def test_6091_add_given_a_request_answers_2_for_a_refusal_and_1_for_a_second_suite_repair_leaving_the_ledger(tmp_path, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    before = LEDGER + "- [ ] fix first.test.sh ⟦suite-repair⟧ ⟦criterion 3⟧\n".encode()
    ledger.write_bytes(before)
    got = {}
    for name, where, anchor, text in (("empty anchor", "after", "", "t"),
                                      ("unmatched anchor", "after", "zzz", "t"),
                                      ("second repair", "after", "b two", "fix second.test.sh ⟦suite-repair⟧")):
        code = add_ledger_step.add(add_ledger_step.Request(str(ledger), where, anchor, (text,)))
        got[name] = (code, capsys.readouterr().err)

    assert got == {
        "empty anchor": (2, USAGE),
        "unmatched anchor": (2, "add-ledger-step.sh: anchor matches no single step: zzz\n"),
        "second repair": (1, "add-ledger-step.sh: this run already inserted a suite-repair step: "
                             "- [ ] fix first.test.sh ⟦suite-repair⟧ ⟦criterion 3⟧\n"),
    }
    assert ledger.read_bytes() == before


def test_6357_a_live_verify_pid_with_no_live_conductor_or_an_ancestor_one_inserts_the_step_uncommitted_and_exits_0(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: {1})
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    (ledger.parent / "verify-red.pid").write_text(f"111\n{started}\n")
    got = {}
    for name, conductor in (("no live conductor", None), ("conductor is an ancestor", "1")):
        monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree, found=conductor: found)
        ledger.write_bytes(LEDGER)
        before = len(git.argvs)
        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])
        writes = [argv for argv in git.argvs[before:] if argv[:2] in (["git", "add"], ["git", "commit"])]
        got[name] = (code, writes, ledger.read_bytes().decode().split("\n")[4], settled(err))

    uncommitted = (0, [], "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧", NOT_DURABLE)
    assert got == {"no live conductor": uncommitted, "conductor is an ancestor": uncommitted}


def test_6422_a_diff_checked_quality_repair_text_after_a_last_step_with_no_criterion_tag_exits_0_inserting_it_with_none(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    untagged = "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [x] rename only ⟦diff-checked⟧\n"
    ledger.write_bytes(untagged.encode())
    text = "fix the bug a strengthened test found: x ⟦diff-checked⟧ ⟦quality-repair⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "rename only", text])

    assert (code, out, ledger.read_bytes().decode()) == (0, "", untagged + f"- [ ] {text}\n"), err


def test_6422_an_ordinary_diff_checked_text_after_a_last_step_with_no_criterion_tag_exits_2_leaving_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    untagged = "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [x] rename only ⟦diff-checked⟧\n".encode()
    ledger.write_bytes(untagged)

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "rename only", "fix the bug: x ⟦diff-checked⟧"])

    assert (code, out, "needs a ⟦criterion k⟧ tag" in err, ledger.read_bytes()) == (2, "", True, untagged), err


def test_6687_main_refuses_with_2_changing_nothing_while_a_verdict_pid_files_process_is_live_after_the_reviewer_has_exited(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"

    def kill(pid, sig):
        if pid == 111:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    got = {}
    for name, conductor, ancestors in (("outside conductor", "1", set()),
                                       ("ancestor conductor", "1", {1}),
                                       ("no conductor", None, set())):
        monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree, found=conductor: found)
        monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda found=ancestors: found)
        tdd = tmp_path / name / ".tdd"
        tdd.mkdir(parents=True)
        ledger = tdd / "issue-42.md"
        ledger.write_bytes(LEDGER)
        (tdd / "verify-red.pid").write_text(f"111\n{started}\n")
        (tdd / "verdict-red.pid").write_text(f"222\n{started}\n")

        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

        got[name] = (code, ledger.read_bytes(), sorted(os.listdir(tdd)), "verdict-red" in err)

    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    kept = (2, LEDGER, ["issue-42.md", "verdict-red.pid", "verify-red.pid"], True)
    assert (got, writes) == ({"outside conductor": kept, "ancestor conductor": kept, "no conductor": kept}, [])


def test_6687_main_under_a_live_conductor_commits_the_added_step_when_the_verdict_pid_files_process_has_ended(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())

    def kill(pid, sig):
        if pid == 111:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(os, "kill", kill)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, "Fri Dec 25 01:02:50 2026\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    paths = [str(ledger), str(ledger.parent / "issue-42-added.md")]
    add = ["git", "add", "--", *paths]
    commit = ["git", "commit", "-q", "-m", "plan: step added while the conductor is live", "--", *paths]
    got = {}
    for name, pid in (("answers no signal", 111), ("another start time", 222)):
        ledger.write_bytes(LEDGER)
        (ledger.parent / "verdict-red.pid").write_text(f"{pid}\nFri Dec 25 01:00:00 2026\n")
        before = len(git.argvs)
        code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])
        writes = [argv for argv in git.argvs[before:] if argv[:2] in (["git", "add"], ["git", "commit"])]
        got[name] = (code, writes, ledger.read_bytes().decode().split("\n")[4])

    kept = (0, [add, commit], "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧")
    assert got == {"answers no signal": kept, "another start time": kept}


def test_6687_main_inserts_with_exit_0_once_the_verdict_exit_file_records_the_review_though_its_pid_is_still_live(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)
    (ledger.parent / "verdict-red.pid").write_text(f"222\n{started}\n")
    (ledger.parent / "verdict-red.exit").write_text("0\n")

    code, _, _ = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

    assert (code, ledger.read_bytes().decode().split("\n")[4]) == (0, "- [ ] fix it ⟦added⟧ ⟦criterion 2⟧")


def test_6687_main_refuses_with_2_changing_nothing_while_the_verdict_exit_file_of_a_live_verdict_pid_holds_no_exit_code(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    got = {}
    for name, recorded in (("empty", ""), ("not a number", "killed\n")):
        tdd = tmp_path / name / ".tdd"
        tdd.mkdir(parents=True)
        ledger = tdd / "issue-42.md"
        ledger.write_bytes(LEDGER)
        (tdd / "verdict-red.pid").write_text(f"222\n{started}\n")
        (tdd / "verdict-red.exit").write_text(recorded)

        code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

        got[name] = (code, ledger.read_bytes(), sorted(os.listdir(tdd)), "verdict-red" in err)

    writes = [argv for argv in git.argvs if argv[:2] in (["git", "add"], ["git", "commit"])]
    kept = (2, LEDGER, ["issue-42.md", "verdict-red.exit", "verdict-red.pid"], True)
    assert (got, writes) == ({"empty": kept, "not a number": kept}, [])


def test_6687_main_names_the_verdict_process_in_its_refusal_when_the_verify_process_is_live_too(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    started = "Fri Dec 25 01:00:00 2026"
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", ""), ps=(0, started + "\n", "")))
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)
    (ledger.parent / "verify-red.pid").write_text(f"111\n{started}\n")
    (ledger.parent / "verdict-red.pid").write_text(f"222\n{started}\n")

    code, _, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", "fix it"])

    assert (code, "verdict-red" in err, ledger.read_bytes()) == (2, True, LEDGER), err
