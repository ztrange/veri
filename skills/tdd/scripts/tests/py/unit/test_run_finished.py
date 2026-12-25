"""Cases for run_finished's PR body read, in-process."""
import base64
import importlib
import json
import os
import re


def test_main_reads_the_pr_body_over_the_rest_pulls_route_and_starts_no_gh_pr_1974(tmp_path, monkeypatch, run_cli, fake_processes):
    run_finished = importlib.import_module("veri.run_finished")
    ledger = tmp_path / ".tdd" / "wt" / "4242" / ".tdd"
    ledger.mkdir(parents=True)
    (ledger / "issue-4242.md").write_text("# Plan for #4242 — a title\n\n- [x] first step ⟦criterion 1⟧\n")
    run = {"issue": "4242", "state": "done", "pr": "https://github.com/o/r/pull/7"}
    monkeypatch.setattr(run_finished.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(run_finished, "json_document", lambda scope=None: (0, json.dumps({"runs": [run]})))
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    body = "Closes #4242\n\n- [ ] a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧"

    def answer(line, **kwargs):
        if line.startswith("gh api repos/{owner}/{repo}/pulls/7"):
            return 0, json.dumps({"number": 7, "body": body}) + "\n", ""
        return 1, "", "no such route"

    calls = fake_processes(answer)
    code, out, err = run_cli(run_finished, ["4242"])
    started_pr = [line for line in calls if line.startswith("gh pr")]
    assert (code, started_pr, out) == (
        1, [], "human-owed a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧\n")


def test_main_reads_the_pr_body_from_the_gh_json_fixture_and_starts_no_gh_1974(tmp_path, monkeypatch, run_cli, fake_processes):
    run_finished = importlib.import_module("veri.run_finished")
    ledger = tmp_path / ".tdd" / "wt" / "4242" / ".tdd"
    ledger.mkdir(parents=True)
    (ledger / "issue-4242.md").write_text("# Plan for #4242 — a title\n\n- [x] first step ⟦criterion 1⟧\n")
    run = {"issue": "4242", "state": "done", "pr": "https://github.com/o/r/pull/7"}
    monkeypatch.setattr(run_finished.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(run_finished, "json_document", lambda scope=None: (0, json.dumps({"runs": [run]})))
    fixtures = tmp_path / "gh"
    fixtures.mkdir()
    monkeypatch.setenv("VERI_GH_JSON", str(fixtures))
    body = "Closes #4242\n\n- [ ] a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧"
    (fixtures / "pr.json").write_text(json.dumps({"number": 7, "body": body}))

    def answer(line, **kwargs):
        if line.startswith("gh"):
            return 0, json.dumps({"body": "Closes #4242"}) + "\n", ""
        return 1, "", "no such route"

    calls = fake_processes(answer)
    code, out, err = run_cli(run_finished, ["4242"])
    started_gh = [line for line in calls if line.startswith("gh")]
    assert (code, started_gh, out) == (
        1, [], "human-owed a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧\n")


def test_main_reads_the_pr_body_over_gh_pr_view_with_the_driver_graphql_and_answers_as_under_rest_1974(tmp_path, monkeypatch, run_cli, fake_processes):
    run_finished = importlib.import_module("veri.run_finished")
    ledger = tmp_path / ".tdd" / "wt" / "4242" / ".tdd"
    ledger.mkdir(parents=True)
    (ledger / "issue-4242.md").write_text("# Plan for #4242 — a title\n\n- [x] first step ⟦criterion 1⟧\n")
    run = {"issue": "4242", "state": "done", "pr": "https://github.com/o/r/pull/7"}
    monkeypatch.setattr(run_finished.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(run_finished, "json_document", lambda scope=None: (0, json.dumps({"runs": [run]})))
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    body = "Closes #4242\n\n- [ ] a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧"

    def answer(line, **kwargs):
        if line.startswith("gh pr view https://github.com/o/r/pull/7") and "body" in line:
            return 0, (body + "\n" if "-q" in line else json.dumps({"body": body}) + "\n"), ""
        return 1, "", "no such route"

    fake_processes(answer)
    code, out, err = run_cli(run_finished, ["4242"])
    assert (code, out) == (1, "human-owed a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧\n")


def test_main_falls_back_to_the_rest_pulls_route_when_gh_pr_view_is_refused_with_the_driver_auto_1974(tmp_path, monkeypatch, run_cli, fake_processes):
    run_finished = importlib.import_module("veri.run_finished")
    ledger = tmp_path / ".tdd" / "wt" / "4242" / ".tdd"
    ledger.mkdir(parents=True)
    (ledger / "issue-4242.md").write_text("# Plan for #4242 — a title\n\n- [x] first step ⟦criterion 1⟧\n")
    run = {"issue": "4242", "state": "done", "pr": "https://github.com/o/r/pull/7"}
    monkeypatch.setattr(run_finished.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(run_finished, "json_document", lambda scope=None: (0, json.dumps({"runs": [run]})))
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    body = "Closes #4242\n\n- [ ] a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧"

    def answer(line, **kwargs):
        if line.startswith("gh api repos/{owner}/{repo}/pulls/7"):
            return 0, json.dumps({"number": 7, "body": body}) + "\n", ""
        return 1, "", "GraphQL: refused"

    calls = fake_processes(answer)
    code, out, err = run_cli(run_finished, ["4242"])
    tried = [line.split()[1] for line in calls if line.startswith("gh")]
    assert (code, out, tried[0], "api" in tried) == (
        1, "human-owed a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧\n", "pr", True)


def test_main_exits_2_saying_the_pr_body_could_not_be_read_when_gh_answers_non_zero_or_no_pr_body_under_every_driver_1974(tmp_path, monkeypatch, run_cli, fake_processes):
    run_finished = importlib.import_module("veri.run_finished")
    ledger = tmp_path / ".tdd" / "wt" / "4242" / ".tdd"
    ledger.mkdir(parents=True)
    (ledger / "issue-4242.md").write_text("# Plan for #4242 — a title\n\n- [x] first step ⟦criterion 1⟧\n")
    run = {"issue": "4242", "state": "done", "pr": "https://github.com/o/r/pull/7"}
    monkeypatch.setattr(run_finished.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(run_finished, "json_document", lambda scope=None: (0, json.dumps({"runs": [run]})))
    answers = {"refused": (1, "", "HTTP 403"), "not json": (0, "<html>oops</html>\n", ""),
               "no body": (0, json.dumps({"number": 7}) + "\n", "")}
    outcomes = {}
    for driver in ("rest", "graphql", "auto"):
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
        for name, reply in answers.items():
            fake_processes(lambda line, reply=reply, **kwargs: reply)
            code, out, err = run_cli(run_finished, ["4242"])
            outcomes[driver, name] = (code, out, "the PR body could not be read" in err, "Traceback" in err)
    assert outcomes == {key: (2, "", True, False) for key in outcomes}


def test_main_lists_a_pr_body_line_human_owed_only_for_a_leading_or_trailing_mark_not_one_quoted_mid_prose_2288(tmp_path, monkeypatch, run_cli, fake_processes):
    run_finished = importlib.import_module("veri.run_finished")
    ledger = tmp_path / ".tdd" / "wt" / "4242" / ".tdd"
    ledger.mkdir(parents=True)
    (ledger / "issue-4242.md").write_text("# Plan for #4242 — a title\n\n- [x] first step ⟦criterion 1⟧\n")
    run = {"issue": "4242", "state": "done", "pr": "https://github.com/o/r/pull/7"}
    monkeypatch.setattr(run_finished.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(run_finished, "json_document", lambda scope=None: (0, json.dumps({"runs": [run]})))
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    body = "\n".join(["Closes #4242", "", "- [ ] a ⟦human-owed⟧ x",
                      "- [ ] measure X ⟦human-owed⟧", "- [ ] ⟦human-owed⟧ measure X"])

    def answer(line, **kwargs):
        if line.startswith("gh api repos/{owner}/{repo}/pulls/7"):
            return 0, json.dumps({"number": 7, "body": body}) + "\n", ""
        return 1, "", "no such route"

    fake_processes(answer)
    code, out, err = run_cli(run_finished, ["4242"])
    assert (code, out) == (1, "human-owed measure X ⟦human-owed⟧\nhuman-owed ⟦human-owed⟧ measure X\n")


# main through run_cli as `run-finished.sh 4242`, run from a repository holding the run under .tdd/wt/4242, its state derived
# by status from the run's events. git and gh are faked at their process boundary: git names `repo` the main working tree
# and the run's branch `main`; gh answers every call as GH says (by default, the PR body BODY holds).

LAUNCH = '{"ts":%s,"event":"launch","step":"1","phase":"red","actor":"developer","name":"develop-red"}'
DONE = '{"ts":1001,"event":"done","pr":"https://github.com/o/r/pull/7"}'
STEP = "- [x] first step ⟦criterion 1⟧\n"


def make_run(tmp_path, events, steps=STEP):
    repo = tmp_path / "repo"
    run = repo / ".tdd" / "wt" / "4242" / ".tdd"
    run.mkdir(parents=True)
    (run / "events.jsonl").write_text("".join(e + "\n" for e in events))
    (run / "issue-4242.md").write_text("# Plan for #4242 — a title\n\n" + steps)
    return repo


def finish_with_gh(run_cli, fake_processes, repo, gh):
    fake = fake_processes.answers({"git worktree list --porcelain": (0, "worktree %s\n" % repo, ""),
                                   "git -C %s symbolic-ref --short HEAD" % (repo / ".tdd" / "wt" / "4242"): (0, "main\n", ""),
                                   "gh": gh})
    return (*run_cli(importlib.import_module("veri.run_finished"), ["4242"], cwd=repo), fake)


def finish(run_cli, fake_processes, repo, body=None):
    gh = (0, json.dumps({"body": body}) + "\n", "") if body is not None else AssertionError("gh started")
    return finish_with_gh(run_cli, fake_processes, repo, gh)[:3]


def test_an_issue_with_no_run_exits_2_and_says_on_stderr_there_is_no_run_for_it(tmp_path, run_cli, fake_processes):
    repo = tmp_path / "repo"
    (repo / ".tdd" / "wt").mkdir(parents=True)

    code, _, err = finish(run_cli, fake_processes, repo)

    assert code == 2
    assert "no run for issue 4242" in err


def assert_done_and_silent(tmp_path, run_cli, fake_processes, body, steps=STEP):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE], steps)

    assert finish(run_cli, fake_processes, repo, body) == (0, "", "")


def assert_not_done(tmp_path, run_cli, fake_processes, events, state):
    repo = make_run(tmp_path, events)

    code, out, _ = finish(run_cli, fake_processes, repo)

    assert code == 1
    assert out.startswith("not-done %s" % state)


def test_a_done_run_with_every_step_ticked_and_its_human_owed_line_ticked_exits_0_and_prints_nothing(tmp_path, run_cli, fake_processes):
    assert_done_and_silent(
        tmp_path, run_cli, fake_processes, "Closes #4242\n\n- [x] a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧",
        STEP + "- [x] second step ⟦criterion 2⟧\n")


def test_a_done_run_whose_pr_body_holds_an_unticked_checkbox_that_is_not_human_owed_exits_0_and_prints_nothing(
        tmp_path, run_cli, fake_processes):
    assert_done_and_silent(tmp_path, run_cli, fake_processes, "Closes #4242\n\n- [ ] a follow-up someone may file later")


def test_a_done_run_whose_pr_body_holds_star_bulleted_and_indented_checkboxes_exits_0_and_prints_nothing(tmp_path, run_cli, fake_processes):
    assert_done_and_silent(
        tmp_path, run_cli, fake_processes,
        "Closes #4242\n\n* [ ] a star-bulleted follow-up someone may file later\n"
        "  - [ ] an indented follow-up someone may file later\n"
        "  - [x] a reviewer checked the indented page ⟦human-owed⟧ ⟦criterion 3⟧")


def test_a_stopped_run_with_a_clean_ledger_exits_1_and_prints_a_not_done_line_naming_stopped(tmp_path, run_cli, fake_processes):
    assert_not_done(tmp_path, run_cli, fake_processes,
                    [LAUNCH % 1000, '{"ts":1001,"event":"stop","mode":"graceful"}'], "stopped")


def test_a_run_whose_state_is_not_done_exits_1_and_prints_a_not_done_line_naming_the_state(tmp_path, run_cli, fake_processes):
    assert_not_done(
        tmp_path, run_cli, fake_processes,
        [LAUNCH % 1000, '{"ts":1001,"event":"bail","phase":"red","classification":"process"}'], "bailed")


def test_a_stale_run_exits_1_and_prints_a_not_done_line_naming_the_stale_state(tmp_path, run_cli, fake_processes):
    assert_not_done(tmp_path, run_cli, fake_processes, [LAUNCH % 1000], "stale")


def test_a_done_run_whose_ledger_has_unchecked_steps_exits_1_and_prints_one_unchecked_line_per_step(tmp_path, run_cli, fake_processes):
    steps = STEP + "- [ ] second step ⟦criterion 2⟧\n- [ ] third step ⟦criterion 3⟧\n"
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE], steps)

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")

    lines = out.splitlines()
    assert code == 1
    assert len(lines) == 2
    assert lines[0].startswith("unchecked ") and "second step" in lines[0]
    assert lines[1].startswith("unchecked ") and "third step" in lines[1]
    assert "first step" not in out


def test_a_done_run_whose_ledger_has_a_step_still_refactor_pending_exits_1_and_prints_one_refactor_pending_line_per_such_step(
        tmp_path, run_cli, fake_processes):
    steps = (STEP + "- [x] second step ⟦criterion 2⟧ ⟂ refactor pending\n"
             "- [x] third step ⟦criterion 3⟧ ⟂ refactor pending\n")
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE], steps)

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")

    lines = out.splitlines()
    assert code == 1
    assert len(lines) == 2
    assert lines[0].startswith("refactor-pending ") and "second step" in lines[0]
    assert lines[1].startswith("refactor-pending ") and "third step" in lines[1]
    assert "first step" not in out


