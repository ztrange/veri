"""Small cases for veri.status --report: only a refresh of this scripts directory's report-cache.sh counts as running."""
import datetime
import importlib
import json
import os


def _report_with_refresh_alive(tmp_path, monkeypatch, run_cli, fake_processes, command):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake = fake_processes.answers({"pgrep": (0, "4242\n", ""),
                                   "ps": (0, "  PID COMMAND\n 4242 /bin/sh %s refresh\n" % command, "")},
                                  default=(0, "", ""))
    monkeypatch.setenv("VERI_SNAPSHOT_MAX_AGE", "60")
    stale = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=600)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "report-cache.json").write_text(json.dumps(
        {"cache_format": 2, "fetched_at": stale.strftime("%Y-%m-%dT%H:%M:%SZ"), "issues": []}))

    code, _out, err = run_cli(status, ["--report"])

    started = [list(p.args) for p in fake.popens]
    return code, started, err, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(status.__file__))), "report-cache.sh")


def test_3711_refresh_running_is_true_while_a_refresh_of_this_scripts_directory_is_alive(tmp_path, monkeypatch, run_cli, fake_processes):
    own = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))), "report-cache.sh")

    code, started, err, _ = _report_with_refresh_alive(tmp_path, monkeypatch, run_cli, fake_processes, own)

    assert (code, started) == (0, []), (started, err)


def test_3711_refresh_running_is_false_while_only_another_scripts_directory_refreshes(tmp_path, monkeypatch, run_cli, fake_processes):
    code, started, err, own = _report_with_refresh_alive(
        tmp_path, monkeypatch, run_cli, fake_processes, "/elsewhere/scripts/report-cache.sh")

    shapes = [(a[0], a[1:]) for a in started if a]
    assert (code, shapes) == (0, [(own, ["refresh"])]), (started, err)
