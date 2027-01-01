"""pr-checks.sh's computation, run in-process: DRAFT-PR.md sub-step 1's checks after pr-prepare.sh (the lint run, the
test-quality check, coupling.sh, refactor-candidates.sh, unwired.sh), made in one call, stopping
at each judgement (PRD 038.8)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import glob
import os
import re
import sys
import time
from dataclasses import dataclass

import frozen_record
import fused
import fused_step
import run_dir
import tunables
from case_reader import class_defines, is_test_file, strip_param_suffix
from ledger import OWED_REFACTOR_MARK, has_kind
from refactor_owed import applied_records, not_done_records, repeats
from run_step import refactor_kind

NAME = "pr-checks"
USAGE = "usage: pr-checks.sh <n>"
LINT = "lint"
FILE_LENGTH = "file-length"
SEPARATOR = " | "
EXIT = " exit %d"
LEDGER = run_dir.ledger("", "%s")
TAIL_FIELDS = 4
DETACH = fused.script("detach-command.sh")
DETECT = fused.script("detect-test-command.sh")

# The $S/ scripts this call makes, in the order each is first made (git aside; stop-requested.sh only when the lint
# recorded no exit code); unit/test_pr_checks.py fails when one is a script DRAFT-PR.md's sub-step 1 does not name.
CALLS = ("detect-test-command.sh", "detach-command.sh", "stop-requested.sh", "event.sh", "file-length.sh",
         "branch-suite.sh", "test-quality.sh", "coupling.sh", "refactor-owed.sh", "refactor-candidates.sh",
         "unwired.sh")


@dataclass(frozen=True)
class Branch:
    wt: str
    n: str
    base: str


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER)
    if given is None:
        return 2
    _, wt = given
    base = branch_base(wt)
    branch = Branch(wt, n, base)
    owed = run_dir.refactor_owed("", n)
    steps = said(wt, LEDGER % n).splitlines()
    if not refactor_kind(wt, n) and not any(has_kind(line, OWED_REFACTOR_MARK) for line in steps):
        owed_refactor(branch, owed)
    lint(branch)
    file_length(branch)
    branch_checks(branch)
    quality(branch)
    coupling(branch, owed)
    url = answered("refactor-candidates", fused.script("refactor-candidates.sh"), n, owed, ok=(0, 3), cwd=wt)
    unwired(branch)
    return fused.settle(wt, n, NAME, ["candidates=" + url.strip()])


def owed_refactor(branch, owed):
    owed_reasons = ("transform-rejected", "out-of-bounds", "budget-spent", "no-progress")
    named_at_most = 3
    lines = said(branch.wt, owed, "").splitlines()
    records = not_done_records(lines)
    applied = list(applied_records(lines))
    candidates = []
    for reason, _, candidate in records:
        if reason in owed_reasons and not repeats(candidate, applied + candidates, branch.wt):
            candidates.append(candidate)
    if candidates:
        raise fused.Stop("owed-refactor", "%s owes a step for %s" % (owed, " || ".join(candidates[:named_at_most])), 1)


def unwired(branch):
    """unwired.sh over the range: a finding stops it with exit 1, the pending record and the bail being the
    conductor's; any exit but 0, 1 or 3 is exit 2."""
    try:
        accepted = ".tdd/issue-%s-unwired-accepted" % branch.n
        fused.checked("unwired", fused.script("unwired.sh"), "--accepted", accepted, branch.base,
                      ok=(0, 3), cwd=branch.wt, out=".tdd/unwired.out")
    except fused.Stop as stop:
        raise fused.Stop(stop.where, stop.what, 1 if stop.code == 1 else 2) from None


def default_branch(wt):
    """The default branch `origin/<default>` names, read without the network."""
    import git
    return git.default_branch(cwd=wt, remote=False)


def branch_base(wt):
    """`git merge-base HEAD origin/<default>`; no default branch, or a failing git call, is exit 2."""
    default = default_branch(wt)
    if not default:
        raise fused.Stop("branch-base", "no default branch", 2)
    return answered("branch-base", "git", "merge-base", "HEAD", "origin/" + default, cwd=wt).strip()


def answered(where, *args, **kw):
    """fused.checked at <where>, an exit outside its <ok> stopping it with exit 2 (no answer could be obtained)."""
    try:
        return fused.checked(where, *args, **kw)
    except fused.Stop as stop:
        raise fused.Stop(stop.where, stop.what, 2) from None


def path(wt, name):
    return os.path.join(wt, name)


def write(wt, name, text):
    with open(path(wt, name), "w") as f:
        f.write(text)


