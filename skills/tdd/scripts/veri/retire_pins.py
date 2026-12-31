"""A ⟦retire-pins⟧ step's check: its commits deleted what the run's Surround commits added, and nothing else."""
import contextlib

import caller_breaks
import case_deletions


def reject_wrong_deletions(step_run, reject):
    reason = pins_left(step_run.wt, step_run.values["step_base"])
    if reason:
        reject(step_run, "verify", reason)


def start_checks(step_run, reject):
    """The step's checks on its leaf's report: reject_wrong_deletions, then caller_breaks.start's answer."""
    reject_wrong_deletions(step_run, reject)
    return caller_breaks.start(step_run, reject)


def pins_left(wt, base):
    """The REJECT reason of a ⟦retire-pins⟧ step whose commits since <base> left a Surround case or test file, or
    removed any other case; else None."""
    with contextlib.chdir(wt):
        added, held = case_deletions.surround_added(), case_deletions.cases_at_commit("HEAD")
        names = {name for _, name in added}
        before = case_deletions.cases_at_commit(base)
        renamed = case_deletions.same_body_renames(added - held, {path for path, _ in held - before}, before, base)
        left = sorted((added & held) | {case for case in held - before if case[1] in names} | set(renamed))
        emptied = sorted(case_deletions.surround_added_test_files() - {path for path, _ in held})
        gone = case_deletions.not_moved(before - held - added, held - before, base)
    if left or emptied:
        return ("REJECT: cases or test files the run's Surround commits added are still at HEAD: %s\n"
                % ", ".join([case_deletions.CASE_ID % case for case in left] + emptied))
    if gone:
        return ("REJECT: cases the run's Surround commits did not add are gone: %s\n"
                % ", ".join(case_deletions.CASE_ID % case for case in gone))
    return None
