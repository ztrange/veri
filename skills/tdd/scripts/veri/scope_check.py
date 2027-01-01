"""scope-check.sh's plan checks, run in-process: pytest basename collisions, multi-tag steps, untagged full-suite and
human-owed steps, steps listing a removed phase, plain steps naming a row of a unit a later skill-edit step signs,
skill-edit units with no Requirements heading or no path-shaped unit, seam,surround steps without their replacement
group, recorded legacy functions no such step covers, regions with more than four replacement steps unless the spec
has a `## Region` or a `## Legacy` heading."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import event
import graded_file
import ledger
import markdown_sections
import paths
import requirements
import run_dir
import tunables

USAGE = "usage: scope-check.sh <ledger> <repo-root>"
PY_ROOT = paths.PY_TESTS


def existing_by_basename(root):
    found = {}
    for top, dirs, files in os.walk(os.path.join(root, PY_ROOT)):
        dirs.sort()
        for name in sorted(files):
            found.setdefault(name, os.path.relpath(os.path.join(top, name), root))
    return found


def skill_edit_refused(steps, spec_text):
    skill_edits = [record[-1] for record in steps if ledger.is_skill_edit(record[-1])]
    headings = {re.sub(r" \(new\)$", "", heading)
                for heading, line in requirements.requirements_lines(spec_text.splitlines())
                if line.startswith("### ")}
    for step in skill_edits:
        unit = ledger.unit_of(step)
        if unit is None:
            return refused(f"no path-shaped unit for skill-edit step: {step}")
        if unit not in headings:
            return refused(f"no ### heading for skill-edit unit: {unit}")
    return False


def signed_rows(root, unit):
    """The row IDs `unit` lists in the REQUIREMENTS.md beside its file, when its GRADED file signs it; else none."""
    graded = os.path.join(root, graded_file.graded_path(unit))
    if not any(fields[0] == unit for fields in graded_file.graded_lines(graded)):
        return []
    listing = os.path.join(root, requirements.list_path(unit))
    if not os.path.exists(listing):
        return []
    try:
        rows = requirements.claims(listing, unit)
    except ValueError:
        return []
    return [row.split("\t")[0] for row in rows.splitlines()]


def row_move_refusal(steps, root):
    """A diff-checked step naming a row of a signed unit a later skill-edit step regrades is red by construction
    (#3302): the unit owes a grade from that step until the skill-edit step signs it. An unmarked Red/Green step
    naming the row builds what it states, which the later skill-edit step then signs (#4923). A diff-checked step
    naming a file not yet in the repo that a later skill-edit step names as its unit is red as well: that step
    creates an unsigned unit; an unmarked Red/Green step creating it builds its behaviour (#4923)."""
    texts = [record[-1] for record in steps]
    for later, step in enumerate(texts):
        if not ledger.is_skill_edit(step):
            continue
        unit = ledger.unit_of(step)
        if unit is None:
            continue
        earlier_checked = [plain for plain in texts[:later]
                           if not ledger.is_skill_edit(plain) and ledger.has_kind(plain, ledger.DIFF_CHECKED_MARK)]
        for row_id in signed_rows(root, unit):
            plain = first_naming(earlier_checked, r"(?<!\w)" + re.escape(row_id) + r"(?!\w)")
            if plain:
                return f"step names row {row_id} of signed unit {unit}, which a later skill-edit step signs: {plain}"
        new_file = unit.partition("#")[0]
        if os.path.exists(os.path.join(root, new_file)):
            continue
        plain = first_naming(earlier_checked, r"(?<![\w./-])" + re.escape(new_file) + r"(?![\w/-])")
        if plain:
            return f"step creates {new_file}, the unit {unit} a later skill-edit step signs: {plain}"
    return None


def first_naming(texts, pattern):
    """The first of texts in which pattern occurs, or None."""
    return next((text for text in texts if re.search(pattern, text)), None)


def removed_phase_refusal(steps):
    """The refusal for the first step listing a phase no run has any more; else None."""
    for record in steps:
        for phase in ledger.listed_phases(record.text):
            if phase in ("expand", "beside", "cover-new"):
                return f"step '{record.text}' lists the removed phase {phase}"
    return None


def replacement_group_refusal(steps):
    """The refusal for the first seam,surround step not followed, in order and before the next one, by a replacement,
    a migrate, contract-b and a diff-checked retire-pins step; else None."""
    wanted = (
        lambda text: ledger.has_kind(text, ledger.REPLACEMENT_MARK),
        lambda text: ledger.listed_phases(text) == ["migrate", "contract-b"],
        lambda text: ledger.has_kind(text, ledger.RETIRE_PINS_MARK) and ledger.has_kind(text, ledger.DIFF_CHECKED_MARK),
    )
    for region, following in seam_groups(steps):
        group = iter(following)
        if not all(any(map(is_wanted, group)) for is_wanted in wanted):
            return f"region lacks its replacement, migrate and retire-pins steps: {region}"
    return None


def seam_groups(steps):
    """(region, the step texts up to the next seam,surround step) for each seam,surround step."""
    texts = [record[-1] for record in steps]
    seams = [at for at, text in enumerate(texts) if ledger.listed_phases(text) == ledger.SEAM_PHASES]
    for start, end in zip(seams, seams[1:] + [len(texts)], strict=False):
        region = texts[start].rpartition(ledger.trailing_markers(texts[start]))[0]
        yield region, texts[start + 1:end]


def oversize_refusal(steps):
    """The refusal for the first region with more than four replacement steps; else None."""
    seams = (at for at, step in enumerate(steps) if ledger.listed_phases(step.text) == ledger.SEAM_PHASES)
    seam = ledger.oversize_region(steps[next(seams, len(steps)):])
    if seam is None:
        return None
    return f"region needs more than four replacement steps: {seam.rpartition(ledger.trailing_markers(seam))[0]}"


def legacy_refusal(steps, ledger_path):
    """The refusal for the first function of the issue's legacy record that no seam,surround step has as its region."""
    issue = ledger.LEDGER_NAME.fullmatch(os.path.basename(ledger_path))
    if not issue:
        return None
    record = os.path.join(os.path.dirname(ledger_path), f"issue-{issue.group(1)}-legacy")
    if not os.path.exists(record):
        return None
    regions = [step[-1].partition(" through ")[0] for step in steps
               if ledger.listed_phases(step[-1]) == ledger.SEAM_PHASES]
    with open(record) as lines:
        functions = lines.read().splitlines()
    for function in functions:
        file, _, symbol = function.partition(" | ")
        file_word, symbol_word = (r"(?<!\w)" + re.escape(word) + r"(?!\w)" for word in (file, symbol))
        if not any(re.search(file_word, region) and re.search(symbol_word, region.replace(file, ""))
                   for region in regions):
            return f"legacy function has no seam,surround step: {function}"
    return None


def basename_clashes(text, root):
    existing = existing_by_basename(root)
    named = re.compile(re.escape(PY_ROOT) + r"/(?:unit/)?test_\w+\.py")
    clashes = []
    for named_path in dict.fromkeys(named.findall(text)):
        taken = existing.get(os.path.basename(named_path))
        if taken and not os.path.exists(os.path.join(root, named_path)):
            clashes.append(f"{named_path} is new but its basename exists at {taken}")
    return clashes


def mark_plan(path, number, step_count):
    tdd = os.path.dirname(os.path.abspath(path))
    event.mark_at(
        event.RunPlace(os.path.dirname(tdd), event.context(tunables.with_values(VERI_ISSUE=number))),
        "plan", ["steps=%d" % step_count])


def refused(refusal):
    if refusal:
        print("scope-check.sh: " + refusal, file=sys.stderr)
    return bool(refusal)


def main(argv):
    if len(argv) != 2:
        print(USAGE, file=sys.stderr)
        return 2
    path, root = argv
    with open(path, encoding="utf-8") as lines:
        text = lines.read()
    steps = ledger.ledger_steps(text)
    if refused(ledger.multi_tag_refusal(steps) or ledger.untagged_refusal(steps)
               or removed_phase_refusal(steps) or row_move_refusal(steps, root) or replacement_group_refusal(steps)
               or legacy_refusal(steps, path)):
        return 1
    issue = ledger.LEDGER_NAME.fullmatch(os.path.basename(path))
    spec_text = ""
    if issue:
        spec = os.path.join(os.path.dirname(os.path.abspath(path)), f"issue-{issue.group(1)}{run_dir.SPEC_SUFFIX}")
        if os.path.exists(spec):
            with open(spec, encoding="utf-8") as f:
                spec_text = f.read()
            if skill_edit_refused(steps, spec_text):
                return 2
    clashes = basename_clashes(text, root)
    if clashes:
        print("\n".join(clashes), file=sys.stderr)
        return 1
    exempt = any(markdown_sections.has_heading(spec_text.encode(), heading) for heading in (b"Region", b"Legacy"))
    if not exempt and refused(oversize_refusal(steps)):
        return 1
    if issue:
        mark_plan(path, issue.group(1), len(steps))
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
