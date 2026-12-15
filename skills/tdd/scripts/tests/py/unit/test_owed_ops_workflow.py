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


def test_owed_ops_workflow_runs_on_issue_comment_created_workflow_dispatch_and_schedule_only():
    triggers = declared_triggers(OWED_OPS_YML.read_text())
    assert set(triggers) <= {"issue_comment", "workflow_dispatch", "schedule"}
    assert {"issue_comment", "workflow_dispatch", "schedule"} <= set(triggers)
    assert triggers["issue_comment"] == ["created"]


def job_condition(text):
    """The one-line `if:` of the workflow's job, or None."""
    found = re.search(r"^    if:\s*(.+?)\s*$", text, re.M)
    return found.group(1) if found else None


def test_owed_ops_job_runs_on_dispatch_or_a_veri_owed_comment_by_an_owner_or_collaborator():
    condition = (
        "github.event_name == 'workflow_dispatch' || "
        "(github.event_name == 'issue_comment' "
        "&& startsWith(github.event.comment.body, 'veri-owed:') "
        "&& (github.event.comment.author_association == 'OWNER' "
        "|| github.event.comment.author_association == 'COLLABORATOR'))"
    )
    assert job_condition(OWED_OPS_YML.read_text()) == "github.event_name == 'schedule' || " + condition


def test_owed_ops_job_grants_write_checks_out_history_and_drains_with_the_job_token():
    text = OWED_OPS_YML.read_text()
    job = text.split("\njobs:\n", 1)[1]
    perms = re.search(r"^    permissions:\n((?:      .+\n)+)", job, re.M)
    assert perms and set(perms.group(1).split("\n")) - {""} == {
        "      contents: write",
        "      issues: write",
    }
    assert re.search(r"fetch-depth:\s*0\b", job)
    assert re.search(r"fetch-tags:\s*true\b", job)
    assert re.search(r"git config (user\.name|user\.email)", job)
    assert re.search(r"python-version:\s*['\"]?3\.12['\"]?\s*$", job, re.M)
    step = re.search(
        r"- (?:name:.*\n\s+)?(?:env:\n\s+GH_TOKEN: (?P<a>.+)\n\s+)?run: (?P<run>.*skills/tdd/scripts/owed-ops\.sh drain.*)\n(?:\s+env:\n\s+GH_TOKEN: (?P<b>.+)\n)?",
        job,
    )
    assert step and step.group("run").strip() == "skills/tdd/scripts/owed-ops.sh drain"
    assert (step.group("a") or step.group("b")).strip() == "${{ github.token }}"


def test_owed_ops_workflow_schedules_exactly_one_daily_cron():
    triggers = declared_triggers(OWED_OPS_YML.read_text())
    assert "schedule" in triggers
    crons = [re.fullmatch(r"cron:\s*['\"]?([^'\"]+?)['\"]?", entry) for entry in triggers["schedule"]]
    assert len(crons) == 1 and crons[0]
    minute, hour, day, month, weekday = crons[0].group(1).split()
    assert minute.isdigit() and hour.isdigit()
    assert (day, month, weekday) == ("*", "*", "*")


def test_owed_ops_job_condition_admits_a_schedule_event_as_a_top_level_alternative():
    condition = job_condition(OWED_OPS_YML.read_text())
    assert condition.startswith("github.event_name == 'schedule' || ")


def job_steps(text):
    """The job's steps, each the list of its lines."""
    body = text.split("\n    steps:\n", 1)[1]
    steps = []
    for line in body.split("\n"):
        if line.startswith("      - "):
            steps.append([line])
        elif steps and line.strip():
            steps[-1].append(line)
    return steps


def test_owed_ops_prune_step_follows_drain_with_the_job_token_and_never_runs_on_issue_comment():
    steps = ["\n".join(step) for step in job_steps(OWED_OPS_YML.read_text())]
    drains = [i for i, s in enumerate(steps) if re.search(r"run: skills/tdd/scripts/owed-ops\.sh drain\s*$", s, re.M)]
    prunes = [i for i, s in enumerate(steps) if re.search(r"run: skills/tdd/scripts/owed-ops\.sh prune\b", s, re.M)]
    assert len(drains) == 1 and len(prunes) == 1
    assert prunes[0] > drains[0]
    prune = steps[prunes[0]]
    assert re.search(r"^\s+GH_TOKEN: \$\{\{ github\.token \}\}\s*$", prune, re.M)
    assert re.search(r"^\s+if: \$\{\{ !cancelled\(\) && \(github\.event_name == 'schedule' \|\| github\.event_name == 'workflow_dispatch'\) \}\}\s*$", prune, re.M)


def test_owed_ops_prune_step_treats_nothing_to_prune_as_success_and_any_other_failure_as_red():
    steps = ["\n".join(step) for step in job_steps(OWED_OPS_YML.read_text())]
    prune = [s for s in steps if re.search(r"run: skills/tdd/scripts/owed-ops\.sh prune\b", s, re.M)][0]
    command = re.search(r"run: (.+?)\s*$", prune, re.M).group(1)

    assert command == "skills/tdd/scripts/owed-ops.sh prune || [ $? -eq 3 ]"


def top_level_block(text, key):
    """The lines of the top-level `<key>:` block, its own line first; [] when the file has none."""
    block = []
    for line in text.split("\n"):
        if block and re.match(r"[^\s#]", line):
            break
        if block or re.match(r"%s:" % re.escape(key), line):
            block.append(line.split("#", 1)[0].rstrip())
    return block


def test_owed_ops_workflow_queues_runs_in_one_repository_wide_concurrency_group_and_never_cancels_one():
    block = top_level_block(OWED_OPS_YML.read_text(), "concurrency")
    group = [line for line in block if re.match(r"\s+group:\s*\S", line)]
    assert len(group) == 1
    value = group[0].split(":", 1)[1].split("#", 1)[0].strip()
    expressions = re.findall(r"\$\{\{(.*?)\}\}", value)
    assert all(expression.strip() == "github.repository" for expression in expressions)
    assert [line.split(":", 1)[1].strip() for line in block if re.match(r"\s+cancel-in-progress:", line)] == ["false"]
