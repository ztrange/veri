"""`<issue>.metrics.json`, the published metrics file `event.sh` keeps beside each issue's journal (PRD 035.2, MF1 to
MF6)."""
import collections
import errno
import importlib
import json
import os
import tempfile

import pytest


@pytest.fixture
def event():
    return importlib.import_module("veri.event")


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


@pytest.fixture
def metrics_fold():
    return importlib.import_module("veri.metrics_fold")


def clone_at(root, origin="https://github.com/acme/widgets.git"):
    clone = root / "clone"
    (clone / ".git").mkdir(parents=True)
    config = '[core]\n\tbare = false\n' + ('[remote "origin"]\n\turl = %s\n' % origin if origin else "")
    (clone / ".git" / "config").write_text(config)
    return clone


LEAF = {"issue": "42", "actor": "developer", "phase": "red", "step": "one", "attempt": "1"}


def leaf_exit(event, clone, status="0", ts=1700000100):
    """A red leaf of issue 42 launched then exited with <status>; the codes of both event calls."""
    return (event.append_at(event.RunPlace(str(clone), LEAF), "launch", ["name=develop-red", "cmd=run-leaf.sh", "model="], ts=ts),
            event.append_at(event.RunPlace(str(clone), LEAF), "exit", ["status=" + status, "secs=30"], ts=ts + 30))


def test_after_a_leafs_exit_the_metrics_file_beside_the_journal_holds_the_json_object_of_the_journal_with_that_line(
        tmp_path, event, monkeypatch):
    clone = clone_at(tmp_path)
    monkeypatch.delenv("VERI_AWAKE_CLOCK", raising=False)
    readings = iter([500, 530])
    monkeypatch.setattr("time.clock_gettime", lambda clock: next(readings))

    codes = leaf_exit(event, clone, status="2")

    published = json.loads((tmp_path / "runs" / "acme-widgets" / "42.metrics.json").read_text())
    spent = {"turns": 0, "input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0,
             "cache_creation_input_tokens": 0, "cost_usd": 0}
    killed = dict(spent, attempts=1, reject=0, kills=1, api_seconds=0, **{"pass": 0})
    rejects = dict.fromkeys(("caught", "flipped", "overturned", "unresolved", "pending", "untracked"), 0)
    assert codes == (0, 0)
    assert published == {
        "run": {"issue": "42", "outcome": "unknown", "wall_seconds": None, "awake_seconds": None, "bails": [],
                "github_calls": None, "caused_by": None},
        "runs": [{"index": 1, "ended": None, "cause": None, "wall_seconds": None, "awake_seconds": None,
                  "sessions": 0, "leaves": 1, "cost_usd": 0.0}],
        "stages": {},
        "phases": {"red": dict(killed, wall_seconds=30, verified_steps=0, first_try_pass=0, revise_cycles=0,
                               rejects=rejects)},
        "leaves": {"develop-red": dict(killed, wall_seconds=30)},
        "steps": [dict(killed, text="one", wall_seconds=None, retries=0, no_verdict=0, rejects=rejects, former=[])],
        "conductor": {"cost_usd": None, "turns": None, "sessions": 0, "starts": [], "model": None,
                      "estimated": False, "priced": False, "by_phase": None, "by_kind": None},
        "rework": {"rejected": 0, "repairs": 0, "lost": 0, "conductor": None, "total": None},
        "codebase_health": None,
        "total": dict(spent, includes_conductor=False)}


USAGE = ["duration_ms=1000", "duration_api_ms=900", "num_turns=4", "total_cost_usd=1.50", "input_tokens=10",
         "output_tokens=20", "cache_read_input_tokens=30", "cache_creation_input_tokens=40", "model=claude-sonnet-4"]


def metrics_file(root, issue="42"):
    return root / "runs" / "acme-widgets" / ("%s.metrics.json" % issue)


