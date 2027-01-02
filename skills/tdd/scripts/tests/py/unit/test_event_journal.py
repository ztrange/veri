"""Cases for the machine-wide run journal under $VERI_HOME."""
import os
import re

import pytest

from conftest import ROOT


def test_hermetic_environment_points_veri_home_at_the_cases_tmp_path(tmp_path):
    assert os.environ.get("VERI_HOME") == str(tmp_path)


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
