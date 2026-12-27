"""ledger-growth.sh's check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import subprocess
import sys

import entry
import event
import tunables
from event_log import read_events
from ledger import (
    ADDED_MARK,
    CRITERION_TAG,
    LEDGER_NAME,
    STEP_RE,
    added_file,
    body,
    is_added,
    is_skill_edit,
    ledger_steps,
    open_step_line,
    read_ledger,
    replace_ledger,
)

USAGE = ("usage: ledger-growth.sh <plan-ledger-file> <ledger-file> | plan-sha <n>"
         " | record-existing <ledger-file> | record-rewrite <pre-rewrite-ledger-file> <ledger-file>"
         " | reopen <ledger-file> <needle> <change>")


def step_texts(text):
    steps = []
    for line in text.split("\n"):
        match = STEP_RE.fullmatch(line)
        if match:
            steps.append(body(match.group(4) or ""))
    return steps


def added_steps(ledger):
    try:
        with open(added_file(ledger), "rb") as f:
            return step_texts(f.read().decode(errors="surrogateescape"))
    except FileNotFoundError:
        return []


def recorded_steps(ledger):
    log = os.path.join(os.path.dirname(ledger), "events.jsonl")
    try:
        events = read_events(log, skip_unreadable=True)
    except FileNotFoundError:
        return added_steps(ledger)
    return added_steps(ledger) + [step for event in events
            if event.get("event") == "step-added" and event.get("actor") == "add-ledger-step"
            and isinstance(event.get("step"), str)
            for step in step_texts(event["step"])]


PLAN_BASELINE_RE = re.compile(r"[0-9a-f]+ plan: (scope|rewrite)\b")


def plan_sha(log, issue=None):
    for line in log.split("\n"):
        subject = line.split(" ", 1)[-1].split(" (")[0]
        if PLAN_BASELINE_RE.match(line) and (issue is None or re.search(rf"#{issue}\b", subject)):
            return line.split(" ", 1)[0]
    return None


def git_out(directory, *args):
    return subprocess.run(["git", "-C", directory, *args], check=True, stdout=subprocess.PIPE,
                          text=True, errors="surrogateescape").stdout


def record_lines(steps):
    return "".join(open_step_line(step) + "\n" for step in steps).encode(errors="surrogateescape")


def record_existing(ledger):
    added = added_file(ledger)
    if os.path.exists(added):
        print(f"ledger-growth.sh: {os.path.basename(added)} already exists", file=sys.stderr)
        return 2
    directory = os.path.dirname(os.path.abspath(ledger))
    try:
        named = LEDGER_NAME.fullmatch(os.path.basename(ledger))
        sha = plan_sha(git_out(directory, "log", "--format=%H %s"), named and named.group(1))
        if sha is None:
            print("ledger-growth.sh: no plan commit in the ledger's history", file=sys.stderr)
            return 2
        planned = set(step_texts(git_out(directory, "show", f"{sha}:./{os.path.basename(ledger)}")))
        steps = step_texts(read_ledger(ledger))
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"ledger-growth.sh: cannot read {ledger}: {error}", file=sys.stderr)
        return 2
    with open(added, "wb") as f:
        f.write(record_lines(step for step in steps if step not in planned))
    return 0


def record_rewrite(pre, ledger):
    try:
        pre_text, text = read_ledger(pre), read_ledger(ledger)
        before = set(step_texts(pre_text))
        steps = step_texts(text)
        recorded = set(recorded_steps(ledger))
        with open(added_file(ledger), "ab") as f:
            f.write(record_lines(step for step in steps if step not in before
                                 and step not in recorded))
    except OSError as error:
        return unreadable(error)
    record_rewordings(ledger, pre_text, text)
    return 0


def record_rewordings(ledger, pre_text, text):
    """One `step-reworded from=<old> to=<new>` event per ledger position whose step text (as events name a step) the
    rewrite changed, when both ledgers hold the same number of steps; none otherwise, since positions pair only when
    nothing was inserted or removed. Written beside the ledger's `.tdd/`, for the issue its file name carries; a failed
    write is the event call's own stderr line and never changes the exit code."""
    old, new = [step.text for step in ledger_steps(pre_text)], [step.text for step in ledger_steps(text)]
    if len(old) != len(new):
        return
    issue = LEDGER_NAME.fullmatch(os.path.basename(ledger))
    run_context = event.context(tunables.with_values(VERI_ISSUE=issue.group(1)) if issue else tunables.environment())
    run = os.path.dirname(os.path.dirname(os.path.abspath(ledger)))
    for was, now in zip(old, new, strict=True):
        if was != now:
            event.mark_at(event.RunPlace(run, run_context), "step-reworded", ["from=" + was, "to=" + now])


