"""diff_step's checks of what a step's commits changed: assertions and test cases."""
from collections import Counter

import fused
import run_dir
from affected_suites import unquoted
from case_identity import assertion_statements
from case_reader import cut_cases, is_test_path
from ledger import added_file


def diff_names(wt, base, *flags):
    """The paths `git diff --name-only <flags> <base>..HEAD` names in <wt>, one per line, a quoted one unquoted."""
    stage, since_range = "develop", "%s..HEAD" % base
    printed = fused.checked(stage, "git", "diff", "--name-only", *flags, since_range, cwd=wt)
    return "".join(unquoted(line) + "\n" for line in printed.splitlines())


def committed_since(n, wt, base):
    """The paths a commit since <base> changed, the run's own records aside."""
    ledger = run_dir.ledger("", n)
    records = {ledger, added_file(ledger), run_dir.refactor_owed("", n)}
    changed = diff_names(wt, base).splitlines()
    return [path for path in changed if path not in records]


def changed_assertions(wt, base):
    """True when the test files the commits since <base> touch, taken together, differ in a case's name with its
    assertion statements, or in the assertion statements of the whole files."""
    return differs(wt, base, asserted, "--no-renames")


def changed_cases(wt, base):
    """True when the test files the commits since <base> touch, taken together, differ in a case's name or body."""
    return differs(wt, base, cases_by_body)


def differs(wt, base, read, *flags):
    """True when <read> of the test files the commits since <base> touch gives another result at <base> than at HEAD."""
    suites = [path for path in diff_names(wt, base, *flags).splitlines() if is_test_path(path)]
    return read(wt, base, suites) != read(wt, "HEAD", suites)


def text_at(wt, rev, path):
    """The text of <path> at <rev>; "" when <rev> does not hold it."""
    with fused.quiet():
        return fused.call("git", "show", "%s:%s" % (rev, path), cwd=wt)[1]


def cases_by_body(wt, rev, suites):
    return {case for path in suites for case in cut_cases(text_at(wt, rev, path))}


def asserted(wt, rev, suites):
    """(each case with its assertion statements, every assertion statement) of <suites> at <rev>;
    a file <rev> does not hold adds nothing."""
    cases, statements = Counter(), Counter()
    for path in suites:
        text = text_at(wt, rev, path)
        statements.update(assertion_statements(text))
        for name, body in cut_cases(text):
            cases[name, tuple(assertion_statements(body))] += 1
    return cases, statements
