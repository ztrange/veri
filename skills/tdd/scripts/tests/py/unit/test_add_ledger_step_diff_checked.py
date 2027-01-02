"""add_ledger_step.py: diff-checked texts and the criterion tag they need, beside tagged and untagged anchors."""
import importlib

import pytest
from add_ledger_step_support import (
    LEDGER,
    verified_plan,  # noqa: F401
)


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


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
