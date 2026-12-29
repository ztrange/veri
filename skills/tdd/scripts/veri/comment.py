"""comment.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import functools
import json
import operator
import os
import sys
import tempfile

import detect_test_command
import event
import event_log
import github
import github_queue
import metrics as metrics_module
import paths
import restart_marker
import run_activity
import run_dir
import run_pins
from comment_reports import post_green, post_red, post_refactor, read_or_empty, with_note
from held_comments import comments_of, held_file, held_sections, hold, joined, keep_held, pieces
from ledger import handed_out, is_retired, ledger_steps
from run_end import MARKS, handback_may_stand, standing_mark

USAGE = ("usage: comment.sh <issue> <kind> [--note-file <path>] [--pr]  "
         "(kinds include bailed, stopped, revise <phase> <k>, test-change <file>::<case>...; --pr only with bailed)")

Comment = collections.namedtuple("Comment", "issue kind body")
Delivery = collections.namedtuple("Delivery", "journaled_url target limit queued")
VERIFY_REFACTOR = "verify-refactor"
BAILED = "bailed"
ENDING_KINDS = ("done", BAILED, "stopped")


def read_steps(issue):
    with open(run_dir.ledger(".", issue)) as f:
        return ledger_steps(f.read())


def held_off(top):
    return top is not None and github_queue.on_hold(top)


def post_and_record(comment, target=None):
    issue, kind, body = comment
    journaled_url = operator.methodcaller("rstrip", "\n") if kind == "step-done" else str
    held = None if target else held_file()
    uncarried = [piece for section in held_sections(held) for piece in pieces(*section)] if held else []
    *earlier, last = comments_of([(kind, body), *uncarried])
    limit = None if kind in ENDING_KINDS else 3
    send = functools.partial(deliver, Delivery(journaled_url, target, limit, queued=[]))
    for part in earlier:
        del uncarried[:len(part)]
        code = send(Comment(issue, part[0][0], joined(part)), taken=functools.partial(keep_held, held, uncarried))
        if code != 0:
            return code
    return send(Comment(issue, kind, joined(last)), taken=functools.partial(keep_held, held))


def deliver(delivery, comment, taken):
    """Post one comment or queue it, and journal it; calling <taken> once either has it. Saved entries go first, at most
    <limit> of them; when some stay, the comment is queued and its kind added to <queued>, which queues the next too."""
    journaled_url, target, limit, queued = delivery
    issue, kind, body = comment
    top = github_queue.root()
    addressed = github_queue.QueuedComment(target or issue, kind, body)
    refusals = []
    if queued or held_off(top):
        return queue(top, addressed, taken)
    if github_queue.pending(top):
        replayed = github_queue.replay(top, out=sys.stderr, refusals=refusals, limit=limit)
        if replayed == 2 and (github_queue.blocked(top)
                              or not (github.RATE_LIMIT in refusals or github_queue.down(top))):
            return 2
        if replayed in (1, 2):
            queued.append(kind)
            return queue(top, addressed, taken)
    try:
        url = github.gh_issue_comment(target or issue, github.published(body))
    except github.NoAnswer as refused:
        if top is None or not (refused.kind == github.RATE_LIMIT or github_queue.down(top)):
            raise
        code = queue(top, addressed, taken)
        if refused.kind == github.RATE_LIMIT:
            github_queue.hold_queue(top)
        return code
    taken()
    return event.append_at(event.RunPlace("", {}), "comment", [f"kind={kind}", f"url={journaled_url(url)}"])


def queue(top, comment, taken=lambda: None):
    """Queue the comment GitHub did not take, print `queued <key>` and journal it."""
    key = github_queue.queue_comment(top, comment)
    taken()
    sys.stdout.write("queued %s\n" % key)
    sys.stdout.flush()
    return event.append_at(event.RunPlace("", {}), "comment-queued", [f"kind={comment.kind}", f"key={key}"])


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
    record = read_or_empty(run_dir.run_file(".", "fails-at-base.record")).splitlines()
    notes = {(done[-1].text, "1"): "The test passed before the run too.",
             (done[-1].text, "2"): "The check against the code from before the run gave no result."}
    note = notes.get(tuple(record[::2]))
    if note:
        reason = f"{note}\n\n{reason}"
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


def post_test_change(issue, ids):
    cases = "".join(f"- {case}\n" for case in ids)
    body = f"### 🔎 verify-test-change — PASS\n\n{cases}\n{verdict_reason('test-change')}"
    return post_and_record(Comment(issue, "test-change", body))


def post_plan(issue):
    steps = read_steps(issue)
    with tempfile.TemporaryDirectory() as scratch:
        if held_off(github_queue.root()):
            body_file = run_dir.issue_file(".", issue, "-spec.md")
        else:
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


def head_ref():
    git_dir = ".git"
    if os.path.isfile(".git"):
        pointer = read_or_empty(".git").strip()
        git_dir = pointer.removeprefix("gitdir:").strip()
    return read_or_empty(os.path.join(git_dir, "HEAD")).strip()


def current_branch():
    return head_ref().removeprefix("ref: refs/heads/")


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
    top = github_queue.root()
    if pr and held_off(top):
        if not head_ref().startswith("ref: "):
            print("comment.sh: HEAD is on no branch, so no PR can have it as its head", file=sys.stderr)
            return 2
        queued = github_queue.QueuedComment(issue, BAILED, with_note(heading, note_file), head=current_branch())
        return queue(top, queued)
    target = run_pr_number() if pr else None
    if pr and target is None:
        return 2
    return post_and_record(Comment(issue, BAILED, with_note(heading, note_file)), target=target)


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


def issue_only_poster(rest):
    posters = {"verify-plan": post_verify_plan, "pin": post_pin, "retire": post_retire, "plan": post_plan}
    return posters.get(rest[0]) if len(rest) == 1 else None


def main(argv):
    if len(argv) == 5 and argv[1:4] == [BAILED, "--pr", "--note-file"]:
        return post_bailed(argv[0], argv[4], pr=True)
    if len(argv) == 4 and argv[1] == BAILED and argv[2] == "--note-file":
        return post_bailed(argv[0], argv[3])
    poster = issue_only_poster(argv[1:])
    if poster:
        return poster(argv[0])
    if argv[1:] == [VERIFY_REFACTOR, "--skipped"]:
        return post_verify_skipped()
    if argv[1:2] == ["test-change"]:
        return post_test_change(argv[0], argv[2:])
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
