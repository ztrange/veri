"""What a revise or exhausted prompt makes of the rejection reason."""
import re


def worded(reason, revised_phase):
    if revised_phase not in ("green", ""):
        return reason
    return re.sub(rb"^TEST_TEXT:[ \t]*", b"Frozen test text, which you may not edit, so not yours to fix: ",
                  reason, flags=re.MULTILINE)


def edit_grant(reason, revised_phase):
    if revised_phase != "refactor" or not re.search(rb"^TEST_CHANGE:.+::.", reason, re.MULTILINE):
        return b""
    return (b" You may edit the cases the `TEST_CHANGE:` lines of the rejection reason name, "
            b"and the helpers they call, only to put the lost check back.")
