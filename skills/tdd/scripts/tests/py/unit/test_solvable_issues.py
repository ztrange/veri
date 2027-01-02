"""In-process cases for veri/solvable_issues.py, the module solvable-issues.sh is a shim over."""
import collections.abc
import importlib
import itertools
import json
import re

import pytest
from solvable_issues_support import (
    REPO_ROOT,
    blocked_by,
    cli_fixtures,
    fake_git_answering_nothing,
    labelled,
    no_ambient_tunables,  # noqa: F401
    open_read,
    opted_in,
)

USAGE = "usage: solvable-issues.sh [--repo owner/name] [--not-running]\n"


@pytest.fixture
def solvable_issues():
    return importlib.import_module("veri.solvable_issues")


class Argvs(collections.abc.Sequence):
    """The argv lists a fake_processes fake has recorded so far, read live: a helper hands one back before the code runs."""

    def __init__(self, fake):
        self.fake = fake

    def __len__(self):
        return len(self.fake.seen)

    def __getitem__(self, index):
        return self.fake.argvs[index]

    def __eq__(self, other):
        return self.fake.argvs == other


def no_process(fake_processes):
    """fake_processes refusing every command it is asked to start, and recording them."""
    return Argvs(fake_processes.answers({}))


@pytest.mark.parametrize("argv", [["--repo"], ["--repo", ""]])
def test_main_refuses_repo_with_no_value_or_an_empty_one_with_2_and_the_usage_line_alone_starting_no_process(fake_processes, argv, monkeypatch, capsys, solvable_issues):
    started = no_process(fake_processes)

    code = solvable_issues.main(argv)

    out, err = capsys.readouterr()
    assert (code, started, out, err) == (2, [], "", USAGE)


@pytest.mark.parametrize("argv", [["--not-running", "--not-running"], ["--repo", "--not-running", "o/n"]])
def test_main_refuses_a_repeated_not_running_or_one_between_repo_and_its_value_with_2_and_the_usage_line_alone_starting_no_process_1909(fake_processes, argv, monkeypatch, capsys, solvable_issues):
    started = no_process(fake_processes)

    code = solvable_issues.main(argv)

    out, err = capsys.readouterr()
    assert (code, started, out, err) == (2, [], "", USAGE)


@pytest.mark.parametrize("argv", [["foo", "bar"], ["o/n", "--repo"]])
def test_main_refuses_two_words_not_starting_with_repo_with_2_and_the_usage_line_alone_starting_no_process_1909(fake_processes, argv, monkeypatch, capsys, solvable_issues):
    started = no_process(fake_processes)

    code = solvable_issues.main(argv)

    out, err = capsys.readouterr()
    assert (code, started, out, err) == (2, [], "", USAGE)


def test_main_prints_two_open_opted_in_unblocked_issues_one_per_line_ascending_and_returns_0(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5), opted_in(6)]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)

    code = solvable_issues.main([])

    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n6\n")


def record_processes(fake_processes):
    """fake_processes recording every command, answering each with nothing."""
    return Argvs(fake_processes.answers({}, default=(0, "", "")))


def test_main_refuses_an_empty_label_tunable_and_opts_in_by_exact_label_name(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    unlabelled = opted_in(9)
    del unlabelled["labels"]
    (tmp_path / "issues.json").write_text(json.dumps([
        labelled(5, "ready-for-agent"), labelled(6, "Ready-For-Agent"), labelled(7, "other"),
        labelled(8, "ready-for-agent", "other"), unlabelled, labelled(10, "OTHER")]))
    refused = "solvable-issues: %s is set but empty: name a label or leave it unset\n"

    def run(argv, **tunables):
        for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL"):
            if name in tunables:
                monkeypatch.setenv(name, tunables[name])
            else:
                monkeypatch.delenv(name, raising=False)
        started = record_processes(fake_processes)
        code = solvable_issues.main(argv)
        out, err = capsys.readouterr()
        return code, started, out, err

    assert run([], VERI_LABEL="") == (2, [], "", refused % "VERI_LABEL")
    assert run([], VERI_PRIORITY_LABEL="") == (2, [], "", refused % "VERI_PRIORITY_LABEL")
    assert run([], VERI_LABEL="", VERI_PRIORITY_LABEL="") == (2, [], "", refused % "VERI_LABEL")
    assert run(["--repo"], VERI_LABEL="") == (2, [], "", USAGE)
    assert run([])[::2] == (0, "5\n8\n")
    assert run([], VERI_LABEL="other")[::2] == (0, "7\n8\n")

    (tmp_path / "issues.json").write_text(json.dumps([dict(opted_in(5), labels=None)]))
    with pytest.raises(TypeError):
        run([])


def fake_gh_refusing_graphql(fake_processes):
    """subprocess.run refusing `gh issue list`/`gh pr list`, answering `gh api` with an empty page and git with nothing; records the gh commands."""
    started = []

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        args = list(args)
        if args[:1] == ["gh"]:
            started.append(args)
            if args[1] == "api":
                return (0, "[]\n", "")
            return (1, "", "")
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)
    return started


