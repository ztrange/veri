"""The one other test file holding a recorded case that has moved, and the record line naming it."""
import os

import case_history
import case_identity
import frozen_record
from case_reader import is_test_path
from frozen_record import body_line

HEAD = "HEAD"


def sole_holder(name, case):
    """(path, bodies) of the one other file holding `case` at HEAD, when HEAD no longer holds `name`; else None."""
    if name in case_history.paths_at(HEAD, os.path.dirname(name)):
        return None
    found = holders(name, case)
    return found[0] if len(found) == 1 else None


def holders(name, case):
    """(path, bodies) of each test file holding `case` at HEAD, searched as `name`'s language spells it."""
    found = []
    holding = case_history.paths_holding if name.endswith((".py", ".go")) else case_history.paths_holding_escaped
    for path in holding(HEAD, case):
        if not is_test_path(path) or any(part.startswith(".") for part in path.split("/")[:-1]):
            continue
        bodies = case_identity.bodies_of(case_history.text_at(HEAD, path, quiet=True), case)
        if bodies:
            found.append((path, bodies))
    return found


def moved_to(name, case, recorded):
    """(path, body) of the one test file holding `case`, once, at HEAD, when that body keeps `recorded`'s assertion
    lines; else None. For a `case` that `name` no longer holds."""
    found = holders(name, case)
    if len(found) != 1 or len(found[0][1]) != 1:
        return None
    path, (body,) = found[0]
    if case_identity.assertion_lines(body) == case_identity.assertion_lines(recorded):
        return path, body
    return None


def moved_line(found, case):
    text = case_history.text_at(HEAD, found[0], quiet=True)
    line = body_line(found[0], case, found[1])
    if case_identity.helpers_in(text, found[1]):
        line += "\n" + frozen_record.helpers_line(found[0], case, case_identity.helper_digest(text, found[1]))
    return line