def test_4228_after_a_stage_end_the_metrics_file_holds_the_object_of_the_journal_with_that_line(tmp_path, event):
    clone = clone_at(tmp_path)
    run = {"issue": "42", "actor": "", "phase": "", "step": "", "attempt": ""}

    started = event.append_at(event.RunPlace(str(clone), run), "stage-start", ["stage=baseline"], ts=1700000000)
    written_at_start = metrics_file(tmp_path).exists()
    ended = event.append_at(event.RunPlace(str(clone), run), "stage-end", ["stage=baseline", "status=1", "secs=12"], ts=1700000012)

    published = json.loads(metrics_file(tmp_path).read_text())
    assert (started, written_at_start, ended) == (0, False, 0)
    assert published["stages"]["baseline"] == {"runs": 1, "ok": 0, "failed": 1, "no_answer": 0, "nothing": 0,
                                               "unended": 0, "wall_seconds": 12}


def test_an_event_of_any_other_name_leaves_the_files_absence_and_its_bytes_unchanged(tmp_path, event):
    clone = clone_at(tmp_path)

    launched = event.append_at(event.RunPlace(str(clone), LEAF), "launch", ["name=develop-red", "cmd=run-leaf.sh", "model="], ts=1700000000)
    absent = metrics_file(tmp_path).exists()
    event.append_at(event.RunPlace(str(clone), LEAF), "exit", ["status=0", "secs=30"], ts=1700000030)
    before = metrics_file(tmp_path).read_bytes()
    later = [event.append_at(event.RunPlace(str(clone), LEAF), "usage", USAGE, ts=1700000031),
             event.append_at(event.RunPlace(str(clone), LEAF), "verdict", ["verdict=PASS", "reason="], ts=1700000032),
             event.append_at(event.RunPlace(str(clone), dict(LEAF, step="two")), "step-start", [], ts=1700000033)]

    assert (launched, absent, later) == (0, False, [0, 0, 0])
    assert metrics_file(tmp_path).read_bytes() == before


def test_the_file_is_renamed_into_place_from_its_own_directory_so_a_failed_rename_leaves_the_previous_one_whole(
        tmp_path, event, monkeypatch):
    clone = clone_at(tmp_path)
    leaf_exit(event, clone)
    before = metrics_file(tmp_path).read_bytes()
    renames = []

    def refuse(source, target):
        if os.path.basename(target) != "identity.json":
            renames.append((os.path.dirname(source), os.path.basename(source) != os.path.basename(target), target))
        raise OSError(errno.EIO, "rename refused")

    monkeypatch.setattr(os, "replace", refuse)
    monkeypatch.setattr(os, "rename", refuse)
    event.mark_at(event.RunPlace(str(clone), LEAF), "exit", ["status=2", "secs=30"], ts=1700000200)

    directory = metrics_file(tmp_path).parent
    assert renames == [(str(directory), True, str(metrics_file(tmp_path)))]
    assert metrics_file(tmp_path).read_bytes() == before
    assert sorted(path.name for path in directory.iterdir() if path.name != "identity.json") == [
        "42.jsonl", "42.metrics.json"]


def test_a_journal_alone_folds_with_every_figure_that_needs_a_missing_file_null_and_no_error(tmp_path, event, metrics, metrics_fold):
    clone = clone_at(tmp_path)
    leaf_exit(event, clone)
    event.append_at(event.RunPlace(str(clone), dict(LEAF, actor="conductor")), "bail", ["cause=uncovered", "classification=process"], ts=1700000400)
    alone = tmp_path / "elsewhere" / "42.jsonl"
    alone.parent.mkdir()
    alone.write_bytes((tmp_path / "runs" / "acme-widgets" / "42.jsonl").read_bytes())

    folded = metrics.as_json(metrics_fold.fold(metrics_fold.Journal("42", str(alone), None, run=None)))

    assert folded["phases"]["red"]["attempts"] == 1
    assert (folded["conductor"]["cost_usd"], folded["conductor"]["turns"], folded["conductor"]["model"]) == (None, None, None)
    assert folded["run"]["outcome"] == "bailed"
    assert folded["run"]["bails"] == [{"cause": "uncovered", "classification": "process", "phase": "red", "step": "one"}]


def test_a_journal_alone_whose_run_left_no_ending_mark_has_an_outcome_of_null(tmp_path, event, metrics, metrics_fold):
    clone = clone_at(tmp_path)
    leaf_exit(event, clone)

    folded = metrics.as_json(metrics_fold.fold(
        metrics_fold.Journal("42", str(tmp_path / "runs" / "acme-widgets" / "42.jsonl"), None, run=None)))

    assert folded["run"]["outcome"] is None


