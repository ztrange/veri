"""Cases for veri/run_mirror.py, called directly."""
import pytest
from veri import git, github, github_outage, run_mirror, run_records


def make_run(path, branch="tdd/42-slug"):
    (path / ".git").mkdir(parents=True)
    (path / ".git" / "HEAD").write_text(f"ref: refs/heads/{branch}\n")
    (path / ".tdd").mkdir()
    return str(path)


def test_branch_name_is_read_from_head_through_a_linked_worktrees_git_file_and_empty_when_unreadable(tmp_path):
    clone = make_run(tmp_path / "clone")
    linked = tmp_path / "linked"
    linked.mkdir()
    admin = tmp_path / "admin"
    admin.mkdir()
    (admin / "HEAD").write_text("ref: refs/heads/tdd/7-other\n")
    (linked / ".git").write_text(f"gitdir: {admin}\n")

    read = [run_mirror.branch_name(top) for top in (clone, str(linked), str(tmp_path / "absent"))]

    assert read == ["tdd/42-slug", "tdd/7-other", ""]


@pytest.mark.parametrize("value, interval, said", [
    ("30", "30", ""),
    ("0", "0", ""),
    ("soon", "60", "event: VERI_RUN_RECORDS_INTERVAL=soon is not a whole number of at least 0; using 60\n"),
])
def test_run_record_interval_is_the_knobs_digits_or_60_said_on_stderr(monkeypatch, capsys, value, interval, said):
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", value)

    assert (run_mirror.run_record_interval(), capsys.readouterr().err) == (interval, said)


@pytest.fixture
def pushed(monkeypatch):
    calls = []
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    monkeypatch.setattr(github_outage, "git_operations_down", lambda main: False)
    monkeypatch.setattr(run_records, "push", lambda top, issue: calls.append((top, issue)))
    return calls


def recorded(tmp_path):
    return tmp_path / "run" / ".tdd" / "issue-42-run-record-replaced"


@pytest.mark.parametrize("last, event, replaced", [
    (None, b"", True),
    (1000, b"", True),
    (1001, b"", False),
    (1060, b"bail", True),
    (1060, b"done", True),
])
def test_replace_run_record_pushes_once_per_interval_and_at_every_bail_or_done(tmp_path, pushed, last, event, replaced):
    run = make_run(tmp_path / "run")
    if last is not None:
        recorded(tmp_path).write_text(f"{last}\n")

    run_mirror.replace_run_record(run, "42", 1060, event)

    expected = ([(run, "42")], "1060\n") if replaced else ([], f"{last}\n")
    assert (pushed, recorded(tmp_path).read_text()) == expected


@pytest.mark.parametrize("branch, interval, down", [
    ("main", "60", False),
    ("tdd/420-slug", "60", False),
    ("tdd/42-slug", "0", False),
    ("tdd/42-slug", "60", True),
])
def test_replace_run_record_does_nothing_off_the_runs_branch_switched_off_or_in_an_outage(
        tmp_path, monkeypatch, pushed, branch, interval, down):
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", interval)
    monkeypatch.setattr(github_outage, "git_operations_down", lambda main: down)

    run_mirror.replace_run_record(make_run(tmp_path / "run", branch), "42", 1060, b"done")

    assert (pushed, recorded(tmp_path).exists()) == ([], False)


def test_replace_run_record_names_a_failed_push_and_still_records_the_time(tmp_path, monkeypatch, capsys, pushed):
    def refuse(top, issue):
        raise git.GitFailed(["git", "push"], 1, "refused")

    monkeypatch.setattr(run_records, "push", refuse)

    run_mirror.replace_run_record(make_run(tmp_path / "run"), "42", 1060)

    assert capsys.readouterr().err == "event: replacing refs/veri/runs/42 failed\n"
    assert recorded(tmp_path).read_text() == "1060\n"


@pytest.fixture
def labels(monkeypatch):
    calls = []
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    monkeypatch.setattr(github, "gh_label_exists", lambda label: True)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda issue, label: calls.append(("add", issue, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda issue, label: calls.append(("remove", issue, label)))
    return calls


@pytest.mark.parametrize("event, expected", [
    (b"bail", [("add", "42", "bailed"), ("remove", "42", "pr-ready")]),
    (b"stop", [("add", "42", "stopped")]),
    (b"resume", [("remove", "42", "bailed"), ("remove", "42", "stopped"), ("add", "42", "taken:main"),
                 ("remove", "42", "ready-for-agent")]),
    (b"start", [("remove", "42", "bailed"), ("remove", "42", "stopped"), ("remove", "42", "pr-ready")]),
    (b"stage", []),
])
def test_state_labels_mirrors_the_run_state_event_onto_the_issues_labels(labels, event, expected):
    run_mirror.state_labels(event, "42")

    assert labels == expected


def test_state_labels_without_an_issue_calls_nothing(labels):
    run_mirror.state_labels(b"bail", "")

    assert labels == []


def test_state_labels_names_an_unanswered_call_and_returns(monkeypatch, capsys, labels):
    def unanswered(issue, label):
        raise github.NoAnswer("502")

    monkeypatch.setattr(github, "gh_issue_remove_label", unanswered)

    run_mirror.state_labels(b"start", "42")

    assert capsys.readouterr().err == "event: no answer from gh labelling #42's run state\n"


def test_add_state_label_adds_a_label_the_repository_has(labels):
    run_mirror.add_state_label("42", "bailed")

    assert labels == [("add", "42", "bailed")]


def test_add_state_label_adds_nothing_and_says_so_when_the_repository_lacks_the_label(monkeypatch, capsys, labels):
    monkeypatch.setattr(github, "gh_label_exists", lambda label: False)

    run_mirror.add_state_label("42", "bailed")

    assert labels == []
    assert capsys.readouterr().err == ("event: the repository has no `bailed` label, so #42 is not labelled bailed "
                                       "(ready-check.sh reports it)\n")
