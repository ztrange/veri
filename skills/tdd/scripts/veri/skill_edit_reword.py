"""The correction of an issue row the trace called untrue."""
import os
import re

import fused
import prompt_template
from paths import SCRIPTS

LEAF = "develop-row"


def propose(issue, unit, rows, line):
    """Launches the develop-row leaf on the row of the UNTRACED `line`; nothing when `issue` is not named
    issue-<n>-body."""
    if not re.fullmatch(r"issue-\d+-body", os.path.basename(issue)):
        return
    _, row_id, reason = line.split(None, 2)
    stem = ".tdd/" + LEAF
    template = prompt_template.read(os.path.join(SCRIPTS, "prompts", LEAF + ".md"))
    pairs = ((b"UNIT", unit), (b"ID", row_id), (b"ROW", dict(rows)[row_id]), (b"REASON", reason))
    with open(stem + ".prompt", "wb") as f:
        f.write(prompt_template.fill(template, [(name, value.encode()) for name, value in pairs]))
    fused.launch("row", ".", LEAF, "run-leaf.sh", stem + ".prompt", env=None, out=stem + ".out", err=stem + ".err")
    fused.call(fused.script("wait-leaf.sh"), LEAF)
