"""The posting of one comment on a run's issue: posted or queued, and journaled."""
import collections
import functools
import operator
import sys

import event
import github
import github_queue
from held_comments import comments_of, held_file, held_sections, joined, keep_held, pieces

Comment = collections.namedtuple("Comment", "issue kind body")
Delivery = collections.namedtuple("Delivery", "journaled_url target limit queued")
ENDING_KINDS = ("done", "bailed", "stopped")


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


def send_parts(comment, target=None):
    journaled_url = operator.methodcaller("rstrip", "\n") if comment.kind == "step-done" else str
    limit = None if comment.kind in ENDING_KINDS else 3
    held = None if target else held_file()
    uncarried = [piece for section in held_sections(held) for piece in pieces(*section)] if held else []
    *earlier, last = comments_of([(comment.kind, comment.body), *uncarried])
    delivery = Delivery(journaled_url, target, limit, queued=[])
    codes = []
    for part in earlier:
        del uncarried[:len(part)]
        codes.append(deliver(delivery, comment._replace(kind=part[0][0], body=joined(part)),
                             taken=functools.partial(keep_held, held, uncarried)))
    codes.append(deliver(delivery, comment._replace(body=joined(last)), taken=functools.partial(keep_held, held)))
    return max(codes)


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
