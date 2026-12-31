"""The verdict on one author attempt of a skill-edit step."""
import collections

import requirements
import skill_edit_files
import skill_edit_rows
import skill_edit_scope

Attempt = collections.namedtuple("Attempt", "before given put_back regrade")


def judged(job, attempt):
    graded, said = job.guard()
    if graded == 1:
        attempt.put_back(said)
    if not graded:
        graded, said = skill_edit_scope.scope_verdict(job, skill_edit_rows.unit_file(job.unit), attempt.before)
    if graded:
        return None, (graded, said)
    held = [skill_edit_rows.unit_file(job.unit), requirements.list_path(job.unit)]
    unchanged = skill_edit_files.read_existing(held) == attempt.given
    stop, regraded = attempt.regrade()
    if job.change is not None and unchanged and not stop and not regraded[0]:
        return None, (1, "FAIL: the author left the prose and the rows unchanged\n")
    return stop, regraded
