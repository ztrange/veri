"""Which paths are test files, and how a test source is cut into its cases."""
import ast
import fnmatch
import os
import re
from typing import NamedTuple

import paths
from js_tests import CALL

JS_EXT = r"\.(?:jsx?|tsx?|mjs|cjs)$"

_TEST_PATTERN = (r"(^|/)(?:tests?|__tests__|e2e|[^/]*_tests)/|\.test\.|\.spec\.(?:jsx?|tsx?|mjs|cjs)$|"
                 r"_test\.go$|(^|/)test_[^/]*\.py$|_test\.py$")
_TEST_FILE = re.compile(_TEST_PATTERN)
_TEST_FILE_BYTES = re.compile(_TEST_PATTERN.encode())
# In veri's own tree the pytest leg is the code `make test` runs to decide a suite passed, not a test (#4262).
_PYTEST_LEG_DIR = "skills/tdd/scripts/tests/leg/"
_VERI_PY_TESTS = paths.PY_TESTS
_VERI_PACKAGE_DIR = "skills/tdd/scripts/veri/"


def is_test_path(path):
    dirs = (_PYTEST_LEG_DIR, _VERI_PACKAGE_DIR)
    production = tuple(d.encode() for d in dirs) if isinstance(path, bytes) else dirs
    if path.startswith(production) and os.path.isdir(_VERI_PY_TESTS):
        return False
    pattern = _TEST_FILE_BYTES if isinstance(path, bytes) else _TEST_FILE
    return bool(pattern.search(path))


def is_go_test_file(name):
    return name.endswith("_test.go")


def is_test_file(name):
    return fnmatch.fnmatch(name, "test_*.py") or name.endswith("_test.py")


def is_js_test_file(name, root=""):
    if name.endswith(".d.ts"):
        return False
    if re.search(r"\.(?:test|spec)" + JS_EXT, name):
        return True
    in_tests = "__tests__" in root.replace("\\", "/").split("/")
    return in_tests and re.search(JS_EXT, name) is not None


JS_TITLE = r"""(["'`])((?:\\.|.)+?)"""

CASE_HEAD = _CASE = re.compile(
    r"^\s*(?:(?:async\s+)?def\s+(?=test)|func\s+(?=Test))(\w+)|^\s*" + CALL + JS_TITLE + r"\2", re.M)


_DECORATORS = re.compile(r"(?:\n[ \t]*(?:@[^\n]*)?)+\Z")


