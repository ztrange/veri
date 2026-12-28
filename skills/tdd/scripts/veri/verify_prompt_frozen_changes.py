"""build-verify-prompt.sh's diff of the earlier frozen cases the uncommitted tree changes."""
import ast
import collections
import difflib
import os
import re

import case_history
import case_identity
import case_reader
import frozen_record
import moved_case
import run_dir
import tunables
from tests_frozen_rerecord import earlier_records

_Frozen = collections.namedtuple("_Frozen", "rev body text")
_Record = collections.namedtuple("_Record", "name case digest")
_Definition = collections.namedtuple("_Definition", "names source implicit setup")
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _frozen(record, tip=None):
    revs = case_history.revisions_of(tip, record.name) if tip else case_history.revisions(record.name)
    for rev in reversed(revs):
        text = case_history.text_at(rev, record.name, quiet=True)
        body = dict(case_reader.cut_cases(text)).get(record.case)
        if body is not None and frozen_record.body_digest(body) == record.digest:
            return _Frozen(rev, body, text)
    return None


def _source(node, lines):
    first = min(d.lineno for d in [node, *getattr(node, "decorator_list", [])])
    return "\n".join(lines[first - 1:node.end_lineno])


def _statement(node, lines):
    assigned = isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
    holders = (node.targets if isinstance(node, ast.Assign) else [node.target]) if assigned else [node]
    names = {n.id for holder in holders for n in ast.walk(holder) if isinstance(n, ast.Name)}
    implicit = any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id.startswith("pytest")
                   for n in ast.walk(node))
    return _Definition(names, _source(node, lines), implicit, True)


def _function(node, lines):
    marks = " ".join(ast.unparse(d) for d in node.decorator_list)
    implicit = node.name.lower().startswith(("setup", "pytest_")) or "autouse=True" in marks
    names = set() if node.name.startswith("test") else {node.name, *re.findall(r"\bname='(\w+)'", marks)}
    return _Definition(names, _source(node, lines), implicit, implicit or "fixture" in marks)


def _class(node, lines):
    cases = {n.name for n in ast.walk(node) if isinstance(n, _FUNCTIONS) and n.name.startswith("test")}
    values = [n for n in node.body if not isinstance(n, (*_FUNCTIONS, ast.ClassDef))]
    around = [*node.decorator_list, *node.bases, *values]
    return [_Definition({node.name}, _source(node, lines), False, False),
            _Definition(cases, "\n".join(map(ast.unparse, around)), False, False)]


def _js_value(text, declared):
    depth, deeper = 0, re.compile((declared.group(1) or "") + r"[ \t\]})]")
    for i, char in case_reader.code_chars(text, declared.end()):
        depth += (char in "([{") - (char in ")]}")
        if char == "\n" and depth <= 0 and not deeper.match(text, i + 1):
            return text[declared.start():i]
    return text[declared.start():]


def _js_definitions(text):
    hooks = [_Definition(set(), text[m.start():case_reader.call_end(text, m.end() - 1)], True, True)
             for m in re.finditer(r"^[ \t]*before(?:Each|All)\(", text, re.M)]
    values = re.finditer(r"^(?:let|var|([ \t]*)(?:export\s+)?const)\s+(\w+)", text, re.M)
    return hooks + [_Definition({m.group(2)}, _js_value(text, m), False, True) for m in values]


