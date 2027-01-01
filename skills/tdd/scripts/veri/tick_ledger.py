"""tick-ledger.sh's tick, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import signal
import subprocess
import sys
from dataclasses import dataclass, replace

import event
import extract_result
import git
import ledger
import ledger_writers
import paths
import tests_frozen
import tests_frozen_rerecord

USAGE = ("usage: tick-ledger.sh [--refactor-pending | --phase <phase> | --phase-owed <phase> | --surround-short"
         " | --already-holds <reason-file>] [--case <id>]... <ledger-file> <matcher>")


def first_reason(text: str) -> str:
    """The first line of `text` with words once a leading `REASON:` is stripped; "" when none has."""
    stripped = (line.strip().removeprefix("REASON:").strip() for line in text.splitlines())
    return next((line for line in stripped if line), "")


def complain(message):
    print(f"tick-ledger.sh: {message}", file=sys.stderr)


@dataclass(frozen=True)
class Mark:
    """How tick marks its step: `pending` the refactor-pending mark, `phase` one listed phase (`owed` marking it
    owed), `reason_file` a retirement and `reason` its first reason line (None without one)."""
    pending: bool = False
    phase: str | None = None
    owed: bool = False
    reason_file: str | None = None
    reason: str | None = None


def read_or_refuse(ledger_path):
    """The ledger text at `ledger_path`, or None once stderr names why it could not be read."""
    try:
        return ledger.read_ledger(ledger_path)
    except OSError as error:
        complain(f"{ledger_path}: {error.strerror}")
        return None


def case_env(make=False):
    """The case command's environment: make's own variables dropped; under make, `LC_ALL=C` so its messages are
    untranslated."""
    env = {k: v for k, v in os.environ.items() if k not in ("TESTS", "MAKEFLAGS", "MAKELEVEL")}
    return {**env, "LC_ALL": "C"} if make else env


def no_answer(code):
    """Whether a case command's code says it never ran: not executable or not found (126, 127), killed by a signal
    (128 and above under a shell, negative when Python saw the signal itself)."""
    return code < 0 or code >= 126


def how_ended(code):
    """The case command's end as stderr names it: `exit <code>`, or `killed by <SIGNAME>` for a negative code."""
    if code >= 0:
        return f"exit {code}"
    try:
        return f"killed by {signal.Signals(-code).name}"
    except ValueError:
        return f"killed by signal {-code}"


MAKE_ERROR = re.compile(r"make: \*\*\* \[.*\] Error (\d+)")
# GNU make runs a simple recipe line without a shell and reports a command it could not execute as `Error 1`,
# right after its own `make: <command>: No such file or directory` (or `Permission denied`) line.
MAKE_EXEC_FAILED = re.compile(r"make: (?!\*\*\* ).+: (No such file or directory|Permission denied)")


def make_answer(stderr):
    """A failed make run's answer: 1 (the case ran and fails) only when make's last non-empty stderr line is a
    top-level `make: *** [<target>] Error 1` (make prints it after the recipe is dead), no other `make: *** [<target>]`
    text anywhere in a line (glued to recipe output, or a signal's `Killed: 9`) ends in anything but `Error 1`, and the
    line just before it is not make's own could-not-execute line; 2 (no answer) otherwise.
    A nested make's failure therefore reads as 2: a repository that needs one declares its one-test-file command."""
    lines = [line.rstrip() for line in stderr.splitlines() if line.strip()]
    final = MAKE_ERROR.fullmatch(lines[-1]) if lines else None
    if not final or final.group(1) != "1":
        return 2
    if any(re.search(r"make: \*\*\* \[.*\] (?!Error 1\s*$)", line) for line in lines):
        return 2
    if len(lines) > 1 and MAKE_EXEC_FAILED.fullmatch(lines[-2]):
        return 2
    return 1


