"""tick_ledger.main with --phase: the surround report's odd lines kept at the ledger's end."""
import importlib
import json

import pytest


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


def test_main_with_phase_surround_lists_each_odd_line_of_the_develop_surround_report_under_odd_behaviour_kept_at_the_ledgers_end_6329(
        tmp_path, capsysbinary, tick_ledger):
    step = "- [ ] surround `slug` in `slug.py` through `slug-cli` ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done"
    later = "- [ ] build the new slug ⟦replacement⟧ ⟦criterion 1⟧"
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(f"# Plan for #42\n\n{step}\n{later}\n", encoding="utf-8")
    report = ("TEST_PATH: tests/test_slug.py\n"
              "ODD: an empty title\tgives ⟦none⟧ ⟂ twice\n"
              "ODD: a trailing hyphen is kept\n"
              "SUITE: GREEN — 3 passed\n")
    (tmp_path / "develop-surround.out").write_text(
        json.dumps({"type": "result", "result": report}) + "\n", encoding="utf-8")

    code = tick_ledger.main(["--phase", "surround", str(ledger), "surround `slug`"])
    capsysbinary.readouterr()

    lines = [line for line in ledger.read_text(encoding="utf-8").splitlines() if line]
    bullets = lines[4:]
    behaviours = ("an empty title gives [none] twice", "a trailing hyphen is kept")
    assert (code, lines[:4]) == (0, ["# Plan for #42", step + " ⟂ surround done", later, "## Odd behaviour kept"])
    assert [(bullet.startswith("- "), bullet.startswith("- ["), "slug.py" in bullet, behaviour in bullet)
            for bullet, behaviour in zip(bullets, behaviours, strict=True)] == [(True, False, True, True)] * 2


def test_main_with_phase_seam_records_no_odd_behaviour_with_an_earlier_regions_odd_lines_still_in_the_report_6329(
        tmp_path, capsysbinary, tick_ledger):
    step = "- [ ] surround `parse` in `parse.py` through `parse-cli` ⟦phases: seam,surround⟧ ⟦criterion 2⟧"
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(f"# Plan for #42\n\n{step}\n", encoding="utf-8")
    (tmp_path / "develop-surround.out").write_text(
        json.dumps({"type": "result", "result": "ODD: a trailing hyphen is kept\n"}) + "\n", encoding="utf-8")

    code = tick_ledger.main(["--phase", "seam", str(ledger), "surround `parse`"])
    capsysbinary.readouterr()

    assert (code, ledger.read_text(encoding="utf-8")) == (0, f"# Plan for #42\n\n{step} ⟂ seam done\n")


def test_main_with_phase_surround_records_one_none_bullet_for_an_odd_none_report_and_nothing_for_a_report_never_read_6329(
        tmp_path, capsysbinary, tick_ledger):
    step = "- [ ] surround `parse` in `parse.py` through `parse-cli` ⟦phases: seam,surround⟧ ⟦criterion 2⟧ ⟂ seam done"
    seed = f"# Plan for #42\n\n{step}\n"
    ledgers = [tmp_path / name / "issue-42.md" for name in ("read", "unread")]
    for ledger in ledgers:
        ledger.parent.mkdir()
        ledger.write_text(seed, encoding="utf-8")
    (ledgers[0].parent / "develop-surround.out").write_text(
        json.dumps({"type": "result", "result": "ODD: none\nSUITE: GREEN — 3 passed\n"}) + "\n", encoding="utf-8")

    codes = [tick_ledger.main(["--phase", "surround", str(ledger), "surround `parse`"]) for ledger in ledgers]
    capsysbinary.readouterr()

    ticked = f"# Plan for #42\n\n{step} ⟂ surround done\n"
    recorded = f"{ticked}\n## Odd behaviour kept\n\n- `parse` in `parse.py`: none\n"
    assert (codes, [ledger.read_text(encoding="utf-8") for ledger in ledgers]) == ([0, 0], [recorded, ticked])


def test_main_with_phase_surround_appends_the_odd_behaviour_heading_alone_for_a_report_with_no_odd_line_6329(
        tmp_path, capsysbinary, tick_ledger):
    step = "- [ ] surround `parse` in `parse.py` through `parse-cli` ⟦phases: seam,surround⟧ ⟦criterion 2⟧ ⟂ seam done"
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(f"# Plan for #42\n\n{step}\n", encoding="utf-8")
    (tmp_path / "develop-surround.out").write_text(
        json.dumps({"type": "result", "result": "SUITE: GREEN — 3 passed\n"}) + "\n", encoding="utf-8")

    code = tick_ledger.main(["--phase", "surround", str(ledger), "surround `parse`"])
    capsysbinary.readouterr()

    recorded = f"# Plan for #42\n\n{step} ⟂ surround done\n\n## Odd behaviour kept\n"
    assert (code, ledger.read_text(encoding="utf-8")) == (0, recorded)
