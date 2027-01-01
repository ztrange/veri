"""SKILL.md hands Stopping and the reconcile leaf to STOPPING.md and RECONCILE.md, read as text (#1716)."""
import pathlib
import re

from skill_sections import section, section_of, skill_and_red, without_red  # noqa: F401 only used in skill_sections.py

SKILL = pathlib.Path(__file__).resolve().parents[4] / "SKILL.md"
DRAFT_PR = SKILL.with_name("DRAFT-PR.md")
REFACTOR_LOOP = SKILL.with_name("REFACTOR-LOOP.md")
SUITE_REPAIR = SKILL.with_name("SUITE-REPAIR.md")
RED = SKILL.with_name("RED.md")
GREEN = SKILL.with_name("GREEN.md")
PREFLIGHT = SKILL.with_name("PREFLIGHT.md")


EVENT_FILES = {
    "BAIL.md": r"\*\*bails?\*\*|\bbails (with|as)\b|\bbail with\b|→ bail|\bis a bail\b|(?<=: )bail\b(?![-.]\w)",
    "PIN.md": r"\bthe pin path\b|\bcontinue at the pin\b",
    "REVISE.md": r"enter the \*\*revise loop|^\s*\*\*revise loop\*\* for red|revise under|bounded revise loop|goes round the revise loop|a revise of the|revise loop: enter it for the \*\*red",
    "RECONCILE.md": r"reconcile leaf",
    "STOPPING.md": r"\bgo(es)? to \*Stopping\*",
    "RESUME.md": r"\bresum(e|ing) (the run|at)\b",
    "SKILL-EDIT.md": r"(?<!only a )(?<!names a )⟦skill-edit⟧ step",
    "REFACTOR-KIND.md": r"the `## Refactor` section `capture-spec\.sh` writes",
    "PHASED.md": r"hands over a step listing `⟦phases: …⟧`",
    "STRUCTURAL.md": r"\bone structural pass\b",
}


PLACED = r"\)?[.:](\s|\Z)|\) and does not bail"


def unpointed_sends(text):
    ends = [m.end() for m in re.finditer(r"\.(?=\s|\Z)", text)] + [len(text)]
    found = []
    for event_file, trigger in EVENT_FILES.items():
        pointer = f"`<base directory>/{event_file}`"
        start = 0
        for end in ends:
            sentence = text[start:end]
            match = re.search(trigger, sentence)
            if match:
                line = text.count("\n", 0, start + match.start())
                if pointer not in sentence:
                    found.append((event_file, line + 1))
            start = end
    return found


def misplaced_pointers(text):
    found = []
    for event_file in EVENT_FILES:
        for m in re.finditer(re.escape(f"`<base directory>/{event_file}`"), text):
            if not re.match(PLACED, text[m.end():]):
                found.append((event_file, text.count("\n", 0, m.start()) + 1))
    return found


def misplaced_send_pointers(text):
    ends = [m.end() for m in re.finditer(r"\.(?=\s|\Z)", text)] + [len(text)]
    found = []
    for event_file, trigger in EVENT_FILES.items():
        pointer = f"`<base directory>/{event_file}`"
        start = 0
        for end in ends:
            sentence = text[start:end]
            if re.search(trigger, sentence):
                for m in re.finditer(re.escape(pointer), sentence):
                    if not re.match(PLACED, sentence[m.end():]):
                        found.append((event_file, text.count("\n", 0, start + m.start()) + 1))
            start = end
    return found


def _detect_section():
    return section(PREFLIGHT, "## Detecting the test command")


def _lines():
    return SKILL.read_text().splitlines()


def _lines_with_pin():
    return _lines() + SKILL.with_name("PIN.md").read_text().splitlines()


def _outside_red(lines):
    inside, kept = False, []
    for line in lines:
        if line.startswith("#### "):
            inside = line.startswith("#### Red")
        if not inside:
            kept.append(line)
    return kept


