"""build-verify-prompt.sh's argument checks and rendering, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys
from dataclasses import dataclass

import detect_test_command
import entry
import event_log
import git
import paths
import run_line
import tunables
import verify_flags
from ledger import (
    INTERFACE_PHASES,
    SEAM_PHASES,
    carries_mark,
    has_kind,
    ledger_steps,
    listed_phases,
    read_ledger,
    trailing_markers,
)
from prompt_template import (
    IncludeRefused,
    expand_includes,
    fill,
    has_heading,
    spec_text_of,
)
from prompt_template import read as _read
from replaces_case import is_replaces_case_step
from verify_prompt_frozen_changes import UnheldCase, test_change
from verify_prompt_frozen_changes import section as frozen_changes
from verify_prompt_pins import HEX_SHA, TEST_CHANGE, pin_ids, pin_ids_refusal
from verify_prompt_touching import touching_cases

PHASES = ("red", "green", "refactor", "pin", "plan", "rebase", "transform", "diff", "surround", "break")
VERIFY_ONLY_PHASES = ("beside", "dual-stub", "branch")
WANT_PHASES = "|".join(PHASES + INTERFACE_PHASES)
NEEDS = {"green": {"fast-cmd"}, "refactor": {"fast-cmd", "base-sha"}, "break": {"fast-cmd", "base-sha"},
         "diff": {"fast-cmd"},
         "transform": {"fast-cmd", "base-sha"},
         **dict.fromkeys(INTERFACE_PHASES + VERIFY_ONLY_PHASES, {"fast-cmd", "base-sha"})}
HERE = paths.scripts_of(__file__)
PROMPTS = f"{HERE}/prompts"
USAGE = verify_flags.usage("build-verify-prompt.sh",
                           "[--step '<STEP>'] [--fast-cmd '<CMD>'] [--supersede-base <sha>|--frozen-edit <sha>]"
                           " [--branch-base <sha>] [--step-green <sha>]")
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


def refuse(message=None):
    if message is not None:
        entry.write(sys.stderr, message, before=False, after=False)
    entry.write(sys.stderr, USAGE, before=False, after=False)
    return 2


def _author_less_block(issue):
    try:
        events = event_log.read_events(".tdd/events.jsonl", skip_unreadable=True)
    except OSError:
        return b""
    units = sorted({e["unit"] for e in events if e.get("event") == "skill-edit-no-author"
                    and str(e.get("issue")) == issue and e.get("unit")})
    if not units:
        return b""
    return ("\n\n### Units whose prose was already present\n\n"
            "The prose of these units was already present before this run, so a unit with no prose diff "
            "is not a shortfall:\n\n" + "\n".join(f"- {unit}" for unit in units)).encode()


@dataclass(frozen=True)
class Request:
    step_arg: str
    fast_cmd: str
    phase: str
    spec_arg: str
    test_path: str
    test_id: str = ""
    branch_base: str = ""
    supersede_base: str = ""
    root: str = "."
    step_green: str = ""
    frozen_edit: str = ""
    test_ids: tuple = ()


def main(argv):
    options = dict.fromkeys((*verify_flags.VALUE_FLAGS, "--ledger"), "")
    while argv[:1] and argv[0] in options:
        if len(argv) < 2 or not argv[1]:
            return refuse(f"build-verify-prompt: {argv[0]} needs a value")
        options[argv[0]] = argv[1]
        argv = argv[2:]
    if argv[:1] == ["branch"] and len(argv) == 2:
        argv = [*argv, ""]
    elif len(argv) < 3 or not all(argv[:3]):
        return refuse()
    argv, test_ids = pin_ids(argv)
    if len(argv) > 4:
        return refuse("build-verify-prompt: too many arguments")
    if argv[0] == "surround" and options["--ledger"]:
        return refuse("build-verify-prompt: surround takes the pin phase's inputs, and --ledger is not one")
    base = options["--supersede-base"]
    if base and not HEX_SHA.fullmatch(base):
        return refuse(f"build-verify-prompt: --supersede-base needs 7-40 lowercase hex characters, got '{base}'")
    code, out = build(Request(options["--step"], options["--fast-cmd"], *argv, branch_base=options["--branch-base"],
                              supersede_base=options["--supersede-base"],
                              step_green=options["--step-green"], frozen_edit=options["--frozen-edit"],
                              test_ids=test_ids))
    sys.stdout.buffer.write(out)
    return code


def _refused(message=None):
    return refuse(message), b""


def _option_refusal(request):
    """The message refusing an option's value, its pairing or the phase's name, or None."""
    phase, branch_base, supersede_base = request.phase, request.branch_base, request.supersede_base
    step_green, frozen_edit = request.step_green, request.frozen_edit
    for flag, value in (("--branch-base", branch_base), ("--step-green", step_green), ("--frozen-edit", frozen_edit)):
        if value and not HEX_SHA.fullmatch(value):
            return f"build-verify-prompt: {flag} needs 7-40 lowercase hex characters, got '{value}'"
    if frozen_edit and phase != "diff":
        return f"build-verify-prompt: --frozen-edit is the diff phase's alone, not {phase}'s"
    if frozen_edit and supersede_base:
        return ("build-verify-prompt: --frozen-edit and --supersede-base each pick the diff under judgement;"
                " pass one")
    if step_green and phase != "refactor":
        return f"build-verify-prompt: --step-green is the refactor phase's alone, not {phase}'s"
    if phase not in PHASES + INTERFACE_PHASES + VERIFY_ONLY_PHASES + (TEST_CHANGE,):
        return f"build-verify-prompt: unknown phase '{phase}' (want {WANT_PHASES})"
    return None


def _phase_input_refusal(request):
    """The message refusing an input the phase lacks or does not take, or None."""
    phase, fast_cmd, test_path = request.phase, request.fast_cmd, request.test_path
    branch_base, supersede_base = request.branch_base, request.supersede_base
    if "fast-cmd" in NEEDS.get(phase, ()) and not fast_cmd:
        return f"build-verify-prompt: {phase} needs --fast-cmd '<fast-tier test command>'"
    if phase in ("pin", "surround") and not branch_base:
        return f"build-verify-prompt: {phase} needs --branch-base '<sha>'"
    if phase == "surround" and (fast_cmd or supersede_base):
        return ("build-verify-prompt: surround takes the pin phase's inputs, and --fast-cmd and "
                "--supersede-base are not among them")
    if phase == "branch" and test_path:
        return f"build-verify-prompt: branch takes only <spec-file>, not '{test_path}'"
    return None


def _sha_slots(request):
    """(the template's commit slots, None), or (None, the message refusing what the phase takes them from)."""
    step_arg, phase, branch_base = request.step_arg, request.phase, request.branch_base
    test_path, fourth = request.test_path, request.test_id
    if phase == "diff":
        if not step_arg:
            return None, "build-verify-prompt: diff needs --step '<STEP>'"
        if fourth:
            return None, ("build-verify-prompt: diff takes <spec-file> <step-base-sha>, and its branch base from "
                          f"--branch-base, not a third positional ('{fourth}')")
        shas = (("<step-base-sha>", "STEP_BASE_SHA", test_path), ("--branch-base", "BASE_SHA", branch_base))
    elif phase == TEST_CHANGE and step_arg:
        return None, "build-verify-prompt: test-change takes no --step, which is not among its inputs"
    elif phase == "branch":
        shas = (("--branch-base", "BASE_SHA", branch_base),)
    elif "base-sha" in NEEDS.get(phase, ()):
        shas = (("<base-sha>", "BASE_SHA", fourth),)
    elif phase == "rebase":
        shas = (("<onto-sha> <pre-rebase-sha>", "ONTO_SHA", test_path),
                ("<onto-sha> <pre-rebase-sha>", "PRE_REBASE_SHA", fourth))
    else:
        shas = ()
    slots = {"BASE_SHA": fourth, "STEP_BASE_SHA": "", "ONTO_SHA": "", "PRE_REBASE_SHA": ""}
    for label, slot, value in shas:
        if not HEX_SHA.fullmatch(value):
            return None, (f"build-verify-prompt: {phase} needs {label} as 7-40 lowercase hex characters, "
                          f"got '{value}'")
        slots[slot] = value
    return slots, None


def _step_block(step_arg):
    step = os.fsencode(step_arg)
    if not step:
        return b""
    return (b"### The step under judgement\n\n" + step + b"\n\n"
            b"Your verdict is about this criterion only: the spec below is the whole issue, and its other\n"
            b"criteria belong to other steps of the plan.\n\n")


def _optional_fragments(step_arg, phase, fast_cmd, spec):
    """The prompt fragment each optional slot takes from the phase, the step and the spec."""
    optional = {}
    spec_text = spec_text_of(spec)
    if has_heading(spec_text, b"Bug"):
        optional["BUG_REPRODUCTION"] = f"{PROMPTS}/_verify-red-bug.md"
    if phase == "plan" and has_heading(spec_text, b"Refactor"):
        optional["REFACTOR_PLAN"] = f"{PROMPTS}/_verify-plan-refactor.md"
    if phase == "plan" and has_heading(spec_text, b"Legacy"):
        optional[LEGACY_SLOT] = f"{PROMPTS}/_verify-plan-legacy.md"
    for placeholder, mark in GREEN_PARAGRAPHS.items():
        marked = is_replaces_case_step(step_arg) if mark == "replaces-case" else has_kind(step_arg, f"⟦{mark}⟧")
        if phase == "green" and marked:
            optional[placeholder] = f"{PROMPTS}/_verify-green-{mark}.md"
    if phase == "red" and fast_cmd:
        optional["RED_FAST_CHECK"] = f"{PROMPTS}/_verify-red-fast.md"
    return optional


def _ledger_fragments(ledger):
    """The prompt fragment each optional slot takes from the plan's ledger."""
    if any(listed_phases(step.text) == SEAM_PHASES for step in ledger_steps(read_ledger(ledger))):
        return {LEGACY_SLOT: f"{PROMPTS}/_verify-plan-legacy.md"}
    return {}


def _cannot(message):
    entry.write(sys.stderr, message, before=False, after=False)
    return 2, b""


def _checked_slots(request):
    phase = request.phase
    refused = _option_refusal(request)
    refused = refused or (phase == "pin" and pin_ids_refusal(request.test_ids))
    if refused:
        return None, _refused(refused)
    cap = tunables.get("VERI_PLAN_TOUCHING_CASES")
    if phase == "plan" and not tunables.parses("VERI_PLAN_TOUCHING_CASES", cap):
        return None, _cannot(f"build-verify-prompt: VERI_PLAN_TOUCHING_CASES must be a whole number, got '{cap}'")
    refused = _phase_input_refusal(request)
    if refused is not None:
        return None, _refused(refused)
    slots, refused = _sha_slots(request)
    if refused is not None:
        return None, _refused(refused)
    if phase == "refactor" and not request.step_green:
        return None, _refused("build-verify-prompt: refactor needs --step-green <sha>, the step's green tick")
    return slots, None


def _fragment(placeholder, path, prompts_b):
    value = _read(path)
    if placeholder == "LEDGER":
        return value + b"\n\n" + touching_cases(path)
    if placeholder in GREEN_PARAGRAPHS:
        return expand_includes(b"\n\n" + value, prompts_b)
    if placeholder == "RED_FAST_CHECK":
        return b"\n\n" + value.rstrip(b"\n")
    return value


def _read_fragments(request):
    phase = request.phase
    optional = _optional_fragments(request.step_arg, phase, request.fast_cmd, request.spec_arg)
    paths = [f"{PROMPTS}/verify-{phase}.md", f"{PROMPTS}/_shared.md", request.spec_arg, *optional.values()]
    if phase == "plan":
        optional["LEDGER"] = request.test_path
        paths.append(request.test_path)
    for path in paths:
        if not os.access(path, os.R_OK):
            return None, _cannot(f"build-verify-prompt: cannot read '{path}'")
    if phase == "plan":
        optional.update(_ledger_fragments(request.test_path))
    prompts_b = os.fsencode(PROMPTS)
    values = dict.fromkeys(("BUG_REPRODUCTION", "REFACTOR_PLAN", LEGACY_SLOT, "RED_FAST_CHECK", *GREEN_PARAGRAPHS,
                            "LEDGER"), b"")
    try:
        template = expand_includes(_read(paths[0]), prompts_b)
        shared = expand_includes(_read(paths[1]), prompts_b)
        for placeholder, path in optional.items():
            values[placeholder] = _fragment(placeholder, path, prompts_b)
    except IncludeRefused as refusal:
        sys.stderr.buffer.write(refusal.args[0] + b"\n")
        return None, (2, b"")
    except git.GitFailed as failed:
        reason = " ".join((failed.stderr or "").split()) or str(failed)
        return None, _cannot(f"build-verify-prompt: git ls-files failed, so no touching cases can be listed: {reason}")
    return (template, shared, values), None


def _diff_paragraphs(request):
    supersede, sha = b"", request.supersede_base
    if sha:
        template = _read(f"{PROMPTS}/_verify-diff-supersede.md")
        supersede = template.replace(b"{{SUPERSEDE_BASE}}", os.fsencode(sha)) + b"\n"
    if sha := request.frozen_edit:
        supersede = _read(f"{PROMPTS}/_verify-diff-frozen.md").replace(b"{{FROZEN_EDIT}}", os.fsencode(sha)) + b"\n"
    if request.phase != "diff" or not carries_mark(trailing_markers(request.step_arg), "lint-repair"):
        return ((b"SUPERSEDE", supersede), (b"LINT_REPAIR", b"")), None
    root = request.root
    lint = detect_test_command.resolved("lint", "", root, run_line.base_claude_md(root, request.branch_base))
    if lint is None:
        return None, _cannot("build-verify-prompt: a lint-repair step needs the repo's declared lint command, and its"
                             " CLAUDE.md declares no `veri: lint:` line")
    repair = _read(f"{PROMPTS}/_verify-diff-lint-repair.md").replace(b"{{LINT_CMD}}", lint) + b"\n"
    return ((b"SUPERSEDE", supersede), (b"LINT_REPAIR", repair)), None


def _content_slots(request, shared, values):
    step_arg, phase, spec = request.step_arg, request.phase, _read(request.spec_arg)
    written = b"**one new failing test**"
    if phase == "red" and is_replaces_case_step(step_arg):
        written = b"**one replacement case per named case** (judge each of them, not only the target test)"
    number = 5 if phase in ("expand", "cover-new", "migrate") else 4
    return ((b"LAST_PHASE_CHECK", _last_phase_check(step_arg, phase, number)), (b"RED_WRITTEN", written),
            (b"SHARED", shared), (b"STEP", _step_block(step_arg)),
            (b"ISSUE_SPEC", spec + (_spec_rows_at(spec, request.branch_base) if phase == "branch" else b"")),
            *((placeholder.encode(), value) for placeholder, value in values.items()))


def _command_slots(request, slots, run_lines):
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
             *((slot, f"{HERE}/{script}.sh") for slot, script in scripts))
    return (*((slot, os.fsencode(text)) for slot, text in texts),
            (b"FULL_CMD", lambda: run_line.full_line(request.root, request.branch_base)),
            *zip((b"AFFECTED_RUN_LINE", b"RUN_LINE"), run_lines, strict=True))


