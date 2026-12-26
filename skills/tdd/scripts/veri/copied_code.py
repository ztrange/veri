"""copied-code.sh's comparison of a replacement step's added lines with the region it replaces, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import itertools
import os
import re
import sys

import case_reader
import fused_step
import git
import run_dir
import run_pins
from ledger import has_kind, ledger_steps, read_ledger
from next_pending_refactor import refactor_pending

USAGE = "usage: copied-code.sh <n>"
RUN = 5
WHOLE_FILE = 10 ** 9
NEWLINE = "\n"
SPAN = r"(?P<first>\d+)[-–](?P<last>\d+)"
SYMBOL = r"(?P<symbol>\w+(?:\.\w+)*)"
QUOTED_PATH = r"`(?P<path>[^`]+)`"
BARE_PATH = r"(?P<path>\S+)"


def symbol_lines(source, symbol):
    """(first, last) line numbers of <symbol> in Python or, failing that parse, in braces closed at its indent."""
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    try:
        node = ast.parse(source)
    except SyntaxError:
        opening = re.search(r"^([ \t]*)(?:func[ \t]*\([^)]*\)[ \t]*|(?!(?:await|return)\b)"
                            r"[\w*]+[ \t]+)*%s[ \t]*(?=[(={])"
                            r"(?:.*[=(,]\n)*(?:.*?\((?:[^()]|\([^()]*\))*\))?.*\{"
                            % symbol.split(".")[-1], source, re.MULTILINE)
        end = re.compile(".*").match(source, opening.end()).end()
        if source.count("{", opening.start(), end) != source.count("}", opening.start(), end):
            end = re.compile(r"^%s\};?$" % opening[1], re.MULTILINE).search(source, opening.end()).start()
        return source.count(NEWLINE, 0, opening.start()) + 1, source.count(NEWLINE, 0, end) + 1
    for name in symbol.split("."):
        node = next(child for child in ast.walk(node) if isinstance(child, definitions) and child.name == name)
    return node.lineno, node.end_lineno


def region_lines(n, wt):
    region_res = (r"`(?P<path>[^`]+?):" + SPAN + "`",
                  "lines `" + SPAN + "` of " + QUOTED_PATH,
                  r"`(?P<path>[^`]+?)::(?P<symbol>[^`]+)`",
                  "`" + SYMBOL + "` (?:in|of) " + QUOTED_PATH,
                  QUOTED_PATH + "(?:, function)? `" + SYMBOL + "`",
                  BARE_PATH + ":" + SPAN,
                  BARE_PATH + "::" + SYMBOL,
                  SYMBOL + r"\(\) in " + BARE_PATH)
    step = fused_step.open_step(wt, n)
    before = itertools.takewhile(lambda record: record.text != step, ledger_steps(read_ledger(run_dir.ledger(wt, n))))
    surrounds = [record.text for record in before if has_kind(record.text, "⟦phases: seam,surround⟧")]
    if not has_kind(step, "⟦replacement⟧") or not surrounds:
        raise ValueError("no region to compare with for step: %s" % step)
    surround = surrounds[-1]
    base = run_pins.branch_base(n, run_dir.main_tree_from_files(wt))
    try:
        named = next(filter(None, (re.search(pattern, surround) for pattern in region_res))).groupdict()
        source = git.out("show", "%s:%s" % (base, named["path"]), cwd=wt)
        lines = source.split(NEWLINE)
        if "symbol" in named:
            first, last = symbol_lines(source, named["symbol"])
        else:
            first, last = int(named["first"]), int(named["last"])
            if last > len(lines):
                raise IndexError("line %d is past the file's end" % last)
    except Exception as error:
        raise ValueError("no region at the branch base for step: %s" % surround) from error
    return lines[first - 1:last]


def step_base(n, wt):
    """The commit the open step's change is read from: before its green tick once that is committed, else HEAD."""
    step = fused_step.first_step(wt, n, refactor_pending)
    if step:
        tick = git.out("log", "-1", "--format=%H", "-S- [x] " + step, cwd=wt)
        return tick + "^"
    return "HEAD"


def added_blocks(start, body):
    """(first line number, lines) of each block of added lines in one hunk body starting at line <start>."""
    new = (line for line in body.split(NEWLINE) if not line.startswith(("-", "\\")))
    for taken, block in itertools.groupby(enumerate(new, start),
                                          lambda at: at[1].startswith("+") or not at[1][1:].strip()):
        if taken:
            block = list(block)
            yield block[0][0], [line[1:] for _, line in block]


def added_hunks(wt, base):
    """(path, first line number, lines) of each block of lines added since <base>, uncommitted ones included."""
    hunk_re = re.compile(r"^@@ -\S+ \+(\d+)\S* @@.*\n((?:[^@].*\n?)*)", re.MULTILINE)
    for path in filter(None, git.out("diff", "--name-only", "-z", base, cwd=wt).split("\0")):
        diff = git.out("diff", "-U%d" % WHOLE_FILE, base, "--", path, cwd=wt, errors="replace")
        for start, body in hunk_re.findall(diff):
            for first, lines in added_blocks(int(start), body):
                yield path, first, lines
    for path in filter(None, git.out("ls-files", "-z", "--others", "--exclude-standard").split("\0")):
        with open(path, errors="replace") as new:
            yield path, 1, new.read().split(NEWLINE)


def run_length(region, added):
    """How many of the leading added lines stand consecutively somewhere in the region."""
    return max(len(os.path.commonprefix([region[i:], added])) for i in range(len(region)))


def hunk_runs(region, added):
    """(offset in <added>, lines) of each run of RUN or more stripped region lines in one block of added lines."""
    kept = [(index, line.strip()) for index, line in enumerate(added) if line.strip()]
    at = 0
    while at < len(kept):
        size = run_length(region, [text for _, text in kept[at:]])
        if size >= RUN:
            first, last = kept[at][0], kept[at + size - 1][0]
            yield first, added[first:last + 1]
            at += size
        else:
            at += 1


def copied_runs(wt, base, region):
    """(path, first line number, lines) of each run of RUN or more region lines added since <base>."""
    region = [line.strip() for line in region if line.strip()]
    for path, start, added in added_hunks(wt, base):
        if case_reader.is_test_path(path):
            continue
        for first, lines in hunk_runs(region, added):
            yield path, start + first, lines


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    wt, n = ".", argv[0]
    code = 3
    for path, first, lines in copied_runs(wt, step_base(n, wt), region_lines(n, wt)):
        print("%s:%d-%d" % (path, first, first + len(lines) - 1), *lines, sep=NEWLINE)
        code = 1
    return code


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
