"""build-develop-prompt.sh's argument checks."""
import re

from ledger import INTERFACE_PHASES

DEVELOP_INTERFACE_PHASES = INTERFACE_PHASES[:1] + ("beside",) + INTERFACE_PHASES[1:]
LEGACY_PHASE = "legacy"
PHASES = ("red", "green", "refactor", "cover", "seam", "break", "breaks", "surround", "transform", "diff", "structural",
          "predicate", "revise",
          "reconcile", "exhausted", "over-budget", "rebase", "replaces-report", "red-contradicted", "red-repair",
          "red-supersede", "test-quality", LEGACY_PHASE) + DEVELOP_INTERFACE_PHASES
REVISE_PHASES = ("red", "green", "refactor", "transform", "diff")
WANT = {"red": 4, "green": 7, "refactor": 5, "cover": 4, "seam": 4, "break": 4, "breaks": 5, "surround": 4,
        "transform": 4, "diff": 5, "structural": 5,
        "predicate": 5, "revise": 6, "reconcile": 6, "exhausted": 5, "over-budget": 6, "rebase": 7,
        "replaces-report": 6, "red-contradicted": 5, "red-repair": 6, "red-supersede": 6,
        "test-quality": 4, LEGACY_PHASE: 4,
        **dict.fromkeys(DEVELOP_INTERFACE_PHASES, 4)}
ACCEPTED_WANT = {**WANT, "dual-stub": 4}
WANT_PHASES = "|".join(PHASES + ("dual-stub",))
REVISABLE_PHASES = REVISE_PHASES + DEVELOP_INTERFACE_PHASES + ("dual-stub", "rebase", "surround", "break")
WANT_REVISE_PHASES = "|".join(REVISABLE_PHASES)


class Refusal:
    """A refusal: `message` (str or bytes; None for the usage line alone), exit `code` 2, and whether the usage line
    follows (`usage`; the refusals of arguments do, those of rendering do not)."""
    __slots__ = ("message", "code", "usage")

    def __init__(self, message, usage=True):
        self.message = message
        self.code = 2
        self.usage = usage


class Arguments:
    """The checked arguments: `phase`, `revised_phase` ("" unless phase is revise),
    the `names` each argument after the phase
    goes by (`args` aligned to them, the revised phase already taken off) and `args`."""
    __slots__ = ("phase", "revised_phase", "names", "args")

    def __init__(self, phase, revised_phase, names, args):
        self.phase = phase
        self.revised_phase = revised_phase
        self.names = names
        self.args = args


def _argument_names(phase, revised_phase):
    return ["<issue-spec-file>", "<step-text>", "<test-cmd>"] + {
        "diff": ["<fast-cmd>"],
        "green": ["<test-path>", "<target-test>", "<fast-cmd>"],
        "structural": ["<issue-touched-files>"],
        "predicate": ["<issue-touched-files>"],
        "refactor": ["<touched-files>"],
        "revise": ["<reason-file>"] + (["<fast-cmd>"] if revised_phase == "diff" else []),
        "exhausted": ["<reason-file>"],
        "reconcile": ["<branch>", "<remote-sha>"],
        "rebase": ["<onto-sha>", "<pre-rebase-sha>", "<conflicting-files>"],
        "over-budget": ["<spent>", "<budget>"],
        "replaces-report": ["<report-file>", "<missing-cases-file>"],
        "red-contradicted": ["<case>"],
        "red-repair": ["<case>", "<report-file>"],
        "red-supersede": ["<report-file>", "<case>"],
        "test-quality": ["<test-file>"],
        "breaks": ["<component-files>"],
    }.get(phase, [])


def arguments(argv):
    """The `Arguments` of argv, or a `Refusal` of the first check it fails; a pure answer, nothing is written.

    The checks run in this order and the order is part of the behaviour: no argument; unknown phase; too few arguments
    for the phase; (revise) an empty then an unknown phase to revise; the first empty required argument by position;
    (over-budget) a non-decimal spent or budget. No check reads a file.
    """
    if not argv:
        return Refusal(None)
    phase = argv[0]
    if phase not in ACCEPTED_WANT:
        return Refusal(f"build-develop-prompt.sh: unknown phase '{phase}' (want {WANT_PHASES})")
    if len(argv) < ACCEPTED_WANT[phase]:
        return Refusal(f"build-develop-prompt: {phase} needs {ACCEPTED_WANT[phase]} arguments, got {len(argv)}")
    args = argv[1:]
    if phase in ("test-quality", LEGACY_PHASE):
        args.insert(1, "-")  # no step: these leaves read the whole run, not one step
    revised_phase = ""
    if phase == "revise":
        revised_phase = args.pop(0)
        if not revised_phase:
            return Refusal("build-develop-prompt: missing <phase> being revised")
        if revised_phase not in REVISABLE_PHASES:
            return Refusal(f"build-develop-prompt.sh: unknown phase to revise '{revised_phase}' "
                           f"(want {WANT_REVISE_PHASES})")
    names = _argument_names(phase, revised_phase)
    for index, name in enumerate(names):
        if not (args[index] if index < len(args) else ""):
            return Refusal(f"build-develop-prompt: missing {name}")
    if phase == "over-budget":
        for name, value in zip(names[3:], args[3:], strict=False):
            if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", value):
                return Refusal(f"build-develop-prompt: {name} '{value}' is not a non-negative decimal number")
    return Arguments(phase, revised_phase, names, args)
