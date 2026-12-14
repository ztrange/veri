"""No workflow under .github/workflows/ runs on a push to a ref under veri/ (PRD 054)."""
import re

import pytest

from conftest import ROOT

WORKFLOWS = ROOT / ".github/workflows"
VERI_NAMES = ("veri/runs/1", "veri/x")


def glob_matches(pattern, name):
    regex = re.escape(pattern.strip("'\"")).replace(r"\*\*", ".*").replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
    return re.fullmatch(regex, name) is not None


def items(text):
    text = text.strip()
    if text.startswith("["):
        return [part.strip() for part in text.strip("[]").split(",") if part.strip()]
    return [text] if text else []


def push_filters(path):
    """None when the workflow has no push trigger, else {"branches": [...], "tags": [...]} (missing key: absent)."""
    lines = [ln.split(" #", 1)[0].rstrip() for ln in path.read_text().splitlines()]
    lines = [ln for ln in lines if ln.strip()]
    start = next((i for i, ln in enumerate(lines) if re.match(r"(on|'on'|\"on\"):", ln)), None)
    if start is None:
        return None
    inline = lines[start].split(":", 1)[1].strip()
    if inline:
        return {} if "push" in items(inline) else None
    body = []
    for ln in lines[start + 1:]:
        if not ln.startswith(" "):
            break
        body.append(ln)
    push = next((i for i, ln in enumerate(body) if re.match(r"\s+push:", ln)), None)
    if push is None:
        return None
    indent = len(body[push]) - len(body[push].lstrip())
    filters, key = {}, None
    for ln in body[push + 1:]:
        depth = len(ln) - len(ln.lstrip())
        if depth <= indent:
            break
        found = re.match(r"\s+([a-z-]+):\s*(.*)$", ln)
        if found and depth == indent + 2:
            key = found.group(1)
            filters[key] = items(found.group(2))
        elif key and ln.strip().startswith("- "):
            filters[key].append(ln.strip()[2:].strip())
    return filters


@pytest.mark.tree_audit("every file under .github/workflows/")
def test_no_workflow_runs_on_a_push_to_a_veri_ref():
    files = sorted(p for p in WORKFLOWS.iterdir() if p.suffix in (".yml", ".yaml"))
    assert files, "no workflow found"
    offenders = []
    for path in files:
        filters = push_filters(path)
        if filters is None:
            continue
        patterns = filters.get("branches", []) + filters.get("tags", [])
        if not patterns or any(glob_matches(p, n) for p in patterns for n in VERI_NAMES):
            offenders.append(path.name)
    assert offenders == []
