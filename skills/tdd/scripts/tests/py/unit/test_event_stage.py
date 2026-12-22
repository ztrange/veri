"""event.stage: one helper marks a stage, a `stage-start` before its body and a `stage-end` after it on every exit
(PRD 035.5a, MW2, MW8)."""
import json

import pytest
from veri import event


@pytest.fixture
def run(tmp_path, monkeypatch):
    """A run directory, holding its `.tdd/`, and a monotonic clock that reads 100 s, then 107.9 s."""
    readings = iter([100.0, 107.9])
    monkeypatch.setattr(event.time, "monotonic", lambda: next(readings))
    (tmp_path / ".tdd").mkdir()
    return tmp_path


def stage_lines(run):
    log = run / ".tdd" / "events.jsonl"
    return [{key: line[key] for key in ("event", "stage", "status", "secs", "issue") if key in line}
            for line in map(json.loads, log.read_text().splitlines())]


@pytest.mark.parametrize("code", [0, 1, 2])
def test_4228_a_stage_writes_its_start_runs_its_body_and_writes_its_end_with_the_bodys_exit_code_and_whole_seconds(
        run, code):
    returned = event.stage("baseline", lambda: code, event.RunPlace(str(run), {"issue": "7"}))

    assert returned == code
    assert stage_lines(run) == [{"event": "stage-start", "stage": "baseline", "issue": "7"},
                                {"event": "stage-end", "stage": "baseline", "status": str(code), "secs": "7",
                                 "issue": "7"}]


def test_4228_a_body_that_raises_ends_its_stage_with_status_2_and_its_error_goes_on(run):
    def body():
        raise RuntimeError("broken")

    with pytest.raises(RuntimeError, match="broken"):
        event.stage("preflight", body, event.RunPlace(str(run), {"issue": "7"}))

    assert stage_lines(run)[-1] == {"event": "stage-end", "stage": "preflight", "status": "2", "secs": "7",
                                    "issue": "7"}


@pytest.mark.parametrize("code", [0, 1, 3])
def test_4228_with_the_journal_directory_unwritable_a_stage_returns_its_bodys_exit_code_unchanged(run, code, capfd):
    (run / ".tdd" / "events.jsonl").mkdir()  # a directory where the run's event log should be

    returned = event.stage("baseline", lambda: code, event.RunPlace(str(run), {"issue": "7"}))

    assert returned == code
    assert list((run / ".tdd" / "events.jsonl").iterdir()) == []
    assert capfd.readouterr().err != ""


@pytest.mark.parametrize("code", [4, 128])
def test_4228_a_body_exit_code_outside_0_to_3_ends_its_stage_with_status_2_and_is_returned_unchanged(run, code):
    returned = event.stage("preflight", lambda: code, event.RunPlace(str(run), {"issue": "7"}))

    assert returned == code
    assert stage_lines(run)[-1] == {"event": "stage-end", "stage": "preflight", "status": "2", "secs": "7",
                                    "issue": "7"}


@pytest.mark.parametrize("code", [0, 1, 3])
def test_4228_a_stage_line_whose_write_exits_the_process_still_runs_the_body_and_returns_its_code(run, monkeypatch, code):
    ran = []

    def short_write(*args, **kwargs):
        raise SystemExit(2)  # append_once's short journal write

    monkeypatch.setattr(event, "append_at", short_write)

    returned = event.stage("baseline", lambda: ran.append(code) or code, event.RunPlace(str(run), {"issue": "7"}))

    assert (returned, ran) == (code, [code])


@pytest.mark.parametrize("code", [0, 1, 2])
def test_4230_a_stage_in_a_directory_with_no_tdd_runs_its_body_unmarked_and_creates_no_tdd(tmp_path, code):
    returned = event.stage("ci-wait", lambda: code, event.RunPlace(str(tmp_path), {"issue": "7"}))

    assert (returned, (tmp_path / ".tdd").exists()) == (code, False)


@pytest.mark.parametrize("code", [0, 1, 3, 4])
def test_6001_a_stage_given_a_run_place_writes_its_two_lines_there_and_returns_its_bodys_code(run, code):
    returned = event.stage("baseline", lambda: code, event.RunPlace(str(run), {"issue": "7"}))

    assert returned == code
    assert stage_lines(run) == [{"event": "stage-start", "stage": "baseline", "issue": "7"},
                                {"event": "stage-end", "stage": "baseline", "status": str(code if code < 4 else 2),
                                 "secs": "7", "issue": "7"}]


@pytest.mark.parametrize("environ,issue", [({"VERI_ISSUE": "8", "VERI_STATE_LABEL_ISSUE": "9"}, "8"),
                                           ({"VERI_ISSUE": "", "VERI_STATE_LABEL_ISSUE": "9"}, "9")])
def test_6001_a_run_place_whose_context_is_none_takes_the_environments_context(run, monkeypatch, environ, issue):
    for name, value in environ.items():
        monkeypatch.setenv(name, value)

    event.stage("baseline", lambda: 0, event.RunPlace(str(run), None))

    assert [line["issue"] for line in stage_lines(run)] == [issue, issue]


def test_6001_a_stage_given_no_place_marks_the_repository_top_of_the_cwd_with_the_environments_context(
        run, monkeypatch):
    (run / ".git").mkdir()
    (run / "below").mkdir()
    monkeypatch.chdir(run / "below")
    monkeypatch.setenv("VERI_ISSUE", "8")

    returned = event.stage("baseline", lambda: 1)

    assert returned == 1
    assert [(line["event"], line["issue"]) for line in stage_lines(run)] == [("stage-start", "8"), ("stage-end", "8")]


def test_6001_a_journal_only_run_place_in_a_main_working_tree_writes_both_lines_to_the_issues_journal_alone(run):
    (run / ".git").mkdir()
    (run / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    returned = event.stage("rebase", lambda: 0, event.RunPlace(str(run), {"issue": "7"}, True))

    journal = run / "runs" / "acme-widgets" / "7.jsonl"
    assert returned == 0
    assert [json.loads(line)["event"] for line in journal.read_text().splitlines()] == ["stage-start", "stage-end"]
    assert not (run / ".tdd" / "events.jsonl").exists()