def test_a_done_run_whose_pr_body_holds_unticked_human_owed_lines_exits_1_and_prints_one_human_owed_line_per_unticked_line(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])
    body = ("Closes #4242\n\n- [ ] a reviewer checks the page ⟦human-owed⟧ ⟦criterion 3⟧\n"
            "- [x] a reviewer checks the ticked one ⟦human-owed⟧ ⟦criterion 4⟧\n"
            "- [ ] a reviewer reads the docs ⟦human-owed⟧ ⟦criterion 5⟧")

    code, out, _ = finish(run_cli, fake_processes, repo, body)

    lines = out.splitlines()
    assert code == 1
    assert len(lines) == 2
    assert lines[0].startswith("human-owed ") and "checks the page" in lines[0]
    assert lines[1].startswith("human-owed ") and "reads the docs" in lines[1]
    assert "ticked one" not in out


def test_a_done_run_whose_pr_body_cannot_be_read_exits_2_and_says_on_stderr_the_pr_body_could_not_be_read(tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])

    code, _, err, _ = finish_with_gh(run_cli, fake_processes, repo, (1, "", "gh: HTTP 502\n"))

    assert code == 2
    assert "PR body" in err


def tree_digest(repo):
    return {str(path): path.read_bytes() for path in sorted(repo.rglob("*")) if path.is_file()}


