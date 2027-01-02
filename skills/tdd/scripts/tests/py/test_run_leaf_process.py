"""Process cases split from test_run_leaf.py: they start a real process or put a local fake in front of one."""
import importlib
import io
import os
import pathlib
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from run_leaf_process_support import (
    _RESULT_STREAM,
    _executable,
    _FakeLeaf,
    _leaf_stub,
    _prompt_workspace,
    _with_prompt,
    _workspace,
    _write_prompt,
)


def test_main_without_a_prompt_argument_refuses_with_the_usage_line_before_any_temp_file_or_launch(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    launches = []
    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: launches.append((args, kwargs)))

    answers = []
    for argv in ([], [""]):
        code = run_leaf.main(argv)
        captured = capfd.readouterr()
        answers.append((code, captured.out, captured.err))

    usage = "usage: run-leaf.sh <prompt-file|-> [claude args...]\n"
    assert (answers, launches, sorted(tmp.iterdir()), sorted(work.iterdir())) == (
        [(2, "", usage), (2, "", usage)], [], [], [])


def test_main_launches_one_leaf_with_the_prompt_the_model_only_when_non_empty_and_the_callers_arguments_in_order(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    head = ["-p", "do the step", "--output-format", "stream-json", "--verbose"]

    launched = []
    for claude_bin, model, extra, want in (
            (None, None, [], ["claude", *head]),
            ("", "", ["--x"], ["claude", *head, "--x"]),
            ("/stub/claude", "a model", ["--a", "", "b"],
             ["/stub/claude", *head, "--model", "a model", "--a", "", "b"])):
        for name, value in (("CLAUDE_BIN", claude_bin), ("VERI_LEAF_MODEL", model)):
            if value is None:
                monkeypatch.delenv(name, raising=False)
            else:
                monkeypatch.setenv(name, value)
        launches = []
        monkeypatch.setattr(subprocess, "Popen",
                            lambda argv, *args, launches=launches, **kwargs: _FakeLeaf(launches, argv, **kwargs))
        run_leaf.main(["prompt.txt", *extra])
        capfd.readouterr()
        tail = want[len(head) + 1:]
        launched.append(([[_with_prompt(a)[:len(head) + 1], a[len(a) - len(tail):]] for a in launches],
                         [[want[:len(head) + 1], tail]]))

    assert [got for got, _ in launched] == [want for _, want in launched]


def test_main_launch_limits_what_the_harness_loads_and_keeps_the_callers_arguments_unchanged_and_in_order_1705(
        tmp_path, monkeypatch, capfd):
    import json
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    monkeypatch.setenv("VERI_LEAF_MODEL", "sonnet")
    launches = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))
    extra = ["--permission-mode", "bypassPermissions", "--model", "haiku", "--allowed-tools", "Read,Bash"]

    run_leaf.main(["prompt.txt", *extra])
    capfd.readouterr()

    argv = launches[0]
    def value(flag):
        return argv[argv.index(flag) + 1] if flag in argv else "null"
    home = os.environ["HOME"]
    launched = json.loads(value("--settings"))
    launched.pop("hooks", None)
    assert (argv[-len(extra):], "--disable-slash-commands" in argv, "--strict-mcp-config" in argv,
            json.loads(value("--mcp-config")), launched,
            "--bare" in argv, "--model" in argv[:-len(extra)]) == (
        extra, True, True, {"mcpServers": {}},
        {"autoMemoryEnabled": False, "claudeMdExcludes": [os.path.join(home, ".claude", "CLAUDE.md")]},
        False, False)


def _launched_excludes(run_leaf, monkeypatch, capfd):
    """The `claudeMdExcludes` main launches its leaf with, from the current directory."""
    import json
    _write_prompt(pathlib.Path.cwd(), "do the step\n")
    launches = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, *args, **kwargs: _FakeLeaf(launches, argv, **kwargs))
    run_leaf.main(["prompt.txt"])
    capfd.readouterr()
    argv = launches[0]
    return json.loads(argv[argv.index("--settings") + 1])["claudeMdExcludes"]


def test_4009_a_leaf_in_a_git_working_tree_excludes_claude_md_and_claude_local_md_above_its_top_level_and_not_its_own(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".git", "sub")
    monkeypatch.chdir(work / "sub")
    above = [str(p) for p in work.parents]

    excluded = _launched_excludes(run_leaf, monkeypatch, capfd)

    assert excluded == [os.path.join(os.environ["HOME"], ".claude", "CLAUDE.md"),
                        *(os.path.join(d, name) for d in above
                          for name in ("CLAUDE.md", "CLAUDE.local.md", os.path.join(".claude", "CLAUDE.md")))]


