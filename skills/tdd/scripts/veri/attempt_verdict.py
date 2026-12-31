"""The verdict on one author attempt of a skill-edit step."""
import collections

import skill_edit_rows
import skill_edit_scope

Attempt = collections.namedtuple("Attempt", "before given put_back regrade")


def judged(job, attempt):
    graded, said = job.guard()
    if not graded:
        graded, said = skill_edit_scope.scope_verdict(job, skill_edit_rows.unit_file(job.unit), attempt.before)
    if graded:
        return None, (graded, said)
    return attempt.regrade()
