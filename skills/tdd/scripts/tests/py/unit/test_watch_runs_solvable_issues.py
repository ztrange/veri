"""In-process cases for veri/watch_runs.py: solvable_issues and live_conductors read in this process."""
import importlib
import json
import os

import pytest
from veri import paths
from watch_runs_support import real_conductor_processes  # noqa: F401


@pytest.fixture
def watch_runs():
    return importlib.import_module("veri.watch_runs")


def test_solvable_issues_selects_in_this_process_starting_no_solvable_issues_sh_and_leaves_running_issues_out(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    def issue(number, *labels):
        return {"number": number, "title": "issue %d" % number, "state": "OPEN", "author_association": "OWNER",
                "labels": [{"name": name} for name in ("ready-for-agent",) + labels], "body": ""}

    (tmp_path / "issues.json").write_text(json.dumps([issue(5), issue(7), issue(9, "priority")]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    conductor = "4242 python3 %s/veri/run_conductor.py 7\n" % paths.scripts_of(watch_runs.__file__)
    shell_starts = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, conductor, "")
        if os.path.basename(args[0]) == "solvable-issues.sh":
            shell_starts.append(args[1:])
            return (0, "9\n5\n", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    numbers = watch_runs.solvable_issues()

    assert (numbers, shell_starts) == (["9", "5"], [])


def test_solvable_issues_raises_queue_unreadable_with_empty_text_when_nothing_is_solvable(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "issues.json").write_text("[]")
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert str(raised.value) == ""


def test_solvable_issues_writes_nothing_to_stdout_or_stderr_when_it_answers_issues_and_skips_one_for_its_author(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    def issue(number, association):
        return {"number": number, "title": "issue %d" % number, "state": "OPEN", "author_association": association,
                "labels": [{"name": "ready-for-agent"}], "body": ""}

    (tmp_path / "issues.json").write_text(json.dumps([issue(5, "OWNER"), issue(7, "NONE")]))
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    numbers = watch_runs.solvable_issues()

    assert (numbers, capsys.readouterr()) == (["5"], ("", ""))


@pytest.mark.parametrize("name", ["VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"])
def test_solvable_issues_raises_queue_unreadable_naming_the_label_variable_that_is_set_but_empty(
        name, fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "issues.json").write_text("[]")
    (tmp_path / "prs.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for other in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(other, raising=False)
    monkeypatch.setenv(name, "")

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert str(raised.value) == "solvable-issues: %s is set but empty: name a label or leave it unset\n" % name


def test_solvable_issues_raises_queue_unreadable_saying_why_the_stack_branch_is_refused(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "issues.json").write_text("[]")
    (tmp_path / "prs.json").write_text("[]")
    (tmp_path / "CLAUDE.md").write_text("veri: stack branch: <name>\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    for name in ("VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert str(raised.value) == ("solvable-issues: %s: the line 'veri: stack branch: <name>' holds a placeholder,"
                                 " not a branch name\n" % (tmp_path / "CLAUDE.md"))


@pytest.mark.parametrize("words, kind", [
    ("gh: API rate limit exceeded for user ID 1 (HTTP 403)\n", "rate-limit"),
    ("gh: Server Error (HTTP 502)\n", "transient"),
    ("gh: Not Found (HTTP 404)\n", "refused"),
])
def test_solvable_issues_raises_queue_unreadable_carrying_ghs_words_when_the_open_issues_read_is_refused(
        words, kind, capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if line.startswith("gh api repos/{owner}/{repo}/issues?state=open"):
            return (1, "", words)
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value), raised.value.kind, capsys.readouterr()) == (words, kind, ("", ""))


def test_solvable_issues_raises_queue_unreadable_carrying_ghs_words_when_the_open_pull_requests_read_is_refused(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    words = "gh: Server Error (HTTP 502)\n"

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/issues?state=open"):
            return (0, "HTTP/2.0 200 OK\n\n[]" if "-i" in args else "[]", "")
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/pulls?state=open"):
            return (1, "", words)
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value), capsys.readouterr()) == (words, ("", ""))


def test_solvable_issues_raises_queue_unreadable_carrying_ghs_words_when_the_merged_pull_requests_read_is_refused(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / "CLAUDE.md").write_text("veri: stack branch: stack\n")
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    words = "gh: Server Error (HTTP 502)\n"

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if line.startswith("git check-ref-format --branch"):
            return (0, "stack\n", "")
        if line.startswith(("git symbolic-ref", "git ls-remote --symref")):
            return (0, "origin/trunk\n" if args[1] == "symbolic-ref" else "ref: refs/heads/trunk\tHEAD\n", "")
        if "--base" in args or "state=closed&base=stack" in args[-1]:
            return (1, "", words)
        if args[:2] == ["gh", "api"] and args[-1].startswith(("repos/{owner}/{repo}/issues?state=open",
                                                              "repos/{owner}/{repo}/pulls?state=open")):
            return (0, "HTTP/2.0 200 OK\n\n[]" if "-i" in args else "[]", "")
        if args[:3] == ["gh", "pr", "list"]:
            return (0, "[]", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value), capsys.readouterr()) == (words, ("", ""))


def test_solvable_issues_raises_queue_unreadable_when_the_open_issues_listing_is_not_json(
        capsys, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    page = "<html>Bad Gateway</html>\n"

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"] and args[-1].startswith(("repos/{owner}/{repo}/issues?state=open",
                                                              "repos/{owner}/{repo}/pulls?state=open")):
            return (0, "HTTP/2.0 200 OK\n\n" + page if "-i" in args else page, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    with pytest.raises(watch_runs.QueueUnreadable) as raised:
        watch_runs.solvable_issues()

    assert (str(raised.value).startswith("solvable-issues.sh: JSONDecodeError: "), capsys.readouterr()) == (
        True, ("", ""))


def test_live_conductors_answers_a_running_runs_issue_and_makes_no_gh_call_with_veri_label_set(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "5" / ".tdd" / "conductor.pid").write_text("%d\n" % os.getpid())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_LABEL", "agent-ok")
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    gh_calls = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[0] == "gh":
            gh_calls.append(line)
            return (0, "[]", "")
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "git" and "symbolic-ref" in args:
            return (0, "tdd/5-slug\n", "")
        if args[0] == "ps":
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=answer)

    live = watch_runs.live_conductors()

    assert (live, gh_calls) == (["5"], [])


def test_solvable_issues_second_read_of_an_unchanged_queue_sends_each_lists_tag_and_answers_the_same_over_304s_6315(
        fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(watch_runs.github, "_TAGGED", {})
    issues = [{"number": number, "title": "issue %d" % number, "state": "open", "author_association": "OWNER",
               "labels": [{"name": "ready-for-agent"}], "body": ""} for number in (5, 7)]
    pulls = [{"number": 9, "state": "open", "draft": False, "body": "Closes #7",
              "head": {"ref": "other", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]
    lists = {"repos/{owner}/{repo}/issues?": ('W/"issues"', json.dumps(issues)),
             "repos/{owner}/{repo}/pulls?": ('W/"pulls"', json.dumps(pulls))}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"]:
            for prefix, (tag, body) in lists.items():
                if args[-1].startswith(prefix):
                    head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % tag
                    if "If-None-Match: " + tag in args:
                        reads.append((prefix, 304))
                        return (1, head % "304 Not Modified", "gh: HTTP 304\n")
                    reads.append((prefix, 200))
                    return (0, (head % "200 OK" if "-i" in args else "") + body, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = watch_runs.solvable_issues()
    second = watch_runs.solvable_issues()

    issues_list, pulls_list = lists
    assert (first, second, reads) == (
        ["5"], ["5"], [(issues_list, 200), (pulls_list, 200), (issues_list, 304), (pulls_list, 304)])


@pytest.mark.parametrize("change, before, after", [
    ("opened", ["5"], ["5", "6"]),
    ("closed", ["5", "6"], ["5"]),
    ("relabelled", ["5", "6"], ["6", "5"]),
])
def test_solvable_issues_second_read_sees_a_change_to_the_open_issues_over_a_200_beside_a_304_for_the_pulls_6315(
        change, before, after, fake_processes, monkeypatch, tmp_path, watch_runs):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER", "VERI_LABEL", "VERI_PRIORITY_LABEL", "VERI_AUTHOR_LABEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(watch_runs.github, "_TAGGED", {})

    def issue(number, *labels):
        return {"number": number, "title": "issue %d" % number, "state": "open", "author_association": "OWNER",
                "labels": [{"name": name} for name in ("ready-for-agent", *labels)], "body": ""}

    pulls = [{"number": 9, "state": "open", "draft": False, "body": "Closes #7",
              "head": {"ref": "other", "repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}]
    all_three = [issue(5), issue(6), issue(7)]
    first_issues, second_issues = {
        "opened": ([issue(5), issue(7)], all_three),
        "closed": (all_three, [issue(5), issue(7)]),
        "relabelled": (all_three, [issue(5), issue(6, "priority"), issue(7)]),
    }[change]
    issues_list, pulls_list = "repos/{owner}/{repo}/issues?", "repos/{owner}/{repo}/pulls?"
    lists = {issues_list: ('W/"first"', json.dumps(first_issues)), pulls_list: ('W/"pulls"', json.dumps(pulls))}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if args[0] == "ps":
            return (0, "", "")
        if args[:2] == ["gh", "api"]:
            for prefix, (tag, body) in lists.items():
                if args[-1].startswith(prefix):
                    head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % tag
                    if "If-None-Match: " + tag in args:
                        reads.append((prefix, 304))
                        return (1, head % "304 Not Modified", "gh: HTTP 304\n")
                    reads.append((prefix, 200))
                    return (0, (head % "200 OK" if "-i" in args else "") + body, "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = watch_runs.solvable_issues()
    lists[issues_list] = ('W/"second"', json.dumps(second_issues))
    second = watch_runs.solvable_issues()

    assert (first, second, reads) == (
        before, after, [(issues_list, 200), (pulls_list, 200), (issues_list, 200), (pulls_list, 304)])
