"""The triggers, schedule, job condition, permissions, prune step and concurrency of .github/workflows/owed-ops.yml, read as text."""
import re

from conftest import ROOT

OWED_OPS_YML = ROOT / ".github/workflows/owed-ops.yml"


def code_lines(text):
    return [line.split("#", 1)[0].rstrip() for line in text.split("\n") if line.split("#", 1)[0].strip()]


def block(lines, header):
    """The indented lines under the first line equal to <header>."""
    start = lines.index(header) + 1
    end = start
    indent = len(header) - len(header.lstrip())
    while end < len(lines) and len(lines[end]) - len(lines[end].lstrip()) > indent:
        end += 1
    return [line.strip() for line in lines[start:end]]


def test_owed_ops_workflow_pins_triggers_schedule_condition_permissions_prune_and_concurrency():
    text = OWED_OPS_YML.read_text()
    lines = code_lines(text)
    assert block(lines, "on:") == [
        "issue_comment:", "types:", "- created", "workflow_dispatch:", "schedule:", '- cron: "17 4 * * *"',
    ]
    assert block(lines, "permissions:") == ["contents: read"]
    condition = re.search(r"^    if:\s*(.+?)\s*$", text, re.M).group(1)
    assert condition == (
        "github.event_name == 'schedule' || github.event_name == 'workflow_dispatch' || "
        "(github.event_name == 'issue_comment' && startsWith(github.event.comment.body, 'veri-owed:') "
        "&& (github.event.comment.author_association == 'OWNER' "
        "|| github.event.comment.author_association == 'COLLABORATOR'))"
    )
    assert [line for line in lines if line.strip().startswith("concurrency:")] == ["concurrency:"]
    group, cancel = block(lines, "concurrency:")
    assert cancel == "cancel-in-progress: false"
    own_group = r"(format\('[^']*\{0\}[^']*', github\.run_id\)|github\.run_id)"
    assert re.fullmatch(
        r"group: \$\{\{ \(" + re.escape(condition) + r"\) && 'owed-ops' \|\| " + own_group + r" \}\}", group
    ), group
    assert block(lines, "    permissions:") == ["contents: write", "issues: write"]
    prune = block(lines, "      - run: skills/tdd/scripts/owed-ops.sh prune || [ $? -eq 3 ]".replace("      - run", "      - run"))
    assert prune == [
        "if: ${{ !cancelled() && (github.event_name == 'schedule' || github.event_name == 'workflow_dispatch') }}",
        "env:", "GH_TOKEN: ${{ github.token }}",
    ]