def _definitions(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return _js_definitions(text)
    lines = text.splitlines()
    found = [_statement(node, lines) for node in tree.body
             if not isinstance(node, (*_FUNCTIONS, ast.ClassDef, ast.Import, ast.ImportFrom))]
    for node in ast.walk(tree):
        if isinstance(node, _FUNCTIONS):
            found.append(_function(node, lines))
        elif isinstance(node, ast.ClassDef):
            found += _class(node, lines)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            found += [_Definition({a.asname}, a.name, False, False) for a in node.names if a.asname]
    return found


def _reached(definition, words):
    return definition.implicit or not definition.names.isdisjoint(words)


def _reach(body, texts):
    words = set(re.findall(r"\w+", body))
    pending = [definition for text in texts for definition in _definitions(text)]
    while reached := [d for d in pending if _reached(d, words)]:
        pending = [d for d in pending if not _reached(d, words)]
        words.update(word for d in reached for word in re.findall(r"\w+", d.source))
    return words


def _used(text, words):
    helpers = case_identity.helpers_in(text, "(".join(["", *sorted(words), ""]))
    return "\n".join([helpers, *(d.source for d in _definitions(text) if d.setup and _reached(d, words))])


def _diff(old, new, name):
    return list(difflib.unified_diff(old.splitlines(), new.splitlines(), "frozen/" + name, name, lineterm=""))


def _renamed(frozen, text):
    kept = collections.Counter(case_identity.assertion_lines(frozen.body))
    held = dict(case_reader.cut_cases(frozen.text))
    added = ((c, b) for c, b in case_reader.cut_cases(text) if c not in held)
    return next(((c, b) for c, b in added
                 if kept and not kept - collections.Counter(case_identity.assertion_lines(b))), ("", ""))


def _imported(text):
    found = re.findall(r"(?:from\s+\.*([\w.]*)\s+)?\bimport\s+(\((?:#.*|[^)])*\)|(?:.*\\\n)*.*)", text)
    return dict.fromkeys(m for module, names in found for name in re.findall(r"\w+(?:\.\w+)*", names)
                         for m in (module, name, (module + "." + name).lstrip(".")))


def _helper_paths(name, text):
    folders = name.split("/")[:-1]
    helpers = ["conftest.py", *(m.replace(".", "/") + ".py" for m in _imported(text))]
    paths = (("/".join([*folders[:depth], helper]), helper)
             for depth in range(len(folders), -1, -1) for helper in helpers)
    return [path for path, helper in paths if helper == "conftest.py" or case_reader.is_test_path(path)]


def _case_diff(frozen, body, text, name):
    rev, old_body, old_text = frozen
    paths = _helper_paths(name, text)
    held = {p for folder in {os.path.dirname(path) for path in paths} for p in case_history.paths_at(rev, folder)}
    old_texts = [old_text, *(case_history.text_at(rev, path, quiet=True) if path in held else "" for path in paths)]
    texts = [text, *map(case_identity.tree_text, paths)]
    old_words, words = _reach(old_body, old_texts), _reach(body, texts)
    diff = _diff(old_body, body, name)
    for path, old, new in zip([name, *paths], old_texts, texts, strict=True):
        diff += _diff(_used(old, old_words), _used(new, words), path)
    return diff


def _record_diff(record):
    name, case, digest = record
    text = case_identity.tree_text(name)
    now = [b for c, b in case_reader.cut_cases(text) if c == case]
    frozen = _frozen(record)
    if frozen is None:
        return None
    title = "%s (%s)" % (case, name)
    if now:
        body = frozen.body if any(frozen_record.body_digest(b) == digest for b in now) else now[0]
        digest = frozen_record.body_digest(body)
        diff = _case_diff(frozen, body, text, name)
    else:
        new_case, new_body = _renamed(frozen, text)
        title += " renamed to " + new_case if new_case else " deleted"
        diff = (_case_diff(frozen, new_body, text, name) if new_case
                else _diff(frozen.body, new_body, name))
    return (title, digest, diff) if diff else None


def _ledger_lines():
    for ledger in (run_dir.ledger("", tunables.read("VERI_ISSUE")), ".tdd/ledger.md"):
        try:
            with open(ledger, encoding="utf-8") as handle:
                return handle.read().splitlines()
        except OSError:
            continue
    return []


class UnheldCase(Exception):
    pass


def _rebased_from():
    try:
        with open(run_dir.issue_file("", tunables.read("VERI_ISSUE"), "-rebased-from"), encoding="utf-8") as handle:
            return handle.read().split()
    except OSError:
        return []


def test_change(test_ids):
    def with_helpers(rev, name, body):
        return "\n".join([body, case_identity.called_helpers(rev, name, body)])

    records = (frozen_record.body_record(line) for _, _, held in earlier_records(_ledger_lines(), "") for line in held)
    digests = {(r[0], r[1]): r[2] for r in records if r}
    parts = []
    for test_id in test_ids:
        name, _, case = test_id.partition("::")
        if (name, case) not in digests:
            raise UnheldCase(test_id)
        record = _Record(name, case, digests[name, case])
        frozen = next(filter(None, (_frozen(record, tip) for tip in [None, *_rebased_from()])), None)
        holder = moved_case.sole_holder(name, case)
        at = holder[0] if holder else name
        now = dict(case_reader.cut_cases(case_history.text_at("HEAD", at))).get(case)
        if frozen is None or (now is None and moved_case.holders(name, case)):
            raise UnheldCase(test_id)
        rev, locked, _ = frozen
        head = "HEAD holds no such case." if now is None else "```\n%s\n```" % with_helpers("HEAD", at, now)
        parts.append("#### %s\n\nLocked body:\n\n```\n%s\n```\n\nBody at HEAD:\n\n%s"
                     % (test_id, with_helpers(rev, name, locked), head))
    return "\n\n".join(parts).encode()


def section(step, phase):
    case_history.kept_answers = {}
    try:
        return _section(step, phase)
    finally:
        case_history.kept_answers = None


def _section(step, phase):
    shown = []
    parts = []
    for _, _, held in earlier_records(_ledger_lines(), step):
        records = [r for r in map(frozen_record.body_record, held) if r]
        for name, case, digest in records:
            changed = _record_diff(_Record(name, case, digest))
            if changed is None:
                continue
            title, digest, diff = changed
            shown.append("%s\t%s\t%s" % (name, case, digest))
            parts.append("#### %s\n\n```diff\n%s\n```" % (title, "\n".join(diff)))
    if not parts:
        return b""
    with open(".tdd/verify-%s-frozen-shown" % phase, "w", encoding="utf-8") as handle:
        handle.write("\n".join(shown) + "\n")
    heading = "### Earlier frozen cases this step changed"
    return ("%s\n\n%s\n" % (heading, "\n\n".join(parts))).encode()
