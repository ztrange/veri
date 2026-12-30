"""The correction of an issue row the trace called untrue."""
import os
import re

import fused
import prompt_template
from paths import SCRIPTS


def propose(request, line):
    """Launches the develop-row leaf on the row of the UNTRACED `line`; nothing when the request's rows come from no
    file named issue-<n>-body."""
    if not re.fullmatch(r"issue-\d+-body", os.path.basename(getattr(request.rows, "issue", ""))):
        return
    leaf = "develop-row"
    _, row_id, reason = line.split(None, 2)
    stem = ".tdd/" + leaf
    template = prompt_template.read(os.path.join(SCRIPTS, "prompts", leaf + ".md"))
    pairs = ((b"UNIT", request.unit), (b"ID", row_id), (b"ROW", dict(request.rows)[row_id]), (b"REASON", reason))
    with open(stem + ".prompt", "wb") as f:
        f.write(prompt_template.fill(template, [(name, value.encode()) for name, value in pairs]))
    fused.launch("row", ".", leaf, "run-leaf.sh", stem + ".prompt", env=None, out=stem + ".out", err=stem + ".err")
    fused.call(fused.script("wait-leaf.sh"), leaf)
