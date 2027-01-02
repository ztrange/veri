"""The helper a frozen case calls, looked for in the files it may have moved to.

Interface (each reads the tree's files and asks case_history):
  helper_digests_moved(name, text, body)  per case_history revision of `name`: helper_digest over `text` plus each
                                          helper that revision held whose own lines, without what followed them,
                                          a file of the tree still holds as a whole helper, `text` first.
                                          Reads the tree's files; asks case_history.
  helper_unheld(frozen, case_text)        True when a helper that the case of `case_text` (the CaseText of the file it
                                          is in now) calls has left the tree's `name`, and the case no longer reaches it
                                          as `name` last had it, `name` being that of the FrozenHelper
                                          `frozen`. It reaches it when a file of the tree still holds it so and no
                                          file of the case's language has gained another definition of that name
                                          since its `frozen_at`; no import line is read. Only the revisions of `name`
                                          from `frozen_at` on count, from the oldest whose helpers give the digest
                                          `recorded`; False when none does. Reads the tree's files; asks case_history.

Error modes: nothing is caught; case_reader's UnclosedCase and the OSError of a file or case_history reach the caller.
"""
import ast
import dataclasses
import os
import re

import case_history
from case_identity import (
    assertion_lines,
    called_helpers,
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


_DEFINITION = r"\b(?:(?:function|func|def)\s+(?:\([^)]*\)\s*)?|(?:const|let|var)\s+)(%s)\b"
_JS_SUFFIX = re.compile(r"\.[cm]?[jt]sx?$")


def _language(path):
    return ".js" if _JS_SUFFIX.search(path) else os.path.splitext(path)[1]


def _definitions(text, helper):
    return [_helper_block(text, at.start()) for at in re.finditer(_DEFINITION % helper, text)]


def _files_defining(helper, language):
    return [path for path in dict.fromkeys(_paths_holding(helper))
            if _language(path) == language and _definitions(tree_text(path), helper)]


def _reaches(case_text, block, frozen_at):
    helper = re.search(_DEFINITION % r"\w+", block).group(1)
    return any(_files_holding(block)) and not any(
        other != block and not _holds(case_history.text_at(frozen_at, path, quiet=True), other)
        for path in _files_defining(helper, _language(case_text.name))
        for other in _definitions(tree_text(path), helper))


@dataclasses.dataclass(frozen=True)
class FrozenHelper:
    """The helpers digest `recorded` of a case of `name`, frozen at the revision `frozen_at`."""
    name: str
    recorded: str
    frozen_at: str


def helper_unheld(frozen, case_text):
    name, recorded, frozen_at = frozen.name, frozen.recorded, frozen.frozen_at
    body = case_text.body
    since = case_history.revisions(name, since=frozen_at)
    states = since + [frozen_at] if since else ["HEAD"]
    as_frozen = [k for k, rev in enumerate(states) if recorded in _helper_digests_at(rev, name, body)]
    now = tree_text(name)
    texts = [now] + [case_history.text_at(rev, name, quiet=True) for rev in states[:max(as_frozen, default=-1) + 1]]
    for definition in walk(texts, body):
        source = next(text for text in texts if definition in text)
        if source != now and not _reaches(case_text, _helper_block(source, source.index(definition)), frozen_at):
            return True
    return False


def _helper_digests_at(rev, name, body):
    return (helper_digest(case_history.text_at(rev, name, quiet=True), body),
            body_digest("\n".join(sorted(assertion_lines(called_helpers(rev, name, body))))))
