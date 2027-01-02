"""The figure names codebase-health.sh's measurements share, and how a figure that could not be had is recorded."""
import contextlib

GO_MOD = "go.mod"
FUNCTIONS_TESTED = "functions_tested"
UNIT_TESTS = "unit_tests"
UNIT_SECONDS = "unit_seconds"
RUN_KEYS = (UNIT_TESTS, UNIT_SECONDS, FUNCTIONS_TESTED)


@contextlib.contextmanager
def reading(source, reasons, *keys):
    MISSING = "is missing from the working tree"
    try:
        yield
    except (OSError, ValueError) as error:
        if isinstance(error, (FileNotFoundError, NotADirectoryError)):
            reason = f"{error.filename or source} {MISSING}"
        else:
            reason = f"{source}: {error}"
        reasons.update(dict.fromkeys(keys, reason))


def failed_run(returncode, reasons):
    reasons.update(dict.fromkeys(RUN_KEYS, f"the fast command exited {returncode}"))
    return {}
