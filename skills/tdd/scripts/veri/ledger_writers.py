"""The ledger writers: tick, phase-mark and clear the first step a matcher selects, over ledger's grammar.

Interface: ledger_tick, ledger_mark_phase, ledger_mark_surround_short, ledger_clear_pending, tick_line.
"""
from ledger import PENDING_MARK, STEP_RE, listed_phases, mark, next_phase


def _rewrite_first_step(text, selects, rewrite):
    """(True, text with the first step line selects accepts rewritten), or (False, text)."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        match = STEP_RE.fullmatch(line)
        if match and selects(match, line):
            lines[i] = rewrite(match, line)
            return True, "\n".join(lines)
    return False, text


def _open_holding(matcher):
    """A selector accepting an open step line that holds matcher."""
    return lambda match, line: match.group(2) == " " and matcher in line


def tick_line(match):
    """The step line a STEP_RE match was made of, its box ticked."""
    return f"{match.group(1)}[x]{match.group(3) or ''}"


def ledger_tick(text, matcher, pending=False):
    """(True, text with the first open step holding matcher ticked), or (False, text)."""
    return _rewrite_first_step(
        text,
        _open_holding(matcher),
        lambda match, line: f"{tick_line(match)}{PENDING_MARK if pending else ''}",
    )


def _with_phase_mark(line, phase, state):
    """line with mark(phase, state) appended; ValueError when line does not list phase or phase is not next."""
    if phase not in listed_phases(line):
        raise ValueError(f"step does not list phase '{phase}'")
    if next_phase(line) != phase:
        raise ValueError(f"phase '{phase}' is not the step's next phase")
    return line + mark(phase, state)


def ledger_mark_phase(text, matcher, phase, owed=False):
    """(True, text with the first open step holding matcher marked phase done, or owed), or (False, text).

    ValueError when that step does not list phase.
    """
    return _rewrite_first_step(
        text,
        _open_holding(matcher),
        lambda match, line: _with_phase_mark(line, phase, "owed" if owed else "done"),
    )


_SURROUND, _SHORT = "surround", "short"
SURROUND_SHORT_MARK = mark(_SURROUND, _SHORT)


def ledger_mark_surround_short(text, matcher):
    """(True, text with the first open step holding matcher marked ⟂ surround short), (None, text) when that step
    already carries the mark (its one free relaunch is spent), or (False, text) when no open step holds matcher.

    ValueError when surround is not that step's next phase.
    """
    spent = []

    def rewrite(match, line):
        if line.endswith(SURROUND_SHORT_MARK) or SURROUND_SHORT_MARK + " " in line:
            spent.append(line)
            return line
        return _with_phase_mark(line, _SURROUND, _SHORT)

    found, new = _rewrite_first_step(text, _open_holding(matcher), rewrite)
    return (None, text) if spent else (found, new)


def ledger_clear_pending(text, matcher):
    """(True, text with the first line holding matcher cleared of the mark), or (False, text)."""
    return _rewrite_first_step(
        text,
        lambda match, line: match.group(2) != " " and line.endswith(PENDING_MARK) and matcher in line,
        lambda match, line: line.removesuffix(PENDING_MARK),
    )