def said(wt, name, absent=None):
    """The text of <name> under the worktree; <absent>, when given, for a file that cannot be read."""
    try:
        with open(path(wt, name), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        if absent is None:
            raise
        return absent


def lint(branch):
    """The lint run: the repo's declared lint command started detached, waited on within VERI_LINT_TIMEOUT, its
    `lint` event and its `### Lint` section. No `veri: lint:` line runs nothing; a command that cannot be read, or
    that records no exit code, writes its sentence and goes on, unless a stop is `now`."""
    command = started_lint(branch)
    if command is None:
        return
    bound = tunables.get("VERI_LINT_TIMEOUT", unless_empty=True)
    waited = (DETACH, "wait", LINT, "--total", bound)
    files = {"out": "/dev/null", "err": ".tdd/lint.wait.err"}
    waited_code = fused.call(*waited, cwd=branch.wt, **files)[0]
    fused.wait_over(waited_code, LINT, fused.wait_record(branch.wt, branch.n, NAME))
    if waited_code not in (0, 1):
        unrecorded(branch, command, bound)
        return
    if lint_written(branch, command) != "0":
        if any(has_kind(line, "⟦lint-repair⟧") for line in said(branch.wt, LEDGER % branch.n).splitlines()):
            added = "The command is not clean after one repair step."
        elif os.path.exists(path(branch.wt, ".tdd/issue-%s-lint-unrepaired" % branch.n)):
            added = "No repair step could be added."
        else:
            raise fused.Stop(LINT, fused.shown(*waited, **files) + EXIT % waited_code, 1)
        write_lint_section(branch, said(branch.wt, ".tdd/issue-%s-lint.md" % branch.n) + added + "\n")


def write_lint_section(branch, text):
    write(branch.wt, ".tdd/issue-%s-lint.md" % branch.n, text)


def mark(branch, where, *fields):
    """`VERI_ISSUE=<n> VERI_ACTOR=conductor event.sh <fields>`."""
    answered(where, fused.script("event.sh"), *fields, cwd=branch.wt,
             env=tunables.with_values(VERI_ISSUE=branch.n, VERI_ACTOR="conductor"))


def lint_written(branch, command):
    """The recorded exit code, after its `lint` event and its `### Lint` section are written."""
    code = said(branch.wt, ".tdd/lint.exit").strip()
    mark(branch, LINT, LINT, "exit=" + code)
    if code == "0":
        write_lint_section(branch, "### Lint\n\n`%s` passed.\n" % command)
        return code
    tail = "".join(line[:300] + "\n" for line in said(branch.wt, ".tdd/lint.out").splitlines()[-20:])
    write_lint_section(branch,
                       "### Lint\n\n`%s` exited %s. The last 20 lines of its output:\n\n~~~text\n%s~~~\n"
                       % (command, code, tail))
    return code


def started_lint(branch):
    """The lint command to wait on: the wait record's, else the declared one, started detached; None when none is
    declared or it cannot be read, the latter written to its section."""
    resumed = fused.load_wait(branch.wt, branch.n, NAME)
    if resumed is not None:
        return resumed[1].get(LINT)
    write_lint_section(branch, "")
    found, command, _ = fused.call(DETECT, "--tier", LINT, cwd=branch.wt)
    command = command.strip()
    if found == 3:
        return None
    if found != 0:
        write_lint_section(branch,
                           "### Lint\n\nThe lint command could not be read: detect-test-command.sh --tier lint "
                           "exited %d.\n" % found)
        return None
    answered(LINT, DETACH, "start", LINT, "sh", "-c", command, cwd=branch.wt)
    fused.save_wait(branch.wt, branch.n, NAME, LINT, {LINT: command})
    return command


def unrecorded(branch, command, bound):
    """A lint wait with no exit code recorded: a stop of `now` stops it at lint; else the section says the command was
    stopped past VERI_LINT_TIMEOUT or could not be run, and no event is written."""
    mode = answered(LINT, fused.script("stop-requested.sh"), ok=(0, 3), cwd=branch.wt)
    if mode.strip() == "now":
        raise fused.Stop(LINT, "stop-requested.sh exit 0 now", 1)
    if "still running past --total" in said(branch.wt, ".tdd/lint.wait.err", ""):
        why = "did not finish within VERI_LINT_TIMEOUT (%s seconds) and was stopped" % bound
    else:
        why = "could not be run: no exit code was recorded"
    write_lint_section(branch, "### Lint\n\n`%s` %s.\n" % (command, why))


def file_length(branch):
    """file-length.sh over the range: a finding stops it with exit 1, naming every new file's line, then those of the
    existing files, among those no ⟦file-length⟧ step names, furthest over their limit, up to three less the
    existing-file steps the ledger holds. Existing files alone, none of them getting a step, are recorded instead; no
    finding removes a committed record."""
    named_at_most = 3

    def over_limit(line):
        length, limit = line.rsplit(" ", TAIL_FIELDS)[1:3]
        return int(length) - int(limit)

    call = (fused.script("file-length.sh"), branch.base)
    code, out, _ = fused.call(*call, cwd=branch.wt)
    if code == 1:
        new, existing = [], []
        for line in out.splitlines():
            (existing if line.split(" ")[-2] == "reach" else new).append(line)
        steps = [step for step in said(branch.wt, LEDGER % branch.n).splitlines() if has_kind(step, "⟦file-length⟧")]
        unstepped = [line for line in existing if not named_by(steps, line.rsplit(" ", TAIL_FIELDS)[0])]
        taken = sum(bool(re.search(r"reach \d", step)) for step in steps)
        furthest = sorted(unstepped, key=over_limit, reverse=True)[:max(named_at_most - taken, 0)]
        if new or furthest:
            raise fused.Stop(FILE_LENGTH, " || ".join(new + furthest), 1)
        record_left_long(branch, existing, unstepped)
    elif code:
        raise fused.Stop(FILE_LENGTH, fused.shown(*call) + EXIT % code, 2)
    else:
        drop_record(branch)


def named_by(steps, name):
    forms = ["`%s`" % name] + [" %s%s " % (name, end) for end in ("", ",", ":", ".")]
    return any(form in step for step in steps for form in forms)


def drop_record(branch):
    record = ".tdd/issue-%s-file-length" % branch.n
    if os.path.exists(path(branch.wt, record)):
        answered(FILE_LENGTH, "git", "rm", record, cwd=branch.wt)
        answered(FILE_LENGTH, "git", "commit", "-m", "chore: no file left over its length limit (#%s)" % branch.n,
                 "--", record, cwd=branch.wt)


def record_left_long(branch, existing, unstepped):
    record = ".tdd/issue-%s-file-length" % branch.n
    rows = []
    for line in existing:
        name, length = line.rsplit(" ", TAIL_FIELDS)[:2]
        reason = ("left out by the cap of 3 files a run" if line in unstepped
                  else "its ⟦file-length⟧ step failed or cut too little")
        rows.append(SEPARATOR.join((name, length, reason)) + "\n")
    write(branch.wt, record, "".join(rows))
    answered(FILE_LENGTH, "git", "add", "-f", record, cwd=branch.wt)
    if answered(FILE_LENGTH, "git", "status", "--porcelain", "--", record, cwd=branch.wt):
        answered(FILE_LENGTH, "git", "commit", "-m", "chore: files left over their length limit (#%s)" % branch.n,
                 "--", record, cwd=branch.wt)


def branch_checks(branch):
    """The repo's declared branch-checks command, started detached and waited on; none declared, or branch-suite.sh not
    printing `ci`, runs nothing, a red one stops it with exit 1, and a command that cannot be read stops it with
    exit 2."""
    where = "branch-checks"
    resumed = fused.load_wait(branch.wt, branch.n, NAME)
    if resumed is None:
        command = answered(where, DETECT, "--tier", "branch checks", ok=(0, 3), cwd=branch.wt).strip()
        if not command or answered(where, fused.script("branch-suite.sh"), cwd=branch.wt).strip() != "ci":
            return
        mark(branch, where, "stage-start", "stage=" + where)
        began = time.time()
        answered(where, DETACH, "start", where, "sh", "-c", command, cwd=branch.wt)
        fused.save_wait(branch.wt, branch.n, NAME, where, {"began": began})
    else:
        began = resumed[1]["began"]
    waited = (DETACH, "wait", where, "--total", tunables.get("VERI_BRANCH_CHECKS_TIMEOUT", unless_empty=True))
    code = fused.call(*waited, cwd=branch.wt)[0]
    fused.wait_over(code, where, fused.wait_record(branch.wt, branch.n, NAME))
    if code not in (0, 1):
        raise fused.Stop(where, fused.shown(*waited) + EXIT % code, 2)
    mark(branch, where, "stage-end", "stage=" + where, "status=%d" % code, "secs=%d" % (time.time() - began))
    if code:
        lines = said(branch.wt, ".tdd/branch-checks.out").splitlines()
        recorded = said(branch.wt, ".tdd/branch-checks.exit").strip()
        raise fused.Stop(where, next((line for line in lines if line.startswith("FAIL")), "exit " + recorded), 1)


def found(wt, where, out, *args):
    """Whether the call exits 0 rather than 3; any other exit stops it at <where> with exit 2."""
    code = fused.call(*args, cwd=wt, out=out)[0]
    if code not in (0, 3):
        raise fused.Stop(where, fused.shown(*args, out=out) + EXIT % code, 2)
    return code == 0


def coupling(branch, owed):
    """coupling.sh over the range: a pair writes the `### Coupling` section and stops it with exit 1, the row and its
    commit being the conductor's; none clears an earlier entry's row, and a row it drops stops it with exit 1 for the
    conductor's commit."""
    where = "coupling"
    section = ".tdd/issue-%s-coupling.md" % branch.n
    write(branch.wt, section, "")
    pairs = (fused.script("coupling.sh"), branch.base)
    out = ".tdd/coupling.out"
    if found(branch.wt, where, out, *pairs):
        write(branch.wt, section, "### Coupling\n\n" + said(branch.wt, out))
        raise fused.Stop(where, fused.shown(*pairs, out=out) + " exit 0", 1)
    before = said(branch.wt, owed, "")
    cleared = (fused.script("refactor-owed.sh"), "clear", owed, where)
    answered(where, *cleared, cwd=branch.wt)
    if said(branch.wt, owed, "") != before:
        raise fused.Stop(where, fused.label(*cleared) + " dropped a stale row", 1)


def quality(branch):
    """The test-quality check: the test files the range touched; none writes the record empty, and any stops it
    with exit 1 before the develop-test-quality launch, which is the conductor's."""
    where = "test-quality"
    record = ".tdd/issue-%s-test-quality" % branch.n
    if os.path.exists(path(branch.wt, record)):
        findings = said(branch.wt, record)
        if owes_fix(findings, said(branch.wt, LEDGER % branch.n)):
            raise fused.Stop(where, record + " owes a fix step", 1)
        removal = owed_removal(branch.wt, branch.base, findings)
        steps = said(branch.wt, LEDGER % branch.n).splitlines()
        if removal and not any(has_kind(line, "⟦redundant-case⟧") for line in steps):
            raise fused.Stop(where, "%s owes a removal step for %s" % (record, removal), 1)
        return
    files = (fused.script("test-quality.sh"), "files", branch.base)
    out = ".tdd/test-quality-files"
    if found(branch.wt, where, out, *files):
        raise fused.Stop(where, fused.shown(*files, out=out) + " exit 0", 1)
    write(branch.wt, record, "")


def owes_fix(record, ledger):
    """Whether the recorded findings still owe a ⟦test-quality⟧ step: a weak-assertion or implementation-coupled
    finding whose <file>::<case> no such step of the ledger names, while VERI_TEST_QUALITY_FIXES exceeds the steps the
    ledger already holds."""
    steps = [line for line in ledger.splitlines() if has_kind(line, "⟦test-quality⟧")]
    unfixed = [fields[1] for fields in (line.split(SEPARATOR, 2) for line in record.splitlines())
               if len(fields) == 3 and fields[0] in ("weak-assertion", "implementation-coupled")
               and not any(fields[1] in step for step in steps)]
    return bool(unfixed) and int(tunables.get("VERI_TEST_QUALITY_FIXES", unless_empty=True)) > len(steps)


def owed_removal(wt, base, record):
    """The first five cases, in recorded order and joined by " | ", of the recorded redundant findings that
    name their kept case, lie in a pytest file and name a case the branch base defines and no freeze record holds,
    passing over one that would put a kept case among them; empty when none does."""
    removal_cases = 5
    named, kept = [], []
    for fields in (line.split(SEPARATOR, 3) for line in record.splitlines()):
        if (len(fields) == 4 and fields[0] == "redundant" and not among(fields[2], named + [fields[1]])
                and not among(fields[1], named + kept) and removable(wt, base, fields[1])):
            named.append(fields[1])
            kept.append(fields[2])
    return SEPARATOR.join(named[:removal_cases])


def among(case, cases):
    """Whether the case is one of the cases, a parametrized test named whole being each of its instances."""
    return any(case == other or case == strip_param_suffix(other) or strip_param_suffix(case) == other
               for other in cases)


def removable(wt, base, named):
    file, *classes, case = named.split("::")
    case = strip_param_suffix(case)
    at_base = fused.run_script("git", "show", "%s:%s" % (base, file), cwd=wt)[1]
    frozen = (frozen_record.body_record(line)
              for record in glob.glob(".tdd/tests-frozen-*.record", root_dir=wt)
              for line in said(wt, record).splitlines())
    return is_test_file(os.path.basename(file)) and class_defines(at_base, classes, case) and not any(
        parsed and parsed[:2] == [file, case] for parsed in frozen)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