def test_4009_a_leaf_in_a_linked_worktree_whose_git_is_a_file_excludes_the_ancestors_claude_md_and_keeps_its_own(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, "wt")
    (work / ".git").mkdir()
    (work / "CLAUDE.md").write_text("main tree's rules\n")
    linked = work / "wt"
    (linked / ".git").write_text("gitdir: %s\n" % (work / ".git" / "worktrees" / "wt"))
    (linked / "CLAUDE.md").write_text("branch's rules\n")
    monkeypatch.chdir(linked)

    excluded = _launched_excludes(run_leaf, monkeypatch, capfd)

    assert (str(work / "CLAUDE.md") in excluded, str(work / "CLAUDE.local.md") in excluded,
            str(linked / "CLAUDE.md") in excluded, str(linked / "CLAUDE.local.md") in excluded) == (
        True, True, False, False), excluded


def test_4009_a_leaf_outside_a_git_working_tree_excludes_the_global_claude_md_alone(tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, "sub")
    monkeypatch.chdir(work / "sub")
    assert not any((d / ".git").exists() for d in (work / "sub", *(work / "sub").parents))

    excluded = _launched_excludes(run_leaf, monkeypatch, capfd)

    assert excluded == [os.path.join(os.environ["HOME"], ".claude", "CLAUDE.md")]


def test_4010_the_grader_leaf_grade_unit_launches_excludes_claude_md_and_claude_local_md_in_its_working_directory(
        tmp_path, monkeypatch, capfd):
    import json
    run_leaf = importlib.import_module("veri.run_leaf")
    grade_prose = importlib.import_module("veri.grade_prose")
    leaf = importlib.import_module("veri.leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".tdd", "scripts")
    (work / "grader.conf").write_text("model=sonnet-4\n")
    (work / "unit.md").write_text("The widget is painted a deep blue.\n")
    (work / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(work / "scripts"))
    monkeypatch.setattr(grade_prose, "grader_conf", lambda: {"model": "sonnet-4"})
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    launches = []

    def run_leaf_in_process(name, prompt, *args, env=None):
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(subprocess, "Popen", lambda argv, *a, **k: _FakeLeaf(launches, argv, **k))
        run_leaf.main([prompt, *args])
        (work / ".tdd" / "grade-prose.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"result":'
            '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')
        return subprocess.CompletedProcess([name], 0)

    monkeypatch.setattr(leaf, "launch", run_leaf_in_process)

    grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")
    capfd.readouterr()

    argv = launches[0]
    assert json.loads(argv[argv.index("--settings") + 1])["claudeMdExcludes"] == [
        os.path.join(os.environ["HOME"], ".claude", "CLAUDE.md"),
        str(work / "CLAUDE.md"), str(work / "CLAUDE.local.md"), str(work / ".claude" / "CLAUDE.md")]


def test_4010_a_leaf_launched_without_the_graders_request_keeps_its_working_directorys_claude_md_and_claude_local_md(
        tmp_path, monkeypatch, capfd):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch, ".git")
    monkeypatch.delenv("VERI_LEAF_SKIP_PROJECT_CLAUDE_MD", raising=False)

    excluded = _launched_excludes(run_leaf, monkeypatch, capfd)

    assert {str(work / "CLAUDE.md"), str(work / "CLAUDE.local.md")} & set(excluded) == set(), excluded


def _stream_of_what_the_real_claude_loads(argv, home, repo):
    """A stream shaped by the 2026-10-18 observation of the real binary under each flag."""
    import json
    def flag(name):
        return argv[argv.index(name) + 1] if name in argv else None
    if "--bare" in argv:
        return [{"type": "result", "subtype": "error", "is_error": True, "result": "Not logged in"}]
    settings = json.loads(flag("--settings") or "{}")
    excluded = settings.get("claudeMdExcludes", [])
    servers = ["claude.ai Gmail", "claude.ai Slack", "claude.ai ClickUp"]
    if "--strict-mcp-config" in argv:
        servers = list(json.loads(flag("--mcp-config") or "{}").get("mcpServers", {}))
    docs = [str(home / ".claude" / "CLAUDE.md"), str(repo / "CLAUDE.md")]
    if settings.get("autoMemoryEnabled", True):
        docs.append(str(home / ".claude" / "projects" / "MEMORY.md"))
    loaded = [path for path in docs if path not in excluded]
    skills = [] if "--disable-slash-commands" in argv else ["tdd", "merge"]
    return [{"type": "system", "subtype": "init", "mcp_servers": servers, "skills": skills},
            *({"type": "attachment", "path": path} for path in loaded),
            {"type": "result", "subtype": "success", "is_error": False, "result": "ok"}]


