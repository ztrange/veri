"""A ⟦retire-pins⟧ step's check: its commits deleted what the run's Surround commits added, and nothing else."""
import contextlib
import re

import caller_breaks
import case_deletions
import case_history
import case_reader


def reject_wrong_deletions(step_run, reject):
    report = caller_breaks.report_of(step_run)
    kept = set(re.findall(r"^KEPT_PIN: (.+?)::(.+)$", report, re.MULTILINE))
    reason = pins_left(step_run.wt, step_run.values["step_base"], kept)
    if reason:
        reject(step_run, "verify", reason)
    if len(kept) > len(caller_breaks.read_rows(report)[0]):
        reject(step_run, "verify", "REJECT: more kept pins than CALLER_BREAK: breaks: %s\n"
               % ", ".join(case_deletions.CASE_ID % case for case in sorted(kept)))


def start_checks(step_run, reject):
    """The step's checks on its leaf's report: reject_wrong_deletions, then caller_breaks.start's answer."""
    reject_wrong_deletions(step_run, reject)
    return caller_breaks.start(step_run, reject)


def _bodies(rev, case):
    path, name = case
    return [body for held, body in case_reader.cut_cases(case_history.text_at(rev, path)) if held == name]


def _rewritten_pins(base, kept):
    """(the <kept> pins whose body changed since <base>, None), or (None, the REJECT reason of one unreadable)."""
    rewritten = set(case_deletions.not_moved(kept, kept, base))
    for case in sorted(kept):
        try:
            if _bodies(base, case) != _bodies("HEAD", case):
                rewritten.add(case)
        except case_reader.UnclosedCase as error:
            return None, "REJECT: kept pin %s cannot be read: %s\n" % (case_deletions.CASE_ID % case, error)
    return rewritten, None


def pins_left(wt, base, kept=frozenset()):
    """The REJECT reason of a ⟦retire-pins⟧ step whose commits since <base> left a Surround case or test file, or
    removed any other case; else None. The (path, case) pairs of <kept> may stay."""
    with contextlib.chdir(wt):
        added, held = case_deletions.surround_added(), case_deletions.cases_at_commit("HEAD")
        names = {name for _, name in added}
        before = case_deletions.cases_at_commit(base)
        renamed = case_deletions.same_body_renames(added - held, {path for path, _ in held - before}, before, base)
        left = sorted((added & held - kept) | {case for case in held - before if case[1] in names} | set(renamed))
        emptied = sorted(case_deletions.surround_added_test_files() - {path for path, _ in held})
        gone = case_deletions.not_moved(before - held - added, held - before, base)
        rewritten, unreadable = _rewritten_pins(base, kept)
        if unreadable:
            return unreadable
    unknown = sorted(kept - (added & held))
    if unknown:
        return ("REJECT: KEPT_PIN: lines name no pin at HEAD: %s\n"
                % ", ".join(case_deletions.CASE_ID % case for case in unknown))
    if left or emptied:
        return ("REJECT: cases or test files the run's Surround commits added are still at HEAD: %s\n"
                % ", ".join([case_deletions.CASE_ID % case for case in left] + emptied))
    if rewritten:
        return ("REJECT: kept pins have another body than before this step: %s\n"
                % ", ".join(case_deletions.CASE_ID % case for case in sorted(rewritten)))
    if gone:
        return ("REJECT: cases the run's Surround commits did not add are gone: %s\n"
                % ", ".join(case_deletions.CASE_ID % case for case in gone))
    return None
