"""mutation-parity.sh's pairs check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import os
import re
import shutil
import subprocess
import sys
from typing import NamedTuple

import detect_test_command
import tunables

USAGE = "usage: mutation-parity.sh <pairs-table>"
COUNT_LINE = re.compile(r"^(\d+) passed, (\d+) failed$")
PROVEN = "proven"
OWED = "owed"
UNPROVEN = "unproven"
COVERED = "covered"
UNBUILT = ""


class Pair(NamedTuple):
    suite: str
    old: str
    fate: str
    kept: str
    patch: str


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
    run = captured([os.path.join(".", suite)])
    lines = run.stdout.splitlines()
    failed = {line[len("FAIL - "):] for line in lines if line.startswith("FAIL - ")}
    count = COUNT_LINE.match(lines[-1]) if lines else None
    if not count:
        raise SuiteDied(f"{suite} never reached its count line")
    return failed, int(count.group(1)), int(count.group(1)) + int(count.group(2))


def captured(command):
    return subprocess.run(command, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          env=no_bytecode_env())


def pytest(*args, answers=(0, 1)):
    run = captured([venv_python(), "-m", "pytest", "-q", "-p", "no:cacheprovider", *args])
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
    path, _, case = node.partition("::")
    if path.endswith("_test.go"):
        run = subprocess.run(["go", "test", "-run", f"^{case}$", "."], cwd=os.path.dirname(path) or ".",
                             capture_output=True, text=True)
        if "[build failed]" in run.stdout or "[setup failed]" in run.stdout:
            return UNBUILT
        return run.returncode != 0
    return pytest(node).returncode != 0


def named(name, failed):
    return any(line == name or line.startswith(name + " (") for line in failed)


def suite_results(pair):
    if pair.fate == COVERED and pair.suite.endswith("_test.go"):
        outcome = node_fails(pair.old)
        failed = {pair.old} if outcome else set()
        if outcome == UNBUILT:
            failed.add(UNBUILT)
        return failed, 0, 0
    if not pair.suite.endswith(".py"):
        return failed_cases(pair.suite)
    return failed_nodes(pair.suite, pair.old if pair.fate == COVERED else pair.suite)


def replacement_fails(pair, failed):
    return node_fails(pair.kept) if pair.fate in ("replaced", COVERED) else named(pair.kept, failed)


def unmutated_failures(pair):
    try:
        failed = suite_results(pair)[0]
    except SuiteDied:
        return [f"suite {pair.suite} did not run to completion"]
    bad = []
    if named(pair.old, failed) and not pair.suite.endswith("_test.go"):
        bad.append(f"old case {pair.old}")
    if replacement_fails(pair, failed) and not pair.suite.endswith("_test.go"):
        bad.append(f"replacement {pair.kept}")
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


def check(pair):
    bad = unmutated_failures(pair)
    if bad:
        print(f"already failing unmutated: {', '.join(bad)}", file=sys.stderr)
        return UNPROVEN
    died = None
    with applied(pair.patch):
        try:
            failed, passed, total = suite_results(pair)
        except SuiteDied as error:
            died = error
        else:
            caught = replacement_fails(pair, failed)
    if died:
        if failed_cases(pair.suite)[2] != 1:
            raise died
        return OWED
    unbuilt = pair.old if UNBUILT in failed else pair.kept if caught == UNBUILT else None
    if unbuilt:
        print(f"the package does not build under the patch: {unbuilt}", file=sys.stderr)
        return UNPROVEN
    if named(pair.old, failed) and (passed > 0 or total == 1 or pair.fate == COVERED):
        if caught:
            return PROVEN
        print(f"UNPINNED: {pair.old}: no kept case fails when its mutation is applied", file=sys.stderr)
        return UNPROVEN
    return UNPROVEN if pair.fate == COVERED else file_level(pair.suite, pair.patch)


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as table:
        rows = [line.rstrip("\n").split("\t") for line in table if line.strip()]
    results = []
    for row in rows:
        pair = Pair(*row)
        result = check(pair)
        results.append(result)
        print("\t".join([pair.old, pair.kept, pair.patch, result]))
    return 0 if all(result == PROVEN for result in results) else 1


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
