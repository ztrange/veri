"""When a case in the current tree is "the same case" as one a frozen record names,
and the digest of the helpers it calls.

"The same case" is decided by the record's body digest, never by position: a case is the one recorded when
its body (or one of its `parents[N]` root-lookup variants, for a file that moved to another depth) hashes to
a recorded digest. A case missing under its recorded name is the same case when it was only renamed (its
text unchanged but for the name, read off the file's history), and a file missing under its recorded name is
the same file when a visible copy elsewhere in the tree holds the case. The assertions a case leans on in
the helpers it calls are part of its identity: `helper_digest` is the digest of those assertion lines.

Interface (a function says what it touches: text only, the tree's files, or case_history):
  squeezed(text)                          `text` with every run of whitespace dropped. Text only.
  assertion_lines(body)                   the squeezed lines of `body` that start (after indentation) with
                                          assert, expect(, t.Fatal, t.Error, t.Fail or require. Text only.
  assertion_statements(body)              each of those lines with the lines its statement continues on (a Python
                                          statement's own extent; for JS and Go, while a bracket, a literal, an
                                          operator or a `.` chain runs on), comments included; squeezed. Text only.
  checked_lines(body)                     assertion_lines(body), but a t.Fatal or t.Error line whose previous non-blank
                                          line is an `if <cond> {` guard is that guard, squeezed, then the call's name
                                          (its text before the first `(`), message dropped: a changed condition changes
                                          the line, a reworded message does not. An unguarded line stays whole.
                                          Text only.
  bodies_of(text, case)                   every body of the cases named `case` in test source `text`, in file
                                          order; [] when none. Text only; UnclosedCase from case_reader.cut_cases
                                          when a JS call never closes.
  helpers_in(text, body)                  the definitions in `text` (python def, Go func, JS function or arrow
                                          const) that `body` calls by name, directly or through another such
                                          helper, each once by name, so a recursive helper or a pair calling each
                                          other ends the walk (#4642). Each runs from its head to the next
                                          column-0 definition keyword, cut at the first case head after its own
                                          lines, so a case added below it, in a describe or a test class, changes
                                          nothing (#4868). A python `test*` def and a Go `Test*` func are never
                                          helpers. "" when none. Text only.
  helper_digest(text, body)               the body digest of the sorted assertion lines of helpers_in. Text only.
  root_variants(body)                     `body`, then `body` with each `parents[N]` rewritten to depth 0..9. Text only.
  as_recorded(body, digests)              the first of root_variants(body) whose digest is in `digests`, else
                                          `body`. Text only.

  path_holding(case, digests, only=None) the first file under the current directory
                                          (hidden directories skipped; only the
                                          basename `only` when given) one of whose `case` bodies, or a root variant of
                                          one, hashes into `digests`, as os.walk spells it ("./tests/x.py"); None when
                                          none does. Reads the tree's files; OSError when one cannot be opened.
  moved_path(name, case, digests)         `name` while that file holds a body of `case`, whatever its digest (a case
                                          changed in place is judged there, never at a copy elsewhere); else the
                                          path_holding of a file of the same basename, else of any file, else `name`.
                                          Reads the tree's files; UnclosedCase from case_reader when `name` cannot be
                                          cut.

  Recorded(name, case, digest)            a recorded case: its file, name and body digest.
  renamed_to(recorded, text, consumed)    the case of `text` that is `recorded.case` of file `recorded.name` but for
                                          its name: the case_history revision (newest first) that held it at
                                          `recorded.digest` is compared with `text` by renamed_case, skipping names
                                          that revision held and names in `consumed`; the answer is added to
                                          `consumed`. None when no revision held that body or no case of `text` fits.
                                          Asks case_history.
  changed_by_refactor(name, case)         True when the newest commit that changed `case` in `name` has a subject
                                          starting "refactor:". False when `case` is not at HEAD, was never changed,
                                          or the history cannot be read (OSError). Asks case_history.
  called_helpers(rev, name, body)
                                          helpers_in of the file `name` at `rev` (read quietly), then, for a Go
                                          `_test.go` file only, of every other `_test.go` file in its directory at
                                          `rev` (one package, one namespace), each name taken once, the case's own file
                                          first. A Python or JS case never reads a sibling test file: its helper may be
                                          imported from anywhere, and a sibling's same-named one is not it. "" when git
                                          can show none of them. Asks case_history.
  tree_text(path)                         the text of the tree's file `path`; "" when it cannot be read. Reads it.
  helper_digest_beside(name, text, body)
                                          helper_digest over `text` (the file `name`) plus, for a Go `_test.go` file,
                                          the tree's other `_test.go` files in its directory, each name taken once,
                                          `text` first: the digest called_helpers' definitions give. Reads the tree's
                                          files; a sibling that cannot be read adds nothing.
  helper_digest_imported(name, text, body)
                                          helper_digest over `text` (the file `name`) plus the files beside it that it
                                          names in a `from <module> import` line, each helper name taken once, `text`
                                          first. Reads the tree's files; one that cannot be read adds nothing.
  helper_digests_moved(name, text, body)  per case_history revision of `name`: helper_digest over `text` plus each
                                          helper that revision held whose own lines, without what followed them,
                                          a file of the tree still holds as a whole helper, `text` first.
                                          Reads the tree's files; asks case_history.
  helper_unheld(name, body, recorded, frozen_at)
                                          True when a helper `body` calls has left the tree's `name` and no file of the
                                          tree holds it as `name` last had it. Only the revisions of `name` from
                                          `frozen_at` on count, from the oldest whose helpers give the digest
                                          `recorded`; False when none does. Reads the tree's files; asks case_history.

Error modes: only changed_by_refactor catches anything (OSError from case_history, answered False). The rest let
case_reader's UnclosedCase, a file's OSError and case_history's OSError through to the caller, who decides.
"""
import ast
import collections
import os
import re

