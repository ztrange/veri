"""In-process cases for veri/run_records.py: a run's records on origin's refs/veri/runs/<n>, every git call faked."""
import importlib
import json
from pathlib import Path

import pytest


@pytest.fixture
def run_records():
    return importlib.import_module("veri.run_records")


def test_the_carried_journal_keeps_the_issues_lines_and_those_naming_no_issue_as_the_report_counts_them(tmp_path, run_records):
    (tmp_path / ".tdd").mkdir()
    lines = [{"issue": "7", "event": "start"}, {"issue": "", "event": "usage"}, {"event": "test-run"},
             {"issue": "8", "event": "start"}]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))

    carried = run_records.records(str(tmp_path), "7")["events.jsonl"].decode().splitlines()

    assert [json.loads(line) for line in carried] == lines[:3]


def test_a_token_or_a_listed_value_in_a_journal_value_or_key_is_carried_redacted_issue_3960(tmp_path, monkeypatch, run_records):
    token = "ghp_" + "FAKEfake0123" * 3
    monkeypatch.setenv("GH_TOKEN", "fake-gh-token-value")
    (tmp_path / ".tdd").mkdir()
    line = {"issue": "7", "event": "bail", "failed": "leaf said %s\\n and fake-gh-token-value" % token, token: "k"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")

    carried = run_records.records(str(tmp_path), "7")["events.jsonl"].decode()

    assert json.loads(carried) == {"issue": "7", "event": "bail", "failed": "leaf said [redacted]\\n and [redacted]",
                                   "[redacted]": "k"}


def test_the_ref_carries_what_a_reader_restores_the_journal_lines_the_skill_pin_and_the_timeout_pin(tmp_path, run_records):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    (tmp_path / ".tdd" / "issue-7-skill-commit").write_text("abc1234\n")
    (tmp_path / ".tdd" / "issue-7-timeout").write_text("3600\n")

    (tmp_path / ".tdd" / "issue-7-preflight").write_text("ok\n")

    assert sorted(run_records.records(str(tmp_path), "7")) == ["events.jsonl", "issue-7-skill-commit", "issue-7-timeout"]


def test_the_ref_carries_the_branch_base_the_main_working_tree_recorded_byte_for_byte_4374(tmp_path, run_records):
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    sha = "0123456789abcdef0123456789abcdef01234567"
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(sha + "\n")

    assert run_records.records(str(run), "7").get("issue-7-branch-base") == (sha + "\n").encode()


def test_the_records_commit_is_made_by_veri_with_author_and_committer_dates_in_utc(tmp_path, monkeypatch, fake_processes,
                                                                                    run_records):
    (tmp_path / ".tdd").mkdir()
    fake = fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
    })

    run_records.commit(str(tmp_path), "7")

    env = next(kwargs.get("env") or {} for argv, kwargs in fake.seen if argv[1:2] == ["commit-tree"])
    assert ({k: env.get(k) for k in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")},
            env.get("GIT_AUTHOR_DATE", "").endswith(" +0000"), env.get("GIT_COMMITTER_DATE", "").endswith(" +0000")) == (
        {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@localhost", "GIT_COMMITTER_NAME": "veri",
         "GIT_COMMITTER_EMAIL": "veri@localhost"}, True, True)


def test_the_records_commit_holds_the_metrics_object_of_the_events_it_carries_as_metrics_json_rr1(tmp_path, fake_processes,
                                                                                                  run_records):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    (tmp_path / ".tdd" / "issue-7.md").write_text("- [ ] a step\n")
    figures = {"run": {"issue": "7"}, "total": {"dollars": 1.5}}
    folded = []

    def metrics_sh(line, cwd=None, **kwargs):
        folded.append((cwd, (Path(cwd) / ".tdd" / "events.jsonl").read_bytes(),
                       (Path(cwd) / ".tdd" / "issue-7.md").read_text()))
        return (0, json.dumps(figures) + "\n", "")

    fake = fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "metrics.sh 7 --json": metrics_sh,
    }, exact=False)

    run_records.commit(str(tmp_path), "7")

    listed = next(kwargs["input"].decode() for argv, kwargs in fake.seen
                  if argv[1:2] == ["mktree"] and b"events.jsonl" in (kwargs.get("input") or b""))
    blobs = [kwargs["input"] for argv, kwargs in fake.seen if argv[1:2] == ["hash-object"]]
    carried = next(b for b in blobs if b'"event": "start"' in b)
    held = [json.loads(b) for b in blobs if b'"total"' in b]
    assert ("metrics.json" in listed, held, [(journal, ledger) for _, journal, ledger in folded]) == (
        True, [figures], [(carried, "- [ ] a step\n")])


def test_the_records_commit_leaves_metrics_json_out_with_one_stderr_line_and_the_push_goes_on_when_the_object_cannot_be_built_rr1(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (2, "", "no figures\n"),
    })

    run_records.after_push()

    listed = next(kwargs["input"].decode() for argv, kwargs in fake.seen
                  if argv[1:2] == ["mktree"] and b"events.jsonl" in (kwargs.get("input") or b""))
    pushed = [argv for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    err = capsys.readouterr().err.splitlines()
    assert ("metrics.json" in listed, len(pushed), len(err), "metrics.sh 7 --json exited 2: no figures" in "".join(err)) == (
        False, 1, 1, True)
    assert pushed[0][-1] == "d" * 40 + ":refs/veri/runs/7"


def test_the_records_commit_leaves_metrics_json_out_with_one_stderr_line_and_the_push_goes_on_when_metrics_prints_no_json_object_rr1(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "[]\n", ""),
    })

    run_records.after_push()

    listed = next(kwargs["input"].decode() for argv, kwargs in fake.seen
                  if argv[1:2] == ["mktree"] and b"events.jsonl" in (kwargs.get("input") or b""))
    pushed = [argv for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    err = capsys.readouterr().err.splitlines()
    assert ("metrics.json" in listed, len(pushed), len(err), "printed no JSON object" in "".join(err)) == (
        False, 1, 1, True)
