"""In-process cases for veri/run_conductor.py, the module run-conductor.sh is a shim over."""
import importlib
import os
import pathlib
import subprocess
import sys

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]
for path in (SCRIPTS, SCRIPTS / "veri"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture(autouse=True)
def issue_body_fetch_answers_empty(request, monkeypatch):
    """The pre-launch issue-body gh call answered with an empty body, so the row-ID check finds no rows."""
    if "reaches_issue_body_boundary" in request.fixturenames:
        return
    import github
    real = github.gh_issue_view

    def view(number, field):
        if field == "title":
            return "An issue title\n"
        return "" if field == "body" else real(number, field)

    monkeypatch.setattr(github, "gh_issue_view", view)


@pytest.fixture(autouse=True)
def state_label_clearing_answers_removed(request, monkeypatch):
    """The launch's gh calls taking bailed and pr-ready off the issue answered as removed."""
    if "reaches_state_label_boundary" in request.fixturenames:
        return
    import github
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: None)


def past_the_guards(monkeypatch):
    """The bash and Python floors met, and claude named fake-claude."""
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")


def test_main_with_no_issue_returns_2_with_the_usage_line_alone_and_starts_no_process(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main([])

    captured = capfdbinary.readouterr()
    assert (code, captured.out, captured.err, calls) == (2, b"", b"usage: run-conductor.sh <issue>\n", [])


def test_main_refuses_on_bash_before_the_python_floor_and_on_the_floor_before_the_usage_line_with_the_run_conductor_prefix_on_a_module_parsing_as_python_3_9(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    import ast
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_VENV", str(tmp_path / "no-venv"))
    fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")
    answers = []
    for major, python in (("3", "3.12.0"), ("3", "3.11.9"), ("5", "3.11.9")):
        monkeypatch.setenv("VERI_BASH_MAJOR", major)
        monkeypatch.setenv("VERI_PYTHON_VERSION", python)
        code = run_conductor.main([])
        captured = capfdbinary.readouterr()
        answers.append((code, captured.out, [line.split(b";")[0] for line in captured.err.splitlines()]))
    module = SCRIPTS / "veri" / "run_conductor.py"
    tree = ast.parse(module.read_text())
    imported = [alias.name for node in tree.body if isinstance(node, ast.Import) for alias in node.names]
    sources = [module] + [SCRIPTS / "veri" / (name + ".py") for name in imported
                          if (SCRIPTS / "veri" / (name + ".py")).exists()]
    unparsable = []
    for source in sources:
        try:
            ast.parse(source.read_text(), feature_version=(3, 9))
        except SyntaxError as error:
            unparsable.append((source.name, str(error)))
    assert (answers, unparsable) == ([
        (2, b"", [b"run-conductor: veri needs bash 5 or newer"]),
        (2, b"", [b"run-conductor: veri needs bash 5 or newer"]),
        (2, b"", [b"run-conductor: veri needs Python 3.12 or newer"]),
    ], [])


def test_cli_a_revise_budget_that_is_not_a_whole_number_exits_2_with_one_stderr_line_naming_it_before_any_process_starts_2705(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("REVISE_BUDGET", "three")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    lines = stderr.splitlines()
    assert (code, len(lines), "REVISE_BUDGET" in stderr, calls) == (2, 1, True, []), stderr


def test_cli_a_revise_budget_that_is_not_a_whole_number_refuses_before_the_bash_version_probe_with_veri_bash_major_unset_2705(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_BASH_MAJOR", raising=False)
    monkeypatch.setenv("REVISE_BUDGET", "three")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, "REVISE_BUDGET" in stderr, calls) == (2, True, []), stderr


def test_cli_a_branch_repairs_that_is_not_a_whole_number_exits_2_with_one_stderr_line_naming_it_before_any_process_starts(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_BRANCH_REPAIRS", "x")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    lines = stderr.splitlines()
    assert (code, len(lines), "VERI_BRANCH_REPAIRS" in stderr, calls) == (2, 1, True, []), stderr


def test_cli_a_replan_budget_that_is_not_a_whole_number_exits_2_with_one_stderr_line_naming_it_before_any_process_starts(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_REPLAN_BUDGET", "-1")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    lines = stderr.splitlines()
    assert (code, len(lines), "VERI_REPLAN_BUDGET" in stderr, calls) == (2, 1, True, []), stderr


def test_cli_a_replan_budget_of_zero_is_not_refused_at_launch(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.setenv("VERI_REPLAN_BUDGET", "1")
    default_code, _, default_stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)
    monkeypatch.setenv("VERI_REPLAN_BUDGET", "0")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, stderr) == (default_code, default_stderr), stderr


def test_cli_a_skip_verify_naming_plan_exits_2_naming_plan_on_stderr_before_any_process_starts(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "plan")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, "plan" in stderr, calls) == (2, True, ["ps -o lstart= -p %d" % os.getpid()]), stderr


def test_cli_a_skip_verify_naming_branch_is_not_refused_as_a_phase_that_cannot_be_skipped_while_plan_still_is(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")
    refusals = {}

    for word in ("branch", "plan"):
        monkeypatch.setenv("VERI_SKIP_VERIFY", word)
        try:
            _, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)
        except BaseException as error:
            stderr = "raised %r" % (error,)
        refusals[word] = "cannot be skipped" in stderr

    assert refusals == {"branch": False, "plan": True}


def test_cli_a_skip_verify_naming_surround_exits_2_naming_surround_on_stderr_before_any_process_starts_4107(

        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "refactor,surround")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, "'surround'" in stderr, calls) == (2, True, ["ps -o lstart= -p %d" % os.getpid()]), stderr


def test_cli_a_skip_verify_naming_a_word_no_phase_has_exits_2_naming_it_on_stderr_before_any_process_starts(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "lint")
    calls = fake_processes()
    run_conductor = importlib.import_module("veri.run_conductor")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, "'lint'" in stderr, calls) == (2, True, ["ps -o lstart= -p %d" % os.getpid()]), stderr


def test_cli_a_claim_whose_ps_gives_no_start_time_writes_the_pid_alone_on_one_line_to_conductor_pid_3996(
        tmp_path, monkeypatch, run_cli, fake_processes):
    past_the_guards(monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    claimed = []

    def read_the_claim(line, **_):
        claimed.append(pathlib.Path(importlib.import_module("veri.conductor_common").pid_file_path("4242")).read_bytes())
        return RuntimeError("the run ends here")

    fake_processes.answers({"ps -o lstart= -p %d" % os.getpid(): (0, "\n", ""), "": read_the_claim}, exact=False)

    run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert claimed[:1] == [b"%d\n" % os.getpid()]


@pytest.mark.parametrize("ending", ["raises", "refused"])
def test_main_ending_by_an_exit_code_or_an_exception_removes_its_own_claim_and_the_directories_it_made_keeping_one_that_existed_4304(
        tmp_path, monkeypatch, run_cli, fake_processes, ending):
    past_the_guards(monkeypatch)
    if ending == "refused":
        monkeypatch.setenv("VERI_MIN_FREE_GB", "x")
    run_conductor = importlib.import_module("veri.run_conductor")
    (tmp_path / ".tdd").mkdir()
    claimed = []

    def ending_the_run(line, **_):
        claimed.append(pathlib.Path(importlib.import_module("veri.conductor_common").pid_file_path("4242")).is_file())
        raise RuntimeError("the run broke")

    fake_processes.answers({"ps -o lstart= -p %d" % os.getpid(): (0, "Tue Oct 27 13:40:12 2026\n", ""),
                            "": ending_the_run})

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, (tmp_path / ".tdd").is_dir(), (tmp_path / ".tdd" / "wt").exists()) == (2, True, False), stderr
    assert claimed == ([True] if ending == "raises" else []), stderr


def test_prompt_with_revise_budget_unset_holds_no_line_naming_a_revise_budget_value_2705(tmp_path, monkeypatch):
    base = tmp_path / "s"
    base.mkdir()
    (base / "SKILL.md").write_text("# skill\n")
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    run_conductor = importlib.import_module("veri.run_conductor")

    text = run_conductor.prompt(str(base), "4242", None).decode()

    named = [line for line in text.splitlines() if "revise" in line.lower() and not line.startswith("Base directory")]
    assert named == [], text


def test_prompt_with_revise_budget_set_holds_one_line_naming_it_and_its_value_2705(tmp_path, monkeypatch):
    base = tmp_path / "s"
    base.mkdir()
    (base / "SKILL.md").write_text("# skill\n")
    monkeypatch.setenv("REVISE_BUDGET", "3")
    run_conductor = importlib.import_module("veri.run_conductor")

    text = run_conductor.prompt(str(base), "4242", None).decode()

    named = [line for line in text.splitlines() if "REVISE_BUDGET" in line]
    assert len(named) == 1 and "3" in named[0], text


def test_run_conductor_imports_no_leg_module_and_reads_the_directory_the_leg_pins_from_veri_4051(
        tmp_path, monkeypatch, run_cli, fake_processes):
    """A run must not import test plumbing (PRD 025.16, PL3): the free-space check's pinned directory comes from
    veri/leg_tmpdir.py, the module the pytest leg pins TMPDIR from, never from the leg itself."""
    import ast
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_MIN_FREE_GB", "5")
    fake_processes()
    tree = ast.parse((SCRIPTS / "veri" / "run_conductor.py").read_text())
    leg_modules = {"pytest_leg", "network_guard", "small_case_guard", "serial_seen", "private_tmp_path"}
    named = {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    imported = {alias.name.split(".")[-1] for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names} | {(node.module or "").split(".")[-1] for node in ast.walk(tree)
                                            if isinstance(node, ast.ImportFrom)}
    leg_tmpdir = importlib.import_module("veri.leg_tmpdir")
    run_conductor = importlib.import_module("veri.run_conductor")

    import shutil
    import types
    pinned = leg_tmpdir.PINNED_TMPDIR

    def usage(path):
        if os.path.realpath(path) == os.path.realpath(pinned):
            return types.SimpleNamespace(free=1 * 2 ** 30)
        return types.SimpleNamespace(free=100 * 2 ** 30)

    monkeypatch.setattr(shutil, "disk_usage", usage)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (sorted(leg_modules & (named | imported)), code, "'%s' has 1 GB free" % pinned in stderr) == ([], 2, True), stderr


REAL_RUN, REAL_POPEN = subprocess.run, subprocess.Popen


def test_conduct_exits_2_and_sets_no_state_label_when_a_launch_ends_with_no_verdict_and_the_needs_user_bail_event_cannot_be_written(
        tmp_path, monkeypatch, fake_processes):
    import github
    import run_conductor
    (tmp_path / ".git").mkdir()
    run_wt = tmp_path / ".tdd" / "wt" / "7"
    (run_wt / ".tdd" / "events.jsonl").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    labels = []

    def child(line, **kwargs):
        kwargs["preexec_fn"]()
        os.write(1, b'{"type": "result", "result": "no verdict"}\n')
        return 0, "", ""

    fake_processes.answers({"fake-claude": child, "git -C": (1, "", ""), "git for-each-ref": (0, "", "")})
    monkeypatch.setattr(github, "gh_json_page", lambda *args: "[]")
    monkeypatch.setattr(run_conductor.pids, "record", lambda path, pid: "%d\nWed Dec  9 10:00:00 2026\n" % pid)
    monkeypatch.setattr(run_conductor.tunables, "claude_bin", lambda: "fake-claude")
    monkeypatch.setattr(importlib.import_module("run_mirror"), "state_labels", lambda *args: labels.append(args))

    code = run_conductor.conduct("", "7", {})

    assert (code, [label for label in labels if label[0] != b"start"]) == (2, [])


def test_conduct_returning_leaves_the_signal_handlers_it_found_in_place(tmp_path, monkeypatch, fake_processes):
    import signal

    import run_conductor
    marks = {sig: (lambda *_: None) for sig in
             (signal.SIGPIPE, signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git -C": (0, str(tmp_path / ".tdd" / "wt" / "7") + "\n", ""),
                            "git for-each-ref": (0, "tdd/7-x\n", "")})
    monkeypatch.setattr(run_conductor.tunables, "claude_bin", lambda: "fake-claude")
    monkeypatch.setattr(importlib.import_module("run_mirror"), "state_labels", lambda *args: None)
    monkeypatch.setattr(run_conductor, "launch_and_relay", lambda *args: 0)
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "launch_and_relay", lambda *args: 0)
    monkeypatch.setattr(run_conductor, "record_conductor_usage", lambda *args: None)
    monkeypatch.setattr(importlib.import_module("veri.conductor_launch"), "record_conductor_usage", lambda *args: None)
    before = {sig: signal.signal(sig, handler) for sig, handler in marks.items()}
    try:
        assert run_conductor.conduct("", "7", {}) == 0
        after = {sig: signal.getsignal(sig) for sig in marks}
        assert after == marks
    finally:
        for sig, handler in before.items():
            signal.signal(sig, handler)


def launching_in(tmp_path, monkeypatch, fake_processes, title_answer):
    """A main working tree with a run worktree for #5409, the issue read answering the title with `title_answer`
    (an exception is raised), and the claude launch running only its in-process child setup."""
    import github
    import run_conductor
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "wt" / "5409").mkdir(parents=True)
    (tmp_path / "SKILL.md").write_text("skill\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))

    def view(number, field):
        if field != "title":
            return ""
        if isinstance(title_answer, Exception):
            raise title_answer
        return title_answer

    def child(line, **kwargs):
        kwargs["preexec_fn"]()
        return 0, "", ""

    monkeypatch.setattr(github, "gh_issue_view", view)
    monkeypatch.setattr(run_conductor.pids, "record", lambda path, pid: "%d\nWed Dec  9 10:00:00 2026\n" % pid)
    fake_processes.answers({"fake-claude": child, "git -C": (0, str(tmp_path / ".tdd" / "wt" / "5409") + "\n", "")})
    monkeypatch.setattr(run_conductor.tunables, "claude_bin", lambda: "fake-claude")
    return run_conductor


def conductor_start_titles(tmp_path):
    import json
    rows = [json.loads(row) for row in
            (tmp_path / ".tdd" / "wt" / "5409" / ".tdd" / "events.jsonl").read_text().splitlines()]
    return [row.get("title") for row in rows if row["event"] == "conductor-start"]


def test_5409_launch_writes_the_issues_title_on_the_conductor_start_line_of_a_first_launch_and_of_a_resume(
        tmp_path, monkeypatch, fake_processes):
    run_conductor = launching_in(tmp_path, monkeypatch, fake_processes, "A run's journal carries the issue's title\n")

    codes = [run_conductor.launch(str(tmp_path), "5409", None) for _ in ("first launch", "resume")]

    assert (codes, conductor_start_titles(tmp_path)) == (
        [0, 0], ["A run's journal carries the issue's title"] * 2)


def test_5409_launch_with_the_issue_title_read_unanswered_writes_an_empty_title_on_conductor_start_and_still_launches(
        tmp_path, monkeypatch, fake_processes):
    import github
    run_conductor = launching_in(tmp_path, monkeypatch, fake_processes, github.NoAnswer(""))

    code = run_conductor.launch(str(tmp_path), "5409", None)

    assert (code, conductor_start_titles(tmp_path)) == (0, [""])


def token_the_claude_process_started_with(tmp_path, monkeypatch, fake_processes, given):
    run_conductor = launching_in(tmp_path, monkeypatch, fake_processes, "title\n")
    started = []

    def child(line, **kwargs):
        kwargs["preexec_fn"]()
        started.append(kwargs["env"])
        return 0, "", ""

    fake_processes.answers({"fake-claude": child, "git -C": (0, str(tmp_path / ".tdd" / "wt" / "5409") + "\n", "")})

    run_conductor.conduct("", "5409", {"PATH": os.environ["PATH"], **given})

    return started[0].get("CLAUDE_CODE_OAUTH_TOKEN")


def test_in_a_cloud_session_conduct_starts_claude_with_claude_code_oauth_token_from_veri_oauth_token(
        tmp_path, monkeypatch, fake_processes):
    given = {"CLAUDE_CODE_REMOTE": "true", "VERI_OAUTH_TOKEN": "tok"}

    assert token_the_claude_process_started_with(tmp_path, monkeypatch, fake_processes, given) == "tok"


@pytest.mark.parametrize("given", [
    {"CLAUDE_CODE_OAUTH_TOKEN": "own", "VERI_OAUTH_TOKEN": "tok"}, {"CLAUDE_CODE_OAUTH_TOKEN": "own", "VERI_OAUTH_TOKEN": ""},
    {"CLAUDE_CODE_OAUTH_TOKEN": "own"}, {"VERI_OAUTH_TOKEN": ""}, {}])
def test_conduct_starts_claude_with_claude_code_oauth_token_only_from_a_non_empty_veri_oauth_token_with_none_of_its_own(
        tmp_path, monkeypatch, fake_processes, given):
    token = token_the_claude_process_started_with(tmp_path, monkeypatch, fake_processes, given)

    assert token == given.get("CLAUDE_CODE_OAUTH_TOKEN")


def test_6132_conduct_starts_claude_with_the_token_in_an_owner_only_file_and_not_in_veri_oauth_token(
        tmp_path, monkeypatch, fake_processes):
    run_conductor = launching_in(tmp_path, monkeypatch, fake_processes, "title\n")
    worktree = tmp_path / ".tdd" / "wt" / "5409"
    home = tmp_path / "home"
    seen = {}

    def child(line, **kwargs):
        kwargs["preexec_fn"]()
        env = kwargs["env"]
        seen["token names"] = (env.get("VERI_OAUTH_TOKEN"), env.get("CLAUDE_CODE_OAUTH_TOKEN"))
        named = env.get("VERI_OAUTH_TOKEN_FILE")
        if named:
            path = pathlib.Path(named)
            seen["file"] = (path.name, path.read_text(), path.stat().st_mode & 0o777,
                            path.parent.stat().st_mode & 0o777,
                            home.resolve() in path.resolve().parents, worktree.resolve() in path.resolve().parents)
        return 0, "", ""

    fake_processes.answers({"fake-claude": child, "git -C": (0, str(worktree) + "\n", "")})

    run_conductor.conduct("", "5409", {"PATH": os.environ["PATH"], "VERI_HOME": str(home), "VERI_OAUTH_TOKEN": "tok"})

    assert seen == {"token names": (None, "tok"),
                    "file": ("oauth-token-5409", "tok", 0o600, 0o700, True, False)}


@pytest.mark.parametrize("given", [{}, {"VERI_OAUTH_TOKEN": ""}])
def test_6132_conduct_writes_no_token_file_and_names_none_without_a_non_empty_veri_oauth_token(
        tmp_path, monkeypatch, fake_processes, given):
    run_conductor = launching_in(tmp_path, monkeypatch, fake_processes, "title\n")
    home = tmp_path / "home"
    named = []

    def child(line, **kwargs):
        kwargs["preexec_fn"]()
        named.append(kwargs["env"].get("VERI_OAUTH_TOKEN_FILE"))
        return 0, "", ""

    fake_processes.answers({"fake-claude": child, "git -C": (0, str(tmp_path / ".tdd" / "wt" / "5409") + "\n", "")})

    run_conductor.conduct("", "5409", {"PATH": os.environ["PATH"], "VERI_HOME": str(home), **given})

    assert (named, list(home.rglob("oauth-token-*"))) == ([None], [])


@pytest.mark.parametrize("left_mode", [0o600, 0o644])
def test_6132_conduct_starts_claude_with_a_token_file_left_by_a_killed_run_holding_only_the_new_token_at_0600(
        tmp_path, monkeypatch, fake_processes, left_mode):
    home = tmp_path / "home"
    named = []
    seen = []

    def child(line, **kwargs):
        kwargs["preexec_fn"]()
        path = pathlib.Path(kwargs["env"]["VERI_OAUTH_TOKEN_FILE"])
        named.append(path)
        seen.append((path.read_text(), path.stat().st_mode & 0o777))
        return 0, "", ""

    def enter(repository):
        repository.mkdir()
        run_conductor = launching_in(repository, monkeypatch, fake_processes, "title\n")
        fake_processes.answers({"fake-claude": child,
                                "git -C": (0, str(repository / ".tdd" / "wt" / "5409") + "\n", "")})
        return lambda: run_conductor.conduct(
            "", "5409", {"PATH": os.environ["PATH"], "VERI_HOME": str(home), "VERI_OAUTH_TOKEN": "tok"})

    conduct = enter(tmp_path / "one")
    monkeypatch.setenv("VERI_HOME", str(home))
    conduct()
    left = named[0]
    left.parent.mkdir(parents=True, exist_ok=True)
    left.write_text("the-killed-runs-longer-token")
    left.chmod(left_mode)
    conduct()
    conduct = enter(tmp_path / "two")
    monkeypatch.setenv("VERI_HOME", str(home))
    conduct()

    assert (seen[1], named[1] == left, named[2] == left) == (("tok", 0o600), True, False)


def test_6132_conduct_names_a_different_token_file_for_the_same_issue_number_in_two_repositories(
        tmp_path, monkeypatch, fake_processes):
    home = tmp_path / "home"
    named = []

    def child(line, **kwargs):
        kwargs["preexec_fn"]()
        named.append(kwargs["env"].get("VERI_OAUTH_TOKEN_FILE"))
        return 0, "", ""

    for repository in (tmp_path / "one", tmp_path / "two"):
        repository.mkdir()
        run_conductor = launching_in(repository, monkeypatch, fake_processes, "title\n")
        monkeypatch.setenv("VERI_HOME", str(home))
        fake_processes.answers({"fake-claude": child,
                                "git -C": (0, str(repository / ".tdd" / "wt" / "5409") + "\n", "")})

        run_conductor.conduct("", "5409", {"PATH": os.environ["PATH"], "VERI_HOME": str(home),
                                           "VERI_OAUTH_TOKEN": "tok"})

    assert len(set(named)) == 2