def test_a_run_of_it_changes_no_file_in_the_repository_and_every_gh_call_it_makes_is_a_read(tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE], STEP + "- [ ] second step ⟦criterion 2⟧\n")
    before = tree_digest(repo)

    *_, fake = finish_with_gh(run_cli, fake_processes, repo, (0, '{"body": "Closes #4242"}\n', ""))

    assert tree_digest(repo) == before
    made = [call[len("gh "):] for call in fake.calls if call.startswith("gh ")]
    assert made
    for call in made:
        assert call.startswith("pr view ") or re.fullmatch(r"api repos/\S+/pulls/\d+", call)
        for write in ("POST", "PATCH", "PUT", "DELETE", "-X", "--method", "--input", "-f ", "-F "):
            assert write.lower() not in call.lower()
    assert [c for c in fake.calls if c.startswith("git ")] == [
        "git worktree list --porcelain", "git worktree list --porcelain",
        "git -C %s symbolic-ref --short HEAD" % (repo / ".tdd" / "wt" / "4242")]


def test_a_done_run_with_an_empty_recorded_pr_url_exits_2_with_one_stderr_line_saying_no_pr_is_recorded_and_never_calls_gh_pr_view(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, '{"ts":1001,"event":"done","pr":""}'])

    code, _, err, fake = finish_with_gh(run_cli, fake_processes, repo, (0, '{"body": "Closes #4242"}\n', ""))

    assert code == 2
    assert "no PR" in err
    assert len(err.splitlines()) == 1
    assert not [c for c in fake.calls if c.startswith("gh ")]


