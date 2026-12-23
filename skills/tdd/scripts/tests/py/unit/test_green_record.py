"""In-process cases for veri/green_record.py, timed-test-run.sh's record of green runs."""
import importlib
import json
import os

import pytest


@pytest.fixture
def green_record(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    return importlib.import_module("veri.green_record")


def _held(tmp_path):
    return json.loads((tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")).read_text())


def test_issue_4860_writing_a_record_for_a_tree_removes_every_other_trees_records(tmp_path, green_record):
    green_record.write(str(tmp_path), green_record.RunKey("fast", ["make", "unit"], None), "a" * 40, "old fast\n")
    green_record.write(str(tmp_path), green_record.RunKey("changed", ["make", "test", "TESTS=t"], None), "a" * 40, "old changed\n")

    green_record.write(str(tmp_path), green_record.RunKey("fast", ["make", "unit"], None), "b" * 40, "new fast\n")

    assert _held(tmp_path) == {"tree": "b" * 40, "records": {
        json.dumps(["fast", ["make", "unit"], None]): {"exit": 0, "text": "new fast\n"}}}


def test_issue_4860_writing_a_record_keeps_the_same_trees_records_under_another_tier_or_command(tmp_path, green_record):
    top = str(tmp_path)
    green_record.write(top, green_record.RunKey("fast", ["make", "unit"], "f" * 64), "a" * 40, "fast\n")
    green_record.write(top, green_record.RunKey("fast", ["make", "unit", "-x"], "f" * 64), "a" * 40, "fast x\n")

    green_record.write(top, green_record.RunKey("changed", ["make", "test", "TESTS=t"], "f" * 64), "a" * 40, "changed\n")

    found = [green_record.find(top, green_record.RunKey(tier, command, "f" * 64), "a" * 40) for tier, command in (
        ("fast", ["make", "unit"]), ("fast", ["make", "unit", "-x"]), ("changed", ["make", "test", "TESTS=t"]))]
    assert found == ["fast\n", "fast x\n", "changed\n"]


@pytest.mark.parametrize("content", ["", "not json", "[]", '{"tree": "%s"}' % ("a" * 40),
                                     '{"tree": "%s", "records": {"[\\"fast\\", [\\"t\\"], null]": {"exit": 1, "text": "x"}}}'
                                     % ("a" * 40)])
def test_issue_4860_a_record_file_not_of_the_records_shape_or_holding_no_exit_0_reuses_nothing(
        content, tmp_path, green_record):
    file = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    file.parent.mkdir(parents=True)
    file.write_text(content)

    assert green_record.find(str(tmp_path), green_record.RunKey("fast", ["t"], None), "a" * 40) is None


def test_issue_4860_the_record_file_of_a_linked_worktree_lies_under_its_main_working_tree(tmp_path, monkeypatch):
    green_record = importlib.import_module("veri.green_record")
    main, gitdir, wt = tmp_path / "main", tmp_path / "main" / ".git" / "worktrees" / "7", tmp_path / "main" / ".tdd" / "wt" / "7"
    gitdir.mkdir(parents=True)
    wt.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    (wt / ".git").write_text(f"gitdir: {gitdir}\n")

    assert green_record.path(str(wt)) == str(main / ".tdd" / "test-records" / "7.json")


@pytest.mark.parametrize("failing", ["rev-parse", "add", "write-tree"])
def test_issue_4860_a_failing_git_call_gives_no_tree(failing, tmp_path, fake_processes, green_record):
    def answer(line, **kwargs):
        name = line.split()[1]
        return (1 if name == failing else 0, ".git/index\n" if name == "rev-parse" else "a" * 40 + "\n", "")

    fake = fake_processes.answers({"git": answer})

    assert (green_record.tree(str(tmp_path)), fake.calls[-1].split()[1]) == (None, failing)


def test_issue_4860_a_missing_git_gives_no_tree(tmp_path, fake_processes, green_record):
    fake_processes.answers({"git": FileNotFoundError(2, "no git")})

    assert green_record.tree(str(tmp_path)) is None


def test_issue_4860_drop_deletes_the_record_file_and_names_it_or_answers_none_when_there_is_none(tmp_path, green_record):
    top = str(tmp_path)
    green_record.write(top, green_record.RunKey("fast", ["t"], None), "a" * 40, "x\n")
    file = str(tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json"))

    assert (green_record.drop(top), green_record.drop(top)) == (file, None)


@pytest.mark.parametrize("tree_field", ['"tree": null, ', ""], ids=["a null tree", "no tree key"])
def test_5039_held_green_answers_false_when_no_tree_can_be_computed_even_beside_a_record_of_no_tree(
        tree_field, tmp_path, monkeypatch, green_record):
    monkeypatch.setattr(green_record, "tree", lambda top: None)
    file = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    file.parent.mkdir(parents=True)
    key = json.dumps(json.dumps(["fast", ["t"], None]))
    file.write_text('{' + tree_field + '"records": {' + key + ': {"exit": 0, "text": "x\\n"}}}')

    assert green_record.held_green(str(tmp_path), ["t"], None) is False


@pytest.mark.parametrize("bad_key", ["null", "5", json.dumps([["a", "list"], ["t"], None])],
                         ids=["a null key", "a number key", "a list-valued tier"])
def test_5039_held_green_skips_a_record_key_not_of_the_tier_command_lock_shape_without_raising(
        bad_key, tmp_path, monkeypatch, green_record):
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40)
    file = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    file.parent.mkdir(parents=True)
    record = {"exit": 0, "text": "x\n"}
    records = {bad_key: record, json.dumps(["fast", ["t"], None]): record}
    file.write_text(json.dumps({"tree": "a" * 40, "records": records}))

    assert green_record.held_green(str(tmp_path), ["t"], None) is True


def test_issue_5256_a_run_key_gives_the_same_key_string_as_the_three_separate_values(tmp_path, green_record):
    key = green_record.RunKey("changed", ("make", "test", "TESTS=t"), "f" * 64)

    green_record.write(str(tmp_path), key, "a" * 40, "x\n")

    assert list(_held(tmp_path)["records"]) == [json.dumps(["changed", ["make", "test", "TESTS=t"], "f" * 64])]


def test_issue_5256_writing_a_record_keeps_the_before_trees_records_beside_the_new_one(tmp_path, green_record):
    top = str(tmp_path)
    green_record.write(top, green_record.RunKey("fast", ["make", "unit"], None), "a" * 40, "old\n")
    green_record.write(top, green_record.RunKey("changed", ["make", "test", "TESTS=t"], None), "b" * 40, "other\n")

    green_record.write(top, green_record.RunKey("all", ["make", "test"], None), "c" * 40, "new\n", before="b" * 40)

    assert _held(tmp_path) == {"tree": "c" * 40, "records": {
        json.dumps(["changed", ["make", "test", "TESTS=t"], None]): {"exit": 0, "text": "other\n"},
        json.dumps(["all", ["make", "test"], None]): {"exit": 0, "text": "new\n"}}}


@pytest.mark.parametrize("tier", ["fast", "all", "changed"])
def test_issue_5256_held_green_finds_a_record_under_whichever_tier_it_was_written(
        tier, tmp_path, monkeypatch, green_record):
    top = str(tmp_path)
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40)
    green_record.write(top, green_record.RunKey(tier, ["make", "unit"], "f" * 64), "a" * 40, "x\n")

    assert (green_record.held_green(top, ["make", "unit"], "f" * 64),
            green_record.held_green(top, ["make", "unit"], "e" * 64)) == (True, False)


def test_issue_6134_a_cloud_root_write_leaves_an_absent_or_roots_records_folder_and_its_file_owned_by_the_leaf_user(
        tmp_path, monkeypatch, green_record):
    owners = {}
    real_stat = os.stat

    def chown(target, uid, gid, **kwargs):
        owners[real_stat(target).st_ino] = (uid, gid)

    def stat(target, **kwargs):
        found = real_stat(target, **kwargs)
        return os.stat_result((*found[:4], *owners.get(found.st_ino, (0, 0)), *found[6:]))

    monkeypatch.setattr(os, "stat", stat)
    monkeypatch.setattr(os, "lstat", lambda target, **kwargs: stat(target, follow_symlinks=False, **kwargs))
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    folder = tmp_path / ".tdd" / "test-records"
    file = folder / (tmp_path.name + ".json")
    held = []

    for sha in ("a" * 40, "b" * 40):
        owners.clear()
        green_record.write(str(tmp_path), green_record.RunKey("fast", ["t"], None), sha, "x\n")
        held.append((owners.get(folder.stat().st_ino), owners.get(file.stat().st_ino)))

    assert held == [((1000, 1000), (1000, 1000))] * 2


@pytest.mark.parametrize("euid, remote", [(0, None), (1000, "true")],
                         ids=["root without CLAUDE_CODE_REMOTE", "another uid with CLAUDE_CODE_REMOTE=true"])
def test_issue_6134_a_write_outside_a_cloud_root_run_records_the_green_run_and_changes_no_ownership(
        euid, remote, tmp_path, monkeypatch, green_record):
    changed = []
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda target, uid, gid, **kwargs: changed.append((target, uid, gid)))
    if remote is None:
        monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
    key = green_record.RunKey("fast", ["t"], None)

    green_record.write(str(tmp_path), key, "a" * 40, "x\n")

    assert (green_record.find(str(tmp_path), key, "a" * 40), changed) == ("x\n", [])
