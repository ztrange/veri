"""Cases for the atomic write of veri/report_cache.py's cache."""
import importlib

from report_cache_support import _graphql_driver  # noqa: F401


def test_refresh_whose_os_replace_raises_leaves_the_previous_cache_byte_identical_and_parseable_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json
    import os

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    cache.write_text(json.dumps({"fetched_at": "2026-10-20T00:00:00Z", "cache_format": 2, "issues": [
        {"number": 7, "title": "old", "state": "OPEN", "labels": [], "closedAt": None,
         "updatedAt": "2026-10-19T10:00:00Z", "blockedBy": [], "wallSeconds": None, "lane": None}]}))
    before = cache.read_bytes()
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        args = [str(arg) for arg in args]
        return (0, json.dumps(issues), "")

    def failing_replace(src, dst):
        raise OSError("interrupted before replace")

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setattr(os, "replace", failing_replace)

    try:
        run_cli(report_cache, ["refresh"], cwd=tmp_path)
    except OSError:
        pass

    after = cache.read_bytes()
    assert (after == before, json.loads(after)["issues"][0]["title"]) == (True, "old")


def test_refresh_that_succeeds_leaves_no_temp_file_in_tdd_beside_the_cache_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "report-cache.json").write_text(json.dumps({"fetched_at": "2026-10-20T00:00:00Z", "cache_format": 2, "issues": []}))
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (0, ["report-cache.json"])


def test_refresh_with_a_stray_temp_file_left_in_tdd_exits_0_and_writes_a_complete_cache_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "report-cache.json.tmp").write_text('{"fetched_at": "2026-10-2')
    issues = [{"number": 8, "title": "new", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, json.dumps(issues), "")

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    written = json.loads((tmp_path / ".tdd" / "report-cache.json").read_text())
    assert (code, [i["number"] for i in written["issues"]]) == (0, [8])


def test_two_refreshes_interleaved_mid_write_leave_a_cache_that_parses_whole_from_one_writer_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json
    import os

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    cache = tmp_path / ".tdd" / "report-cache.json"
    answers = {
        "A": [{"number": 7, "title": "from writer A", "state": "OPEN", "labels": [], "closedAt": None,
               "updatedAt": "2026-10-21T10:00:00Z"}],
        "B": [{"number": n, "title": "from writer B, a longer answer", "state": "OPEN", "labels": [],
               "closedAt": None, "updatedAt": "2026-10-21T11:00:00Z"} for n in (8, 9)],
    }
    writer = ["A"]
    b_code = []
    b_replaces = []
    real_dump, real_replace = json.dump, os.replace

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, json.dumps(answers[writer[-1]]), "")

    def interleaving_dump(obj, out, **kwargs):
        if writer[-1] == "B":
            return real_dump(obj, out, **kwargs)
        text = json.dumps(obj, **kwargs)
        out.write(text[: len(text) // 2])
        out.flush()
        writer.append("B")
        try:
            b_code.append(report_cache.main(["refresh"]))
        finally:
            writer.pop()
        out.write(text[len(text) // 2:])

    def deferring_replace(src, dst):
        if writer[-1] == "B":
            b_replaces.append((src, dst))
            return None
        return real_replace(src, dst)

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setattr(json, "dump", interleaving_dump)
    monkeypatch.setattr(os, "replace", deferring_replace)

    a_code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)
    b_lost = None
    for src, dst in b_replaces:
        try:
            real_replace(src, dst)
        except OSError as failure:
            b_lost = failure

    titles = {i["title"] for i in json.loads(cache.read_text())["issues"]}
    assert (a_code, b_code, b_lost, titles in ({"from writer A"}, {"from writer B, a longer answer"})) == (0, [0], None, True)


def test_refresh_whose_os_replace_raises_removes_its_own_temp_file_2160(fake_processes, run_cli, monkeypatch, tmp_path):
    import json
    import os

    report_cache = importlib.import_module("veri.report_cache")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "report-cache.json").write_text(json.dumps({"fetched_at": "2026-10-20T00:00:00Z", "cache_format": 2, "issues": []}))

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if str(args[0]) == "git":
            return (0, "", "")
        return (0, "[]", "")

    def failing_replace(src, dst):
        raise OSError("interrupted before replace")

    fake = fake_processes.answers({}, default=fake_run)
    monkeypatch.setattr(os, "replace", failing_replace)

    code, out, err = run_cli(report_cache, ["refresh"], cwd=tmp_path)

    assert (code, "interrupted before replace" in err, sorted(p.name for p in (tmp_path / ".tdd").iterdir())) == (
        2, True, ["report-cache.json"])