def run_case(case):
    """Run the test case `case` through the repository's one-test-file command (`make test TESTS=<case>` when it
    declares none). Returns `(answer, command, code)`: the answer (0 passes, 1 fails, 2 never ran), the command line
    run, and the process exit code."""
    detect = os.path.join(paths.resolved_scripts_of(__file__), "detect-test-command.sh")
    found = subprocess.run([detect, "--tier", "one test file"], capture_output=True, text=True)
    command = found.stdout.strip()
    path = case.split("::", 1)[0]
    is_make = not command or os.path.basename((command.split() or [""])[0]) == "make"
    if command:
        ran = f"{command} {path}"
        done = subprocess.run(["sh", "-c", command, "sh", path], capture_output=True, text=True, env=case_env(is_make))
    else:
        ran = f"make test TESTS={case}"
        done = subprocess.run(["make", "test", f"TESTS={case}"], capture_output=True, text=True, env=case_env(True))
        if "::" not in case and "/" not in path:
            path = "."
    code = done.returncode
    answer = make_answer(done.stderr or "") if is_make and code > 0 else code
    if no_answer(answer) or answer == 2:
        return 2, ran, code
    if answer and (not os.path.exists(path) or re.search(r"no tests (were )?(collected|ran)|collected 0 items",
                                                         f"{done.stdout}{done.stderr}", re.I)):
        return 2, ran, code
    return answer, ran, code


def changed_index(text, new):
    return next(i for i, (old, line) in enumerate(zip(text.split("\n"), new.split("\n"), strict=True)) if old != line)


def changed_line(text, new):
    return new.split("\n")[changed_index(text, new)]


def with_odd_behaviour(ledger_path, step_line, text):
    """`text` with the odd behaviour the develop-surround report beside `ledger_path` names listed at its end."""
    report = os.path.join(os.path.dirname(ledger_path), "develop-surround.out")
    try:
        with open(report) as handle:
            found = re.findall(r"^ODD:(.*)$", extract_result.extract(handle.read()), re.M)
    except FileNotFoundError:
        return text
    region = ", ".join(ledger.regions(ledger.STEP_RE.fullmatch(step_line).group(4)))
    bullets = "".join(f"- {region}: {ledger.flat(behaviour)}\n" for behaviour in found)
    return f"{text}\n## Odd behaviour kept\n\n{bullets}"


def tick_added(path, step_line):
    target = ledger.body(ledger.STEP_RE.fullmatch(step_line).group(4))
    record = ledger.added_file(path)
    try:
        with open(record, "rb") as handle:
            lines = handle.read().decode(errors="surrogateescape").split("\n")
    except FileNotFoundError:
        return
    for i, line in enumerate(lines):
        match = ledger.STEP_RE.fullmatch(line)
        if match and match.group(2) == " " and match.group(4) == target:
            lines[i] = ledger_writers.tick_line(match)
            with open(record, "wb") as handle:
                handle.write("\n".join(lines).encode(errors="surrogateescape"))
            return


def commit_resolves(root, sha):
    """Whether <sha> names a commit in the repository at <root>."""
    return git.ok("-C", root, "rev-parse", "--verify", "--quiet", sha + "^{commit}")


def go_red_receipt_refusal(ledger_path, step_line):
    """Why go-red-step.sh's receipt, `.tdd/go-red-probed` beside the ledger, does not prove step_line's probe ran:
    absent, its line 1 not the step's probe clause, or its line 2 no commit of the worktree; None when it does."""
    receipt = os.path.join(os.path.dirname(os.path.abspath(ledger_path)), "go-red-probed")
    try:
        with open(receipt, encoding="utf-8") as handle:
            lines = handle.read().split("\n")
    except (OSError, UnicodeDecodeError):
        return f"{receipt}: no go-red receipt"
    probe = ledger.GO_RED_PROBE_RE.search(step_line)
    if not probe or lines[0] != probe.group(0):
        return f"{receipt}: not the receipt of the probe the step's go-red line names"
    sha = lines[1] if len(lines) > 1 else ""
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha) or not commit_resolves(os.path.dirname(os.path.dirname(receipt)), sha):
        return f"{receipt}: its sha {sha!r} names no commit"
    return None


def surround_short(ledger_path, matcher):
    """Record a legacy step's one free relaunch of develop-surround as ` ⟂ surround short` on its committed ledger
    line: 0 recorded; 1 the step already carries it (a resumed run's included), ledger untouched; 2 surround is not
    the step's next phase, or the ledger is unreadable; 3 no open step holds matcher."""
    text = read_or_refuse(ledger_path)
    if text is None:
        return 2
    try:
        found, new = ledger_writers.ledger_mark_surround_short(text, matcher)
    except ValueError as error:
        complain(str(error))
        return 2
    if found is None:
        complain(f"{matcher}: surround-short: the step's one free relaunch of develop-surround is already spent")
        return 1
    if not found:
        return 3
    left = ledger.rewrite_ledger(ledger_path, new)
    if left:
        complain(f"left {left} behind")
        return 2
    return 0


