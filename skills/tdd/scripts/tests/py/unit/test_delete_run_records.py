"""In-process cases for delete-run-records.sh: deletes a merged run's records from origin."""
import importlib


def test_no_argument_prints_the_usage_line_naming_the_script_exits_2_and_calls_neither_gh_nor_git_issue_5559(
        run_cli, fake_processes):
    fake = fake_processes.answers({})
    module = importlib.import_module("veri.delete_run_records")

    code, out, err = run_cli(module, [])

    assert (code, out, "delete-run-records.sh" in err, fake.calls) == (2, "", True, [])


PROXY_REFUSAL = """fatal: --negotiate-only needs one or more --negotiation-tip=*
warning: push negotiation failed; proceeding anyway with push
error: RPC failed; HTTP 403 curl 22 The requested URL returned error: 403
send-pack: unexpected disconnect while reading sideband packet
fatal: the remote end hung up unexpectedly
Everything up-to-date
"""


def test_a_cloud_sessions_run_records_delete_the_proxy_refuses_is_recorded_owed_and_never_reported_deleted_issue_5559(
        run_cli, fake_processes, monkeypatch):
    def git(line, **kwargs):
        if line.endswith("push origin --delete refs/veri/runs/5470"):
            return (1, "", PROXY_REFUSAL)
        return (0, "", "")

    fake_processes.answers({"git": git})
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    posted, labelled = [], []
    github = importlib.import_module("github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((str(number), body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labelled.append((str(number), label)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    module = importlib.import_module("veri.delete_run_records")

    code, out, err = run_cli(module, ["/wt", "tdd/5470-a-cloud-vmerge"])

    assert (code, [(n, b.split("\n")[0]) for n, b in posted], set(labelled),
            "refs/veri/runs/5470" in out and "owed" in out, "deleted refs/veri/runs/5470" in out) == (
        0, [("5470", "veri-owed: delete refs/veri/runs/5470")], {("5470", "veri-owed")}, True, False)


def test_outside_a_cloud_session_a_refused_run_records_delete_records_nothing_owed_and_exits_1_issue_5559(
        run_cli, fake_processes, monkeypatch):
    def git(line, **kwargs):
        if line.endswith("push origin --delete refs/veri/runs/5470"):
            return (1, "", PROXY_REFUSAL)
        return (0, "", "")

    fake_processes.answers({"git": git})
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    posted, labelled = [], []
    github = importlib.import_module("github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((str(number), body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labelled.append((str(number), label)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    module = importlib.import_module("veri.delete_run_records")

    code, out, err = run_cli(module, ["/wt", "tdd/5470-a-cloud-vmerge"])

    assert (code, posted, labelled, "run records delete" in err) == (1, [], [], True)


def test_a_cloud_sessions_run_records_delete_origin_accepts_records_nothing_owed_and_exits_0_issue_5559(
        run_cli, fake_processes, monkeypatch):
    fake_processes.answers({"git": lambda line, **kwargs: (0, "", "")})
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    posted, labelled = [], []
    github = importlib.import_module("github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((str(number), body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labelled.append((str(number), label)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    module = importlib.import_module("veri.delete_run_records")

    code, out, err = run_cli(module, ["/wt", "tdd/5470-a-cloud-vmerge"])

    assert (code, posted, labelled, "owed" in out) == (0, [], [], False)


def test_a_branch_that_is_not_a_runs_tdd_branch_attempts_no_delete_records_nothing_owed_and_exits_3_issue_5559(
        run_cli, fake_processes, monkeypatch):
    fake = fake_processes.answers({"git": lambda line, **kwargs: (1, "", PROXY_REFUSAL)})
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    posted, labelled = [], []
    github = importlib.import_module("github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((str(number), body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labelled.append((str(number), label)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    module = importlib.import_module("veri.delete_run_records")

    code, out, err = run_cli(module, ["/wt", "feature/not-a-run"])

    assert (code, fake.calls, posted, labelled, "owed" in out) == (3, [], [], [], False)
