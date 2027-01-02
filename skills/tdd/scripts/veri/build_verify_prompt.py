"""build-verify-prompt.sh's argument checks and rendering, run in-process.

The lint command in a lint-repair step's diff prompt is taken from `[commands]` of veri.toml, then the CLAUDE.md
`veri: lint:` line, nothing inferred; a run reads both files at its recorded branch base, handed in as --branch-base.
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys
from dataclasses import dataclass

import early_code
import entry
import event_log
import extra_code
import git
import paths
import run_line
import tunables
import verify_flags
from ledger import (
    INTERFACE_PHASES,
    carries_mark,
    trailing_markers,
)
from prompt_template import (
    IncludeRefused,
    break_timeout,
    expand_includes,
    fill,
)
from prompt_template import read as _read
from verify_prompt_frozen_changes import UnheldCase, test_change
from verify_prompt_frozen_changes import section as frozen_changes
from verify_prompt_pins import HEX_SHA, TEST_CHANGE, pin_ids, pin_ids_refusal
from verify_prompt_slots import (
    GREEN_PARAGRAPHS,
    LEGACY_SLOT,
    command_slots,
    content_slots,
    fragment,
    ledger_fragments,
    optional_fragments,
)

PHASES = ("red", "green", "refactor", "pin", "plan", "rebase", "transform", "diff", "surround", "break")
VERIFY_ONLY_PHASES = ("dual-stub", "branch")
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


def _read_fragments(request):
    phase = request.phase
    optional = optional_fragments(request.step_arg, phase, request.fast_cmd, request.spec_arg, PROMPTS)
    paths = [f"{PROMPTS}/verify-{phase}.md", f"{PROMPTS}/_shared.md", request.spec_arg, *optional.values()]
    if phase == "plan":
        optional["LEDGER"] = request.test_path
        paths.append(request.test_path)
    for path in paths:
        if not os.access(path, os.R_OK):
            return None, _cannot(f"build-verify-prompt: cannot read '{path}'")
    if phase == "plan":
        optional.update(ledger_fragments(request.test_path, PROMPTS))
    prompts_b = os.fsencode(PROMPTS)
    values = dict.fromkeys(("BUG_REPRODUCTION", "REFACTOR_PLAN", LEGACY_SLOT, "RED_FAST_CHECK", *GREEN_PARAGRAPHS,
                            "LEDGER"), b"")
    try:
        template = expand_includes(_read(paths[0]), prompts_b)
        shared = expand_includes(_read(paths[1]), prompts_b)
        for placeholder, path in optional.items():
            values[placeholder] = fragment(placeholder, path, prompts_b)
    except IncludeRefused as refusal:
        sys.stderr.buffer.write(refusal.args[0] + b"\n")
        return None, (2, b"")
    except git.GitFailed as failed:
        reason = " ".join((failed.stderr or "").split()) or str(failed)
        return None, _cannot(f"build-verify-prompt: git ls-files failed, so no touching cases can be listed: {reason}")
    return (template, shared, values), None


def _diff_paragraphs(request):
    supersede, sha = b"", request.supersede_base
    supersede_slot, step_kind_slot = b"SUPERSEDE", b"LINT_REPAIR"
    if sha:
        template = _read(f"{PROMPTS}/_verify-diff-supersede.md")
        supersede = template.replace(b"{{SUPERSEDE_BASE}}", os.fsencode(sha)) + b"\n"
    if sha := request.frozen_edit:
        supersede = _read(f"{PROMPTS}/_verify-diff-frozen.md").replace(b"{{FROZEN_EDIT}}", os.fsencode(sha)) + b"\n"
    markers = trailing_markers(request.step_arg)
    if extra_code.recognises(request.step_arg):
        extra = _read(f"{PROMPTS}/_verify-diff-extra-code.md") + extra_code.removed_listing(request.spec_arg) + b"\n"
        return ((supersede_slot, supersede), (step_kind_slot, extra)), None
    if carries_mark(markers, early_code.MARK):
        early = _read(f"{PROMPTS}/_verify-diff-early-code.md")
        return ((supersede_slot, supersede), (step_kind_slot, early)), None
    if request.phase != "diff" or not carries_mark(markers, "lint-repair"):
        return ((supersede_slot, supersede), (step_kind_slot, b"")), None
    root = request.root
    lint = run_line.lint_command(root, request.branch_base)
    if lint is None:
        return None, _cannot("build-verify-prompt: a lint-repair step needs the repo's declared lint command, and its"
                             " CLAUDE.md declares no `veri: lint:` line")
    repair = _read(f"{PROMPTS}/_verify-diff-lint-repair.md").replace(b"{{LINT_CMD}}", lint) + b"\n"
    return ((supersede_slot, supersede), (step_kind_slot, repair)), None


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
    out = fill(template, (*paragraphs, *content_slots(request, shared, values),
                          *command_slots(request, slots, run_lines, HERE), *test_changes,
                          (b"BREAK_TIMEOUT", break_timeout(request.spec_arg))))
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
