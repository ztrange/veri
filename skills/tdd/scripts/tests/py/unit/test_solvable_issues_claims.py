"""In-process cases for veri/solvable_issues.py: an issue claimed by an open pull request or by a live pid lock."""
import importlib
import itertools
import json
import os
import re

import pytest
from solvable_issues_support import (
    REPO_ROOT,
    fake_git_answering_nothing,
    no_ambient_tunables,  # noqa: F401
    opted_in,
)

from conftest import fake_pid_file_ps


def conducting(monkeypatch, *numbers):
    """pid_file's ps answering every pid as a claude under run_conductor.py."""
    fake_pid_file_ps(monkeypatch)


@pytest.fixture
def solvable_issues():
    return importlib.import_module("veri.solvable_issues")


def fake_git_answering(fake_processes, main_tree):
    """subprocess.run answering `git worktree list --porcelain` with `worktree <main_tree>`; any other command fails the case."""
    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) != ["git", "worktree", "list", "--porcelain"]:
            raise AssertionError("unexpected command: %r" % (args,))
        return (0, "worktree %s\nHEAD 0000000\nbranch refs/heads/main\n" % main_tree, "")

    fake = fake_processes.answers({}, default=fake_run)


def test_main_withholds_the_issue_whose_lock_under_the_main_working_tree_git_names_holds_a_live_pid(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    decoy = tmp_path / "decoy"
    lock = decoy / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid"
    lock.parent.mkdir(parents=True)
    lock.write_text("%d\n" % os.getpid())
    conducting(monkeypatch, 5)
    fake_git_answering(fake_processes, decoy)

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "6\n")


def test_main_counts_an_issue_open_by_its_upper_cased_state_and_withholds_one_an_open_pr_closes(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    stateless = opted_in(2)
    del stateless["state"]
    (tmp_path / "issues.json").write_text(json.dumps([
        dict(opted_in(1), state="open"), stateless, dict(opted_in(3), state="CLOSED"), opted_in(5),
        opted_in(10), opted_in(11), opted_in(12), opted_in(13), opted_in(14), opted_in(50)]))
    (tmp_path / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "state": "open", "body": "Closes #10"},
        {"isCrossRepository": False, "state": "CLOSED", "body": "Closes #11"},
        {"isCrossRepository": False, "state": "OPEN", "body": None},
        {"isCrossRepository": False, "state": "OPEN", "body": "closes #12"},
        {"isCrossRepository": False, "state": "OPEN", "body": "Fixes #13"},
        {"isCrossRepository": False, "state": "OPEN", "body": "xCloses #14"},
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #50"}]))

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "1\n5\n11\n12\n13\n14\n")

    (tmp_path / "issues.json").write_text(json.dumps([dict(opted_in(5), state=None)]))
    with pytest.raises(AttributeError):
        solvable_issues.main([])


def test_main_claims_an_issue_only_by_an_open_pr_whose_head_is_in_this_repository_3973(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    # A stranger's fork PR saying Closes #7 must not take #7 off the queue (PRD 022.14, CL2); the same PR from a branch
    # of this repository claims it. Both shapes: gh pr list's isCrossRepository and REST head.repo against base.repo.
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(n) for n in (7, 8, 9, 10, 11)]))
    here, fork = {"full_name": "o/r"}, {"full_name": "stranger/r"}
    (tmp_path / "prs.json").write_text(json.dumps([
        {"state": "OPEN", "body": "Closes #7", "headRefName": "fix/7", "isCrossRepository": True},
        {"state": "OPEN", "body": "Closes #8", "head": {"ref": "fix/8", "repo": fork}, "base": {"repo": here}},
        {"state": "OPEN", "body": "Closes #9", "head": {"ref": "fix/9", "repo": None}, "base": {"repo": here}},
        {"state": "OPEN", "body": "Closes #10", "headRefName": "fix/10", "isCrossRepository": False},
        {"state": "OPEN", "body": "Closes #11", "head": {"ref": "fix/11", "repo": here}, "base": {"repo": here}}]))

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "7\n8\n9\n")


def test_main_lists_a_released_issue_whose_only_open_pr_is_its_own_run_branch(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    # A bailed or parked run keeps its draft PR open (BL36); release-issue.sh restores the opt-in
    # label and drops the claim, and the resume continues that same branch and PR, so a PR on the
    # issue's own tdd/<n>- branch is no claim. Any other branch's PR still is.
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(n) for n in (20, 21, 22, 23, 24)]))
    (tmp_path / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #20", "headRefName": "tdd/20-check-earlier"},
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #21", "head": {"ref": "tdd/21-from-rest"}},
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #22", "headRefName": "fix/22-by-hand"},
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #23", "headRefName": "tdd/230-another-issue"},
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #24"}]))

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "20\n21\n")


