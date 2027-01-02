"""build-develop-prompt.sh's argument checks and rendering, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import shlex
import sys
from typing import NamedTuple

import early_code
import entry
import event
import event_log
import extra_code
import paths
import rejection_reason
import run_line
import tidy_first
import tunables
from develop_arguments import (  # noqa: F401
    LEGACY_PHASE,
    PHASES,
    REVISE_PHASES,
    WANT_PHASES,
    Arguments,
    Refusal,
    arguments,
)
from ledger import INTERFACE_PHASES, carries_mark, trailing_markers
from prompt_template import (
    IncludeRefused,
    break_timeout,
    expand_includes,
    fill,
    has_heading,
    spec_text_of,
)
from replaces_case import is_replaces_case_step
from replaces_case import parse as parse_replaces_case

HERE = paths.scripts_of(__file__)
PROMPTS = f"{HERE}/prompts"
DIFF_KIND_SLOT = "DIFF_KIND"
ARGUMENT_PLACEHOLDERS = {"<test-path>": "TEST_PATH", "<target-test>": "TARGET_TEST", "<fast-cmd>": "FAST_CMD",
                         "<touched-files>": "TOUCHED_FILES", "<issue-touched-files>": "TOUCHED_FILES",
                         "<branch>": "BRANCH", "<remote-sha>": "REMOTE_SHA", "<spent>": "SPENT", "<budget>": "BUDGET",
                         "<onto-sha>": "ONTO_SHA", "<pre-rebase-sha>": "PRE_REBASE_SHA",
                         "<conflicting-files>": "CONFLICTING_FILES", "<report-file>": "REPORT_FILE",
                         "<case>": "CASE", "<component-files>": "COMPONENT_FILES"}
USAGE = f"usage: build-develop-prompt.sh {WANT_PHASES} <issue-spec-file> <step-text> <test-cmd> ..."


def _read(path):
    with open(path, "rb") as f:
        return f.read().replace(b"\0", b"").rstrip(b"\n")


def _frozen_test_text(reason, phase, revised_phase):
    if (phase, revised_phase) not in (("revise", "green"), ("exhausted", "")):
        return reason
    return re.sub(rb"^TEST_TEXT:[ \t]*(.*)$", rb"Frozen test text, which you may not edit, so not yours to fix: \1",
                  reason, flags=re.MULTILINE)


def _without_test_command(spec):
    return b"\n".join(line for line in spec.split(b"\n") if not line.startswith(b"Test command:")).rstrip(b"\n")


def _without_red_report(text):
    text = re.sub(rb"^(?:FAIL_OUTPUT|PREDICTION_NOTE|SETUP|TEST_PATH|TARGET_TEST|COVERING_TESTS):.*\n", b"",
                  text, flags=re.MULTILINE)
    return re.sub(rb" PREDICTION: FAIL_OUTPUT: PREDICTION_NOTE: SETUP:\? TEST_PATH:\? TARGET_TEST:\?"
                  rb"(?: COVERING_TESTS:\?)? \|", b" PREDICTION: |", text)


def _bullets(cases):
    return "".join(f"\n- {case}" for case in cases)


class Fragments:
    """The prompt fragments a phase uses, as file names under `scripts/prompts/`:
    `template` (the phase's own file), `bug` (the bug-reproduction file or None),
    `marked` (slot -> file, ordered: one per
    step marker or revise sub-phase that brings a paragraph), `freeze` (the files the FREEZE_RULE slot joins, ordered),
    `inline` (slot -> file, ordered: spliced where the template carries the slot), `repair` (the step is a suite or ci
    repair) and `replaces_red` (the red cases are a replaces-case step's)."""
    __slots__ = ("template", "bug", "marked", "freeze", "inline", "repair", "replaces_red")


class _PhaseStep(NamedTuple):
    phase: str
    revised_phase: str
    step: str


def _diff_kind_fragment(phase_step):
    phase, revised_phase, step = phase_step
    markers = trailing_markers(step)
    if extra_code.recognises(step):
        return "_develop-diff-extra-code.md"
    if carries_mark(markers, early_code.MARK):
        return "_develop-diff-early-code.md"
    if carries_mark(markers, "retire-pins"):
        return "_develop-diff-retire-pins.md"
    if carries_mark(markers, "redundant-case"):
        return "_develop-diff-redundant.md"
    if "diff" in (phase, revised_phase) and carries_mark(markers, "test-quality"):
        return "_develop-diff-test-quality.md"
    return None


def _marker_fragments(phase_step, replaces_case):
    phase, revised_phase, step = phase_step
    markers = trailing_markers(step)
    marked = {}
    freeze = []
    repair = False
    diff_kind = _diff_kind_fragment(phase_step)
    if diff_kind:
        marked[DIFF_KIND_SLOT] = diff_kind
    if phase == "red" and carries_mark(markers, "ci-repair"):
        marked["CI_REPAIR"] = "_develop-red-ci-repair.md"
    if phase == "red" and carries_mark(markers, "fixture-repair"):
        marked["FIXTURE_REPAIR"] = "_develop-red-fixture-repair.md"
    if "green" in (phase, revised_phase):
        if replaces_case:
            marked["REPLACES_CASE"] = "_develop-green-replaces-case.md"
        if carries_mark(markers, "suite-repair"):
            marked["SUITE_REPAIR"] = "_develop-green-suite-repair.md"
        if carries_mark(markers, "fixture-repair"):
            marked["FIXTURE_REPAIR"] = "_develop-green-fixture-repair.md"
        repair = carries_mark(markers, "suite-repair") or carries_mark(markers, "ci-repair")
        if not (repair and phase == "revise"):
            freeze.append("_develop-repair-test-edit.md" if repair else "_develop-green-freeze-rule.md")
        if not repair and "⟦guard-subject: " in markers:
            freeze.append("_develop-guard-subject-grant.md")
    if revised_phase in INTERFACE_PHASES + ("dual-stub",):
        frozen = "production" if revised_phase in ("contract-a", "dual-stub") else "test"
        marked["FREEZE_RULE"] = f"_develop-revise-freeze-{frozen}.md"
    return marked, freeze, repair


def fragments(phase, revised_phase, step, has_bug):
    """The `Fragments` for a phase, the phase it revises ("" unless revise), the step text and whether the spec has a
    Bug section; a pure function of its inputs, reading no file.

    The orders are behaviour: `marked` is the order its files are checked for readability (after the spec, the phase's
    argument files and the bug file), `inline` the order they are expanded, so the first refusal printed is the first
    in that order. The ci-repair mark counts for the freeze rule only with a green phase, and a revise of a repair
    gets no freeze rule at all."""
    chosen = Fragments()
    chosen.template = f"develop-{'revise-diff' if revised_phase == 'diff' else phase}.md"
    chosen.bug = "_develop-red-bug.md" if has_bug else None
    replaces_case = is_replaces_case_step(step)
    marked, freeze, repair = _marker_fragments(_PhaseStep(phase, revised_phase, step), replaces_case)
    replaces_red = "red" in (phase, revised_phase) and replaces_case
    inline = {"NODE_ID_RULE": "_develop-node-id-rule.md",
              "RED_LEAD": "_develop-red-lead-replaces-case.md" if replaces_red else "_develop-red-lead.md"}
    if phase != "revise" or replaces_red:
        inline["RED_CASES"] = "_develop-red-cases-replaces-case.md" if replaces_red else "_develop-red-cases.md"
    inline["TEST_REWRITE"] = "_develop-" + {"red": "test-rewrite-grant", "contract-a": "test-move-contract-a",
                                            "surround": "test-rewrite-surround"}.get(revised_phase,
                                                                                     "test-rewrite-none") + ".md"
    if revised_phase == "green":
        inline["WRONG_TEST_REPORT"] = "_develop-wrong-test-report.md"
        inline["WRONG_TEST_FORMAT"] = "_develop-wrong-test-format.md"
    chosen.marked, chosen.freeze, chosen.inline = marked, freeze, inline
    chosen.repair, chosen.replaces_red = repair, replaces_red
    return chosen


def _argument_values(parsed):
    """The values the arguments after the test command, and the files they name, give the placeholders."""
    phase, revised_phase, names, args = parsed.phase, parsed.revised_phase, parsed.names, parsed.args
    values = {}
    for name, value in zip(names[3:], args[3:], strict=False):
        if name in ARGUMENT_PLACEHOLDERS:
            values[ARGUMENT_PLACEHOLDERS[name]] = os.fsencode(
                run_line.wrap_fast(value) if name == "<fast-cmd>" else value)
    if phase == "test-quality":
        values["TEST_FILES"] = os.fsencode(_bullets(args[3:]).lstrip("\n"))
    if phase == LEGACY_PHASE:
        values["PLAN"] = _read(args[3])
    if phase == "red-supersede":
        values["CASES"] = os.fsencode(_bullets(args[4:]))
    if phase == "red-repair":
        reason = re.search(rb"^WRONG_TEST:[ \t]*(.*)$", _read(args[4]), re.MULTILINE)
        values["WRONG_TEST_REASON"] = reason.group(1) if reason else b""
        if args[5:]:
            values["SUPERSEDED_CASES"] = os.fsencode(
                "\n\nThe step also supersedes these older cases:" + _bullets(args[5:]))
    if phase == "refactor":
        values["REFACTOR_BUDGET"] = os.fsencode(tunables.get("VERI_REFACTOR_BUDGET", unless_empty=True))
        values["NEAR_DUPLICATES"] = (_read(args[4]).strip() if args[4:] else b"") or b"none"
    values["REVISE_PHASE"] = os.fsencode(revised_phase)
    return values


def _step_argument(step):
    """The quoted step, followed by an --except for each case the event log records as rerouted from it."""
    try:
        rerouted = [e.get("case") for e in event_log.events(".", "reroute")
                    if e.get("step") == step
                    and e.get("kind") in ("red", "repair", "supersede") and e.get("case")]
    except OSError:
        rerouted = []
    ids = dict.fromkeys(w for field in rerouted for w in shlex.split(field))
    return os.fsencode(" ".join([shlex.quote(step)] + ["--except " + shlex.quote(c) for c in ids]))


def _run_values(spec, step, test_cmd):
    """The values of the spec, the step, the test command, the scripts a prompt names and the run lines."""
    values = {"ISSUE_SPEC": _without_test_command(_read(spec)), "STEP": os.fsencode(step),
              "TEST_CMD": os.fsencode(test_cmd), "TIMED_TEST_RUN": os.fsencode(f"{HERE}/timed-test-run.sh"),
              "BREAK_TIMEOUT": break_timeout(spec),
              "AFFECTED_SUITES": os.fsencode(f"{HERE}/affected-suites.sh"),
              "TESTS_FROZEN": os.fsencode(f"{HERE}/tests-frozen.sh"),
              "PRE_EXISTING_RED": os.fsencode(f"{HERE}/suite-red-resume.sh")}
    values["AFFECTED_RUN_LINE"], values["RUN_LINE"] = run_line.run_lines()
    return values


def _first_unreadable(paths):
    return next((path for path in paths if not os.access(path, os.R_OK)), None)


def _spliced(slots, inline, text, prompts_b):
    """slot -> its expanded fragment, for each of `slots` that has one in `inline` and stands in `text`."""
    return {slot: expand_includes(b"{{INCLUDE:" + inline[slot].encode() + b"}}", prompts_b)
            for slot in slots if slot in inline and b"{{" + slot.encode() + b"}}" in text}


class _Prompt:
    """The prompt being built: the checked `Arguments`, their `Fragments` and the values its placeholders take."""
    __slots__ = ("parsed", "chosen", "values")
    PLACEHOLDERS = ("SHARED", "ISSUE_SPEC", "BUG_REPRODUCTION", "RED_CASES", "RED_LEAD", "REPLACES_CASE",
                    "SUITE_REPAIR", "FIXTURE_REPAIR", "CI_REPAIR", DIFF_KIND_SLOT, "STEP", "TEST_CMD",
                    "TEST_PATH", "TARGET_TEST", "FAST_CMD", "TIMED_TEST_RUN", "TESTS_FROZEN", "TOUCHED_FILES",
                    "NODE_ID_RULE",
                    "REFACTOR_BUDGET", "REVISE_PHASE", "FREEZE_RULE", "WRONG_TEST_REPORT", "WRONG_TEST_FORMAT",
                    "TEST_REWRITE", "REJECTION_REASON", "BRANCH", "REMOTE_SHA", "SPENT", "BUDGET", "ONTO_SHA",
                    "PRE_REBASE_SHA", "CONFLICTING_FILES", "REPORT_FILE", "MISSING_CASES", "CASE", "CASES",
                    "WRONG_TEST_REASON", "SUPERSEDED_CASES", "ISSUE_NUMBER", "STEP_ARGUMENT", "AFFECTED_RUN_LINE",
                    "RUN_LINE", "TEST_FILES", "SMELL_NAMES", "NEAR_DUPLICATES", "PRE_EXISTING_RED")

    def __init__(self, parsed, chosen):
        self.parsed, self.chosen = parsed, chosen
        self.values = dict.fromkeys(self.PLACEHOLDERS, b"")

    def readable_files(self):
        """(the paths every prompt reads, placeholder -> optional file), or a `Refusal` for the first unreadable one."""
        phase, args = self.parsed.phase, self.parsed.args
        paths = [f"{PROMPTS}/{self.chosen.template}", f"{PROMPTS}/_develop-shared.md", args[0]]
        optional = {}
        if phase in ("revise", "exhausted"):
            optional["REJECTION_REASON"] = args[3]
        if self.chosen.bug:
            optional["BUG_REPRODUCTION"] = f"{PROMPTS}/{self.chosen.bug}"
        if phase in ("red-repair", "refactor") and args[4:]:
            paths.append(args[4])
        if phase == "replaces-report":
            optional["MISSING_CASES"] = args[4]
            paths.append(args[3])
        optional.update((slot, f"{PROMPTS}/{name}") for slot, name in self.chosen.marked.items())
        paths += optional.values()
        unreadable = _first_unreadable(paths)
        if unreadable is not None:
            return Refusal(f"build-develop-prompt: cannot read '{unreadable}'", usage=False)
        return paths, optional

    def expanded(self, files):
        """The template, its inline fragments' and optional files' values put into `self.values`, or a `Refusal`."""
        parsed, chosen, values = self.parsed, self.chosen, self.values
        phase, revised_phase = parsed.phase, parsed.revised_phase
        paths, optional = files
        prompts_b = os.fsencode(PROMPTS)
        text = expand_includes(_read(paths[0]), prompts_b)
        values["SHARED"] = expand_includes(_read(paths[1]), prompts_b)
        if b"{{ISSUE_NUMBER}}" in text:
            issue = tunables.read("VERI_ISSUE") or ""
            if entry.whole_number(issue, 0) is None:
                return Refusal("build-develop-prompt: a revise prompt needs VERI_ISSUE, the run's issue number",
                               usage=False)
            values["ISSUE_NUMBER"] = issue.encode()
            values["STEP_ARGUMENT"] = _step_argument(parsed.args[1])
        spliced = _spliced(("NODE_ID_RULE", "RED_LEAD", "RED_CASES", "TEST_REWRITE"), chosen.inline, text, prompts_b)
        values.update(spliced)
        if "RED_CASES" in spliced and chosen.replaces_red and phase == "revise":
            values["RED_CASES"] = b"\n\n" + values["RED_CASES"]
        if phase == "revise" and revised_phase != "red":
            text = _without_red_report(text)
        values.update(_spliced(("WRONG_TEST_REPORT", "WRONG_TEST_FORMAT"), chosen.inline, text, prompts_b))
        for placeholder, path in optional.items():
            values[placeholder] = _read(path)
            if placeholder in chosen.marked:
                values[placeholder] = expand_includes(b"\n\n" + values[placeholder], prompts_b)
        return text

    def _replaces_case_addendum(self):
        """What follows the replaces-case paragraph: the cases the step names, then those still owed for deletion."""
        phase, args = self.parsed.phase, self.parsed.args
        addendum = b""
        named = parse_replaces_case(args[1]) if "REPLACES_CASE" in self.chosen.marked else None
        if named:
            names, suite = named
            addendum += (f"\n\nThe step names these cases in {suite}:{_bullets(names)}\n\n"
                         "Delete each listed case whose replacement verify-pin passed, not only the case "
                         "your target test id replaces.").encode()
        if phase == "green" and "REPLACES_CASE" in self.chosen.marked and len(args) > 6 and args[6]:
            addendum += b"\n\nStill owed for deletion: " + os.fsencode(args[6])
        return addendum

    def _apply_rejection_reason(self):
        """Rewords the rejection reason for the phase, and grants the test edit its `TEST_CHANGE:` lines call for."""
        phase, revised_phase, values = self.parsed.phase, self.parsed.revised_phase, self.values
        values["REJECTION_REASON"] = _frozen_test_text(values["REJECTION_REASON"], phase, revised_phase)
        if (phase, revised_phase) == ("revise", "refactor") and re.search(
                rb"^TEST_CHANGE:[ \t]*.+::.", values["REJECTION_REASON"], re.MULTILINE):
            values["TEST_REWRITE"] += (b" You may edit the cases the `TEST_CHANGE:` lines of the rejection reason "
                                       b"name, and the helpers they call, only to put the lost check back.")

    def _apply_step_addenda(self):
        """Adds the step's addenda to the values of the paragraphs they follow."""
        self.values["REPLACES_CASE"] += self._replaces_case_addendum()
        if self.chosen.marked.get(DIFF_KIND_SLOT) == "_develop-diff-extra-code.md":
            self.values[DIFF_KIND_SLOT] += extra_code.removed_listing(self.parsed.args[0])

    def filled(self, text):
        """`text` with its placeholders filled from `self.values`, or a `Refusal`."""
        parsed, chosen, values = self.parsed, self.chosen, self.values
        phase, revised_phase, args = parsed.phase, parsed.revised_phase, parsed.args
        spec, step = args[0], args[1]
        prompts_b = os.fsencode(PROMPTS)
        freeze = [f"{PROMPTS}/{name}" for name in chosen.freeze]
        values["REJECTION_REASON"] = rejection_reason.worded(values["REJECTION_REASON"], revised_phase)
        values["TEST_REWRITE"] += rejection_reason.edit_grant(values["REJECTION_REASON"], revised_phase)
        self._apply_step_addenda()
        values.update(_run_values(spec, step, args[2]))
        if b"{{SMELL_NAMES}}" in text:
            values["SMELL_NAMES"] = tidy_first.catalogue_names().encode()
        lazy = {}
        if freeze:
            lazy["FREEZE_RULE"] = lambda: b"".join(expand_includes(b"\n\n" + _read(path), prompts_b) for path in freeze)
        if phase == "revise" and revised_phase == "green" and chosen.repair:
            lazy["TEST_REWRITE"] = lambda: b""
        try:
            text = fill(text, ((name.encode(), lazy.get(name, value)) for name, value in values.items()))
        except IncludeRefused as refusal:
            return Refusal(refusal.args[0], usage=False)
        run_state = os.fsencode(os.path.join(event.toplevel() or os.getcwd(), ".tdd"))
        for name in (b"red-prediction.md", b"red-run-output.txt"):
            text = text.replace(b"`.tdd/" + name + b"`", b"`" + run_state + b"/" + name + b"`")
        if phase == "revise" and not text.strip():
            return Refusal(f"build-develop-prompt: the revise prompt for '{revised_phase}' is empty", usage=False)
        return text


def render(parsed, chosen):
    """The prompt text (bytes, no trailing newline) for the checked `Arguments` and their `Fragments`, or a `Refusal`
    with no usage line.

    Files are read in this order, and the order is behaviour: every file the prompt is built from is first checked
    readable (template, shared rules, spec, the phase's argument files, then the optional and marked fragments), the
    first unreadable one refused; then the template and shared rules are read, VERI_ISSUE is demanded when the template
    carries ISSUE_NUMBER, the inline fragments are expanded (the first missing partial is refused), and last the
    placeholders are filled in the order of `values`, a later value seeing what an earlier one inserted. A revise
    prompt that renders empty is refused."""
    prompt = _Prompt(parsed, chosen)
    files = prompt.readable_files()
    if isinstance(files, Refusal):
        return files
    prompt.values.update(_argument_values(parsed))
    try:
        text = prompt.expanded(files)
    except IncludeRefused as refusal:
        return Refusal(refusal.args[0], usage=False)
    if isinstance(text, Refusal):
        return text
    return prompt.filled(text)


def main(argv):
    parsed = arguments(argv)
    if isinstance(parsed, Arguments):
        spec, step = parsed.args[0], parsed.args[1]
        chosen = fragments(parsed.phase, parsed.revised_phase, step, has_heading(spec_text_of(spec), b"Bug"))
        parsed = render(parsed, chosen)
    if isinstance(parsed, Refusal):
        if parsed.usage:
            entry.refuse(parsed.message, usage=USAGE)
        else:
            entry.write(sys.stderr, parsed.message, before=False, after=False)
        return parsed.code
    sys.stdout.buffer.write(parsed + b"\n")
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
