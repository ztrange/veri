"""In-process cases for veri/pointer_comment.py, the module pointer-comment.sh is a shim over."""
import importlib
import json
import re

import pytest

from gh_login import new_process

HEADING = "### 📍 Run state"
LOGIN = "veri-bot"


class FakeIssue:
    """GitHub as `gh api` sees it for one issue: its comments, the pull requests on the run's branch, and a switch that
    makes every gh call fail. Answers git's branch read, and `hostname` so a case can see it is never published."""

    def __init__(self, fake_processes, comments=(), pulls=(), branch="tdd/7-pointer", host="box", labels=(), extra=None):
        self.comments = [{"id": 100 + i, "body": body if isinstance(body, str) else body[0],
                          "user": {"login": LOGIN if isinstance(body, str) else body[1]}} for i, body in enumerate(comments)]
        self.pulls = list(pulls)
        self.labels = set(labels)
        self.fail = False
        self.fail_comments = False
        self.fake = fake_processes.answers({
            "gh": self.gh,
            "git rev-parse --abbrev-ref HEAD": (0, branch + "\n", ""),
            "hostname": (0, host + "\n", ""),
            **(extra or {}),
        })

    def bodies(self):
        return [c["body"] for c in self.comments if c["body"].startswith(HEADING)]

    def gh(self, line, **kwargs):
        argv = [str(a) for a in self.fake.argvs[-1]]
        if self.fail:
            return 1, "", "gh: Server Error (HTTP 502)\nsecond line of gh's words\n"
        if argv[2:] == ["user"]:
            return 0, json.dumps({"login": LOGIN}), ""
        method = argv[argv.index("-X") + 1] if "-X" in argv else "GET"
        path = next(a for a in argv[2:] if a.startswith("repos/"))
        body = next((a[len("body="):] for a in argv if a.startswith("body=")), None)
        if "/comments" in path and getattr(self, "garbled_comments", False):
            return 0, "<html>not JSON</html>", ""
        if "/comments" in path and self.fail_comments:
            return 1, "", "gh: Server Error (HTTP 502)\nsecond line of gh's words\n"
        if path.endswith("/labels") and method == "GET":
            return 0, json.dumps([{"name": name} for name in sorted(self.labels)]), ""
        if "/labels" in path:
            label = next((a.partition("=")[2] for a in argv if a.startswith("labels[]=")), None)
            if method == "DELETE":
                self.labels.discard(path.rpartition("/labels/")[2])
            elif label:
                self.labels.add(label)
            return 0, "{}", ""
        if method == "GET":
            page = int(path.rpartition("page=")[2]) if "&page=" in path else 1
            items = self.pulls if "/pulls" in path else self.comments
            return 0, json.dumps(items if page == 1 else []), ""
        if method == "POST" and path.endswith("/comments"):
            self.comments.append({"id": 100 + len(self.comments), "body": body, "user": {"login": LOGIN}})
            return 0, json.dumps(self.comments[-1]), ""
        if method == "PATCH" and "/issues/comments/" in path:
            wanted = int(path.rpartition("/")[2])
            for comment in self.comments:
                if comment["id"] == wanted:
                    comment["body"] = body
            return 0, "{}", ""
        raise AssertionError("unexpected gh call: %s" % argv)


