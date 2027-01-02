"""In-process cases for veri/solvable_issues.py: --not-running leaves out the issues with a live conductor."""
import importlib
import json
import pathlib

import pytest
from solvable_issues_support import (
    no_ambient_tunables,  # noqa: F401
    open_read,
    opted_in,
)


@pytest.fixture
def solvable_issues():
    return importlib.import_module("veri.solvable_issues")


def test_main_repo_then_not_running_reads_that_repos_issues_and_omits_the_live_conductors_issue(fake_processes, monkeypatch, capsys, solvable_issues):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n 99 bash %s/run-conductor.sh 6\n" % scripts
    started = []

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        args = list(args)
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        if args[:2] == ["gh", "api"] and (open_read(args[2]) or "").endswith("/issues"):
            started.append(args[2].split("/")[1:3])
            return (0, json.dumps([opted_in(5), opted_in(6), opted_in(7)]), "")
        if args[:3] == ["gh", "pr", "list"]:
            return (0, "[]", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--repo", "o/n", "--not-running"])

    out, err = capsys.readouterr()
    assert (code, out, started) == (0, "5\n7\n", [["o", "n"]])


def test_main_not_running_omits_the_issue_with_a_live_conductor_from_this_skill_path_and_keeps_the_rest_in_order(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6), opted_in(7)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n 99 bash %s/run-conductor.sh 6\n" % scripts

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n7\n")


def test_main_not_running_keeps_the_issue_whose_live_conductor_started_from_a_different_skill_path(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6), opted_in(7)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    listing = "  1 /sbin/launchd\n 99 bash /tmp/skill-copy/scripts/run-conductor.sh 6\n"

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n6\n7\n")


def test_main_without_not_running_still_lists_the_issue_with_a_live_conductor_from_this_skill_path(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6), opted_in(7)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n 99 bash %s/run-conductor.sh 6\n" % scripts

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n6\n7\n")


def test_main_not_running_returns_3_with_empty_stdout_when_every_solvable_issue_has_a_live_conductor_from_this_skill_path(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n 98 bash %s/run-conductor.sh 5\n 99 bash %s/run-conductor.sh 6\n" % (scripts, scripts)

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (3, "")


def test_main_not_running_then_repo_reads_that_repos_issues_and_omits_the_live_conductors_issue(fake_processes, monkeypatch, capsys, solvable_issues):
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n 99 bash %s/run-conductor.sh 6\n" % scripts
    started = []

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        args = list(args)
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        if args[:2] == ["gh", "api"] and (open_read(args[2]) or "").endswith("/issues"):
            started.append(args[2].split("/")[1:3])
            return (0, json.dumps([opted_in(5), opted_in(6), opted_in(7)]), "")
        if args[:3] == ["gh", "pr", "list"]:
            return (0, "[]", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running", "--repo", "o/n"])

    out, err = capsys.readouterr()
    assert (code, out, started) == (0, "5\n7\n", [["o", "n"]])


def _not_running_with(tmp_path, fake_processes, monkeypatch, capsys, solvable_issues, issues, live):
    (tmp_path / "issues.json").write_text(json.dumps(issues))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n" + "".join(
        " %d /usr/bin/python3 %s/veri/run_conductor.py %d\n" % (100 + n, scripts, n) for n in live)

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)
    code = solvable_issues.main(["--not-running"])
    return code, capsys.readouterr().out


def test_main_not_running_omits_a_multi_digit_issue_whose_conductor_is_live_and_keeps_the_issue_its_digits_start_with(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    assert _not_running_with(tmp_path, fake_processes, monkeypatch, capsys, solvable_issues,
                             [opted_in(17), opted_in(1719)], [1719]) == (0, "17\n")


def test_main_not_running_keeps_the_priority_bug_rest_order_of_the_issues_it_does_not_omit(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    def labelled(number, *names):
        issue = opted_in(number)
        issue["labels"] += [{"name": name} for name in names]
        return issue

    issues = [opted_in(1), labelled(8, "bug"), labelled(9, "priority"), opted_in(4), labelled(3, "bug"), labelled(2, "priority")]
    assert _not_running_with(tmp_path, fake_processes, monkeypatch, capsys, solvable_issues, issues, [9, 4]) == (0, "2\n3\n8\n1\n")


def test_main_not_running_1875_keeps_issue_17_listed_for_a_live_conductor_whose_argument_is_17x(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(17), opted_in(18)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n 99 /usr/bin/python3 %s/veri/run_conductor.py 17x\n" % scripts

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "17\n18\n")


def test_main_not_running_1875_keeps_issue_17_listed_for_a_live_conductor_whose_path_has_extra_leading_components(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(17), opted_in(18)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    listing = "  1 /sbin/launchd\n 99 /usr/bin/python3 /x%s/veri/run_conductor.py 17\n" % scripts

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "17\n18\n")


def test_main_not_running_1875_omits_the_issue_whose_conductor_started_through_a_symlink_to_this_skill_directory_and_keeps_one_from_a_different_real_directory(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6), opted_in(7)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    scripts = pathlib.Path(solvable_issues.__file__).resolve().parent.parent
    linked = tmp_path / "skills" / "tdd"
    linked.parent.mkdir()
    linked.symlink_to(scripts)
    elsewhere = tmp_path / "other" / "scripts"
    (elsewhere / "veri").mkdir(parents=True)
    listing = ("  1 /sbin/launchd\n"
               " 98 /usr/bin/python3 %s/veri/run_conductor.py 6\n"
               " 99 /usr/bin/python3 %s/veri/run_conductor.py 7\n") % (linked, elsewhere)

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n7\n")


def test_main_not_running_omits_the_issue_2388_whose_live_run_conductor_py_has_a_run_directory_here_with_no_events_and_no_conductor_pid(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6), opted_in(7)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    main_tree = tmp_path / "main"
    (main_tree / ".tdd" / "wt" / "6" / ".tdd").mkdir(parents=True)
    listing = "  1 /sbin/launchd\n 99 /usr/bin/python3 /tmp/skill-copy/scripts/veri/run_conductor.py 6\n"

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % main_tree, "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n7\n")


def test_main_not_running_keeps_the_issue_2388_whose_live_run_conductor_py_has_no_run_directory_here(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6), opted_in(7)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    main_tree = tmp_path / "main"
    (main_tree / ".tdd" / "wt").mkdir(parents=True)
    listing = "  1 /sbin/launchd\n 99 /usr/bin/python3 /tmp/other-repo/scripts/veri/run_conductor.py 6\n"

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % main_tree, "")
        if args[0] == "ps":
            return (0, listing, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code = solvable_issues.main(["--not-running"])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n6\n7\n")
