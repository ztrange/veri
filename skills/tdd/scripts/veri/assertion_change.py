"""diff_step's check of an owed-refactor step: whether its commits changed an assertion or a case."""
from collections import Counter

import fused
import run_dir
from case_identity import assertion_statements
from case_reader import cut_cases, is_test_path
from ledger import added_file

DEVELOP = "develop"
SINCE_RANGE = "%s..HEAD"


def diff_names(wt, base, *flags):
    """What `git diff --name-only <flags> <base>..HEAD` prints in <wt>."""
    return fused.checked(DEVELOP, "git", "diff", "--name-only", *flags, SINCE_RANGE % base, cwd=wt)


def committed_since(n, wt, base):
    """The paths a commit since <base> changed, the run's own records aside."""
    ledger = run_dir.ledger("", n)
    records = {ledger, added_file(ledger), run_dir.refactor_owed("", n)}
    changed = diff_names(wt, base).splitlines()
    return [path for path in changed if path not in records]


def changed_assertions(wt, base):
    """True when the test files the commits since <base> touch, taken together, differ in a case's name with its
    assertion statements, or in the assertion statements of the whole files."""
    touched = diff_names(wt, base, "--no-renames").splitlines()
    suites = [path for path in touched if is_test_path(path)]
    return asserted(wt, base, suites) != asserted(wt, "HEAD", suites)


def asserted(wt, rev, suites):
    """(each case with its assertion statements, every assertion statement) of <suites> at <rev>;
    a file <rev> does not hold adds nothing."""
    cases, statements = Counter(), Counter()
    for path in suites:
        text = fused.call("git", "show", "%s:%s" % (rev, path), cwd=wt)[1]
        statements.update(assertion_statements(text))
        for name, body in cut_cases(text):
            cases[name, tuple(assertion_statements(body))] += 1
    return cases, statements
