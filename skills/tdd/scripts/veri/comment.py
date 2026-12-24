"""comment.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import functools
import json
import operator
import os
import pathlib
import sys
import tempfile

import detect_test_command
import event
import event_log
import github
import github_queue
import metrics as metrics_module
import park_issue
import paths
import restart_marker
import run_activity
import run_dir
import run_pins
from ledger import handed_out, is_retired, ledger_steps
from report import report_values
from run_end import MARKS, handback_may_stand, standing_mark

USAGE = ("usage: comment.sh <issue> <kind> [--note-file <path>] [--pr]  "
         "(kinds include bailed, stopped, revise <phase> <k>; --pr only with bailed)")

Comment = collections.namedtuple("Comment", "issue kind body")
VERIFY_REFACTOR = "verify-refactor"


def read_or_empty(path):
    try:
        with open(path) as f:
            return f.read()
    except FileNotFoundError:
        return ""


def with_note(body, note_file):
    if note_file:
        with open(note_file) as f:
            body += f"\n{f.read()}"
    return body


def read_steps(issue):
    with open(run_dir.ledger(".", issue)) as f:
        return ledger_steps(f.read())


def held_file():
    return run_dir.run_file(".", "held-comments.jsonl")


def held_sections(path):
    held = [json.loads(line) for line in read_or_empty(path).splitlines()]
    return [(section["kind"], section["body"]) for section in held]


def joined(sections):
    return "\n".join(body for _, body in sections)


def pieces(kind, body):
    """One section as consecutive sections of its kind, each a comment GitHub takes."""
    text = github.published(body)
    if park_issue.fits(text):
        return [(kind, body)]
    half = len(text) // 2
    return [*pieces(kind, text[:half]), *pieces(kind, text[half:])]


def comments_of(sections):
    """<sections> as comments GitHub takes, in posting order; the first section leads the last one."""
    own, *held = sections
    comments = [[]]
    for section in reversed([*held, own]):
        if comments[0] and not park_issue.fits(github.published(joined([section, *comments[0]]))):
            comments.insert(0, [])
        comments[0].insert(0, section)
    comments[-1].insert(0, comments[-1].pop())
    return comments


def keep_held(path, sections=()):
    """Leave <sections> alone in the held file <path>; with none, remove it."""
    if not path:
        return
    if sections:
        pathlib.Path(path).write_text("".join(json.dumps({"kind": k, "body": b}) + "\n" for k, b in sections))
    else:
        pathlib.Path(path).unlink(missing_ok=True)


def hold(kind, body):
    """Keep <body> for the next comment the run posts, and journal it."""
    path = held_file()
    keep_held(path, [*held_sections(path), (kind, github.published(body))])
    return event.append_at(event.RunPlace("", {}), "comment-held", [f"kind={kind}"])


def post_and_record(comment, target=None):
    issue, kind, body = comment
    journaled_url = operator.methodcaller("rstrip", "\n") if kind == "step-done" else str
    held = None if target else held_file()
    uncarried = [piece for section in held_sections(held) for piece in pieces(*section)] if held else []
    *earlier, last = comments_of([(kind, body), *uncarried])
    for part in earlier:
        del uncarried[:len(part)]
        code = deliver(Comment(issue, part[0][0], joined(part)), journaled_url, target,
                       functools.partial(keep_held, held, uncarried))
        if code != 0:
            return code
    return deliver(Comment(issue, kind, joined(last)), journaled_url, target, functools.partial(keep_held, held))


def deliver(comment, journaled_url, target, taken):
    """Post one comment or queue it, and journal it; calling <taken> once either has it."""
    issue, kind, body = comment
    top = github_queue.root()
    refusals = []
    if github_queue.pending(top) and github_queue.replay(top, out=sys.stderr, refusals=refusals) == 2:
        if github_queue.blocked(top) or not (github.RATE_LIMIT in refusals or github_queue.down(top)):
            return 2
        return queue(top, target or issue, kind, body, taken)
    try:
        url = github.gh_issue_comment(target or issue, github.published(body))
    except github.NoAnswer as refused:
        if top is None or not (refused.kind == github.RATE_LIMIT or github_queue.down(top)):
            raise
        return queue(top, target or issue, kind, body, taken)
    taken()
    return event.append_at(event.RunPlace("", {}), "comment", [f"kind={kind}", f"url={journaled_url(url)}"])


def queue(top, issue, kind, body, taken=lambda: None):
    """Queue the comment GitHub did not take, print `queued <key>` and journal it."""
    key = github_queue.queue_comment(top, issue, kind, body)
    taken()
    sys.stdout.write("queued %s\n" % key)
    sys.stdout.flush()
    return event.append_at(event.RunPlace("", {}), "comment-queued", [f"kind={kind}", f"key={key}"])


def render_metrics(issue):
    code, rendered, err = metrics_module.rendered(issue)
    sys.stderr.write(err)
    return code, rendered


def load_done():
    done = event_log.last(".", "done", skip_unreadable=True)
    if done is None:
        # run-finished.sh's standing rule: a hand-back counts only while nothing later ended or resumed the run
        events = event_log.events(".", skip_unreadable=True)
        standing = standing_mark(events, (*MARKS, "vish-handback"))
        if standing.get("event") == "vish-handback" and standing.get("outcome") == "pr-ready":
            # and, as run_finished.py reads it, only a bailed (or bailed-then-stale) run's: a stop or refusal is not one
            if handback_may_stand(run_activity.state("."), events):
                done = standing
            else:
                print("comment.sh: the pr-ready vish-handback stands, but the run is not bailed, so it is not done",
                      file=sys.stderr)
                return None, 2
    if done is None:
        print("comment.sh: no done event in .tdd/events.jsonl, so there is no pr-url to post", file=sys.stderr)
        return None, 2
    return done, 0


def post_done(issue):
    done, code = load_done()
    if done is None:
        return code
    pr = done.get("pr")
    if pr is None:
        print(f"comment.sh: the {done['event']} event has no pr key, so there is no pr-url to post", file=sys.stderr)
        return 2
    metrics = read_or_empty(run_dir.issue_file(".", issue, "-metrics.md"))
    if not metrics.startswith("### 📊 Metrics"):
        code, metrics = render_metrics(issue)
        if code != 0 or not metrics.startswith("### 📊 Metrics"):
            metrics = f"metrics could not be rendered: metrics.sh exited {code}"
    pinned = run_pins.skip_verify(issue, ".", unreadable_raises=True)
    if pinned:
        metrics = f"{metrics.rstrip()}\n⚠️ Unverified phases: {pinned}\n"
    if os.path.isfile(run_dir.run_file(".", "stop")):
        metrics = f"{metrics.rstrip()}\nA stop arrived after the last step, so the run finished rather than pausing.\n"
    return post_and_record(Comment(issue, "done", f"### ✅ Done — {pr}\n\n{metrics}"))


def read_report(path, keys):
    """{key: value} of each key's last `KEY: value` line; a key with none is absent."""
    text = read_or_empty(path)
    found = {key: report_values(text, key, occurrence="last", splitlines=True) for key in keys}
    return {key: value for key, value in found.items() if value is not None}