def main(argv):
    if argv[:1] == ["--surround-short"] and len(argv) == 3 and all(argv[1:]):
        return surround_short(argv[1], argv[2])
    pending, phase, owed, reason_file, cases = False, None, False, None, []
    while True:
        if argv[:1] == ["--already-holds"] and len(argv) > 1:
            reason_file, argv = argv[1], argv[2:]
            continue
        if argv[:1] == ["--case"] and len(argv) > 1:
            cases, argv = [*cases, argv[1]], argv[2:]
        elif argv[:1] == ["--refactor-pending"]:
            pending, argv = True, argv[1:]
        elif argv[:1] == ["--phase"] and len(argv) > 1:
            phase, argv = argv[1], argv[2:]
        elif argv[:1] == ["--phase-owed"] and len(argv) > 1:
            phase, owed, argv = argv[1], True, argv[2:]
        else:
            break
    if argv[:1] == ["--case"] or (argv or [""])[0].startswith("--") or len(argv) > 2:
        print(USAGE, file=sys.stderr)
        return 2
    return tick((argv or [""])[0], (argv[1:] or [""])[0], cases=cases,
                mark=Mark(pending, phase, owed, reason_file))


def run_cases(matcher, cases, reason_file):
    """Run `cases` before a tick, a retirement's reason checked first. Returns `(code, reason_text)`: code 0 to go
    on, 1 or 2 to refuse (stderr already written)."""
    reason_text = ""
    if reason_file and not cases:
        complain(f"{matcher}: no case is named")
        return 1, reason_text
    if reason_file:
        with open(reason_file, encoding="utf-8") as handle:
            reason_text = handle.read()
        if not first_reason(reason_text):
            complain(f"{matcher}: reason file {reason_file} holds no non-empty line")
            return 1, reason_text
    for case in cases:
        ran, ran_command, ran_code = run_case(case)
        if ran == 2:
            complain(f"{matcher}: case {case} never run ({how_ended(ran_code)}): no such file path, no tests ran, or"
                     f" the command could not run: {ran_command}")
            return 2, reason_text
        if ran:
            complain(f"{matcher}: case {case} fails")
            return 1, reason_text
    return 0, reason_text


def argument_refused(ledger_path, mark):
    """Whether tick's arguments are a bad combination or name no ledger; stderr says which."""
    if mark.pending and mark.phase:
        complain("--phase and --refactor-pending cannot be combined")
    elif mark.owed and mark.phase not in ("contract-a", "contract-b"):
        complain(f"--phase-owed {mark.phase}: only a contract phase can be owed")
    elif not ledger_path:
        print(USAGE, file=sys.stderr)
    else:
        return False
    return True


def mark_step(text, matcher, mark):
    """The ledger text with the step `matcher` names marked. Returns `(code, new)`: code 0 marked, 2 refused (stderr
    already written), 3 nothing to tick."""
    if mark.phase:
        try:
            ticked, new = ledger_writers.ledger_mark_phase(text, matcher, mark.phase, mark.owed)
        except ValueError as error:
            complain(str(error))
            return 2, None
    else:
        ticked, new = ledger_writers.ledger_tick(text, matcher, mark.pending)
        if ticked and mark.reason_file:
            new_lines = new.split("\n")
            new_lines[changed_index(text, new)] += ledger.retire_mark("already holds")
            new = "\n".join(new_lines)
        if ticked and ledger.listed_phases(
                text.split("\n")[changed_index(text, new)]):
            complain("step lists phases; mark one with --phase <phase>")
            return 2, None
    return (0 if ticked else 3), new


def go_red_refused(ledger_path, matcher, step_line):
    """Whether step_line's ⟦go-red⟧ marker or receipt refuses its tick; stderr says why."""
    # A step opening on a bare ⟦go-red⟧ that does not also trail it put the marker in the wrong place: refused rather
    # than ticked as a cycle step with no probe behind it.
    if ledger.STEP_RE.fullmatch(step_line).group(4).lstrip().startswith(ledger.GO_RED_MARK) and not ledger.is_go_red(
            step_line):
        complain(f"{matcher}: {ledger.GO_RED_MARK} must trail the step, after its text and before its criterion tag")
        return True
    if ledger.is_go_red(step_line):
        refusal = go_red_receipt_refusal(ledger_path, step_line)
        if refusal:
            complain(refusal)
            return True
    return False