def test_a_done_run_whose_pr_body_holds_an_indented_unticked_human_owed_checkbox_exits_1_and_prints_its_human_owed_line(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])

    code, out, _ = finish(
        run_cli, fake_processes, repo, "Closes #4242\n\n  - [ ] a reviewer checks the nested page ⟦human-owed⟧ ⟦criterion 3⟧")

    assert code == 1
    assert out.startswith("human-owed ") and "checks the nested page" in out


def test_a_done_run_whose_pr_body_holds_a_star_bulleted_unticked_human_owed_checkbox_exits_1_and_prints_its_human_owed_line(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])

    code, out, _ = finish(
        run_cli, fake_processes, repo, "Closes #4242\n\n* [ ] a reviewer checks the starred page ⟦human-owed⟧ ⟦criterion 3⟧")

    assert code == 1
    assert out.startswith("human-owed ") and "checks the starred page" in out


def test_a_done_run_whose_ledger_is_missing_exits_2_with_one_stderr_line_naming_the_file_and_no_traceback(tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])
    (repo / ".tdd" / "wt" / "4242" / ".tdd" / "issue-4242.md").unlink()

    code, _, err = finish(run_cli, fake_processes, repo, "Closes #4242")

    assert code == 2
    assert "issue-4242.md" in err
    assert len(err.splitlines()) == 1
    assert "Traceback" not in err


