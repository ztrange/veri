"""The record of a passed correction of an issue row."""
import os

import event


def record(request, number, correction, write):
    """Appends the correction's `row-reworded` event."""
    event.append_at(event.RunPlace(".", event.context(os.environ)), "row-reworded",
                    ["unit=" + request.unit, "id=" + correction.row_id, "old=" + correction.old,
                     "new=" + correction.new])
