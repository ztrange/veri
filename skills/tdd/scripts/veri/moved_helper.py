"""The helper a frozen case calls, looked for in the files it may have moved to.

Interface (each reads the tree's files and asks case_history):
  helper_digests_moved(name, text, body)  per case_history revision of `name`: helper_digest over `text` plus each
                                          helper that revision held whose own lines, without what followed them,
                                          a file of the tree still holds as a whole helper, `text` first.
                                          Reads the tree's files; asks case_history.
  helper_unheld(frozen, case_text)        True when a helper that the case of `case_text` (the CaseText of the file it
                                          is in now) calls has left the tree's `name`, and the case no longer reaches it
                                          as `name` last had it, `name` being that of the FrozenHelper
                                          `frozen`. It reaches it when the helper has a recognised definition, a file
                                          of the tree still holds it so and no file of the case's language has gained
                                          another definition of that name since `frozen_at`, a file renamed since
                                          gaining none it held under its old path; no import line is read.
                                          Only the revisions of `name` from `frozen_at` on count, back to the oldest
                                          whose helpers give the digest `recorded`, all of them when none does. Reads
                                          the tree's files; asks case_history.

Error modes: nothing is caught; case_reader's UnclosedCase and the OSError of a file or case_history reach the caller.
"""
import ast
import collections
import dataclasses
import os
import re

import case_history
from case_identity import (
    assertion_lines,
    continuation_lines,
    first_named,
    helper_digest,
    tree_text,
    walk,
)
from frozen_record import body_digest


def _helper_block(text, start):
    """The whole lines of the one helper whose head is at `start` of `text`, nothing that follows it; the rest of
    `text` when a Python `text` does not parse."""
    rest = text[start:]
    lines = rest.split("\n")
    if rest.startswith("def"):
        return "\n".join(lines[:_python_def_lines(text, text.count("\n", 0, start) + 1)])
    end = 1 + continuation_lines(rest)
    after = "\n".join(lines[end:])
    if after.lstrip().startswith("{"):
        opening = len(after) - len(after.lstrip())
        end += after.count("\n", 0, opening) + 1 + continuation_lines(after[opening:])
    return "\n".join(lines[:end])


def _python_def_lines(text, first):
    """How many lines the def on line `first` of `text` spans; None when `text` does not parse or has none there."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    return next((node.end_lineno - first + 1 for node in ast.walk(tree)
                 if isinstance(node, ast.FunctionDef) and node.lineno == first), None)


def _paths_holding(line):
    yield from case_history.paths_holding("HEAD", line)
    yield from case_history.changed_files()


def _holds(text, block):
    return any(_helper_block(text, at.start()) == block for at in re.finditer(re.escape(block), text))


def _files_holding(block):
    return (path for path in _paths_holding(block.split("\n")[0]) if _holds(tree_text(path), block))


def helper_digests_moved(name, text, body):
    for rev in case_history.revisions(name):
        earlier = case_history.text_at(rev, name)
        held = [definition for definition in walk([earlier], body)
                if any(_files_holding(_helper_block(earlier, earlier.index(definition))))]
        yield body_digest("\n".join(sorted(assertion_lines(first_named([text] + held, body)))))


_UNNESTED = r"""[^()"'`]|"[^"]*"|'[^']*'|`[^`]*`"""
_PARAMETERS = r"\((?:%s|\((?:%s|\((?:%s)*\))*\))*\)" % ((_UNNESTED,) * 3)
_ARROW = r"(?:async\b\s*)?(?:[\w$]+|(?:<[^()]*>\s*)?" + _PARAMETERS + r"(?:\s*:[^=]*)?)\s*=>"
_ASSIGNED_FUNCTION = r"\w+\s*(?::(?:=>|[^=\n])*)?=\s*(?:(?:async\s+)?function\b|" + _ARROW + ")"
_DEFINITION = (r"\b(?:(?:function|func|def)\s+(?:\([^)]*\)\s*)?|(?:const|let|var)\s+(?=" + _ASSIGNED_FUNCTION
               + r"))(%s)\b")


def _language(path):
    js_suffix = re.compile(r"\.[cm]?[jt]sx?$")
    return ".js" if js_suffix.search(path) else os.path.splitext(path)[1]


def _definitions(text, helper):
    return [_helper_block(text, at.start()) for at in re.finditer(_DEFINITION % helper, text)]


def _files_defining(helper, language):
    return [path for path in dict.fromkeys(_paths_holding(helper))
            if _language(path) == language and _definitions(tree_text(path), helper)]


def _mostly_same(before, after):
    """True when `before` and `after` share more than half the lines of the longer one."""
    old, new = before.splitlines(), after.splitlines()
    return 2 * sum((collections.Counter(old) & collections.Counter(new)).values()) > max(len(old), len(new))


def _gained(definition, helper, paths, frozen_at):
    """True when one of `paths`, the files holding `definition` of `helper` now, held it at `frozen_at` neither itself
    nor as the file it was renamed from; a file gone since accounts for one renamed file."""
    before = {path: case_history.text_at(frozen_at, path, quiet=True) for path in paths}
    new = [path for path in paths if definition not in _definitions(before[path], helper)]
    if not new:
        return False
    gone = [text for text in (case_history.text_at(frozen_at, path, quiet=True)
                              for path in case_history.paths_holding(frozen_at, helper) if not os.path.exists(path))
            if definition in _definitions(text, helper)]
    return len(new) > len(gone) or any(
        before[path] or not any(_mostly_same(text, tree_text(path)) for text in gone) for path in new)


def _reaches(case_text, block, frozen_at):
    unindented = block.lstrip()
    head = re.match(_DEFINITION % r"\w+", unindented)
    if not head or not any(_files_holding(block)):
        return False
    helper = head.group(1)
    holders = {}
    for path in _files_defining(helper, _language(case_text.name)):
        for definition in set(_definitions(tree_text(path), helper)) - {unindented}:
            holders.setdefault(definition, []).append(path)
    return not any(_gained(definition, helper, paths, frozen_at) for definition, paths in holders.items())


@dataclasses.dataclass(frozen=True)
class FrozenHelper:
    """The helpers digest `recorded` of a case of `name`, frozen at the revision `frozen_at`."""
    name: str
    recorded: str
    frozen_at: str


def helper_unheld(frozen, case_text):
    name, frozen_at = frozen.name, frozen.frozen_at
    body = case_text.body
    since = case_history.revisions(name, since=frozen_at)
    states = since + [frozen_at] if since else ["HEAD"]
    now = tree_text(name)
    earlier = [case_history.text_at(rev, name, quiet=True) for rev in states]
    as_recorded = [k for k, text in enumerate(earlier) if helper_digest(text, body) == frozen.recorded]
    texts = [now] + earlier[:max(as_recorded, default=len(earlier)) + 1]
    for definition in walk(texts, body):
        source = next(text for text in texts if definition in text)
        if source != now and not _reaches(case_text, _helper_block(source, source.index(definition)), frozen_at):
            return True
    return False