def test_a_done_run_whose_worktree_holds_a_mutation_record_entry_whose_old_text_is_gone_exits_0_with_no_stale_pin_line_4741(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])
    worktree = repo / ".tdd" / "wt" / "4242"
    (worktree / "lib").mkdir()
    (worktree / "lib" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    old, new = (base64.b64encode(text.encode()).decode() for text in ("    return a - b\n", "    return 0\n"))
    (worktree / ".tdd" / "issue-4242-mutations.md").write_text(
        "file 11\nlib/calc.py\nold-b64 %d\n%s\nnew-b64 %d\n%s\n\n" % (len(old), old, len(new), new))
    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")

    assert (code, [line for line in out.splitlines() if line.startswith("stale-pin")]) == (0, [])


def test_a_resumed_run_that_posts_a_second_done_comment_after_further_work_and_green_ci_reads_as_done_with_the_latest_done_events_pr_4792(
        tmp_path, run_cli, fake_processes):
    done_comment = '{"ts":%s,"event":"comment","kind":"done","url":"https://github.com/o/r/issues/4242#issuecomment-%s"}'
    repo = make_run(tmp_path, [
        LAUNCH % 1000, DONE, done_comment % (1002, 1),
        '{"ts":1100,"event":"conductor-start","pid":4242,"started":""}',
        '{"ts":1101,"event":"preflight"}',
        '{"ts":1102,"event":"resume"}',
        LAUNCH % 1103,
        '{"ts":1104,"event":"exit","name":"develop-red"}',
        '{"ts":1105,"event":"verdict","phase":"red","verdict":"PASS"}',
        done_comment % (1106, 2),
        '{"ts":1107,"event":"stage-start","stage":"rebase"}',
        '{"ts":1108,"event":"stage-end","stage":"rebase","status":0,"secs":1}',
        '{"ts":1109,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1110,"event":"stage-end","stage":"ci-wait","status":0,"secs":1}'])

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")
    status = importlib.import_module("veri.status")
    activity = json.loads(status.run_activity(str(repo / ".tdd" / "wt" / "4242"), True))

    assert (code, out, activity["state"], activity["pr"]) == (0, "", "done", "https://github.com/o/r/pull/7")


def test_a_resumed_run_whose_only_comment_after_further_work_is_not_a_done_comment_still_reads_as_not_done_stale_4792(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [
        LAUNCH % 1000, DONE,
        '{"ts":1002,"event":"comment","kind":"done","url":"https://github.com/o/r/issues/4242#issuecomment-1"}',
        '{"ts":1100,"event":"conductor-start","pid":4242,"started":""}',
        '{"ts":1101,"event":"preflight"}',
        '{"ts":1102,"event":"resume"}',
        LAUNCH % 1103,
        '{"ts":1104,"event":"exit","name":"develop-red"}',
        '{"ts":1105,"event":"comment","kind":"verify-plan","url":"https://github.com/o/r/issues/4242#issuecomment-2"}'])

    code, out, _ = finish(run_cli, fake_processes, repo)
    status = importlib.import_module("veri.status")
    activity = json.loads(status.run_activity(str(repo / ".tdd" / "wt" / "4242"), True))

    assert (code, out.startswith("not-done stale"), activity["state"]) == (1, True, "stale")


def test_a_resumed_run_that_reposts_its_done_comment_after_two_earlier_done_events_reports_the_latest_done_events_pr_4792(
        tmp_path, run_cli, fake_processes):
    done_comment = '{"ts":%s,"event":"comment","kind":"done","url":"https://github.com/o/r/issues/4242#issuecomment-%s"}'
    repo = make_run(tmp_path, [
        LAUNCH % 1000, DONE, done_comment % (1002, 1),
        '{"ts":1100,"event":"resume"}',
        LAUNCH % 1101,
        '{"ts":1102,"event":"done","pr":"https://github.com/o/r/pull/8"}',
        done_comment % (1103, 2),
        '{"ts":1200,"event":"resume"}',
        LAUNCH % 1201,
        done_comment % (1202, 3),
        '{"ts":1203,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1204,"event":"stage-end","stage":"ci-wait","status":0,"secs":1}'])

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")
    status = importlib.import_module("veri.status")
    activity = json.loads(status.run_activity(str(repo / ".tdd" / "wt" / "4242"), True))

    assert (code, out, activity["state"], activity["pr"]) == (0, "", "done", "https://github.com/o/r/pull/8")


def resumed_run_whose_reposted_done_is_followed_by(tmp_path, after):
    """A run whose first finish waited on a green CI before its done event, then resumed and re-posted its Done
    comment, followed by <after>."""
    done_comment = '{"ts":%s,"event":"comment","kind":"done","url":"https://github.com/o/r/issues/4242#issuecomment-%s"}'
    return make_run(tmp_path, [
        LAUNCH % 1000,
        '{"ts":1000,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1000,"event":"stage-end","stage":"ci-wait","status":0,"secs":1}',
        DONE, done_comment % (1002, 1),
        '{"ts":1102,"event":"resume"}',
        LAUNCH % 1103,
        done_comment % (1106, 2), *after])


REBASED = ['{"ts":1107,"event":"stage-start","stage":"rebase"}',
           '{"ts":1108,"event":"stage-end","stage":"rebase","status":0,"secs":1}']


def assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, after):
    repo = resumed_run_whose_reposted_done_is_followed_by(tmp_path, after)

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")
    status = importlib.import_module("veri.status")
    activity = json.loads(status.run_activity(str(repo / ".tdd" / "wt" / "4242"), True))

    assert (code, out.startswith("not-done "), activity["state"] == "done") == (1, True, False)


