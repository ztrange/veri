"""What a revise or exhausted prompt makes of the rejection reason."""
import re


def worded(reason, revised_phase):
    if revised_phase not in ("green", ""):
        return reason
    return re.sub(rb"^TEST_TEXT:[ \t]*", b"Frozen test text, which you may not edit, so not yours to fix: ",
                  reason, flags=re.MULTILINE)
