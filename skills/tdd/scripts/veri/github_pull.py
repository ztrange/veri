"""The pull request record a GitHub answer is read into, and the issues a body closes; github.py re-exports them."""
import re
from typing import NamedTuple, Optional

import json_documents


class Pull(NamedTuple):
    """One pull request, whichever route answered. A record carrying both draft spellings reads isDraft. Fields the
    answer did not carry read as: draft None, url and html_url None, head_sha None (an empty or null one reads ""),
    head_ref, body and state "", labels (). <url> and <html_url> are what the answer called them (a REST url is the
    API's; GraphQL has only url); <state> is upper-cased."""
    number: Optional[int]
    url: Optional[str]
    html_url: Optional[str]
    draft: Optional[bool]
    head_ref: str
    head_sha: Optional[str]
    body: str
    state: str
    labels: tuple
    mergeable: Optional[bool] = None
    cross_repository: bool = True

    @classmethod
    def from_record(cls, raw):
        head = raw.get("head") or {}
        draft = raw["isDraft"] if "isDraft" in raw else raw.get("draft")
        return cls(number=raw.get("number"), url=raw.get("url"), html_url=raw.get("html_url"), draft=draft,
                   head_ref=raw.get("headRefName") or head.get("ref") or "",
                   head_sha=raw.get("headRefOid") or (head["sha"] or "" if "sha" in head else None),
                   body=raw.get("body") or "", state=str(raw.get("state", "")).upper(),
                   labels=tuple(label.get("name") for label in raw.get("labels") or []),
                   mergeable=raw.get("mergeable"), cross_repository=_cross_repository(raw))


class PullQuery(NamedTuple):
    """What a pull request listing asks for. <fields> are the GraphQL --json fields, <state> "all" adds the closed,
    <head> one branch, <limit> gh's --limit (None leaves gh's default), <repo> owner/name (None: this repository)."""
    fields: str
    state: str = "open"
    head: Optional[str] = None
    limit: Optional[int] = 10000
    repo: Optional[str] = None


def _cross_repository(raw):
    """Whether the PR's head is in another repository than its base (PRD 022.14), read from the fields GitHub sets:
    `isCrossRepository` (gh pr list --json), else REST head.repo.full_name against base.repo.full_name. Fail closed: a
    null head repository (a deleted fork), a missing name or a record carrying neither shape reads as another."""
    if "isCrossRepository" in raw:
        return raw["isCrossRepository"] is not False
    names = [((raw.get(side) or {}).get("repo") or {}).get("full_name") for side in ("head", "base")]
    return not (isinstance(names[0], str) and names[0] and names[0] == names[1])


def pulls_in(text):
    """The pull requests in <text>, as open_pulls_text returns it; ValueError when it is not JSON."""
    return [Pull.from_record(raw) for raw in json_documents.items(text)]


def closed_issues(body, loose=False):
    """The issue numbers (strings) <body> closes, in order: `Closes #n`; <loose> also reads `closes #n`
    and `disCloses #n`, the spelling of status --recover."""
    return re.findall(r"[Cc]loses #(\d+)" if loose else r"\bCloses #(\d+)", body or "")
