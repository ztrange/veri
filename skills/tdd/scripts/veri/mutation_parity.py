"""mutation-parity.sh's pairs check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import os
import re
import shutil
import subprocess
import sys

import detect_test_command
import tunables

USAGE = "usage: mutation-parity.sh <pairs-table>"
COUNT_LINE = re.compile(r"^(\d+) passed, (\d+) failed$")
PROVEN = "proven"
OWED = "owed"
UNPROVEN = "unproven"
COVERED = "covered"


def venv_python():
    py = os.path.join(tunables.venv_dir(), "bin", "python3")
    if os.access(py, os.X_OK):
        return py
    return shutil.which("python3") or ""


class SuiteDied(RuntimeError):
    pass


def no_bytecode_env():
    kept = {k: v for k, v in tunables.environment().items()
            if k == "VERI_VENV" or not k.startswith(("VERI_", "CLAUDE_"))}
    return {**kept, "PYTHONDONTWRITEBYTECODE": "1"}


def failed_cases(suite):
    run = subprocess.run([os.path.join(".", suite)], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL,
                         env=no_bytecode_env())
    lines = run.stdout.splitlines()
    failed = {line[len("FAIL - "):] for line in lines if line.startswith("FAIL - ")}
    count = COUNT_LINE.match(lines[-1]) if lines else None
    if not count:
        raise SuiteDied(f"{suite} never reached its count line")
    return failed, int(count.group(1)), int(count.group(1)) + int(count.group(2))


def pytest(*args, answers=(0, 1)):
    run = subprocess.run([venv_python(), "-m", "pytest", "-q", "-p", "no:cacheprovider", *args], capture_output=True,
                         text=True, stdin=subprocess.DEVNULL,
                         env=no_bytecode_env())
    if run.returncode not in answers:
        raise RuntimeError(f"pytest could not run {' '.join(args)}: exit {run.returncode}")
    return run


def failed_nodes(suite, target):
    run = pytest("-rA", target, answers=(0, 1, 4))
    if run.returncode == 4:
        pytest("--collect-only", suite)
    lines = run.stdout.splitlines()
    failed = {line.split()[1] for line in lines if line.startswith(("FAILED ", "ERROR "))}
    passed = sum(1 for line in lines if line.startswith("PASSED "))
    return failed, passed, passed + len(failed)


def node_fails(node):
    return pytest(node).returncode != 0


def named(name, failed):
    return any(line == name or line.startswith(name + " (") for line in failed)


def suite_results(suite, old, fate):
    if not suite.endswith(".py"):
        return failed_cases(suite)
    return failed_nodes(suite, old if fate == COVERED else suite)


def replacement_fails(fate, kept, failed):
    return node_fails(kept) if fate in ("replaced", COVERED) else named(kept, failed)


def unmutated_failures(suite, old, fate, kept):
    try:
        failed = suite_results(suite, old, fate)[0]
    except SuiteDied:
        return [f"suite {suite} did not run to completion"]
    bad = []
    if named(old, failed):
        bad.append(f"old case {old}")
    if replacement_fails(fate, kept, failed):
        bad.append(f"replacement {kept}")
    return bad


@contextlib.contextmanager
def applied(patch):
    subprocess.run(["git", "apply", patch], check=True)
    try:
        yield
    finally:
        subprocess.run(["git", "apply", "-R", patch], check=True)


def runner_passes(command, suite):
    return subprocess.run(["sh", "-c", command, "sh", suite], stdin=subprocess.DEVNULL,
                          env=no_bytecode_env()).returncode == 0


def file_level(suite, patch):
    one = detect_test_command.resolved("one test file", None, os.getcwd())
    if one is None or not suite.endswith(".py"):
        return OWED
    command = os.fsdecode(one)
    if not runner_passes(command, suite):
        print(f"already failing unmutated: {suite}", file=sys.stderr)
        return UNPROVEN
    with applied(patch):
        passes = runner_passes(command, suite)
    return OWED if passes else PROVEN


def check(row):
    suite, old, fate, kept, patch = row
    bad = unmutated_failures(suite, old, fate, kept)
    if bad:
        print(f"already failing unmutated: {', '.join(bad)}", file=sys.stderr)
        return UNPROVEN
    died = None
    with applied(patch):
        try:
            failed, passed, total = suite_results(suite, old, fate)
        except SuiteDied as error:
            died = error
        else:
            caught = replacement_fails(fate, kept, failed)
    if died:
        if failed_cases(suite)[2] != 1:
            raise died
        return OWED
    if named(old, failed) and (passed > 0 or total == 1 or fate == COVERED):
        if caught:
            return PROVEN
        print(f"UNPINNED: {old}: no kept case fails when its mutation is applied", file=sys.stderr)
        return UNPROVEN
    return UNPROVEN if fate == COVERED else file_level(suite, patch)


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as table:
        rows = [line.rstrip("\n").split("\t") for line in table if line.strip()]
    results = []
    for row in rows:
        result = check(row)
        results.append(result)
        print("\t".join([row[1], row[3], row[4], result]))
    return 0 if all(result == PROVEN for result in results) else 1


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
