"""test-quality.sh, run in-process: the test files a run's range touched (files), and the develop-test-quality leaf's
FINDING: lines, checked and recorded (record).

Named quality_findings, not test_quality; in veri's own tree case_reader.is_test_path counts no veri/ module as a
test file either way (#4846).
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import subprocess
import sys

import detect_test_command
import entry
from case_reader import file_defines, is_test_path, strip_param_suffix
from git import GitFailed, out
from ledger import (
    CRITERION_TAG,
    ledger_steps,
    multi_tag_refusal,
    read_ledger,
    trailing_markers,
)
from report import report_values

USAGE = "usage: test-quality.sh files <branch-base> | anchor <ledger> | record <n> < <leaf-report>"
KINDS = ("weak-assertion", "implementation-coupled", "redundant", "fixed-wait")
SEPARATOR = "|"
NODE_SEPARATOR = "::"


def refusal(value):
    """Why the FINDING: value cannot be recorded, or None when it names a kind, a case its file defines and a why.
    A case the file does not define as written may be a space-joined name (Jest/Vitest `<describe> <it>`): it is
    accepted when exactly one live title of the file, after a space, ends the name."""
    fields = [field.strip() for field in value.split(SEPARATOR, 2)]
    if len(fields) < 3 or NODE_SEPARATOR not in fields[1] or not fields[2]:
        return f"names no <file>::<case> with a kind and a why: {value}"
    if fields[0] not in KINDS:
        return f"kind '{fields[0]}' is not one of {', '.join(KINDS)}: {value}"
    path, *classes, case = fields[1].split(NODE_SEPARATOR)
    if not os.path.isfile(path):
        return f"{path} does not define {fields[1]}"
    if file_defines(path, strip_param_suffix(case), tuple(classes)):
        return None
    words = case.split(" ")
    suffixes = [" ".join(words[i:]) for i in range(1, len(words))]
    if sum(file_defines(path, strip_param_suffix(s), tuple(classes)) for s in suffixes) != 1:
        return f"{path} does not define {fields[1]}"
    return None


def located(value):
    """The three `|`-fields of a FINDING: value whose middle field holds a `::`; None otherwise."""
    fields = value.split(SEPARATOR, 2)
    return fields if len(fields) == 3 and NODE_SEPARATOR in fields[1] else None


def resolved(fields):
    """The located() fields with a package-relative file that is not a file as given replaced by the one line of
    .tdd/test-quality-files that is it or ends in /<it> (#4624); the fields unchanged otherwise."""
    path, _, rest = fields[1].strip().partition(NODE_SEPARATOR)
    if os.path.isfile(path):
        return fields
    try:
        with open(os.path.join(".tdd", "test-quality-files"), encoding="utf-8") as listed:
            lines = listed.read().splitlines()
    except FileNotFoundError:
        return fields
    matches = [line for line in lines if line == path or line.endswith("/" + path)]
    if len(matches) != 1:
        return fields
    return [fields[0], f" {matches[0]}{NODE_SEPARATOR}{rest} ", fields[2]]


def completed(fields):
    """The located() fields whose Python case is a prefix of exactly one case its file defines, with that full name
    (the resolution named on stderr); the fields unchanged otherwise."""
    path, *classes, case = fields[1].strip().split(NODE_SEPARATOR)
    if classes or not case or not path.endswith(".py") or not os.path.isfile(path) or file_defines(path, case):
        return fields
    with open(path, encoding="utf-8", errors="replace") as handle:
        names = set(re.findall(r"^\s*(?:async\s+)?def\s+(" + re.escape(case) + r"\w*)\s*\(", handle.read(), re.M))
    if len(names) != 1:
        return fields
    (full,) = names
    print(f"test-quality.sh: {case} resolved to {full} in {path}", file=sys.stderr)
    return [fields[0], f" {path}{NODE_SEPARATOR}{full} ", fields[2]]


def normalised(value):
    """The FINDING: value with its file resolved() and its case completed(); unchanged when it is not located()."""
    fields = located(value)
    return value if fields is None else SEPARATOR.join(completed(resolved(fields)))


def with_kept(fields):
    """A row's stripped fields, with the kept case that opens a redundant finding's why as its own field, its file
    resolved() and its case completed(); its name is the longest run of words its file defines, else one word.
    A redundant finding with no other defined case to keep holds no separator in its why."""
    kind, case, why = fields
    if kind != "redundant":
        return fields
    words = why.split(" ")

    def defined(named):
        path, *classes, name = resolved(["", named, ""])[1].strip().split(NODE_SEPARATOR)
        return os.path.isfile(path) and file_defines(path, strip_param_suffix(name), tuple(classes))

    if NODE_SEPARATOR in words[0]:
        end = next((end for end in range(len(words), 1, -1) if defined(" ".join(words[:end]))), 1)
        kept = completed(resolved(["", " ".join(words[:end]), ""]))[1].strip()
        if kept != case and defined(kept):
            return [kind, case, kept, " ".join(words[end:])]
    return [kind, case, why.replace(SEPARATOR, "/")]


def demoted(rows):
    """The rows' fields, each weak-assertion or implementation-coupled one whose file the repository's
    `veri: one test file:` command exits non-zero on made a not-runnable one, after all the others."""
    command = detect_test_command.resolved("one test file", None, ".")
    passes, unchanged, not_runnable = {}, [], []
    for kind, case, why in rows:
        path = case.split(NODE_SEPARATOR, 1)[0]
        if command and kind in ("weak-assertion", "implementation-coupled"):
            if path not in passes:
                passes[path] = subprocess.run(["sh", "-c", command, "sh", path]).returncode == 0
            if not passes[path]:
                not_runnable.append(["not-runnable", case, f"{kind}: {why}"])
                continue
        unchanged.append([kind, case, why])
    return unchanged + not_runnable


def record(issue, report):
    """(code, text, skipped): the record's text from the findings refusal() accepts, and the refusals of the others,
    so one finding naming a helper does not drop the report (#4534); exit 2 when none survives."""
    values = report_values(report, "FINDING", strip=True)
    if not values:
        return 2, "the report has no FINDING: line", []
    if values == ["none"]:
        return 3, "", []
    judged = [(value, refusal(value)) for value in map(normalised, values)]
    skipped = [refused for _, refused in judged if refused]
    kept = [value for value, refused in judged if not refused]
    if not kept:
        return 2, "; ".join(skipped), []
    kept.sort(key=lambda value: KINDS.index(value.split(SEPARATOR, 1)[0].strip()))
    split = ([field.strip() for field in value.split(SEPARATOR, 2)] for value in kept)
    rows = (f" {SEPARATOR} ".join(with_kept(fields)) for fields in demoted(split))
    return 0, "".join(row + "\n" for row in rows), skipped


def files(base):
    """The test files `git diff --name-only <base>..HEAD` names that still exist, one per line; exit 3 for none."""
    try:
        named = out("diff", "--name-only", f"{base}..HEAD").splitlines()
    except GitFailed as failed:
        print(f"test-quality.sh: {failed}", file=sys.stderr)
        return 2
    found = [path for path in named if is_test_path(path) and os.path.isfile(path)]
    sys.stdout.write("".join(path + "\n" for path in found))
    return 0 if found else 3


def anchor(path):
    """The last done step add-ledger-step.sh can anchor a fix step on: one criterion tag, in a ledger it does not refuse
    (no step carries two). Exit 3 when there is none, so the findings stay unfixed with no bail."""
    try:
        records = ledger_steps(read_ledger(path))
    except OSError as error:
        print(f"test-quality.sh: {path}: {error.strerror}", file=sys.stderr)
        return 2
    refusal = multi_tag_refusal(records)
    if refusal:
        print(f"test-quality.sh: no anchor: {refusal}", file=sys.stderr)
        return 3
    done = [r.text for r in records if r.state == "done" and trailing_markers(r.text).count(CRITERION_TAG) == 1]
    if not done:
        print("test-quality.sh: no anchor: no done step carries one criterion tag", file=sys.stderr)
        return 3
    print(done[-1])
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "anchor" and argv[1]:
        return anchor(argv[1])
    if len(argv) == 2 and argv[0] == "files" and argv[1]:
        return files(argv[1])
    if len(argv) != 2 or argv[0] != "record" or entry.whole_number(argv[1], 1) is None:
        print(USAGE, file=sys.stderr)
        return 2
    code, text, skipped = record(argv[1], sys.stdin.read())
    for refused in skipped:
        print(f"test-quality.sh: finding skipped: {refused}", file=sys.stderr)
    if code == 2:
        print(f"test-quality.sh: nothing recorded: {text}", file=sys.stderr)
        return 2
    path = os.path.join(".tdd", f"issue-{argv[1]}-test-quality")  # no .md: `!.tdd/issue-*.md` would re-admit it
    partial = path + ".partial"
    with open(partial, "w", encoding="utf-8") as out:
        out.write(text)
    os.replace(partial, path)
    return code


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
