"""build-verify-prompt.sh: the values its template's slots take from the request, the step, the spec and the ledger."""
import os
import re
import sys

import git
import run_line
from ledger import SEAM_PHASES, has_kind, ledger_steps, listed_phases, read_ledger
from prompt_template import expand_includes, has_heading, spec_text_of
from prompt_template import read as _read
from replaces_case import is_replaces_case_step
from verify_prompt_touching import touching_cases

GREEN_PARAGRAPHS = {"REPLACES_CASE": "replaces-case", "SUITE_REPAIR": "suite-repair",
                    "CI_REPAIR": "ci-repair", "FIXTURE_REPAIR": "fixture-repair"}
LEGACY_SLOT = "LEGACY_PLAN"


ROW_ID = r"[A-Z][A-Za-z]*\d+"
SPEC_LINE = re.compile(r"\bSpec: (?:https://github\.com/[^/\s]+/[^/\s]+/blob/[^/\s]+/)?(\S+) , rows "
                       r"(%s(?:[-–](?:%s|\d+))?(?:,? +%s(?:[-–](?:%s|\d+))?)*)" % ((ROW_ID,) * 4))


def _row_ids(listed):
    """The row ids a `rows` list names, each range `A1-A3` (or `A1-3`) spelled out as A1, A2, A3."""
    wanted = set()
    for item in re.split(r"[, ]+", listed.strip()):
        prefix, start, end = re.fullmatch(r"([A-Z][A-Za-z]*)(\d+)(?:[-–](?:[A-Z][A-Za-z]*)?(\d+))?", item).groups()
        wanted.update(prefix + str(k) for k in range(int(start), int(end or start) + 1))
    return wanted


def _spec_rows_at(spec_text, branch_base):
    blocks = []
    for path, listed in SPEC_LINE.findall(spec_text.decode(errors="replace")):
        wanted = _row_ids(listed)
        try:
            shown = git.out("show", f"{branch_base}:{path}")
        except git.GitFailed:
            sys.stderr.write(f"build-verify-prompt: {path} is not at the branch base {branch_base}; "
                             "its rows are left out\n")
            continue
        rows = "\n".join(line for line in shown.splitlines()
                         if line.startswith("|") and line.split("|")[1].strip() in wanted)
        if rows:
            blocks.append(rows)
    return b"\n\n" + "\n\n".join(blocks).encode() if blocks else b""


def _last_phase_check(step_arg, phase, number):
    listed = re.search(r"⟦phases:([^⟧]*)⟧", step_arg)
    if not listed or listed[1].split(",")[-1].strip() != phase:
        return b""
    return (f"\n{number}. **Every case the step asks for exists:** each test case the step's text asks for "
            "exists at `HEAD` and passes, even when this phase made no commit. REJECT, naming "
            "the missing case, when one is absent.").encode()


def step_block(step_arg):
    step = os.fsencode(step_arg)
    if not step:
        return b""
    return (b"### The step under judgement\n\n" + step + b"\n\n"
            b"Your verdict is about this criterion only: the spec below is the whole issue, and its other\n"
            b"criteria belong to other steps of the plan.\n\n")


def optional_fragments(step_arg, phase, fast_cmd, spec, prompts):
    """The prompt fragment each optional slot takes from the phase, the step and the spec."""
    optional = {}
    spec_text = spec_text_of(spec)
    if has_heading(spec_text, b"Bug"):
        optional["BUG_REPRODUCTION"] = f"{prompts}/_verify-red-bug.md"
    if phase == "plan" and has_heading(spec_text, b"Refactor"):
        optional["REFACTOR_PLAN"] = f"{prompts}/_verify-plan-refactor.md"
    if phase == "plan" and has_heading(spec_text, b"Legacy"):
        optional[LEGACY_SLOT] = f"{prompts}/_verify-plan-legacy.md"
    for placeholder, mark in GREEN_PARAGRAPHS.items():
        marked = is_replaces_case_step(step_arg) if mark == "replaces-case" else has_kind(step_arg, f"⟦{mark}⟧")
        if phase == "green" and marked:
            optional[placeholder] = f"{prompts}/_verify-green-{mark}.md"
    if phase == "red" and fast_cmd:
        optional["RED_FAST_CHECK"] = f"{prompts}/_verify-red-fast.md"
    return optional


def ledger_fragments(ledger, prompts):
    """The prompt fragment each optional slot takes from the plan's ledger."""
    if any(listed_phases(step.text) == SEAM_PHASES for step in ledger_steps(read_ledger(ledger))):
        return {LEGACY_SLOT: f"{prompts}/_verify-plan-legacy.md"}
    return {}


def fragment(placeholder, path, prompts_b):
    value = _read(path)
    if placeholder == "LEDGER":
        return value + b"\n\n" + touching_cases(path)
    if placeholder in GREEN_PARAGRAPHS:
        return expand_includes(b"\n\n" + value, prompts_b)
    if placeholder == "RED_FAST_CHECK":
        return b"\n\n" + value.rstrip(b"\n")
    return value


def content_slots(request, shared, values):
    step_arg, phase, spec = request.step_arg, request.phase, _read(request.spec_arg)
    written = b"**one new failing test**"
    if phase == "red" and is_replaces_case_step(step_arg):
        written = b"**one replacement case per named case** (judge each of them, not only the target test)"
    number = 5 if phase in ("expand", "cover-new", "migrate") else 4
    return ((b"LAST_PHASE_CHECK", _last_phase_check(step_arg, phase, number)), (b"RED_WRITTEN", written),
            (b"SHARED", shared), (b"STEP", step_block(step_arg)),
            (b"ISSUE_SPEC", spec + (_spec_rows_at(spec, request.branch_base) if phase == "branch" else b"")),
            *((placeholder.encode(), value) for placeholder, value in values.items()))


def command_slots(request, slots, run_lines, here):
    scripts = ((b"TIMED_TEST_RUN", "timed-test-run"), (b"AFFECTED_SUITES", "affected-suites"),
               (b"PRE_EXISTING_RED", "suite-red-resume"), (b"MUTATION_PROBE", "mutation-probe"),
               (b"DISCARDED_EXIT", "discarded-exit"), (b"NEAR_DUPLICATES", "near-duplicates"),
               (b"BREAK_CHECK", "break-check"))
    # STEP_GREEN_SHA, the step's green tick, is the refactor's file bounds; the ledger's last commit, BASE_SHA,
    # bounds only the reviewed range (#4544).
    texts = ((b"TEST_PATHS", " ".join(request.test_ids)), (b"TEST_PATH", request.test_path),
             (b"TARGET_TEST", request.test_id or "the target test"), *((k.encode(), v) for k, v in slots.items()),
             (b"STEP_GREEN_SHA", request.step_green), (b"BRANCH_BASE", request.branch_base),
             (b"FAST_CMD", run_line.wrap_fast(request.fast_cmd)),
             *((slot, f"{here}/{script}.sh") for slot, script in scripts))
    return (*((slot, os.fsencode(text)) for slot, text in texts),
            (b"FULL_CMD", lambda: run_line.full_line(request.root, request.branch_base)),
            *zip((b"AFFECTED_RUN_LINE", b"RUN_LINE"), run_lines, strict=True))
