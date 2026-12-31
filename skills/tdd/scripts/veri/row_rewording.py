"""The record of a passed correction of an issue row."""
import os
import sys

import comment_post
import event
from github import NoAnswer


def record(request, number, correction, write):
    """Calls `write`, then appends the correction's `row-reworded` event and posts its comment."""
    write()
    event.append_at(event.RunPlace(".", event.context(os.environ)), "row-reworded",
                    ["unit=" + request.unit, "id=" + correction.row_id, "old=" + correction.old,
                     "new=" + correction.new])
    text = "### ✏️ Row reworded — %s\n\nOld: %s\n\nNew: %s\n\n%s\n" % (
        correction.row_id, correction.old, correction.new, correction.why)
    try:
        unrecorded = comment_post.post_and_record(comment_post.Comment(number, "row-reworded", text))
    except NoAnswer:
        unrecorded = 2
    if unrecorded:
        print("skill-edit-step.sh: no-verdict: the row-reworded comment was not confirmed on GitHub or queued; "
              "old: %s new: %s" % (correction.old, correction.new), file=sys.stderr)
        return 2