def test_a_comment_headed_like_the_pointer_by_someone_else_is_never_edited_the_pointer_is_posted_beside_it(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    human = HEADING + "\n\nmy own notes"
    issue = FakeIssue(fake_processes, comments=[(human, "a-human")])

    _module().main(["7"])
    _module().main(["7"])

    ours = [c["body"] for c in issue.comments if c["user"]["login"] == LOGIN]
    assert (issue.comments[0]["body"], len(ours), ours[0].startswith(HEADING)) == (human, 1, True)


def test_a_step_whose_refactor_is_still_pending_is_the_current_step_not_a_done_one(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] one\n- [x] two ⟂ refactor pending\n- [ ] three\n")

    _module().main(["7"])

    assert "Step: 2/3" in issue.bodies()[0].splitlines()


def test_the_comment_carries_a_session_line_naming_claude_code_session_id_when_it_is_set(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sess-abc123")
    issue = FakeIssue(fake_processes)

    _module().main(["7"])

    assert "session: sess-abc123" in issue.bodies()[0].splitlines()


def test_a_second_write_under_a_different_session_id_edits_in_place_leaving_one_session_line_naming_the_new_id(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes)

    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sess-old")
    _module().main(["7"])
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sess-new")
    _module().main(["7"])

    lines = [x for x in issue.bodies()[0].splitlines() if x.startswith("session:")]
    assert (len(issue.bodies()), lines) == (1, ["session: sess-new"])


@pytest.mark.parametrize("value", [None, ""])
def test_the_comment_carries_no_session_line_when_claude_code_session_id_is_unset_or_empty(tmp_path, monkeypatch, fake_processes, value):
    monkeypatch.chdir(tmp_path)
    if value is None:
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", value)
    issue = FakeIssue(fake_processes)

    _module().main(["7"])

    assert not [x for x in issue.bodies()[0].splitlines() if x.startswith("session:")]


def test_6802_in_a_cloud_session_the_claims_comment_names_the_remote_session_id_not_claude_code_session_id(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "ad6a93c1-c9af-40c8-be13-b3eaf6260823")
    monkeypatch.setenv("CLAUDE_CODE_REMOTE_SESSION_ID", "cse_6802remote")
    issue = FakeIssue(fake_processes, labels=["ready-for-agent"])

    code = importlib.import_module("veri.unlabel_issue").main(["7"])

    lines = [x for x in issue.bodies()[0].splitlines() if x.startswith("session:")]
    assert (code, lines) == (0, ["session: cse_6802remote"])


def test_6802_inside_a_conductor_the_comment_names_veri_dev_session_not_the_conductors_claude_code_session_id(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setenv("VERI_DEV_SESSION", "cse_6802dev")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "ad6a93c1-c9af-40c8-be13-b3eaf6260823")
    monkeypatch.delenv("CLAUDE_CODE_REMOTE_SESSION_ID", raising=False)
    issue = FakeIssue(fake_processes)

    code = _module().main(["7"])

    lines = [x for x in issue.bodies()[0].splitlines() if x.startswith("session:")]
    assert (code, lines) == (0, ["session: cse_6802dev"])


def test_6802_in_a_cloud_session_its_own_remote_session_id_wins_over_an_inherited_veri_dev_session(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_DEV_SESSION", "cse_6802inherited")
    monkeypatch.setenv("CLAUDE_CODE_REMOTE_SESSION_ID", "cse_6802own")
    issue = FakeIssue(fake_processes)

    code = _module().main(["7"])

    lines = [x for x in issue.bodies()[0].splitlines() if x.startswith("session:")]
    assert (code, lines) == (0, ["session: cse_6802own"])


def test_6802_naming_a_new_session_redacts_the_local_paths_the_edited_comment_body_held(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE_SESSION_ID", "cse_6802resumed")
    held = "\n".join([HEADING, "", "session: cse_6802dead", "Worktree: %s/notes.txt" % tmp_path,
                      "Resume: /home/someone-else/veri/run-conductor.sh 7", ""])
    issue = FakeIssue(fake_processes, comments=[held])

    _module().name_session("7")

    assert issue.bodies()[0].split("\n") == [HEADING, "", "session: cse_6802resumed", "Worktree: <repo>/notes.txt",
                                             "Resume: <path>/run-conductor.sh 7", ""]


def test_6802_naming_a_new_session_rewrites_only_the_first_of_two_held_run_state_comments(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE_SESSION_ID", "cse_6802resumed")
    first = HEADING + "\n\nsession: cse_6802dead\n"
    second = HEADING + "\n\nsession: cse_6802older\n"
    issue = FakeIssue(fake_processes, comments=[first, second])

    _module().name_session("7")

    assert issue.bodies() == [HEADING + "\n\nsession: cse_6802resumed\n", second]


def test_veri_machine_name_is_a_tunable_parsed_as_text_with_an_empty_default():
    tunables = importlib.import_module("veri.tunables")
    entry = tunables.TUNABLES.get("VERI_MACHINE_NAME")

    assert (entry is not None and entry.parse is tunables.text, entry and entry.default) == (True, "")


def test_the_comment_states_the_machine_as_veri_machine_name_else_unnamed_machine_never_the_host_name(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes, host="studio")
    stated = {}
    for case, value in (("named", "lab-1"), ("empty", ""), ("unset", None)):
        if value is None:
            monkeypatch.delenv("VERI_MACHINE_NAME", raising=False)
        else:
            monkeypatch.setenv("VERI_MACHINE_NAME", value)
        _module().main(["7"])
        stated[case] = next(line for line in issue.bodies()[0].splitlines() if line.startswith("Machine:"))

    assert (stated, any("studio" in body for body in issue.bodies())) == (
        {"named": "Machine: lab-1", "empty": "Machine: unnamed machine", "unset": "Machine: unnamed machine"}, False)


def test_after_push_stamps_the_issue_the_run_branch_names_and_writes_nothing_on_another_branch(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    run = FakeIssue(fake_processes, branch="tdd/7-pointer")
    _module().after_push()
    stamped = [line for line in run.bodies()[0].splitlines() if line.startswith("Last push: ")]
    resumed = [line for line in run.bodies()[0].splitlines() if line.startswith("Resume: ")]
    numbered = {number for argv in run.fake.argvs for a in argv for number in re.findall(r"/issues/(\d+)/comments", str(a))}
    other = FakeIssue(fake_processes, branch="main")
    _module().after_push()

    assert (len(stamped), stamped[0] != "Last push: none", other.comments, numbered, resumed) == (
        1, True, [], {"7"}, ["Resume: $S/run-conductor.sh 7"])


def test_a_gh_failure_writing_the_comment_is_one_stderr_line_naming_the_issue_and_the_callers_keep_their_exit_codes(tmp_path, monkeypatch, capsys, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PUSH_RETRIES", "0")
    issue = FakeIssue(fake_processes, labels=["ready-for-agent"], extra={"git push": (0, "", "")})
    issue.fail_comments = True
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "after_push", lambda: None)
    said = {}
    for name, call in (("pointer", lambda: _module().main(["7"])),
                       ("unlabel", lambda: importlib.import_module("veri.unlabel_issue").main(["7"])),
                       ("push", lambda: importlib.import_module("veri.push_branch").main([]))):
        code = call()
        said[name] = (code, capsys.readouterr().err.splitlines())

    one_line = {name: (code, len(lines), "#7" in "".join(lines)) for name, (code, lines) in said.items()}
    assert one_line == {"pointer": (2, 1, True), "unlabel": (0, 1, True), "push": (0, 1, True)}


def test_a_malformed_gh_answer_writing_the_comment_after_the_claim_is_one_stderr_line_and_unlabel_issue_still_exits_0(
        tmp_path, monkeypatch, capsys, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes, labels=["ready-for-agent"])
    issue.garbled_comments = True

    code = importlib.import_module("veri.unlabel_issue").main(["7"])

    err = capsys.readouterr().err.splitlines()
    assert (code, len(err), "#7" in "".join(err), "taken:main" in issue.labels) == (0, 1, True, True)


def _module():
    return importlib.import_module("veri.pointer_comment")


def test_two_calls_leave_exactly_one_run_state_comment_posted_then_edited_in_place(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes, comments=["an unrelated comment"])

    first = _module().main(["7"])
    posted = issue.bodies()
    before = len(issue.fake.argvs)
    second = _module().main(["7"])

    edited = [str(a) for argv in issue.fake.argvs[before:] if "PATCH" in map(str, argv)
              for a in argv if str(a).startswith("repos/")]
    assert (first, len(posted), second, len(issue.bodies()), len(issue.comments)) == (0, 1, 0, 1, 2)
    assert edited == ["repos/{owner}/{repo}/issues/comments/101"]


def test_the_comment_states_the_branch_the_pr_url_or_none_and_the_resume_command(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    url = "https://github.com/o/r/pull/9"
    with_pr = FakeIssue(fake_processes, pulls=[{"number": 9, "html_url": url, "head": {"ref": "tdd/7-pointer"}}])
    _module().main(["7"])
    stated = with_pr.bodies()[0].splitlines()
    without = FakeIssue(fake_processes)
    _module().main(["7"])
    bare = without.bodies()[0].splitlines()
    listed = [str(a) for argv in with_pr.fake.argvs for a in argv if "/pulls?" in str(a)]

    assert ("Branch: tdd/7-pointer" in stated, "PR: " + url in stated, "PR: none" in bare,
            "Resume: $S/run-conductor.sh 7" in stated) == (True, True, True, True)
    assert [path for path in listed if not path.endswith("&page=2")] == [
        "repos/{owner}/{repo}/pulls?state=all&per_page=100&head={owner}:tdd/7-pointer&page=1"]


def test_the_comment_states_the_current_step_as_k_of_n_and_the_phase_of_the_issues_last_event_naming_one(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes)
    _module().main(["7"])
    bare = issue.bodies()[0].splitlines()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] one\n- [ ] two\n- [ ] three\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in [
        {"issue": "7", "phase": "green", "event": "leaf-start"},
        {"issue": "7", "phase": "red", "event": "leaf-start"},
        {"issue": "8", "phase": "refactor", "event": "leaf-start"},
        {"issue": "7", "phase": "", "event": "step-start"},
    ]))
    _module().main(["7"])
    stated = issue.bodies()[0].splitlines()

    assert ("Step: none" in bare, "Phase: none" in bare, "Step: 2/3" in stated, "Phase: red" in stated) == (
        True, True, True, True)


def test_the_comment_states_a_push_time_with_its_offset_and_a_write_with_no_push_keeps_the_last_one(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes)
    module = _module()
    module.main(["7"])
    never = issue.bodies()[0].splitlines()
    module.write("7", pushed_at=module.now())
    pushed = next(line for line in issue.bodies()[0].splitlines() if line.startswith("Last push: "))
    module.main(["7"])
    kept = issue.bodies()[0].splitlines()

    assert ("Last push: none" in never, bool(re.fullmatch(r"Last push: \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", pushed)),
            pushed in kept) == (True, True, True)


def test_6314_the_push_after_one_that_edited_the_comment_makes_two_gh_calls_the_pulls_read_and_that_comments_edit(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    issue = FakeIssue(fake_processes, comments=[HEADING + "\n\nan earlier run state"])
    _module().after_push()
    before = len(issue.fake.argvs)

    _module().after_push()

    calls = []
    for argv in ([str(a) for a in raw] for raw in issue.fake.argvs[before:]):
        if argv[0] == "gh":
            calls.append((argv[argv.index("-X") + 1] if "-X" in argv else "GET",
                          next(a for a in argv[2:] if a == "user" or a.startswith("repos/"))))
    assert calls == [
        ("GET", "repos/{owner}/{repo}/pulls?state=all&per_page=100&head={owner}:tdd/7-pointer&page=1"),
        ("PATCH", "repos/{owner}/{repo}/issues/comments/100"),
    ]


def test_6314_the_push_after_one_that_posted_the_first_comment_makes_two_gh_calls_the_pulls_read_and_that_comments_edit(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    issue = FakeIssue(fake_processes)
    _module().after_push()
    before = len(issue.fake.argvs)

    _module().after_push()

    calls = []
    for argv in ([str(a) for a in raw] for raw in issue.fake.argvs[before:]):
        if argv[0] == "gh":
            calls.append((argv[argv.index("-X") + 1] if "-X" in argv else "GET",
                          next(a for a in argv[2:] if a == "user" or a.startswith("repos/"))))
    assert calls == [
        ("GET", "repos/{owner}/{repo}/pulls?state=all&per_page=100&head={owner}:tdd/7-pointer&page=1"),
        ("PATCH", "repos/{owner}/{repo}/issues/comments/100"),
    ]


def test_6314_a_write_in_a_directory_without_tdd_creates_none_and_returns_0_with_the_comment_written(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    issue = FakeIssue(fake_processes, comments=[HEADING + "\n\nan earlier run state"])

    code = _module().write("7", pushed_at="2001-02-03T04:05:06+00:00")

    written = "Last push: 2001-02-03T04:05:06+00:00" in issue.bodies()[0].splitlines()
    assert (code, written, len(issue.comments), (tmp_path / ".tdd").exists()) == (0, True, 1, False)


def test_6314_a_write_not_after_a_push_keeps_the_second_pushs_time_once_the_comment_is_remembered(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    issue = FakeIssue(fake_processes, comments=[HEADING + "\n\nan earlier run state"])
    module = _module()
    module.write("7", pushed_at="2001-02-03T04:05:06+00:00")
    module.write("7", pushed_at="2002-03-04T05:06:07+00:00")

    code = module.main(["7"])

    stated = [line for line in issue.bodies()[0].splitlines() if line.startswith("Last push: ")]
    assert (code, stated) == (0, ["Last push: 2002-03-04T05:06:07+00:00"])


class FakeIssues(FakeIssue):
    """FakeIssue for several issues: each keeps its own comments, and an edit reaches a comment by its id alone."""

    def __init__(self, fake_processes, comments):
        super().__init__(fake_processes)
        self.of = {issue: [{"id": int(issue) * 1000, "body": body, "user": {"login": LOGIN}} for body in bodies]
                   for issue, bodies in comments.items()}

    def gh(self, line, **kwargs):
        argv = [str(a) for a in self.fake.argvs[-1]]
        named = re.search(r"/issues/(\d+)/comments", " ".join(argv))
        edited = re.search(r"/issues/comments/(\d+)", " ".join(argv))
        if named and "POST" in argv:
            body = next(a[len("body="):] for a in argv if a.startswith("body="))
            held = self.of[named[1]]
            held.append({"id": int(named[1]) * 1000 + len(held), "body": body, "user": {"login": LOGIN}})
            return 0, "{}", ""
        if named:
            self.comments = self.of[named[1]]
        elif edited:
            self.comments = next(held for held in self.of.values() if any(c["id"] == int(edited[1]) for c in held))
        return super().gh(line, **kwargs)


def test_6314_a_push_for_issue_8_after_one_for_issue_7_leaves_7s_comment_as_it_was_and_gives_8_its_own(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    issues = FakeIssues(fake_processes, {"7": [HEADING + "\n\nan earlier run state"], "8": []})
    module = _module()
    module.write("7", pushed_at="2001-02-03T04:05:06+00:00")
    sevens = [c["body"] for c in issues.of["7"]]

    module.write("8", pushed_at="2002-03-04T05:06:07+00:00")

    eights = [c["body"].splitlines() for c in issues.of["8"]]
    assert ([c["body"] for c in issues.of["7"]],
            ["Resume: $S/run-conductor.sh 8" in lines for lines in eights]) == (sevens, [True])


class FakeIssueGarblingPosts(FakeIssue):
    """FakeIssue whose answer to a post is not JSON, though the comment is created."""

    def gh(self, line, **kwargs):
        answer = super().gh(line, **kwargs)
        return (0, "<html>not JSON</html>", "") if "POST" in [str(a) for a in self.fake.argvs[-1]] else answer


def test_6314_a_post_answered_with_no_json_returns_0_and_the_next_push_edits_that_comment_leaving_one(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    issue = FakeIssueGarblingPosts(fake_processes)
    module = _module()

    first = module.write("7", pushed_at="2001-02-03T04:05:06+00:00")
    second = module.write("7", pushed_at="2002-03-04T05:06:07+00:00")

    stated = [line for body in issue.bodies() for line in body.splitlines() if line.startswith("Last push: ")]
    assert (first, second, stated) == (0, 0, ["Last push: 2002-03-04T05:06:07+00:00"])


class FakeIssueWithDeletions(FakeIssue):
    """FakeIssue whose edit of a comment that is gone fails with HTTP 404, and whose new comments never take an id an
    earlier one had."""

    next_id = 500

    def new_id(self):
        self.next_id += 1
        return self.next_id

    def gh(self, line, **kwargs):
        argv = [str(a) for a in self.fake.argvs[-1]]
        edited = re.search(r"/issues/comments/(\d+)", " ".join(argv))
        if edited and int(edited[1]) not in [c["id"] for c in self.comments]:
            return 1, "", "gh: Not Found (HTTP 404)\n"
        answer = super().gh(line, **kwargs)
        if "POST" not in argv:
            return answer
        self.comments[-1]["id"] = self.new_id()
        return 0, json.dumps(self.comments[-1]), ""


@pytest.mark.parametrize("posted_since", [False, True], ids=["deleted", "another-machine-posted-since"])
def test_6314_a_push_whose_remembered_comment_is_gone_returns_0_with_exactly_one_pointer_comment(
        tmp_path, monkeypatch, fake_processes, posted_since):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    issue = FakeIssueWithDeletions(fake_processes)
    module = _module()
    module.write("7", pushed_at="2001-02-03T04:05:06+00:00")
    issue.comments.clear()
    if posted_since:
        issue.comments.append({"id": issue.new_id(), "body": HEADING + "\n\nLast push: none\n", "user": {"login": LOGIN}})
    theirs = [c["id"] for c in issue.comments]

    code = module.write("7", pushed_at="2002-03-04T05:06:07+00:00")

    ids = [c["id"] for c in issue.comments]
    stated = [line for body in issue.bodies() for line in body.splitlines() if line.startswith("Last push: ")]
    assert (code, len(ids), stated) == (0, 1, ["Last push: 2002-03-04T05:06:07+00:00"])
    assert ids == theirs or not posted_since


class FakeIssueRefusingEdits(FakeIssue):
    """FakeIssue whose edit fails with HTTP 502 once `refusing` is set, every other call answered."""

    refusing = False

    def gh(self, line, **kwargs):
        if self.refusing and "PATCH" in [str(a) for a in self.fake.argvs[-1]]:
            return 1, "", "gh: Server Error (HTTP 502)\n"
        return super().gh(line, **kwargs)


def test_6314_a_remembered_comments_edit_refused_with_502_returns_2_naming_the_issue_and_reads_and_posts_no_comment(
        tmp_path, monkeypatch, capsys, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    issue = FakeIssueRefusingEdits(fake_processes)
    module = _module()
    module.write("7", pushed_at="2001-02-03T04:05:06+00:00")
    capsys.readouterr()
    before = len(issue.fake.argvs)
    issue.refusing = True

    code = module.write("7", pushed_at="2002-03-04T05:06:07+00:00")

    err = capsys.readouterr().err.splitlines()
    calls = [[str(a) for a in argv] for argv in issue.fake.argvs[before:]]
    followed = [argv for argv in calls if argv[0] == "gh" and any("/issues/7/comments" in a for a in argv)]
    assert (code, len(err), "#7" in "".join(err), followed) == (2, 1, True, [])


def test_6334_after_a_pushs_records_read_the_login_a_write_in_the_same_run_finds_its_comment_by_it_asking_no_more(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    issue = FakeIssue(fake_processes, comments=[HEADING + "\n\nan earlier run state",
                                                "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7"], extra={
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })
    importlib.import_module("veri.run_records").after_push()
    new_process()

    code = _module().write("7")

    calls = [[str(a) for a in argv] for argv in issue.fake.argvs]
    asked = [argv for argv in calls if argv[0] == "gh" and argv[2:] == ["user"]]
    edited = [a for argv in calls if "PATCH" in argv for a in argv if a.startswith("repos/")]
    assert (code, len(asked), edited, len(issue.comments)) == (0, 1, ["repos/{owner}/{repo}/issues/comments/100"], 2)
