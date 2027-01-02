"""In-process cases for veri/preflight.py, the module preflight.sh is a shim over."""
import importlib
import json
import os

import pytest
from preflight_cases_support import default_branch_is_main  # noqa: F401

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


def test_3771_a_no_arguments_exit_2_with_the_usage_line_and_make_no_inner_call(monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    calls = []

    def run_script(name, *args, **kwargs):
        calls.append((name, args))
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, [])

    assert code == 2
    assert "preflight.sh <n> <slug>" in err
    assert calls == []
    assert os.path.exists(os.path.join(os.path.dirname(preflight.__file__), "..", "preflight.sh"))


def test_3771_b_fresh_run_makes_front_calls_in_order_with_the_worktree_as_cwd(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "ci-conflict-rebased").write_text("")
    calls = []

    def run_script(name, *args, **kwargs):
        calls.append((os.path.basename(name), args, kwargs.get("cwd")))
        if os.path.basename(name) == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    run_cli(preflight, ["12", "my-slug"])

    calls = [c for c in calls if c[1][:2] != ("worktree", "list")]
    front = [(n, a) for n, a, _ in calls[:8]]
    assert front == [
        ("git", ("rev-parse", "--is-inside-work-tree")),
        ("git", ("status", "--porcelain")),
        ("gh", ("api", "user")),
        ("leaf-launchable.sh", ()),
        ("ready-check.sh", ("--no-suites",)),
        ("issue-worktree.sh", ("12", "my-slug")),
        ("stop-requested.sh", ("--clear",)),
        ("unlabel-issue.sh", ("12",)),
    ]
    assert [str(c) for _, _, c in calls[6:8]] == [str(wt), str(wt)]
    assert not (wt / ".tdd" / "ci-conflict-rebased").exists()


