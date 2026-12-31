"""Cases for veri/journal_files.py, called directly."""
import json
import os

import pytest
from veri import journal_files, run_dir

ORIGIN = '[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n'


def make_clone(path, config=ORIGIN):
    (path / ".git").mkdir(parents=True)
    (path / ".git" / "config").write_text(config)
    return str(path)


def test_common_dir_is_the_git_directory_or_the_one_a_linked_worktree_leads_to(tmp_path):
    clone = make_clone(tmp_path / "clone")
    admin = tmp_path / "clone" / ".git" / "worktrees" / "wt"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / ".git").write_text(f"gitdir: {admin}\n")

    expected = os.path.join(clone, ".git")
    assert (journal_files.common_dir(clone), journal_files.common_dir(str(linked))) == (expected, expected)


@pytest.mark.parametrize("config, slug", [
    (ORIGIN, ("acme", "widgets")),
    ('[remote "origin"]\n\turl = git@github.com:acme/widgets\n', ("acme", "widgets")),
    ('[remote "upstream"]\n\turl = https://github.com/acme/widgets.git\n', None),
    ('[remote "origin"]\n\turl = host:widgets.git\n', None),
])
def test_origin_slug_is_read_from_the_origin_remote_alone(tmp_path, config, slug):
    assert journal_files.origin_slug(make_clone(tmp_path / "clone", config)) == slug


def test_origin_slug_is_none_without_a_readable_config(tmp_path):
    (tmp_path / "clone" / ".git").mkdir(parents=True)

    assert journal_files.origin_slug(str(tmp_path / "clone")) is None


def test_veri_home_is_the_variable_or_dot_veri_when_it_is_empty_or_unset(tmp_path, monkeypatch):
    given = journal_files.veri_home()
    monkeypatch.setenv("VERI_HOME", "")
    empty = journal_files.veri_home()
    monkeypatch.delenv("VERI_HOME")

    default = os.path.expanduser("~/.veri")
    assert (given, empty, journal_files.veri_home()) == (str(tmp_path), default, default)


def test_journal_path_names_the_issues_journal_and_is_none_without_an_issue_or_a_slug(tmp_path):
    clone = make_clone(tmp_path / "clone")
    anonymous = make_clone(tmp_path / "anonymous", "")

    assert journal_files.journal_path(clone, "42") == str(tmp_path / "runs" / "acme-widgets" / "42.jsonl")
    assert (journal_files.journal_path(clone, ""), journal_files.journal_path(anonymous, "42")) == (None, None)


def test_journal_path_of_a_separate_git_dir_checkout_is_the_plain_clones_6672(tmp_path):
    clone = make_clone(tmp_path / "clone")
    gitdir = tmp_path / "sepgit"
    (gitdir / "objects").mkdir(parents=True)
    (gitdir / "config").write_text(ORIGIN)
    separate = tmp_path / "sep"
    separate.mkdir()
    (separate / ".git").write_text(f"gitdir: {gitdir}\n")

    assert journal_files.journal_path(str(separate), "12") == journal_files.journal_path(clone, "12")


def test_journal_path_of_a_submodule_checkout_reads_its_relative_gitdir_from_the_checkout_6672(tmp_path, monkeypatch):
    clone = make_clone(tmp_path / "clone")
    gitdir = tmp_path / "super" / ".git" / "modules" / "lib" / "sub"
    gitdir.mkdir(parents=True)
    (gitdir / "config").write_text("[core]\n\tworktree = ../../../../lib/sub\n" + ORIGIN)
    submodule = tmp_path / "super" / "lib" / "sub"
    submodule.mkdir(parents=True)
    (submodule / ".git").write_text("gitdir: ../../.git/modules/lib/sub\n")
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")

    assert journal_files.journal_path(str(submodule), "12") == journal_files.journal_path(clone, "12")