@pytest.mark.parametrize("gh_json_dir", [None, ""])
def test_main_reads_issues_then_prs_through_gh_forwarding_repo_verbatim_and_falls_back_to_rest_paths(fake_processes, gh_json_dir, monkeypatch, capsys, solvable_issues):
    if gh_json_dir is not None:
        monkeypatch.setenv("VERI_GH_JSON", gh_json_dir)
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")

    def reads(repo):
        scope = ["--repo", repo] if repo else []
        prefix = "repos/%s" % (repo or "{owner}/{repo}")
        return [
            ["gh", "api", prefix + "/issues"],
            ["gh", "pr", "list", "--limit", "10000", "--json", "body,state,headRefName,isDraft,isCrossRepository", *scope],
            ["gh", "api", prefix + "/pulls"],
        ]

    observed = {}
    for argv in ([], ["--repo", "o/n"]):
        started = fake_gh_refusing_graphql(fake_processes)
        solvable_issues.main(argv)
        capsys.readouterr()
        observed[tuple(argv)] = [["gh", "api", open_read(args[2])] if args[1] == "api" and len(args) == 3 else args
                                 for args in started]

    assert observed == {
        (): reads(None),
        ("--repo", "o/n"): reads("o/n"),
    }


def fake_gh_refusing(fake_processes, refused):
    """subprocess.run failing every gh command whose argv holds a word in `refused`, answering the rest with an empty page and git with nothing; records the gh commands."""
    started = []

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        args = list(args)
        if args[:1] == ["gh"]:
            started.append(args)
            if any(word in refused for word in args[1:3]) or any(word in args[-1] for word in refused):
                return (1, "", "")
            return (0, "[]\n", "")
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)
    return started


def test_main_reads_both_documents_returning_2_on_no_answer_raising_on_a_missing_or_broken_one_and_joining_pages_without_prs(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")

    started = fake_gh_refusing(fake_processes, ("issue", "/issues"))
    code = solvable_issues.main([])
    out, err = capsys.readouterr()
    assert (code, out, [args for args in started if "pr" in args or any("/pulls" in word for word in args)]) == (2, "", [])

    fake_gh_refusing(fake_processes, ("pr", "/pulls"))
    code = solvable_issues.main([])
    out, err = capsys.readouterr()
    assert (code, out) == (2, "")

    fake_git_answering_nothing(fake_processes)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    (tmp_path / "prs.json").write_text("[]")
    with pytest.raises(FileNotFoundError):
        solvable_issues.main([])

    (tmp_path / "issues.json").write_text("not json")
    with pytest.raises(json.JSONDecodeError):
        solvable_issues.main([])

    (tmp_path / "issues.json").write_text("[]")
    (tmp_path / "prs.json").write_text("not json")
    with pytest.raises(json.JSONDecodeError):
        solvable_issues.main([])
    capsys.readouterr()

    (tmp_path / "prs.json").write_text("[]\n[]\n")
    pull = dict(opted_in(7), pull_request={"url": "https://api.github.com/repos/o/n/pulls/7"})
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5)]) + "\n" + json.dumps([opted_in(5), pull, opted_in(6)]) + "\n")
    code = solvable_issues.main([])
    out, err = capsys.readouterr()
    assert (code, out) == (0, "5\n5\n6\n")


@pytest.mark.parametrize("unreadable", ["issues.json", "prs.json"])
def test_solvable_returns_2_and_no_numbers_when_the_issue_or_pr_listing_is_not_readable_json(fake_processes, unreadable, tmp_path, monkeypatch, solvable_issues):
    fake_git_answering_nothing(fake_processes)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    (tmp_path / "issues.json").write_text(json.dumps([opted_in(5)]))
    (tmp_path / "prs.json").write_text("[]")
    (tmp_path / unreadable).write_text("not json")

    assert solvable_issues.solvable("ready-for-agent") == (2, [])


def test_main_withholds_an_issue_blocked_by_an_open_fetched_issue_as_number_or_url_reading_other_repos_urls_only_under_repo(fake_processes, tmp_path, monkeypatch, capsys, solvable_issues):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    fake_git_answering_nothing(fake_processes)
    (tmp_path / "issues.json").write_text(json.dumps([
        labelled(1, "other"), dict(labelled(2, "other"), state="CLOSED"),
        blocked_by(20, "#1"), blocked_by(21, "https://github.com/o/r/issues/1"), blocked_by(22, "#2"),
        blocked_by(23, "#99"), blocked_by(24, "#40"), blocked_by(25, "https://github.com/x/y/issues/1")]))
    (tmp_path / "prs.json").write_text(json.dumps([{"number": 40, "state": "OPEN", "body": "nothing"}]))

    observed = {}
    for argv in ([], ["--repo", "o/r"]):
        code = solvable_issues.main(argv)
        out, err = capsys.readouterr()
        observed[tuple(argv)] = (code, out)

    assert observed == {(): (0, "22\n23\n24\n"), ("--repo", "o/r"): (0, "22\n23\n24\n25\n")}