def _outside_green(lines):
    inside, kept = False, []
    for line in lines:
        if line.startswith("#### "):
            inside = line.startswith("#### Green")
        if not inside:
            kept.append(line)
    return kept


def test_every_line_sending_the_run_to_stopping_points_at_stopping_md_1716():
    """Subject is source text: each line of SKILL.md that sends the run to *Stopping* names the file to read."""
    lines = without_red(SKILL.read_text()).splitlines() + SKILL.with_name("PIN.md").read_text().splitlines()
    lines = _outside_green(lines) + RED.read_text().splitlines() + GREEN.read_text().splitlines()
    sends = [line for line in lines if re.search(EVENT_FILES["STOPPING.md"], line)]

    assert len(sends) == 4
    assert [line for line in sends if "`<base directory>/STOPPING.md`" not in line] == []


def test_every_line_launching_the_reconcile_leaf_points_at_reconcile_md_1716():
    """Subject is source text: each line of SKILL.md naming the reconcile leaf names the file to read."""
    launches = [line for line in _outside_green(_lines()) + REFACTOR_LOOP.read_text().splitlines() + GREEN.read_text().splitlines() if "reconcile leaf" in line]

    assert len(launches) >= 1
    assert [line for line in launches if "`<base directory>/RECONCILE.md`" not in line] == []


def test_every_line_sending_the_run_into_the_pin_points_at_pin_md_1852():
    """Subject is source text: each SKILL.md or PLAN-MARKS.md line sending a run into the pin names PIN.md, to Read, on PASSES."""
    lines = _outside_red(_lines()) + SKILL.with_name("PLAN-MARKS.md").read_text().splitlines()
    sends = [line for line in lines if re.search(EVENT_FILES["PIN.md"], line)]

    assert len(sends) >= 1
    missing = [
        line for line in sends
        if not (
            "`AGAINST_UNMODIFIED: PASSES`" in line
            and ("`<base directory>/PIN.md`" in line and "`Read`" in line or "(`PIN.md`)" in line)
        )
    ]
    assert missing == []


def test_every_line_sending_the_run_into_the_revise_loop_points_at_revise_md_1855():
    """Subject is source text: each site entering the revise loop, in SKILL.md, PIN.md, PHASED.md or DIFF-CHECKED.md, names REVISE.md to Read."""
    sites = EVENT_FILES["REVISE.md"]
    lines = _outside_green(_outside_red(_lines_with_pin())) + SKILL.with_name("PHASED.md").read_text().splitlines() + SKILL.with_name("DIFF-CHECKED.md").read_text().splitlines() + DRAFT_PR.read_text().splitlines() + REFACTOR_LOOP.read_text().splitlines() + GREEN.read_text().splitlines()
    entering = [i for i, line in enumerate(lines) if re.search(sites, line)]

    assert len(entering) >= 6
    missing = [
        lines[i] for i in entering
        if not ("`<base directory>/REVISE.md`" in lines[i] + " " + lines[i + 1] and "`Read`" in lines[i] + " " + lines[i + 1])
    ]
    assert missing == []
    assert re.search(r"`REVISE_BUDGET`[^.]*?\*\*default (\d+)\*\*", DRAFT_PR.read_text()).group(1) == "2"


def test_the_guard_reports_no_unpointed_send_in_the_real_skill_md_2075():
    """Subject is source text: the event-pointer guard run over SKILL.md reports no place, for every row of its table."""
    assert unpointed_sends(SKILL.read_text() + "\n" + DRAFT_PR.read_text() + "\n" + SUITE_REPAIR.read_text() + "\n" + RED.read_text() + "\n" + GREEN.read_text() + "\n" + _detect_section()) == []


def test_the_guard_reports_a_bolded_bails_and_a_bolded_bail_with_cause_without_a_pointer_2075():
    """Subject is the guard: '**bails**' and '**bail with cause …**' with no colon before them each name BAIL.md and their line."""
    text = "\n".join([
        "The step **bails** once the budget is spent.",
        "Exit 1 again: then **bail with cause `x`** and stop.",
    ])

    assert [line for event_file, line in unpointed_sends(text) if event_file == "BAIL.md"] == [1, 2]


