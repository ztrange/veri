"""Cases for the identity.json an event leaves beside the run journal under $VERI_HOME."""
import os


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