def missing_line(path, key):
    print(f"comment.sh: {path} has no {key}: line", file=sys.stderr)
    return 2


def missing_file(path):
    print(f"comment.sh: {path} is missing", file=sys.stderr)
    return 2


def load_report(path, keys, optional=()):
    if not os.path.exists(path):
        return None, missing_file(path)
    report = read_report(path, keys + optional)
    for key in keys:
        if key not in report:
            return None, missing_line(path, key)
    return report, 0


def post_red(issue, note_file=None):
    red_out = ".tdd/develop-red.out"
    report, code = load_report(red_out, ("TEST_PATH", "TARGET_TEST", "FAIL_OUTPUT", "PREDICTED_FAILURE"),
                               ("PREDICTION", "PREDICTION_NOTE"))
    if report is None:
        return code
    verdict = "prediction matched"
    prediction = report.get("PREDICTION", "").partition(" ")[0]
    if prediction[-1:] in (",", "."):
        prediction = prediction[:-1]
    if prediction == "DIVERGED":
        if "PREDICTION_NOTE" not in report:
            return missing_line(red_out, "PREDICTION_NOTE")
        verdict = f"prediction diverged\n\n{report['PREDICTION_NOTE']}"
    body = (f"### 🔴 Red\n\nTest: {report['TEST_PATH']} :: {report['TARGET_TEST']}\n\n"
            f"Failing output: {report['FAIL_OUTPUT']}\n\n"
            f"PREDICTED_FAILURE: {report['PREDICTED_FAILURE']}\n\n{verdict}\n")
    return hold("red", with_note(body, note_file))


SWITCHED_OFF = "SKIPPED (switched off)"


def verdict_file(phase):
    return read_or_empty(run_dir.run_file(".", f"verdict-{phase}.exit")).strip()


def verdict_reason(phase):
    if verdict_file(phase) == "skipped":
        return ""
    return read_or_empty(run_dir.run_file(".", f"verify-{phase}.reason"))


