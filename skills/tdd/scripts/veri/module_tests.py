"""The test files of a module of veri's own tree, by file names, docstrings and imports."""
import ast
import glob
import os
import re

import stem_walk
from paths import PY_TESTS

SCRIPTS = "skills/tdd/scripts"
VERI_MODULES = SCRIPTS + "/veri/*.py"
PYTEST_DIRS = (PY_TESTS, PY_TESTS + "/unit")


def suites(pattern):
    return sorted(glob.glob(pattern))


def basename(path, suffix=""):
    name = os.path.basename(path)
    if suffix and name.endswith(suffix) and name != suffix:
        name = name[: -len(suffix)]
    return name


def existing(path):
    return [path] if os.path.isfile(path) else []


def docstring_names(path, name):
    docstring = ast.get_docstring(ast.parse(stem_walk.read(path))) or ""
    return re.search(r"(?<!\w)veri/%s\.py(?!\w)" % name, docstring) is not None


def text_names(path, name):
    return re.search(rb"veri\.%s(?!\w)" % name.encode(), stem_walk.read(path)) is not None


def split_of(path, name, longer):
    fitting = [m for m in longer if basename(path).startswith(("test_%s.py" % m, "test_%s_" % m))]
    try:
        if not fitting or docstring_names(path, name):
            return True
    except SyntaxError:
        return True
    return text_names(path, name) and not any(docstring_names(path, m) or text_names(path, m) for m in fitting)


def pytest_files_of(name):
    """The test files of module <name>: test_<name>.py, unit/test_<name>.py, test_<name>_*.py in both directories but
    unit/test_<name>_process.py and the files of a veri/ module whose name <name> prefixes (unless the file's docstring
    names veri/<name>.py or does not parse, or names no such module and the text names veri.<name> and none of them),
    and every process test file naming the module (#4425)."""
    unsplit = "%s/test_%s_process.py" % (PYTEST_DIRS[1], name)
    longer = [m for m in (basename(p, ".py") for p in suites(VERI_MODULES)) if m.startswith(name + "_")]
    return [s for d in PYTEST_DIRS for s in existing("%s/test_%s.py" % (d, name))] + [
        s for d in PYTEST_DIRS for s in suites("%s/test_%s_*.py" % (d, name))
        if s != unsplit and split_of(s, name, longer)] + process_files_of(name)


IMPORT = re.compile(rb"^[ \t]*(?:import|from)[ \t]+(\w+)", re.M)
SHIM_EXEC = re.compile(rb"^[ \t]*exec[ \t][^\n]*\bveri/(\w+)\.py\b", re.M)
TREES = {}


def tree_index():
    """Read once per working directory and run, since a range of modules asks again and again: the process test files'
    texts (`-` read as `_`), the modules under veri/ and tests/leg/ importing each name, the shims whose exec line names
    each module, and the answers given so far."""
    cwd = os.getcwd()
    if cwd not in TREES:
        imports = {}
        for p in suites(VERI_MODULES) + suites(SCRIPTS + "/tests/leg/*.py"):
            for imported in dict.fromkeys(IMPORT.findall(stem_walk.read(p) or b"")):
                imports.setdefault(imported.decode(), []).append(basename(p, ".py"))
        shims = {}
        for p in suites(SCRIPTS + "/*.sh"):
            for module in dict.fromkeys(SHIM_EXEC.findall(stem_walk.read(p) or b"")):
                shims.setdefault(module.decode(), []).append(stem_walk.stem(p))
        TREES[cwd] = (stem_walk.texts(suites(PYTEST_DIRS[0] + "/test_*_process.py")), imports, shims, {})
    return TREES[cwd]


def process_files_naming(name):
    """The tests/py/test_*_process.py files that import or run module <name> (`-` read as `_`) by name: `veri.<name>`,
    `<name>.py`, `<name>.sh` or `<shim>.sh` for each shim whose exec line names `veri/<name>.py` (`report.sh` for
    `prd_report`), as a whole word."""
    processes, _, shims, found = tree_index()
    if name not in found:
        needles = ["veri." + name, name + ".py", name + ".sh"] + [shim + ".sh" for shim in shims.get(name, [])]
        found[name] = stem_walk.naming_in(needles, processes)
    return found[name]


def importers(name):
    """The modules under veri/ and tests/leg/ whose own line imports module <name> (`import <name>` or
    `from <name> import`)."""
    return [user for user in tree_index()[1].get(name, []) if user != name]


def process_files_of(name):
    """The process test files of module <name>: those naming it, or, when none does, those naming a module that imports
    it directly, one hop and no further, so a helper with no process file of its own is still run (#4425)."""
    return process_files_naming(name) or [p for user in importers(name) for p in process_files_naming(user)]
