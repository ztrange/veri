"""suite-red-resume.sh's check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import errno
import os
import re
import subprocess
import sys
from collections import namedtuple

import add_ledger_step
import detect_test_command
import event
import grade_prose
import prose_owed
import requirements
import run_dir
from case_reader import is_test_path
from ledger import STEP_RE, has_kind, read_ledger
from report import read_text

DEF_RE = re.compile(r"[-+ ]\s*def (test\w*)")
ASSERT_RE = re.compile(r"-\s*assert\b")
CASE_RE = re.compile(r"([-+])\s*def (test\w*)")
SHA_RE = re.compile(r"[0-9a-f]{7,40}")
UNIT_RE = re.compile(r"`([^`#]*\.md#[^`]*)`")
Repair = namedtuple("Repair", "alone_cmd named full_cmd no_case")

USAGE = (
    "usage: suite-red-resume.sh check <ledger-file> <branch-red-file> <default-red-file>\n"
    "       suite-red-resume.sh insert <ledger-file> <branch-red-file>\n"
    "       suite-red-resume.sh rebased-tip <ledger-file> <red-file> <pre-rebase-sha>\n"
    "       suite-red-resume.sh flake <at> <red-file> <alone-red-file>\n"
    "       suite-red-resume.sh test-only <base-sha> <alone-cmd> <suite>... [--full <full-cmd>]"
    " [--red-file <red-file>]\n"
    "       suite-red-resume.sh pre-existing <pre-rebase-sha> <test-file>..."
)
SEPARATOR = " — "
LIST_SEPARATOR = "; "
LABEL_SEPARATOR = ": "
SKILL_EDIT_MARK = "⟦skill-edit⟧"
REPAIR_PREFIX = "fix the full-suite failure"
GRADE_SUITES = {"test_prd_015_prose_signed.py", "test_prd_016_short_names.py"}
ROWS_SUITES = {"test_scripts_md_rows.py": "skills/tdd/SCRIPTS.md"}


def complain(message):
    print(f"suite-red-resume.sh{LABEL_SEPARATOR}{message}", file=sys.stderr)


def read_nonempty(path):
    text = read_text(path)
    if not text.strip():
        raise OSError(errno.ENODATA, "empty", path)
    return text


def attempt(read):
    try:
        return read(), None
    except OSError as error:
        complain(f"{error.filename}{LABEL_SEPARATOR}{error.strerror}")
        return None, 2


def suites(text):
    return [line.split(SEPARATOR)[0] for line in text.splitlines()]


def skill_edit_step(unit, reds):
    return f"{REPAIR_PREFIX} by editing `{unit}`{LABEL_SEPARATOR}" + LIST_SEPARATOR.join(reds) + " " + SKILL_EDIT_MARK


def reads_file(suite, path):
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "tests", "py")
    for base in ("", here):
        try:
            return os.path.basename(path) in read_text(os.path.join(base, suite))
        except OSError:
            continue
    return False


def edited_units(ticked, names):
    units = list(dict.fromkeys(unit for line in ticked for unit in UNIT_RE.findall(line)))
    return [unit for unit in units if all(reads_file(name, unit.split("#")[0]) for name in names)]


def holds_line(unit, reds):
    file, _, heading = unit.partition("#")
    lines = {int(n) for red in reds for n in re.findall(re.escape(os.path.basename(file)) + r":(\d+)", red)}
    try:
        text = read_text(file)
    except OSError:
        return False
    start = 1
    for line, own in grade_prose.own_texts(text):
        end = start + own.count("\n")
        if line is not None and grade_prose.heading_text(line) == heading and any(start <= n < end for n in lines):
            return True
        start = end
    return False


def candidate_units(text, ticked=()):
    reds = text.splitlines()
    names = suites(text)
    basenames = {os.path.basename(name) for name in names}
    graded_only = basenames <= GRADE_SUITES | set(ROWS_SUITES)
    candidates = []
    if graded_only:
        candidates = [unit for _, unit in prose_owed.owed_listed()[0]]
        candidates += [ROWS_SUITES[name] for name in basenames & set(ROWS_SUITES)]
    elif not set(names) & GRADE_SUITES and all(SEPARATOR in red for red in reds):
        listed = [unit for path in requirements.lists() for unit in requirements.listed_units(path)]
        candidates = [unit for unit in listed if all(names_unit(red, unit) for red in reds)]
    pinned = [unit for unit in candidates if all(names_unit(red, unit) for red in reds)]
    edited = []
    if not candidates and ticked:
        edited = candidates = edited_units(ticked, names)
        narrowed = [unit for unit in candidates if holds_line(unit, reds)]
        if len(narrowed) == 1:
            edited = candidates = narrowed
        pinned = candidates if len(candidates) == 1 else []
    return reds, candidates, pinned, len(edited) > 1


def names_unit(red, unit):
    return prose_owed.names_path(red, unit)


def pending_coverage(unchecked, candidates):
    pending = []
    for line in unchecked:
        if not has_kind(line, SKILL_EDIT_MARK):
            break
        pending.append(line)
    def covered_by(lines):
        return bool(candidates) and all(any(names_unit(line, unit) for line in lines) for unit in candidates)

    if covered_by(pending):
        return 0
    every = [line for line in unchecked if has_kind(line, SKILL_EDIT_MARK)]
    if covered_by(every):
        named = [line for line in every if any(names_unit(line, unit) for unit in candidates)]
        complain("a non-skill-edit step separates the pending skill-edit steps " + LIST_SEPARATOR.join(named)
                 + f"{LABEL_SEPARATOR}reorder them with reorder-ledger-steps.sh")
        return 2
    return None


def insert(ledger, branch_file):
    text, failed = attempt(lambda: read_nonempty(branch_file))
    if failed:
        return failed
    steps = [line for line in read_ledger(ledger).split("\n") if STEP_RE.fullmatch(line)]
    ticks = [STEP_RE.fullmatch(line).group(2) for line in steps]
    unchecked = [line for line, tick in zip(steps, ticks, strict=True) if tick == " "]
    if any(f"{REPAIR_PREFIX} by editing" in line
           for line, tick in zip(steps, ticks, strict=True) if tick != " "):
        return 1
    done = [line for line, tick in zip(steps, ticks, strict=True) if tick != " " and has_kind(line, SKILL_EDIT_MARK)]
    reds, candidates, pinned, ambiguous = candidate_units(text, done)
    if ambiguous:
        complain("the red suites " + LIST_SEPARATOR.join(suites(text))
                 + " read a file that several ticked skill-edit steps "
                 f"changed{LABEL_SEPARATOR}" + LIST_SEPARATOR.join(candidates))
        return 2
    covered = pending_coverage(unchecked, candidates)
    if covered is not None:
        return covered
    where, anchor = ("before", unchecked[0]) if unchecked else ("after", steps[-1])
    step = f"{REPAIR_PREFIX}{LABEL_SEPARATOR}" + LIST_SEPARATOR.join(reds) + " ⟦suite-repair⟧"
    if pinned:
        step = skill_edit_step(max(pinned, key=len), reds)
    return add_ledger_step.add(add_ledger_step.Request(ledger, where, anchor, (step,)))


def flake(at, red_file, alone_file):
    text, failed = attempt(lambda: suites(read_text(red_file)))
    if failed:
        return failed
    alone, failed = attempt(lambda: suites(read_text(alone_file)))
    if failed:
        return failed
    still_red = [name for name in alone if name != "none"]
    if still_red:
        for name in still_red:
            complain(f"{name} is still red alone")
        return 1
    if not text:
        return 1
    return event.append_at(event.RunPlace("", {}), "suite-flake", ["at=" + at, "files=" + ",".join(text)])


def git_lines(*args):
    ran = subprocess.run(["git", *args], capture_output=True, text=True)
    if ran.returncode:
        detail = (ran.stderr.strip().splitlines() or ["failed"])[0]
        raise OSError(errno.EIO, detail, "git " + " ".join(args))
    return ran.stdout.splitlines()


def outside_tests(paths, complaint):
    found = [path for path in paths if not is_test_path(path)]
    for path in found:
        complain(f"{path} {complaint}")
    return found


def lost_checks(diff):
    cases = [m.groups() for m in map(CASE_RE.match, diff) if m]
    gone = {name for sign, name in cases if sign == "-"} - {name for sign, name in cases if sign == "+"}
    for name in sorted(gone):
        complain(f"{name} is deleted")
    weakened = set()
    current = None
    for line in diff:
        found = DEF_RE.match(line)
        if found:
            current = found.group(1)
        elif ASSERT_RE.match(line):
            weakened.add(current)
    for name in weakened:
        complain(f"{name} has an assertion removed")
    return bool(gone or weakened)


def test_only(base, repair):
    alone_cmd, named, full_cmd, no_case = repair
    try:
        diff = git_lines("diff", base)
        touched = git_lines("diff", "--name-only", base) + git_lines("ls-files", "--others", "--exclude-standard")
    except OSError as error:
        complain(f"{error.filename}{LABEL_SEPARATOR}{error.strerror}")
        return 2
    red = []
    for name in named or [""]:
        by_full = full_cmd and (no_case or not is_test_path(name))
        if subprocess.run(["sh", "-c", full_cmd if by_full else alone_cmd, "sh", name]).returncode:
            red.append(f"{full_cmd} is still red" if by_full else f"{name} is still red alone")
    for message in red:
        complain(message)
    unseen = [] if full_cmd else outside_tests(named, "is no test file")
    production = outside_tests(touched, "is a production file")
    lost = lost_checks(diff)
    return 1 if red or unseen or production or lost else 0


def red_cases(command, name, cwd):
    """The failing cases one run of `name` alone names, as pytest `FAILED`/`ERROR` node ids: an empty list for a
    green run, None for a red run naming none (no case collected, a refused runner), which is no answer."""
    ran = subprocess.run(["sh", "-c", command, "sh", name], cwd=cwd, capture_output=True, text=True, errors="replace")
    if ran.returncode == 0:
        return []
    cases = re.findall(r"^(?:FAILED|ERROR) (\S+?::.+?)(?: - .*)?$", ran.stdout or "", re.M)
    return list(dict.fromkeys(cases)) or None


def rerun_file(command, name, sha, tree):
    tip = red_cases(command, name, None)
    if tip == []:
        return [], [], []
    before = red_cases(command, name, tree) if os.path.isfile(os.path.join(tree, name)) else []
    broken = [f"{name} on {where}{LABEL_SEPARATOR}a red run that names no failing case"
              for where, cases in (("the rebased tip", tip), (sha, before)) if cases is None]
    if tip is None or before is None:
        return [], [], broken
    return [case for case in tip if case in before], [case for case in tip if case not in before], broken


def rerun_alone(command, sha, files):
    tree = os.path.join(".tdd", f"pre-rebase-{sha}")
    subprocess.run(["git", "worktree", "remove", "--force", tree], capture_output=True)
    added = subprocess.run(["git", "worktree", "add", "--detach", tree, sha], capture_output=True, text=True)
    if added.returncode:
        complain(f"git worktree add {tree} {sha}{LABEL_SEPARATOR}"
                 + ((added.stderr or "").strip().splitlines() or ["failed"])[0])
        return None
    old, new, broken = [], [], []
    try:
        for name in files:
            was_red, now_red, unanswered = rerun_file(command, name, sha, tree)
            old += was_red
            new += now_red
            broken += unanswered
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", tree], capture_output=True)
    return old, new, broken


def pre_existing(sha, files):
    """Rerun each red test file alone on the rebased tip and on <sha>, in a temporary detached worktree; exit 0 when
    every case red on the tip is red on <sha> too, exit 3 when every file passes alone on the tip."""
    if not SHA_RE.fullmatch(sha) or not files:
        print(USAGE, file=sys.stderr)
        return 2
    command = detect_test_command.resolved("one test file", None, ".")
    if command is None:
        complain("no `veri: one test file:` command to rerun a test file alone with")
        return 2
    runs = rerun_alone(os.fsdecode(command), sha, files)
    if runs is None:
        return 2
    old, new, broken = runs
    if broken:
        for line in broken:
            complain(line)
        return 2
    for case in new:
        complain(f"{case} is not red on {sha}")
    if new:
        return 1
    if not old:
        for name in files:
            complain(f"{name} passes alone on the rebased tip")
        return 3
    print("".join(case + "\n" for case in old), end="")
    return 0


def rebased_tip(ledger, red_file, sha):
    code = insert(ledger, red_file)
    if code == 1:
        subprocess.run(["git", "reset", "--hard", sha])
    elif code == 0:
        lease = os.path.join(os.path.dirname(os.path.abspath(ledger)), run_dir.REBASE_LEASE)
        with open(lease, "w") as handle:
            handle.write(sha + "\n")
    return code


def test_only_argv(argv):
    named, full_cmd, no_case = argv[3:], None, False
    if argv[-2] == "--red-file":
        named, no_case = argv[3:-2], not any(map(is_test_path, suites(read_text(argv[-1]))))
    if named[-2:-1] == ["--full"]:
        named, full_cmd = named[:-2], named[-1]
    if no_case and not full_cmd:
        complain("the red names no failing case: pass --full <full-cmd> to judge it")
        return 1
    return test_only(argv[1], Repair(argv[2], named, full_cmd, no_case))


def main(argv):
    if len(argv) >= 1 and argv[0] == "pre-existing":
        return pre_existing(argv[1] if len(argv) > 1 else "", argv[2:])
    if len(argv) >= 4 and argv[0] == "test-only" and argv[-1] not in ("--full", "--red-file"):
        return test_only_argv(argv)
    if len(argv) == 4 and argv[0] == "flake":
        return flake(argv[1], argv[2], argv[3])
    if len(argv) == 4 and argv[0] == "rebased-tip":
        return rebased_tip(*argv[1:])
    if len(argv) == 3 and argv[0] == "insert":
        return insert(argv[1], argv[2])
    if len(argv) != 4 or argv[0] != "check":
        print(USAGE, file=sys.stderr)
        return 2
    _, ledger, branch_file, default_file = argv
    inputs, failed = attempt(lambda: (read_nonempty(branch_file), read_nonempty(default_file)))
    if failed:
        return failed
    branch, default = inputs
    red_on_default = set(suites(default))
    shared = [suite for suite in suites(branch) if suite in red_on_default]
    if shared:
        for suite in shared:
            complain(f"{suite} is red on the default branch too")
        return 1
    sys.stdout.write(branch)
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
