"""Cases for the machine-wide run journal under $VERI_HOME."""
import os
import re

import pytest

from conftest import ROOT


def test_hermetic_environment_points_veri_home_at_the_cases_tmp_path(tmp_path):
    assert os.environ.get("VERI_HOME") == str(tmp_path)


def test_event_line_is_appended_byte_for_byte_to_the_journal_while_events_jsonl_keeps_its_path(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[core]\n\tbare = false\n[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    per_run = (clone / ".tdd" / "events.jsonl").read_bytes()
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    assert (code, per_run.count(b"\n")) == (0, 1)
    assert journal.read_bytes() == per_run


def test_mark_at_writes_the_same_events_jsonl_and_journal_lines_as_mark(tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(event.time, "time", lambda: 1700000000)
    for name in ("VERI_ACTOR", "VERI_PHASE", "VERI_STEP", "VERI_ATTEMPT", "VERI_SKILL_COMMIT",
                 "VERI_STATE_LABEL_ISSUE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERI_ISSUE", "42")
    config = '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n'
    clones = []
    for name in ("via-mark", "via-mark-at"):
        clone = tmp_path / name
        (clone / ".git").mkdir(parents=True)
        (clone / ".git" / "config").write_text(config)
        clones.append(clone)
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    context = {"issue": "42"}

    monkeypatch.chdir(clones[0])
    code_mark = event.main([b"done", b"pr=https://x/pull/1"])
    journal_mark = journal.read_bytes()
    journal.unlink()
    code_at = event.mark_at(event.RunPlace(str(clones[1]), context), "done", ["pr=https://x/pull/1"], ts=1700000000)

    lines = [(c / ".tdd" / "events.jsonl").read_bytes() for c in clones]
    assert (code_mark, code_at) == (0, 0)
    assert lines[0] == lines[1] and lines[0].count(b"\n") == 1
    assert journal.read_bytes() == journal_mark == lines[0]


def test_5250_run_place_is_frozen_so_assigning_a_field_raises(tmp_path):
    import dataclasses
    import importlib
    event = importlib.import_module("veri.event")
    place = event.RunPlace(str(tmp_path), {"issue": "42"})

    with pytest.raises(dataclasses.FrozenInstanceError):
        place.journal_only_on_main = True


def test_journal_only_on_main_writes_the_journal_and_no_events_jsonl_in_a_main_working_tree(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}, True), "done", ["pr=https://x/pull/1"], ts=1700000000)

    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    assert (code, journal.read_bytes().count(b"\n"), (clone / ".tdd" / "events.jsonl").exists()) == (0, 1, False)


def test_journal_only_on_main_still_appends_to_events_jsonl_in_a_linked_run_worktree(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    worktree = tmp_path / "worktree"
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: " + str(tmp_path / "clone" / ".git" / "worktrees" / "w") + "\n")

    code = event.append_at(event.RunPlace(str(worktree), {"issue": "42"}, True), "done", ["pr=https://x/pull/1"], ts=1700000000)

    per_run = worktree / ".tdd" / "events.jsonl"
    assert (code, per_run.read_bytes().count(b"\n")) == (0, 1)


@pytest.mark.parametrize("gitdir, checkout, named, core", [
    ("super/.git/modules/lib/sub", "super/lib/sub", "../../.git/modules/lib/sub",
     "[core]\n\tworktree = ../../../../lib/sub\n"),
    ("sepgit", "sep", "{}/sepgit", ""),
], ids=["submodule", "separate-git-dir"])
def test_6672_journal_only_on_main_writes_no_events_jsonl_in_a_main_working_tree_whose_dot_git_is_a_file(
        tmp_path, gitdir, checkout, named, core):
    import importlib
    event = importlib.import_module("veri.event")
    gitdir, checkout = tmp_path / gitdir, tmp_path / checkout
    gitdir.mkdir(parents=True)
    (gitdir / "config").write_text(core + '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    checkout.mkdir(parents=True)
    (checkout / ".git").write_text("gitdir: " + named.format(tmp_path) + "\n")

    code = event.append_at(event.RunPlace(str(checkout), {"issue": "42"}, True), "done", ["pr=https://x/pull/1"],
                           ts=1700000000)

    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    assert (code, journal.read_bytes().count(b"\n"), (checkout / ".tdd" / "events.jsonl").exists()) == (0, 1, False)


def test_6672_journal_only_on_main_still_appends_to_events_jsonl_in_a_directory_with_no_dot_git(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    directory = tmp_path / "plain"
    directory.mkdir()

    code = event.append_at(event.RunPlace(str(directory), {"issue": "42"}, True), "done", ["pr=https://x/pull/1"],
                           ts=1700000000)

    per_run = directory / ".tdd" / "events.jsonl"
    assert (code, per_run.read_bytes().count(b"\n")) == (0, 1)


def test_journal_defaults_to_dot_veri_and_skips_a_clone_without_origin_url_or_an_event_without_issue(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("VERI_HOME", raising=False)

    def clone_with(name, config):
        clone = tmp_path / name
        (clone / ".git").mkdir(parents=True)
        (clone / ".git" / "config").write_text(config)
        return clone

    origin = ('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n'
              '[remote "fork"]\n\turl = https://github.com/other/forked.git\n')
    with_origin = clone_with("a", origin)
    without_url = clone_with("b", "[core]\n\tbare = false\n")

    codes = (
        event.append_at(event.RunPlace(str(with_origin), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000),
        event.append_at(event.RunPlace(str(with_origin), {}), "done", ["pr=https://x/pull/1"], ts=1700000001),
        event.append_at(event.RunPlace(str(without_url), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000002),
    )

    written = sorted(str(p.relative_to(home)) for p in (home / ".veri").rglob("*")
                     if p.is_file() and p.name != "identity.json")
    assert (codes, written) == ((0, 0, 0), [".veri/runs/acme-widgets/42.jsonl", ".veri/runs/acme-widgets/42.metrics.json"])


def test_clone_without_readable_git_config_writes_no_journal_and_a_url_word_without_equals_is_skipped(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    no_config = tmp_path / "noconfig"
    (no_config / ".git").mkdir(parents=True)
    keyless = tmp_path / "keyless"
    (keyless / ".git").mkdir(parents=True)
    (keyless / ".git" / "config").write_text(
        '[remote "origin"]\n\turlish\n\turl = https://github.com/acme/widgets.git\n')

    codes = (
        event.append_at(event.RunPlace(str(no_config), {"issue": "7"}), "done", ["pr=https://x/pull/1"], ts=1700000000),
        event.append_at(event.RunPlace(str(keyless), {"issue": "8"}), "done", ["pr=https://x/pull/1"], ts=1700000001),
    )

    written = sorted(str(p.relative_to(tmp_path)) for p in (tmp_path / "runs").rglob("*")
                     if p.is_file() and p.name != "identity.json")
    assert (codes, written) == ((0, 0), ["runs/acme-widgets/8.jsonl", "runs/acme-widgets/8.metrics.json"])


def test_journal_path_is_named_from_origins_url_when_another_remotes_url_comes_first(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "upstream"]\n\turl = https://github.com/other/forked.git\n'
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    written = sorted(str(p.relative_to(tmp_path)) for p in (tmp_path / "runs").rglob("*")
                     if p.is_file() and p.name != "identity.json")
    assert (code, written) == (0, ["runs/acme-widgets/42.jsonl", "runs/acme-widgets/42.metrics.json"])


def test_event_with_an_empty_issue_creates_nothing_under_veri_home_and_prints_nothing_on_stderr(tmp_path, capfd):
    import importlib
    event = importlib.import_module("veri.event")
    home = tmp_path / "home"
    home.mkdir()
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    with_home = os.environ.get("VERI_HOME")
    os.environ["VERI_HOME"] = str(home)
    try:
        code = event.append_at(event.RunPlace(str(clone), {"issue": ""}), "done", ["pr=https://x/pull/1"], ts=1700000000)
    finally:
        os.environ["VERI_HOME"] = with_home

    err = capfd.readouterr().err
    assert (code, list(home.iterdir()), err) == (0, [], "")


def test_event_in_a_clone_with_no_origin_remote_creates_nothing_under_veri_home_and_prints_nothing_on_stderr(
        tmp_path, capfd):
    import importlib
    event = importlib.import_module("veri.event")
    home = tmp_path / "home"
    home.mkdir()
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")

    with_home = os.environ.get("VERI_HOME")
    os.environ["VERI_HOME"] = str(home)
    try:
        code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)
    finally:
        os.environ["VERI_HOME"] = with_home

    err = capfd.readouterr().err
    assert (code, list(home.iterdir()), err) == (0, [], "")


def test_linked_worktree_names_the_journal_from_the_common_dirs_config(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    common = tmp_path / "main" / ".git"
    admin = common / "worktrees" / "wt"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    (common / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / ".git").write_text("gitdir: " + str(admin) + "\n")

    code = event.append_at(event.RunPlace(str(linked), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    per_run = (linked / ".tdd" / "events.jsonl").read_bytes()
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    assert (code, journal.read_bytes() if journal.exists() else None) == (0, per_run)


def test_origin_slug_names_owner_and_repo_for_a_linked_worktree_of_a_bare_repository(tmp_path):
    import importlib
    journal_files = importlib.import_module("veri.journal_files")
    bare = tmp_path / "widgets.git"
    admin = bare / "worktrees" / "wt"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    (bare / "config").write_text(
        '[core]\n\tbare = true\n[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / ".git").write_text("gitdir: " + str(admin) + "\n")

    assert journal_files.origin_slug(str(linked)) == ("acme", "widgets")


def test_scp_form_origin_names_the_same_journal_path_as_its_https_form(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    written = sorted(str(p.relative_to(tmp_path)) for p in (tmp_path / "runs").rglob("*")
                     if p.is_file() and p.name != "identity.json")
    assert (code, written) == (0, ["runs/acme-widgets/42.jsonl", "runs/acme-widgets/42.metrics.json"])


def test_with_veri_home_unset_the_journal_is_written_under_dot_veri_in_home(tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    monkeypatch.delenv("VERI_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    per_run = (clone / ".tdd" / "events.jsonl").read_bytes()
    journal = tmp_path / ".veri" / "runs" / "acme-widgets" / "42.jsonl"
    assert (code, journal.read_bytes() if journal.exists() else None) == (0, per_run)


def test_failed_journal_write_prints_one_stderr_line_naming_the_path_and_still_writes_events_jsonl(tmp_path, capfd):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    journal.mkdir(parents=True)

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    err = capfd.readouterr().err
    per_run = (clone / ".tdd" / "events.jsonl").read_bytes()
    assert (code, per_run.count(b"\n"), len(err.splitlines()), str(journal) in err) == (0, 1, 1, True)


def test_one_journal_write_starts_no_process_and_is_one_os_write_on_an_o_append_descriptor(tmp_path, monkeypatch):
    import importlib
    import subprocess
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    started, opened, written = [], {}, []
    real_open, real_write = os.open, os.write

    def spy_open(path, flags, *rest, **kw):
        fd = real_open(path, flags, *rest, **kw)
        opened[fd] = (os.fspath(path), flags)
        return fd

    def spy_write(fd, data):
        written.append((fd, bytes(data), opened[fd]))
        return real_write(fd, data)

    def spy_process(*args, **kw):
        started.append(args)
        raise AssertionError("a process was started")

    monkeypatch.setattr(os, "open", spy_open)
    monkeypatch.setattr(os, "write", spy_write)
    for name in ("run", "Popen", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, spy_process)
    for name in ("fork", "forkpty", "posix_spawn", "posix_spawnp", "system", "execv", "execve"):
        if hasattr(os, name):
            monkeypatch.setattr(os, name, spy_process)

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    to_journal = [(data, target[1]) for _, data, target in written if target[0] == str(journal)]
    flags = [flag for _, flag in to_journal]
    expected = (clone / ".tdd" / "events.jsonl").read_bytes()
    assert (code, started, [data for data, _ in to_journal], [bool(f & os.O_APPEND) for f in flags]) == (
        0, [], [expected], [True])


def test_done_records_pr_and_wall_seconds_capped_by_the_awake_span_of_a_run_of_one_launch(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 2000, "awake": 500, "event": "conductor-start"}\n'
        '{"ts": 2000, "awake": 500, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("pr"), done.get("wall_seconds"), done.get("awake_seconds")) == (
        0, "https://x/pull/1", "40", "40")


def test_4332_a_metrics_cut_records_the_pr_wall_awake_and_lane_as_done_does(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 2000, "awake": 500, "event": "conductor-start"}\n'
        '{"ts": 2000, "awake": 500, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "metrics-cut", ["pr=https://x/pull/1"], ts=2100)

    cut = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, cut.get("event"), cut.get("pr"), cut.get("wall_seconds"), cut.get("awake_seconds"),
            cut.get("lane")) == (0, "metrics-cut", "https://x/pull/1", "40", "40", "ready-for-agent")


@pytest.mark.parametrize("name", ["done", "metrics-cut"])
def test_6232_a_mark_after_a_relaunch_with_no_ending_before_it_sums_both_launches(tmp_path, monkeypatch, name):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 1600, "event": "step"}\n'
        '{"ts": 5000, "awake": 5000, "event": "conductor-start"}\n'
        '{"ts": 5010, "awake": 5010, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), name, ["pr=https://x/pull/1"], ts=5100)

    mark = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, mark.get("event"), mark.get("wall_seconds"), mark.get("awake_seconds")) == (0, name, "700", "700")


def test_done_without_a_resume_skips_unparseable_lines_and_leaves_out_awake_seconds_when_a_mark_lacks_an_awake_reading(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        'not json\n'
        '[1, 2]\n'
        '{"ts": 1000, "awake": 100, "event": "conductor-start"}\n'
        '{"ts": 1500, "event": "step"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), "awake_seconds" in done) == (0, "1100", False)


def test_done_figures_for_a_ts_less_mark_an_opening_without_ts_or_awake_an_unreadable_ending_and_a_missing_or_empty_log(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    reading = {}
    monkeypatch.setattr(event, "awake_reading", lambda: reading["value"])

    def done(name, log, now):
        clone = tmp_path / name
        (clone / ".git").mkdir(parents=True)
        (clone / ".tdd").mkdir()
        if log is not None:
            (clone / ".tdd" / "events.jsonl").write_text(log)
        reading["value"] = now
        assert event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100) == 0
        last = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
        return last.get("wall_seconds"), last.get("awake_seconds")

    first = '{"ts": 1000, "awake": 100, "event": "conductor-start"}\n'
    assert {
        "ts_less_mark": done("a", first + '{"event": "note"}\n', b"540"),
        "opening_without_ts": done("b", '{"awake": 100, "event": "conductor-start"}\n', b"540"),
        "opening_without_ts_or_awake": done("c", '{"event": "resume"}\n' + first, b"540"),
        "ending_unreadable": done("d", first, b"-5"),
        "missing_log": done("e", None, b"540"),
        "empty_log": done("f", "", b"540"),
    } == {
        "ts_less_mark": ("440", "440"),
        "opening_without_ts": ("440", "440"),
        "opening_without_ts_or_awake": (None, None),
        "ending_unreadable": ("1100", None),
        "missing_log": ("0", "0"),
        "empty_log": ("0", "0"),
    }


def test_done_still_records_wall_and_awake_seconds_when_the_log_holds_a_line_of_non_utf8_bytes(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_bytes(
        b'\xff\xfe not utf-8\n'
        b'{"ts": 1000, "awake": 100, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_bytes().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "440", "440")


def test_done_records_lane_equal_to_the_veri_label_metrics_prints_on_its_lane_line(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setenv("VERI_LABEL", "needs-agent")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("lane")) == (0, "needs-agent")


def test_done_records_lane_ready_for_agent_when_veri_label_is_set_to_an_empty_string(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setenv("VERI_LABEL", "")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("lane")) == (0, "ready-for-agent")


PY_DELETES_OR_COPIES = re.compile(
    r"os\.(remove|unlink|rmdir|removedirs)\b|\.unlink\(|shutil\.(rmtree|copy\w*|move)\b|\.rmdir\(")
SH_DELETES_OR_COPIES = re.compile(r"^\s*(rm|mv|cp)\s")

# metrics.publish writes the metrics file under $VERI_HOME/runs/ at the path event.py hands it (#4204), so it is
# audited although it never names VERI_HOME. The one removal, in journal_files.write_whole, is of the temporary file it
# created itself a few lines earlier with mkstemp: nothing another process wrote can be the target.
WRITES_WHERE_EVENT_PY_POINTS = "skills/tdd/scripts/veri/metrics.py"
OWN_TEMPORARY_REMOVED = {"skills/tdd/scripts/veri/journal_files.py": ["os.remove(temporary)"]}


@pytest.mark.tree_audit("every non-test .py and .sh file under skills/ that names $VERI_HOME")
def test_nothing_in_skills_outside_the_tests_deletes_from_veri_home_or_copies_a_transcript_there():
    offenders = []
    for path in sorted((ROOT / "skills").rglob("*")):
        if path.suffix not in (".py", ".sh") or "tests" in path.relative_to(ROOT).parts:
            continue
        text = path.read_text(errors="replace")
        name = str(path.relative_to(ROOT))
        if "VERI_HOME" not in text and "/.veri/" not in text and name != WRITES_WHERE_EVENT_PY_POINTS:
            continue
        hits = [(n, line.strip()) for n, line in enumerate(text.splitlines(), 1)
                if (SH_DELETES_OR_COPIES if path.suffix == ".sh" else PY_DELETES_OR_COPIES).search(line)]
        exempt = OWN_TEMPORARY_REMOVED.get(name)
        if exempt is not None and [line for _, line in hits] == exempt:
            continue
        offenders += [f"{name}:{n}" for n, _ in hits]
    assert offenders == []


@pytest.mark.tree_audit("every non-test .py and .sh file under skills/ that names $VERI_HOME")
def test_only_journal_files_py_outside_the_tests_names_veri_home_so_nothing_else_writes_there():
    namers = sorted(
        str(path.relative_to(ROOT)) for path in (ROOT / "skills").rglob("*")
        if path.suffix in (".py", ".sh") and "tests" not in path.relative_to(ROOT).parts
        and ("VERI_HOME" in path.read_text(errors="replace") or "/.veri/" in path.read_text(errors="replace")))
    assert namers == ["skills/tdd/scripts/veri/journal_files.py"]
    assert (ROOT / WRITES_WHERE_EVENT_PY_POINTS).is_file()


def test_append_once_exits_2_with_a_stderr_message_on_a_short_os_write_3604(tmp_path, monkeypatch, capfd):
    import importlib

    import pytest
    event = importlib.import_module("veri.event")
    monkeypatch.setattr(os, "write", lambda fd, data: len(data) - 1)

    with pytest.raises(SystemExit) as raised:
        event.append_at(event.RunPlace(str(tmp_path), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    assert (raised.value.code, "short write" in capfd.readouterr().err) == (2, True)


def test_event_main_with_an_empty_veri_issue_writes_the_bail_to_veri_state_label_issues_journal(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    monkeypatch.chdir(clone)
    monkeypatch.setenv("VERI_ISSUE", "")
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "28")
    monkeypatch.setattr(importlib.import_module("github"), "gh_label_exists", lambda label: True)
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_add_label", lambda issue, label: None)
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_remove_label", lambda issue, label: None)

    code = event.main([b"bail", b"cause=needs-user", b"classification=process"])

    journal = tmp_path / "runs" / "acme-widgets" / "28.jsonl"
    lines = [json.loads(text) for text in journal.read_text().splitlines()] if journal.exists() else []
    assert (code, [(entry["event"], entry["issue"]) for entry in lines]) == (0, [("bail", "28")])


def test_event_main_with_both_issues_set_writes_to_veri_issues_journal_not_veri_state_label_issues(tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    monkeypatch.chdir(clone)
    monkeypatch.setenv("VERI_ISSUE", "27")
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "28")
    monkeypatch.setattr(importlib.import_module("github"), "gh_label_exists", lambda label: True)
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_add_label", lambda issue, label: None)
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_remove_label", lambda issue, label: None)

    code = event.main([b"bail", b"cause=needs-user", b"classification=process"])

    journals = tmp_path / "runs" / "acme-widgets"
    assert (code, (journals / "27.jsonl").exists(), (journals / "28.jsonl").exists()) == (0, True, False)


def test_event_leaves_identity_json_naming_the_repo_and_the_main_tree_with_no_temporary_file_beside_it(tmp_path):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    directory = tmp_path / "runs" / "acme-widgets"
    identity = directory / "identity.json"
    held = json.loads(identity.read_text()) if identity.exists() else None
    beside = sorted(p.name for p in directory.iterdir() if p.name not in ("42.jsonl", "42.metrics.json"))
    assert (code, held, beside) == (0, {"repo": "acme/widgets", "clones": [str(clone)]}, ["identity.json"])


def test_event_from_a_linked_worktree_records_the_clones_main_tree_in_identity_json_never_the_worktrees_own_path(
        tmp_path):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    main = tmp_path / "main"
    common = main / ".git"
    admin = common / "worktrees" / "5162"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    (common / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    linked = main / ".tdd" / "wt" / "5162"
    linked.mkdir(parents=True)
    (linked / ".git").write_text("gitdir: " + str(admin) + "\n")

    code = event.append_at(event.RunPlace(str(linked), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    identity = tmp_path / "runs" / "acme-widgets" / "identity.json"
    held = json.loads(identity.read_text()) if identity.exists() else None
    assert (code, held) == (0, {"repo": "acme/widgets", "clones": [str(main)]})


def test_events_from_two_clones_of_one_repo_leave_both_main_trees_in_identity_json_each_once_in_first_written_order(
        tmp_path):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clones = []
    for name in ("first", "second"):
        clone = tmp_path / name
        (clone / ".git").mkdir(parents=True)
        (clone / ".git" / "config").write_text(
            '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
        clones.append(clone)

    codes = [event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)
             for clone in (clones[0], clones[1], clones[0])]

    identity = tmp_path / "runs" / "acme-widgets" / "identity.json"
    held = json.loads(identity.read_text()) if identity.exists() else None
    assert (codes, held) == ([0, 0, 0], {"repo": "acme/widgets", "clones": [str(clones[0]), str(clones[1])]})


def test_event_leaves_a_colliding_identity_json_unchanged_writes_the_journal_and_names_the_collision_on_one_stderr_line(
        tmp_path, capfd):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    directory = tmp_path / "runs" / "acme-widgets"
    directory.mkdir(parents=True)
    identity = directory / "identity.json"
    foreign = b'{"repo":  "acme-widgets/x", "clones": ["/elsewhere"]}\n'
    identity.write_bytes(foreign)

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    err = capfd.readouterr().err
    journal = directory / "42.jsonl"
    assert (code, identity.read_bytes(), journal.exists() and journal.read_bytes().count(b"\n"),
            err.splitlines()) == (
        0, foreign, 1,
        ["event: %s names repo acme-widgets/x, not acme/widgets" % identity])


def test_event_with_an_unparseable_identity_json_still_writes_the_journal_and_returns_exit_code_0(tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    directory = tmp_path / "runs" / "acme-widgets"
    directory.mkdir(parents=True)
    (directory / "identity.json").write_text("{not json")

    try:
        code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)
    except ValueError:
        code = "raised"

    journal = directory / "42.jsonl"
    assert (code, journal.exists() and journal.read_bytes().count(b"\n")) == (0, 1)


def test_event_with_a_parseable_identity_json_of_the_wrong_shape_still_writes_the_journal_and_returns_exit_code_0(
        tmp_path):
    import importlib
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    directory = tmp_path / "runs" / "acme-widgets"
    directory.mkdir(parents=True)
    shapes = ["{}", "[]", '{"clones": []}', '{"repo": "acme/widgets"}',
              '{"repo": "acme/widgets", "clones": 5}']

    codes = []
    for shape in shapes:
        (directory / "identity.json").write_text(shape)
        try:
            codes.append(event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000))
        except Exception as error:
            codes.append(type(error).__name__)

    journal = directory / "42.jsonl"
    assert (codes, journal.exists() and journal.read_bytes().count(b"\n")) == ([0] * len(shapes), len(shapes))


def test_event_whose_identity_json_write_fails_still_writes_the_journal_and_metrics_and_never_says_cannot_write_journal(
        tmp_path, monkeypatch, capfd):
    import importlib

    import journal_files
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    directory = tmp_path / "runs" / "acme-widgets"

    def refuse(target, text):
        if os.path.basename(target) == "identity.json":
            raise PermissionError(13, "Permission denied", target)
        return real(target, text)

    real = journal_files.write_whole
    monkeypatch.setattr(journal_files, "write_whole", refuse)

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=1700000000)

    journal = directory / "42.jsonl"
    stderr = capfd.readouterr().err
    assert (code, journal.exists() and journal.read_bytes().count(b"\n"), (directory / "42.metrics.json").exists(),
            "cannot write journal" in stderr) == (0, 1, True, False)


def test_5502_a_stage_end_in_a_run_worktree_with_no_replacement_recorded_replaces_origins_run_record(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    monkeypatch.setattr(event.time, "time", lambda: 1700000000.25)
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"])

    recorded = clone / ".tdd" / "issue-42-run-record-replaced"
    assert (code, pushed, recorded.exists() and recorded.read_text().strip()) == (
        0, [(str(clone), "42")], "1700000000")


def test_5502_a_stage_end_in_a_linked_run_worktree_whose_git_is_a_file_replaces_origins_run_record(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "42"
    gitdir.mkdir(parents=True)
    (main / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (main / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (gitdir / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (gitdir / "commondir").write_text("../..\n")
    worktree = main / ".tdd" / "wt" / "42"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: %s\n" % gitdir)
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(worktree), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"], ts=1700000000)

    assert (code, pushed) == (0, [(str(worktree), "42")])


def test_5502_a_stage_end_59_seconds_after_the_recorded_replacement_with_the_knob_unset_makes_no_push(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.delenv("VERI_RUN_RECORDS_INTERVAL", raising=False)
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"], ts=1700000059)

    assert (code, pushed) == (0, [])


def test_5502_a_step_start_in_a_run_worktree_with_no_replacement_recorded_makes_no_push(tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "step-start", [], ts=1700000000)

    assert (code, pushed) == (0, [])


def test_5502_a_stage_end_in_a_worktree_on_another_issues_branch_or_main_with_no_replacement_makes_no_push(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))
    codes = []
    for branch in ("tdd/7-another-slug", "main", "tdd/420-another-slug"):
        clone = tmp_path / branch.replace("/", "-")
        (clone / ".git").mkdir(parents=True)
        (clone / ".git" / "HEAD").write_text("ref: refs/heads/%s\n" % branch)
        (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
        codes.append(event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                                     ["stage=push", "status=0", "secs=3"], ts=1700000000))

    assert (codes, pushed) == ([0, 0, 0], [])


def test_5502_a_stage_end_in_a_run_worktree_with_no_origin_remote_makes_no_push_and_prints_nothing_on_stderr(
        tmp_path, monkeypatch, capfd):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))
    capfd.readouterr()

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"], ts=1700000000)

    assert (code, pushed, capfd.readouterr().err) == (0, [], "")


def test_5502_a_stage_end_30_seconds_after_the_recorded_replacement_with_the_knob_30_replaces_origins_run_record(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "30")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"], ts=1700000030)

    assert (code, pushed) == (0, [(str(clone), "42")])


def test_5502_a_bail_0_seconds_after_the_recorded_replacement_still_replaces_origins_run_record(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "bail",
                           ["cause=needs-user", "classification=process"], ts=1700000000)

    assert (code, pushed) == (0, [(str(clone), "42")])


def test_5502_a_done_0_seconds_after_the_recorded_replacement_still_replaces_origins_run_record(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done",
                           ["pr=https://x/pull/1"], ts=1700000000)

    assert (code, pushed) == (0, [(str(clone), "42")])


def test_5502_with_the_knob_0_neither_a_done_a_bail_nor_a_stage_end_with_no_replacement_recorded_makes_a_push(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "0")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))
    codes = []
    for name, fields in (("done", ["pr=https://x/pull/1"]), ("bail", ["cause=needs-user", "classification=process"]),
                         ("stage-end", ["stage=push", "status=0", "secs=3"])):
        clone = tmp_path / name
        (clone / ".git").mkdir(parents=True)
        (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
        (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
        codes.append(event.append_at(event.RunPlace(str(clone), {"issue": "42"}), name, fields, ts=1700000000))

    assert (codes, pushed) == ([0, 0, 0], [])


def test_5502_a_done_while_the_outage_file_names_git_operations_makes_no_push(tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "github-outage").write_text("Git down\tGit Operations\t2026-11-16 05:30\t30\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done",
                           ["pr=https://x/pull/1"], ts=1700000000)

    assert (code, pushed) == (0, [])


def test_5502_a_done_in_a_linked_run_worktree_while_the_main_trees_outage_file_names_git_operations_makes_no_push(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    main = tmp_path / "main"
    gitdir = main / ".git" / "worktrees" / "42"
    gitdir.mkdir(parents=True)
    (main / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (main / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (gitdir / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (gitdir / "commondir").write_text("../..\n")
    (main / ".tdd").mkdir()
    (main / ".tdd" / "github-outage").write_text("Git down\tGit Operations\t2026-11-16 05:30\t30\n")
    worktree = main / ".tdd" / "wt" / "42"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: %s\n" % gitdir)
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(worktree), {"issue": "42"}), "done",
                           ["pr=https://x/pull/1"], ts=1700000000)

    assert (code, pushed) == (0, [])


def test_5502_a_done_while_the_outage_file_names_only_pull_requests_replaces_origins_run_record(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "github-outage").write_text("PRs down\tPull Requests\t2026-11-16 05:30\t30\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done",
                           ["pr=https://x/pull/1"], ts=1700000000)

    assert (code, pushed) == (0, [(str(clone), "42")])


def test_5502_a_failed_run_record_push_prints_one_stderr_line_and_leaves_the_exit_code_and_lines_unchanged(
        tmp_path, monkeypatch, capsys):
    import importlib
    event = importlib.import_module("veri.event")
    git = importlib.import_module("veri.git")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    def failing_push(run, issue):
        raise git.GitFailed(["push", "origin"], 124, "timed out")

    monkeypatch.setattr(run_records, "push", failing_push)

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done",
                           ["pr=https://x/pull/1"], ts=1700000000)

    err_lines = capsys.readouterr().err.splitlines()
    per_run = (clone / ".tdd" / "events.jsonl").read_bytes()
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    assert (code, len(err_lines), "refs/veri/runs/42" in "".join(err_lines)) == (0, 1, True)
    assert (per_run.count(b"\n"), journal.read_bytes()) == (1, per_run)


def test_5502_a_run_record_push_that_returns_leaves_stderr_empty_and_the_exit_code_0_for_a_done(
        tmp_path, monkeypatch, capsys):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done",
                           ["pr=https://x/pull/1"], ts=1700000000)

    assert (code, pushed, capsys.readouterr().err) == (0, [(str(clone), "42")], "")


def test_5502_a_run_records_interval_that_is_not_a_whole_number_of_at_least_0_is_named_in_one_stderr_line_for_a_stage_end(
        tmp_path, monkeypatch, capsys):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setattr(run_records, "push", lambda run, issue: None)
    seen = []
    for position, bad in enumerate(["abc", "-1", "1.5"]):
        monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", bad)
        clone = tmp_path / ("clone%d" % position)
        (clone / ".git").mkdir(parents=True)
        (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
        (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
        capsys.readouterr()

        code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                               ["stage=push", "status=0", "secs=3"], ts=1700000000)

        err_lines = capsys.readouterr().err.splitlines()
        seen.append((bad, code, len(err_lines), "VERI_RUN_RECORDS_INTERVAL" in "".join(err_lines)))

    assert seen == [("abc", 0, 1, True), ("-1", 0, 1, True), ("1.5", 0, 1, True)]


def test_5502_a_run_records_interval_of_30_puts_no_line_naming_it_on_stderr_for_a_stage_end(
        tmp_path, monkeypatch, capsys):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setattr(run_records, "push", lambda run, issue: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "30")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"], ts=1700000000)

    assert (code, "VERI_RUN_RECORDS_INTERVAL" in capsys.readouterr().err) == (0, False)


def test_5502_with_the_knob_abc_a_stage_end_60_seconds_after_the_recorded_replacement_replaces_origins_run_record(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "abc")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"], ts=1700000060)

    assert (code, pushed) == (0, [(str(clone), "42")])


def test_5502_with_the_knob_abc_a_stage_end_59_seconds_after_the_recorded_replacement_makes_no_push(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "abc")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "stage-end",
                           ["stage=push", "status=0", "secs=3"], ts=1700000059)

    assert (code, pushed) == (0, [])


def test_5985_run_alive_interval_reads_300_when_unset_and_the_given_number_when_set(monkeypatch):
    import importlib
    tunables = importlib.import_module("veri.tunables")
    monkeypatch.delenv("VERI_RUN_ALIVE_INTERVAL", raising=False)
    unset = tunables.get("VERI_RUN_ALIVE_INTERVAL")
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "0")
    zero = tunables.get("VERI_RUN_ALIVE_INTERVAL")
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "45")
    given = tunables.get("VERI_RUN_ALIVE_INTERVAL")

    assert (unset, zero, given) == ("300", "0", "45")


def test_5985_run_alive_interval_that_is_no_whole_number_reads_as_300_with_one_stderr_line(monkeypatch, capsys):
    import importlib
    tunables = importlib.import_module("veri.tunables")
    seen = []
    for bad in ("-5", "abc"):
        monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", bad)
        value = tunables.run_alive_interval()
        err = capsys.readouterr().err
        seen.append((value, len(err.splitlines()), "VERI_RUN_ALIVE_INTERVAL" in err))

    assert seen == [(300, 1, True), (300, 1, True)]


def test_5985_a_run_alive_written_after_the_records_interval_replaces_origins_run_record(tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "30")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "run-alive",
                           ["name=developer"], ts=1700000030)

    assert (code, pushed) == (0, [(str(clone), "42")])


def test_5985_a_run_alive_written_within_the_records_interval_does_not_replace_the_run_record_again(tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "30")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "run-alive",
                           ["name=developer"], ts=1700000029)

    assert (code, pushed) == (0, [])


def test_5985_a_failed_run_alive_replacement_prints_one_stderr_line_naming_it_and_exits_0(tmp_path, monkeypatch, capsys):
    import importlib
    event = importlib.import_module("veri.event")
    git = importlib.import_module("veri.git")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setattr(importlib.import_module("metrics"), "publish", lambda *args, **kwargs: None)
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "30")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-42-run-record-replaced").write_text("1700000000\n")

    def failing_push(run, issue):
        raise git.GitFailed(["push", "origin"], 124, "timed out")

    monkeypatch.setattr(run_records, "push", failing_push)

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "run-alive",
                           ["name=developer"], ts=1700000030)

    err_lines = capsys.readouterr().err.splitlines()
    assert (code, len(err_lines), "refs/veri/runs/42" in "".join(err_lines)) == (0, 1, True)


@pytest.mark.parametrize("ending", ["done", "bail", "stop", "preflight-refused"])
def test_6232_a_done_mark_after_a_relaunch_hours_after_an_ending_leaves_out_the_whole_stop(tmp_path, monkeypatch, ending):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        f'{{"ts": 1600, "awake": 1600, "event": "{ending}"}}\n'
        '{"ts": 2000, "awake": 2000, "event": "comment"}\n'
        '{"ts": 3000, "awake": 3000, "event": "resume"}\n'
        '{"ts": 4000, "awake": 4000, "event": "stop"}\n'
        '{"ts": 20000, "awake": 20000, "event": "conductor-start"}\n'
        '{"ts": 20010, "awake": 20010, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"20100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=20100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6232_a_resume_after_an_ending_with_no_later_conductor_start_starts_the_next_launch(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 1600, "event": "bail"}\n'
        '{"ts": 3000, "awake": 3000, "event": "comment"}\n'
        '{"ts": 5000, "awake": 5000, "event": "resume"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6232_a_launch_holding_a_line_with_no_awake_reading_counts_wall_while_each_other_launch_counts_the_smaller_span(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1200, "event": "step"}\n'
        '{"ts": 1600, "awake": 1100, "event": "step"}\n'
        '{"ts": 5000, "awake": 50, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"90")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), "awake_seconds" in done) == (0, "640", False)


def test_6232_a_launch_whose_last_line_has_no_reading_ends_at_its_last_line_that_carries_one(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 1600, "event": "step"}\n'
        '{"event": "step-added", "actor": "add-ledger-step", "step": "x"}\n'
        '{"ts": 5000, "awake": 5000, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6232_a_done_mark_after_a_relaunch_where_the_awake_clock_reads_lower_sums_each_launch_span(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 88030, "event": "conductor-start"}\n'
        '{"ts": 1600, "awake": 88630, "event": "step"}\n'
        '{"ts": 5000, "awake": 53, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"153")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


@pytest.mark.parametrize("awakes", [(50000, 50900, 260, 264, 364), (50000, 50900, 51200, 51204, 51304)],
                         ids=["awake-clock-restarts", "awake-clock-never-restarts"])
def test_6429_a_skill_repin_directly_before_a_conductor_start_counts_with_the_launch_that_follows(
        tmp_path, monkeypatch, awakes):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        f'{{"ts": 1000, "awake": {awakes[0]}, "event": "conductor-start"}}\n'
        f'{{"ts": 1900, "awake": {awakes[1]}, "event": "test-run"}}\n'
        f'{{"ts": 2200, "awake": {awakes[2]}, "event": "skill-repin"}}\n'
        f'{{"ts": 2204, "awake": {awakes[3]}, "event": "conductor-start"}}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: str(awakes[4]).encode())

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2304)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "1004", "1004")


def test_6429_a_skill_repin_not_followed_by_a_conductor_start_stays_in_its_launch(tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 1000, "event": "conductor-start"}\n'
        '{"ts": 1200, "awake": 1200, "event": "step"}\n'
        '{"ts": 1500, "awake": 1500, "event": "skill-repin"}\n'
        '{"ts": 1600, "awake": 1600, "event": "step"}\n'
        '{"ts": 5000, "awake": 5000, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"5100")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=5100)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), done.get("awake_seconds")) == (0, "700", "700")


def test_6429_a_launch_whose_closing_awake_reading_is_lower_than_its_opening_one_counts_wall_and_no_awake_span(
        tmp_path, monkeypatch):
    import importlib
    import json
    event = importlib.import_module("veri.event")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1000, "awake": 50000, "event": "conductor-start"}\n'
        '{"ts": 1900, "awake": 50900, "event": "test-run"}\n'
        '{"ts": 2200, "awake": 260, "event": "comment"}\n'
        '{"ts": 2504, "awake": 564, "event": "conductor-start"}\n')
    monkeypatch.setattr(event, "awake_reading", lambda: b"664")

    code = event.append_at(event.RunPlace(str(clone), {"issue": "42"}), "done", ["pr=https://x/pull/1"], ts=2604)

    done = json.loads((clone / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    assert (code, done.get("wall_seconds"), "awake_seconds" in done) == (0, "1300", False)


def test_6604_a_conductor_turn_replaces_origins_run_record_once_per_interval_and_writes_no_metrics_file(
        tmp_path, monkeypatch):
    import importlib
    event = importlib.import_module("veri.event")
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(event, "awake_reading", lambda: b"540")
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "30")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "HEAD").write_text("ref: refs/heads/tdd/42-the-slug\n")
    (clone / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (clone / ".tdd").mkdir()
    pushed = []
    monkeypatch.setattr(run_records, "push", lambda run, issue: pushed.append((str(run), str(issue))))
    place = event.RunPlace(str(clone), {"issue": "42", "actor": "conductor"})
    fields = ["session=s1", "num_turns=1", "total_cost_usd=0.25"]

    codes = [event.append_at(place, "conductor-turn", fields, ts=ts) for ts in (1700000000, 1700000029)]

    directory = tmp_path / "runs" / "acme-widgets"
    journal = directory / "42.jsonl"
    assert (codes, journal.exists() and journal.read_bytes().count(b"\n"), pushed,
            (directory / "42.metrics.json").exists()) == ([0, 0], 2, [(str(clone), "42")], False)
