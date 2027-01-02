"""status.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import glob
import io
import json
import os
import re
import subprocess
import sys
import time

import decision_log
import event_log
import github
import github_issues
import run_dir
import run_end
import stack_branch
import status_stack
import tunables
from event_log import read_events, usage_totals
from journal_files import journals, run_name
from ledger import ledger_steps
from pid_file import conductor_alive, live_conductor
from run_activity import activity
from solvable_issues import priority_label, solvable
from status_recover import recover
from status_snapshot import (
    eta_range,
    read_snapshot,
    refresh_if_stale,
    snapshot_line,
    status_last_path,
    status_last_queue,
    status_last_time,
    unjournaled_notes,
    zone_line,
)
from status_stack import ISO_UTC, stack_figures, stack_lines, waiting_lines


def run_activity(run, as_json=False, closed=False):
    """The activity line for one run."""
    a = activity(run, closed)
    if as_json:
        return json.dumps({"phase": a.phase, "actor": a.actor, "leaf": a.leaf, "elapsed_seconds": a.elapsed_seconds,
                           "attempts": a.attempts, "dollars": round(a.dollars, 2), "tokens": a.tokens,
                           "state": a.state, "pr": a.pr, "bail_phase": a.bail_phase,
                           "classification": a.classification, "stop_mode": a.stop_mode, "cause": a.cause})
    return "%s  %s  %s %ds  attempt %d  $%.2f  %d tokens  %s" % (a.phase, a.actor, a.leaf, a.elapsed_seconds,
           a.attempts, a.dollars, a.tokens, a.detail)


def scope_totals(name, solvable, runs, as_json=False, bare=0):
    """The scope totals line over every run's events."""
    attempted, done, bailed, wall = bare, 0, 0, 0
    dollars = 0.0
    for run in runs:
        try:
            events = read_events(event_log.path(run))
            end = run_end.run_end(run)[2].get("event")
        except FileNotFoundError:
            continue
        attempted += 1
        dollars += usage_totals(events)[0]
        done += end == "done"
        bailed += end == "bail"
        timed = [e for e in events if "ts" in e]
        if timed:
            wall += int(timed[-1]["ts"]) - int(timed[0]["ts"])
    if as_json:
        return json.dumps({"name": name, "attempted": attempted, "done": done,
                           "bailed": bailed, "wall_seconds": wall, "dollars": round(dollars, 2),
                           "solvable": int(solvable) if solvable.isdigit() else solvable})
    return "scope %s  attempted %d  done %d  bailed %d  wall %ds  $%.2f  solvable %s" % (
        name, attempted, done, bailed, wall, dollars, solvable)


def issue_states():
    """{issue number: "open" | "closed"} from one gh call, empty when gh gave no answer."""
    try:
        answer = github_issues.gh_issue_list("--state", "all", "--limit", "1000", "--json", "number,state")
        return {str(i["number"]): i["state"].lower() for i in json.loads(answer)}
    except (github.NoAnswer, ValueError, TypeError):
        return {}


def run_object(issue, title, branch, step, activity, states):
    """One run's --json object: the ledger fields, then the activity object's."""
    run = {"issue": issue, "title": title, "branch": branch, "step": step,
           "issue_state": states.get(issue, "unknown")}
    run.update(json.loads(activity) if activity else {})
    if run["issue_state"] == "closed":
        run["state"] = "closed"
    return json.dumps(run)


def step_of_total(text):
    """"<n> of <m>": the step pending refactor, else the first open step of the ledger's <m>, or <m> when none is
    open."""
    records = ledger_steps(text)
    total = records[-1].number if records else "0"
    step = next((r.number for r in records if r.pending == "1"), None) \
        or next((r.number for r in records if r.state == "open" and r.kind != "human-owed"), total)
    return "%s of %s" % (step, total)