def _def_ends(text):
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    return {node.lineno: (min([d.lineno for d in node.decorator_list] + [node.lineno]), node.end_lineno)
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def unescaped(title):
    """The title a JS runner reports for a string literal's source spelling: the backslash before any character
    dropped, as JS does at runtime (`\\d` is `d`). cut_cases names cases by it."""
    return re.sub(r"\\(.)", r"\1", title)


def _quotes_unescaped(title):
    """A source title with only the backslash before \\, ', " or ` undone: besides the source spelling itself, the
    one spelling a test-quality finding may name a JS case by (#5425). Narrower than unescaped, so a finding
    `\\d matches` never names the case `'d matches'`."""
    return re.sub(r"\\([\\'\"`])", r"\1", title)


def _go_skipped(text):
    literals = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|//[^\n]*|(/\*(?s:.*?)\*/|`[^`]*`)"""
    return [m.span(1) for m in re.finditer(literals, text) if m.group(1)]


def _within(spans, index):
    return any(a < index < b for a, b in spans)


def _outside_go_strings_and_comments(text, skipped):
    return [m for m in _CASE.finditer(text)
            if not (m.group().lstrip().startswith("func") and _within(skipped, m.start(1)))]


def brace_cut_go(body):
    """A Go <body> ended at its first column-0 brace, string or not, as records before #6402 hold it."""
    return "".join(body.partition("\n}")[:2])


def _spans(text, found):
    trailer = re.search(r"^finish\b.*\s*\Z", text, re.M)
    starts = [m.end() - len(m.group().lstrip()) for m in found]
    ends = starts[1:] + [trailer.start() if trailer and found and trailer.start() > found[-1].start() else len(text)]
    return found, starts, ends


def _old_cuts(text):
    found, starts, ends = _spans(text, list(_CASE.finditer(text)))
    return [(m, start, (m.group(1) or m.group(3), text[start:end].rstrip()))
            for m, start, end in zip(found, starts, ends, strict=False)]


def old_cut_cases_all(text):
    return [case for _, _, case in _old_cuts(text)]


def old_cut_cases_go_and_js(text):
    return [case for m, start, case in _old_cuts(text) if m.group(3) or text.startswith("func", start)]


class UnclosedCase(LookupError):
    pass


def _paren_depths(chars):
    depth = 0
    for i, char in chars:
        depth += (char == "(") - (char == ")")
        yield i, char, depth


def _plain_call_end(text, opening):
    for i, char, depth in _paren_depths((i, text[i]) for i in range(opening, len(text))):
        if char == ")" and depth == 0:
            return i + 1
    return None


def call_end(text, opening):
    # Literal-aware scan first; when it runs off the end of the text inside a string or comment (a regex
    # literal it reads as a division can hold a quote), fall back to the plain paren count. A scan that reaches the
    # enclosing block's "}" first (False) found a call that never closes: no fallback may cut it at a later ")".
    closed = _literal_call_end(text, opening)
    return None if closed is False else closed or _plain_call_end(text, opening)


_ENDS_NO_OPERAND = re.compile(
    r"(?<![\w$.])(?:return|typeof|instanceof|in|of|new|delete|void|throw|case|do|else|yield|await)\Z")


def _divides(text, opening, slash):
    # A "/" right after an operand (a name, a number, a closing paren or bracket, any of them with TypeScript's
    # postfix "!") is a division; else, or right after a keyword no expression can end in (return, throw,
    # typeof, ...), a regex opens.
    before = text[opening:slash].rstrip().rstrip("!")
    return (before[-1:].isalnum() or before[-1:] in "_$)]") and not _ENDS_NO_OPERAND.search(before)


def _regex_end(text, slash):
    i, in_class = slash + 1, False
    while i < len(text) and text[i] != "\n" and (in_class or text[i] != "/"):
        if text[i] in "[]":
            in_class = text[i] == "["
        i += 2 if text[i] == "\\" else 1
    return i if text[i:i + 1] == "/" else None


def code_chars(text, start):
    """(index, character) of each character from `start` outside a JS string, template, regex or comment."""
    quote, i = None, start
    while i < len(text):
        if quote:
            if text[i] == "\\":
                i += 1
            elif text[i] == quote:
                quote = None
        elif text.startswith("//", i):
            i += len(text[i:].partition("\n")[0]) - 1
        elif text.startswith("/*", i):
            i = text.find("*/", i + 2)
            if i < 0:
                return
            i += 1
        elif text[i] == "/" and not _divides(text, start, i) and (end := _regex_end(text, i)) is not None:
            i = end
        elif text[i] in "'\"`":
            quote = text[i]
        else:
            yield i, text[i]
        i += 1


def _literal_call_end(text, opening):
    braces = 0
    for i, char, depth in _paren_depths(code_chars(text, opening)):
        if char == ")" and depth == 0:
            return i + 1
        elif char == "{":
            braces += 1
        elif char == "}":
            braces -= 1
            if braces < 0:
                return False
    return None


def cut_cases(text):
    skipped = _go_skipped(text)
    lines, def_ends = text.splitlines(keepends=True), _def_ends(text)
    matches = _outside_go_strings_and_comments(text, skipped)
    if def_ends:
        matches = [m for m in matches
                   if text.count("\n", 0, m.end() - len(m.group().lstrip())) + 1 in def_ends]
    elif def_ends is not None:
        matches = [m for m in matches if m.group(3)]
    found, starts, ends = _spans(text, matches)
    cases = []
    for m, start, end in zip(found, starts, ends, strict=False):
        body = text[start:end]
        span = (def_ends or {}).get(text.count("\n", 0, start) + 1)
        closed = call_end(text, text.rfind("(", start, m.start(3))) if m.group(3) else None
        if m.group(1) and span:
            body = "".join(lines[span[0] - 1:span[1]]).rstrip()
        elif closed:
            body = text[start:closed]
        elif m.group(3):
            raise UnclosedCase("the call of case %s never closes" % unescaped(m.group(3)))
        else:
            ends_at = (b.end() for b in re.finditer("\n}", body) if not _within(skipped, start + b.start()))
            body = body[:next(ends_at, len(body))]
            body = _DECORATORS.sub("", body.rstrip()).rstrip()
        cases.append((m.group(1) or unescaped(m.group(3)), body))
    return cases


def strip_param_suffix(name):
    return re.sub(r"\[.*\]$", "", name)


def cut_prefix(case):
    return case[:-1] if case.endswith("…") else case[:-3] if case.endswith("...") else None


def js_title_pattern(case):
    prefix = cut_prefix(case)
    gap = "(?:(?!\\1).)*"

    def literal(part):
        return re.sub(r"(['\"`])", r"\\\\?\1", re.escape(part))
    if prefix is not None:
        title = "(%s%s)" % (re.escape(prefix), gap)
    else:
        title = "(%s)" % gap.join(literal(part) for part in re.split(r"…|\.\.\.", case))
    return re.compile(CALL + r"(['\"`])" + title + r"\1")


# wrong_test_route.py (owned by an open PR) still imports the old spelling; drop this once it takes the public one.
_js_title_pattern = js_title_pattern


class Source(NamedTuple):
    text: str
    py_file: bool
    go_file: bool


def defined_name(case, source):
    cut = cut_prefix(case)
    if source.go_file and case.startswith("Test"):
        match = re.search(r"func (%s)\(" % re.escape(case), source.text)
    elif source.py_file and case.startswith("test_"):
        pattern = r"def (%s\w*)\(" % re.escape(cut) if cut else r"def (%s)\(" % re.escape(case)
        match = re.search(pattern, source.text)
    else:
        return None
    return match.group(1) if match else None


def live_titles(case, text):
    strings = r"(\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)"
    text = re.sub(strings + r"|/\*.*?\*/|//[^\n]*", lambda m: m.group(1) or "", text, flags=re.S)

    def code(prefix):
        return re.sub(r"\"[^\"]*\"|'[^']*'|`[^`]*`", "", prefix)

    def live(matches):
        return {m.start(): m.group(2) for m in matches
                if "//" not in code(text[text.rfind("\n", 0, m.start()) + 1:m.start()])}
    found = live(js_title_pattern(case).finditer(text))
    found.update((start, title) for start, title in live(_escaped_spellings(case).finditer(text)).items()
                 if _quotes_unescaped(title) == case)
    return [found[start] for start in sorted(found)]


def _escaped_spellings(case):
    """A title pattern matching, among others, every source spelling whose _quotes_unescaped form is case: each
    backslash of case one or two in the source, each quote escaped or not. live_titles keeps only the matches
    whose title unescapes to case exactly."""
    def spelled(char):
        return "\\\\{1,2}" if char == "\\" else "\\\\?" + char if char in "'\"`" else re.escape(char)
    return re.compile(CALL + r"(['\"`])(" + "".join(spelled(char) for char in case) + r")\1")


def defines_helper(name, source):
    escaped = re.escape(name)
    if source.py_file:
        pattern = r"^def %s\(" % escaped
    elif source.go_file:
        pattern = r"^func %s\(" % escaped
    else:
        pattern = (r"^\s*(?:export\s+)?(?:(?:async\s+)?function\s+{0}\("
                   r"|const\s+{0}\s*=\s*(?:async\s+)?(?:function\b|\([^)]*\)\s*=>))").format(escaped)
    return re.search(pattern, source.text, re.M) is not None


def class_defines(text, classes, case):
    """True when the Python source text holds the class chain `classes` (outermost first, nested by
    definition) and its innermost class defines a method named case; False on a source that does not parse."""
    try:
        body = ast.parse(text).body
    except (SyntaxError, ValueError):
        return False
    for name in classes:
        found = [node for node in body if isinstance(node, ast.ClassDef) and node.name == name]
        if not found:
            return False
        body = found[0].body
    return any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == case for node in body)


