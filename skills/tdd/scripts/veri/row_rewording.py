"""The record of a passed correction of an issue row."""
import os
import sys

import comment_post
import event
import requirements
import skill_edit_rows
from github import NoAnswer

REWORDED = "row-reworded"


def record(request, number, correction, write):
    """Calls `write`, appends the `row-reworded` event, posts the comment and rewords the list and `request.rows`."""
    write()
    event.append_at(event.RunPlace(".", event.context(os.environ)), REWORDED,
                    ["unit=" + request.unit, "id=" + correction.row_id, "old=" + correction.old,
                     "new=" + correction.new])
    text = "### ✏️ Row reworded — %s\n\nOld: %s\n\nNew: %s\n\n%s\n" % (
        correction.row_id, correction.old, correction.new, correction.why)
    try:
        unrecorded = comment_post.post_and_record(comment_post.Comment(number, REWORDED, text))
    except NoAnswer:
        unrecorded = 2
    if unrecorded:
        print("skill-edit-step.sh: no-verdict: the row-reworded comment was not confirmed on GitHub or queued; "
              "old: %s new: %s" % (correction.old, correction.new), file=sys.stderr)
        return 2
    skill_edit_rows.reword(requirements.list_path(request.unit), request.unit, correction.row_id, correction.new)
    request.rows[request.rows.index((correction.row_id, correction.old))] = (correction.row_id, correction.new)
