"""codebase-health.sh's measurement of a repository, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import collections
import contextlib
import fnmatch
import glob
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
import python_coverage

clock = time.monotonic
NAME = "codebase-health.sh"
USAGE = f"usage: {NAME}"
GO_MOD = "go.mod"
PYTHON_SUFFIX = ".py"
GO_SUFFIX = ".go"
TOTAL_TESTS = "total_tests"
FUNCTIONS_TESTED = "functions_tested"
BUILD_BYTES = "build_bytes"
FUNCTIONS = "functions"
DEPENDENCIES = "dependencies"
DEPENDENCIES_DIRECT = "dependencies_direct"
UNIT_TESTS = "unit_tests"
UNIT_SECONDS = "unit_seconds"
RUN_KEYS = (UNIT_TESTS, UNIT_SECONDS, FUNCTIONS_TESTED)
GO_UNDECLARING = re.compile(rb"""/\*.*?\*/|//[^\n]*|`[^`]*`|(["'])(?:\\.|[^\\])*?\1""", re.DOTALL)
SOURCE_SUFFIXES = (PYTHON_SUFFIX, GO_SUFFIX, ".sh", ".js", ".css")


def is_test_file(name):
    test_names = (f"test_*{PYTHON_SUFFIX}", f"*_test{GO_SUFFIX}", f"conftest{PYTHON_SUFFIX}")
    *folders, base = name.split("/")
    return (any(fnmatch.fnmatchcase(base, pattern) for pattern in test_names)
            or "tests" in folders or "testdata" in folders)


def line_count(name):
    with open(name, "rb") as source:
        return sum(1 for _ in source)


def go_code(text):
    return GO_UNDECLARING.sub(b"", text)


def go_test_count(text):
    GO_TEST = re.compile(r"^func Test(?!Main\()(.)", re.MULTILINE)
    return sum(not first.islower() for first in GO_TEST.findall(go_code(text).decode()))


def go_function_count(name):
    GO_DECLARATION = re.compile(rb"^func ", re.MULTILINE)
    with open(name, "rb") as source:
        return len(GO_DECLARATION.findall(go_code(source.read())))