import case_history
import renamed_case
from case_reader import CASE_HEAD, code_chars, cut_cases
from frozen_record import body_digest


def squeezed(text):
    return re.sub(r"\s+", "", text)


_ASSERTION_STARTS = ("assert", "expect(", "t.Fatal", "t.Error", "t.Fail", "require.")


def assertion_lines(body):
    return [squeezed(line) for line in body.splitlines() if line.lstrip().startswith(_ASSERTION_STARTS)]


def assertion_statements(body):
    lines, python_ends = body.split("\n"), _python_statement_ends(body)
    for k, line in enumerate(lines):
        if line.lstrip().startswith(_ASSERTION_STARTS):
            if python_ends is None:
                end = k + 1 + _continuation_lines("\n".join(lines[k:]))
            else:
                end = python_ends.get(k, k + 1)
            yield squeezed("\n".join(lines[k:end]))


def _python_statement_ends(body):
    """{index of a statement's first line: index after its last} of a Python `body`; None when it is not Python."""
    try:
        tree = ast.parse(("if 1:\n" if body[:1].isspace() else "\n") + body)
    except (SyntaxError, ValueError):
        return None
    ends = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            first = node.lineno - 2
            ends[first] = max(node.end_lineno - 1, ends.get(first, 0))
    return ends


def _continuation_lines(text):
    """How many lines after its first the JS or Go statement opening `text` runs on: while a bracket or a literal is
    open, a line ends in an operator, or the next code starts with `.` or `?`."""
    depth, last, end = 0, "", None
    for i, char in code_chars(text, 0):
        if end is not None and not char.isspace():
            if char not in ".?":
                break
            end = None
        depth += (char in "([{") - (char in ")]}")
        if char == "\n" and end is None and depth <= 0 and last not in tuple(".,+-*/%&|=<>?:"):
            end = i
        last = last if char.isspace() else char
    return text.count("\n", 0, end)


