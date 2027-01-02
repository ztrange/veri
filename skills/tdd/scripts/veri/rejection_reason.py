"""What a revise or exhausted prompt makes of the rejection reason."""
import re


def worded(reason, revised_phase):
    return re.sub(rb"^TEST_TEXT:[ \t]*", b"Frozen test text, which you may not edit, so not yours to fix: ",
                  reason, flags=re.MULTILINE)
