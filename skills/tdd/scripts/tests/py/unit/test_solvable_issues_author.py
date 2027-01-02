"""In-process cases for veri/solvable_issues.py: whose issues are taken, by author association and the author label (3977)."""
import importlib
import json

import pytest
from solvable_issues_support import (
    blocked_by,
    fake_git_answering_nothing,
    no_ambient_tunables,  # noqa: F401
    opted_in,
)


@pytest.fixture
def solvable_issues():
    return importlib.import_module("veri.solvable_issues")


@pytest.mark.parametrize("association, printed", [
    ("OWNER", "5\n"), ("MEMBER", "5\n"), ("COLLABORATOR", "5\n"),
    ("CONTRIBUTOR", ""), ("FIRST_TIME_CONTRIBUTOR", ""), ("FIRST_TIMER", ""), ("NONE", ""),
])
def test_main_takes_an_opted_in_issue_only_when_its_author_is_owner_member_or_collaborator_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues, association, printed):
    # A stranger's issue carrying the opt-in label must not be selected (PRD 022.4, AU1): the rule is on the author.
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([dict(opted_in(5), author_association=association)]))
    (tmp_path / "prs.json").write_text("[]")

    solvable_issues.main([])

    assert capsys.readouterr().out == printed


def stranger(number, *labels):
    issue = dict(opted_in(number), author_association="NONE")
    issue["labels"] = issue["labels"] + [{"name": label} for label in labels]
    return issue


@pytest.mark.parametrize("env, label, printed", [({}, "author-read", "5\n6\n"), ({"VERI_AUTHOR_LABEL": "seen"}, "seen", "5\n6\n"),
                                                 ({"VERI_AUTHOR_LABEL": "seen"}, "author-read", "6\n")])
def test_main_takes_a_stranger_s_issue_carrying_the_label_veri_author_label_names_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues, env, label, printed):
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([stranger(5, label), opted_in(6)]))
    (tmp_path / "prs.json").write_text("[]")

    solvable_issues.main([])

    assert capsys.readouterr().out == printed


def adding(issue, *labels):
    return dict(issue, labels=issue["labels"] + [{"name": label} for label in labels])


def test_main_never_prints_a_stranger_s_priority_bug_and_prints_the_others_in_today_s_order_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([
        stranger(3, "priority", "bug"), opted_in(4), adding(opted_in(8), "bug"), adding(opted_in(9), "priority")]))
    (tmp_path / "prs.json").write_text("[]")

    code = solvable_issues.main([])

    assert (code, capsys.readouterr().out) == (0, "9\n8\n4\n")


def test_main_a_stranger_s_open_issue_still_blocks_the_issue_it_names_and_lends_it_its_band_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    # Refusing one issue must never unblock another (AU4): #6 names #3 under Blocked by, #3 is open but refused; #3,
    # a priority bug blocked by #12, still lifts #12 into the first band.
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    refused = adding(dict(blocked_by(3, "#12"), author_association="NONE"), "priority", "bug")
    (tmp_path / "issues.json").write_text(json.dumps([refused, blocked_by(6, "#3"), opted_in(10), opted_in(12)]))
    (tmp_path / "prs.json").write_text("[]")

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out, "#12 inherits priority bug from #3\n" in err) == (0, "12\n10\n", True)


def test_main_exits_3_with_empty_stdout_when_every_otherwise_solvable_issue_is_refused_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([stranger(3), stranger(4, "priority")]))
    (tmp_path / "prs.json").write_text("[]")

    code = solvable_issues.main([])

    assert (code, capsys.readouterr().out) == (3, "")


def skipped(number, association, label="author-read"):
    return ("solvable-issues: #%d skipped: its author is %s, not OWNER, MEMBER or COLLABORATOR; label it %s once read\n"
            % (number, association, label))


def test_main_prints_one_stderr_line_per_opted_in_issue_the_author_rule_alone_removes_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    # #3 and #5 are removed by the author rule alone; #4 is a stranger's but also blocked, #7 not opted in, #8 taken.
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    unopted = dict(stranger(7), labels=[])
    (tmp_path / "issues.json").write_text(json.dumps([
        stranger(3), dict(blocked_by(4, "#6"), author_association="CONTRIBUTOR"), dict(stranger(5), author_association="FIRST_TIMER"),
        opted_in(6), unopted, stranger(8, "taken:main")]))
    (tmp_path / "prs.json").write_text("[]")

    code = solvable_issues.main([])

    assert (code, capsys.readouterr()) == (0, ("6\n", skipped(3, "NONE") + skipped(5, "FIRST_TIMER")))


@pytest.mark.parametrize("labels, out, err", [((), "", skipped(5, "unknown")), (("author-read",), "5\n", "")])
def test_main_refuses_a_record_with_no_author_association_as_unknown_unless_it_carries_the_override_label_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues, labels, out, err):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    record = adding(opted_in(5), *labels)
    del record["author_association"]
    (tmp_path / "issues.json").write_text(json.dumps([record]))
    (tmp_path / "prs.json").write_text("[]")

    solvable_issues.main([])

    assert capsys.readouterr() == (out, err)


def test_main_refuses_an_empty_veri_author_label_with_2_and_refused_if_empty_s_line_3977(
        fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_AUTHOR_LABEL", "")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(6)]))
    (tmp_path / "prs.json").write_text("[]")

    code = solvable_issues.main([])

    assert (code, capsys.readouterr()) == (
        2, ("", "solvable-issues: VERI_AUTHOR_LABEL is set but empty: name a label or leave it unset\n"))


@pytest.mark.parametrize("driver", ["rest", "auto", "graphql"])
def test_cli_reads_each_issue_s_author_association_under_every_gh_driver_3977(
        fake_processes, monkeypatch, run_cli, solvable_issues, driver):
    # gh issue list --json offers no association field: read the issue listing over REST whatever the driver, so the
    # author rule has its fact; a record that truly lacks it is still refused as unknown.
    monkeypatch.setenv("VERI_GH_DRIVER", driver)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    nameless = opted_in(7)
    del nameless["author_association"]
    rest = [opted_in(5), dict(opted_in(6), author_association="NONE"), nameless]
    graphql = [{key: value for key, value in issue.items() if key != "author_association"} for issue in rest]

    def fake_run(line, *more, **kwargs):
        args = list(fake.argvs[-1])
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[:3] == ["gh", "issue", "list"]:
            return (0, json.dumps(graphql), "")
        if args[:3] == ["gh", "pr", "list"]:
            return (0, "[]", "")
        if args[:2] == ["gh", "api"] and "/issues?" in args[2]:
            return (0, json.dumps(rest), "")
        if args[:2] == ["gh", "api"] and "/pulls?" in args[2]:
            return (0, "[]", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)

    code, out, err = run_cli(solvable_issues, [])

    assert (code, out, err) == (0, "5\n", skipped(6, "NONE") + skipped(7, "unknown"))