def find_step(lines, needle):
    hits = [(i, STEP_RE.fullmatch(line)) for i, line in enumerate(lines)
            if STEP_RE.fullmatch(line) and needle in line]
    if not hits:
        print(f"ledger-growth.sh: no step matches: {needle}", file=sys.stderr)
        return None, 3
    if len(hits) > 1:
        print(f"ledger-growth.sh: needle matches {len(hits)} steps: {needle}", file=sys.stderr)
        for _, match in hits:
            print(f"  {match.group(4)}", file=sys.stderr)
        return None, 2
    return hits[0], 0


def reopen(ledger, needle, change):
    try:
        lines = read_ledger(ledger).split("\n")
    except OSError as error:
        return unreadable(error)
    hit, refusal = find_step(lines, needle)
    if refusal:
        return refusal
    i, match = hit
    step_body = body(match.group(4))
    if not is_skill_edit(step_body):
        print(f"ledger-growth.sh: not a skill-edit step: {step_body}", file=sys.stderr)
        return 2
    if match.group(2) == " ":
        print(f"ledger-growth.sh: step is not ticked: {step_body}", file=sys.stderr)
        return 3
    head, tag, k = step_body.rpartition(" " + CRITERION_TAG)
    head = head.removesuffix(" " + ADDED_MARK)
    skill_edit = " ⟦skill-edit⟧"
    kept = skill_edit if head.endswith(skill_edit) else ""
    head = head.removesuffix(kept)
    step = f"{head} change: {change}{kept} {ADDED_MARK}{tag}{k}"
    lines[i] = open_step_line(step)
    replace_ledger(ledger, "\n".join(lines))
    with open(added_file(ledger), "ab") as f:
        f.write(record_lines([step]))
    return 0


def unreadable(error):
    print(f"ledger-growth.sh: {error.filename}: {error.strerror}", file=sys.stderr)
    return 2


def main(argv):
    if len(argv) == 2 and argv[0] == "record-existing":
        return record_existing(argv[1])
    if len(argv) == 3 and argv[0] == "record-rewrite":
        return record_rewrite(argv[1], argv[2])
    if len(argv) == 4 and argv[0] == "reopen":
        return reopen(*argv[1:])
    if argv[:1] == ["plan-sha"] and len(argv) == 2:
        sha = plan_sha(sys.stdin.read(), argv[1])
        if sha is None:
            print("ledger-growth.sh: no plan commit in the log", file=sys.stderr)
            return 2
        print(sha)
        return 0
    if len(argv) != 2 or not argv[0] or not argv[1]:
        print(USAGE, file=sys.stderr)
        return 2
    return check_growth(argv[0], argv[1])


def check_growth(plan_ledger, ledger):
    try:
        plan_steps = step_texts(read_ledger(plan_ledger))
        steps = step_texts(read_ledger(ledger))
    except OSError as error:
        return unreadable(error)
    planned = set(plan_steps)
    try:
        recorded = recorded_steps(ledger)
    except OSError as error:
        return unreadable(error)
    unrecorded_new = [step for step in steps if step not in planned
                      and step not in recorded]
    off = [step for step in unrecorded_new if not is_added(step)]
    for step in off:
        print(f"ledger-growth.sh: step added without ⟦added⟧: {step}", file=sys.stderr)
    unrecorded = [step for step in unrecorded_new if is_added(step)]
    for step in unrecorded:
        print(f"ledger-growth.sh: step added without an add-ledger-step.sh record: {step}", file=sys.stderr)
    return 1 if off or unrecorded else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