def test_the_guard_ignores_a_bail_script_or_hyphenated_name_after_a_colon_2075():
    """Subject is the guard: a name such as 'bail.sh' or 'bail-cause' after a colon is not a bare bail instruction."""
    text = "\n".join([
        "The helper is named: bail.sh in the scripts.",
        "The label it prints: bail-stuck for that case.",
    ])

    assert unpointed_sends(text) == []


def test_the_guard_reports_no_misplaced_bail_pointer_in_the_real_skill_md_2075():
    """Subject is source text: the pointer-placement check run over SKILL.md reports no pointer that fails to end its sentence."""
    assert [place for place in misplaced_pointers(SKILL.read_text() + "\n" + DRAFT_PR.read_text() + "\n" + SUITE_REPAIR.read_text() + "\n" + RED.read_text() + "\n" + GREEN.read_text() + "\n" + _detect_section()) if place[0] == "BAIL.md"] == []


def test_the_send_scoped_placement_check_finds_no_misplaced_pointer_in_skill_md_or_any_event_file_2339():
    """Subject is source text: the send-scoped placement check over SKILL.md and every file a pointer names reports no misplaced pointer."""
    files = [SKILL, DRAFT_PR, SUITE_REPAIR, RED, GREEN] + [SKILL.parent / name for name in EVENT_FILES]
    texts = {f.name: f.read_text() for f in files}
    texts["PREFLIGHT.md section"] = _detect_section()
    assert {name: misplaced_send_pointers(text) for name, text in texts.items()} == {name: [] for name in texts}


def test_the_structural_phased_and_refactor_kind_files_exist_and_skill_md_tells_the_run_to_read_each_2218():
    """Subject is source text: each of the three files exists, and SKILL.md holds a sentence naming it under <base directory>/ that says to Read it."""
    text = SKILL.read_text() + "\n" + SKILL.with_name("PLAN.md").read_text() + "\n" + DRAFT_PR.read_text()
    sentences = re.split(r"\.(?=\s|\Z)", text)
    missing = []
    for name in ("STRUCTURAL.md", "PHASED.md", "REFACTOR-KIND.md"):
        pointer = f"`<base directory>/{name}`"
        reads = any(pointer in s and "`Read`" in s for s in sentences)
        if not ((SKILL.parent / name).is_file() and reads):
            missing.append(name)
    assert missing == []


def test_draft_pr_md_exists_beside_skill_md_and_skill_md_names_it_3174():
    """Subject is source text: DRAFT-PR.md is a file beside SKILL.md, and SKILL.md names it `<base directory>/DRAFT-PR.md`."""
    assert DRAFT_PR.is_file()
    assert "`<base directory>/DRAFT-PR.md`" in SKILL.read_text()


def test_suite_repair_md_exists_beside_skill_md_and_skill_md_names_it_3176():
    """Subject is source text: SUITE-REPAIR.md is a file beside SKILL.md, and SKILL.md names it `<base directory>/SUITE-REPAIR.md`."""
    assert SUITE_REPAIR.is_file()
    assert "`<base directory>/SUITE-REPAIR.md`" in SKILL.read_text()


SKILL_CEILING_058 = 37_000


def test_skill_md_stays_under_its_37000_byte_ceiling_058():
    """Subject is source text: PRD 058.3 criterion 4, SKILL.md stays under 37,000 bytes."""
    assert SKILL.stat().st_size < SKILL_CEILING_058


def test_skill_md_names_diff_checked_md_under_base_directory_3202():
    """Subject is source text: SKILL.md names the file `<base directory>/DIFF-CHECKED.md`."""
    assert "<base directory>/DIFF-CHECKED.md" in SKILL.read_text()