def checked_lines(body):
    lines, guard = [], ""
    for line in body.splitlines():
        text = line.strip()
        if not text:
            continue
        if text.startswith(_ASSERTION_STARTS):
            guarded = guard and text.startswith(("t.Fatal", "t.Error"))
            lines.append(guard + squeezed(text).split("(")[0] if guarded else squeezed(text))
        guard = squeezed(text) if re.match(r"if\s.*\{$", text) else ""
    return lines


def bodies_of(text, case):
    return [b for c, b in cut_cases(text) if c == case]


_HELPER_NAME = (r"^(?:[ \t]*(?=function\b))?(?:(?:function|func|def)\s+(?:\([^)]*\)\s*)?(\w+)"
                r"|const\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)(?:\s*:\s*[^=\n]+?)?|\w+)\s*=>)")


def _named_helpers(text, body):
    """(name, definition) of each helper in `text` that `body` calls, in file order."""
    helpers = []
    rest = re.compile(r"(?:(?!(?:function|func|def|const)\b).*\n?)*")
    for head in re.finditer(_HELPER_NAME + r"[^\n]*\n", text, re.M):
        definition = _scoped(head.group() + rest.match(text, head.end()).group())
        name = head.group(1) or head.group(2)
        keyword = definition.split(None, 1)[0]
        collected = (keyword == "def" and name.startswith("test")) or (keyword == "func" and name.startswith("Test"))
        if not collected and re.search(r"\b%s\(" % name, body):
            helpers.append((name, definition))
    return helpers


def _scoped(definition):
    """`definition` cut at the first case head after its own lines (#4868): a helper above a describe or a test
    class otherwise runs on through every sibling case, so adding one would change the helper digest."""
    own = _own_lines(definition)
    case = CASE_HEAD.search(definition, len(own))
    return definition[:case.start()] if case else definition


def _own_lines(definition):
    """`definition` cut at its first non-blank line indented no deeper than its head: a Python def ends at its
    dedent, though _named_helpers' definition runs on to the next column-0 def, past any class between."""
    lines = definition.split("\n")
    head = len(lines[0]) - len(lines[0].lstrip())
    for k, line in enumerate(lines[1:], 1):
        if line and len(line) - len(line.lstrip()) <= head:
            return "\n".join(lines[:k])
    return definition


def _walk(texts, body):
    """The definitions of every helper `body` calls in `texts`, directly or through another helper it calls: each
    helper once, by name (a visited set, so a helper that calls itself or a pair calling each other ends the walk)."""
    seen, found, pending = set(), [], [body]
    while pending:
        calling = pending.pop()
        for text in texts:
            for name, definition in _named_helpers(text, calling):
                if name not in seen:
                    seen.add(name)
                    found.append(definition)
                    pending.append(_own_lines(definition))
    return found


def helpers_in(text, body):
    return "\n".join(_walk([text], body))


def helper_digest(text, body):
    return body_digest("\n".join(sorted(assertion_lines(helpers_in(text, body)))))


def root_variants(body):
    yield body
    for k in range(10):
        yield re.sub(r"parents\[\d+\]", "parents[%d]" % k, body)


def as_recorded(body, digests):
    return next((v for v in root_variants(body) if body_digest(v) in digests), body)


def _text_holds(text, case, digests):
    return any(body_digest(v) in digests for body in bodies_of(text, case) for v in root_variants(body))


def path_holding(case, digests, only=None):
    for top, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for file in files:
            if only is not None and file != only:
                continue
            path = os.path.join(top, file)
            with open(path, encoding="utf-8", errors="replace") as handle:
                if _text_holds(handle.read(), case, digests):
                    return path
    return None


def _has_case(path, case):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return False
    return bool(bodies_of(text, case))


def moved_path(name, case, digests):
    if _has_case(name, case):
        return name
    return (
        path_holding(case, digests, only=os.path.basename(name))
        or path_holding(case, digests)
        or name
    )


Recorded = collections.namedtuple("Recorded", "name case digest")


