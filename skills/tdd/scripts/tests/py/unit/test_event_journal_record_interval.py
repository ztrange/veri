"""Cases for the run-records and run-alive intervals that space the replacements of origin's run record."""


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
