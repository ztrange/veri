"""What codebase_health has coverage.py record in the fast run, and which functions that record shows entered."""
import ast
import json
import os
import subprocess

COVERAGE_CONFIG = "[run]\nbranch = True\nparallel = True\ndata_file = {}\n"
LINE_1_PLUGIN = "veri_codebase_health_line_1"
DEFAULTS_PLUGIN = "veri_codebase_health_defaults"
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
DEFAULTS_RECORDER = """
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRIES = os.open(os.path.join(HERE, "entries"),
                  os.O_WRONLY | os.O_APPEND | os.O_CREAT)
TOOL = 3


def record(code, offset):
    os.write(ENTRIES, (json.dumps([code.co_filename, code.co_firstlineno, code.co_name]) + "\\n").encode())
    return sys.monitoring.DISABLE


if hasattr(sys, "monitoring"):
    sys.monitoring.use_tool_id(TOOL, "veri_codebase_health")
    sys.monitoring.register_callback(TOOL, sys.monitoring.events.PY_START, record)
    sys.monitoring.set_events(TOOL, sys.monitoring.events.PY_START)
else:
    open(os.path.join(HERE, "unmonitored"), "w").close()


def coverage_init(registry, options):
    pass
"""


def first_line_of(function):
    return (function.decorator_list or [function])[0].lineno


def is_one_line_function_on_line_1(function):
    return first_line_of(function) == 1 and function.body[0].lineno == function.lineno


def has_default_code_on_its_body_line(function):
    own_frame = (ast.Lambda, ast.GeneratorExp, ast.ListComp, ast.SetComp, ast.DictComp)
    return any(isinstance(node, own_frame) and node.end_lineno == function.body[0].lineno
               for node in ast.walk(function.args))


def entered(function, arcs, line_1_calls, entries):
    if is_one_line_function_on_line_1(function):
        return (function.name,) in line_1_calls
    if has_default_code_on_its_body_line(function):
        return (first_line_of(function), function.name) in entries
    first = function.body[0]
    body = range((getattr(first, "decorator_list", None) or [first])[0].lineno, function.end_lineno + 1)
    return any(start < 0 and end in body and (start, end) != (-1, function.lineno) for start, end in arcs)


def install_recorders(scratch, import_path, recorders):
    for name, source in recorders.items():
        with open(os.path.join(scratch, name + ".py"), "w") as plugin:
            plugin.write(source)
    return {"PYTHONPATH": os.pathsep.join(filter(None, [import_path, scratch]))}


def recorded_by_path(scratch, name):
    by_path = {}
    with open(os.path.join(scratch, name)) as recorded:
        for path, *call in map(json.loads, recorded):
            by_path.setdefault(os.path.realpath(path), set()).add(tuple(call))
    return by_path


def recorded_line_1_calls(scratch):
    return recorded_by_path(scratch, "calls")


def recorded_entries(scratch):
    return recorded_by_path(scratch, "entries")


def unmonitored_reason(scratch):
    if os.path.exists(os.path.join(scratch, "unmonitored")):
        return "a default value that runs code on its function's body line needs Python 3.12 or later"
    return None


def measured_arcs(scratch):
    if not any(name.startswith("data.") for name in os.listdir(scratch)):
        return None, "coverage did not start in the fast run"
    read_arcs = """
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
    read = subprocess.run(["python3", "-c", read_arcs], cwd=scratch, capture_output=True)
    if read.returncode:
        return None, f"reading the coverage data exited {read.returncode}"
    return json.loads(read.stdout), None
