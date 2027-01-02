"""Cases for which journal events replace origin's run record, and what a failed replacement prints."""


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