def test_main_a_leaf_session_loads_no_skills_connectors_memory_or_user_claude_md_but_logs_in_and_reads_the_repos_claude_md_1705(
        tmp_path, monkeypatch, capfd):
    import json
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    home = pathlib.Path(os.environ["HOME"])
    launches = []

    def launch(argv, *args, **kwargs):
        stream = "".join(json.dumps(r) + "\n" for r in _stream_of_what_the_real_claude_loads(argv, home, work))
        return _FakeLeaf(launches, argv, stream=stream.encode(), **kwargs)

    monkeypatch.setattr(subprocess, "Popen", launch)

    code = run_leaf.main(["prompt.txt", "--permission-mode", "bypassPermissions"])
    records = [json.loads(line) for line in capfd.readouterr().out.splitlines() if line.startswith("{")]

    init = next(r for r in records if r.get("subtype") == "init")
    assert (code, init["skills"], init["mcp_servers"],
            [r["path"] for r in records if r["type"] == "attachment"],
            [r["is_error"] for r in records if r["type"] == "result"]) == (
        0, [], [], [str(work / "CLAUDE.md")], [False])


def test_main_a_leaf_asked_for_the_five_minute_cache_ttl_reports_five_minute_writes_and_no_one_hour_writes_1707(
        tmp_path, monkeypatch, capfd):
    import json
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    monkeypatch.delenv("FORCE_PROMPT_CACHING_5M", raising=False)
    _write_prompt(work, "do the step\n")
    launches = []

    def launch(argv, *args, **kwargs):
        five = kwargs["env"].get("FORCE_PROMPT_CACHING_5M") == "1"
        cache = {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0}
        cache["ephemeral_5m_input_tokens" if five else "ephemeral_1h_input_tokens"] = 1000
        record = {"type": "assistant", "message": {"usage": {"cache_creation": cache}}}
        return _FakeLeaf(launches, argv, stream=(json.dumps(record) + "\n").encode(), **kwargs)

    monkeypatch.setattr(subprocess, "Popen", launch)

    code = run_leaf.main(["prompt.txt"])
    records = [json.loads(line) for line in capfd.readouterr().out.splitlines() if line.startswith("{")]

    cache = records[0]["message"]["usage"]["cache_creation"]
    assert (code, cache["ephemeral_5m_input_tokens"] > 0, cache["ephemeral_1h_input_tokens"]) == (0, True, 0)


def _run_over(run_leaf, monkeypatch, capfdbinary, stream=_RESULT_STREAM, returncode=0):
    def launch(argv, *args, **kwargs):
        leaf = _FakeLeaf([], argv, stream=stream, **kwargs)
        leaf.returncode = returncode
        return leaf
    monkeypatch.setattr(subprocess, "Popen", launch)
    code = run_leaf.main(["prompt.txt"])
    return code, capfdbinary.readouterr().out


def test_main_returns_extracted_result_text(tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "Verify the test for issue 3.")

    code, out = _run_over(run_leaf, monkeypatch, capfdbinary)

    assert (code, out.endswith(b"\nVERDICT: PASS\n")) == (0, True)


def test_main_streams_raw_events_for_heartbeat(tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "Verify the test for issue 3.")

    code, out = _run_over(run_leaf, monkeypatch, capfdbinary)

    assert (code, out.startswith(_RESULT_STREAM)) == (0, True)


def test_main_propagates_leaf_exit_status(tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "Verify the test for issue 3.")

    code, _ = _run_over(run_leaf, monkeypatch, capfdbinary, returncode=1)

    assert code == 1


def test_main_maps_a_foreign_leaf_exit_status_to_2(tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "Verify the test for issue 3.")

    code, _ = _run_over(run_leaf, monkeypatch, capfdbinary, returncode=7)

    assert code == 2


