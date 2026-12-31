"""A ⟦retire-pins⟧ step's check: some test left notices each break of a moved caller's use of the component."""
import contextlib
import json
import os
import re
import shlex

import break_check
import case_history
import case_reader
import extract_result
import foreign_suites
import fused
import fused_step
import green_half
import ledger
import run_dir
import run_line
import run_start
import stem_walk
import surround_mutants

MARK = "CALLER_BREAK:"
BREAKS = run_dir.run_file("", "caller-breaks.jsonl")
LOOK = "caller-breaks"
LABEL = "verify"
DIFF_REASON = run_dir.run_file("", "verify-diff.reason")
DETACH = fused.script("detach-command.sh")
REMOVE = ("in `%(file)s` replace `%(old)s` with `%(new)s`; the old behaviour is missing on purpose until the next "
          "step restores it " + ledger.DIFF_CHECKED_MARK)
REBUILD = "build again in `%(file)s` the caller's old behaviour `%(old)s` " + ledger.REPLACEMENT_MARK


def report_of(step_run):
    """The report of the step's leaf."""
    with open(run_dir.run_file(step_run.wt, step_run.values["leaf"] + ".out")) as f:
        return extract_result.extract(f.read())


def read_rows(report):
    """The report's CALLER_BREAK: lines that are breaks, and the files of its `<file> | none` lines."""
    no_use = re.compile(r"%s ([^|]+) \| none" % MARK)
    found = [(line, no_use.fullmatch(line)) for line in re.findall(r"^%s.*$" % MARK, report, re.MULTILINE)]
    return [line for line, none in found if not none], {none[1] for _, none in found if none}


def start(step_run, reject):
    """Starts break-check.sh detached over the CALLER_BREAK: rows of the step's develop-diff report; False, starting
    nothing, with no row. Calls reject(step_run, "verify", reason) first for rows that cannot be applied, or for a file
    that owes a row and has none."""
    n, wt, _, _ = step_run
    report = report_of(step_run)
    breaks, no_use_files = read_rows(report)
    rows = [(line, row_of(wt, line)) for line in breaks]
    unapplied = [line for line, row in rows if row is None]
    if unapplied:
        reject(step_run, LABEL, "REJECT: these rows cannot be applied:\n"
               + "".join(line + "\n" for line in unapplied))
    commits = migrate_commits(n, wt)
    named = {row["file"] for _, row in rows} | no_use_files
    missing = owing(n, wt, commits) - named
    if missing:
        reject(step_run, LABEL, "REJECT: these files have no %s line:\n" % MARK
               + "".join(file + "\n" for file in missing))
    if not rows:
        return False
    tests = fused.call(fused.script("affected-suites.sh"), "%s~1..%s" % (commits[-1], commits[0]),
                       cwd=wt)[1].split()
    start_check(step_run, [dict(row, ran=tests) for _, row in rows], tests)
    return True


