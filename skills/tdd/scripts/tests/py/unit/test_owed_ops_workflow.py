"""The triggers .github/workflows/owed-ops.yml declares, read as text the way GitHub Actions reads them."""
import re

from conftest import ROOT

OWED_OPS_YML = ROOT / ".github/workflows/owed-ops.yml"


def declared_triggers(text):
    """{event: [types]} of the top-level `on:` block."""
    lines = text.split("\n")
    triggers, inside, event = {}, False, None
    for line in lines:
        if not inside:
            inside = re.match(r"on:\s*(#.*)?$", line) is not None
            continue
        if re.match(r"[^\s#]", line):
            break
        body = line.split("#", 1)[0].rstrip()
        if not body.strip():
            continue
        head = re.match(r"  ([A-Za-z_]+):\s*(.*)$", body)
        if head:
            event = head.group(1)
            triggers[event] = []
            types = re.match(r"\[(.*)\]", head.group(2))
            if types:
                triggers[event] = [t.strip() for t in types.group(1).split(",")]
        elif event and re.match(r"\s+-\s+", body):
            triggers[event].append(body.split("-", 1)[1].strip())
    return triggers


def test_owed_ops_workflow_runs_on_issue_comment_created_and_workflow_dispatch_only():
    triggers = declared_triggers(OWED_OPS_YML.read_text())
    assert set(triggers) == {"issue_comment", "workflow_dispatch"}
    assert triggers["issue_comment"] == ["created"]