def verdict_word(phase):
    return {"1": "REJECT", "skipped": SWITCHED_OFF}.get(verdict_file(phase), "PASS")


def post_verify(issue, kind):
    phase = kind.removeprefix("verify-")
    reason = verdict_reason(phase)
    verdict = verdict_word(phase)
    body = f"### 🔎 {kind} — {verdict}\n\n{reason}"
    if verdict == "REJECT":
        return post_and_record(Comment(issue, kind, body))
    return hold(kind, body)


def post_green(issue, note_file=None):
    green_out = ".tdd/develop-green.out"
    report, code = load_report(green_out, ("IMPL_PATH", "SUITE"))
    if report is None:
        return code
    body = f"### 🟢 Green\n\nImplementation: {report['IMPL_PATH']}\n\nSuite: {report['SUITE']}\n"
    return hold("green", with_note(body, note_file))


def post_refactor(issue, note_file=None):
    refactor_out = ".tdd/develop-refactor.out"
    if not os.path.exists(refactor_out):
        return missing_file(refactor_out)
    report = read_or_empty(refactor_out)
    transforms = report_values(report, "RESULT", splitlines=True)
    flagged = "".join(f"triangulation flagged: {flags}\n" for flags in report_values(report, "FLAGS", splitlines=True)
                      if flags.startswith(("overfit:", "overfit |")))
    if transforms == ["nothing left to tidy"]:
        content = "no refactor warranted\n"
    else:
        content = "".join(f"- {t}\n" for t in transforms)
    body = with_note(f"### 🛠️ Refactor\n\n{content}{flagged}", note_file)
    return hold("refactor", body)


def post_revised(issue, phase):
    reason = verdict_reason(phase)
    verdict = SWITCHED_OFF if verdict_file(phase) == "skipped" else "PASS"
    body = f"### 🔎 verify-{phase} (revised) — {verdict}\n\n{reason}"
    return post_and_record(Comment(issue, "verify-revised", body))


def post_revise(issue, phase, attempt):
    """REVISE.md sub-step 2's mirror of attempt <attempt>: the rejection reason verbatim (PRD 038.9)."""
    import tunables
    budget = tunables.get("REVISE_BUDGET", unless_empty=True)
    body = (f"### ♻️ Revise {phase} — attempt {attempt}/{budget}\n\n"
            + read_or_empty(run_dir.run_file(".", f"verify-{phase}.reason")))
    return post_and_record(Comment(issue, "revise", body))


def post_pin(issue):
    """PIN.md's PASS mirror: the step just pinned, the last done one, and why it already holds."""
    done = [r for r in read_steps(issue) if r.state == "done"]
    reason = f"verify-pin — {SWITCHED_OFF}\n" if verdict_file("pin") == "skipped" else verdict_reason("pin")
    return post_and_record(Comment(issue, "pin", f"### 📌 Already satisfied — {done[-1].text}\n\n{reason}"))


def post_retire(issue):
    """The HOLDS retire mirror (PIN.md, SKILL.md): the last retired step, and the verify-pin reason."""
    retired = [r for r in read_steps(issue) if r.state == "done" and is_retired(r.text)]
    if not retired:
        print(f"comment.sh: the ledger of #{issue} holds no retired step", file=sys.stderr)
        return 2
    body = f"### 🪦 Retired — {retired[-1].text}\n\n{verdict_reason('pin')}"
    return post_and_record(Comment(issue, "retire", body))


def post_verify_skipped():
    return hold(VERIFY_REFACTOR, f"### 🔎 {VERIFY_REFACTOR} — SKIPPED (nothing landed)")


def post_plan(issue):
    steps = read_steps(issue)
    with tempfile.TemporaryDirectory() as scratch:
        body_file = os.path.join(scratch, "body")
        with open(body_file, "w") as f:
            f.write(github.gh_issue_view(issue, "body"))
        command = detect_test_command.resolved("fast", body_file, ".")
    if command is None:
        print("comment.sh: no fast-tier command found", file=sys.stderr)
        return 2
    listed = "".join(f"- {r.text}\n" for r in steps)
    body = f"### 🗺️ Plan\n\n{listed}\nTest command: {os.fsdecode(command)}\n"
    return post_and_record(Comment(issue, "plan", body))


def post_verify_plan(issue):
    reason = read_or_empty(run_dir.run_file(".", "verify-plan.reason"))
    verdict = verdict_word("plan")
    return post_and_record(Comment(issue, "verify-plan", f"### 🗺️ verify-plan — {verdict}\n\n{reason}"))


