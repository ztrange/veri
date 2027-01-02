"""In-process cases for veri/preflight.py: what uid 1000 can reach in a cloud root session (issue 5983)."""
import importlib
import os
import re
import stat

from preflight_cases_support import default_branch_is_main  # noqa: F401

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


def test_5983_a_cloud_root_preflight_whose_worktree_uid_1000_cannot_write_exits_2_naming_it_and_its_owner_before_the_baseline(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    for parent in wt.parents:
        if parent.stat().st_uid == os.getuid():
            parent.chmod(parent.stat().st_mode | 0o011)
    wt.chmod(0o755)
    inode = (wt.stat().st_dev, wt.stat().st_ino)

    def root_owned(real):
        def stat_as_root(path, *args, **kwargs):
            found = real(path, *args, **kwargs)
            if (found.st_dev, found.st_ino) != inode:
                return found
            return os.stat_result((*found[:4], 0, 0, *found[6:10]))

        return stat_as_root

    monkeypatch.setattr(os, "stat", root_owned(os.stat))
    monkeypatch.setattr(os, "lstat", root_owned(os.lstat))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    calls = []
    answers = {"issue-worktree.sh": str(wt) + "\n", "detect-test-command.sh": "make unit\n",
               "baseline-full-tier.sh": "run\n"}

    def run_script(name, *args, **kwargs):
        calls.append(os.path.basename(name))
        return 0, answers.get(os.path.basename(name), ""), ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, _, err = run_cli(preflight, ["12", "my-slug"])

    assert code == 2
    refusals = [line for line in err.splitlines() if "setup-failed" in line]
    assert len(refusals) == 1
    assert str(wt) in refusals[0]
    rest = refusals[0].replace(str(wt), "").replace("1000", "")
    assert re.search(r"\b(0|root)\b", rest)
    assert "worktree-setup.sh" in calls
    assert "detach-command.sh" not in calls


def test_5983_a_cloud_root_preflight_write_check_answers_what_uid_1000_gid_1000_can_do_group_bits_and_closed_parents_included(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    shared = tmp_path / "shared" / "wt"
    closed = tmp_path / "closed"
    shut_in = closed / "wt"
    for wt in (shared, shut_in):
        (wt / ".tdd").mkdir(parents=True)
    snapshot = tmp_path / "veri-snapshot-0123456789abcdef"
    venv = tmp_path / "venv"
    (snapshot / "scripts").mkdir(parents=True)
    venv.mkdir()
    faked = {path: (0, 0, 0o755) for wt in (shared, shut_in) for path in wt.parents}
    faked.update({path: (0, 0, 0o755) for path in (snapshot, snapshot / "scripts", venv)})
    faked.update({shared: (0, 1000, 0o775), shut_in: (1000, 1000, 0o755), closed: (0, 0, 0o700)})
    by_inode = {(found.st_dev, found.st_ino): faked[path] for path, found in [(p, p.stat()) for p in faked]}

    def owned_as_faked(real):
        def stat_faked(path, *args, **kwargs):
            found = real(path, *args, **kwargs)
            if (found.st_dev, found.st_ino) not in by_inode:
                return found
            uid, gid, mode = by_inode[found.st_dev, found.st_ino]
            return os.stat_result((stat.S_IFMT(found.st_mode) | mode, *found[1:4], uid, gid, *found[6:10]))

        return stat_faked

    monkeypatch.setattr(os, "stat", owned_as_faked(os.stat))
    monkeypatch.setattr(os, "lstat", owned_as_faked(os.lstat))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "SCRIPTS", str(snapshot / "scripts"))
    monkeypatch.setenv("VERI_VENV", str(venv))

    def launch(wt):
        calls = []
        answers = {"issue-worktree.sh": str(wt) + "\n", "detect-test-command.sh": "make unit\n",
                   "baseline-full-tier.sh": "run\n"}

        def run_script(name, *args, **kwargs):
            calls.append(os.path.basename(name))
            return 0, answers.get(os.path.basename(name), ""), ""

        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
        code, _, err = run_cli(preflight, ["12", "my-slug"])
        return code, [line for line in err.splitlines() if "setup-failed" in line], calls

    _, refusals, calls = launch(shared)

    assert refusals == []
    assert "detach-command.sh" in calls

    code, refusals, calls = launch(shut_in)

    assert code == 2
    assert len(refusals) == 1
    rest = refusals[0].replace(str(shut_in), "")
    assert str(closed) in rest
    assert re.search(r"\b(0|root)\b", rest.replace(str(closed), "").replace("1000", ""))
    assert "detach-command.sh" not in calls


def test_5983_a_cloud_root_preflight_whose_skill_snapshot_uid_1000_cannot_read_exits_2_naming_it_and_its_owner(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    support = importlib.import_module("veri.preflight_support")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    snapshot = tmp_path / "veri-snapshot-0123456789abcdef"
    (snapshot / "scripts").mkdir(parents=True)
    (snapshot / ".veri-snapshot").write_text(str(wt) + "\n")
    faked = {path: (0, 0, 0o755) for path in (*wt.parents, snapshot / "scripts", snapshot / ".veri-snapshot")}
    faked.update({wt: (1000, 1000, 0o755), snapshot: (0, 0, 0o700)})
    by_inode = {(found.st_dev, found.st_ino): faked[path] for path, found in [(p, p.stat()) for p in faked]}

    def owned_as_faked(real):
        def stat_faked(path, *args, **kwargs):
            found = real(path, *args, **kwargs)
            if (found.st_dev, found.st_ino) not in by_inode:
                return found
            uid, gid, mode = by_inode[found.st_dev, found.st_ino]
            return os.stat_result((stat.S_IFMT(found.st_mode) | mode, *found[1:4], uid, gid, *found[6:10]))

        return stat_faked

    monkeypatch.setattr(os, "stat", owned_as_faked(os.stat))
    monkeypatch.setattr(os, "lstat", owned_as_faked(os.lstat))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(support, "SCRIPTS", str(snapshot / "scripts"))
    calls = []
    answers = {"issue-worktree.sh": str(wt) + "\n", "detect-test-command.sh": "make unit\n",
               "baseline-full-tier.sh": "run\n"}

    def run_script(name, *args, **kwargs):
        calls.append(os.path.basename(name))
        return 0, answers.get(os.path.basename(name), ""), ""

    monkeypatch.setattr(support, "run_script", run_script)

    code, _, err = run_cli(preflight, ["12", "my-slug"])

    refusals = [line for line in err.splitlines() if "setup-failed" in line]
    assert len(refusals) == 1
    assert code == 2
    assert str(snapshot) in refusals[0]
    assert str(snapshot / "scripts") not in refusals[0]
    rest = refusals[0].replace(str(snapshot), "").replace(str(wt), "").replace("1000", "")
    assert re.search(r"\b(0|root)\b", rest)
    assert "detach-command.sh" not in calls


def test_5983_a_cloud_root_preflight_whose_venv_uid_1000_cannot_search_down_to_exits_2_naming_the_closed_parent_and_its_owner(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    support = importlib.import_module("veri.preflight_support")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    snapshot = tmp_path / "veri-snapshot-0123456789abcdef"
    (snapshot / "scripts").mkdir(parents=True)
    home = tmp_path / "root"
    venv = home / ".veri-tools" / "venv"
    (venv / "bin").mkdir(parents=True)
    faked = {path: (0, 0, 0o755) for path in (*venv.parents, venv, venv / "bin", snapshot, snapshot / "scripts")}
    faked.update({wt: (1000, 1000, 0o755), home: (0, 0, 0o700)})
    by_inode = {(found.st_dev, found.st_ino): faked[path] for path, found in [(p, p.stat()) for p in faked]}

    def owned_as_faked(real):
        def stat_faked(path, *args, **kwargs):
            found = real(path, *args, **kwargs)
            if (found.st_dev, found.st_ino) not in by_inode:
                return found
            uid, gid, mode = by_inode[found.st_dev, found.st_ino]
            return os.stat_result((stat.S_IFMT(found.st_mode) | mode, *found[1:4], uid, gid, *found[6:10]))

        return stat_faked

    monkeypatch.setattr(os, "stat", owned_as_faked(os.stat))
    monkeypatch.setattr(os, "lstat", owned_as_faked(os.lstat))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(support, "SCRIPTS", str(snapshot / "scripts"))
    calls = []
    answers = {"issue-worktree.sh": str(wt) + "\n", "detect-test-command.sh": "make unit\n",
               "baseline-full-tier.sh": "run\n"}

    def run_script(name, *args, **kwargs):
        calls.append(os.path.basename(name))
        return 0, answers.get(os.path.basename(name), ""), ""

    monkeypatch.setattr(support, "run_script", run_script)

    code, _, err = run_cli(preflight, ["12", "my-slug"])

    refusals = [line for line in err.splitlines() if "setup-failed" in line]
    assert len(refusals) == 1
    assert code == 2
    rest = refusals[0].replace(str(venv), "").replace(str(wt), "")
    assert str(home) in rest
    assert str(home / ".veri-tools") not in rest
    assert re.search(r"\b(0|root)\b", rest.replace(str(home), "").replace("1000", ""))
    assert "detach-command.sh" not in calls


def test_5983_a_cloud_root_preflight_whose_worktree_or_venv_links_under_a_closed_directory_exits_2_naming_that_directory_and_its_owner(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    support = importlib.import_module("veri.preflight_support")
    closed = tmp_path / "closed"
    inner = closed / "inner"
    open_wt = tmp_path / "wt"
    open_venv = tmp_path / "venv"
    snapshot = tmp_path / "veri-snapshot-0123456789abcdef"
    for directory in (inner / "wt" / ".tdd", inner / "venv", open_wt / ".tdd", open_venv, snapshot / "scripts"):
        directory.mkdir(parents=True)
    link = tmp_path / "link"
    link.symlink_to(inner)
    faked = {path: (0, 0, 0o755) for path in (*inner.parents, inner, inner / "venv", open_venv,
                                              snapshot, snapshot / "scripts")}
    faked.update({inner / "wt": (1000, 1000, 0o755), open_wt: (1000, 1000, 0o755), closed: (0, 0, 0o700)})
    by_inode = {(found.st_dev, found.st_ino): faked[path] for path, found in [(p, p.stat()) for p in faked]}

    def owned_as_faked(real):
        def stat_faked(path, *args, **kwargs):
            found = real(path, *args, **kwargs)
            if (found.st_dev, found.st_ino) not in by_inode:
                return found
            uid, gid, mode = by_inode[found.st_dev, found.st_ino]
            return os.stat_result((stat.S_IFMT(found.st_mode) | mode, *found[1:4], uid, gid, *found[6:10]))

        return stat_faked

    monkeypatch.setattr(os, "stat", owned_as_faked(os.stat))
    monkeypatch.setattr(os, "lstat", owned_as_faked(os.lstat))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(support, "SCRIPTS", str(snapshot / "scripts"))

    for wt, venv, reached in ((link / "wt", open_venv, link / "wt"), (open_wt, link / "venv", link / "venv")):
        calls = []
        answers = {"issue-worktree.sh": str(wt) + "\n", "detect-test-command.sh": "make unit\n",
                   "baseline-full-tier.sh": "run\n"}

        def run_script(name, *args, calls=calls, answers=answers, **kwargs):
            calls.append(os.path.basename(name))
            return 0, answers.get(os.path.basename(name), ""), ""

        monkeypatch.setattr(support, "run_script", run_script)
        monkeypatch.setenv("VERI_VENV", str(venv))

        code, _, err = run_cli(preflight, ["12", "my-slug"])

        refusals = [line for line in err.splitlines() if "setup-failed" in line]
        assert len(refusals) == 1, reached
        assert code == 2
        rest = refusals[0].replace(str(reached), "")
        assert str(closed) in rest
        assert str(inner) not in rest
        assert re.search(r"\b(0|root)\b", rest.replace(str(closed), "").replace("1000", ""))
        assert "detach-command.sh" not in calls


def test_5983_a_cloud_root_preflight_whose_snapshot_or_venv_uid_1000_can_search_but_not_read_exits_2_naming_it_and_its_owner(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    support = importlib.import_module("veri.preflight_support")
    wt = tmp_path / "wt"
    snapshot = tmp_path / "veri-snapshot-0123456789abcdef"
    venv = tmp_path / "venv"
    for directory in (wt / ".tdd", snapshot / "scripts", venv / "bin"):
        directory.mkdir(parents=True)
    faked = {path: (0, 0, 0o755) for path in (*wt.parents, snapshot, snapshot / "scripts", venv, venv / "bin")}
    faked[wt] = (1000, 1000, 0o755)
    inodes = {(found.st_dev, found.st_ino): path for path, found in [(p, p.stat()) for p in faked]}

    def owned_as_faked(real):
        def stat_faked(path, *args, **kwargs):
            found = real(path, *args, **kwargs)
            if (found.st_dev, found.st_ino) not in inodes:
                return found
            uid, gid, mode = faked[inodes[found.st_dev, found.st_ino]]
            return os.stat_result((stat.S_IFMT(found.st_mode) | mode, *found[1:4], uid, gid, *found[6:10]))

        return stat_faked

    monkeypatch.setattr(os, "stat", owned_as_faked(os.stat))
    monkeypatch.setattr(os, "lstat", owned_as_faked(os.lstat))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(support, "SCRIPTS", str(snapshot / "scripts"))

    for unreadable in (snapshot, venv):
        faked.update({snapshot: (0, 0, 0o755), venv: (0, 0, 0o755)})
        faked[unreadable] = (0, 0, 0o711)
        calls = []
        answers = {"issue-worktree.sh": str(wt) + "\n", "detect-test-command.sh": "make unit\n",
                   "baseline-full-tier.sh": "run\n"}

        def run_script(name, *args, calls=calls, answers=answers, **kwargs):
            calls.append(os.path.basename(name))
            return 0, answers.get(os.path.basename(name), ""), ""

        monkeypatch.setattr(support, "run_script", run_script)

        code, _, err = run_cli(preflight, ["12", "my-slug"])

        refusals = [line for line in err.splitlines() if "setup-failed" in line]
        assert len(refusals) == 1, unreadable
        assert code == 2
        assert str(unreadable) in refusals[0]
        assert re.search(r"\b(0|root)\b", refusals[0].replace(str(unreadable), "").replace("1000", ""))
        assert "worktree-setup.sh" in calls
        assert "detach-command.sh" not in calls


def test_5983_a_preflight_outside_a_cloud_root_session_refuses_nothing_for_paths_uid_1000_cannot_reach(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    support = importlib.import_module("veri.preflight_support")
    wt = tmp_path / "wt"
    snapshot = tmp_path / "veri-snapshot-0123456789abcdef"
    venv = tmp_path / "venv"
    for directory in (wt / ".tdd", snapshot / "scripts", venv):
        directory.mkdir(parents=True)
    faked = {wt: (0, 0, 0o755), snapshot: (0, 0, 0o700), venv: (0, 0, 0o700)}
    by_inode = {(found.st_dev, found.st_ino): faked[path] for path, found in [(p, p.stat()) for p in faked]}

    def owned_as_faked(real):
        def stat_faked(path, *args, **kwargs):
            found = real(path, *args, **kwargs)
            if (found.st_dev, found.st_ino) not in by_inode:
                return found
            uid, gid, mode = by_inode[found.st_dev, found.st_ino]
            return os.stat_result((stat.S_IFMT(found.st_mode) | mode, *found[1:4], uid, gid, *found[6:10]))

        return stat_faked

    monkeypatch.setattr(os, "stat", owned_as_faked(os.stat))
    monkeypatch.setattr(os, "lstat", owned_as_faked(os.lstat))
    monkeypatch.setenv("VERI_VENV", str(venv))
    monkeypatch.setattr(support, "SCRIPTS", str(snapshot / "scripts"))

    for euid, remote in ((1000, "true"), (0, "false")):
        monkeypatch.setattr(os, "geteuid", lambda euid=euid: euid)
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
        calls = []
        answers = {"issue-worktree.sh": str(wt) + "\n", "detect-test-command.sh": "make unit\n",
                   "baseline-full-tier.sh": "run\n"}

        def run_script(name, *args, calls=calls, answers=answers, **kwargs):
            calls.append(os.path.basename(name))
            return 0, answers.get(os.path.basename(name), ""), ""

        monkeypatch.setattr(support, "run_script", run_script)

        _, _, err = run_cli(preflight, ["12", "my-slug"])

        assert [line for line in err.splitlines() if "setup-failed" in line] == [], (euid, remote)
        assert "detach-command.sh" in calls, (euid, remote)