def test_a_resumed_run_whose_conductor_died_in_the_rebase_after_its_reposted_done_reads_as_not_done_4792(
        tmp_path, run_cli, fake_processes):
    assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, ['{"ts":1107,"event":"stage-start","stage":"rebase"}'])


def test_a_resumed_run_whose_rebase_failed_after_its_reposted_done_reads_as_not_done_4792(
        tmp_path, run_cli, fake_processes):
    assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, [
        '{"ts":1107,"event":"stage-start","stage":"rebase"}',
        '{"ts":1108,"event":"stage-end","stage":"rebase","status":1,"secs":1}'])


def test_a_resumed_run_whose_conductor_died_in_the_ci_wait_after_its_reposted_done_reads_as_not_done_4792(
        tmp_path, run_cli, fake_processes):
    assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, [*REBASED, '{"ts":1109,"event":"stage-start","stage":"ci-wait"}'])


def test_a_resumed_run_whose_ci_went_red_after_its_reposted_done_reads_as_not_done_4792(
        tmp_path, run_cli, fake_processes):
    assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, [
        *REBASED, '{"ts":1109,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1110,"event":"stage-end","stage":"ci-wait","status":1,"secs":1}'])


def test_a_resumed_run_whose_only_done_comment_and_green_ci_wait_precede_its_last_resume_reads_as_not_done_stale_4792(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [
        LAUNCH % 1000, DONE,
        '{"ts":1002,"event":"comment","kind":"done","url":"https://github.com/o/r/issues/4242#issuecomment-1"}',
        '{"ts":1003,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1004,"event":"stage-end","stage":"ci-wait","status":0,"secs":1}',
        '{"ts":1102,"event":"resume"}',
        LAUNCH % 1103])

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")
    status = importlib.import_module("veri.status")
    activity = json.loads(status.run_activity(str(repo / ".tdd" / "wt" / "4242"), True))

    assert (code, out.startswith("not-done stale"), activity["state"]) == (1, True, "stale")


def test_a_resumed_run_whose_reposted_done_is_followed_by_a_green_rebase_and_no_ci_wait_reads_as_not_done_4792(
        tmp_path, run_cli, fake_processes):
    assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, REBASED)


def test_a_resumed_run_whose_green_ci_wait_after_its_reposted_done_is_followed_by_a_ci_wait_that_never_ended_reads_as_not_done_4792(
        tmp_path, run_cli, fake_processes):
    assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, [
        *REBASED, '{"ts":1109,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1110,"event":"stage-end","stage":"ci-wait","status":0,"secs":1}',
        '{"ts":1111,"event":"stage-start","stage":"ci-wait"}'])


def test_a_resumed_run_whose_only_comment_after_its_resume_is_not_a_done_comment_reads_as_not_done_stale_after_a_green_ci_wait_4792(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [
        LAUNCH % 1000, DONE,
        '{"ts":1002,"event":"comment","kind":"done","url":"https://github.com/o/r/issues/4242#issuecomment-1"}',
        '{"ts":1102,"event":"resume"}',
        LAUNCH % 1103,
        '{"ts":1104,"event":"comment","kind":"verify-plan","url":"https://github.com/o/r/issues/4242#issuecomment-2"}',
        '{"ts":1105,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1106,"event":"stage-end","stage":"ci-wait","status":0,"secs":1}'])

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")
    status = importlib.import_module("veri.status")
    activity = json.loads(status.run_activity(str(repo / ".tdd" / "wt" / "4242"), True))

    assert (code, out.startswith("not-done stale"), activity["state"]) == (1, True, "stale")


def test_a_resumed_run_whose_green_ci_wait_after_its_reposted_done_is_followed_by_a_comment_of_another_kind_reads_as_done_4792(
        tmp_path, run_cli, fake_processes):
    repo = resumed_run_whose_reposted_done_is_followed_by(tmp_path, [
        *REBASED, '{"ts":1109,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1110,"event":"stage-end","stage":"ci-wait","status":0,"secs":1}',
        '{"ts":1111,"event":"comment","kind":"verify-plan","url":"https://github.com/o/r/issues/4242#issuecomment-3"}'])

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")
    status = importlib.import_module("veri.status")
    activity = json.loads(status.run_activity(str(repo / ".tdd" / "wt" / "4242"), True))

    assert (code, out, activity["state"]) == (0, "", "done")


def test_a_resumed_run_whose_ci_wait_after_its_reposted_done_ended_with_status_2_reads_as_not_done_4792(
        tmp_path, run_cli, fake_processes):
    assert_reposted_done_not_done(tmp_path, run_cli, fake_processes, [
        *REBASED, '{"ts":1109,"event":"stage-start","stage":"ci-wait"}',
        '{"ts":1110,"event":"stage-end","stage":"ci-wait","status":2,"secs":1}'])


