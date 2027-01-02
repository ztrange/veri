"""add_ledger_step.py: the criterion an inserted step carries, --planned and the spec file's boxes."""
import importlib

import pytest
from add_ledger_step_support import (
    LEDGER,
    NOT_DURABLE,
    settled,
    verified_plan,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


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


def test_main_refuses_a_text_already_holding_a_criterion_tag_naming_it_and_inserting_none_of_the_batch_2713(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    tag = "⟦criterion 1⟧"

    for flags in ([], ["--criterion", "3"]):
        for texts in (["some step " + tag], ["fine step", "some step " + tag], ["some step " + tag, "fine step"]):
            code, out, err = run_cli(add_ledger_step, [*flags, str(ledger), "after", "b two", *texts])
            assert (flags, texts, code, out, tag in err, ledger.read_bytes()) == (flags, texts, 2, "", True, LEDGER)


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