def test_cli_lists_an_open_opted_in_unblocked_issue_run_from_its_own_cwd_returning_0_with_empty_stderr(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [opted_in(41)])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "41\n", "")


def test_cli_with_the_label_tunable_unset_never_lists_an_issue_whose_only_label_extends_ready_for_agent(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [opted_in(62), labelled(63, "ready-for-agent:docs")])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "62\n", "")


def test_cli_prints_issues_fetched_out_of_order_one_per_line_ascending(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [opted_in(12), opted_in(3), opted_in(7)])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "3\n7\n12\n", "")


def test_cli_lists_an_issue_carrying_both_labels_under_the_default_label_and_under_the_docs_label(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [labelled(66, "ready-for-agent", "ready-for-agent:docs")])

    under_default = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)
    under_docs = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures), "VERI_LABEL": "ready-for-agent:docs"}, cwd=cwd)

    assert (under_default, under_docs) == ((0, "66\n", ""), (0, "66\n", ""))


@pytest.mark.parametrize("state, listed", [("OPEN", "120\n"), ("CLOSED", "125\n")])
def test_cli_withholds_an_issue_blocked_by_a_github_issue_url_exactly_while_that_issue_is_open(fake_processes, state, listed, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        blocked_by(125, "https://github.com/ztrange/veri/issues/120"), dict(opted_in(120), state=state)])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, listed, "")


def test_cli_under_repo_never_reads_a_url_naming_another_repositorys_issue_as_a_blocker(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        blocked_by(131, "https://github.com/ztrange/veri-demo-node/issues/120"), opted_in(120)])

    answer = run_cli(solvable_issues, ["--repo", "ztrange/veri"], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "120\n131\n", "")


def test_cli_never_lists_an_issue_carrying_a_taken_label_even_with_the_opt_in_label_while_an_opt_in_only_issue_is_listed(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [
        labelled(200, "ready-for-agent", "taken:main"), labelled(210, "ready-for-agent", "taken:mu"), opted_in(220)])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "220\n", "")


def test_cli_never_lists_an_issue_labelled_parked_even_when_it_carries_the_opt_in_label(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [labelled(190, "ready-for-agent", "parked"), opted_in(200)])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "200\n", "")


def test_cli_never_lists_an_issue_labelled_draft_even_when_it_carries_the_opt_in_label(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    fixtures, cwd = cli_fixtures(tmp_path, fake_processes, [labelled(190, "ready-for-agent", "draft"), opted_in(200)])

    answer = run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd)

    assert answer == (0, "200\n", "")


def test_shim_header_comment_names_both_blocker_spellings():
    shim = (REPO_ROOT / "skills" / "tdd" / "scripts" / "solvable-issues.sh").read_text().splitlines()[1:]
    header = "\n".join(itertools.takewhile(lambda line: line.startswith("#"), shim))

    assert ("#<n>" in header, bool(re.search(r"https://github\.com/\S*/issues/", header))) == (True, True)


@pytest.fixture
def plant_claim():
    """plant_claim(main_tree, number, pid) writes .tdd/wt/<number>/.tdd/conductor.pid under main_tree."""
    def plant(main_tree, number, pid):
        lock = main_tree / ".tdd" / "wt" / str(number) / ".tdd" / "conductor.pid"
        lock.parent.mkdir(parents=True)
        lock.write_text("%d\n" % pid)
    return plant


@pytest.mark.parametrize("driver", ["", "REST", "gql"])
def test_cli_with_an_unknown_gh_driver_starts_no_process_prints_nothing_and_returns_2_with_one_stderr_line_naming_the_variable_and_value(fake_processes, driver, tmp_path, run_cli, monkeypatch, solvable_issues):
    started = no_process(fake_processes)

    code, out, err = run_cli(solvable_issues, [], env={"VERI_GH_DRIVER": driver}, cwd=tmp_path)

    assert (code, started, out, len(err.splitlines()), "VERI_GH_DRIVER" in err, "'%s'" % driver in err) == (2, [], "", 1, True, True)


@pytest.mark.parametrize("argv", [["--repo", "o/n", "--not-running", "extra"], ["--not-running", "--repo", "o/n", "extra"]])
def test_main_1875_refuses_an_unknown_extra_argument_beside_not_running_with_2_and_the_usage_line_alone_reading_no_issue(fake_processes, argv, monkeypatch, capsys, solvable_issues):
    started = no_process(fake_processes)

    code = solvable_issues.main(argv)

    out, err = capsys.readouterr()
    assert (code, started, out, err) == (2, [], "", USAGE)


def test_main_refuses_any_argument_but_repo_and_not_running_with_2_and_the_usage_line_alone_starting_no_process_bug_1909(fake_processes, monkeypatch, capsys, solvable_issues):
    started = no_process(fake_processes)

    for argv in (["foo"], ["1875"], ["--repo", "o/n", "--not-runing"], ["--repo=x"], ["--repo", "o/n", "--repo", "x/y"]):
        code = solvable_issues.main(argv)

        out, err = capsys.readouterr()
        assert (argv, code, started, out, err) == (argv, 2, [], "", USAGE)