@pytest.mark.parametrize("given, who", [({}, "status.sh"), ({"who": "report.sh"}, "report.sh")])
def test_journals_reads_each_journal_in_path_order_and_says_the_torn_line(tmp_path, monkeypatch, capsys, given, who):
    clone = make_clone(tmp_path / "clone")
    monkeypatch.setattr(run_dir, "main_tree", lambda cwd=None, *, missing=None: clone)
    runs = tmp_path / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (runs / "7.jsonl").write_text('{"n": 7}\n\n{"torn\n{"n": 8}\n')
    (runs / "12.jsonl").write_text('{"n": 12}\n')
    (runs / "identity.json").write_text("{}")

    read = list(journal_files.journals(**given))

    assert read == [(str(runs / "12.jsonl"), [{"n": 12}]), (str(runs / "7.jsonl"), [{"n": 7}, {"n": 8}])]
    assert capsys.readouterr().err == f"{who}: skipped torn line {runs / '7.jsonl'}:3\n"


def test_journals_yields_nothing_when_there_is_no_main_tree(monkeypatch):
    def no_main_tree(cwd=None, **given):
        if "missing" in given:
            return given["missing"]
        raise run_dir.NoMainTree("no main tree")

    monkeypatch.setattr(run_dir, "main_tree", no_main_tree)
    monkeypatch.setattr(journal_files, "origin_slug", lambda clone: None)

    assert list(journal_files.journals()) == []


def test_run_name_is_the_issue_number_of_the_journals_path():
    assert journal_files.run_name("/home/x/.veri/runs/acme-widgets/42.jsonl") == "#42"


def test_append_once_appends_the_bytes_after_those_already_there(tmp_path):
    path = tmp_path / "journal"

    journal_files.append_once(path, b"one\n")
    journal_files.append_once(path, b"two\n")

    assert path.read_bytes() == b"one\ntwo\n"


def test_append_once_exits_2_and_says_so_on_a_short_write(tmp_path, monkeypatch, capsys):
    path = tmp_path / "journal"
    with monkeypatch.context() as patched:
        patched.setattr(journal_files.os, "write", lambda fd, data: len(data) - 1)
        with pytest.raises(SystemExit) as stopped:
            journal_files.append_once(path, b"one\n")

    assert stopped.value.code == 2
    assert capsys.readouterr().err == f"event: short write to journal {path}\n"


@pytest.mark.parametrize("held, earlier", [
    (None, []),
    ("not json", []),
    (json.dumps({"repo": "acme/widgets", "clones": "one"}), []),
    (json.dumps({"repo": "acme/widgets", "clones": ["/elsewhere"]}), ["/elsewhere"]),
])
def test_write_identity_lists_the_clone_once_beside_those_already_named(tmp_path, held, earlier):
    clone = make_clone(tmp_path / "clone")
    target = tmp_path / "identity.json"
    if held is not None:
        target.write_text(held)

    journal_files.write_identity(clone, str(tmp_path))
    journal_files.write_identity(clone, str(tmp_path))

    assert json.loads(target.read_text()) == {"repo": "acme/widgets", "clones": earlier + [clone]}


def test_write_identity_lists_the_clone_by_gits_path_from_a_worktree_reached_through_a_symlink_6672(tmp_path):
    clone = make_clone(tmp_path / "clone")
    admin = tmp_path / "clone" / ".git" / "worktrees" / "12"
    admin.mkdir(parents=True)
    (admin / "commondir").write_text("../..\n")
    linked = tmp_path / "clone" / ".tdd" / "wt" / "12"
    linked.mkdir(parents=True)
    (linked / ".git").write_text(f"gitdir: {admin}\n")
    (tmp_path / "link").symlink_to(clone)

    journal_files.write_identity(str(tmp_path / "link" / ".tdd" / "wt" / "12"), str(tmp_path))

    assert json.loads((tmp_path / "identity.json").read_text())["clones"] == [clone]


def test_write_identity_lists_a_plain_clone_reached_through_a_symlink_by_the_symlinks_path_6672(tmp_path):
    clone = make_clone(tmp_path / "clone")
    (tmp_path / "link").symlink_to(clone)

    journal_files.write_identity(str(tmp_path / "link"), str(tmp_path))

    assert json.loads((tmp_path / "identity.json").read_text())["clones"] == [str(tmp_path / "link")]