def test_two_runs_of_the_issue_in_two_worktrees_make_one_metrics_file_covering_both(tmp_path, event):
    first, second = clone_at(tmp_path / "a"), clone_at(tmp_path / "b")

    leaf_exit(event, first, status="2")
    leaf_exit(event, second, ts=1700000500)

    red = json.loads(metrics_file(tmp_path).read_text())["phases"]["red"]
    assert (red["attempts"], red["kills"]) == (2, 1)


@pytest.mark.parametrize("origin, issue", [("https://github.com/acme/widgets.git", ""), (None, "42")],
                         ids=["an event with no issue", "a clone with no origin remote"])
def test_a_run_that_writes_no_journal_writes_no_metrics_file_and_prints_nothing_about_it(
        tmp_path, event, capfd, origin, issue):
    clone = clone_at(tmp_path, origin=origin)
    context = dict(LEAF, issue=issue)

    codes = [event.append_at(event.RunPlace(str(clone), context), name, fields, ts=1700000000 + at) for at, (name, fields) in enumerate([
        ("launch", ["name=develop-red", "cmd=run-leaf.sh", "model="]), ("exit", ["status=0", "secs=30"]),
        ("step-done", []), ("bail", ["cause=uncovered"]), ("done", ["pr=https://github.com/acme/widgets/pull/1"])])]

    assert (codes, capfd.readouterr().err) == ([0] * 5, "")
    assert sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*.json")) == []


@pytest.fixture
def unwritable(monkeypatch):
    """Make a directory refuse new files as a non-root writer meets one of mode 555: creating a file in it answers
    EACCES (chmod is no proof, since uid 0 ignores it); appending to a file already in it still works."""
    real = tempfile.mkstemp

    def make(directory):
        def refused(*args, **kwargs):
            if os.path.realpath(kwargs.get("dir") or "") == os.path.realpath(directory):
                raise PermissionError(errno.EACCES, "Permission denied", str(directory))
            return real(*args, **kwargs)
        monkeypatch.setattr(tempfile, "mkstemp", refused)

    return make


@pytest.mark.parametrize("failure", ["the fold raises", "the directory is not writable"])
def test_a_metrics_file_that_cannot_be_computed_or_written_leaves_the_event_written_its_exit_0_and_one_stderr_line(
        tmp_path, event, monkeypatch, capfd, unwritable, failure):
    clone = clone_at(tmp_path)
    leaf_exit(event, clone)
    capfd.readouterr()
    if failure == "the fold raises":
        def broken(*args, **kwargs):
            raise RuntimeError("fold broke")
        monkeypatch.setattr(importlib.import_module("metrics_fold"), "fold", broken)
    else:
        unwritable(metrics_file(tmp_path).parent)

    code = event.append_at(event.RunPlace(str(clone), LEAF), "exit", ["status=2", "secs=40"], ts=1700000300)

    err = capfd.readouterr().err
    journal = (tmp_path / "runs" / "acme-widgets" / "42.jsonl").read_text().splitlines()
    own = (clone / ".tdd" / "events.jsonl").read_text().splitlines()
    assert code == 0
    assert journal[-1] == own[-1] and json.loads(own[-1])["secs"] == "40"
    assert len(err.splitlines()) == 1 and str(metrics_file(tmp_path)) in err, err
    assert ("fold broke" if failure == "the fold raises" else "Permission denied") in err, err


def test_4576_the_metrics_file_of_a_journal_holding_two_bails_lists_both_under_run_bails_in_log_order(tmp_path, event):
    clone = clone_at(tmp_path)
    refactor = {"issue": "42", "actor": "conductor", "phase": "refactor", "step": "one", "attempt": "1"}
    green = {"issue": "42", "actor": "conductor", "phase": "green", "step": "two", "attempt": "2"}

    codes = (event.append_at(event.RunPlace(str(clone), refactor), "bail", ["cause=needs-user", "classification=process"], ts=1700000000),
             event.append_at(event.RunPlace(str(clone), green), "bail", ["cause=revise-impossible", "classification=system"], ts=1700000060))

    published = json.loads(metrics_file(tmp_path).read_text())
    assert codes == (0, 0)
    assert published["run"]["bails"] == [
        {"cause": "needs-user", "classification": "process", "phase": "refactor", "step": "one"},
        {"cause": "revise-impossible", "classification": "system", "phase": "green", "step": "two"}]


