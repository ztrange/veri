"""The report's refactor totals, per step and for the issue."""


def refactor_total(label, marks):
    """(label, passes, transforms landed or None, passes that landed nothing or None, [(stop reason, passes)])
    over refactor marks; the two counts are None when a mark's transforms is not a number."""
    moved = [mark.get("transforms", "") for mark in marks]
    reasons = {}
    for mark in marks:
        reasons[mark["stopped"]] = reasons.get(mark["stopped"], 0) + 1
    numeric = all(count.isdigit() for count in moved)
    return (label, len(marks), sum(map(int, moved)) if numeric else None,
            moved.count("0") if numeric else None, sorted(reasons.items()))


def refactor_totals(passes, structural, structural_marked):
    """One `refactor_total` per step that had a refactor pass, then one for the issue (the structural pass
    counted when it was marked); [] when no pass and no structural mark exists."""
    if not (passes or structural_marked):
        return []
    by_step = {}
    for each in passes:
        by_step.setdefault(each["step"], []).append(each["mark"])
    every = [mark for marks in by_step.values() for mark in marks]
    rows = [refactor_total(step, marks) for step, marks in by_step.items()]
    if structural_marked:
        every = every + [dict(structural, transforms=structural.get("transforms", ""))]
    return rows + [refactor_total("issue", every)]
