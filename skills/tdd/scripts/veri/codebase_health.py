"""codebase-health.sh's measurement of a repository, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import fnmatch
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time

import detect_test_command
import entry
import git
import go_fast_run
import go_measurement
import health_figures
import python_coverage

clock = time.monotonic
USAGE = f"usage: {health_figures.NAME}"
PYTHON_SUFFIX = ".py"


def is_test_file(name):
    test_names = (f"test_*{PYTHON_SUFFIX}", f"*_test{go_measurement.GO_SUFFIX}", f"conftest{PYTHON_SUFFIX}")
    *folders, base = name.split("/")
    return (any(fnmatch.fnmatchcase(base, pattern) for pattern in test_names)
            or "tests" in folders or "testdata" in folders)


def line_count(name):
    with open(name, "rb") as source:
        return sum(1 for _ in source)


def python_functions(name):
    with open(name, "rb") as source:
        tree = ast.parse(source.read())
    return [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


def writing_no_files():
    return {"PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_ADDOPTS": f"{os.environ.get('PYTEST_ADDOPTS', '')} -p no:cacheprovider"}


def python_total_tests(reasons):
    collection = None
    with health_figures.reading("pytest collection", reasons, health_figures.TOTAL_TESTS):
        collect = ["python3", "-m", "pytest", "--collect-only", "--verbosity=-1", "--disable-warnings"]
        collection = subprocess.run(collect, capture_output=True, env={**os.environ, **writing_no_files()})
    if collection is None:
        return {}
    if collection.returncode in (0, 5):
        return {health_figures.TOTAL_TESTS: sum(b"::" in line for line in collection.stdout.splitlines())}
    health_figures.left_out(health_figures.TOTAL_TESTS, f"pytest collection exited {collection.returncode}")
    return {}


def timed_run(command, added_env):
    started = clock()
    run = subprocess.run(command, shell=True, capture_output=True, env={**os.environ, **added_env})
    return run, int(clock() - started)


def with_fast_command(reasons, measure, *measured):
    with health_figures.reading("the fast run", reasons, *health_figures.RUN_KEYS):
        command = detect_test_command.resolved("fast", "", ".")
        if command is not None:
            return measure(command, reasons, *measured)
    return {}


def coverage_data(scratch, needs_calls, reasons):
    arcs, calls, unread = {}, {}, None
    with health_figures.reading("the coverage data", reasons, health_figures.FUNCTIONS_TESTED):
        arcs, unread = python_coverage.measured_arcs(scratch)
        if needs_calls and not unread:
            try:
                calls = python_coverage.recorded_calls(scratch)
            except FileNotFoundError:
                unread = "coverage did not start in the fast run"
    return arcs, calls, unread


def fast_run_figures(command, reasons, functions):
    PYTEST_RAN = re.compile(rb"(\d+) (?:passed|skipped|xfailed|xpassed)\b")
    PYTEST_SUMMARY = re.compile(rb"(.*) in [\d.]+s")
    needs_calls = any(
        python_coverage.shown_entered_only_by_its_call(function) for found in functions.values() for function in found)
    with tempfile.TemporaryDirectory() as scratch:
        config = os.path.join(scratch, "coveragerc")
        with open(config, "w") as rc:
            rc.write(python_coverage.COVERAGE_CONFIG.format(os.path.join(scratch, "data"))
                     + python_coverage.CALL_CONFIG * needs_calls)
        import_path = (python_coverage.install_call_recorder(scratch, os.environ.get("PYTHONPATH"))
                       if needs_calls else {})
        run, seconds = timed_run(command, {**writing_no_files(), **import_path, "COVERAGE_PROCESS_START": config})
        if run.returncode:
            return health_figures.failed_run(run.returncode, reasons)
        arcs, calls, unread = coverage_data(scratch, needs_calls, reasons)
    ran = sum(int(count) for summary in PYTEST_SUMMARY.findall(run.stdout) for count in PYTEST_RAN.findall(summary))
    figures = {health_figures.UNIT_SECONDS: seconds, **({health_figures.UNIT_TESTS: ran} if ran else {})}
    if unread:
        reasons[health_figures.FUNCTIONS_TESTED] = unread
        return figures
    figures[health_figures.FUNCTIONS_TESTED] = sum(
        python_coverage.entered(function, arcs.get(os.path.abspath(name), ()), calls.get(os.path.realpath(name), ()))
        for name, found in functions.items() for function in found)
    return figures


def package_count(key, reasons, names):
    PINNED_PACKAGE = re.compile(r"^(\w[\w.-]*)[^<>=!~;#\n]*==", re.MULTILINE)
    NAMED_PACKAGE = re.compile(r"^([\w+]+://\S+|\w[\w.-]*)", re.MULTILINE)
    files, package = {health_figures.DEPENDENCIES: ("requirements*.txt", PINNED_PACKAGE),
                      health_figures.DEPENDENCIES_DIRECT: ("requirements*.in", NAMED_PACKAGE)}[key]
    matched = [name for name in names if fnmatch.fnmatchcase(os.path.basename(name), files)]
    if not matched:
        health_figures.left_out(key, f"no tracked {files} file")
        return {}
    packages = set()
    for name in matched:
        with health_figures.reading(name, reasons, key):
            with open(name, encoding="utf-8") as requirements:
                packages.update(found if "://" in found else re.sub(r"[-_.]+", "-", found).lower()
                                for found in package.findall(requirements.read()))
    return {key: len(packages)}


def tracked_size(name):
    status = os.lstat(name)
    if stat.S_ISDIR(status.st_mode):
        raise IsADirectoryError(f"{name} is a directory")
    return status.st_size


def shipped_folder():
    if not os.path.isfile(detect_test_command.CLAUDE_MD):
        return None
    declared = detect_test_command.declared_in(detect_test_command.CLAUDE_MD, b"veri: shipped folder:")
    if declared is None:
        return None
    return os.fsdecode(declared).removeprefix("./").rstrip("/") + "/"


def build_bytes(names, reasons):
    with health_figures.reading("a file the shipped folder is read from", reasons, health_figures.BUILD_BYTES):
        folder = shipped_folder()
        if folder is None:
            health_figures.left_out(health_figures.BUILD_BYTES, "CLAUDE.md names no shipped folder")
            return {}
        shipped = [name for name in names if name.startswith(folder)]
        if not shipped:
            health_figures.left_out(health_figures.BUILD_BYTES, f"the shipped folder {folder} holds no tracked file")
            return {}
        return {health_figures.BUILD_BYTES: sum(map(tracked_size, shipped))}
    return {}


def function_count(name, functions, go_code_files):
    try:
        if name.endswith(go_measurement.GO_SUFFIX):
            go_code_files.append(name)
            return go_measurement.go_function_count(name)
        functions[name] = python_functions(name)
        return len(functions[name])
    except SyntaxError:
        return None


def count_file(name, kind, line_limit, figures):
    GO_BUILD_LINE = re.compile(rb"^//go:build ", re.MULTILINE)
    figures[kind + "_files"] += 1
    count = line_count(name)
    figures[kind + "_lines"] += count
    figures[kind + "_files_over"] += count > line_limit
    if not name.endswith(f"_test{go_measurement.GO_SUFFIX}"):
        return 0
    with open(name, "rb") as source:
        text = source.read()
    tests = go_measurement.go_test_count(text)
    figures[health_figures.TOTAL_TESTS] = figures.get(health_figures.TOTAL_TESTS, 0) + tests
    uncommented = go_measurement.GO_UNDECLARING.sub(
        lambda found: b"" if found[0].startswith(b"/*") else found[0], text)
    return 0 if GO_BUILD_LINE.search((b"\n" + uncommented).partition(b"\npackage ")[0]) else tests


def tally_files(names, language, reasons):
    source_suffixes = (PYTHON_SUFFIX, go_measurement.GO_SUFFIX, ".sh", ".js", ".css")
    code_kind = "code"
    line_limits = {code_kind: 400, "test": 1000}
    figures = {"code_files": 0, "code_lines": 0, "test_files": 0, "test_lines": 0,
               "code_files_over": 0, "test_files_over": 0, health_figures.FUNCTIONS: 0}
    functions = {}
    go_unit_tests = 0
    go_code_files = []
    for name in names:
        if not name.endswith(source_suffixes) or os.path.islink(name):
            continue
        kind = "test" if is_test_file(name) else code_kind
        lost = (f"{kind}_lines", f"{kind}_files_over")
        tests_lost = ((health_figures.TOTAL_TESTS, health_figures.UNIT_TESTS)
                      if language == go_measurement.GO_SUFFIX and name.endswith(f"_test{go_measurement.GO_SUFFIX}")
                      else ())
        with health_figures.reading(name, reasons, *lost, *tests_lost):
            try:
                go_unit_tests += count_file(name, kind, line_limits[kind], figures)
            except UnicodeDecodeError as error:
                reasons.update(dict.fromkeys(tests_lost, f"{name}: {error}"))
        if kind != code_kind or not name.endswith(language):
            continue
        with health_figures.reading(name, reasons, health_figures.FUNCTIONS):
            found = function_count(name, functions, go_code_files)
            if found is None:
                reasons[health_figures.FUNCTIONS] = f"{name} does not parse"
            else:
                figures[health_figures.FUNCTIONS] += found
    return figures, functions, go_unit_tests, go_code_files


def repository_figures(names):
    language = go_measurement.GO_SUFFIX if go_measurement.GO_MOD in names else PYTHON_SUFFIX
    reasons = {}
    figures, functions, go_unit_tests, go_code_files = tally_files(names, language, reasons)
    if language == PYTHON_SUFFIX:
        figures.update(with_fast_command(reasons, fast_run_figures, functions))
        figures.pop(health_figures.TOTAL_TESTS, None)
        figures.update(python_total_tests(reasons))
        figures.update(package_count(health_figures.DEPENDENCIES, reasons, names))
        figures.update(package_count(health_figures.DEPENDENCIES_DIRECT, reasons, names))
        figures.update(build_bytes(names, reasons))
    else:
        figures.update(with_fast_command(reasons, go_fast_run.go_fast_run_figures, timed_run,
                                         go_unit_tests, go_code_files))
        figures.setdefault(health_figures.TOTAL_TESTS, 0)
        figures.update(go_measurement.go_dependencies(reasons))
        figures.update(go_measurement.go_build_bytes(reasons))
    if health_figures.FUNCTIONS in reasons:
        reasons[health_figures.FUNCTIONS_TESTED] = reasons[health_figures.FUNCTIONS]
    figures = {key: value for key, value in figures.items() if key not in reasons}
    for key in health_figures.RUN_KEYS:
        if key not in figures:
            reasons.setdefault(key, "no fast test command gave it")
    for key, reason in reasons.items():
        health_figures.left_out(key, reason)
    return figures


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    names = git.tracked_files()
    if go_measurement.GO_MOD not in names and not any(name.endswith(PYTHON_SUFFIX) for name in names):
        print(f"{health_figures.NAME}: no tracked {PYTHON_SUFFIX} file or root {go_measurement.GO_MOD}, "
              "nothing to measure", file=sys.stderr)
        return 3
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    print(json.dumps({"commit": git.out("rev-parse", "HEAD"), "cores": cores,
                      **repository_figures(names)}))


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
