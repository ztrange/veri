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
CALL_PLUGIN = "veri_codebase_health_line_1"
CALL_CONFIG = f"plugins = {CALL_PLUGIN}\n"
CALL_RECORDER = """
import json, os
from coverage import CoveragePlugin

CALLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calls")
OPEN = open
DUMPS = json.dumps
REALPATH = os.path.realpath


class Recorder(CoveragePlugin):
    def __init__(self):
        self.seen = set()

    def dynamic_context(self, frame):
        code = frame.f_code
        call = (code.co_filename, code.co_name, code.co_firstlineno)
        if call not in self.seen:
            self.seen.add(call)
            with OPEN(CALLS, "a") as calls:
                calls.write(DUMPS([REALPATH(call[0]), *call[1:]]) + "\\n")


def coverage_init(registry, options):
    open(CALLS, "a").close()
    registry.add_dynamic_context(Recorder())
"""


def first_line(function):
    return (function.decorator_list or [function])[0].lineno


def shown_entered_only_by_its_call(function):
    return (first_line(function) == 1 and function.body[0].lineno == function.lineno
            or function.args.defaults or function.args.kw_defaults)


def entered(function, arcs, calls):
    if shown_entered_only_by_its_call(function):
        return (function.name, first_line(function)) in calls
    first = function.body[0]
    body = range((getattr(first, "decorator_list", None) or [first])[0].lineno, function.end_lineno + 1)
    return any(start < 0 and end in body and (start, end) != (-1, function.lineno) for start, end in arcs)


def install_call_recorder(scratch, import_path):
    with open(os.path.join(scratch, CALL_PLUGIN + ".py"), "w") as plugin:
        plugin.write(CALL_RECORDER)
    return {"PYTHONPATH": os.pathsep.join(filter(None, [import_path, scratch]))}


def recorded_calls(scratch):
    calls = {}
    with open(os.path.join(scratch, "calls")) as recorded:
        for path, function, line in map(json.loads, recorded):
            calls.setdefault(path, set()).add((function, line))
    return calls


def measured_arcs(scratch):
    if not any(name.startswith("data.") for name in os.listdir(scratch)):
        return None, "coverage did not start in the fast run"
    read = subprocess.run(["python3", "-c", READ_ARCS], cwd=scratch, capture_output=True)
    if read.returncode:
        return None, f"reading the coverage data exited {read.returncode}"
    return json.loads(read.stdout), None
