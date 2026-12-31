"""What codebase_health has coverage.py record in the fast run, and which functions that record shows entered."""
import json
import os
import subprocess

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


def is_one_line_function_on_line_1(function):
    first_line = (function.decorator_list or [function])[0].lineno
    return first_line == 1 and function.body[0].lineno == function.lineno


def entered(function, arcs, line_1_calls):
    if is_one_line_function_on_line_1(function):
        return function.name in line_1_calls
    first = function.body[0]
    body = range((getattr(first, "decorator_list", None) or [first])[0].lineno, function.end_lineno + 1)
    return any(start < 0 and end in body and (start, end) != (-1, function.lineno) for start, end in arcs)


def install_line_1_recorder(scratch, import_path):
    with open(os.path.join(scratch, LINE_1_PLUGIN + ".py"), "w") as plugin:
        plugin.write(LINE_1_RECORDER)
    return {"PYTHONPATH": os.pathsep.join(filter(None, [import_path, scratch]))}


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
