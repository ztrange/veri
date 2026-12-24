"""VERI_EVENT_STRICT=1: event.sh and event.mark_at refuse an event veri/event_table.py does not allow (PRD 030.1, ET3, ET4), and a
value its key's declared format rejects (PRD 030.6, FS1, FS2)."""
import json

import pytest
from veri import event


@pytest.fixture
def clone(tmp_path):
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    return clone


def journals(clone, tmp_path):
    return [clone / ".tdd" / "events.jsonl", tmp_path / "runs" / "acme-widgets" / "7.jsonl"]


def write(how, clone, monkeypatch, run_cli, name, fields):
    """Writes one event through event.mark_at or event.sh's main, issue 7; returns (exit, stderr)."""
    if how == "mark":
        code = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), name, fields)
        return code, None
    code, _, err = run_cli(event, [name, *fields], env={"VERI_ISSUE": "7"}, cwd=clone)
    return code, err


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_strict_refuses_an_event_name_the_table_does_not_hold(how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "no-such-event", ["pr=1"])
    err = capfd.readouterr().err if err is None else err

    assert code == 2
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []
    assert "no-such-event" in err


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_strict_refuses_a_key_the_table_does_not_declare_for_the_event(how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "comment", ["kind=red", "url=u", "colour=blue"])
    err = capfd.readouterr().err if err is None else err

    assert code == 2
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []
    assert "comment" in err and "colour" in err


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_strict_refuses_an_event_missing_a_key_the_table_marks_required(how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "comment", ["kind=red"])
    err = capfd.readouterr().err if err is None else err

    assert code == 2
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []
    assert "comment" in err and "url" in err


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_strict_refuses_a_value_its_key_s_declared_format_rejects_naming_event_key_and_format(
        how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "plan", ["steps=three"])
    err = capfd.readouterr().err if err is None else err

    assert code == 2
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []
    assert "plan" in err and "steps" in err and "whole" in err


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_strict_refuses_an_empty_value_of_a_key_the_table_does_not_allow_empty_naming_event_key_and_format(
        how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "merged", ["pr=", "tag=", "message="])
    err = capfd.readouterr().err if err is None else err

    assert code == 2
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []
    assert "merged" in err and "key pr " in err and "url" in err


@pytest.mark.parametrize("how", ["mark", "sh"])
@pytest.mark.parametrize("name, fields", [("no-such-event", ["pr=1"]), ("comment", ["kind=red", "url=u", "colour=blue"]),
                                          ("comment", ["kind=red"]), ("plan", ["steps=three"]),
                                          ("merged", ["pr=", "tag=", "message="])])
def test_without_strict_each_refused_call_writes_its_line_and_exits_0_saying_nothing(
        how, name, fields, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.delenv("VERI_EVENT_STRICT", raising=False)

    code, err = write(how, clone, monkeypatch, run_cli, name, fields)
    err = capfd.readouterr().err if err is None else err

    assert code == 0
    assert [len(path.read_bytes().splitlines()) for path in journals(clone, tmp_path)] == [1, 1]
    assert err == ""


def test_a_case_emitting_an_undeclared_key_through_event_mark_gets_exit_2_with_no_strict_setting_of_its_own(clone):
    assert event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "comment", ["kind=red", "url=u", "colour=blue"]) == 2


def test_4221_strict_writes_a_verdict_naming_the_sha_of_the_tree_it_judged_and_refuses_one_whose_tree_is_not_a_sha(
        clone, tmp_path, monkeypatch, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    judged = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "verdict", ["verdict=PASS", "reason=fine", "tree=" + "a" * 40])
    refused = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "verdict", ["verdict=PASS", "reason=fine", "tree=the-tree"])
    err = capfd.readouterr().err

    assert (judged, refused) == (0, 2)
    trees = [[json.loads(line)["tree"] for line in path.read_text().splitlines()] for path in journals(clone, tmp_path)]
    assert trees == [["a" * 40], ["a" * 40]]
    assert "verdict" in err and "tree" in err and "sha" in err


