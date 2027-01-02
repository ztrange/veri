"""What the in-process cases for veri/wait_ci.py share: its process fake and the documents gh answers."""
import json
import re
import sys

USAGE = "usage: wait-ci.sh <pr-url> [slice-seconds] [total-seconds] [head-sha] | --fresh-window <head-sha>\n"


def unsized(line):
    """<line> with a check-runs read's `per_page=100` struck from its query."""
    return re.sub(r"(/check-runs\?)per_page=100&|(/check-runs\?\S*)&per_page=100(?!\S)", r"\1\2", line)


def make_fake_processes(fake_processes):
    """conftest's fake, answering and recording a check-runs read as `unsized`."""
    recorded = []

    def unsizing(what):
        if isinstance(what, list):
            return [unsizing(each) for each in what]

        def answering(line, **kwargs):
            line = recorded[-1][-1] = unsized(line)
            if isinstance(what, BaseException) or isinstance(what, type) and issubclass(what, BaseException):
                raise what
            return what(line, **kwargs) if callable(what) else what
        return answering

    def install(answer):
        recorded.append(fake_processes(unsizing(answer)))
        return recorded[-1]

    def answers(table, default=None, exact=False):
        keys = {}
        for prefix, what in table.items():
            sized = (prefix, prefix.replace("/check-runs?", "/check-runs?per_page=100&"))
            if "/check-runs?" in prefix:
                sized += (prefix + "&per_page=100",)
            keys.update({key: unsizing(what) for key in sized})
        fake = fake_processes.answers(keys, default=None if default is None else unsizing(default), exact=exact)
        recorded.append(fake.calls)
        return fake

    install.answers = answers
    return install


def kept(tdd, deep=False):
    """The entries of <tdd> (every file under it when <deep>) but `events.jsonl`, which holds the ci-wait stage's lines
    (#4230), not a mark wait-ci.sh keeps."""
    return [p for p in (tdd.rglob("*") if deep else tdd.iterdir())
            if p.name != "events.jsonl" and (p.is_file() or not deep)]


PR = "https://github.com/o/r/pull/1"


SHA = "abc123" * 6 + "abc1"


PULL = "gh api repos/o/r/pulls/1"


PAGE_1 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=1"


PAGE_2 = f"gh api repos/o/r/commits/{SHA}/check-runs?page=2"


STATUS = f"gh api repos/o/r/commits/{SHA}/status"


UNREADABLE = f"wait-ci.sh: could not read the checks of {PR}\n"


def early_read(line, calls):
    """True, and the read struck from <calls>, for a `date +%s` made before the first read of the pull."""
    if line == "date +%s" and all(c == line or c.startswith("gh run list") for c in calls):
        calls.pop()
        return True
    return False


FULL_SHA = "89abcdef0123456789abcdef0123456789abcdef"


COMMITS = f"gh api repos/o/r/commits/{FULL_SHA}"


UNREACHABLE = (1, "", "gh: error connecting to api.github.com\n")


OPEN_PULL = json.dumps({"number": 1, "state": "open", "draft": False, "head": {"sha": FULL_SHA}})


class Readings(list):
    fresh = True


def served(fake_processes, bodies, refused=lambda line: None):
    """Fakes `date +%s` as a clock 60 s on per read, `sleep` as instant, and every other line by
    <refused>'s answer or else <bodies>: a string is stdout of a 0 exit, a tuple (code, stdout,
    stderr); stderr reaches sys.stderr unless the caller captures it. Answers the clock readings it gave."""
    readings = Readings()

    def answer(line, **kwargs):
        if line == PULL:
            readings.fresh = False
        if line == "date +%s" and readings.fresh:
            return 0, "0\n", ""
        if line == "date +%s":
            readings.append(60 * len(readings))
            return 0, f"{readings[-1]}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        body = refused(line) or bodies.get(line, (1, "", f"unexpected: {line}\n"))
        code, out, err = (0, body, "") if isinstance(body, str) else body
        if kwargs.get("stderr") is None:
            sys.stderr.write(err)
        return code, out, err

    fake_processes(answer)
    return readings


def check_run(name, sha, status, conclusion=None):
    return {"name": name, "head_sha": sha, "status": status, "conclusion": conclusion}


def legacy(state):
    return {"context": "legacy", "state": state}


def sha_bodies(pages, statuses, state):
    """The open pull, the sha's status document and its check-run pages, a tuple page standing for gh's
    answer, then the empty page that ends them."""
    bodies = {
        PULL: OPEN_PULL,
        f"{COMMITS}/status": json.dumps(
            {"state": state, "sha": FULL_SHA, "total_count": len(statuses), "statuses": list(statuses)}),
    }
    for n, page in enumerate(list(pages) + [[]], start=1):
        bodies[f"{COMMITS}/check-runs?page={n}"] = page if isinstance(page, tuple) else json.dumps(
            {"total_count": sum(len(p) for p in pages if isinstance(p, list)), "check_runs": page})
    return bodies