@pytest.mark.parametrize("gitdir, checkout, start", [
    ("super/.git/modules/lib/sub", "super/lib/sub", "super/lib/sub"),
    ("super/.git/modules/lib/sub", "super/lib/sub", "linked"),
    ("sepgit", "sep", "sep"),
    ("sepgit", "sep", "sep/.tdd/wt/12"),
], ids=["submodule", "submodule-linked-worktree", "separate-git-dir", "separate-git-dir-linked-worktree"])
def test_write_identity_lists_the_main_checkout_where_it_is_not_beside_gits_directory_6672(
        tmp_path, gitdir, checkout, start):
    gitdir, checkout, start = tmp_path / gitdir, tmp_path / checkout, tmp_path / start
    (gitdir / "objects").mkdir(parents=True)
    core = f"[core]\n\tworktree = {os.path.relpath(checkout, gitdir)}\n" if "modules" in gitdir.parts else ""
    (gitdir / "config").write_text(core + ORIGIN)
    checkout.mkdir(parents=True)
    named = os.path.relpath(gitdir, checkout) if "modules" in gitdir.parts else gitdir
    (checkout / ".git").write_text(f"gitdir: {named}\n")
    if start != checkout:
        admin = gitdir / "worktrees" / "12"
        admin.mkdir(parents=True)
        (admin / "commondir").write_text("../..\n")
        start.mkdir(parents=True)
        (start / ".git").write_text(f"gitdir: {admin}\n")

    journal_files.write_identity(str(start), str(tmp_path))

    assert json.loads((tmp_path / "identity.json").read_text())["clones"] == [str(checkout)]


def test_write_identity_leaves_another_repositorys_file_and_says_so(tmp_path, capsys):
    clone = make_clone(tmp_path / "clone")
    target = tmp_path / "identity.json"
    held = json.dumps({"repo": "other/repo", "clones": []})
    target.write_text(held)

    journal_files.write_identity(clone, str(tmp_path))

    assert target.read_text() == held
    assert capsys.readouterr().err == f"event: {target} names repo other/repo, not acme/widgets\n"


def test_write_journal_appends_to_the_issues_journal_and_answers_its_path(tmp_path):
    clone = make_clone(tmp_path / "clone")
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"

    written = journal_files.write_journal(clone, {b"issue": b"42"}, b"line\n")

    assert (written, journal.read_bytes()) == (str(journal), b"line\n")
    assert json.loads((journal.parent / "identity.json").read_text())["clones"] == [clone]


@pytest.mark.parametrize("held, earlier", [
    (None, []),
    (json.dumps({"repo": "acme/widgets", "clones": ["/elsewhere"]}), ["/elsewhere"]),
], ids=["no-identity", "listed-clones"])
@pytest.mark.parametrize("gitdir, core", [
    ("bare.git", "[core]\n\tbare = true\n"),
    ("sepgit", ""),
], ids=["bare-linked-worktree", "separate-git-dir-outside-linked-worktree"])
def test_write_journal_without_a_main_tree_writes_the_line_and_lists_no_clone_6672(
        tmp_path, capsys, gitdir, core, held, earlier):
    gitdir = tmp_path / gitdir
    admin = gitdir / "worktrees" / "12"
    admin.mkdir(parents=True)
    (gitdir / "objects").mkdir()
    (gitdir / "config").write_text(core + ORIGIN)
    (admin / "commondir").write_text("../..\n")
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / ".git").write_text(f"gitdir: {admin}\n")
    journal = tmp_path / "runs" / "acme-widgets" / "12.jsonl"
    identity = journal.parent / "identity.json"
    if held is not None:
        journal.parent.mkdir(parents=True)
        identity.write_text(held)

    written = journal_files.write_journal(str(linked), {b"issue": b"12"}, b"line\n")

    assert (written, capsys.readouterr().err) == (str(journal), "")
    assert journal.read_bytes() == b"line\n"
    assert json.loads(identity.read_text()) == {"repo": "acme/widgets", "clones": earlier}


def test_write_journal_writes_nothing_without_an_issue(tmp_path):
    clone = make_clone(tmp_path / "clone")

    assert journal_files.write_journal(clone, {}, b"line\n") is None
    assert not (tmp_path / "runs").exists()


def test_write_journal_says_it_cannot_write_and_answers_none(tmp_path, capsys):
    clone = make_clone(tmp_path / "clone")
    (tmp_path / "runs").write_text("")

    assert journal_files.write_journal(clone, {b"issue": b"42"}, b"line\n") is None
    journal = tmp_path / "runs" / "acme-widgets" / "42.jsonl"
    assert capsys.readouterr().err == f"event: cannot write journal {journal}\n"