def test_a_vish_fallback_run_handed_back_pr_ready_after_its_last_bail_with_a_ticked_ledger_exits_0_and_prints_nothing_5210(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [
        LAUNCH % 1000,
        '{"ts":1001,"event":"bail","phase":"red","classification":"process"}',
        '{"ts":1002,"event":"vish-takeover","mode":"fallback"}',
        '{"ts":1003,"event":"vish-handback","outcome":"pr-ready","pr":"https://github.com/o/r/pull/7"}'])

    assert finish(run_cli, fake_processes, repo, "Closes #4242") == (0, "", "")


def test_a_vish_fallback_run_handed_back_parked_after_its_last_bail_exits_1_printing_not_done_5210(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [
        LAUNCH % 1000,
        '{"ts":1001,"event":"bail","phase":"red","classification":"process"}',
        '{"ts":1002,"event":"vish-takeover","mode":"fallback"}',
        '{"ts":1003,"event":"vish-handback","outcome":"parked","pr":"https://github.com/o/r/pull/7"}'])

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")

    assert (code, out.startswith("not-done")) == (1, True)


def test_a_vish_fallback_run_handed_back_pr_ready_after_its_last_bail_with_an_unchecked_ledger_step_exits_1_printing_unchecked_5210(
        tmp_path, run_cli, fake_processes):
    steps = STEP + "- [ ] second step ⟦criterion 2⟧\n"
    repo = make_run(tmp_path, [
        LAUNCH % 1000,
        '{"ts":1001,"event":"bail","phase":"red","classification":"process"}',
        '{"ts":1002,"event":"vish-takeover","mode":"fallback"}',
        '{"ts":1003,"event":"vish-handback","outcome":"pr-ready","pr":"https://github.com/o/r/pull/7"}'], steps)

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")

    assert code == 1
    assert out.startswith("unchecked ") and "second step" in out


BAILED_AND_HANDED_BACK = [
    LAUNCH % 1000,
    '{"ts":1001,"event":"bail","phase":"red","classification":"process"}',
    '{"ts":1002,"event":"vish-takeover","mode":"fallback"}',
    '{"ts":1003,"event":"vish-handback","outcome":"pr-ready","pr":"https://github.com/o/r/pull/7"}']


def test_a_pr_ready_vish_handback_that_records_no_pr_with_no_pr_recorded_elsewhere_exits_2_saying_no_pr_is_recorded_5227(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [*BAILED_AND_HANDED_BACK[:3], '{"ts":1003,"event":"vish-handback","outcome":"pr-ready"}'])

    code, out, err = finish(run_cli, fake_processes, repo)

    assert (code, out, "no PR is recorded for issue 4242" in err) == (2, "", True)


def test_a_bail_written_after_a_pr_ready_vish_handback_cancels_it_and_exits_1_printing_not_done_bailed_5227(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [*BAILED_AND_HANDED_BACK,
                               '{"ts":1004,"event":"bail","phase":"red","classification":"process"}'])

    assert finish(run_cli, fake_processes, repo, "Closes #4242")[:2] == (1, "not-done bailed\n")


def test_a_stop_written_after_a_pr_ready_vish_handback_cancels_it_and_exits_1_printing_not_done_stopped_5227(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [*BAILED_AND_HANDED_BACK, '{"ts":1004,"event":"stop"}'])

    assert finish(run_cli, fake_processes, repo, "Closes #4242")[:2] == (1, "not-done stopped\n")


def test_a_pr_ready_vish_handback_after_a_stop_rather_than_a_bail_exits_1_printing_not_done_stopped_5227(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, '{"ts":1001,"event":"stop"}', *BAILED_AND_HANDED_BACK[2:]])

    assert finish(run_cli, fake_processes, repo, "Closes #4242")[:2] == (1, "not-done stopped\n")


def test_a_closed_issue_whose_run_stands_on_a_pr_ready_vish_handback_exits_1_printing_not_done_closed_5227(
        tmp_path, monkeypatch, run_cli, fake_processes):
    run_finished = importlib.import_module("veri.run_finished")
    repo = make_run(tmp_path, BAILED_AND_HANDED_BACK)
    run = {"issue": "4242", "state": "closed", "pr": "https://github.com/o/r/pull/7"}
    monkeypatch.setattr(run_finished.layout, "main_tree", lambda **_: str(repo))
    monkeypatch.setattr(run_finished, "json_document", lambda scope=None: (0, json.dumps({"runs": [run]})))
    fake_processes(lambda line, **kwargs: (0, json.dumps({"body": "Closes #4242"}) + "\n", ""))

    assert run_cli(run_finished, ["4242"])[:2] == (1, "not-done closed\n")


def test_a_vish_fallback_run_that_added_a_step_before_its_pr_ready_handback_reads_stale_yet_exits_0_and_prints_nothing_5404(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [
        *BAILED_AND_HANDED_BACK[:3],
        '{"ts":1003,"event":"step-added","anchor":"first step","added":"1"}',
        '{"ts":1004,"event":"vish-handback","outcome":"pr-ready","pr":"https://github.com/o/r/pull/7"}'])

    assert finish(run_cli, fake_processes, repo, "Closes #4242") == (0, "", "")