def renamed_to(recorded, text, consumed):
    name, case, digest = recorded
    for rev in case_history.revisions(name):
        held = case_history.cases_at(rev, name)
        if case in held and body_digest(held[case]) == digest:
            other = renamed_case.renamed_to(case, case_history.text_at(rev, name), text, set(held) | consumed)
            if other:
                consumed.add(other)
            return other
    return None


def changed_by_refactor(name, case):
    try:
        if case not in case_history.cases_at("HEAD", name):
            return False
        revs = case_history.revisions(name)
        history = [case_history.cases_at(rev, name).get(case) for rev in revs]
    except OSError:
        return False
    for rev, now, before in zip(revs, history, history[1:], strict=False):
        if now != before:
            return case_history.subject(rev).startswith("refactor:")
    return False


def _go_siblings(name, paths):
    if not name.endswith("_test.go"):
        return []
    return [path for path in paths if path != os.path.normpath(name) and path.endswith("_test.go")]


def _first_named(texts, body):
    return "\n".join(_walk(texts, body))


def called_helpers(rev, name, body):
    siblings = _go_siblings(name, case_history.paths_at(rev, os.path.dirname(name)))
    texts = [case_history.text_at(rev, path, quiet=True) for path in [name] + siblings]
    return _first_named(texts, body)


def tree_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def helper_digest_beside(name, text, body):
    directory = os.path.dirname(name)
    listed = sorted(os.path.normpath(os.path.join(directory, f)) for f in os.listdir(directory or "."))
    siblings = _go_siblings(os.path.normpath(name), listed)
    helpers = _first_named([text] + [tree_text(path) for path in siblings], body)
    return body_digest("\n".join(sorted(assertion_lines(helpers))))


def helper_digest_imported(name, text, body):
    modules = re.findall(r"from (\w+) import ", text)
    texts = [text] + [tree_text(os.path.join(os.path.dirname(name), module + ".py")) for module in modules]
    return body_digest("\n".join(sorted(assertion_lines(_first_named(texts, body)))))


def _helper_block(text, start):
    """The whole lines of the one helper whose head is at `start` of `text`, nothing that follows it; the rest of
    `text` when a Python `text` does not parse."""
    rest = text[start:]
    lines = rest.split("\n")
    if rest.startswith("def"):
        return "\n".join(lines[:_python_def_lines(text, text.count("\n", 0, start) + 1)])
    end = 1 + _continuation_lines(rest)
    after = "\n".join(lines[end:])
    if after.lstrip().startswith("{"):
        opening = len(after) - len(after.lstrip())
        end += after.count("\n", 0, opening) + 1 + _continuation_lines(after[opening:])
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


def _held_in_a_file(block):
    for path in _paths_holding(block.split("\n")[0]):
        text = tree_text(path)
        if any(_helper_block(text, at.start()) == block for at in re.finditer(re.escape(block), text)):
            return True
    return False


def helper_digests_moved(name, text, body):
    for rev in case_history.revisions(name):
        earlier = case_history.text_at(rev, name)
        held = [definition for definition in _walk([earlier], body)
                if _held_in_a_file(_helper_block(earlier, earlier.index(definition)))]
        yield body_digest("\n".join(sorted(assertion_lines(_first_named([text] + held, body)))))


def helper_unheld(name, body, recorded, frozen_at):
    since = case_history.revisions(name, since=frozen_at)
    states = since + [frozen_at] if since else ["HEAD"]
    as_frozen = [k for k, rev in enumerate(states) if recorded in _helper_digests_at(rev, name, body)]
    now = tree_text(name)
    texts = [now] + [case_history.text_at(rev, name, quiet=True) for rev in states[:max(as_frozen, default=-1) + 1]]
    for definition in _walk(texts, body):
        source = next(text for text in texts if definition in text)
        if source != now and not _held_in_a_file(_helper_block(source, source.index(definition))):
            return True
    return False


def _helper_digests_at(rev, name, body):
    return (helper_digest(case_history.text_at(rev, name, quiet=True), body),
            body_digest("\n".join(sorted(assertion_lines(called_helpers(rev, name, body))))))