def _filled(request, slots, fragments):
    template, shared, values = fragments
    try:
        run_lines = run_line.run_lines(request.root, branch_base=request.branch_base)
    except run_line.BaseUnresolved:
        return _cannot(f"build-verify-prompt: --branch-base '{request.branch_base}' names no commit git can resolve")
    paragraphs, refused = _diff_paragraphs(request)
    if refused is not None:
        return refused
    try:
        test_changes = [(b"TEST_CHANGES", test_change(request.test_ids))] if request.phase == TEST_CHANGE else []
    except UnheldCase as unheld:
        return _cannot(f"build-verify-prompt: a frozen record and HEAD do not both hold '{unheld}'")
    out = fill(template, (*paragraphs, *_content_slots(request, shared, values),
                          *_command_slots(request, slots, run_lines), *test_changes))
    if request.phase == "diff":
        out += _author_less_block(tunables.read("VERI_ISSUE"))
    if request.phase in ("green", "refactor"):
        changed = frozen_changes(request.step_arg, request.phase)
        if changed:
            out += b"\n\n" + changed
    return 0, out + b"\n\n" + _read(f"{PROMPTS}/_verify-output-contract.md") + b"\n"


def build(request):
    slots, refused = _checked_slots(request)
    if refused is None:
        fragments, refused = _read_fragments(request)
    return refused or _filled(request, slots, fragments)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
