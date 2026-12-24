"""A step line's grammar: its box, its ⟦…⟧ markers and ⟂ marks, and the predicates that read them.
ledger imports them; every other module takes them from ledger."""
import re

SPACE = r"[ \t\n\v\f\r]"
STEP_RE = re.compile(rf"({SPACE}*-{SPACE})\[([ xX])\]( (.*))?")
MARK_DELIMITER = " ⟂ "
PHASES_RE = re.compile(r"⟦phases: ([^⟧]*)⟧")
TRAILING_RUN_RE = re.compile(r"((?:(?:^| |(?<=⟧))⟦[^⟦⟧]*⟧)+)(?: ⟂ [^⟦⟧⟂]*)*$")
HEADING_UNIT_RE = re.compile(r"(?:[^`]*(?<=\s)`(?=\S)[^`]*`)*+[^`]*(?=`)")


def body(step):
    """step's text before its first ' ⟂ ' mark; step itself when it carries none."""
    return step.split(MARK_DELIMITER, 1)[0]


def retire_mark(reason):
    """The mark that retires a step, e.g. retire_mark("already holds")."""
    return f" ⟂ retired {reason}"


def is_retired(text):
    """True when text carries any retire mark."""
    return "⟂ retired" in text


def mark(phase, state):
    """The mark a phase appends to its step: state is "done" for its commit, "owed" for a contract filed as owed."""
    return f" ⟂ {phase} {state}"


def trailing_markers(step):
    """The run of ⟦…⟧ markers ending step's text, before any ⟂ marks; "" for none."""
    run = TRAILING_RUN_RE.search(step)
    return run.group(1) if run else ""


def unit_of(text):
    """The unit a skill-edit step names: its first path-shaped backticked span, or None.

    A heading unit (`<file>#<heading>`) runs past inner pairs, each opened by a backtick that whitespace precedes
    and a non-space follows, to the first other backtick, so a heading holding backticks stays whole and one
    closed by punctuation ends there, before any later span; with no such backtick it is the plain span.
    """
    for match in re.finditer(r"`([^`]+)`", text):
        span = match.group(1)
        if "/" in span or span.endswith(".md"):
            heading = HEADING_UNIT_RE.match(text, match.start(1)) if "#" in span else None
            return heading.group() if heading else span
    return None


def carries_mark(text, name):
    """True when ⟦name⟧ occurs anywhere in text."""
    return f"⟦{name}⟧" in text


SKILL_EDIT_MARK = "⟦skill-edit⟧"
OWED_REFACTOR_MARK = "⟦owed-refactor⟧"


def has_kind(step, mark):
    """True when step is of the kind <mark> names (a full mark, "⟦ci-repair⟧"; "⟦phases:" for a phases mark).

    A kind comes from the step's trailing marker run, plus exactly one leading form: a leading ⟦skill-edit⟧.
    step may be a whole ledger line, its `- [ ] ` / `- [x] ` prefix is dropped first. A mark quoted anywhere else,
    or leading any other step, is no kind (#4709)."""
    found = STEP_RE.fullmatch(step)
    text = (found.group(4) or "") if found else step
    if mark in trailing_markers(text):
        return True
    return mark == SKILL_EDIT_MARK and text.startswith(SKILL_EDIT_MARK)


def is_skill_edit(step):
    return has_kind(step, SKILL_EDIT_MARK)


GO_RED_MARK = "⟦go-red⟧"
GO_RED_PROBE_RE = re.compile(r"probe `([^`]+)` `([^`]+)` → `([^`]*)` on `([^`]+)`")


def is_go_red(step):
    """True when ⟦go-red⟧ is among step's trailing markers, the rule is_diff_checked applies to its kind: a guard proven
    by a mutation probe on its named case. A mention elsewhere in the text (a backticked `⟦go-red⟧`, a leading marker)
    is not. The one go-red test every stage applies (tick-ledger, step-tick, run-step, red-half, go-red-step)."""
    return carries_mark(trailing_markers(step), "go-red")


def go_red_probe(step):
    """(file, old, new, case) a ⟦go-red⟧ step's ``probe `<file>` `<old>` → `<new>` on `<case>` `` names; None when
    the step names no such probe."""
    match = GO_RED_PROBE_RE.search(step)
    return match.groups() if match else None


def is_human_owed(step):
    step = step.strip()
    return step.startswith("⟦human-owed⟧") or carries_mark(trailing_markers(step), "human-owed")


def listed_phases(step):
    """The phases step lists, in order; [] for a step that lists none."""
    listed = PHASES_RE.search(trailing_markers(step))
    return [phase.strip() for phase in listed.group(1).split(",")] if listed else []


def next_phase(step):
    """The first phase step lists and has not marked done, or None once a phase is marked owed.

    cover-new and dual-stub run before migrate whatever order the step lists them in.
    """
    phases = listed_phases(step)
    for early in ("cover-new", "dual-stub"):
        if early in phases and "migrate" in phases:
            phases.remove(early)
            phases.insert(phases.index("migrate"), early)
    for phase in phases:
        if mark(phase, "owed") in step:
            return None
        if mark(phase, "done") not in step:
            return phase
    return None