def branch_of(run):
    return subprocess.run(["git", "-C", run, "symbolic-ref", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def solvable_count(name):
    """"<count>" solvable_issues lists for scope <name>, or "?" when it gave no answer."""
    priority = priority_label()
    if priority is None:
        return "?"
    code, numbers = solvable(name, priority)
    if code == 0:
        return str(len(numbers))
    if code == 3:
        return "0"
    return "?"


USAGE = ("usage: status.sh [--json] [--scope <name>] [--watch [seconds]] | status.sh --report"
         " | status.sh --recover dev [--lane <lane>]")


def parse_args(argv):
    """(json, scope, watch seconds or None), or None for an unknown option."""
    scope, as_json, watch = tunables.read("VERI_LABEL"), False, None
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--watch":
            watch = 2
            if args and re.fullmatch(r"[0-9]+", args[0]):
                watch = int(args.pop(0))
        elif arg == "--json":
            as_json = True
        elif arg == "--scope":
            scope = args.pop(0) if args else ""
        else:
            sys.stderr.write("status.sh: unknown option '%s'\n%s\n" % (arg, USAGE))
            return None
    return as_json, scope, watch


def read_plan(run):
    """(issue, title, step) from <run>'s plan, or None when it has none."""
    ledger = run_dir.ledger(run, os.path.basename(run))
    if not os.path.isfile(ledger):
        return None
    try:
        with open(ledger) as f:
            text = f.read()
    except FileNotFoundError:
        return None
    return (*plan_heading(text), step_of_total(text))


def plan_heading(text):
    """(issue, title) from the first line of a plan's <text>."""
    heading = text.split("\n", 1)[0]
    if heading.startswith("# Plan for #"):
        heading = heading[len("# Plan for #"):]
    parts = heading.split(" — ", 1)
    return parts[0], parts[-1]


def read_run(run, as_json, states):
    """((issue, title, branch, step, activity), journaled, bare) for the run at <run>, or None when it is not
    listed."""
    if not os.path.basename(run).isdigit():
        return None
    branch = branch_of(run)
    plan = read_plan(run)
    issue, title, step = plan or ("", "", "")
    activity, journaled, bare = "", False, False
    has_events = os.path.isfile(event_log.path(run))
    if has_events or live_conductor(run):
        try:
            activity = run_activity(run, as_json, states.get(issue) == "closed")
            journaled, bare = has_events, not has_events
            if not as_json:
                activity = "  " + activity
        except TypeError:
            print("unreadable run %s: %s" % (run, event_log.path(run)), file=sys.stderr)
            return None
        except (FileNotFoundError, ValueError):
            activity = ""
            if has_events:
                print("unreadable run %s: %s" % (run, event_log.path(run)), file=sys.stderr)
    else:
        bare = plan is not None
    if plan is None:
        if not activity:
            return None
        issue = os.path.basename(run)
    return (issue, title, branch, step, activity), journaled, bare


def render(as_json, scope, read_states=True, stack=False):
    """Print every run (and, with <stack> and <as_json>, the stack's figures under a `stack` key where a stack is
    named); the exit code."""
    main_tree = run_dir.main_tree(missing="")
    member = stack_member(main_tree) if stack and as_json else ""
    runs = sorted(glob.glob(os.path.join(run_dir.worktrees(main_tree), "*", ""))) if main_tree else []
    if not runs:
        print('{"runs": [], "scope": null%s}' % member if as_json else "no runs")
        return 3
    events, run_objects, bare = [], [], 0
    states = issue_states() if read_states else {}
    for run in runs:
        run = run.rstrip("/")
        found = read_run(run, as_json, states)
        if found is None:
            continue
        shown, journaled, unjournaled = found
        if journaled:
            events.append(run)
        bare += unjournaled
        if as_json:
            run_objects.append(run_object(*shown, states))
        else:
            print("#%s  %s  %s  step %s%s" % shown)
    scope_line = None
    if scope:
        scope_line = scope_totals(scope, solvable_count(scope), events, as_json, bare)
    if as_json:
        print('{"runs": [%s], "scope": %s%s}' % (",".join(run_objects), scope_line or "null", member))
    elif scope_line is not None:
        print(scope_line)
    return 0


def stack_member(root):
    """`, "stack": {...}`, the stack's figures as --json carries them, every one null when the stack could not be read
    (the reason on stderr); "" where no stack is named."""
    try:
        span = status_stack.stack_span(root)
    except stack_branch.Refused as refused:
        print("status.sh: the stack could not be read: %s" % refused, file=sys.stderr)
        return ', "stack": ' + json.dumps(stack_figures(root, None))
    return ', "stack": ' + json.dumps(stack_figures(root, span)) if span else ""


def json_document(scope=None, read_states=True):
    """(exit code, the --json document) as main(["--json"]) would print it."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = render(True, tunables.read("VERI_LABEL") if scope is None else scope, read_states)
    return code, out.getvalue()


def watch_loop(seconds, as_json, scope):
    while True:
        frame = io.StringIO()
        with contextlib.redirect_stdout(frame):
            render(as_json, scope)
        sys.stdout.write("\033[H\033[2J%s\n" % frame.getvalue().rstrip("\n"))
        sys.stdout.flush()
        time.sleep(seconds)


def opted_in_issues():
    label = tunables.get("VERI_LABEL")
    issues = read_snapshot()["issues"]
    return label, issues, [i for i in issues if i["state"] == "OPEN" and label in [x["name"] for x in i["labels"]]]


def queue_counts():
    try:
        label, issues, opted_in = opted_in_issues()
    except OSError:
        return ""
    state = {i["number"]: i["state"] for i in issues}
    text = "\n%d %s" % (len(opted_in), label)
    last = status_last_queue()
    if label in last:
        text += " %+d" % (len(opted_in) - last[label])
    if opted_in:
        text += "\nETA " + eta_range(len(opted_in))
    for i in opted_in:
        for b in i["blockedBy"]:
            if state.get(b) == "OPEN":
                text += "\n#%d blocked by #%d" % (i["number"], b)
    return text


def landed_lines():
    root = run_dir.main_tree(missing="")
    since = status_last_time()
    lines = git_tags(root, "%(refname:short)  %(creatordate:format-local:%Y-%m-%d %H:%M)  %(contents:subject)")
    if since is not None:
        cut = tags_created_since(root, since)
        lines = [line for line in lines if line.split()[0] in cut]
    return "\n".join(lines) or "none"


def git_tags(root, fmt):
    return subprocess.run(["git", "-C", root, "tag", "--list", "--format=" + fmt],
                          capture_output=True, text=True).stdout.splitlines()


def tags_created_since(root, since):
    return {line.split()[1] for line in git_tags(root, "%(creatordate:unix) %(refname:short)")
            if int(line.split()[0]) >= since}


def sum_since(events, since, value=lambda e: 1):
    return sum(value(e) for e in events if e["ts"] > since)


def refusal_lines():
    since = status_last_time() or 0
    refusals = ["  %s %s: %s" % (run_name(path), e["check"], e.get("detail", e.get("cause", "")))
                for path, events in journals() for e in events
                if e.get("event") == "preflight-refused" and e["ts"] > since]
    return "\n".join(["preflight refusals: %d" % len(refusals)] + refusals)


def running_lines():
    blocks = []
    since = status_last_time()
    for path, events in journals():
        def of(kind, events=events):
            return [e for e in events if e.get("event") == kind]
        starts = of("conductor-start")
        if starts and conductor_alive(starts[-1]):
            name = run_name(path)
            name += " %dm" % ((int(events[-1]["awake"]) - int(events[0]["awake"])) // 60)
            plans = of("plan")
            if plans:
                name += " %d/%s" % (len(of("step-done")), plans[-1]["steps"])
                if since is not None:
                    name += " +%d" % sum_since(of("step-done"), since)
            launches = of("launch")
            if launches:
                phase = launches[-1]["phase"]
                tries = sum(1 for e in launches if e["phase"] == phase)
                name += " %s attempt %d" % (phase, tries)
            verdicts = [e["verdict"] for e in of("verdict")]
            if verdicts:
                name += " PASS %d REJECT %d" % (verdicts.count("PASS"), verdicts.count("REJECT"))
            usage = of("usage")
            dollars = sum(float(e["total_cost_usd"]) for e in usage)
            if dollars:
                name += " | total | $%.2f" % dollars
                if since is not None:
                    name += " +$%.2f" % sum_since(usage, since, lambda e: float(e["total_cost_usd"]))
            models = {}
            for e in launches:
                if "model" in e:
                    models["revise" if e["name"].startswith("revise") else e["actor"]] = e["model"]
            name += "".join(" %s %s" % (r, m) for r, m in models.items())
            passes = of("refactor") + of("structural-pass")
            if passes:
                landed = [int(e.get("transforms", 0)) for e in passes]
                name += " refactor %d passes %d transforms %d landed nothing" % (
                    len(passes), sum(landed), landed.count(0))
                reasons = {}
                for e in passes:
                    if "stopped" in e:
                        reasons[e["stopped"]] = reasons.get(e["stopped"], 0) + 1
                name += "".join(" %s %d" % (r, n) for r, n in reasons.items())
            blocks.append(name)
    return "\n".join(blocks) or "none"


def main(argv):
    if len(argv) == 2 and argv[0] == "--recover":
        return recover(argv[1])
    if len(argv) == 4 and argv[0] == "--recover" and argv[2] == "--lane":
        return recover(argv[1], argv[3])
    if list(argv) == ["--report"]:
        refresh_if_stale()
        # The window's next start is taken before the decision log is read, and written floored to the second, which
        # the decisions are compared against with >=: one recorded at a boundary may be listed twice, never zero times.
        read_at = time.time()
        span, unread = None, None
        try:
            span = status_stack.stack_span(run_dir.main_tree(missing=""))
        except stack_branch.Refused as refused:
            unread = "the stack could not be read: %s" % refused
        try:
            waiting = waiting_lines(span[0] if span else None, unread)
        except decision_log.Malformed as bad:
            print("status.sh: %s is not a decision record" % bad.where, file=sys.stderr)
            return 2
        except decision_log.Unreadable as bad:
            print("status.sh: cannot read the decision log %s: %s" % (bad.path, bad.reason), file=sys.stderr)
            return 2
        if unread:
            print("status.sh: " + unread, file=sys.stderr)
        stack = ("\n\nStack\n" + "\n".join(stack_lines(stack_figures(run_dir.main_tree(missing=""), span)))
                 if span or unread else "")
        print("%s\nLanded\n%s%s\n\nRunning\n%s\n\nQueue\n%s%s\n\nWaiting\n%s"
              % (zone_line(), landed_lines(), stack, running_lines(), snapshot_line(), queue_counts(),
                 waiting + "\n" + refusal_lines())
              + unjournaled_notes())
        queue = {}
        try:
            label, _issues, opted_in = opted_in_issues()
            queue[label] = len(opted_in)
        except OSError:
            pass
        os.makedirs(os.path.dirname(status_last_path()), exist_ok=True)
        with open(status_last_path(), "w") as f:
            json.dump({"time": time.strftime(ISO_UTC, time.gmtime(read_at)), "queue": queue}, f)
        return 0
    parsed = parse_args(argv)
    if parsed is None:
        return 2
    as_json, scope, watch = parsed
    if watch is not None:
        watch_loop(watch, as_json, scope)
    return render(as_json, scope, stack=True)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