def test_4224_strict_writes_an_exit_retry_usage_and_verdict_line_naming_its_leaf(clone, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    usage = ["duration_ms=1", "duration_api_ms=1", "num_turns=1", "total_cost_usd=0.1", "input_tokens=1",
             "output_tokens=1", "cache_read_input_tokens=1", "cache_creation_input_tokens=1", "model="]
    lines = [("exit", ["status=0", "secs=3"]), ("retry", ["cause=stuck"]), ("usage", usage),
             ("verdict", ["verdict=PASS", "reason=fine"])]

    codes = [event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), name, fields + ["name=verify-green-2"]) for name, fields in lines]

    assert codes == [0, 0, 0, 0]


def test_4226_strict_writes_a_step_reworded_line_naming_both_texts_and_refuses_one_without_its_new_text(clone):
    written = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "step-reworded", ["from=old text", "to=new text"])
    refused = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "step-reworded", ["from=old text"])

    assert (written, refused) == (0, 2)


def test_4228_strict_writes_a_stage_start_and_end_of_a_listed_stage_and_refuses_an_unlisted_stage(clone):
    started = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "stage-start", ["stage=preflight"])
    ended = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "stage-end", ["stage=baseline", "status=1", "secs=12"])
    unlisted = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "stage-start", ["stage=lunch"])

    assert (started, ended, unlisted) == (0, 0, 2)


@pytest.mark.parametrize("stage", ["push", "draft-pr", "full-suite", "ready", "ci-wait"])
def test_4230_strict_writes_a_stage_start_and_end_of_each_stage_push_readying_and_the_ci_wait_add(clone, stage):
    started = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "stage-start", ["stage=" + stage])
    ended = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "stage-end", ["stage=" + stage, "status=0", "secs=3"])

    assert (started, ended) == (0, 0)


@pytest.mark.parametrize("stage", ["plan", "refactor-loop", "structural", "rebase", "merge", "release"])
def test_4232_strict_writes_a_stage_start_and_end_of_each_stage_the_plan_rebase_merge_and_release_add(clone, stage):
    started = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "stage-start", ["stage=" + stage])
    ended = event.mark_at(event.RunPlace(str(clone), {"issue": "7"}), "stage-end", ["stage=" + stage, "status=1", "secs=3"])

    assert (started, ended) == (0, 0)