def test_publish_takes_a_journal_and_writes_the_object_of_its_figures_to_the_target(tmp_path, metrics, metrics_fold):
    path = tmp_path / "events.jsonl"
    path.write_text(json.dumps({"ts": 10, "event": "step-start", "step": "one"}) + "\n")
    read = metrics_fold.Journal("42", str(path), None, run=None)
    (tmp_path / "out").mkdir()
    target = tmp_path / "out" / "42.metrics.json"

    metrics.publish(str(target), read)

    expected = {
        "run": {"issue": "42", "outcome": None, "wall_seconds": None, "awake_seconds": None, "bails": []},
        "runs": [{"index": 1, "ended": None, "cause": None, "wall_seconds": None, "awake_seconds": None,
                  "sessions": 0, "leaves": 0, "cost_usd": 0.0}],
        "stages": {},
        "phases": {},
        "leaves": {},
        "steps": [],
        "conductor": {"cost_usd": None, "turns": None, "sessions": 0, "starts": [], "model": None,
                      "estimated": False, "priced": False, "by_phase": None},
        "total": {"turns": 0, "input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0,
                  "cache_creation_input_tokens": 0, "cost_usd": 0, "includes_conductor": False}}
    published = json.loads(target.read_text())
    assert target.read_text() == json.dumps(published, indent=2) + "\n"
    assert published.pop("codebase_health", "absent") is None
    published.pop("rework", None)
    published["run"].pop("github_calls", None)
    published["run"].pop("caused_by", None)
    published["conductor"].pop("by_kind", None)
    assert json.dumps(published) == json.dumps(expected)
    assert [entry.name for entry in target.parent.iterdir()] == ["42.metrics.json"]


def test_publish_of_a_journal_that_cannot_be_read_raises_and_leaves_the_target_as_it_was(tmp_path, metrics,
                                                                                       metrics_fold):
    target = tmp_path / "42.metrics.json"
    target.write_text("previous\n")

    with pytest.raises(FileNotFoundError):
        metrics.publish(str(target), metrics_fold.Journal("42", str(tmp_path / "missing.jsonl"), None, run=None))

    assert target.read_text() == "previous\n"


def test_6623_an_opus_5_6_turn_reads_the_same_dollars_from_its_conductor_turn_line_and_an_open_session_of_the_metrics_file(
        tmp_path, event, monkeypatch):
    clone = clone_at(tmp_path)
    worktree = clone / ".tdd" / "wt" / "42"
    (worktree / ".git").mkdir(parents=True)
    (worktree / ".git" / "config").write_text((clone / ".git" / "config").read_text())
    monkeypatch.chdir(clone)
    usage = {"input_tokens": 1_000_000, "cache_read_input_tokens": 2_000_000,
             "cache_creation": {"ephemeral_5m_input_tokens": 3_000_000, "ephemeral_1h_input_tokens": 4_000_000},
             "output_tokens": 5_000_000}
    record = {"type": "assistant", "session_id": "4d1a",
              "message": {"id": "msg_1", "model": "claude-opus-5-6", "content": [], "usage": usage}}
    (clone / ".tdd" / "conductor-42.log").write_text(json.dumps(record) + "\n")
    logs = collections.defaultdict(importlib.import_module("veri.metrics_sessions").ConductorLog)

    importlib.import_module("veri.conductor_journal").journal_turn("42", logs, record)
    leaf_exit(event, worktree)

    rows = map(json.loads, (tmp_path / "runs" / "acme-widgets" / "42.jsonl").read_text().splitlines())
    lines = [float(row["total_cost_usd"]) for row in rows if row["event"] == "conductor-turn"]
    conductor = json.loads(metrics_file(tmp_path).read_text())["conductor"]
    assert (lines, conductor["cost_usd"], conductor["estimated"]) == (
        [pytest.approx(151.40)], pytest.approx(151.40), True)