def python_functions(name):
    with open(name, "rb") as source:
        tree = ast.parse(source.read())
    return [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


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


def writing_no_files():
    return {"PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_ADDOPTS": f"{os.environ.get('PYTEST_ADDOPTS', '')} -p no:cacheprovider"}


def python_total_tests(reasons):
    collection = None
    with reading("pytest collection", reasons, TOTAL_TESTS):
        collect = ["python3", "-m", "pytest", "--collect-only", "--verbosity=-1", "--disable-warnings"]
        collection = subprocess.run(collect, capture_output=True, env={**os.environ, **writing_no_files()})
    if collection is None:
        return {}
    if collection.returncode in (0, 5):
        return {TOTAL_TESTS: sum(b"::" in line for line in collection.stdout.splitlines())}
    left_out(TOTAL_TESTS, f"pytest collection exited {collection.returncode}")
    return {}


def failed_run(returncode, reasons):
    reasons.update(dict.fromkeys(RUN_KEYS, f"the fast command exited {returncode}"))
    return {}


def timed_run(command, added_env):
    started = clock()
    run = subprocess.run(command, shell=True, capture_output=True, env={**os.environ, **added_env})
    return run, int(clock() - started)


def with_fast_command(reasons, measure, *measured):
    with reading("the fast run", reasons, *RUN_KEYS):
        command = detect_test_command.resolved("fast", "", ".")
        if command is not None:
            return measure(command, reasons, *measured)
    return {}


def recorded_calls(scratch, recorders):
    line_1_calls, entries, unread = {}, {}, None
    try:
        if python_coverage.LINE_1_PLUGIN in recorders:
            line_1_calls = python_coverage.recorded_line_1_calls(scratch)
        if python_coverage.DEFAULTS_PLUGIN in recorders:
            entries = python_coverage.recorded_entries(scratch)
            unread = python_coverage.unmonitored_reason(scratch)
    except FileNotFoundError:
        unread = "coverage did not start in the fast run"
    return line_1_calls, entries, unread


def coverage_data(scratch, recorders, reasons):
    arcs, line_1_calls, entries, unread = {}, {}, {}, None
    with reading("the coverage data", reasons, FUNCTIONS_TESTED):
        arcs, unread = python_coverage.measured_arcs(scratch)
        if unread:
            return arcs, line_1_calls, entries, unread
        line_1_calls, entries, unread = recorded_calls(scratch, recorders)
    return arcs, line_1_calls, entries, unread


def needed_recorders(functions):
    needs = {
        python_coverage.LINE_1_PLUGIN: (python_coverage.is_one_line_function_on_line_1,
                                        python_coverage.LINE_1_RECORDER),
        python_coverage.DEFAULTS_PLUGIN: (python_coverage.has_default_code_on_its_body_line,
                                          python_coverage.DEFAULTS_RECORDER),
    }
    every_function = [function for found in functions.values() for function in found]
    return {name: source for name, (needed_by, source) in needs.items() if any(map(needed_by, every_function))}


def fast_run_figures(command, reasons, functions):
    PYTEST_RAN = re.compile(rb"(\d+) (?:passed|skipped|xfailed|xpassed)\b")
    PYTEST_SUMMARY = re.compile(rb"(.*) in [\d.]+s")
    recorders = needed_recorders(functions)
    with tempfile.TemporaryDirectory() as scratch:
        config = os.path.join(scratch, "coveragerc")
        with open(config, "w") as rc:
            rc.write(python_coverage.COVERAGE_CONFIG.format(os.path.join(scratch, "data"))
                     + (f"plugins = {', '.join(recorders)}\n" if recorders else ""))
        import_path = (python_coverage.install_recorders(scratch, os.environ.get("PYTHONPATH"), recorders)
                       if recorders else {})
        run, seconds = timed_run(command, {**writing_no_files(), **import_path, "COVERAGE_PROCESS_START": config})
        if run.returncode:
            return failed_run(run.returncode, reasons)
        arcs, line_1_calls, entries, unread = coverage_data(scratch, recorders, reasons)
    ran = sum(int(count) for summary in PYTEST_SUMMARY.findall(run.stdout) for count in PYTEST_RAN.findall(summary))
    figures = {UNIT_SECONDS: seconds, **({UNIT_TESTS: ran} if ran else {})}
    if unread:
        reasons[FUNCTIONS_TESTED] = unread
        return figures
    figures[FUNCTIONS_TESTED] = sum(python_coverage.entered(function, arcs.get(os.path.abspath(name), ()),
                                                            line_1_calls.get(os.path.realpath(name), ()),
                                                            entries.get(os.path.realpath(name), ()))
                                    for name, found in functions.items() for function in found)
    return figures


def package_count(key, reasons, names):
    PINNED_PACKAGE = re.compile(r"^(\w[\w.-]*)[^<>=!~;#\n]*==", re.MULTILINE)
    NAMED_PACKAGE = re.compile(r"^([\w+]+://\S+|\w[\w.-]*)", re.MULTILINE)
    files, package = {DEPENDENCIES: ("requirements*.txt", PINNED_PACKAGE),
                      DEPENDENCIES_DIRECT: ("requirements*.in", NAMED_PACKAGE)}[key]
    matched = [name for name in names if fnmatch.fnmatchcase(os.path.basename(name), files)]
    if not matched:
        left_out(key, f"no tracked {files} file")
        return {}
    packages = set()
    for name in matched:
        with reading(name, reasons, key):
            with open(name, encoding="utf-8") as requirements:
                packages.update(found if "://" in found else re.sub(r"[-_.]+", "-", found).lower()
                                for found in package.findall(requirements.read()))
    return {key: len(packages)}


def no_go_dependencies(reason):
    for key in (DEPENDENCIES, DEPENDENCIES_DIRECT):
        left_out(key, reason)
    return {}


def go_dependencies(reasons):
    GO_REQUIRE = re.compile(r"^require (?:\(((?://.*$|[^)/]|/(?!/))*)\)|(.*))", re.MULTILINE)
    GO_COMMENT_LINE = re.compile(r"^\s*//.*", re.MULTILINE)
    GO_MODULE = re.compile(r" v\S+(.*)")
    required = None
    with reading(GO_MOD, reasons, DEPENDENCIES, DEPENDENCIES_DIRECT):
        with open(GO_MOD) as go_mod:
            required = GO_REQUIRE.findall(GO_COMMENT_LINE.sub("", go_mod.read()))
    if required is None:
        return {}
    module_tails = [tail for block, line in required for tail in GO_MODULE.findall(block or line)]
    if any(line.startswith("(") for _, line in required):
        return no_go_dependencies(f"a require block in {GO_MOD} is never closed")
    return {DEPENDENCIES: len(module_tails),
            DEPENDENCIES_DIRECT: sum("// indirect" not in tail for tail in module_tails)}


def keep_each_profile(scratch, profile):
    KEEP_PROFILE = """#!/bin/sh
"$@"
status=$?
for arg; do
    case $arg in -test.coverprofile=*) cp "${{arg#*=}}" "$(mktemp {}.XXXXXX)" ;; esac
done
exit $status
"""
    wrapper = os.path.join(scratch, "exec")
    with open(wrapper, "w") as script:
        script.write(KEEP_PROFILE.format(profile))
    os.chmod(wrapper, 0o700)
    return wrapper


def merge_kept_profiles(profile):
    lines = {}
    for kept in glob.glob(f"{profile}.*"):
        with open(kept) as run_profile:
            lines.update(dict.fromkeys(run_profile))
    if lines:
        with open(profile, "w") as merged:
            merged.writelines(lines)


def go_entered(profile, reasons, names):
    with reading("go tool cover", reasons, FUNCTIONS_TESTED):
        try:
            report = subprocess.run(["go", "tool", "cover", f"-func={profile}"], capture_output=True, text=True)
        except FileNotFoundError:
            reasons[FUNCTIONS_TESTED] = "no go executable"
            return {}
        if report.returncode:
            reasons[FUNCTIONS_TESTED] = f"go tool cover exited {report.returncode}"
            return {}
        with open(GO_MOD) as go_mod:
            module = re.search(r"^module\s+(\S+)", go_mod.read(), re.MULTILINE)[1]
        entered_in = collections.Counter(line.split(":")[0] for line in report.stdout.splitlines()
                                         if not line.endswith("\t0.0%"))
        return {FUNCTIONS_TESTED: sum(entered_in[f"{module}/{name}"] for name in names)}
    return {}


def go_fast_run_figures(command, reasons, unit_tests, names):
    with tempfile.TemporaryDirectory() as scratch:
        profile = os.path.join(scratch, "profile")
        flags = (f"{os.environ.get('GOFLAGS', '')} -coverpkg=./... -coverprofile={profile} -count=1"
                 f" -exec={keep_each_profile(scratch, profile)}")
        run, seconds = timed_run(command, {"GOFLAGS": flags})
        if run.returncode:
            return failed_run(run.returncode, reasons)
        merge_kept_profiles(profile)
        tested = go_entered(profile, reasons, names)
        return {UNIT_SECONDS: seconds, UNIT_TESTS: unit_tests, **tested}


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
    with reading("a file the shipped folder is read from", reasons, BUILD_BYTES):
        folder = shipped_folder()
        if folder is None:
            left_out(BUILD_BYTES, "CLAUDE.md names no shipped folder")
            return {}
        shipped = [name for name in names if name.startswith(folder)]
        if not shipped:
            left_out(BUILD_BYTES, f"the shipped folder {folder} holds no tracked file")
            return {}
        return {BUILD_BYTES: sum(map(tracked_size, shipped))}
    return {}


def go_build_bytes(reasons):
    main_packages = '{{if eq .Name "main"}}{{.ImportPath}}{{end}}'
    pattern = "./cmd/..." if os.path.isdir("cmd") else "./..."
    with reading("the built programs", reasons, BUILD_BYTES), tempfile.TemporaryDirectory() as scratch:
        try:
            listed = subprocess.run(["go", "list", "-f", main_packages, pattern],
                                    capture_output=True, check=True)
            programs = []
            for number, package in enumerate(listed.stdout.split()):
                programs.append(os.path.join(scratch, str(number)))
                subprocess.run(["go", "build", "-o", programs[-1], package], check=True)
        except subprocess.CalledProcessError as failed:
            left_out(BUILD_BYTES, f"go {failed.cmd[1]} exited {failed.returncode}")
            return {}
        except FileNotFoundError:
            left_out(BUILD_BYTES, "no go executable")
            return {}
        if not programs:
            left_out(BUILD_BYTES, "no main package")
            return {}
        return {BUILD_BYTES: sum(os.path.getsize(program) for program in programs)}
    return {}


def function_count(name, functions, go_code_files):
    try:
        if name.endswith(GO_SUFFIX):
            go_code_files.append(name)
            return go_function_count(name)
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
    if not name.endswith(f"_test{GO_SUFFIX}"):
        return 0
    with open(name, "rb") as source:
        text = source.read()
    tests = go_test_count(text)
    figures[TOTAL_TESTS] = figures.get(TOTAL_TESTS, 0) + tests
    uncommented = GO_UNDECLARING.sub(lambda found: b"" if found[0].startswith(b"/*") else found[0], text)
    return 0 if GO_BUILD_LINE.search((b"\n" + uncommented).partition(b"\npackage ")[0]) else tests


def tally_files(names, language, reasons):
    code_kind = "code"
    line_limits = {code_kind: 400, "test": 1000}
    figures = {"code_files": 0, "code_lines": 0, "test_files": 0, "test_lines": 0,
               "code_files_over": 0, "test_files_over": 0, FUNCTIONS: 0}
    functions = {}
    go_unit_tests = 0
    go_code_files = []
    for name in names:
        if not name.endswith(SOURCE_SUFFIXES) or os.path.islink(name):
            continue
        kind = "test" if is_test_file(name) else code_kind
        lost = (f"{kind}_lines", f"{kind}_files_over")
        tests_lost = ((TOTAL_TESTS, UNIT_TESTS)
                      if language == GO_SUFFIX and name.endswith(f"_test{GO_SUFFIX}") else ())
        with reading(name, reasons, *lost, *tests_lost):
            try:
                go_unit_tests += count_file(name, kind, line_limits[kind], figures)
            except UnicodeDecodeError as error:
                reasons.update(dict.fromkeys(tests_lost, f"{name}: {error}"))
        if kind != code_kind or not name.endswith(language):
            continue
        with reading(name, reasons, FUNCTIONS):
            found = function_count(name, functions, go_code_files)
            if found is None:
                reasons[FUNCTIONS] = f"{name} does not parse"
            else:
                figures[FUNCTIONS] += found
    return figures, functions, go_unit_tests, go_code_files


def repository_figures(names):
    language = GO_SUFFIX if GO_MOD in names else PYTHON_SUFFIX
    reasons = {}
    figures, functions, go_unit_tests, go_code_files = tally_files(names, language, reasons)
    if language == PYTHON_SUFFIX:
        figures.update(with_fast_command(reasons, fast_run_figures, functions))
        figures.pop(TOTAL_TESTS, None)
        figures.update(python_total_tests(reasons))
        figures.update(package_count(DEPENDENCIES, reasons, names))
        figures.update(package_count(DEPENDENCIES_DIRECT, reasons, names))
        figures.update(build_bytes(names, reasons))
    else:
        figures.update(with_fast_command(reasons, go_fast_run_figures, go_unit_tests, go_code_files))
        figures.setdefault(TOTAL_TESTS, 0)
        figures.update(go_dependencies(reasons))
        figures.update(go_build_bytes(reasons))
    if FUNCTIONS in reasons:
        reasons[FUNCTIONS_TESTED] = reasons[FUNCTIONS]
    figures = {key: value for key, value in figures.items() if key not in reasons}
    for key in RUN_KEYS:
        if key not in figures:
            reasons.setdefault(key, "no fast test command gave it")
    for key, reason in reasons.items():
        left_out(key, reason)
    return figures


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    names = git.tracked_files()
    if GO_MOD not in names and not any(name.endswith(PYTHON_SUFFIX) for name in names):
        print(f"{NAME}: no tracked {PYTHON_SUFFIX} file or root {GO_MOD}, nothing to measure", file=sys.stderr)
        return 3
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    print(json.dumps({"commit": git.out("rev-parse", "HEAD"), "cores": cores,
                      **repository_figures(names)}))


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