def test_3771_c_each_inner_call_prints_a_line_naming_it_and_its_exit_then_its_stdout_and_stderr(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append(base)
        out = str(wt) + "\n" if base == "issue-worktree.sh" else ""
        return 0, out + "OUT<%d>\n" % len(calls), "ERR<%d>\n" % len(calls)

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    lines = out.splitlines()
    heads = []
    for i, base in enumerate(calls, 1):
        idx = next(j for j, line in enumerate(lines) if base in line and "OUT<" not in line and line not in heads)
        heads.append(lines[idx])
        assert "0" in lines[idx]
        assert lines[idx + 1 + (base == "issue-worktree.sh")] == "OUT<%d>" % i
        assert "ERR<%d>" % i in err
    assert [lines.index(h) for h in heads] == sorted(lines.index(h) for h in heads)


def test_3771_d_leaf_launchable_exit_1_stops_with_no_later_call_and_a_stopped_at_last_line(monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append(base)
        return (1, "", "") if base == "leaf-launchable.sh" else (0, "", "")

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    assert code == 1
    assert calls[-1] == "leaf-launchable.sh"
    assert "issue-worktree.sh" not in calls and "unlabel-issue.sh" not in calls
    assert out.splitlines()[-1] == "stopped at 2 leaf-launchable.sh"


def test_3771_e_dirty_status_porcelain_stops_with_no_later_call_exit_1_and_a_stopped_at_last_line(monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    calls = []

    def run_script(name, *args, **kwargs):
        calls.append((os.path.basename(name), args))
        if os.path.basename(name) == "git" and args == ("status", "--porcelain"):
            return 0, " M some/file.py\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    assert code == 1
    assert calls[-1] == ("git", ("status", "--porcelain"))
    assert ("gh", ("api", "user")) not in calls
    assert out.splitlines()[-1] == "stopped at 1 git status --porcelain"


def test_step_2_signs_in_only_through_leaf_launchable_never_a_bare_claude_auth_status_in_the_conductors_environment(
        monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    calls = []

    def run_script(name, *args, **kwargs):
        calls.append(os.path.basename(name))
        if os.path.basename(name) == "claude":
            return 0, '{"loggedIn": false}\n', ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    run_cli(preflight, ["12", "my-slug"])

    assert ("claude" in calls, "leaf-launchable.sh" in calls) == (False, True)


def test_3771_w_a_stop_handles_no_refusal_no_bail_event_no_comment_and_no_branch_reset(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)

    def stop_run(stop):
        calls = []

        def run_script(name, *args, **kwargs):
            base = os.path.basename(name)
            calls.append((base, args))
            if base == "leaf-launchable.sh" and stop == "launchable":
                return 1, "", "not launchable\n"
            if base == "issue-worktree.sh":
                return 0, str(wt) + "\n", ""
            if base == "detect-test-command.sh":
                return 0, "make unit\n", ""
            if base == "detach-command.sh" and args[0] == "wait" and stop == "baseline":
                return 1, "FAILED tests/test_x.py::test_y\n", ""
            return 0, "", ""

        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
        code, out, err = run_cli(preflight, ["12", "my-slug"])
        assert code == 1
        assert out.splitlines()[-1].startswith("stopped at ")
        return calls

    for stop in ("launchable", "baseline"):
        calls = stop_run(stop)
        names = [n for n, _ in calls]
        assert "preflight-refused.sh" not in names, stop
        assert "event.sh" not in names, stop
        assert "comment.sh" not in names, stop
        assert not [c for c in calls if c[0] == "gh" and any("comment" in a for a in c[1])], stop
        assert not [c for c in calls if c[0] == "git" and "reset" in c[1]], stop


def _drive(preflight, run_cli, tmp_path, failing, fail_code, monkeypatch):
    import types
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    waits = []
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if failing(base, args, waits):
            return fail_code, "", "boom\n"
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            waits.append(args)
            now[0] += 5
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    code, out, err = run_cli(preflight, ["12", "my-slug"])
    return wt, calls, code, out


def test_3771_x_a_red_full_tier_wait_exit_1_stops_at_3_with_no_later_call_and_no_preflight_file(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")

    def failing(base, args, waits):
        return base == "detach-command.sh" and args[0] == "wait" and len(waits) == 1

    wt, calls, code, out = _drive(preflight, run_cli, tmp_path, failing, 1, monkeypatch)

    assert code == 1
    assert out.splitlines()[-1] == "stopped at 3 detach-command.sh wait"
    assert calls[-1][0] == "detach-command.sh" and calls[-1][1][0] == "wait"
    assert "full-tier-time.sh" not in [n for n, _ in calls]
    assert not (wt / ".tdd" / "issue-12-preflight").exists()


@pytest.mark.parametrize("bad, step, fail_code, only_args, last_line", [
    ("requirements-preflight.sh", 3, 2, None, None),
    ("worktree-setup.sh", 3, 2, None, None),
    ("issue-worktree.sh", 3, 2, None, None),
    ("unlabel-issue.sh", 3, 2, None, None),
    ("full-tier-time.sh", 3, 2, None, None),
    ("baseline-full-tier.sh", 3, 2, None, None),
    ("gh", 4, 1, ".default_branch", "stopped at 4 gh api repos/{owner}/{repo} -q .default_branch"),
    *[("refactor-budget.sh", 5, 2, argv, "stopped at 5 refactor-budget.sh " + " ".join(argv))
      for argv in (("0",), ("--issue", "0"))],
    ("step-budget.sh", 5, 2, None, None),
    ("adjudicate.sh", 5, 2, ("--check-budget",), "stopped at 5 adjudicate.sh --check-budget"),
    ("leaf-model.sh", 6, 2, None, None),
    ("leaf-timeout.sh", 7, 2, None, None),
])
def test_3771_y_a_failing_inner_call_stops_there_with_its_code_runs_no_later_call_and_writes_no_preflight_file(
        monkeypatch, run_cli, tmp_path, bad, step, fail_code, only_args, last_line):
    preflight = importlib.import_module("veri.preflight")

    def failing(base, args, waits):
        if base != bad:
            return False
        if only_args is None:
            return True
        return args[-1] == only_args if isinstance(only_args, str) else tuple(args) == only_args

    wt, calls, code, out = _drive(preflight, run_cli, tmp_path, failing, fail_code, monkeypatch)

    assert code == fail_code
    assert calls[-1][0] == bad
    if last_line is None:
        assert out.splitlines()[-1].startswith("stopped at %d %s" % (step, bad))
    else:
        assert out.splitlines()[-1] == last_line
    assert not (wt / ".tdd" / "issue-12-preflight").exists()


def test_3771_z_exit_3_of_worktree_setup_and_stop_requested_goes_on(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")

    wt, calls, code, out = _drive(preflight, run_cli, tmp_path,
                                  lambda base, args, waits: base in ("worktree-setup.sh", "stop-requested.sh"), 3, monkeypatch)

    assert code == 0
    assert (wt / ".tdd" / "issue-12-preflight").exists()


def test_4856_a_compound_fast_and_full_command_starts_through_sh_c_so_and_and_never_reaches_the_tool(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    starts = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("npm run lint && npm test\n" if args[1] == "fast" else "npm run lint && npm run all\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "start":
            starts.append(args[1:])
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    run_cli(preflight, ["12", "my-slug"])

    assert starts == [("preflight-fast-12", "sh", "-c", "npm run lint && npm test"),
                      ("preflight-full-12", "sh", "-c", "npm run lint && npm run all")]


def test_step_1_refuses_the_dirty_caller_when_the_call_expanding_its_untracked_directories_fails_4840(monkeypatch):
    preflight = importlib.import_module("veri.preflight")
    answers = {("status", "--porcelain"): (0, "?? .claude-wt-x/\n"),
               ("status", "--porcelain", "-z", "--untracked-files=all"): (128, ""),
               ("rev-parse", "--show-toplevel"): (0, "/repo\n"),
               ("worktree", "list", "--porcelain"): (0, "worktree /repo\n\nworktree /repo/.claude-wt-x\n")}

    def run_script(name, *args, **kwargs):
        code, out = answers.get(args, (0, "")) if name == "git" else (0, "")
        return code, out, ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    assert preflight.check_environment() == 1


def drive_gh_api_user(wt):
    return importlib.import_module("veri.preflight_readiness").check_environment()


def drive_issue_body(wt):
    return importlib.import_module("veri.preflight_support").issue_body("12", wt)


def drive_gh_run_list(wt):
    workflows = os.path.join(wt, ".github", "workflows")
    os.makedirs(workflows)
    with open(os.path.join(workflows, "test.yml"), "w") as workflow:
        workflow.write("name: Test\non: [push]\njobs: {}\n")
    return importlib.import_module("veri.preflight_baseline").ci_green(wt)


def drive_default_branch(wt):
    baseline = importlib.import_module("veri.preflight_baseline")
    return baseline.finish("12", wt, baseline.Settled(0, "make test", "make unit", "", None, 0))


@pytest.mark.parametrize("drive, command, method, path, outcome", [
    (drive_gh_api_user, "gh api user", "GET", "user", ("returned", 4)),
    (drive_issue_body, "gh api repos/{owner}/{repo}/issues/12 -q .body", "GET", "repos/{owner}/{repo}/issues/{n}", ("stopped", 4)),
    (drive_gh_run_list,
     "gh run list --workflow Test --event push --commit %s --limit 1 --json headSha,status,conclusion,event" % ("a" * 40),
     "", "run list", ("returned", False)),
    (drive_default_branch, "gh api repos/{owner}/{repo} -q .default_branch", "GET", "repos/{owner}/{repo}", ("stopped", 4)),
], ids=["gh-api-user", "issue-body", "gh-run-list", "default-branch"])
def test_6313_each_gh_call_preflight_makes_is_noted_once_and_prints_its_line_output_and_exit_code(
        fake_processes, monkeypatch, capsys, tmp_path, drive, command, method, path, outcome):
    fake_processes.answers({"gh": (4, "answered\n", "refused\n"), "git rev-parse HEAD": (0, "a" * 40 + "\n", "")},
                           default=(0, "", ""))
    wt = str(tmp_path / "wt")
    os.makedirs(wt)
    monkeypatch.chdir(wt)

    try:
        ended = ("returned", drive(wt))
    except importlib.import_module("veri.preflight_support").Stop as stop:
        ended = ("stopped", stop.code)

    out, err = capsys.readouterr()
    noted = [json.loads(line) for file in (tmp_path / "gh-calls").glob("*") for line in file.read_text().splitlines()]
    assert ([(call["method"], call["path"], call["exit"]) for call in noted],
            command + " exit 4\nanswered\n" in out, err, ended) == ([(method, path, 4)], True, "refused\n", outcome)
