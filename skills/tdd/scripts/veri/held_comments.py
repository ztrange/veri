"""The texts comment.sh holds back for the next comment the run posts."""
import json
import pathlib

import event
import github
import park_issue
import run_dir


def held_file():
    return run_dir.run_file(".", "held-comments.jsonl")


def held_sections(path):
    file = pathlib.Path(path)
    lines = file.read_text().splitlines() if file.exists() else []
    held = [json.loads(line) for line in lines]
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
