"""fails-at-base.sh: whether a case fails with the production files at the run's recorded branch base (PRD 050.3b).

The setup and one-test-file commands are taken from `[commands]` of veri.toml, then the CLAUDE.md line, nothing
inferred; a run reads both files at its recorded branch base.
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import NamedTuple

import case_reader
import detect_test_command as detect
import entry
import git
import ledger
import run_dir
import setting
import worktree_setup

USAGE = "usage: fails-at-base.sh <n> '<case-id>'"
DETECT = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "detect-test-command.sh")
NUL = "\0"
CASE_SEPARATOR = "::"


def run_git(*args, cwd=None):
    return git.git(*args, cwd=cwd, capture_output=True)


def keeps_head(path):
    return case_reader.is_test_path(path) and os.path.basename(path) != "conftest.py"


def as_at_base(wt, base, listed):
    """Each non-test file of <listed> as it is at <base> in <wt>, removed when <base> lacks it."""
    for path in listed:
        if keeps_head(path):
            continue
        target = os.path.join(wt, path)
        shown = run_git("show", "%s:%s" % (base, path), cwd=wt)
        if shown.returncode == 0:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(shown.stdout)
        elif os.path.lexists(target):
            os.remove(target)


def uncommitted_tests(top, wt):
    """Each test file the tree holds changed or untracked since HEAD, copied into <wt> as on disk."""
    changed = run_git("diff", "--name-only", "-z", "--no-renames", "HEAD", cwd=top).stdout.decode().split(NUL)
    untracked = run_git("ls-files", "-z", "--others", "--exclude-standard", cwd=top).stdout.decode().split(NUL)
    for path in changed + untracked:
        source = os.path.join(top, path)
        if path and keeps_head(path) and os.path.isfile(source):
            os.makedirs(os.path.dirname(os.path.join(wt, path)), exist_ok=True)
            shutil.copyfile(source, os.path.join(wt, path))


def run_setup(wt):
    """Run in <wt> its veri.toml `setup` command, else its CLAUDE.md `veri: setup:` line: None when it ends 0 or
    there is none, else the refusal's exit code."""
    command = setting.value_of(wt, setting.COMMANDS, "setup")
    if command is None:
        try:
            declared = detect.declared_in(os.path.join(wt, "CLAUDE.md"), worktree_setup.MARKER)
        except OSError:
            return None
        if declared is None:
            return None
        command = declared.decode()
    code = subprocess.run(command, shell=True, cwd=wt, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    if code != 0:
        return entry.refuse("fails-at-base: the setup command ended with %d, no answer" % code)
    return None


def read_branch_base(top, n):
    """(base, None) from the run's branch-base record, or (None, the refusal's exit code)."""
    for tree in (top, run_dir.main_tree(top, missing=top)):
        try:
            with open(os.path.join(tree, ".tdd", "issue-%s-branch-base" % n), encoding="utf-8") as f:
                base = f.read().strip()
            break
        except OSError:
            continue
    else:
        return None, entry.refuse("fails-at-base: no .tdd/issue-%s-branch-base record" % n)
    if not base or run_git("rev-parse", "--verify", "--quiet", base + "^{commit}", cwd=top).returncode != 0:
        return None, entry.refuse(
            "fails-at-base: .tdd/issue-%s-branch-base holds '%s', which names no commit" % (n, base))
    return base, None


def run_at_base(top, base, command, target):
    """(run, None) of <command> on <target> in a scratch worktree of HEAD with the production files
    as at <base>, else (None, the refusal's exit code)."""
    listed = run_git("diff", "--name-only", "-z", "--no-renames", base + "..HEAD", cwd=top).stdout.decode().split(NUL)
    scratch = tempfile.mkdtemp(prefix="fails-at-base-")
    wt = os.path.join(scratch, "wt")
    try:
        if run_git("worktree", "add", "--detach", wt, "HEAD", cwd=top).returncode != 0:
            return None, entry.refuse("fails-at-base: git worktree add failed")
        as_at_base(wt, base, [p for p in listed if p])
        uncommitted_tests(top, wt)
        refusal = run_setup(wt)
        if refusal:
            return None, refusal
        return subprocess.run(("sh", "-c", command, "sh", target), cwd=wt, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT), None
    finally:
        run_git("worktree", "remove", "--force", wt, cwd=top)
        run_git("worktree", "prune", cwd=top)
        shutil.rmtree(scratch, ignore_errors=True)


def shows_mark(results, name, bare_marks, path_marks):
    """Whether a line of <results> is a bare mark then <name>, or starts with a path mark and ends
    with its separator then <name>."""
    if any((mark + name).encode() in results for mark in bare_marks):
        return True
    return any(r.startswith(mark.encode()) and r.endswith((separator + name).encode())
               for mark, separator in path_marks for r in results)


def uncoloured(output):
    return re.sub(rb"\x1b\[[\d;]+m", b"", output)


def shows_load_failure(output, path):
    """Whether <output> holds Jest's report that the test file <path> could not load."""
    bullet = "● Test suite failed to run".encode()
    own = False
    for line in uncoloured(output).splitlines():
        if re.match(rb" ?FAIL ", line):
            own = line.endswith(b" " + path.encode())
        elif own and line.strip() == bullet:
            return True
    return False


class Marks(NamedTuple):
    """How a run's result lines show the case <name> of the test file <path>."""
    path: str
    name: str
    passed: bool
    failed: bool


def read_marks(ran, case):
    """The Marks of <case> from its own result lines in <ran>."""
    name = case.rsplit(CASE_SEPARATOR, 1)[-1]
    suffix = rb"( \(retry #\d+\))? (\((\d+(\.\d+)? ?ms|\d+\.\d+[sm])\)|\d+ms)$"
    results = {re.sub(suffix, b"", line.strip()) for line in uncoloured(ran.stdout).splitlines()}
    passed_mark = "✓ "
    tap_name = name.replace("\\", "\\\\").replace("#", "\\#")
    tap_passed = re.compile(rb"ok \d+ - " + re.escape(tap_name.encode()))
    passed = (shows_mark(results, name, (passed_mark, "✔ ", "--- PASS: "), ((passed_mark, " > "), (passed_mark, " › ")))
              or any(map(tap_passed.fullmatch, results)))
    tap_failed = re.compile(rb"not " + tap_passed.pattern)
    failed = (shows_mark(results, name, ("✕ ", "× ", "✖ ", "--- FAIL: "), (("× ", " > "), ("✘ ", " › ")))
              or any(map(tap_failed.fullmatch, results)))
    return Marks(case.split(CASE_SEPARATOR, 1)[0], name, passed, failed)


def refuse_unshown(name, advice=""):
    return entry.refuse("fails-at-base: the run never showed the result of the case %s, no answer%s" % (name, advice))


def answer(code, marks):
    """The exit code for a run that ended <code> and showed the case as <marks>."""
    if code == 0:
        return 1
    if 1 <= code <= 125:
        if marks.passed:
            return 1
        if not marks.failed:
            return refuse_unshown(marks.name)
        return 0
    return entry.refuse("fails-at-base: the case's run ended with %d, no answer" % code)


def could_not_load(output, path):
    """Whether <output> holds a Python import error naming the test file <path>."""
    names = (os.path.basename(path), os.path.splitext(path)[0].replace("/", "."))
    return (any(error in output for error in (b"ModuleNotFoundError", b"ImportError"))
            and any(name.encode() in output for name in names))


def read_node_id_result(ran, marks):
    """The exit code that <ran>, a pytest node id's run at the base, answers with."""
    unloaded = could_not_load(ran.stdout, marks.path)
    return answer(ran.returncode, marks._replace(failed=marks.name.encode() in ran.stdout or unloaded))


def read_file_result(ran, marks):
    """The exit code that <ran>, the run of the case's whole file at the base, answers with."""
    if ran.returncode == 0 and not marks.passed:
        advice = "; `veri: one test file:` must print one line per case (for Vitest, --reporter=verbose)"
        return refuse_unshown(marks.name, "" if marks.failed else advice)
    go_build_failed = re.search(rb"^FAIL\t\S+ \[build failed\]$", ran.stdout, re.MULTILINE)
    file_failed = read_marks(ran, marks.path).failed or shows_load_failure(ran.stdout, marks.path)
    failed = bool(marks.failed or go_build_failed or file_failed)
    return answer(ran.returncode, marks._replace(failed=failed))


def read_result(ran, case, read):
    """The exit code <read> answers <ran>'s marks for <case> with, else 2 when they show it both ways."""
    marks = read_marks(ran, case)
    if marks.passed and marks.failed:
        return entry.refuse(
            "fails-at-base: the run shows the case %s both passed and failed, no answer" % marks.name)
    return read(ran, marks)


class Question(NamedTuple):
    """Whether the case <case> of issue <n> in the worktree <top> fails at the base."""
    top: str
    n: str
    case: str


def record_answer(question, code):
    """Replace the worktree's .tdd/fails-at-base.record with the open step's text, the case and <code>."""
    top, n, case = question
    try:
        steps = ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(top, n)))
    except OSError:
        steps = []
    step = next((s.text for s in steps if ledger.handed_out(s)), "")
    os.makedirs(os.path.join(top, ".tdd"), exist_ok=True)
    with open(run_dir.run_file(top, "fails-at-base.record"), "w") as f:
        f.write("%s\n%s\n%d\n" % (step, case, code))


def judge(question):
    """The exit code that answers <question>."""
    top, n, case = question
    base, refusal = read_branch_base(top, n)
    if refusal:
        return refusal
    detected = subprocess.run((DETECT, "--tier", "one test file"), cwd=top, capture_output=True, text=True)
    if detected.returncode != 0:
        return entry.refuse("fails-at-base: detect-test-command.sh --tier one test file exit %d" % detected.returncode)
    path = case.split(CASE_SEPARATOR, 1)[0]
    is_python = path.endswith(".py")
    ran, refusal = run_at_base(top, base, detected.stdout.strip(), case if is_python else path)
    if refusal:
        return refusal
    read = read_node_id_result if is_python else read_file_result
    return read_result(ran, case, read)


def main(argv):
    if len(argv) != 2:
        return entry.refuse(usage=USAGE)
    top = run_git("rev-parse", "--show-toplevel").stdout.decode().strip()
    question = Question(top, *argv)
    code = 2
    try:
        code = judge(question)
    finally:
        record_answer(question, code)
    return code


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
