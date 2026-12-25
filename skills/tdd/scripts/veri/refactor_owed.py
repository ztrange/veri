"""refactor-owed.sh's owed-file append, render and list, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys
from collections import Counter

import entry
import git
import tidy_first
from candidates import CLASSES, candidate
from candidates import line as candidate_line
from case_reader import is_test_path
from refactor_touched import named_files
from report import report_read

USAGE = ("refactor-owed: usage: refactor-owed.sh append <file> '<STEP>' [<bounds>] < leaf-report.txt\n"
         "                      refactor-owed.sh applied <file> '<transform>' <sha> '<subject>'\n"
         "                      refactor-owed.sh not-done <file> '<candidate>' <reason>\n"
         "                      refactor-owed.sh taken <file> '<candidate>'\n"
         "                      refactor-owed.sh clear <file> <reason>\n"
         "                      refactor-owed.sh render <file>\n"
         "                      refactor-owed.sh list <file>\n"
         "                      refactor-owed.sh step '<candidate>'")


BULLET = "- "
STEP_HEADING = "### "
TEST_ONLY_PREFIX = "test-only | "
OUT_OF_SCOPE_PREFIX = "out-of-scope | "
OUT_OF_BOUNDS = "out-of-bounds"
OUT_OF_BOUNDS_PREFIX = f"{OUT_OF_BOUNDS} | "
TEST_ONLY_MARK = BULLET + TEST_ONLY_PREFIX
APPLIED_MARK = "applied | "
NOT_DONE_MARK = "not-done | "
TAKEN_MARK = "taken | "
SUBJECT_SEP = "\t"
DASH_SEP = " — "
FIELD_SEP = " | "
BYTE_ERRORS = "surrogateescape"


def all_tests(bounds):
    line = bounds.split("\n")[0]
    files = line.split(",")
    if files and files[-1] == "":
        files.pop()
    return bool(bounds) and all(is_test_path(f) for f in files)


def joined(lines):
    return "".join(f"{line}\n" for line in lines)


def bullets(transforms):
    return joined(f"{BULLET}{t}" for t in transforms)


def reporting_os_error(file, change):
    try:
        change()
    except OSError as error:
        print(f"refactor-owed.sh: {file}: {error.strerror}", file=sys.stderr)
        return 1
    return 0


def write(file, text):
    def add():
        with open(file, "a", errors=BYTE_ERRORS) as out:
            out.write(text)
    return reporting_os_error(file, add)


def append(file, step, bounds):
    (STRUCTURAL, _, TEST_ONLY, OUT_OF_SCOPE), IN_STEP = CLASSES, "in-step"
    KNOWN_CLASSES = (*CLASSES, "in-step", OUT_OF_BOUNDS, "none")
    structural, test_only, out_of_scope, out_of_bounds = [], [], [], []
    tests_bound = all_tests(bounds)
    stream = getattr(sys.stdin, "buffer", None)
    report = stream.read().decode(errors=BYTE_ERRORS) if stream else sys.stdin.read()
    routes = ((STRUCTURAL, test_only if tests_bound else structural, TEST_ONLY_PREFIX if tests_bound else ""),
              (TEST_ONLY, test_only, TEST_ONLY_PREFIX),
              (OUT_OF_SCOPE, out_of_scope, OUT_OF_SCOPE_PREFIX),
              (OUT_OF_BOUNDS, out_of_bounds, OUT_OF_BOUNDS_PREFIX))
    in_step, answers = [], {}
    for line in report.split("\n"):
        if ((found := candidate_line(line)) is not None
                and (cls := found.partition("|")[0].strip()) not in KNOWN_CLASSES):
            print(f"refactor-owed.sh: unknown candidate class '{cls}': {line}", file=sys.stderr)
            return 2
        if (match := candidate(line, IN_STEP)) is not None:
            in_step.append(match.partition(FIELD_SEP)[2])
        elif answer := report_read(line, ("COVERED",)).get("COVERED"):
            answers[len(in_step) - 1] = answer
        for cls, group, prefix in routes:
            if transform := candidate(line, cls):
                group.append(prefix + transform)
    owed = ([text for at, text in enumerate(in_step) if answers.get(at) == "no"]
            + structural + test_only + out_of_scope + out_of_bounds)
    return write(file, f"{STEP_HEADING}{step}\n" + bullets(owed)) if owed else 0


def drop_rows(file, stale):
    if not os.path.isfile(file):
        return 0

    def drop():
        with open(file, errors=BYTE_ERRORS) as owed:
            kept = [line for line in owed.read().splitlines(keepends=True) if not stale(line)]
        with open(file, "w", errors=BYTE_ERRORS) as owed:
            owed.write("".join(kept))
    return reporting_os_error(file, drop)


def drop_not_done(file, candidate):
    def not_done_row(line):
        return line.startswith(NOT_DONE_MARK) and line.rstrip("\n").split(FIELD_SEP, 2)[2:] == [candidate]
    drop_rows(file, not_done_row)


def applied(file, transform, sha, subject=""):
    drop_not_done(file, transform)
    return write(file, f"{APPLIED_MARK}{sha}{FIELD_SEP}{transform}{SUBJECT_SEP + subject if subject else ''}\n")


ONE_PER_FILE = ("coupling",)


def clear(file, reason):
    """Drops every not-done row of <reason>, a one-per-file reason, from <file>; a missing file has none."""
    if reason not in ONE_PER_FILE:
        return entry.refuse(usage=USAGE)
    return drop_rows(file, lambda line: line.startswith(f"{NOT_DONE_MARK}{reason}{FIELD_SEP}"))


def not_done(file, candidate, reason):
    NOT_DONE_REASONS = ("budget-spent", "coupling", "no-predicate", "no-progress", OUT_OF_BOUNDS, "step-failed",
                        "testability", "transform-rejected", "uncovered")
    if reason not in NOT_DONE_REASONS:
        return entry.refuse(usage=USAGE)
    if reason in ONE_PER_FILE and (code := clear(file, reason)) != 0:
        return code
    drop_not_done(file, candidate)
    return write(file, f"{NOT_DONE_MARK}{reason}{FIELD_SEP}{candidate}\n")


def emit(text):
    sys.stdout.buffer.write(text.encode(errors=BYTE_ERRORS))


def owed_lines(file):
    lines = []
    if not os.path.isdir(file):
        with open(file, errors=BYTE_ERRORS) as owed:
            lines = owed.read().split("\n")
        if lines[-1] == "":
            lines.pop()
    return lines


def applied_records(lines):
    rows = (line[len(APPLIED_MARK):].partition(FIELD_SEP) for line in lines if line.startswith(APPLIED_MARK))
    records = {}
    for sha, _, rest in rows:
        transform, _, subject = rest.partition(SUBJECT_SEP)
        records[transform] = f"{sha} {subject}" if subject else sha
    return records


def not_done_records(lines):
    return [line[len(NOT_DONE_MARK):].partition(FIELD_SEP) for line in lines if line.startswith(NOT_DONE_MARK)]


def split_owed(lines, done, skipped_transforms):
    OUT_OF_SCOPE_MARK = BULLET + OUT_OF_SCOPE_PREFIX
    kept, test_only = [], []
    for line in lines:
        if line.startswith((NOT_DONE_MARK, TAKEN_MARK)):
            continue
        if line.startswith(APPLIED_MARK) or (
                line.startswith(BULLET) and (line[len(BULLET):] in done or line[len(BULLET):] in skipped_transforms)):
            continue
        if line.startswith(OUT_OF_SCOPE_MARK):
            text = line[len(OUT_OF_SCOPE_MARK):]
            if text not in done and text not in skipped_transforms:
                kept.append(BULLET + text)
            continue
        if line.startswith(TEST_ONLY_MARK):
            test_only.append(line[len(TEST_ONLY_MARK):])
        else:
            kept.append(line)
    return kept, test_only


def render(file):
    lines = owed_lines(file)
    done = applied_records(lines)
    skipped = not_done_records(lines)
    kept, test_only = split_owed(lines, done, {t for _, _, t in skipped})
    kept = [line for line, after in zip(kept, kept[1:] + [STEP_HEADING], strict=False)
            if not (line.startswith(STEP_HEADING) and after.startswith(STEP_HEADING))]
    sections = test_only or done or skipped
    if not (kept or sections or os.path.isdir(file)):
        return 0
    lead = "" if not kept and sections else "\n"
    out = "## Refactor owed\n" + lead + joined(kept)
    if test_only:
        out += ("\n### Test-only\n\n"
                "These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, "
                "Python test_*.py and *_test.py); the structural pass does not work them.\n\n"
                + bullets(test_only))
    if skipped:
        out += "\n### Not done\n\n" + bullets(f"{t}{DASH_SEP}{r}" for r, _, t in skipped)
    if done:
        out += "\n### Applied\n\n" + bullets(f"{t}{DASH_SEP}{sha}" for t, sha in done.items())
    emit(out)
    return 0


def structural_lines(file):
    if not os.path.exists(file) or os.path.getsize(file) == 0:
        return 3, []
    lines = owed_lines(file)
    done = applied_records(lines)
    handled = done.keys() | {t for _, _, t in not_done_records(lines)}
    counts = Counter(line[len(BULLET):].removeprefix(OUT_OF_SCOPE_PREFIX) for line in lines
                     if line.startswith(BULLET) and not line.startswith(TEST_ONLY_MARK)
                     and not line.startswith(BULLET + OUT_OF_BOUNDS_PREFIX)
                     and line[len(BULLET):] not in handled
                     and line[len(BULLET):].removeprefix(OUT_OF_SCOPE_PREFIX) not in handled)
    listed = "\n".join(t for t, _ in counts.most_common()).rstrip("\n")
    return (0, listed.split("\n")) if listed else (3, [])


def list_owed(file):
    code, listed = structural_lines(file)
    if code == 0:
        emit(joined(listed))
    return code


def smell_of(candidate):
    return candidate.partition(":")[0]


def idea(candidate, tracked):
    named = named_files(candidate, tracked)
    own = {*named, *map(os.path.basename, named)}
    files = {path for path in named if not is_test_path(path)}
    spans = re.findall("`([^`]*)`", candidate)
    return named, files, [name for span in spans if (name := re.sub(r"(?<=\w)\(.*", "", span)) not in own]


def repeats(candidate, earlier, cwd=None):
    smell = smell_of(candidate)
    alike = [text for text in earlier if smell_of(text) == smell]
    if not alike or smell not in dict(tidy_first.catalogue()):
        return False
    tracked = git.out("ls-files", "-z", cwd=cwd).split("\0")
    named, files, names = idea(candidate, tracked)

    def same(text):
        other_named, other_files, other_names = idea(text, tracked)
        if not (named and other_named):
            test_only = (named and not files) or (other_named and not other_files)
            return bool(not test_only and names and names[:1] == other_names[:1])
        shared = set(names) & set(other_names) or not (names and other_names)
        return bool(files and shared) and files == other_files
    return any(map(same, alike))


def repeats_unapplied(candidate, lines):
    SETTLING_REASONS = ("transform-rejected", "no-predicate", "uncovered")
    return repeats(candidate, [text for reason, _, text in not_done_records(lines) if reason in SETTLING_REASONS])


def step_line(candidate):
    head, dash, _ = candidate.partition(DASH_SEP)
    head = head.removeprefix(OUT_OF_SCOPE_PREFIX).removeprefix(TEST_ONLY_PREFIX)
    spans = re.findall("`([^`]*)`", candidate) if dash else []
    tracked = git.out("ls-files", "-z").split("\0") if any("/" not in span for span in spans) else []
    names = {os.path.basename(path) for path in tracked}
    paths = [span for span in spans if re.fullmatch(r"\S*/\S*", span) or span in names]
    where = f"{DASH_SEP}in {', '.join(paths)}" if paths else ""
    emit(f"{head}{where}\n")
    return 0


def main(argv):
    verb, target, *args = (list(argv) + ["", "", "", "", ""])[:5]
    if not verb or not target:
        return entry.refuse(usage=USAGE)
    if verb == "step":
        return step_line(target)
    file = target
    if verb == "append":
        step, bounds = args[:2]
        return append(file, step, bounds)
    if verb == "applied":
        return applied(file, *args[:3])
    if verb == "not-done":
        return not_done(file, *args[:2])
    if verb == "taken":
        row = f"{TAKEN_MARK}{args[0]}"
        lines = owed_lines(file)
        if row in lines or repeats_unapplied(args[0], lines):
            return 1
        return 2 if write(file, f"{row}\n") else 0
    if verb == "clear":
        return clear(file, args[0])
    if verb in ("render", "list"):
        if not os.path.exists(file) or os.path.getsize(file) == 0:
            return 3
    if verb == "render":
        return render(file)
    if verb == "list":
        return list_owed(file)
    return entry.refuse(usage=USAGE)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
