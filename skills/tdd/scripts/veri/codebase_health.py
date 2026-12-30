"""codebase-health.sh's measurement of a repository, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import collections
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
import time

import detect_test_command
import entry
import git

clock = time.monotonic
NAME = "codebase-health.sh"
USAGE = f"usage: {NAME}"
GO_MOD = "go.mod"
PYTHON_SUFFIX = ".py"
GO_SUFFIX = ".go"
TOTAL_TESTS = "total_tests"
FUNCTIONS_TESTED = "functions_tested"
RUN_KEYS = ("unit_tests", "unit_seconds", FUNCTIONS_TESTED)
GO_UNDECLARING = re.compile(rb"""/\*.*?\*/|//[^\n]*|`[^`]*`|(["'])(?:\\.|[^\\])*?\1""", re.DOTALL)
GO_DECLARATION = re.compile(rb"^func ", re.MULTILINE)
PINNED_PACKAGE = re.compile(r"^(\w[\w.-]*)[^<>=!~;#\n]*==", re.MULTILINE)
NAMED_PACKAGE = re.compile(r"^(\w[\w.-]*)", re.MULTILINE)
PYTEST_RAN = re.compile(rb"(\d+) (?:passed|skipped|xfailed|xpassed)\b")
PYTEST_SUMMARY = re.compile(rb"(.*) in [\d.]+s")
GO_TEST = re.compile(r"^func Test(?!Main\()(.)", re.MULTILINE)
GO_BUILD_LINE = re.compile(rb"^//go:build ", re.MULTILINE)
COVERAGE_CONFIG = "[run]\nbranch = True\nparallel = True\ndata_file = {}\n"
READ_ARCS = """
import collections, glob, json, sys
arcs = collections.defaultdict(list)
for path in glob.glob("data.*"):
    from coverage import CoverageData
    data = CoverageData(basename=path)
    data.read()
    for name in data.measured_files():
        arcs[name] += data.arcs(name)
json.dump(arcs, sys.stdout)
"""
LINE_1_PLUGIN = "veri_codebase_health_line_1"
LINE_1_CONFIG = f"plugins = {LINE_1_PLUGIN}\n"
LINE_1_RECORDER = """
import json, os
from coverage import CoveragePlugin

CALLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calls")


class Recorder(CoveragePlugin):
    def __init__(self):
        self.seen = set()

    def dynamic_context(self, frame):
        code = frame.f_code
        call = (code.co_filename, code.co_name)
        if code.co_firstlineno == 1 and code.co_name != "<module>" and call not in self.seen:
            self.seen.add(call)
            with open(CALLS, "a") as calls:
                calls.write(json.dumps([os.path.realpath(code.co_filename), code.co_name]) + "\\n")


def coverage_init(registry, options):
    open(CALLS, "a").close()
    registry.add_dynamic_context(Recorder())
"""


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
    return sum(not first.islower() for first in GO_TEST.findall(go_code(text).decode()))


def go_function_count(name):
    with open(name, "rb") as source:
        return len(GO_DECLARATION.findall(go_code(source.read())))


