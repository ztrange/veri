"""In-process cases for veri/preflight_refused.py, the module preflight-refused.sh is a shim over."""
import importlib
import json

USAGE = "usage: preflight-refused.sh <issue-number> <check> [<cause>]\n"


def test_2481_a_preflight_refusal_writes_one_event_naming_the_check_from_either_checkout(tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment", lambda number, body: None)
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    run = main / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: elsewhere\n")
    log = run / ".tdd" / "events.jsonl"

    first = run_cli(preflight_refused, ["7", "full-tier baseline red"], cwd=main)
    with log.open("a") as resumed:
        resumed.write('{"ts": 1, "issue": "7", "event": "resume"}\n')
    second = run_cli(preflight_refused, ["7", "fast-tier baseline red"], cwd=run)
    events = [json.loads(text) for text in log.read_text().splitlines() if '"resume"' not in text]

    assert (first[0], second[0]) == (0, 0)
    assert [(e["event"], e["check"], e["cause"], e["classification"]) for e in events] == [
        ("preflight-refused", "full-tier baseline red", "preflight-refused", "system"),
        ("preflight-refused", "fast-tier baseline red", "preflight-refused", "system"),
    ]
    for argv in ([], ["7"], ["7", ""]):
        assert run_cli(preflight_refused, argv, cwd=main) == (2, "", USAGE)
    assert len(log.read_text().splitlines()) == 3


def test_2481_b_preflight_refusal_posts_one_comment_naming_the_check_and_exits_2_when_github_refuses_it(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((str(number), body)))
    first_launch = tmp_path / "first"
    (first_launch / ".git").mkdir(parents=True)
    resume = tmp_path / "resume"
    (resume / ".git").mkdir(parents=True)
    run = resume / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("- [x] 1. done\n")

    first = run_cli(preflight_refused, ["7", "full-tier baseline red"], cwd=first_launch)
    second = run_cli(preflight_refused, ["7", "fast-tier baseline red"], cwd=resume)

    assert (first[0], second[0]) == (0, 0)
    assert [(n, body.splitlines()[0]) for n, body in posted] == [
        ("7", "### ⛔ Preflight refused — full-tier baseline red"),
        ("7", "### ⛔ Preflight refused — fast-tier baseline red"),
    ]

    def refuse(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", refuse)
    with (run / ".tdd" / "events.jsonl").open("a") as resumed:
        resumed.write('{"ts": 1, "issue": "7", "event": "resume"}\n')
    refused = run_cli(preflight_refused, ["7", "refused check"], cwd=resume)
    assert refused[0] == 2


def test_2557_an_empty_issue_number_exits_2_with_the_usage_line_writes_no_event_and_posts_no_comment(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    result = run_cli(preflight_refused, ["", "baseline-full-red"], cwd=main)

    assert result == (2, "", USAGE)
    assert not (main / ".tdd").exists()
    assert posted == []


def test_2557_a_missing_or_empty_check_exits_2_with_the_usage_line_writes_no_event_and_posts_no_comment(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    results = [run_cli(preflight_refused, argv, cwd=main) for argv in ([], ["7"], ["7", ""])]

    assert results == [(2, "", USAGE)] * 3
    assert not (main / ".tdd").exists()
    assert posted == []


def test_2557_both_arguments_given_writes_exactly_one_event_in_the_issue_run_and_posts_exactly_one_comment(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    code = run_cli(preflight_refused, ["7", "baseline-full-red"], cwd=main)[0]

    log = main / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    assert code == 0
    assert [json.loads(text)["event"] for text in log.read_text().splitlines()] == ["preflight-refused"]
    assert not (main / ".tdd" / "wt" / ".tdd").exists()
    assert [(n, body.splitlines()[0]) for n, body in posted] == [("7", "### ⛔ Preflight refused — baseline-full-red")]


def test_2481_c_a_second_refusal_of_a_refused_run_writes_no_event_posts_no_comment_and_exits_3(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    run = main / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)

    first = run_cli(preflight_refused, ["7", "full-tier baseline red", "make test exited 1"], cwd=main)
    second = run_cli(preflight_refused, ["7", "full-tier baseline red", "make test exited 1"], cwd=main)
    events = [json.loads(text) for text in (run / ".tdd" / "events.jsonl").read_text().splitlines()]

    assert (first[0], second[0]) == (0, 3)
    assert [(e["check"], e["detail"]) for e in events] == [("full-tier baseline red", "make test exited 1")]
    assert [body.splitlines()[0] for _, body in posted] == ["### ⛔ Preflight refused — full-tier baseline red"]


def test_2557_no_argument_combination_creates_a_tdd_directory_in_wt_and_the_run_is_named_after_the_issue(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment", lambda number, body: None)
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    for argv in ([], [""], ["", ""], ["", "baseline-full-red"], ["7"], ["7", ""], ["7", "baseline-full-red"]):
        run_cli(preflight_refused, argv, cwd=main)

    wt = main / ".tdd" / "wt"
    assert sorted(path.name for path in wt.iterdir()) == ["7"]
    assert (wt / "7" / ".tdd" / "events.jsonl").is_file()


def test_2700_a_refusal_of_a_run_already_marked_refused_whose_conductor_is_live_writes_no_event_posts_no_comment_and_exits_3(
        tmp_path, monkeypatch, run_cli):
    from conftest import live_conductor
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    run = main / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    first = run_cli(preflight_refused, ["7", "full-tier baseline red"], cwd=main)
    live_conductor(monkeypatch, run / ".tdd", 7)

    second = run_cli(preflight_refused, ["7", "full-tier baseline red"], cwd=main)
    events = [json.loads(text) for text in (run / ".tdd" / "events.jsonl").read_text().splitlines()]

    assert (first[0], second[0]) == (0, 3)
    assert [e["check"] for e in events] == ["full-tier baseline red"]
    assert len(posted) == 1


def test_3763_a_cause_given_as_the_third_argument_appears_in_the_posted_issue_comment(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    cause = "issue-worktree: tdd/3241-x is already on origin — another run holds it"

    code = run_cli(preflight_refused, ["3241", "issue-worktree", cause], cwd=main)[0]

    assert code == 0
    assert len(posted) == 1
    assert "issue-worktree" in posted[0][1]
    assert cause in posted[0][1]


def test_3763_a_cause_given_as_the_third_argument_appears_in_the_preflight_refused_event(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment", lambda number, body: None)
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    cause = "issue-worktree: tdd/3241-x is already on origin — another run holds it"

    code = run_cli(preflight_refused, ["3241", "issue-worktree", cause], cwd=main)[0]

    log = main / ".tdd" / "wt" / "3241" / ".tdd" / "events.jsonl"
    events = [json.loads(text) for text in log.read_text().splitlines()]
    assert code == 0
    assert [e["event"] for e in events] == ["preflight-refused"]
    assert events[0]["check"] == "issue-worktree"
    assert cause in json.dumps(events[0], ensure_ascii=False)


def test_3763_with_no_cause_given_the_posted_comment_body_is_exactly_the_heading_naming_the_check(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    code = run_cli(preflight_refused, ["3241", "issue-worktree"], cwd=main)[0]

    assert code == 0
    assert posted == [("3241", "### ⛔ Preflight refused — issue-worktree\n")]


def test_3763_with_no_cause_given_the_preflight_refused_event_carries_only_check_cause_and_classification(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment", lambda number, body: None)
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    code = run_cli(preflight_refused, ["3241", "issue-worktree"], cwd=main)[0]

    log = main / ".tdd" / "wt" / "3241" / ".tdd" / "events.jsonl"
    events = [json.loads(text) for text in log.read_text().splitlines()]
    assert code == 0
    assert len(events) == 1
    assert "detail" not in events[0]
    assert (events[0]["classification"], events[0]["event"]) == ("system", "preflight-refused")
    assert (events[0]["check"], events[0]["cause"]) == ("issue-worktree", "preflight-refused")


def test_the_exit_2_usage_line_names_the_optional_cause_argument_issue_3763(tmp_path, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    code, out, err = run_cli(preflight_refused, [], cwd=main)

    assert (code, out) == (2, "")
    assert err == "usage: preflight-refused.sh <issue-number> <check> [<cause>]\n"


def test_the_preflight_refused_comment_publishes_its_detail_with_no_absolute_local_path_4270(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body))
    monkeypatch.setenv("HOME", "/Users/someone-else")
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    code, out, err = run_cli(preflight_refused, ["7", "baseline", "zulu red at /Users/someone/x.py and /tmp/y"],
                             cwd=main)

    [comment] = posted
    assert (code, [p for p in ("/Users/someone", "/tmp/y") if p in comment]) == (0, []), err
    assert "zulu" in comment


def test_a_refusal_of_a_refused_run_with_the_same_check_and_a_different_detail_is_recorded_and_posted_5202(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    log = main / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    run_cli(preflight_refused, ["7", "contradiction", "the grader gave no answer"], cwd=main)
    posted.clear()

    code = run_cli(preflight_refused, ["7", "contradiction", "a new row contradicts a held row"], cwd=main)[0]
    events = [json.loads(text) for text in log.read_text().splitlines()]

    assert (code, [(e["event"], e["check"], e["detail"]) for e in events], len(posted)) == (0, [
        ("preflight-refused", "contradiction", "the grader gave no answer"),
        ("preflight-refused", "contradiction", "a new row contradicts a held row"),
    ], 1)
    assert "a new row contradicts a held row" in posted[0][1]


def test_a_refusal_of_a_refused_run_naming_a_different_check_is_recorded_and_posted_5202(
        tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)))
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)
    log = main / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    run_cli(preflight_refused, ["7", "contradiction", "refused"], cwd=main)
    posted.clear()

    code = run_cli(preflight_refused, ["7", "baseline", "refused"], cwd=main)[0]
    events = [json.loads(text) for text in log.read_text().splitlines()]

    assert (code, [(e["event"], e["check"]) for e in events], len(posted)) == (0, [
        ("preflight-refused", "contradiction"),
        ("preflight-refused", "baseline"),
    ], 1)
    assert "baseline" in posted[0][1]


def test_the_preflight_refused_event_carries_the_issue_number(tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment", lambda number, body: None)
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    code, out, err = run_cli(preflight_refused, ["7", "full-tier baseline red"], cwd=main)

    events = [json.loads(text) for text in (main / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert code == 0
    assert [(e["event"], e.get("issue")) for e in events] == [("preflight-refused", "7")]


def test_main_exits_with_the_code_of_the_preflight_refused_event_write_when_it_fails(tmp_path, monkeypatch, run_cli):
    preflight_refused = importlib.import_module("veri.preflight_refused")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment", lambda number, body: None)
    written = []
    monkeypatch.setattr(preflight_refused.event, "mark_at", lambda place, name, fields: written.append(name) or 2)
    main = tmp_path / "main"
    (main / ".git").mkdir(parents=True)

    code, out, err = run_cli(preflight_refused, ["7", "full-tier baseline red"], cwd=main)

    assert code == 2
    assert written == ["preflight-refused"]
