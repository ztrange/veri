"""build-verify-prompt.sh's diff of the earlier frozen cases the uncommitted tree changes."""
import ast
import collections
import difflib
import re

import case_history
import case_identity
import case_reader
import frozen_record
import run_dir
import tunables
from tests_frozen_rerecord import earlier_records

_Frozen = collections.namedtuple("_Frozen", "rev body text")


def _frozen(name, case, digest):
    for rev in reversed(case_history.revisions(name)):
        text = case_history.text_at(rev, name, quiet=True)
        body = dict(case_reader.cut_cases(text)).get(case)
        if body is not None and frozen_record.body_digest(body) == digest:
            return _Frozen(rev, body, text)
    return None


def _setup(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ""
    nodes = [node for node in tree.body if isinstance(node, ast.Assign)]
    nodes += [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
              and (node.name.startswith("setup") or any("fixture" in ast.unparse(d) for d in node.decorator_list))]
    lines = text.splitlines()
    return "\n".join("\n".join(lines[min(d.lineno for d in [node, *getattr(node, "decorator_list", [])]) - 1:
                                      node.end_lineno]) for node in nodes)


def _used(text, body):
    helpers = case_identity.helpers_in(text, body + "(".join(["", *re.findall(r"\w+", body), ""]))
    return helpers + "\n" + _setup(text)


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
    diff = _diff(old_body, body, name) + _diff(_used(old_text, old_body), _used(text, body), name)
    old_reach, reach = old_body + _used(old_text, old_body), body + _used(text, body)
    for path in _helper_paths(name, text):
        diff += _diff(_used(case_history.text_at(rev, path, quiet=True), old_reach),
                      _used(case_identity._tree_text(path), reach), path)
    return diff


def _record_diff(name, case, digest):
    text = case_identity._tree_text(name)
    now = [b for c, b in case_reader.cut_cases(text) if c == case]
    frozen = _frozen(name, case, digest)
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


def section(step, phase):
    lines = []
    shown = []
    for ledger in (run_dir.ledger("", tunables.read("VERI_ISSUE")), ".tdd/ledger.md"):
        try:
            with open(ledger, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            break
        except OSError:
            continue
    parts = []
    for _, _, held in earlier_records(lines, step):
        records = [r for r in map(frozen_record.body_record, held) if r]
        for name, case, digest in records:
            changed = _record_diff(name, case, digest)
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