def python_functions(name):
    with open(name, "rb") as source:
        tree = ast.parse(source.read())
    return [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


def left_out(key, reason):
    print(f"{NAME}: {key} left out: {reason}", file=sys.stderr)


def writing_no_files():
    return {"PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_ADDOPTS": "-p no:cacheprovider"}


def python_total_tests():
    collection = subprocess.run(["python3", "-m", "pytest", "--collect-only", "--verbosity=-1"], capture_output=True,
                                env={**os.environ, **writing_no_files()})
    if collection.returncode in (0, 5):
        return {TOTAL_TESTS: sum(b"::" in line for line in collection.stdout.splitlines())}
    left_out(TOTAL_TESTS, f"pytest collection exited {collection.returncode}")
    return {}


def entered(function, arcs, line_1_calls):
    first = function.body[0]
    body = range((getattr(first, "decorator_list", None) or [first])[0].lineno, function.end_lineno + 1)
    if body.start == 1:
        return function.name in line_1_calls
    return any(start < 0 and end in body for start, end in arcs)


def record_line_1_calls(scratch):
    with open(os.path.join(scratch, LINE_1_PLUGIN + PYTHON_SUFFIX), "w") as plugin:
        plugin.write(LINE_1_RECORDER)
    return {"PYTHONPATH": os.pathsep.join(filter(None, [os.environ.get("PYTHONPATH"), scratch]))}


def recorded_line_1_calls(scratch):
    calls = {}
    with open(os.path.join(scratch, "calls")) as recorded:
        for path, function in map(json.loads, recorded):
            calls.setdefault(path, set()).add(function)
    return calls


def measured_arcs(scratch):
    if not any(name.startswith("data.") for name in os.listdir(scratch)):
        return None, "coverage did not start in the fast run"
    read = subprocess.run(["python3", "-c", READ_ARCS], cwd=scratch, capture_output=True)
    if read.returncode:
        return None, f"reading the coverage data exited {read.returncode}"
    return json.loads(read.stdout), None


def failed_run(returncode):
    return {}, dict.fromkeys(RUN_KEYS, f"the fast command exited {returncode}")


def timed_run(command, added_env):
    started = clock()
    run = subprocess.run(command, shell=True, capture_output=True, env={**os.environ, **added_env})
    return run, int(clock() - started)


def fast_run_figures(functions):
    command = detect_test_command.resolved("fast", "", ".")
    if command is None:
        return {}, {}
    on_line_1 = any(function.body[0].lineno == 1 for found in functions.values() for function in found)
    line_1_calls = {}
    with tempfile.TemporaryDirectory() as scratch:
        config = os.path.join(scratch, "coveragerc")
        with open(config, "w") as rc:
            rc.write(COVERAGE_CONFIG.format(os.path.join(scratch, "data")) + LINE_1_CONFIG * on_line_1)
        import_path = record_line_1_calls(scratch) if on_line_1 else {}
        run, seconds = timed_run(command, {**writing_no_files(), **import_path, "COVERAGE_PROCESS_START": config})
        if run.returncode:
            return failed_run(run.returncode)
        arcs, unread = measured_arcs(scratch)
        if on_line_1 and not unread:
            try:
                line_1_calls = recorded_line_1_calls(scratch)
            except FileNotFoundError:
                unread = "coverage did not start in the fast run"
    ran = sum(int(count) for summary in PYTEST_SUMMARY.findall(run.stdout) for count in PYTEST_RAN.findall(summary))
    figures = {"unit_seconds": seconds, **({"unit_tests": ran} if ran else {})}
    if unread:
        return figures, {FUNCTIONS_TESTED: unread}
    figures[FUNCTIONS_TESTED] = sum(entered(function, arcs.get(os.path.abspath(name), ()),
                                              line_1_calls.get(os.path.realpath(name), ()))
                                      for name, found in functions.items() for function in found)
    return figures, {}


def package_count(key, names, files, package):
    matched = [name for name in names if fnmatch.fnmatchcase(os.path.basename(name), files)]
    if not matched:
        left_out(key, f"no tracked {files} file")
        return {}
    packages = set()
    for name in matched:
        try:
            with open(name) as requirements:
                packages.update(re.sub(r"[-_.]+", "-", found).lower()
                                for found in package.findall(requirements.read()))
        except FileNotFoundError:
            left_out(key, f"{name} is missing from the working tree")
            return {}
    return {key: len(packages)}


def no_go_dependencies(reason):
    for key in ("dependencies", "dependencies_direct"):
        left_out(key, reason)
    return {}


def go_dependencies():
    GO_REQUIRE = re.compile(r"^require (?:\(((?://.*$|[^)/]|/(?!/))*)\)|(.*))", re.MULTILINE)
    GO_COMMENT_LINE = re.compile(r"^\s*//.*", re.MULTILINE)
    GO_MODULE = re.compile(r" v\S+(.*)")
    try:
        with open(GO_MOD) as go_mod:
            required = GO_REQUIRE.findall(GO_COMMENT_LINE.sub("", go_mod.read()))
    except FileNotFoundError:
        return no_go_dependencies(f"{GO_MOD} is missing from the working tree")
    module_tails = [tail for block, line in required for tail in GO_MODULE.findall(block or line)]
    if any(line.startswith("(") for _, line in required):
        return no_go_dependencies(f"a require block in {GO_MOD} is never closed")
    return {"dependencies": len(module_tails),
            "dependencies_direct": sum("// indirect" not in tail for tail in module_tails)}


def go_entered(profile, names):
    try:
        report = subprocess.run(["go", "tool", "cover", f"-func={profile}"], capture_output=True, text=True)
    except FileNotFoundError:
        return {}, {FUNCTIONS_TESTED: "no go executable"}
    if report.returncode:
        return {}, {FUNCTIONS_TESTED: f"go tool cover exited {report.returncode}"}
    try:
        with open(GO_MOD) as go_mod:
            module = re.search(r"^module\s+(\S+)", go_mod.read(), re.MULTILINE)[1]
    except FileNotFoundError:
        return {}, {FUNCTIONS_TESTED: f"{GO_MOD} is missing from the working tree"}
    entered_in = collections.Counter(line.split(":")[0] for line in report.stdout.splitlines()
                                     if not line.endswith("\t0.0%"))
    return {FUNCTIONS_TESTED: sum(entered_in[f"{module}/{name}"] for name in names)}, {}


def go_fast_run_figures(unit_tests, names):
    command = detect_test_command.resolved("fast", "", ".")
    with tempfile.TemporaryDirectory() as scratch:
        profile = os.path.join(scratch, "profile")
        flags = f"{os.environ.get('GOFLAGS', '')} -coverpkg=./... -coverprofile={profile} -count=1"
        run, seconds = timed_run(command, {"GOFLAGS": flags})
        if run.returncode:
            return failed_run(run.returncode)
        tested, reasons = go_entered(profile, names)
        return {"unit_seconds": seconds, "unit_tests": unit_tests, **tested}, reasons


def build_bytes(names):
    if os.path.isfile(detect_test_command.CLAUDE_MD):
        declared = detect_test_command.declared_in(detect_test_command.CLAUDE_MD, b"veri: shipped folder:")
        if declared is not None:
            folder = os.fsdecode(declared).rstrip("/") + "/"
            return {"build_bytes": sum(os.path.getsize(name) for name in names
                                      if name.startswith(folder) and os.path.exists(name))}
    left_out("build_bytes", "CLAUDE.md names no shipped folder")
    return {}


def go_build_bytes():
    main_packages = '{{if eq .Name "main"}}{{.ImportPath}}{{end}}'
    pattern = "./cmd/..." if os.path.isdir("cmd") else "./..."
    with tempfile.TemporaryDirectory() as scratch:
        try:
            listed = subprocess.run(["go", "list", "-f", main_packages, pattern],
                                    capture_output=True, check=True)
            programs = []
            for number, package in enumerate(listed.stdout.split()):
                programs.append(os.path.join(scratch, str(number)))
                subprocess.run(["go", "build", "-o", programs[-1], package], check=True)
        except subprocess.CalledProcessError as failed:
            left_out("build_bytes", f"go {failed.cmd[1]} exited {failed.returncode}")
            return {}
        except FileNotFoundError:
            left_out("build_bytes", "no go executable")
            return {}
        if not programs:
            left_out("build_bytes", "no main package")
            return {}
        return {"build_bytes": sum(os.path.getsize(program) for program in programs)}


def function_count(name, functions, go_code_files):
    try:
        if name.endswith(GO_SUFFIX):
            go_code_files.append(name)
            return go_function_count(name)
        functions[name] = python_functions(name)
        return len(functions[name])
    except (SyntaxError, FileNotFoundError):
        return None


def count_file(name, kind, line_limit, figures):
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
    return 0 if GO_BUILD_LINE.search(text) else tests


def tally_files(names, language):
    source_suffixes = (PYTHON_SUFFIX, GO_SUFFIX, ".sh", ".js", ".css")
    code_kind = "code"
    line_limits = {code_kind: 400, "test": 1000}
    figures = {"code_files": 0, "code_lines": 0, "test_files": 0, "test_lines": 0,
               "code_files_over": 0, "test_files_over": 0, "functions": 0}
    unparsed = None
    functions = {}
    go_unit_tests = 0
    go_code_files = []
    missing = {}
    missing_go_test = False
    for name in names:
        if not name.endswith(source_suffixes) or os.path.islink(name):
            continue
        kind = "test" if is_test_file(name) else code_kind
        try:
            go_unit_tests += count_file(name, kind, line_limits[kind], figures)
        except FileNotFoundError:
            missing[kind] = name
            missing_go_test |= name.endswith(f"_test{GO_SUFFIX}")
        if kind != code_kind or not name.endswith(language):
            continue
        found = function_count(name, functions, go_code_files)
        if found is None:
            unparsed = name
        else:
            figures["functions"] += found
    if unparsed:
        del figures["functions"]
        left_out("functions", f"{unparsed} does not parse or is missing")
    for kind, name in missing.items():
        for key in (f"{kind}_lines", f"{kind}_files_over"):
            del figures[key]
            left_out(key, f"{name} is missing from the working tree")
    return figures, functions, go_unit_tests, go_code_files, missing_go_test


def repository_figures(names):
    language = GO_SUFFIX if GO_MOD in names else PYTHON_SUFFIX
    figures, functions, go_unit_tests, go_code_files, missing_go_test = tally_files(names, language)
    fast_figures, reasons = (fast_run_figures(functions) if language == PYTHON_SUFFIX
                             else go_fast_run_figures(go_unit_tests, go_code_files))
    figures.update(fast_figures)
    if language == PYTHON_SUFFIX:
        figures.pop(TOTAL_TESTS, None)
        figures.update(python_total_tests())
        figures.update(package_count("dependencies", names, "requirements*.txt", PINNED_PACKAGE))
        figures.update(package_count("dependencies_direct", names, "requirements*.in", NAMED_PACKAGE))
        figures.update(build_bytes(names))
    else:
        figures.setdefault(TOTAL_TESTS, 0)
        if missing_go_test:
            reasons["unit_tests"] = "a tracked file is missing from the working tree"
            left_out(TOTAL_TESTS, reasons["unit_tests"])
            figures = {key: value for key, value in figures.items() if key not in (TOTAL_TESTS, "unit_tests")}
        figures.update(go_dependencies())
        figures.update(go_build_bytes())
    if "functions" not in figures:
        figures.pop(FUNCTIONS_TESTED, None)
        reasons[FUNCTIONS_TESTED] = "a tracked code file does not parse or is missing"
    for key in RUN_KEYS:
        if key not in figures:
            left_out(key, reasons.get(key, "no fast test command gave it"))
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