def test_main_3460_withholds_an_issue_whose_own_run_branch_pr_is_ready_and_lists_one_whose_own_run_branch_pr_is_still_a_draft(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(n) for n in (30, 31)]))
    (tmp_path / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #30", "headRefName": "tdd/30-done-run", "isDraft": False},
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #31", "headRefName": "tdd/31-released-run", "isDraft": True}]))

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "31\n")


def test_main_3460_withholds_an_issue_whose_rest_own_run_branch_pr_carries_draft_false(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(n) for n in (40, 41)]))
    (tmp_path / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #40", "head": {"ref": "tdd/40-done-run"}, "draft": False},
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #41", "head": {"ref": "tdd/41-released-run"}, "draft": True}]))

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "41\n")


def header_paragraphs():
    shim = (REPO_ROOT / "skills" / "tdd" / "scripts" / "solvable-issues.sh").read_text().splitlines()[1:]
    paragraphs, current = [], []
    for line in itertools.takewhile(lambda line: line.startswith("#"), shim):
        text = re.sub(r"^#\s?", "", line)
        if text.strip():
            current.append(text)
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return [paragraph.lower() for paragraph in paragraphs]


CLAIMS = {
    "the-open-PR-as-the-claim-every-machine-sees": [
        r"closes #|pull request|open pr|draft pr",
        r"every machine|any machine|other machine|another machine|all machines|across machines|cross-machine|machine-independent",
        r"claim"],
    "the-lock-as-one-machines-worktree-guard": [
        r"conductor\.pid|pid lock|the lock|the pid", r"worktree", r"guard", r"same[- ]machine|one machine|machine-local|local"],
    "the-ADR-recording-the-decision": [r"adr[ -]?[0-9]{4}"],
}


def test_passage_says_the_open_pr_is_the_claim_and_the_pid_lock_one_machines_worktree_guard_citing_its_adr():
    texts = header_paragraphs()
    missing = [tag for tag, patterns in CLAIMS.items()
               if not any(all(re.search(pattern, text) for pattern in patterns) for text in texts)]

    assert missing == []


def test_in_flight_2253_is_false_when_the_lock_pid_answers_kill_0_but_neither_it_nor_its_parent_is_that_issues_conductor(tmp_path, monkeypatch, solvable_issues):
    lock = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    lock.parent.mkdir(parents=True)
    lock.write_text("%d\n" % os.getpid())
    fake_pid_file_ps(monkeypatch, conductor=False)

    assert solvable_issues.in_flight(str(tmp_path), 7) is False


def test_in_flight_2253_is_true_when_the_lock_pid_answers_kill_0_and_its_command_line_is_that_issues_conductor(tmp_path, monkeypatch, solvable_issues):
    lock = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    lock.parent.mkdir(parents=True)
    lock.write_text("%d\n" % os.getpid())
    fake_pid_file_ps(monkeypatch)

    assert solvable_issues.in_flight(str(tmp_path), 7) is True


def test_in_flight_2320_is_true_when_the_lock_pid_answers_kill_0_and_every_ps_read_fails(fake_processes, tmp_path, monkeypatch, solvable_issues):
    lock = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "conductor.pid"
    lock.parent.mkdir(parents=True)
    lock.write_text("4242\n")
    monkeypatch.setattr(os, "kill", lambda pid, signal: None)
    fake_processes.answers({}, default=(1, "", ""))

    assert solvable_issues.in_flight(str(tmp_path), 7) is True


def test_main_4110_lists_a_released_refactor_issue_once_its_coverage_issue_closes_its_draft_pr_still_open_and_not_while_it_is_open(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    # The labels release-covered.sh leaves on #60 (release-issue.sh's: opt-in back, claim and bailed gone), its
    # bailed run's draft PR still open on its own run branch, and the block coverage-blocker.sh wrote naming #77.
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    released = dict(opted_in(60), labels=[{"name": "refactor"}, {"name": "ready-for-agent"}], body="## Blocked by\n\n- #77\n")
    covering = dict(opted_in(77), title="Cover the behaviour #60 refactors", labels=[{"name": "legacy"}, {"name": "taken:main"}])
    (tmp_path / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "state": "OPEN", "body": "Closes #60", "headRefName": "tdd/60-extract-parser", "isDraft": True}]))
    listed = {}
    for state in ("OPEN", "CLOSED"):
        (tmp_path / "issues.json").write_text(json.dumps([released, dict(covering, state=state)]))
        code = solvable_issues.main([])
        listed[state] = (code, capsys.readouterr().out)

    assert listed == {"OPEN": (3, ""), "CLOSED": (0, "60\n")}