def post_resuming(issue, note_file=None):
    steps = read_steps(issue)
    pending = next((r.text for r in steps if handed_out(r)), None)
    heading = "### ▶️ Resuming\n" if pending is None else f"### ▶️ Resuming\n\n{pending}\n"
    return post_and_record(Comment(issue, "resuming", with_note(heading, note_file)))


def current_branch():
    git_dir = ".git"
    if os.path.isfile(".git"):
        pointer = read_or_empty(".git").strip()
        git_dir = pointer.removeprefix("gitdir:").strip()
    head = read_or_empty(os.path.join(git_dir, "HEAD")).strip()
    return head.removeprefix("ref: refs/heads/")


def run_pr_number():
    branch = current_branch()
    prs = json.loads(github.gh_api(github.head_pulls_path(branch)).stdout)
    if not prs:
        print(f"comment.sh: no PR has {branch} as its head", file=sys.stderr)
        return None
    return prs[0]["number"]


def last_event(name):
    return event_log.last(".", name)


def event_before_last(name):
    before = None
    previous = None
    for e in event_log.read_events(".tdd/events.jsonl"):
        if e.get("event") == name:
            before = previous
        previous = e
    return before


def post_bailed(issue, note_file, pr=False):
    bail = last_event("bail")
    if bail is None:
        print("comment.sh: no bail event in .tdd/events.jsonl", file=sys.stderr)
        return 2
    heading = f"### ⛔ Bailed — {bail['phase']} ({bail['classification']} failure)\n"
    target = run_pr_number() if pr else None
    if pr and target is None:
        return 2
    return post_and_record(Comment(issue, "bailed", with_note(heading, note_file)), target=target)


def restart_pending():
    # An empty, non-digit or unreadable marker counts as dead: SCRIPTS.md's comment entry.
    return restart_marker.in_flight(".", unreadable=False)


def post_stopped(issue, note_file=None):
    stop = last_event("stop")
    if stop is None:
        print("comment.sh: no stop event in .tdd/events.jsonl", file=sys.stderr)
        return 2
    if restart_pending():
        return 0
    code, rendered = render_metrics(issue)
    metrics = rendered if code == 0 else f"metrics could not be rendered: metrics.sh exited {code}\n"
    body = f"### ⏹️ Stopped — {stop['mode']}\n\n{metrics}\nat={stop['at']}\n"
    before = event_before_last("stop")
    if before is not None and before.get("event") == "push-rejected":
        body += f"push=rejected sha={before['remote_sha']}\n"
    scripts = paths.resolved_scripts_of(__file__)
    body += f"branch={current_branch()}\nworktree={os.getcwd()}\n{scripts}/run-conductor.sh {issue}\n"
    return post_and_record(Comment(issue, "stopped", with_note(body, note_file)))


def post_step_done(issue, note_file=None):
    done = [r for r in read_steps(issue) if r.state == "done"]
    body = f"### ✅ Step done\n\n{done[-1].text}\n"
    return post_and_record(Comment(issue, "step-done", with_note(body, note_file)))


def main(argv):
    if len(argv) == 5 and argv[1:4] == ["bailed", "--pr", "--note-file"]:
        return post_bailed(argv[0], argv[4], pr=True)
    if len(argv) == 4 and argv[1] == "bailed" and argv[2] == "--note-file":
        return post_bailed(argv[0], argv[3])
    if argv[1:] == ["verify-plan"]:
        return post_verify_plan(argv[0])
    if argv[1:] == ["pin"]:
        return post_pin(argv[0])
    if argv[1:] == ["retire"]:
        return post_retire(argv[0])
    if argv[1:] == ["plan"]:
        return post_plan(argv[0])
    if argv[1:] == [VERIFY_REFACTOR, "--skipped"]:
        return post_verify_skipped()
    if len(argv) == 4 and argv[1] == "revise":
        return post_revise(argv[0], argv[2], argv[3])
    if len(argv) == 3 and argv[1] == "verify-revised":
        return post_revised(argv[0], argv[2])
    noted = {"green": post_green, "red": post_red, "refactor": post_refactor, "resuming": post_resuming,
             "stopped": post_stopped, "step-done": post_step_done}
    if len(argv) in (2, 4) and argv[1] in noted and (len(argv) == 2 or argv[2] == "--note-file"):
        return noted[argv[1]](argv[0], *argv[3:])
    if len(argv) == 2 and argv[1] in ("verify-red", "verify-green", VERIFY_REFACTOR):
        return post_verify(argv[0], argv[1])
    if len(argv) == 2 and argv[1] == "done":
        return post_done(argv[0])
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
