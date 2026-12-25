"""The claim lines of a leaf report wrong-test-route.sh routes on, and the walk over the tree's test files."""
import os
import re

from case_reader import Source, defines_helper, is_go_test_file, is_js_test_file, is_test_file
from report import report_values

SKIPPED = (".git", ".tdd", ".venv", "node_modules")


def files():
    for root, dirs, found in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIPPED]
        for name in found:
            if os.path.isfile(os.path.join(root, name)):
                yield root, name


def test_files():
    for root, name in files():
        py = is_test_file(name)
        go = is_go_test_file(name)
        js = is_js_test_file(name, root)
        if py or go or js:
            yield root, name, py, go, js


def helper_file(name, own_id):
    own_file = os.path.normpath(own_id.partition("::")[0]) if "::" in own_id else None
    for root, file, py_file, go_file, _js_file in test_files():
        path = os.path.join(root, file)
        if own_file is not None and os.path.normpath(path) != own_file:
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            if defines_helper(name, Source(handle.read(), py_file, go_file)):
                return os.path.normpath(path)
    return None


def fixture(report, own_id):
    for name in named_cases(report):
        if name.startswith(("test_", "Test")) or cited_as_pattern(report, name):
            continue
        path = helper_file(name, own_id)
        if path is not None:
            return path, name
    return None


def cited_as_pattern(report, name):
    cited = re.compile(r"`%s`\s+is\s+the\s+correct\b|\bas\s+`%s`\s+does\b" % (re.escape(name), re.escape(name)))
    return any(cited.search(claim) for claim in claims(report, "WRONG_TEST"))


def text(report):
    with open(report, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def claims(report, key):
    """The value of every `key:` line, a bare line-start prefix: no space required, none removed."""
    return report_values(text(report), key, space="kept", splitlines=True)


def spellings(line):
    yield from re.findall(r"\btest_\w+", line)
    yield from re.findall(r"\bTest[A-Z]\w*", line)
    yield from re.findall(r"`([^`]+)`", line)
    yield from re.findall(r'"([^"]+)"', line)
    yield from re.findall(r"“([^”]+)”", line)
    yield from re.findall(r"\S\s+›\s+(\S.*?)\s*$", line)


def contradicted(report):
    for claim in claims(report, "CONTRADICTS"):
        yield from spellings(claim)


def wrong_test_cases(report):
    for claim in claims(report, "WRONG_TEST"):
        yield from spellings("WRONG_TEST:" + claim)


def named_cases(report):
    yield from contradicted(report)
    yield from wrong_test_cases(report)


def is_none(body):
    return re.match(r"none\b", body, re.IGNORECASE)


def prose_claim(line):
    if line.startswith("WRONG_TEST:"):
        return False
    return any(not re.search(r'\bnot\s+(a\s+)?$', line[:m.start()])
               and not re.search(r'[\'"`“‘]$', line[:m.start()])
               for m in re.finditer("WRONG_TEST", line))
