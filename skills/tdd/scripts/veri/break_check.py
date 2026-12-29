"""break-check.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import suppress
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import detect_test_command
import entry
import run_pins
import tunables
from awake_clock import awake_seconds
from mutation_probe import load_failure, run_with, time_bound

USAGE = "usage: break-check.sh <breaks-file> [<test file>…] -- <command…>"
NO_ANSWER = "no-answer"
CAUGHT = "caught"
UNPINNED = "unpinned"
UNCHECKED = "unchecked"
NAME = "name"
FILE = "file"
OLD = "old"
NEW = "new"
CASE = "case"


def main(argv):
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(128 + signum))
    split = argv.index("--") if "--" in argv else 0
    if not 0 < split < len(argv) - 1:
        return entry.refuse(usage=USAGE)
    test_files, command = argv[1:split], argv[split + 1 :]
    budget = "VERI_BREAK_CHECK_BUDGET"
    seconds = budget_seconds(budget)
    if not tunables.parses(budget, seconds):
        return entry.refuse(f"break-check.sh: {budget} must be a whole number of seconds >= 1")
    deadline = time.monotonic() + int(seconds)
    rows = []
    for number, line in enumerate(Path(argv[0]).read_text().splitlines(), 1):
        row = parsed(line)
        if row is None:
            return entry.refuse(f"break-check.sh: line {number} is not a row")
        rows.append(row)
    bound, left = time_bound(), deadline - time.monotonic()
    try:
        unbroken = run_with({}, command, stdout=subprocess.DEVNULL, timeout=min(bound, left))
    except subprocess.TimeoutExpired:
        if left >= bound:
            raise
        settled(rows, UNCHECKED)
        return 2
    if unbroken.returncode:
        return entry.refuse("break-check.sh: the command is red with no break applied")
    answers = row_answers(BreakList(rows, test_files, deadline), command)
    if NO_ANSWER in answers or UNCHECKED in answers:
        return 2
    return 1 if UNPINNED in answers else 0


def budget_seconds(budget):
    asked = tunables.read(budget, None)
    issue = tunables.read("VERI_ISSUE")
    limit = tunables.read("VERI_TIMEOUT")
    with suppress(run_pins.MalformedTimeout):
        limit = limit or run_pins.settled_timeout("", issue)
    longest = tunables.default(budget)
    ends = entry.whole_number(tunables.read("VERI_LEAF_DEADLINE"), 0)
    if ends is not None:
        half = (ends - awake_seconds()) // 2
    elif limit and run_pins.valid_timeout_pin(limit):
        half = int(limit) // 2
    else:
        return longest if asked is None else asked
    derived = max(1, min(half, int(longest)))
    if asked is not None and (not tunables.parses(budget, asked) or int(asked) <= derived):
        return asked
    if asked is not None:
        print(f"break-check.sh: {budget}={asked} is above the limit's {derived}; using {derived}", file=sys.stderr)
    return str(derived)


@dataclass(frozen=True)
class BreakList:
    rows: list
    test_files: list
    deadline: float


def row_answers(break_list, command):
    rows, deadline = break_list.rows, break_list.deadline
    case_runs = CaseRuns(break_list)
    answers = []
    for row in rows:
        answers.append(case_runs.answer_alone(row))
        if answers[-1]:
            print(f"{row[NAME]}: {answers[-1]}", flush=True)
    rest = [row for row, answer in zip(rows, answers, strict=True) if not answer]
    command_runs = CommandRuns(command, deadline)
    grouped, stuck, splits = command_runs.settle_by_group(rest)
    answers += grouped + case_runs.settle_by_other_files(rest)
    answers += settled([row for row in rest if row in stuck], case_runs.timed_out())
    rest = [row for row in rest if row not in stuck]
    for group, split in splits:
        left = [row for row in group if row in rest]
        answer_left = split if left == group else command_runs.check
        answers += answer_left(left) if left else []
    return answers


def parsed(line):
    try:
        row = json.loads(line)
    except ValueError:
        return None
    if isinstance(row, dict) and all(isinstance(row.get(key), str) for key in (NAME, FILE, OLD, NEW)):
        return row
    return None


def applies(row):
    path = Path(row[FILE])
    if row[OLD] == row[NEW] or not path.is_file():
        return False
    content, old = path.read_bytes(), row[OLD].encode()
    return old in content and content.find(old) == content.rfind(old)


def case_runner():
    quiet = detect_test_command.resolved("quiet test files", None, ".")
    if quiet:
        return os.fsdecode(quiet) + ' "$@"'
    one = detect_test_command.resolved("one test file", None, ".")
    return one and os.fsdecode(one)


def case_command(runner, case):
    return ["sh", "-c", runner, "sh", case]


class CaseRuns:
    def __init__(self, break_list):
        self.rows = break_list.rows
        self.test_files = break_list.test_files
        self.deadline = break_list.deadline
        self.unbroken = {}
        self.took = {}

    def answer_alone(self, row):
        if time.monotonic() >= self.deadline:
            return UNCHECKED
        if not applies(row):
            return NO_ANSWER
        return self.answer_by_case(row)

    def settle_by_other_files(self, rows):
        answers = []
        for file in self.files_to_try(rows):
            left = [row for row in rows if self.worth_trying(file, row)]
            if not left or not self.green_unbroken(file):
                continue
            for group in first_fit(left):
                if len(group) > 1 and self.status(group, file, case_runner()) == 0:
                    continue
                answers += self.settle_row_by_row(group, file, rows)
        return answers

    def settle_row_by_row(self, group, file, rows):
        answers = []
        for row in group:
            if self.answer_alone({**row, CASE: file}) == CAUGHT:
                answers += settled([row], CAUGHT)
                rows.remove(row)
        return answers

    def files_to_try(self, rows):
        named = dict.fromkeys(row[CASE].split("::")[0] for row in self.rows if CASE in row)
        yield from named
        given = [
            file
            for file in dict.fromkeys(self.test_files)
            if file not in named and any(self.worth_trying(file, row) for row in rows)
        ]
        yield from sorted(filter(self.green_unbroken, given), key=self.took.__getitem__)

    def worth_trying(self, file, row):
        others = (named for named in self.rows if named is not row and CASE in named)
        offered = file in self.test_files or any(named[CASE].split("::")[0] == file for named in others)
        return file != row.get(CASE) and offered

    def green_unbroken(self, case):
        runner = case_runner()
        return runner and self.unbroken_status(case, runner) == 0

    def unbroken_status(self, case, runner):
        if case not in self.unbroken:
            started = time.monotonic()
            self.unbroken[case] = self.status([], case, runner)
            self.took[case] = time.monotonic() - started
        return self.unbroken[case]

    def status(self, rows, case, runner):
        if time.monotonic() >= self.deadline:
            return None
        with suppress(subprocess.TimeoutExpired):
            return run_broken(rows, case_command(runner, case), timeout=self.case_bound()).returncode
        return None

    def case_bound(self):
        return min(time_bound(), self.deadline - time.monotonic())

    def timed_out(self):
        return UNCHECKED if time.monotonic() >= self.deadline else NO_ANSWER

    def answer_by_case(self, row):
        runner = CASE in row and case_runner()
        if not runner:
            return None
        try:
            ran = run_broken([row], case_command(runner, row[CASE]), timeout=self.case_bound())
        except subprocess.TimeoutExpired:
            return self.timed_out()
        if not ran.returncode:
            return None
        status = self.unbroken_status(row[CASE], runner)
        if status is None:
            return self.timed_out()
        if status:
            return None
        return NO_ANSWER if unloaded(ran) else CAUGHT


def unloaded(ran):
    return load_failure(ran) or re.search(r"^ERROR [^\s:]+(?: - |$)", ran.stdout, re.M)


@dataclass(frozen=True)
class CommandRuns:
    command: list
    deadline: float

    def settle_by_group(self, rows):
        answers, stuck, splits = [], [], []
        for group in first_fit(rows):
            answered, held, split = self.settle_group(group, rows)
            answers += answered
            stuck += held
            splits += split
        return answers, stuck, splits

    def settle_group(self, group, rows):
        ran = None
        bound = min(time_bound(), self.deadline - time.monotonic())
        if bound <= 0:
            return [], group, []
        with suppress(subprocess.TimeoutExpired):
            ran = run_broken(group, self.command, timeout=bound)
        green = ran and not ran.returncode
        if green or len(group) == 1 and ran and not unloaded(ran):
            answers = settled(group, UNPINNED if green else CAUGHT)
            for row in group:
                rows.remove(row)
            return answers, [], []
        if len(group) == 1:
            return [], group, []
        return [], [], [(group, self.split_red if ran and not unloaded(ran) else self.split)]

    def check(self, rows):
        if overlapping(rows):
            return self.split(rows)
        ran, hung = None, False
        bound, left = time_bound(), self.deadline - time.monotonic()
        if left <= 0:
            return settled(rows, UNCHECKED)
        try:
            ran = run_broken(rows, self.command, timeout=min(bound, left))
        except subprocess.TimeoutExpired:
            if left < bound:
                return settled(rows, UNCHECKED)
            hung = True
        if ran and not ran.returncode:
            return settled(rows, UNPINNED)
        unanswered = hung or ran and unloaded(ran)
        if len(rows) == 1:
            return settled(rows, NO_ANSWER if unanswered else CAUGHT)
        return self.split(rows) if unanswered else self.split_red(rows)

    def check_red(self, rows):
        if len(rows) == 1:
            return settled(rows, CAUGHT)
        return self.split_red(rows)

    def split(self, rows):
        half = len(rows) // 2
        return self.check(rows[:half]) + self.check(rows[half:])

    def split_red(self, rows):
        half = len(rows) // 2
        first = self.check(rows[:half])
        second = self.check_red if set(first) == {UNPINNED} else self.check
        return first + second(rows[half:])


def settled(rows, answer):
    for row in rows:
        print(f"{row[NAME]}: {answer}", flush=True)
    return [answer] * len(rows)


def overlapping(rows):
    return any(a & b for a, b in combinations(map(changed_bytes, rows), 2))


def first_fit(rows):
    groups = []
    for row in rows:
        for group in groups:
            if not overlapping([*group, row]):
                group.append(row)
                break
        else:
            groups.append([row])
    return groups


def start_of(row):
    return Path(row[FILE]).read_bytes().find(row[OLD].encode())


def changed_bytes(row):
    start = start_of(row)
    path = Path(row[FILE]).resolve()
    return {(path, at) for at in range(start, start + len(row[OLD].encode()))}


def run_broken(rows, command, timeout):
    broken = {}
    for row in sorted(rows, key=start_of, reverse=True):
        path = Path(row[FILE]).resolve()
        content = broken.get(path) or path.read_bytes()
        start = start_of(row)
        broken[path] = content[:start] + row[NEW].encode() + content[start + len(row[OLD].encode()):]
    pipe = subprocess.PIPE
    with tempfile.TemporaryDirectory() as cache:
        env = {**os.environ, "PYTHONPYCACHEPREFIX": cache}
        return run_with(broken, command, stdout=pipe, stderr=pipe, text=True, timeout=timeout, env=env)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