def test_6126_strict_event_sh_writes_a_stage_start_and_end_of_the_branch_checks_stage(clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    lines = [("stage-start", ["stage=branch-checks"]), ("stage-end", ["stage=branch-checks", "status=1", "secs=3"])]

    answers = [write("sh", clone, monkeypatch, run_cli, name, fields) for name, fields in lines]

    assert [code for code, _ in answers] == [0, 0], [err for _, err in answers]


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_strict_accepts_a_bail_with_cause_branch_rejected(how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "bail", ["cause=branch-rejected"])
    err = capfd.readouterr().err if err is None else err

    assert code == 0, err


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_4719_strict_accepts_a_bail_with_cause_go_red_probe_unresolvable(how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "bail", ["cause=go-red-probe-unresolvable"])
    err = capfd.readouterr().err if err is None else err

    assert code == 0, err


@pytest.mark.parametrize("how", ["mark", "sh"])
def test_4929_strict_accepts_a_bail_with_cause_route_unresolved(how, clone, tmp_path, monkeypatch, run_cli, capfd):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write(how, clone, monkeypatch, run_cli, "bail", ["cause=route-unresolved"])
    err = capfd.readouterr().err if err is None else err

    assert code == 0, err


def test_5161_strict_event_sh_accepts_a_park_line_with_or_without_blockers_and_refuses_a_question_not_yes_or_no(
        clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    lines = [["cause=needs a decision", "blocked_by=12,34", "question=yes"],
             ["cause=blocked", "blocked_by=", "question=no"],
             ["cause=blocked", "blocked_by=", "question=maybe"]]

    answers = [write("sh", clone, monkeypatch, run_cli, "park", fields) for fields in lines]

    assert [code for code, _ in answers] == [0, 0, 2], [err for _, err in answers]


def test_4712_strict_event_sh_refuses_a_deviated_event_without_its_rule_and_writes_one_that_names_it(
    clone, tmp_path, monkeypatch, run_cli
):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    missing, _ = write("sh", clone, monkeypatch, run_cli, "deviated", ["step=3", "reason=x"])
    named, _ = write("sh", clone, monkeypatch, run_cli, "deviated", ["rule=graded-edit", "step=3", "reason=x"])

    assert (missing, named) == (2, 0)


def test_4741_strict_event_sh_refuses_a_pin_retired_event_and_the_table_declares_no_mutation_record_restored(
        clone, tmp_path, monkeypatch, run_cli):
    from veri import event_table
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["pin-retired", "reason=x"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert (code, sorted({"pin-retired", "mutation-record-restored"} & set(event_table.EVENTS))) == (2, []), err


def test_strict_refuses_the_retired_unpinnable_step_event_with_2(clone, tmp_path, run_cli, monkeypatch):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    retired = "-".join(["unpinnable", "step"])

    code, _, err = run_cli(event, [retired, "step=x", "reason=y"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 2, err
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []


def test_4879_strict_event_sh_writes_a_done_event_naming_its_run_by_its_issue(clone, tmp_path, monkeypatch, run_cli):
    import json
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["done", "pr=issue#7"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 0, err
    assert [json.loads(line)["pr"] for line in (clone / ".tdd" / "events.jsonl").read_text().splitlines()] == ["issue#7"]


def test_4879_strict_event_sh_refuses_a_done_event_whose_pr_names_no_issue_number(clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    codes = [run_cli(event, ["done", f"pr={pr}"], env={"VERI_ISSUE": "7"}, cwd=clone)[0]
             for pr in ("issue#", "issue#x", "issue")]

    assert codes == [2, 2, 2]
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []


def test_5159_strict_event_sh_writes_a_vish_takeover_naming_its_fallback_mode(clone, tmp_path, monkeypatch, run_cli):
    import json
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-takeover", "mode=fallback"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 0, err
    written = [[json.loads(line) for line in path.read_text().splitlines()] for path in journals(clone, tmp_path)]
    assert [[(line["event"], line["mode"]) for line in lines] for lines in written] == [[("vish-takeover", "fallback")]] * 2


def test_5159_strict_event_sh_writes_a_vish_handback_naming_its_pr_ready_outcome(clone, tmp_path, monkeypatch, run_cli):
    import json
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-handback", "outcome=pr-ready"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 0, err
    written = [[json.loads(line) for line in path.read_text().splitlines()] for path in journals(clone, tmp_path)]
    assert [[(line["event"], line["outcome"]) for line in lines] for lines in written] == [[("vish-handback", "pr-ready")]] * 2


def test_5159_strict_event_sh_writes_a_vish_handback_naming_its_parked_outcome(clone, tmp_path, monkeypatch, run_cli):
    import json
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-handback", "outcome=parked"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 0, err
    written = [[json.loads(line) for line in path.read_text().splitlines()] for path in journals(clone, tmp_path)]
    assert [[(line["event"], line["outcome"]) for line in lines] for lines in written] == [[("vish-handback", "parked")]] * 2


def test_5159_strict_event_sh_writes_a_vish_handback_naming_its_released_outcome(clone, tmp_path, monkeypatch, run_cli):
    import json
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-handback", "outcome=released"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 0, err
    written = [[json.loads(line) for line in path.read_text().splitlines()] for path in journals(clone, tmp_path)]
    assert [[(line["event"], line["outcome"]) for line in lines] for lines in written] == [[("vish-handback", "released")]] * 2


def test_5159_strict_event_sh_refuses_a_vish_handback_naming_an_undeclared_outcome(clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-handback", "outcome=other"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 2, err
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []


def test_5159_strict_event_sh_appends_a_vish_takeover_naming_its_hand_mode_to_the_issues_journal(clone, tmp_path, monkeypatch, run_cli):
    import json
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-takeover", "mode=hand"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 0, err
    journal = tmp_path / "runs" / "acme-widgets" / "7.jsonl"
    assert [(line["event"], line["mode"]) for line in map(json.loads, journal.read_text().splitlines())] == [("vish-takeover", "hand")]


def test_5159_strict_event_sh_refuses_a_vish_takeover_naming_an_undeclared_mode(clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-takeover", "mode=other"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 2, err
    journal = tmp_path / "runs" / "acme-widgets" / "7.jsonl"
    assert not journal.exists() or journal.read_bytes() == b""


def test_5227_strict_event_sh_writes_a_pr_ready_vish_handback_carrying_its_pr_url(clone, tmp_path, monkeypatch, run_cli):
    import json
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-handback", "outcome=pr-ready", "pr=https://github.com/o/r/pull/7"],
                           env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 0, err
    written = [[json.loads(line) for line in path.read_text().splitlines()] for path in journals(clone, tmp_path)]
    assert [[(line["event"], line["outcome"], line["pr"]) for line in lines] for lines in written] == [
        [("vish-handback", "pr-ready", "https://github.com/o/r/pull/7")]] * 2


def test_5227_strict_event_sh_refuses_a_vish_handback_whose_pr_is_not_a_url(clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, _, err = run_cli(event, ["vish-handback", "outcome=pr-ready", "pr=7"], env={"VERI_ISSUE": "7"}, cwd=clone)

    assert code == 2, err
    assert [path for path in journals(clone, tmp_path) if path.exists() and path.read_bytes()] == []


def test_5211_record_merged_still_appends_its_merged_line_when_the_journal_holds_a_merged_line_only_for_a_different_pr(
        clone, tmp_path):
    other, this = "https://github.com/acme/widgets/pull/1", "https://github.com/acme/widgets/pull/2"
    journal = tmp_path / "runs" / "acme-widgets" / "7.jsonl"
    journal.parent.mkdir(parents=True)
    journal.write_text(json.dumps({"event": "merged", "pr": other, "tag": "", "message": ""}) + "\n")

    code = event.record_merged(str(clone), 7, this)

    assert code == 0
    assert [json.loads(line)["pr"] for line in journal.read_text().splitlines()] == [other, this]


def test_5211_record_merged_appends_nothing_when_the_journal_already_holds_a_merged_line_for_that_pr(clone, tmp_path):
    pr = "https://github.com/acme/widgets/pull/2"
    journal = tmp_path / "runs" / "acme-widgets" / "7.jsonl"
    journal.parent.mkdir(parents=True)
    journal.write_text(json.dumps({"event": "merged", "pr": pr, "tag": "", "message": ""}) + "\n")

    code = event.record_merged(str(clone), 7, pr)

    assert code == 0
    assert [json.loads(line)["pr"] for line in journal.read_text().splitlines()] == [pr]


def test_5211_record_merged_still_appends_its_merged_line_when_the_journal_holds_a_non_merged_event_for_that_pr(
        clone, tmp_path):
    pr = "https://github.com/acme/widgets/pull/2"
    journal = tmp_path / "runs" / "acme-widgets" / "7.jsonl"
    journal.parent.mkdir(parents=True)
    journal.write_text(json.dumps({"event": "done", "pr": pr}) + "\n")

    code = event.record_merged(str(clone), 7, pr)

    assert code == 0
    assert [(line["event"], line["pr"]) for line in map(json.loads, journal.read_text().splitlines())] == [
        ("done", pr), ("merged", pr)]


def test_5211_event_sh_merged_writes_through_one_record_merged_call_with_the_issue_and_the_pr(
        clone, monkeypatch, run_cli):
    pr = "https://github.com/acme/widgets/pull/2"
    seen = []
    monkeypatch.setattr(event, "record_merged", lambda *args, **kwargs: seen.append(args) or 0, raising=False)

    code, _, err = run_cli(event, ["merged", "pr=" + pr], env={"VERI_ISSUE": "7", "VERI_EVENT_STRICT": "0"},
                           cwd=clone)

    assert (code, [(str(a[1]), a[2]) for a in seen if len(a) >= 3]) == (0, [("7", pr)]), err


def test_5255_event_defines_no_six_parameter_append_or_mark():
    assert not {"append", "mark"} & set(dir(event))


def test_5344_event_sh_under_strict_accepts_and_writes_a_reroute_with_kind_missing_and_one_with_kind_later(
        clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    codes = [write("sh", clone, monkeypatch, run_cli, "reroute", ["kind=" + kind]) for kind in ("missing", "later")]
    journal = clone / ".tdd" / "events.jsonl"

    assert [code for code, _ in codes] == [0, 0], codes
    assert [(line["event"], line["kind"]) for line in map(json.loads, journal.read_text().splitlines())] == [
        ("reroute", "missing"), ("reroute", "later")]


def test_5604_event_sh_under_strict_accepts_and_writes_a_replanned_with_verdict_pass(
        clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write("sh", clone, monkeypatch, run_cli, "replanned", ["verdict=pass"])
    journal = clone / ".tdd" / "events.jsonl"

    assert code == 0, err
    assert [(line["event"], line["verdict"]) for line in map(json.loads, journal.read_text().splitlines())] == [
        ("replanned", "pass")]


def test_5604_event_sh_under_strict_refuses_a_replanned_with_verdict_maybe(
        clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write("sh", clone, monkeypatch, run_cli, "replanned", ["verdict=maybe"])

    assert code == 2, err


def test_5985_event_sh_under_strict_accepts_and_writes_a_run_alive_with_the_leaf_name(
        clone, tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")

    code, err = write("sh", clone, monkeypatch, run_cli, "run-alive", ["name=developer"])
    journal = clone / ".tdd" / "events.jsonl"

    assert code == 0, err
    assert [(line["event"], line["name"]) for line in map(json.loads, journal.read_text().splitlines())] == [
        ("run-alive", "developer")]


def merged_lines(path):
    return [(line["event"], line["pr"], line["tag"], line["message"])
            for line in map(json.loads, path.read_text().splitlines())]


@pytest.mark.parametrize("by_keyword", [False, True])
def test_6001_record_merged_writes_the_releases_tag_and_message_on_the_merged_line(
        by_keyword, clone, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    pr = "https://github.com/acme/widgets/pull/2"
    release = event.Release(tag="v1.2.0", message="fixes the thing")

    code = (event.record_merged(str(clone), 7, pr, release=release) if by_keyword
            else event.record_merged(str(clone), 7, pr, release))

    assert code == 0
    assert [merged_lines(path) for path in journals(clone, tmp_path)] == [
        [("merged", pr, "v1.2.0", "fixes the thing")]] * 2


def test_6001_record_merged_without_a_release_writes_an_empty_tag_and_message(clone, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    pr = "https://github.com/acme/widgets/pull/2"

    code = event.record_merged(str(clone), 7, pr)

    assert code == 0
    assert [merged_lines(path) for path in journals(clone, tmp_path)] == [[("merged", pr, "", "")]] * 2


def test_6001_record_merged_with_a_release_appends_nothing_for_a_pr_already_recorded(clone, tmp_path):
    pr = "https://github.com/acme/widgets/pull/2"
    event.record_merged(str(clone), 7, pr, event.Release("v1.2.0", "first"))

    code = event.record_merged(str(clone), 7, pr, event.Release("v1.3.0", "second"))

    assert code == 0
    assert [merged_lines(path) for path in journals(clone, tmp_path)] == [[("merged", pr, "v1.2.0", "first")]] * 2
