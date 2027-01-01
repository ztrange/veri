"""The figure names codebase_health, go_fast_run and go_measurement share, and how each leaves a figure out."""
import contextlib
import sys

NAME = "codebase-health.sh"
TOTAL_TESTS = "total_tests"
FUNCTIONS_TESTED = "functions_tested"
BUILD_BYTES = "build_bytes"
FUNCTIONS = "functions"
DEPENDENCIES = "dependencies"
DEPENDENCIES_DIRECT = "dependencies_direct"
UNIT_TESTS = "unit_tests"
UNIT_SECONDS = "unit_seconds"
RUN_KEYS = (UNIT_TESTS, UNIT_SECONDS, FUNCTIONS_TESTED)


def left_out(key, reason):
    print(f"{NAME}: {key} left out: {reason}", file=sys.stderr)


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