def start_check(step_run, rows, tests):
    """Starts break-check.sh detached over <rows> and the <tests> files."""
    n, wt, _, _ = step_run
    with open(os.path.join(wt, BREAKS), "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    command = command_after(n, wt, report_of(step_run), tests)
    fused.checked(LABEL, DETACH, "start", LOOK, fused.script("break-check.sh"), BREAKS, *tests, "--",
                  *command, cwd=wt)


def print_unchecked(answers):
    """Prints each of the <answers> that is `unchecked`."""
    for line in answers:
        if line.endswith(break_check.UNCHECKED):
            print(line)


def naming_tests(wt, rows):
    """The test files not yet run that name the module or script of a row's file."""
    with contextlib.chdir(wt):
        tests = [path for path in stem_walk.tree_files()
                 if foreign_suites.is_test_file(path) and path not in rows[0]["ran"]]
        return stem_walk.naming_in([stem_walk.stem(row["file"]) for row in rows], stem_walk.texts(tests))


def start_again(step_run):
    """Starts a second check of the rows the first answered `unpinned`, over the test files naming their callers;
    False, starting nothing, with no such row or file, or after a second check."""
    wt = step_run.wt
    rows = started_rows(wt)
    answers = break_answers(wt)
    left = [dict(row, again=True) for row in rows
            if not row.get("again") and "%s: %s" % (row["name"], break_check.UNPINNED) in answers]
    tests = left and naming_tests(wt, left)
    if not tests:
        return False
    print_unchecked(answers)
    start_check(step_run, left, tests)
    return True


def command_after(n, wt, report, tests):
    """The fast command, after the covering and kept pin files' own run where one command can name them."""
    fast = fused.read_settled(run_start.preflight_file(n))["fast_cmd"]
    command = run_line.argv(fast)
    kept = re.findall(r"^KEPT_PIN: (.+?)::", report, re.MULTILINE)
    paths = tests + kept
    changed = green_half.changed_command(wt, fused_step.branch_base(LABEL, wt, n), paths)
    if changed and any(path in word for path in paths for word in changed):
        script = ('o=$(%s); r=$?; printf "%%s\\n" "$o"; [ $r = 0 ] || '
                  'printf "%%s\\n" "$o" | grep -qxF %s || exit $r; %s')
        command = ["sh", "-c", script % (shlex.join(changed), shlex.quote(run_line.NO_RESULT), shlex.join(command))]
    return command


def row_of(wt, line):
    """The line's row as break-check.sh reads it; None without three fields or when it does not apply."""
    found = re.fullmatch(r"(%s (.+?) \| (.+?) \| (.+))" % MARK, line)
    if not found:
        return None
    name, file, old, new = found.groups()
    path = os.path.join(wt, file)
    _, old, new = surround_mutants.as_in_file((path, old, new))
    if not break_check.applies({"file": path, "old": old, "new": new}):
        return None
    return {"name": name, "file": file, "old": old, "new": new}


def await_answers(step_run, record):
    """Waits on the started break-check.sh, fused.Waiting with the wait <record> kept while it still runs; then
    prints each row it answered `unchecked`, raising fused.Stop with exit 2 unless every row was answered."""
    wt = step_run.wt
    code = fused.call(DETACH, "wait", LOOK, cwd=wt)[0]
    if code != 3 and every_row_answered(wt) and start_again(step_run):
        code = fused.call(DETACH, "wait", LOOK, cwd=wt)[0]
    fused.wait_over(code, LOOK, record)
    answers = break_answers(wt)
    print_unchecked(answers)
    if not every_row_answered(wt):
        raise fused.Stop(LABEL, "break-check.sh left a row with no answer:\n" + "\n".join(answers), 2)


def started_rows(wt):
    """The rows the last break-check.sh was given."""
    with open(os.path.join(wt, BREAKS)) as f:
        return [json.loads(line) for line in f]


def every_row_answered(wt):
    """Whether the last break-check.sh answered each of its rows."""
    rows = len(started_rows(wt))
    answered = tuple(": " + answer for answer in (break_check.CAUGHT, break_check.UNCHECKED, break_check.UNPINNED))
    return sum(line.endswith(answered) for line in break_answers(wt)) >= rows


def break_answers(wt):
    """The lines the last break-check.sh printed."""
    with open(run_dir.run_file(wt, LOOK + ".out")) as f:
        return f.read().splitlines()


def append_rebuilds(step_run):
    """Adds after the step, per row of the last leaf's report answered `unpinned`, or `unchecked` by a second check,
    a step that applies the break and one that builds the old behaviour again, in one plan: commit."""
    wt, step = step_run.wt, step_run.step
    breaks = read_rows(report_of(step_run))[0]
    answers = break_answers(wt)
    unnoticed = [break_check.UNPINNED]
    if any(row.get("again") for row in started_rows(wt)):
        unnoticed.append(break_check.UNCHECKED)
    rows = [row_of(wt, line) for line in breaks if any("%s: %s" % (line, answer) in answers for answer in unnoticed)]
    texts = [text % row for row in rows for text in (REMOVE, REBUILD)]
    fused_step.insert_at_tick(step_run, step, texts, "plan: build again what no test notices")


def migrate_commits(n, wt):
    """The own commits of the last migrate step before the open step, newest first; none without such a step."""
    migrate = None
    for step in ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(wt, n))):
        if step.state == ledger.STATE_OPEN:
            break
        if ledger.MIGRATE_PHASE in ledger.listed_phases(step.text):
            migrate = step.text
    if migrate is None:
        return []
    with contextlib.chdir(wt):
        commits = case_history.step_commits(migrate, n)
    return fused.checked(LABEL, "git", "rev-list", "--no-walk=sorted", *commits, cwd=wt).split()


def owing(n, wt, commits):
    """The files that owe a row: changed by <commits>, at the branch base and at HEAD, not Markdown, no test file,
    not in .tdd/."""
    def paths(*command):
        return set(filter(None, fused.checked(LABEL, "git", *command, cwd=wt).split("\0")))

    changed = set()
    for sha in commits:
        changed |= paths("diff-tree", "-r", "-z", "--name-only", sha + "~1", sha)
    for rev in (fused_step.branch_base(LABEL, wt, n), "HEAD"):
        changed &= paths("ls-tree", "-r", "-z", "--name-only", rev)
    return {path for path in changed
            if not (path.startswith(run_dir.run_file("", "")) or path.endswith(".md")
                    or case_reader.is_test_path(path))}
