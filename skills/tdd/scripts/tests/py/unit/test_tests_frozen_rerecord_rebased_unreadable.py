"""In-process rerecord-rebased cases on a ledger, record, sha or case that cannot be read or written (PRD 017.10)."""
import importlib

import pytest
from tests_frozen_rerecord_rebased_support import CURRENT, EARLIER, LEDGER, SUITE, _origin, _upstream_only


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def test_rerecord_rebased_exits_2_naming_an_unreadable_ledger_on_stderr_and_writes_no_record_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, _ = _origin(repo, fed_commits, {SUITE: "def test_config_2552():\n    assert f() == 1\n"})
    run_cli(tests_frozen, ["record", "--step", "step one pins the config", SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()
    ledger = repo / ".tdd/unreadable-ledger.md"
    ledger.mkdir()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), fed.head], cwd=repo)

    assert (code, out, record.read_bytes()) == (2, "", old)
    assert str(ledger) in err


def test_rerecord_rebased_with_no_ledger_file_exits_3_with_no_output_and_rewrites_no_record_2718(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, _ = _origin(repo, fed_commits, {SUITE: "def test_config_2718():\n    assert f() == 1\n"})
    run_cli(tests_frozen, ["record", "--step", "step one pins the config", SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / ".tdd/no-ledger-yet.md"), fed.head], cwd=repo)

    assert (code, out, record.read_bytes()) == (3, "", old)


def test_rerecord_rebased_exits_2_and_rewrites_no_record_when_the_pre_rebase_sha_names_no_commit_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    _upstream_only(repo, run_cli, tests_frozen, fed_commits, lib=False)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), "0" * 40], cwd=repo)

    assert (code, out, record.read_bytes()) == (2, "", old)


def test_rerecord_rebased_exits_2_naming_the_record_when_an_earlier_steps_record_exists_but_cannot_be_read_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, _ = _origin(repo, fed_commits, {SUITE: "def test_config_2552():\n    assert f() == 1\n"})
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    record.unlink()
    record.mkdir()
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), fed.head], cwd=repo)

    assert (code, out, record.name in err) == (2, "", True)


def test_rerecord_rebased_exits_2_naming_the_record_when_writing_a_stale_cases_re_record_raises_2552(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch, capfd):
    repo = tmp_path / "repo"
    _, before = _upstream_only(repo, run_cli, tests_frozen, fed_commits, lib=False)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()

    def refusing_open(name, mode="r", *rest, **kwargs):
        if "w" in mode and str(name).endswith(record.name):
            raise OSError(28, "No space left on device", str(name))
        return open(name, mode, *rest, **kwargs)

    monkeypatch.setattr(tests_frozen.tests_frozen_rerecord, "open", refusing_open, raising=False)
    monkeypatch.chdir(repo)

    code = tests_frozen.rerecord_rebased(str(repo / LEDGER), before)

    assert (code, record.name in capfd.readouterr().err, record.read_bytes() == old) == (2, True, True)


def test_rerecord_rebased_exits_2_naming_the_record_when_writing_a_stale_cases_re_record_raises_file_not_found_so_it_is_not_read_as_a_missing_ledger_2718(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch, capfd):
    repo = tmp_path / "repo"
    _, before = _upstream_only(repo, run_cli, tests_frozen, fed_commits, lib=False)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()

    def refusing_open(name, mode="r", *rest, **kwargs):
        if "w" in mode and str(name).endswith(record.name):
            raise FileNotFoundError(2, "No such file or directory", str(name))
        return open(name, mode, *rest, **kwargs)

    monkeypatch.setattr(tests_frozen.tests_frozen_rerecord, "open", refusing_open, raising=False)
    monkeypatch.chdir(repo)

    code = tests_frozen.rerecord_rebased(str(repo / LEDGER), before)

    assert (code, record.name in capfd.readouterr().err, record.read_bytes() == old) == (2, True, True)


def test_rerecord_rebased_exits_2_naming_the_record_and_the_title_when_an_earlier_steps_recorded_case_is_missing_at_head_2825(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    other = "def test_other_2825():\n    assert f() == 0\n"
    fed, _ = _origin(repo, fed_commits, {SUITE: other})
    (repo / SUITE).write_text(other + "\n\ndef test_config_before_rename_2825():\n    assert f() == 1\n")
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    pre = fed.commit("step one", all=True)
    (repo / SUITE).write_text(other + "\n\ndef test_config_after_rename_2825():\n    assert f() == 1\n")
    fed.commit("rename", all=True)
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))

    code, _, err = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), pre], cwd=repo)

    assert (code, record.name in err, "test_config_before_rename_2825" in err, "KeyError" in err) == (
        2, True, True, False)