def after_write(ledger_path, step_line, mark):
    """What follows a written tick: the added-steps record, then a retirement's event or the frozen re-records.
    Returns tick's exit code."""
    tick_added(ledger_path, step_line)
    box_end = "] "
    if mark.reason_file:
        tdd_parent = os.path.dirname(os.path.dirname(os.path.abspath(ledger_path)))
        return event.append_at(event.RunPlace(tdd_parent, event.context(os.environ)), "already-holds-step",
                               ["step=" + step_line.split(box_end, 1)[1], "reason=" + mark.reason])
    if tests_frozen_rerecord.is_diff_checked(step_line):
        return tests_frozen.rerecord_earlier(ledger_path, step_line.split(box_end, 1)[1])
    if mark.pending:
        return tests_frozen.rerecord_committed(
            step_line.split(box_end, 1)[1].removesuffix(ledger.PENDING_MARK),
            os.path.dirname(os.path.dirname(os.path.abspath(ledger_path))))
    return 0


def write_tick(ledger_path, new, step_line, mark):
    """Write the marked ledger `new`, then what follows a written tick. Returns `(code, left)`: tick's exit code,
    and what `rewrite_ledger` left behind ("" when it left nothing)."""
    left = ledger.rewrite_ledger(ledger_path, new)
    if left is None:
        return after_write(ledger_path, step_line, mark), ""
    return 2, left


def mark_and_write(ledger_path, text, matcher, mark, before_write=lambda step_line, new: new):
    """Mark the step `matcher` names in `text` and write it; write_tick's `(code, left)`. `before_write(step_line, new)`
    returns the ledger to write, or None to refuse it (code 2)."""
    code, new = mark_step(text, matcher, mark)
    if code:
        return code, ""
    step_line = changed_line(text, new)
    new = before_write(step_line, new)
    if new is None:
        return 2, ""
    return write_tick(ledger_path, new, step_line, mark)


def tick(ledger_path, matcher, *, cases=(), mark=Mark()):
    """Tick the one unchecked step of the ledger at `ledger_path` that `matcher` names: what `tick-ledger.sh`
    does once its arguments are parsed.

    `cases` are the test ids to run first (the tick waits for every one to pass); `mark.pending`
    appends the `⟂ refactor pending` mark; `mark.phase` ticks one phase of a step that lists phases, `mark.owed`
    marking it owed (contract phases only);
    a non-empty `mark.reason_file` retires the step ` ⟂ retired already holds` instead, appending one
    `already-holds-step` event; it needs a test in `cases`. `mark.pending` and
    `mark.phase` do not combine. `mark.reason` is read from the reason file here; the caller's is ignored.
    Returns 0 ticked; 1 clean negative (the case fails; the reason does not qualify; a retirement with no
    case); 2 no answer (case never ran, bad combination, unreadable ledger, a ⟦go-red⟧ step with no
    `.tdd/go-red-probed` beside the ledger holding its probe clause and a commit's sha, a ledger left behind, an empty
    ledger_path -> usage line); 3 nothing to tick. Writes the ledger (and its added-steps record) and, for a
    retirement, events.jsonl; stderr as the script prints it.
    """
    code, reason_text = run_cases(matcher, cases, mark.reason_file)
    if code:
        return code
    mark = replace(mark, reason=first_reason(reason_text) if mark.reason_file else None)
    if argument_refused(ledger_path, mark):
        return 2
    text = read_or_refuse(ledger_path)
    if text is None:
        return 2

    def before_write(step_line, new):
        if go_red_refused(ledger_path, matcher, step_line):
            return None
        if mark.phase == "surround":
            return with_odd_behaviour(ledger_path, step_line, new)
        return new

    code, left = mark_and_write(ledger_path, text, matcher, mark, before_write)
    if left:
        complain(f"left {left} behind")
    return code


def retire(ledger_path, matcher, reason_file, reason=None):
    """Tick the step `matcher` names ` ⟂ retired already holds`, no case run, on `reason`, else on `reason_file`'s
    first reason line; tick's codes."""
    if reason is None:
        with open(reason_file) as handle:
            reason = first_reason(handle.read())
    mark = Mark(reason_file=reason_file, reason=reason)
    return mark_and_write(ledger_path, ledger.read_ledger(ledger_path), matcher, mark)[0]


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
