"""In-process cases for the report veri/parallel_conductors.py prints, one line per issue, and its exit code."""
import importlib
import json
import os
import subprocess
import traceback

import pytest

from parallel_conductors_support import _boundaries, _event_log, _gh_and_work


@pytest.fixture
def parallel_conductors():
    return importlib.import_module("veri.parallel_conductors")


def selection_asked(args):
    """Whether the gh command <args> is the solvable selection's own listing, which the shim on PATH answers."""
    fields = args[args.index("--json") + 1] if "--json" in args else ""
    return fields in ("number,title,labels,body,state", "body,state,headRefName,isDraft,isCrossRepository") or (
        args[1:2] == ["api"] and "&page=" not in args[2])


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_report_prints_one_line_per_issue_in_launch_order_killed_ahead_of_any_pr_parked_never_then_the_first_open_pr_closing_it_done_or_bailed(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.setenv("VERI_RUN_TIMEOUT", "60")
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #21", "isDraft": False, "url": "https://github.com/o/r/pull/121"},
        {"isCrossRepository": False, "body": "Closes #3", "isDraft": False, "url": "https://github.com/o/r/pull/103"},
        {"isCrossRepository": False, "body": "Fixes the thing.\n\nCloses #14", "isDraft": False, "url": "https://github.com/o/r/pull/114"},
        {"isCrossRepository": False, "body": "Closes #5", "draft": False, "html_url": "https://github.com/o/r/pull/105"},
        {"isCrossRepository": False, "body": "Closes #6", "isDraft": False},
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": True, "url": "https://github.com/o/r/pull/107"},
        {"isCrossRepository": False, "body": "Closes #8", "draft": True, "html_url": "https://github.com/o/r/pull/108"},
        {"isCrossRepository": False, "body": "Closes #9", "isDraft": True, "url": "https://github.com/o/r/pull/109"},
        {"isCrossRepository": False, "body": "closes #10 and Closes #100", "isDraft": False, "url": "https://github.com/o/r/pull/110"},
        {"isCrossRepository": False, "body": None, "isDraft": False, "url": "https://github.com/o/r/pull/1"},
        {"isCrossRepository": False, "body": "Closes #110 and Closes #11", "isDraft": False, "draft": True,
         "html_url": "https://github.com/o/r/pull/111", "url": "https://api.github.com/o/r/pulls/111"},
        {"isCrossRepository": False, "body": "Closes #11", "isDraft": False, "url": "https://github.com/o/r/pull/211"},
        {"isCrossRepository": False, "body": "Closes #12", "isDraft": True, "url": "https://github.com/o/r/pull/112"},
    ]))
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd" / "parked").mkdir(parents=True)
    (work / ".tdd" / "parked" / "3.md").write_text("parked\n")
    events = {"7": '{"event": "red"}\n{"event": "bail", "why": "stuck"}\n',
              "8": '{"event": "bail", "why": "stuck"}\n{"event": "resume"}\n',
              "9": '{"event":"bail"}\n{"event":"resume"}\n'}
    for n, text in events.items():
        (work / ".tdd" / "wt" / n / ".tdd").mkdir(parents=True)
        (work / ".tdd" / "wt" / n / ".tdd" / "events.jsonl").write_text(text)
    monkeypatch.chdir(work)
    order = ["21", "3", "5", "6", "7", "8", "9", "10", "11", "12", "14"]
    numbers = []

    def on_launch(sup):
        n = sup.args[-1]
        numbers.append(n)
        (work / ".tdd" / ("conductor-%s.log" % n)).write_bytes(b"")
        sup.exit(2 if n == "21" else 0)

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None, solvable=(0, "\n".join(order) + "\n", (21,)))

    parallel_conductors.main(["--continue-on-bail"])
    out, _ = capsys.readouterr()

    assert numbers == order
    assert [line for line in out.splitlines() if line.startswith("#")] == [
        "#21 — killed after 60s",
        "#5 — done https://github.com/o/r/pull/105",
        "#6 — done ",
        "#7 — bailed https://github.com/o/r/pull/107",
        "#11 — done https://github.com/o/r/pull/111",
        "#14 — done https://github.com/o/r/pull/114",
    ]


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_cli_reports_a_ready_pr_done_a_draft_ending_in_a_bail_bailed_a_draft_not_ending_in_one_never_bailed_and_a_supervisor_exit_2_killed_one_line_each_in_launch_order_then_what_stopped_the_loop(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": False, "url": "https://example.test/pull/7"},
        {"isCrossRepository": False, "body": "Closes #8", "isDraft": True, "url": "https://example.test/pull/8"},
        {"isCrossRepository": False, "body": "Closes #9", "isDraft": True, "url": "https://example.test/pull/9"},
    ]))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    events = {"8": '{"event": "launch"}\n{"event": "bail"}\n',
              "9": '{"event": "bail"}\n{"event": "launch"}\n'}
    for n, text in events.items():
        _event_log(work, n, text)

    def on_launch(sup):
        sup.exit(2 if sup.args[-1] == "10" else 0)

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None, solvable=(0, "7\n8\n9\n10\n"))

    code, out, err = run_cli(parallel_conductors, ["--continue-on-bail"], cwd=work,
                             env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert out.splitlines() == [
        "#7 — done https://example.test/pull/7",
        "#8 — bailed https://example.test/pull/8",
        "#9 — bailed https://example.test/pull/9",
        "#10 — killed after 60s",
        "stopped: nothing solvable",
    ]
    assert code == 1


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_finished_run_ending_in_a_standing_done_mark_whose_pr_is_still_a_draft_is_reported_done_2009(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": True, "url": "https://example.test/pull/7"},
    ]))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    _event_log(work, "7", '{"event": "launch", "issue": 7}\n{"event": "done", "issue": 7}\n')

    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "7\n"))

    code, out, err = run_cli(parallel_conductors, [], cwd=work,
                             env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert out.splitlines()[0] == "#7 — done https://example.test/pull/7"


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_finished_run_ending_in_a_standing_bail_mark_whose_pr_is_ready_for_review_is_reported_bailed_2009(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": False, "url": "https://example.test/pull/7"},
    ]))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    _event_log(work, "7", '{"event":"launch","issue":7}\n{"event":"bail","issue":7}\n')

    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "7\n"))

    code, out, err = run_cli(parallel_conductors, [], cwd=work,
                             env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert (code, out.splitlines()[0]) == (1, "#7 — bailed https://example.test/pull/7")


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_report_over_a_run_whose_events_log_holds_one_non_utf_8_byte_prints_that_run_s_line_and_exits_0_2035(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": False, "url": "https://example.test/pull/7"},
    ]))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    _event_log(work, "7", "")
    (work / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl").write_bytes(
        b'{"event":"launch","issue":7}\n{"event":"done","why":"cut \xff off"}\n')

    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "7\n"))

    code, out, err = run_cli(parallel_conductors, [], cwd=work,
                             env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert (out.splitlines()[0], code) == ("#7 — done https://example.test/pull/7", 0)


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_exit_code_the_parked_file_and_a_missing_pr_each_answer_beside_a_standing_mark_2009(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": False, "url": "https://example.test/pull/7"},
        {"isCrossRepository": False, "body": "Closes #8", "isDraft": True, "url": "https://example.test/pull/8"},
    ]))
    work = tmp_path / "repo"
    (work / ".tdd" / "parked").mkdir(parents=True)
    (work / ".tdd" / "parked" / "8.md").write_text("parked\n")
    _event_log(work, "7", '{"event": "launch", "issue": 7}\n{"event": "done", "issue": 7}\n')
    _event_log(work, "8", '{"event": "launch", "issue": 8}\n{"event": "bail", "issue": 8}\n')
    _event_log(work, "9", '{"event": "launch", "issue": 9}\n{"event": "bail", "issue": 9}\n')

    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(2 if sup.args[-1] == "7" else 0),
                lambda supervisors: None, solvable=(0, "7\n8\n9\n"))

    code, out, err = run_cli(parallel_conductors, ["--continue-on-bail"], cwd=work,
                             env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert [line for line in out.splitlines() if line.startswith("#")] == ["#7 — killed after 60s"]


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_open_pr_list_is_read_through_gh_json_a_no_answer_at_the_report_returns_2_unwritten_at_a_finish_it_decides_over_the_pages_read_and_a_non_json_list_is_survived_as_bash_survives_it(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    graphql = ["gh", "pr", "list", "--state", "open", "--limit", "10000", "--json", "body,isDraft,url,isCrossRepository"]
    rest = "repos/{owner}/{repo}/pulls?state=open&per_page=100&page=%d"
    bailed = json.dumps([{"isCrossRepository": False, "body": "Closes #7", "draft": True, "html_url": "https://github.com/o/r/pull/107"}])

    applied = []

    def run(name, env, solvable, gh_answer):
        for var in applied:
            monkeypatch.delenv(var, raising=False)
        applied.clear()
        applied.extend(env)
        for var, value in env.items():
            monkeypatch.setenv(var, value)
        root = tmp_path / name
        work = root / "repo"
        (work / ".tdd" / "wt" / "7" / ".tdd").mkdir(parents=True)
        (work / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl").write_text('{"event": "red"}\n{"event": "bail"}\n')
        monkeypatch.chdir(work)
        numbers, gh_calls = [], []

        def on_launch(sup):
            numbers.append(sup.args[-1])
            (work / ".tdd" / ("conductor-%s.log" % sup.args[-1])).write_bytes(b"")
            sup.exit(0)

        _boundaries(monkeypatch, root, on_launch, lambda supervisors: None, solvable=solvable,
                    through_gh=True)
        faked_run = subprocess.run

        def gh_run(args, *rest_args, **kwargs):
            if args[0] != "gh" or selection_asked(args):
                return faked_run(args, *rest_args, **kwargs)
            gh_calls.append(list(args))
            rc, out = gh_answer(len(gh_calls), list(args))
            return subprocess.CompletedProcess(args, rc, out, "")

        monkeypatch.setattr(subprocess, "run", gh_run)
        try:
            code = parallel_conductors.main([])
        except Exception:
            traceback.print_exc()
            code = 1
        out, err = capsys.readouterr()
        lines = [line for line in out.splitlines() if line.startswith(("#", "stopped:"))]
        return code, lines, err, numbers, gh_calls, (work / ".tdd" / "parallel.exit").exists()

    code, lines, _, numbers, calls, written = run(
        "report-no-answer", {"VERI_GH_DRIVER": "graphql"}, (0, "7\n"), lambda i, args: (1, ""))
    assert (code, lines, written, numbers) == (2, [], False, ["7"])
    assert calls and all(call == graphql for call in calls)

    full_page = json.dumps(json.loads(bailed) + [{"body": ""}] * 99)

    def paged(i, args):
        if i == 1:
            return 0, full_page + "\n"
        if i == 2:
            return 1, ""
        return (0, full_page + "\n") if i % 2 else (0, "[]\n")

    code, lines, _, numbers, calls, _ = run("finish-no-answer", {}, (0, "7\n8\n"), paged)
    assert (code, lines, numbers) == (1, ["#7 — bailed https://github.com/o/r/pull/107", "stopped: #7 bailed"], ["7"])
    assert calls[:2] == [["gh", "api", rest % 1], ["gh", "api", rest % 2]]

    code, lines, err, numbers, _, _ = run(
        "not-json", {}, (0, "7\n8\n"), lambda i, args: (0, "not json\n") if i == 1 else (0, "[]\n"))
    assert (code, lines, numbers) == (0, ["stopped: nothing solvable"], ["7", "8"])
    assert "Traceback" in err and "JSONDecodeError" in err


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_cli_exits_0_all_done_1_a_bail_or_a_kill_2_plumbing_and_3_nothing_solvable_with_parallel_exit_holding_the_code_and_prints_the_same_report_over_rest_in_two_or_three_pages_as_over_one_fixture(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    applied = []

    def prepare(name, solvable, exits=(), prs=(), bailed=(), through_gh=False):
        for var in applied:
            monkeypatch.delenv(var, raising=False)
        applied.clear()
        root = tmp_path / name
        work = root / "repo"
        (work / ".tdd").mkdir(parents=True)
        for n in bailed:
            _event_log(work, n, '{"event": "red"}\n{"event": "bail"}\n')
        launches = []

        def on_launch(sup):
            launches.append(sup.args[-1])
            sup.exit(2 if sup.args[-1] in exits else 0)

        _boundaries(monkeypatch, root, on_launch, lambda supervisors: None, solvable=solvable, through_gh=through_gh)
        gh = root / "gh"
        gh.mkdir(exist_ok=True)
        (gh / "prs.json").write_text(json.dumps([
            {"isCrossRepository": False, "body": "Closes #7", "isDraft": draft, "url": "https://example.test/pull/7"} for draft in prs]))
        return work, gh, launches

    def report(code, out, work):
        lines = [line for line in out.splitlines() if line.startswith(("#", "stopped: "))]
        return code, lines, (work / ".tdd" / "parallel.exit").read_text()

    bailed_report = (1, ["#7 — bailed https://example.test/pull/7", "stopped: #7 bailed"], "1\n")
    shapes = [
        ("done", (0, "7\n"), {}, dict(prs=[False]), (0, ["#7 — done https://example.test/pull/7",
                                                        "stopped: nothing solvable"], "0\n")),
        ("bailed", (0, "7\n"), {}, dict(prs=[True], bailed=["7"]), bailed_report),
        ("killed", (0, "7\n"), {"VERI_RUN_TIMEOUT": "60"}, dict(exits=["7"]),
         (1, ["#7 — killed after 60s", "stopped: #7 killed"], "1\n")),
        ("plumbing", (2, ""), {}, {}, (2, ["stopped: solvable-issues.sh could not answer"], "2\n")),
        ("nothing", (3, ""), {}, {}, (3, ["stopped: nothing solvable"], "3\n")),
        ("bad-parallel", (0, "7\n"), {"VERI_PARALLEL": "0"}, {}, (2, [], "2\n")),
    ]
    for name, solvable, env, setup, want in shapes:
        work, gh, launches = prepare(name, solvable, **setup)
        code, out, err = run_cli(parallel_conductors, [], cwd=work, env=dict(env, VERI_GH_JSON=str(gh)))
        applied.extend(dict(env, VERI_GH_JSON=""))
        assert report(code, out, work) == want, name

    def pull(number, draft, url="https://example.test/pull/%s"):
        return {"number": number, "body": "Closes #%s" % number if number == 7 else "", "state": "open",
                "draft": draft, "html_url": url % number,
                "head": {"repo": {"full_name": "o/r"}}, "base": {"repo": {"full_name": "o/r"}}}

    pages = {
        "two": [[pull(901, False), pull(902, False)], [pull(7, True)]],
        "three": [[pull(901, True), pull(902, False)], [pull(903, False), pull(904, True)], [pull(7, True)]],
    }
    for name, served in pages.items():
        served = [page + [pull(1000 + 100 * i + n, False) for n in range(100 - len(page))]
                  for i, page in enumerate(served[:-1])] + served[-1:]
        work, gh, launches = prepare("rest-" + name, (0, "7\n"), bailed=["7"], through_gh=True)
        faked_run, gh_calls = subprocess.run, []

        def gh_run(args, *rest, faked_run=faked_run, gh_calls=gh_calls, served=served, **kwargs):
            if args[0] != "gh" or selection_asked(args):
                return faked_run(args, *rest, **kwargs)
            gh_calls.append(list(args))
            path = args[2] if args[1:2] == ["api"] and len(args) == 3 else ""
            page = int(path.rsplit("page=", 1)[-1]) if "repos/{owner}/{repo}/pulls" in path else 0
            if not page:
                return subprocess.CompletedProcess(args, 1, "", "HTTP 403: GraphQL is not available")
            return subprocess.CompletedProcess(args, 0, json.dumps(served[page - 1] if page <= len(served) else []) + "\n", "")

        monkeypatch.setattr(subprocess, "run", gh_run)
        code, out, err = run_cli(parallel_conductors, [], cwd=work, env={})
        assert report(code, out, work) == bailed_report, name
        assert gh_calls and all(call[:2] == ["gh", "api"] for call in gh_calls), name
        read = [call[2].rsplit("page=", 1)[-1] for call in gh_calls]
        assert [page for page in read if page != str(len(served) + 1)][-len(served):] == [
            str(page) for page in range(1, len(served) + 1)], name


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_cli_reports_a_draft_whose_compact_separator_log_ends_in_a_bail_bailed_and_one_whose_log_does_not_end_in_one_never_bailed(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #8", "isDraft": True, "url": "https://example.test/pull/8"},
        {"isCrossRepository": False, "body": "Closes #9", "isDraft": True, "url": "https://example.test/pull/9"},
    ]))
    _event_log(work, "8", '{"event":"launch"}\n{"event":"bail","why":"stuck"}\n')
    _event_log(work, "9", '{"event":"bail"}\n{"event":"launch"}\n')
    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "8\n9\n"))

    code, out, err = run_cli(parallel_conductors, ["--continue-on-bail"], cwd=work, env={"VERI_GH_JSON": str(gh)})

    assert (code, out.splitlines()) == (1, [
        "#8 — bailed https://example.test/pull/8",
        "#9 — bailed https://example.test/pull/9",
        "stopped: nothing solvable"])


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_draft_run_whose_bail_mark_is_spaced_or_compact_is_reported_bailed_either_way_2009(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #8", "isDraft": True, "url": "https://example.test/pull/8"},
        {"isCrossRepository": False, "body": "Closes #9", "isDraft": True, "url": "https://example.test/pull/9"},
    ]))
    _event_log(work, "8", '{ "event" : "launch" }\n{ "event" : "bail" }\n')
    _event_log(work, "9", '{"event":"launch"}\n{"event":"bail"}\n')
    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "8\n9\n"))

    code, out, err = run_cli(parallel_conductors, ["--continue-on-bail"], cwd=work, env={"VERI_GH_JSON": str(gh)})

    assert (code, out.splitlines()) == (1, [
        "#8 — bailed https://example.test/pull/8",
        "#9 — bailed https://example.test/pull/9",
        "stopped: nothing solvable"])


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_child_that_died_before_writing_any_event_is_answered_from_its_pr_and_exit_code_2009(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": False, "url": "https://example.test/pull/7"},
        {"isCrossRepository": False, "body": "Closes #8", "isDraft": True, "url": "https://example.test/pull/8"},
    ]))

    def on_launch(sup):
        sup.exit(2 if sup.args[-1] == "9" else 0)

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None, solvable=(0, "7\n8\n9\n"))

    code, out, err = run_cli(parallel_conductors, ["--continue-on-bail"], cwd=work,
                             env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert out.splitlines() == [
        "#7 — done https://example.test/pull/7",
        "#9 — killed after 60s",
        "stopped: nothing solvable"]


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_whether_a_run_has_ended_is_answered_only_from_run_end_not_from_the_events_log_2009(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh, work = _gh_and_work(tmp_path)
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": True, "url": "https://example.test/pull/7"},
        {"isCrossRepository": False, "body": "Closes #8", "isDraft": False, "url": "https://example.test/pull/8"},
    ]))
    _event_log(work, "7", '{"event":"launch"}\n{"event":"bail"}\n')
    _event_log(work, "8", '{"event":"launch"}\n')
    answers = {"7": (True, "done", {"event": "done"}), "8": (True, "bailed", {"event": "bail"})}
    monkeypatch.setattr(parallel_conductors, "run_end",
                        lambda run_dir: answers[os.path.basename(run_dir)])
    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "7\n8\n"))

    code, out, err = run_cli(parallel_conductors, ["--continue-on-bail"], cwd=work,
                             env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert out.splitlines()[:2] == [
        "#7 — done https://example.test/pull/7",
        "#8 — bailed https://example.test/pull/8"]