def test_main_does_not_own_a_tdd_log(tmp_path, monkeypatch, capfdbinary):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, tmp = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "Verify the test for issue 3.")

    code, _ = _run_over(run_leaf, monkeypatch, capfdbinary)

    assert (code, (work / ".tdd").exists()) == (0, False)


_RULE_PHRASES = ("signal only processes you started", "by the pid you recorded")


@pytest.mark.process("a real stub claude running pkill and killall through the leaf-guard scripts on its PATH")
def test_cli_refuses_a_leafs_pkill_and_killall_before_they_signal_anything_naming_the_rule(
        tmp_path, monkeypatch, run_cli):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    tools = tmp_path / "tools"
    tools.mkdir()
    for tool in ("pkill", "killall"):
        _executable(tools / tool, f'#!/bin/sh\nprintf "%s\\n" "$*" > "{tmp_path}/{tool}-ran"\n')
    stub = _leaf_stub(tmp_path,
                      "pkill -n -f 'exp-sleep 60' > \"$VERI_TEST_SIG_DIR/pkill-out\" 2>&1\n"
                      "killall exp-sleep > \"$VERI_TEST_SIG_DIR/killall-out\" 2>&1\n")
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")

    code, _, _ = run_cli(run_leaf, ["prompt.txt"],
                         env={"CLAUDE_BIN": str(stub), "VERI_TEST_SIG_DIR": str(tmp_path)})

    problems = []
    for tool in ("pkill", "killall"):
        if (tmp_path / f"{tool}-ran").exists():
            problems.append(f"{tool} reached the signalling tool")
        said = (tmp_path / f"{tool}-out").read_text().lower()
        problems += [f"{tool} printed no {phrase!r}: {said!r}"
                     for phrase in _RULE_PHRASES if phrase not in said]
    assert (code, problems) == (0, [])