def pytest_ids(text):
    """The `<class>::…::<name>` of each test function and method the Python source text defines, in file order;
    [] on a source that does not parse."""
    def within(node, classes):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if child.name.startswith("test"):
                    yield "::".join((*classes, child.name))
            elif isinstance(child, ast.ClassDef):
                yield from within(child, (*classes, child.name))
            elif isinstance(child, (ast.stmt, ast.excepthandler)):
                yield from within(child, classes)
    try:
        return list(within(ast.parse(text), ()))
    except (SyntaxError, ValueError):
        return []


def file_defines(path, case, classes=(), any_title=False):
    """True when the test file at path defines case, by the rules wrong-test-route.sh searches with; with
    classes, only a Python test file whose class chain defines case does (class_defines). A JS title must be
    case itself, unless any_title, where any live title case's pattern matches counts: a name cut at … or ...
    then resolves to the longer title it is a prefix of."""
    root, name = os.path.split(path)
    py_file, go_file, js_file = is_test_file(name), is_go_test_file(name), is_js_test_file(name, root)
    if not (py_file or go_file or js_file):
        return False
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    if classes:
        return py_file and class_defines(text, classes, case)
    titles = live_titles(case, text) if js_file else []
    named = any(case in (title, _quotes_unescaped(title)) for title in titles)
    return bool(defined_name(case, Source(text, py_file, go_file)) or (titles if any_title else named))