def test_a_vish_fallback_run_that_added_a_step_before_a_parked_handback_exits_1_printing_not_done_stale_5404(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [
        *BAILED_AND_HANDED_BACK[:3],
        '{"ts":1003,"event":"step-added","anchor":"first step","added":"1"}',
        '{"ts":1004,"event":"vish-handback","outcome":"parked","pr":"https://github.com/o/r/pull/7"}'])

    assert finish(run_cli, fake_processes, repo, "Closes #4242")[:2] == (1, "not-done stale\n")


def test_a_pr_ready_handback_on_a_stale_run_whose_journal_holds_no_bail_exits_1_printing_not_done_stale_5404(
        tmp_path, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, BAILED_AND_HANDED_BACK[3]])

    assert finish(run_cli, fake_processes, repo, "Closes #4242")[:2] == (1, "not-done stale\n")


def test_a_finished_run_whose_conductor_pid_names_a_live_conductor_that_is_another_process_exits_1_printing_conductor_live_6367(
        tmp_path, monkeypatch, run_cli, fake_processes):
    from conftest import fake_pid_file_ps
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])
    (repo / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid").write_text("424242\n")
    fake_pid_file_ps(monkeypatch)
    real_kill = os.kill
    monkeypatch.setattr(os, "kill", lambda pid, sig: None if pid == 424242 else real_kill(pid, sig))

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")

    assert (code, out) == (1, "conductor-live 424242\n")


def test_a_finished_run_whose_live_conductor_is_an_ancestor_of_the_call_exits_0_and_prints_nothing_6367(
        tmp_path, monkeypatch, run_cli, fake_processes):
    from conftest import fake_pid_file_ps
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])
    (repo / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid").write_text("424242\n")
    fake_pid_file_ps(monkeypatch)
    real_kill = os.kill
    monkeypatch.setattr(os, "kill", lambda pid, sig: None if pid == 424242 else real_kill(pid, sig))
    monkeypatch.setattr(importlib.import_module("pid_file"), "ancestors", lambda: {os.getpid(), 424242})

    assert finish(run_cli, fake_processes, repo, "Closes #4242") == (0, "", "")


def test_a_finished_run_whose_conductor_pid_names_a_dead_pid_exits_0_and_prints_nothing_6367(
        tmp_path, monkeypatch, run_cli, fake_processes):
    from conftest import fake_pid_file_ps
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])
    (repo / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid").write_text("424242\n")
    fake_pid_file_ps(monkeypatch)
    real_kill = os.kill

    def kill(pid, sig):
        if pid == 424242:
            raise ProcessLookupError(pid)
        return real_kill(pid, sig)

    monkeypatch.setattr(os, "kill", kill)

    assert finish(run_cli, fake_processes, repo, "Closes #4242") == (0, "", "")


def test_a_finished_run_whose_conductor_pid_was_reused_by_a_process_with_another_start_time_exits_0_and_prints_nothing_6367(
        tmp_path, monkeypatch, run_cli, fake_processes):
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE])
    (repo / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid").write_text("424242\nFri Dec 25 07:00:00 2026\n")
    reused_start = "Fri Dec 25 07:11:00 2026"
    ps = {("lstart", "424242"): reused_start, ("ppid", "424242"): "1", ("command", "424242"): "claude -p",
          ("command", "1"): "python3 run_conductor.py 1"}
    pid_file = importlib.import_module("pid_file")
    monkeypatch.setattr(pid_file, "ps_field", lambda field, pid: ps.get((field, str(pid)), ""))
    monkeypatch.setattr(pid_file, "caller_start", lambda pid: reused_start)
    real_kill = os.kill
    monkeypatch.setattr(os, "kill", lambda pid, sig: None if pid == 424242 else real_kill(pid, sig))

    assert finish(run_cli, fake_processes, repo, "Closes #4242") == (0, "", "")


def test_a_done_run_with_an_unchecked_step_and_another_live_conductor_exits_1_printing_no_conductor_live_line_6367(
        tmp_path, monkeypatch, run_cli, fake_processes):
    from conftest import fake_pid_file_ps
    repo = make_run(tmp_path, [LAUNCH % 1000, DONE], STEP + "- [ ] second step ⟦criterion 2⟧\n")
    (repo / ".tdd" / "wt" / "4242" / ".tdd" / "conductor.pid").write_text("424242\n")
    fake_pid_file_ps(monkeypatch)
    real_kill = os.kill
    monkeypatch.setattr(os, "kill", lambda pid, sig: None if pid == 424242 else real_kill(pid, sig))

    code, out, _ = finish(run_cli, fake_processes, repo, "Closes #4242")

    assert (code, out) == (1, "unchecked second step ⟦criterion 2⟧\n")