@pytest.mark.process("a real stub claude running kill $(pgrep ...) and a script running pgrep -g through the leaf-guard scripts")
def test_cli_refuses_a_leafs_kill_of_a_pgrep_substitution_naming_the_rule_while_a_script_the_leaf_runs_still_reaches_pgrep_g(
        tmp_path, monkeypatch, run_cli):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    tools = tmp_path / "tools"
    tools.mkdir()
    _executable(tools / "pgrep", f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{tmp_path}/pgrep-ran"\n')
    _executable(tmp_path / "suite.sh",
                f'#!/bin/sh\npgrep -g 0\nprintf "%s\\n" "$?" > "{tmp_path}/suite-exit"\n')
    stub = _leaf_stub(tmp_path,
                      "{ kill $(pgrep -f 'exp-sleep 60'); } > \"$VERI_TEST_PG_DIR/kill-out\" 2>&1\n"
                      "\"$VERI_TEST_PG_DIR/suite.sh\"\n")
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")

    code, _, _ = run_cli(run_leaf, ["prompt.txt"],
                         env={"CLAUDE_BIN": str(stub), "VERI_TEST_PG_DIR": str(tmp_path)})

    ran = (tmp_path / "pgrep-ran").read_text().splitlines() if (tmp_path / "pgrep-ran").exists() else []
    said = (tmp_path / "kill-out").read_text().lower()
    assert (code, [line for line in ran if "-f exp-sleep 60" in line],
            [phrase for phrase in _RULE_PHRASES if phrase not in said],
            "-g 0" in ran, (tmp_path / "suite-exit").read_text().strip()) == (0, [], [], True, "0")


SLEEP_START_POLLS = 200  # 0.05 s apart: about 10 s, well inside the process case's own timeout


@pytest.mark.process("a real stub claude killing a real sleep it started and recorded the pid of")
def test_cli_a_leaf_can_still_kill_a_pid_it_started_and_recorded(tmp_path, monkeypatch, run_cli):
    run_leaf = importlib.import_module("veri.run_leaf")
    work, _ = _workspace(tmp_path, monkeypatch)
    _write_prompt(work, "do the step\n")
    # Before it kills, the stub waits (at most SLEEP_START_POLLS polls) until its background process is the running
    # sleep itself, alive: a sleep slow to start is waited for, and one that never starts is recorded with its exit
    # code in never-started rather than surfacing as a kill error (#4243).
    stub = _leaf_stub(tmp_path,
                      "bash -c 'sleep 30 & pid=$!\n"
                      "n=0\n"
                      "until ps -o args= -p \"$pid\" | grep -q \"^[^ ]*sleep 30\\$\"; do\n"
                      "  if ! kill -0 \"$pid\" 2> /dev/null || [ \"$n\" -ge %d ]; then\n"
                      "    kill \"$pid\" 2> /dev/null; wait \"$pid\"\n"
                      "    printf \"%%s\\n\" \"$?\" > \"$VERI_TEST_OWN_DIR/never-started\"; exit 0\n"
                      "  fi\n"
                      "  n=$((n + 1)); /bin/sleep 0.05\n"
                      "done\n"
                      "env kill \"$pid\" 2> \"$VERI_TEST_OWN_DIR/kill-err\"; status=$?\n"
                      "printf \"%%s\\n\" \"$status\" > \"$VERI_TEST_OWN_DIR/kill-exit\"\n"
                      "[ \"$status\" = 0 ] || /bin/kill \"$pid\"\n"
                      "wait \"$pid\"; printf \"%%s\\n\" \"$?\" > \"$VERI_TEST_OWN_DIR/wait-exit\"'\n" % SLEEP_START_POLLS)

    code, _, _ = run_cli(run_leaf, ["prompt.txt"],
                         env={"CLAUDE_BIN": str(stub), "VERI_TEST_OWN_DIR": str(tmp_path)})

    never_started = tmp_path / "never-started"
    if never_started.exists():
        pytest.fail("the stub's background `sleep 30` never became a running sleep in %d polls: it exited %s "
                    "before it could be killed" % (SLEEP_START_POLLS, never_started.read_text().strip()),
                    pytrace=False)
    assert (code, [(tmp_path / name).read_text().strip() for name in ("kill-exit", "wait-exit", "kill-err")]) == (
        0, ["0", "143", ""])


def _cli_argv(run_cli, monkeypatch, tmp_path, prompt_arg, extra=(), stdin=""):
    run_leaf = importlib.import_module("veri.run_leaf")
    work = _prompt_workspace(tmp_path, monkeypatch, "Verify the test for issue 3.")
    launches = []

    def launch(argv, *args, **kwargs):
        return _FakeLeaf(launches, argv, stream=_RESULT_STREAM, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", launch)

    class _BytesStdin:
        @staticmethod
        def main(argv):
            sys.stdin = io.TextIOWrapper(io.BytesIO(stdin.encode()))
            return run_leaf.main(argv)

    code, out, _ = run_cli(_BytesStdin, [prompt_arg, *extra], cwd=work)
    return code, out, launches


def test_cli_passes_the_prompt_to_claude_via_dash_p_in_stream_json(tmp_path, monkeypatch, run_cli):
    code, out, launches = _cli_argv(run_cli, monkeypatch, tmp_path, "prompt.txt")

    assert (code, out.endswith("\nVERDICT: PASS\n"), [_with_prompt(a)[:6] for a in launches], len(launches)) == (
        0, True, [["claude", "-p", "Verify the test for issue 3.",
                   "--output-format", "stream-json", "--verbose"]], 1)


@pytest.mark.process("the run-leaf.sh entry point handing its arguments to a real stub claude")
def test_cli_passes_extra_arguments_through_to_claude(tmp_path, monkeypatch, run_cli):
    work = _prompt_workspace(tmp_path, monkeypatch, "Verify the test for issue 3.")
    stub = _leaf_stub(tmp_path, 'printf "%s\\n" "$@" > "$VERI_TEST_ARGV_OUT"\n')

    class _EntryPoint:
        @staticmethod
        def main(argv):
            return subprocess.run([str(SCRIPTS / "run-leaf.sh"), *argv], stdin=subprocess.DEVNULL).returncode

    code, _, _ = run_cli(_EntryPoint, ["prompt.txt", "--allowed-tools", "Read,Bash"], cwd=work,
                         env={"CLAUDE_BIN": str(stub), "VERI_TEST_ARGV_OUT": str(tmp_path / "argv")})

    assert (code, (tmp_path / "argv").read_text().splitlines()[-2:]) == (
        0, ["--allowed-tools", "Read,Bash"])


def test_cli_reads_the_prompt_from_stdin_on_dash(tmp_path, monkeypatch, run_cli):
    code, _, launches = _cli_argv(run_cli, monkeypatch, tmp_path, "-", stdin="piped prompt body")

    assert (code, [_with_prompt(argv)[2] for argv in launches]) == (0, ["piped prompt body"])
