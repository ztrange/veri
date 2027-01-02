"""Cases for the argv run-conductor.sh launches claude with, what that session loads and the status it returns."""
import importlib
import json
import os
import pathlib
import subprocess

import pytest

from conftest import SCRIPTS
from run_conductor_process_support import (
    after_update_veri,
    answering_the_claims_start_time,
    fake_claude_exiting,
    fake_claude_launch,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


@pytest.mark.parametrize("claude_bin,program", [(None, "claude"), ("", "claude"), ("fake-claude", "fake-claude")])
def test_main_launches_exactly_one_claude_with_the_fixed_print_mode_argv_and_no_prompt_element_the_prompt_on_its_stdin_its_stdout_and_stderr_inherited_and_no_new_session(
        claude_bin, program, tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    if claude_bin is None:
        monkeypatch.delenv("CLAUDE_BIN", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_BIN", claude_bin)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    spec = importlib.util.spec_from_file_location("run_conductor_launch", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    launches = after_update_veri(launches)
    assert code == 0
    observed = [{key: value for key, value in dict(launch, argv=launch["argv"][:1] + launch["argv"][-4:],
                                                   stdin=b"# the procedure, read from SKILL.md" in launch.get("stdin", b"")).items()
                 if key != "preexec_fn"}
                for launch in launches]
    assert observed == [{"argv": [program, "--permission-mode", "bypassPermissions", "--model", "opus"],
                         "stdin": True, "stdout": None, "stderr": None, "capture_output": False,
                         "start_new_session": False, "process_group": None}]


def test_main_with_no_model_variable_set_launches_claude_with_model_opus(tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    for name in ("VERI_NEW_SKILL", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(name, raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    spec = importlib.util.spec_from_file_location("run_conductor_model", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    launches = after_update_veri(launches)
    assert code == 0
    assert len(launches) == 1
    argv = launches[0]["argv"]
    assert [argv[i + 1] for i, word in enumerate(argv[:-1]) if word == "--model"] == ["opus"]


def test_main_with_veri_model_conductor_set_to_a_value_launches_claude_with_that_model(tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_MODEL_CONDUCTOR", "sonnet")
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    spec = importlib.util.spec_from_file_location("run_conductor_conductor_model", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    launches = after_update_veri(launches)
    assert code == 0
    assert len(launches) == 1
    argv = launches[0]["argv"]
    assert [argv[i + 1] for i, word in enumerate(argv[:-1]) if word == "--model"] == ["sonnet"]


def test_main_with_veri_model_conductor_set_but_empty_launches_claude_with_model_opus(tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_MODEL_CONDUCTOR", "")
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    spec = importlib.util.spec_from_file_location("run_conductor_empty_conductor_model", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    launches = after_update_veri(launches)
    assert code == 0
    assert len(launches) == 1
    argv = launches[0]["argv"]
    assert [argv[i + 1] for i, word in enumerate(argv[:-1]) if word == "--model"] == ["opus"]


def test_main_returns_claudes_own_status_128_plus_n_for_a_signal_127_naming_a_claude_that_cannot_start_and_141_for_a_claude_exiting_0_unread_past_a_pipe_buffer(
        tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure\n" + "x" * 99 + "\n" * 2000 + "y" * 200000 + "\n")
    spec = importlib.util.spec_from_file_location("run_conductor_status", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    real_run, real_popen = subprocess.run, subprocess.Popen

    def git_has_no_origin_and_no_commit(args, *a, **kwargs):
        if list(args)[:1] == ["git"]:
            empty = "" if kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding") else b""
            return subprocess.CompletedProcess(list(args), 128, empty, empty)
        return real_run(args, *a, **kwargs)

    def popen_refuses_git(args, *a, **kwargs):
        if list(args)[:1] == ["git"]:
            raise AssertionError("git started through Popen: %r" % (args,))
        return real_popen(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", git_has_no_origin_and_no_commit)
    monkeypatch.setattr(subprocess, "Popen", popen_refuses_git)
    claudes = {"exit-%d" % n: "cat > /dev/null\nexit %d\n" % n for n in (0, 1, 2, 3, 17)}
    claudes.update({"sigterm": "cat > /dev/null\nkill -TERM $$\n",
                    "sigkill": "cat > /dev/null\nkill -KILL $$\n",
                    "unread-exit-0": "exit 0\n"})
    warning = ("run-conductor: no skill commit resolvable from '%s' — running unpinned\n" % skill).encode()
    answers = {}
    for name, body in list(claudes.items()) + [("missing", None)]:
        claude = tmp_path / ("claude-" + name)
        if body is not None:
            claude.write_text("#!/bin/sh\n" + body)
            claude.chmod(0o755)
        monkeypatch.setenv("CLAUDE_BIN", str(claude))
        try:
            code = run_conductor.main(["4242"])
        except Exception as error:
            code = type(error).__name__
        captured = capfdbinary.readouterr()
        answers[name] = (code, captured.out, captured.err)
    missing = ("run-conductor: %s: command not found\n" % (tmp_path / "claude-missing")).encode()
    assert answers == {
        "exit-0": (0, b"", warning), "exit-1": (1, b"", warning), "exit-2": (2, b"", warning),
        "exit-3": (3, b"", warning), "exit-17": (17, b"", warning),
        "sigterm": (143, b"", warning), "sigkill": (137, b"", warning),
        "unread-exit-0": (141, b"", warning),
        "missing": (127, b"", warning + missing),
    }


def test_cli_launches_claude_p_for_the_issue_in_stream_json_with_bypass_permissions_exits_with_the_childs_code_hands_a_direct_launch_a_procedure_naming_nothing_orchestrate_sh_adds_ends_a_failed_snapshot_with_2_and_without_an_issue_prints_only_its_usage_line_and_exits_2(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_CONDUCTOR_CTX_BUDGET"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    scenarios = {
        "direct": (["4242"], 0, 0),
        "child-exits-17": (["4242"], 17, 0),
        "snapshot-tar-fails": (["4242"], 0, 5),
        "no-argument": ([], 0, 0),
    }
    answers = {}
    for name, (argv, child_code, tar_code) in scenarios.items():
        cwd = tmp_path / name
        cwd.mkdir()
        launches = fake_claude_exiting(monkeypatch, child_code, tar_code)
        code, out, err = run_cli(run_conductor, argv, cwd=cwd)
        answers[name] = {
            "code": code, "stdout": out, "stderr": err if name == "no-argument" else None,
            "argvs": [args[:1] + args[-4:] for args, _ in launches],
            "issue in prompt": [b"Solve issue #4242 by the procedure above." in stdin for _, stdin in launches],
            "orchestrate.sh adds": sorted({added for _, stdin in launches
                                           for added in ("orchestrate.sh", "VERI_CONDUCTOR_CTX_BUDGET", ".tdd/parked/")
                                           if added.encode() in stdin}),
            "parked": (cwd / ".tdd" / "parked").exists(),
        }
    claude = ["fake-claude", "--permission-mode", "bypassPermissions", "--model", "opus"]
    launched = {"stdout": "", "stderr": None, "argvs": [claude], "issue in prompt": [True],
                "orchestrate.sh adds": [], "parked": False}
    assert answers == {
        "direct": dict(launched, code=0),
        "child-exits-17": dict(launched, code=17),
        "snapshot-tar-fails": {"code": 2, "stdout": "", "stderr": None, "argvs": [], "issue in prompt": [],
                               "orchestrate.sh adds": [], "parked": False},
        "no-argument": {"code": 2, "stdout": "", "stderr": "usage: run-conductor.sh <issue>\n", "argvs": [],
                        "issue in prompt": [], "orchestrate.sh adds": [], "parked": False},
    }


def test_main_conductor_launch_limits_what_the_harness_loads_beside_its_permission_mode_and_model_1705(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert code == 0
    argv = launches[0][0]
    def value(flag):
        return argv[argv.index(flag) + 1] if flag in argv else "null"
    assert (argv[-4:], "--disable-slash-commands" in argv, "--strict-mcp-config" in argv,
            json.loads(value("--mcp-config")), json.loads(value("--settings")), "--bare" in argv) == (
        ["--permission-mode", "bypassPermissions", "--model", "opus"], True, True, {"mcpServers": {}},
        {"autoMemoryEnabled": False,
         "claudeMdExcludes": [os.path.join(os.path.expanduser("~"), ".claude", "CLAUDE.md")]}, False)


def test_main_conductor_launch_names_exactly_bash_read_edit_and_write_as_its_tools_ahead_of_the_permission_mode(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    launches = fake_claude_exiting(monkeypatch, 0, 0)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    argv = launches[0][0]
    at = argv.index("--tools") if "--tools" in argv else -1
    named = []
    if at >= 0:
        for item in argv[at + 1:]:
            if item.startswith("--"):
                break
            named += [part for part in item.replace(",", " ").split() if part]
    assert (code, sorted(named), argv.count("--tools"), 0 <= at < argv.index("--permission-mode"),
            argv[-4:], "--tools" in conductor_launch.context_limits()) == (
        0, ["Bash", "Edit", "Read", "Write"], 1, True,
        ["--permission-mode", "bypassPermissions", "--model", "opus"], False)


def test_main_conductor_launch_names_the_exclude_dynamic_system_prompt_sections_switch_ahead_of_the_permission_mode(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    argv = launches[0][0]
    switch = "--exclude-dynamic-system-prompt-sections"
    at = argv.index(switch) if switch in argv else -1
    assert (code, argv.count(switch), 0 <= at < argv.index("--permission-mode")) == (0, 1, True)


def test_4009_a_conductor_launched_inside_a_git_working_tree_still_excludes_the_global_claude_md_alone(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLAUDE_BIN", "fake-claude")
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "main" / ".tdd" / "wt" / "4242"
    for directory in (tmp_path / "main" / ".git", cwd / ".git"):
        directory.mkdir(parents=True)
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    argv = launches[0][0]
    assert (code, json.loads(argv[argv.index("--settings") + 1])["claudeMdExcludes"]) == (
        0, [os.path.join(os.path.expanduser("~"), ".claude", "CLAUDE.md")])


def stream_of_what_the_real_claude_loads(argv, home, repo):
    """A stream shaped by the 2026-10-18 observation of the real binary under each flag."""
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


def test_main_a_conductor_session_loads_no_skills_connectors_memory_or_user_claude_md_but_logs_in_and_reads_the_repos_claude_md_1705(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    home = pathlib.Path(os.path.expanduser("~"))
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run

    def streaming(args, *rest, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            stream = "".join(json.dumps(r) + "\n" for r in stream_of_what_the_real_claude_loads(list(args), home, cwd))
            os.write(1, stream.encode())
        if list(args)[:2] == ["gh", "api"] and "/comments?" in str(args[2]):
            return subprocess.CompletedProcess(list(args), 0, "[]" if kwargs.get("text") else b"[]", "")
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", streaming)

    code = run_conductor.main(["4242"])
    records = [json.loads(line) for line in capfdbinary.readouterr().out.decode().splitlines() if line.startswith("{")]

    init = next(r for r in records if r.get("subtype") == "init")
    assert (code, init["skills"], init["mcp_servers"],
            [r["path"] for r in records if r["type"] == "attachment"],
            [r["is_error"] for r in records if r["type"] == "result"]) == (
        0, [], [], [str(cwd / "CLAUDE.md")], [False])


def test_cli_a_frontmatter_fenced_procedure_launches_exits_0_and_reaches_the_binary_whole(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    procedure = (SCRIPTS.parent / "SKILL.md").read_bytes().rstrip(b"\n")

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, [(stdin.split(b"\n", 1)[0], stdin.startswith(procedure)) for _, stdin in launches]) == (
        0, [(b"---", True)])


def test_cli_a_launch_with_veri_model_conductor_set_records_that_model_in_tdd_issue_n_conductor_model_under_tdd_issue_2308(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_MODEL_CONDUCTOR", "sonnet")
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    record = cwd / ".tdd" / "issue-4242-conductor-model"
    assert (code, record.read_text().strip() if record.is_file() else None) == (0, "sonnet")


@pytest.mark.process("run-conductor.sh refusing a bad free-space knob as a real process, before any launch")
def test_run_conductor_sh_hands_its_arguments_to_main(tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_MIN_FREE_GB", "x")
    ran = subprocess.run([str(SCRIPTS / "run-conductor.sh"), "5"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (2, "")
    assert ran.stderr == "run-conductor: VERI_MIN_FREE_GB must be a whole number >= 0, got 'x'\n"
