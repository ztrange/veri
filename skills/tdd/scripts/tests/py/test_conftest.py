"""The search-path setup conftest.py gives every suite under tests/py, read by a suite with none of its own."""
import importlib
import json
import os
import pathlib
import re
import shlex
import signal
import subprocess
import sys
from sys import path as search_path

import pytest


def test_a_suite_with_no_path_setup_reads_scripts_from_conftest_and_imports_veri_and_script_modules():
    conftest = importlib.import_module("conftest")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    entries = [str(scripts), str(scripts / "veri")]

    assert conftest.SCRIPTS == scripts
    assert [search_path.count(entry) for entry in entries] == [1, 1]
    assert sorted(search_path[:2]) == sorted(entries)
    assert importlib.import_module("ledger").__file__ == str(scripts / "veri" / "ledger.py")
    assert importlib.import_module("veri.ledger").__file__ == str(scripts / "veri" / "ledger.py")


def test_fake_processes_given_no_answer_records_every_entry_point_by_basename_and_answers_0_with_empty_output_starting_no_process(
        fake_processes, tmp_path):
    calls = fake_processes()
    entries = ("run", "Popen", "call", "check_call", "check_output")

    answers = [getattr(subprocess, entry)(["/usr/bin/touch", str(tmp_path / entry)]) for entry in entries]

    assert calls == ["touch %s" % (tmp_path / entry) for entry in entries]
    assert [(answer.returncode, answer.stdout, answer.stderr) for answer in answers] == [(0, "", "")] * len(entries)
    assert sorted(tmp_path.iterdir()) == []


def test_fake_processes_given_an_answer_hands_run_the_line_and_its_keyword_arguments_and_refuses_every_other_entry_point_naming_the_command(
        fake_processes, tmp_path):
    asked = []

    def answer(line, **kwargs):
        asked.append((line, kwargs))
        return 3, "out", "err"

    calls = fake_processes(answer)

    ran = subprocess.run(["/usr/bin/touch", str(tmp_path / "run")], capture_output=True, text=True)

    assert asked == [("touch %s" % (tmp_path / "run"), {"capture_output": True, "text": True})]
    assert (ran.returncode, ran.stdout, ran.stderr) == (3, "out", "err")
    for entry in ("Popen", "call", "check_call", "check_output"):
        line = "touch %s" % (tmp_path / entry)
        try:
            getattr(subprocess, entry)(["/usr/bin/touch", str(tmp_path / entry)])
        except AssertionError as refused:
            assert line in str(refused), entry
        else:
            raise AssertionError("%s answered rather than refusing" % entry)
    assert calls[0] == "touch %s" % (tmp_path / "run")
    assert sorted(tmp_path.iterdir()) == []


def test_fake_processes_hands_output_back_in_the_calls_mode_merges_stderr_on_request_and_raises_on_check(
        fake_processes):
    answers = {"text": (0, b"out", b"err"), "bytes": (0, "out", "err"), "merge": (0, "out", "err"),
               "check": (3, "out", "err")}
    fake_processes(lambda line, **_: answers[line.split()[1]])

    def output(args, **kwargs):
        ran = subprocess.run(args, **kwargs)
        return ran.stdout, ran.stderr

    observed = [
        output(["tool", "text"], text=True),
        output(["tool", "text"], encoding="utf-8"),
        output(["tool", "text"], universal_newlines=True),
        output(["tool", "bytes"]),
        output(["tool", "merge"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True),
    ]

    assert observed == [("out", "err")] * 3 + [(b"out", b"err"), ("outerr", None)]
    try:
        subprocess.run(["tool", "check"], check=True, text=True)
    except subprocess.CalledProcessError as raised:
        assert (raised.returncode, raised.cmd, raised.output, raised.stderr) == (3, ["tool", "check"], "out", "err")
    else:
        raise AssertionError("a non-zero answer under check=True returned rather than raising")


def test_fake_processes_answers_picks_the_longest_matching_prefix_and_records_command_lines_and_argv_with_keyword_arguments(
        fake_processes):
    fake = fake_processes.answers({"vcs": (1, "", "plain"), "vcs rev-parse": (0, "sha\n", ""), "hub ": (1, "", "boom")})

    parsed = subprocess.run(["/usr/bin/vcs", "rev-parse", "HEAD"], capture_output=True, text=True, cwd="/x")
    other = subprocess.run(["vcs", "status"], capture_output=True, text=True)
    failed = subprocess.run(["hub", "issue", "list"], capture_output=True, text=True)

    assert [(r.returncode, r.stdout, r.stderr) for r in (parsed, other, failed)] == [
        (0, "sha\n", ""), (1, "", "plain"), (1, "", "boom")]
    assert fake.calls == ["vcs rev-parse HEAD", "vcs status", "hub issue list"]
    assert fake.seen[0] == (["/usr/bin/vcs", "rev-parse", "HEAD"], {"capture_output": True, "text": True, "cwd": "/x"})
    assert fake.argvs == [["/usr/bin/vcs", "rev-parse", "HEAD"], ["vcs", "status"], ["hub", "issue", "list"]]


def test_fake_processes_answers_records_the_extra_positional_arguments_each_entry_point_received_after_the_command(
        fake_processes):
    fake = fake_processes.answers({"tool": (0, "", "")})

    subprocess.run(["tool", "a"], 4096, cwd="/x")
    subprocess.call(["tool", "b"])
    subprocess.check_output(["tool", "c"], 1, 2)

    assert fake.rests == [(4096,), (), (1, 2)]
    assert fake.seen[0] == (["tool", "a"], {"cwd": "/x"})


def test_fake_processes_answers_hands_a_list_of_answers_out_in_turn_and_fails_naming_the_command_once_it_is_spent(
        fake_processes):
    fake_processes.answers({"vcs log": [(0, "first", ""), (0, "second", "")]})

    first = subprocess.run(["vcs", "log"], capture_output=True, text=True)
    second = subprocess.run(["vcs", "log"], capture_output=True, text=True)

    assert (first.stdout, second.stdout) == ("first", "second")
    with pytest.raises(AssertionError, match="vcs log"):
        subprocess.run(["vcs", "log"], capture_output=True, text=True)


def test_fake_processes_answers_raises_an_exception_instance_and_still_records_the_call(fake_processes):
    fake = fake_processes.answers({"missing": FileNotFoundError(2, "no such file"),
                                   "tool": [(0, "ok", ""), OSError("then it broke")]})

    with pytest.raises(FileNotFoundError):
        subprocess.run(["missing", "--version"], capture_output=True, text=True)
    assert subprocess.run(["tool"], capture_output=True, text=True).stdout == "ok"
    with pytest.raises(OSError, match="then it broke"):
        subprocess.run(["tool"], capture_output=True, text=True)
    assert fake.calls == ["missing --version", "tool", "tool"]


def test_fake_processes_answers_hands_a_callable_the_line_and_the_keyword_arguments_and_raises_on_check(fake_processes):
    handed = []

    def answer(line, **kwargs):
        handed.append((line, kwargs))
        return 4, "out", "err"

    fake_processes.answers({"tool": answer})

    with pytest.raises(subprocess.CalledProcessError) as failed:
        subprocess.run(["tool", "x"], check=True, text=True)

    assert handed == [("tool x", {"check": True, "text": True})]
    assert (failed.value.returncode, failed.value.output, failed.value.stderr) == (4, "out", "err")


def test_fake_processes_answers_fails_an_unmatched_call_naming_its_command_line_unless_a_default_answers(fake_processes):
    fake = fake_processes.answers({"vcs": (0, "", "")})

    with pytest.raises(AssertionError, match="unexpected process: curl -s http://x"):
        subprocess.run(["/usr/bin/curl", "-s", "http://x"], capture_output=True, text=True)
    assert fake.calls == ["curl -s http://x"]


def test_fake_processes_answers_given_exact_matches_only_the_whole_command_line(fake_processes):
    fake = fake_processes.answers({"vcs log": (0, "short", "")}, exact=True)

    assert subprocess.run(["vcs", "log"], capture_output=True, text=True).stdout == "short"
    with pytest.raises(AssertionError, match="unexpected process: vcs log -1"):
        subprocess.run(["vcs", "log", "-1"], capture_output=True, text=True)
    assert fake.calls == ["vcs log", "vcs log -1"]


def test_fake_processes_answers_given_exact_still_lets_a_default_answer_what_no_key_matches(fake_processes):
    fake_processes.answers({"vcs log": (0, "short", "")}, default=(3, "", "other"), exact=True)

    other = subprocess.run(["vcs", "log", "-1"], capture_output=True, text=True)

    assert (other.returncode, other.stderr) == (3, "other")


def test_fake_processes_answers_given_a_default_answers_every_unmatched_call_with_it(fake_processes):
    fake = fake_processes.answers({"vcs": (0, "g", "")}, default=(1, "", "nope"))

    unmatched = subprocess.run(["curl"], capture_output=True, text=True)

    assert (unmatched.returncode, unmatched.stderr) == (1, "nope")
    assert subprocess.run(["vcs"], capture_output=True, text=True).stdout == "g"
    assert fake.calls == ["curl", "vcs"]


def test_fake_processes_answers_call_returns_the_matched_return_code_and_records_the_call_like_run(fake_processes, tmp_path):
    fake = fake_processes.answers({"tool ok": (0, "out", ""), "tool bad": (7, "", "err")})

    assert subprocess.call(["/usr/bin/tool", "ok"], cwd=tmp_path, env={"A": "1"}, stdin=subprocess.DEVNULL) == 0
    assert subprocess.call(["tool", "bad"]) == 7
    assert fake.calls == ["tool ok", "tool bad"]
    assert fake.seen[0] == (["/usr/bin/tool", "ok"], {"cwd": tmp_path, "env": {"A": "1"}, "stdin": subprocess.DEVNULL})
    with pytest.raises(AssertionError, match="unexpected process: other"):
        subprocess.call(["other"])


def test_fake_processes_answers_check_call_returns_zero_and_raises_calledprocesserror_on_a_non_zero_code(fake_processes):
    fake = fake_processes.answers({"tool ok": (0, "", ""), "tool bad": (7, "o", "e")})

    assert subprocess.check_call(["tool", "ok"], cwd="/x") == 0
    with pytest.raises(subprocess.CalledProcessError) as failed:
        subprocess.check_call(["tool", "bad"])
    assert (failed.value.returncode, failed.value.cmd) == (7, ["tool", "bad"])
    assert fake.calls == ["tool ok", "tool bad"]
    assert fake.seen[0] == (["tool", "ok"], {"cwd": "/x"})
    with pytest.raises(AssertionError, match="unexpected process: other"):
        subprocess.check_call(["other"])


def test_fake_processes_answers_check_output_returns_stdout_in_the_calls_mode_and_raises_on_a_non_zero_code(fake_processes):
    fake = fake_processes.answers({"tool ok": (0, "out\n", "err"), "tool bad": (7, "partial", "e")})

    assert subprocess.check_output(["tool", "ok"]) == b"out\n"
    assert subprocess.check_output(["tool", "ok"], text=True) == "out\n"
    assert subprocess.check_output(["tool", "ok"], universal_newlines=True) == "out\n"
    assert subprocess.check_output(["tool", "ok"], encoding="ascii") == "out\n"
    assert subprocess.check_output(["tool", "ok"], stderr=subprocess.STDOUT, text=True) == "out\nerr"
    with pytest.raises(subprocess.CalledProcessError) as failed:
        subprocess.check_output(["tool", "bad"], text=True, input="in")
    assert (failed.value.returncode, failed.value.output) == (7, "partial")
    assert fake.seen[-1] == (["tool", "bad"], {"text": True, "input": "in"})
    with pytest.raises(AssertionError, match="unexpected process: other"):
        subprocess.check_output(["other"])


def test_fake_processes_answers_raises_an_exception_class_or_instance_from_every_entry_point_and_records_the_call(fake_processes):
    expired = subprocess.TimeoutExpired(["slow"], 5)
    fake = fake_processes.answers({"gone": OSError, "slow": expired, "seq": [OSError, (0, "", "")]})

    for entry in (subprocess.run, subprocess.call, subprocess.check_call, subprocess.check_output):
        with pytest.raises(OSError):
            entry(["gone"])
        with pytest.raises(subprocess.TimeoutExpired) as raised:
            entry(["slow"], timeout=5)
        assert raised.value is expired
    with pytest.raises(OSError):
        subprocess.call(["seq"])
    assert subprocess.call(["seq"]) == 0
    assert fake.calls == ["gone", "slow"] * 4 + ["seq", "seq"]


def test_fake_processes_answers_hands_output_back_in_the_calls_mode(fake_processes):
    fake_processes.answers({"tool": (0, "out", "err")})

    assert subprocess.run(["tool"], capture_output=True).stdout == b"out"
    assert subprocess.run(["tool"], capture_output=True, text=True).stdout == "out"


def test_fake_processes_answers_popen_is_answered_and_recorded_like_run_and_an_unexpected_command_fails_loudly(fake_processes, tmp_path):
    fake = fake_processes.answers({"tool": (3, "out", "err")})

    child = subprocess.Popen(["/usr/bin/tool", "x"], cwd=tmp_path, env={"A": "1"}, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    assert fake.calls == ["tool x"]
    assert fake.seen == [(["/usr/bin/tool", "x"], {"cwd": tmp_path, "env": {"A": "1"}, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE})]
    assert fake.popens == [child]
    assert child.pid == fake.popens[0].pid and isinstance(child.pid, int)
    assert child.returncode is None
    assert child.communicate() == (b"out", b"err")
    assert child.returncode == 3
    assert child.wait(timeout=1) == 3
    assert child.poll() == 3
    with pytest.raises(AssertionError, match="unexpected process: other"):
        subprocess.Popen(["other"])


def test_fake_processes_answers_popen_poll_and_wait_report_the_code_and_a_raising_answer_raises_from_the_constructor(fake_processes):
    fake_processes.answers({"tool": (5, "", ""), "gone": FileNotFoundError(2, "no gone")})

    waiting = subprocess.Popen(["tool"])
    polled = subprocess.Popen(["tool"])

    assert waiting.wait() == 5 and waiting.returncode == 5
    assert polled.poll() == 5 and polled.returncode == 5
    with pytest.raises(FileNotFoundError):
        subprocess.Popen(["gone"])


def test_fake_processes_answers_popen_communicate_returns_none_for_a_stream_not_piped_and_text_for_text_mode(fake_processes):
    fake_processes.answers({"tool": (0, "out", "err")})

    assert subprocess.Popen(["tool"]).communicate() == (None, None)
    assert subprocess.Popen(["tool"], stdout=subprocess.PIPE, text=True).communicate() == ("out", None)
    assert subprocess.Popen(["tool"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).communicate() == (b"outerr", None)


def test_fake_processes_answers_popen_streams_are_readable_by_line_and_stdin_collects_what_is_written(fake_processes):
    fake_processes.answers({"tool": (0, "a\nb\n", "oops")})

    child = subprocess.Popen(["tool"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    child.stdin.write("fed")
    child.stdin.close()

    assert list(child.stdout) == ["a\n", "b\n"]
    assert child.stderr.read() == "oops"
    assert child.stdin.written == "fed"
    assert subprocess.Popen(["tool"]).stdout is None
    assert subprocess.Popen(["tool"]).stdin is None


def test_fake_processes_answers_popen_communicate_records_its_input(fake_processes):
    fake_processes.answers({"tool": (0, "", "")})
    child = subprocess.Popen(["tool"], stdin=subprocess.PIPE)

    child.communicate(input=b"prompt", timeout=3)

    assert child.stdin.written == b"prompt"


def test_fake_processes_answers_popen_records_signals_and_works_as_a_context_manager_that_waits(fake_processes):
    fake_processes.answers({"tool": (9, "", "")})

    with subprocess.Popen(["tool"]) as child:
        child.terminate()
        child.kill()
        child.send_signal(signal.SIGHUP)
        assert child.signals == [signal.SIGTERM, signal.SIGKILL, signal.SIGHUP]
    assert child.returncode == 9


def child_pytest(tmp_path, probe, env, select=(), plugins=()):
    here = pathlib.Path(__file__).resolve().parent
    env = {**env, "PYTHONPATH": os.pathsep.join([str(here), str(here.parents[1])] if plugins else [str(here)])}
    loaded = [arg for plugin in plugins for arg in ("-p", plugin)]
    return subprocess.run([sys.executable, "-m", "pytest", "-p", "conftest", *loaded, "-p", "no:cacheprovider", "-q",
                           "--rootdir", str(tmp_path), *select, str(probe)],
                          env=env, cwd=tmp_path, capture_output=True, text=True)


@pytest.mark.process("a child pytest session started with ambient VERI_, CLAUDE_, GH_ and GIT_ variables")
def test_every_case_starts_with_no_veri_claude_gh_or_git_variable_set_but_veri_venv_and_its_own_legs_registry_ceiling_record_cap_file_and_budget_directory_whatever_the_shell_had(tmp_path):
    probe = tmp_path / "test_probe.py"
    seen = tmp_path / "seen.json"
    probe.write_text(
        "import json, os\n"
        "def test_probe():\n"
        "    names = [n for n in os.environ if n.startswith(('VERI_', 'CLAUDE_', 'GH_', 'GIT_'))]\n"
        "    open(%r, 'w').write(json.dumps(sorted(names)))\n" % str(seen))
    ambient = {name: "1" for name in ("VERI_ISSUE", "VERI_VENV", "CLAUDE_X", "GH_TOKEN", "GIT_DIR")}
    env = {**{k: v for k, v in os.environ.items()
              if not k.startswith("GIT_CONFIG_") and k not in ("GIT_TEMPLATE_DIR", "GIT_EXEC_PATH")}, **ambient}

    ran = child_pytest(tmp_path, probe, env)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert json.loads(seen.read_text()) == ["VERI_EVENT_STRICT", "VERI_GITHUB_STATUS_URL", "VERI_HOME", "VERI_MIN_FREE_GB", "VERI_PYTEST_LEGS", "VERI_RUN_RECORDS_INTERVAL", "VERI_TEST_BUDGET_DIR", "VERI_TEST_CAP_FILE", "VERI_TEST_CEILING_FILE", "VERI_TEST_LOAD_FILE", "VERI_TEST_TIMEOUTS_FILE", "VERI_VENV"]


@pytest.mark.process("a child pytest session started with GIT_TEMPLATE_DIR and GIT_EXEC_PATH set beside other GIT_ variables")
@pytest.mark.parametrize("kept", ["GIT_TEMPLATE_DIR", "GIT_EXEC_PATH"])
def test_a_case_still_sees_the_git_variable_make_test_sets_for_apple_git_at_the_same_value_while_other_git_variables_are_cleared(tmp_path, kept):
    probe = tmp_path / "test_probe.py"
    seen = tmp_path / "seen.json"
    probe.write_text(
        "import json, os\n"
        "def test_probe():\n"
        "    git = {n: v for n, v in os.environ.items() if n.startswith('GIT_') and not n.startswith('GIT_CONFIG_')}\n"
        "    open(%r, 'w').write(json.dumps(git))\n" % str(seen))
    ambient = {kept: str(tmp_path / "share" / "git-core"), "GIT_DIR": "1", "GIT_WORK_TREE": "1"}
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, **ambient}

    ran = child_pytest(tmp_path, probe, env)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert json.loads(seen.read_text()) == {kept: str(tmp_path / "share" / "git-core")}


@pytest.mark.process("a child pytest session started with an ambient locale")
def test_every_case_starts_under_lc_all_c_with_every_other_lc_variable_and_lang_unset_whatever_the_shell_had(tmp_path):
    probe = tmp_path / "test_probe.py"
    seen = tmp_path / "seen.json"
    probe.write_text(
        "import json, os\n"
        "def test_probe():\n"
        "    locale = {n: v for n, v in os.environ.items() if n == 'LANG' or n.startswith('LC_')}\n"
        "    open(%r, 'w').write(json.dumps(locale))\n" % str(seen))
    ambient = {"LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8", "LC_TIME": "de_DE.UTF-8"}
    env = {**os.environ, **ambient}

    ran = child_pytest(tmp_path, probe, env)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert json.loads(seen.read_text()) == {"LC_ALL": "C"}


@pytest.fixture(scope="class")
def ambient_lock_wait_marker():
    with pytest.MonkeyPatch.context() as ambient:
        ambient.setenv("PYTEST_LEG_LOCK_WAIT_MARKER", "/tmp/ambient-marker")
        yield


def test_4845_a_case_starts_without_the_ambient_pytest_leg_lock_wait_marker_set_before_hermetic_environment_ran(ambient_lock_wait_marker):
    assert os.environ.get("PYTEST_LEG_LOCK_WAIT_MARKER") is None


@pytest.mark.process("a child pytest session whose case runs a real git against an https remote")
def test_a_medium_cases_git_still_refuses_a_remote_url_after_the_fixture_clears_git_variables_because_it_restores_the_offline_git_settings(tmp_path):
    probe = tmp_path / "test_probe.py"
    seen = tmp_path / "seen.json"
    probe.write_text(
        "import json, subprocess\n"
        "import pytest\n"
        "@pytest.mark.process('git against an https remote')\n"
        "def test_probe():\n"
        "    ran = subprocess.run(['git', 'ls-remote', 'https://127.0.0.1:1/x.git'], capture_output=True, text=True)\n"
        "    open(%r, 'w').write(json.dumps(ran.stderr))\n" % str(seen))
    offline = {"GIT_CONFIG_COUNT": "2",
               "GIT_CONFIG_KEY_0": "protocol.allow", "GIT_CONFIG_VALUE_0": "never",
               "GIT_CONFIG_KEY_1": "protocol.file.allow", "GIT_CONFIG_VALUE_1": "always"}
    env = {**os.environ, **offline}

    ran = child_pytest(tmp_path, probe, env)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "not allowed" in json.loads(seen.read_text())


@pytest.mark.process("a child pytest session started from the repository root and again from skills/tdd/scripts")
def test_a_case_reading_a_cwd_relative_path_gives_the_same_outcome_started_from_the_repository_root_as_from_skills_tdd_scripts(tmp_path):
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pathlib\n"
        "def test_probe():\n"
        "    assert pathlib.Path('Makefile').is_file()\n")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    env = {**os.environ, "PYTHONPATH": str(pathlib.Path(__file__).resolve().parent)}

    def started_from(cwd):
        return subprocess.run([sys.executable, "-m", "pytest", "-p", "conftest", "-p", "no:cacheprovider", "-q",
                               "--rootdir", str(tmp_path), str(probe)],
                              env=env, cwd=cwd, capture_output=True, text=True).returncode

    outcomes = {"repository root": started_from(scripts.parents[2]), "skills/tdd/scripts": started_from(scripts)}

    assert outcomes["skills/tdd/scripts"] == outcomes["repository root"], outcomes


@pytest.mark.process("a child pytest session started from the repository root and again from skills/tdd/scripts with a relative test path")
def test_the_path_setup_case_gives_the_same_outcome_started_from_skills_tdd_scripts_with_a_relative_path_as_from_the_repository_root():
    scripts = pathlib.Path(__file__).resolve().parents[2]
    case = "test_conftest.py::test_a_suite_with_no_path_setup_reads_scripts_from_conftest_and_imports_veri_and_script_modules"

    def started_from(cwd, path):
        return subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "%s/%s" % (path, case)],
                              cwd=cwd, capture_output=True, text=True).returncode

    outcomes = {"repository root": started_from(scripts.parents[2], "skills/tdd/scripts/tests/py"),
                "skills/tdd/scripts": started_from(scripts, "tests/py")}

    assert outcomes["skills/tdd/scripts"] == outcomes["repository root"], outcomes


@pytest.mark.process("a real sleep launched through the process-case PATH shim by a parent that only names push_branch in its arguments")
def test_a_process_case_whose_sleep_parent_only_names_push_branch_in_its_arguments_is_not_failed_for_reaching_the_push_backoff():
    done = subprocess.run(["sh", "-c", "sleep 0; echo $?", "push_branch"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    assert (done.returncode, done.stdout, done.stderr) == (0, b"0\n", b"")


@pytest.mark.process("a child pytest session whose process case starts push-branch.sh against an unreachable origin with VERI_PUSH_BACKOFF unset")
def test_a_process_case_that_starts_push_branch_sh_into_its_backoff_without_veri_push_backoff_fails_at_teardown_naming_the_case(tmp_path):
    repo = tmp_path / "run"
    repo.mkdir()
    for args in (["init", "-q", "-b", "main"], ["commit", "-q", "--allow-empty", "-m", "initial"],
                 ["checkout", "-q", "-b", "tdd/1376-probe"], ["remote", "add", "origin", str(tmp_path / "no-such-remote.git")]):
        done = subprocess.run(["git", "-C", str(repo), "-c", "user.name=veri", "-c", "user.email=veri@example.test", *args],
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import os, subprocess\n"
        "import pytest\n"
        "@pytest.mark.process('push-branch.sh pushing to an unreachable origin')\n"
        "def test_probe():\n"
        "    env = {**os.environ, 'VERI_HOME': %r, 'VERI_PUSH_RETRIES': '1', 'VERI_ISSUE': '1376', 'VERI_ACTOR': 'conductor'}\n"
        "    subprocess.run([%r], cwd=%r, env=env, capture_output=True)\n"
        % (os.environ["VERI_HOME"], str(pathlib.Path(__file__).resolve().parents[2] / "push-branch.sh"), str(repo)))

    ran = child_pytest(tmp_path, probe, os.environ)

    output = ran.stdout + ran.stderr
    assert ran.returncode == 1, output
    assert "1 passed, 1 error" in output, output
    assert "test_probe.py::test_probe reached the push backoff without setting VERI_PUSH_BACKOFF" in output, output


@pytest.mark.process("a child pytest session with a scratch HOME whose cases write a run journal under ~/.veri/runs and under their own VERI_HOME")
def test_5150_a_case_that_leaves_a_new_file_under_the_starting_homes_veri_runs_fails_at_teardown_naming_it_and_the_path_while_a_case_writing_under_its_own_veri_home_passes(tmp_path):
    home = tmp_path / "home"
    earlier = home / ".veri" / "runs" / "ztrange-veri" / "1.jsonl"
    earlier.parent.mkdir(parents=True)
    earlier.write_text("{}\n")
    leaked = home / ".veri" / "runs" / "acme-widgets" / "7.jsonl"
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import os, pathlib\n"
        "def journal(root):\n"
        "    path = pathlib.Path(root) / 'runs' / 'acme-widgets' / '7.jsonl'\n"
        "    path.parent.mkdir(parents=True)\n"
        "    path.write_text('{}')\n"
        "def test_leaks():\n"
        "    journal(os.path.expanduser('~/.veri'))\n"
        "def test_own_home():\n"
        "    journal(os.environ['VERI_HOME'])\n")

    ran = child_pytest(tmp_path, probe, {**os.environ, "HOME": str(home)})

    output = ran.stdout + ran.stderr
    assert ran.returncode == 1, output
    assert "2 passed, 1 error" in output, output
    assert "ERROR test_probe.py::test_leaks" in output, output
    assert str(leaked.parent) in output, output
    assert "test_probe.py::test_own_home" not in output, output


@pytest.mark.process("a child pytest session with a scratch HOME whose case writes a journal and a temp file into a slug directory present at session start")
def test_5150_a_case_that_writes_a_new_file_into_a_slug_directory_under_the_starting_homes_veri_runs_that_existed_at_session_start_passes(tmp_path):
    home = tmp_path / "home"
    slug = home / ".veri" / "runs" / "ztrange-veri"
    slug.mkdir(parents=True)
    (slug / "1.jsonl").write_text("{}\n")
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import os, pathlib\n"
        "def test_live_run_writes():\n"
        "    slug = pathlib.Path(os.path.expanduser('~/.veri/runs/ztrange-veri'))\n"
        "    (slug / '5151.jsonl').write_text('{}')\n"
        "    (slug / '.5151.metrics.json.tmp').write_text('{}')\n"
        "    (slug.parent / '.90.metrics.json.tmp').write_text('{}')\n")

    ran = child_pytest(tmp_path, probe, {**os.environ, "HOME": str(home)})

    output = ran.stdout + ran.stderr
    assert ran.returncode == 0, output
    assert "1 passed" in output, output


@pytest.mark.process("a child pytest session started with VERI_HOME naming a scratch directory whose runs/ a case writes a journal under")
def test_a_child_session_whose_case_writes_a_journal_under_the_shell_veri_homes_runs_fails_at_session_end_naming_the_entry(tmp_path):
    shell_home = tmp_path / "shell-veri-home"
    shell_home.mkdir()
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pathlib\n"
        "def test_leaks():\n"
        "    path = pathlib.Path(%r) / 'runs' / 'acme-widgets' / '1.jsonl'\n"
        "    path.parent.mkdir(parents=True)\n"
        "    path.write_text('{}')\n" % str(shell_home))

    ran = child_pytest(tmp_path, probe, {**os.environ, "VERI_HOME": str(shell_home)})

    output = ran.stdout + ran.stderr
    assert ran.returncode != 0, output
    assert "acme-widgets" in output, output


@pytest.mark.process("a child pytest session with a scratch HOME and no VERI_HOME whose session fixture writes a journal under ~/.veri/runs at teardown")
def test_5919_a_child_session_with_veri_home_unset_whose_session_teardown_writes_under_home_veri_runs_fails_naming_the_entry(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pathlib, pytest\n"
        "@pytest.fixture(scope='session')\n"
        "def late_writer():\n"
        "    yield\n"
        "    path = pathlib.Path('~/.veri/runs/acme-widgets/1.jsonl').expanduser()\n"
        "    path.parent.mkdir(parents=True)\n"
        "    path.write_text('{}')\n"
        "def test_passes(late_writer):\n"
        "    pass\n")
    env = {k: v for k, v in os.environ.items() if k != "VERI_HOME"}

    ran = child_pytest(tmp_path, probe, {**env, "HOME": str(home)})

    output = ran.stdout + ran.stderr
    assert ran.returncode != 0, output
    assert "acme-widgets" in output, output


@pytest.mark.process("a child pytest session started with VERI_HOME naming a scratch directory whose runs/<slug>/ exists and a case adds a journal there")
def test_5919_a_journal_written_into_a_runs_entry_already_present_at_session_start_does_not_fail_the_session(tmp_path):
    shell_home = tmp_path / "shell-veri-home"
    (shell_home / "runs" / "acme-widgets").mkdir(parents=True)
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pathlib\n"
        "def test_adds():\n"
        "    (pathlib.Path(%r) / 'runs' / 'acme-widgets' / '2.jsonl').write_text('{}')\n" % str(shell_home))

    ran = child_pytest(tmp_path, probe, {**os.environ, "VERI_HOME": str(shell_home)})

    output = ran.stdout + ran.stderr
    assert ran.returncode == 0, output
    assert "1 passed" in output, output


@pytest.mark.process("a child pytest session with a scratch HOME whose case writes a run journal under ~/.veri/runs")
def test_5150_the_leaked_run_file_guards_own_teardown_failure_message_names_the_leaking_cases_node_id(tmp_path):
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pathlib\n"
        "def test_leaks():\n"
        "    path = pathlib.Path('~/.veri/runs/acme-widgets/7.jsonl').expanduser()\n"
        "    path.parent.mkdir(parents=True)\n"
        "    path.write_text('{}')\n")

    ran = child_pytest(tmp_path, probe, {**os.environ, "HOME": str(tmp_path / "home")})

    output = ran.stdout + ran.stderr
    raised = [line for line in output.splitlines() if line.startswith("E ") and "AssertionError" in line]
    assert len(raised) == 1, output
    assert "test_probe.py::test_leaks" in raised[0], output


@pytest.mark.process("a child pytest session whose unmarked and tree_audit-marked cases list a repository directory")
def test_an_unmarked_case_that_lists_a_repository_directory_outside_its_tmp_path_fails_naming_the_case_and_the_directory_while_a_tree_audit_case_passes(tmp_path):
    listed = pathlib.Path(__file__).resolve().parent
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import os\n"
        "import pytest\n"
        "def test_unmarked():\n"
        "    os.listdir(%r)\n"
        "@pytest.mark.tree_audit('the tests directory')\n"
        "def test_marked():\n"
        "    os.listdir(%r)\n" % (str(listed), str(listed)))

    ran = child_pytest(tmp_path, probe, os.environ)

    output = ran.stdout + ran.stderr
    assert ran.returncode != 0, output
    assert "FAILED test_probe.py::test_unmarked" in output, output
    assert "lists the repository directory %s" % listed in output, output
    assert "test_probe.py::test_marked" not in output, output


@pytest.mark.process("a child pytest session whose unmarked, faking and process-marked cases read pid_file's process listing")
def test_2832_an_unmarked_case_that_reaches_pid_files_real_process_listing_fails_naming_it_while_a_case_that_fakes_it_passes_and_a_process_case_may_read_it(tmp_path):
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pytest\n"
        "from veri import pid_file\n"
        "def test_unmarked():\n"
        "    pid_file.starting_runs(%r)\n"
        "def test_faked(monkeypatch):\n"
        "    monkeypatch.setattr(pid_file, 'conductors', lambda: [])\n"
        "    assert pid_file.starting_runs(%r) == []\n"
        "@pytest.mark.process('the real ps')\n"
        "def test_process():\n"
        "    pid_file.starting_runs(%r)\n" % (str(tmp_path), str(tmp_path), str(tmp_path)))

    ran = child_pytest(tmp_path, probe, os.environ)

    output = ran.stdout + ran.stderr
    assert ran.returncode != 0, output
    assert "FAILED test_probe.py::test_unmarked" in output, output
    assert "process listing" in output, output
    assert "test_probe.py::test_faked" not in output, output
    assert "test_probe.py::test_process" not in output, output
    assert "1 failed, 2 passed" in output, output


@pytest.mark.process("a child pytest session whose unmarked case reaches the process listing through watch_runs's own pid_file import")
def test_2832_an_unmarked_case_that_reaches_the_process_listing_through_the_pid_file_module_watch_runs_imports_fails_naming_it(tmp_path):
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import importlib\n"
        "def test_unmarked():\n"
        "    watch_runs = importlib.import_module('veri.watch_runs')\n"
        "    watch_runs.pid_file.starting_runs(%r)\n" % str(tmp_path))

    ran = child_pytest(tmp_path, probe, os.environ)

    output = ran.stdout + ran.stderr
    assert ran.returncode != 0, output
    assert "FAILED test_probe.py::test_unmarked" in output, output
    assert "process listing" in output, output


@pytest.mark.process("a child pytest session run with the unit recipe's own -m selection over an unmarked, a process and a tree_audit case")
def test_the_unit_recipes_selection_runs_only_the_unmarked_case_and_deselects_the_process_and_tree_audit_cases(tmp_path):
    makefile = pathlib.Path(__file__).resolve().parents[5] / "Makefile"
    recipe = re.search(r"^unit: PY_SELECT = (.*)$", makefile.read_text(), re.M).group(1)
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pytest\n"
        "def test_unmarked():\n"
        "    pass\n"
        "@pytest.mark.process('a probe process')\n"
        "def test_process():\n"
        "    raise SystemExit(1)\n"
        "@pytest.mark.tree_audit('a probe sweep')\n"
        "def test_tree_audit():\n"
        "    raise SystemExit(1)\n")

    ran = child_pytest(tmp_path, probe, os.environ, shlex.split(recipe))

    output = ran.stdout + ran.stderr
    assert ran.returncode == 0, output
    assert "1 passed, 2 deselected" in output, output


@pytest.mark.process("a child pytest session run with --timeout=30 over an unmarked, a process and a process case with its own timeout mark")
def test_a_process_case_without_its_own_timeout_mark_gets_90_s_while_an_unmarked_case_keeps_the_session_timeout_and_an_explicit_mark_wins(tmp_path):
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pytest\n"
        "def seen(request):\n"
        "    mark = request.node.get_closest_marker('timeout')\n"
        "    print('TIMEOUT %s %s' % (request.node.name, mark.args[0] if mark else 'session'))\n"
        "def test_unmarked(request):\n"
        "    seen(request)\n"
        "@pytest.mark.process('a probe process')\n"
        "def test_process(request):\n"
        "    seen(request)\n"
        "@pytest.mark.process('a probe process')\n"
        "@pytest.mark.timeout(5)\n"
        "def test_explicit(request):\n"
        "    seen(request)\n")

    ran = child_pytest(tmp_path, probe, os.environ, ["--timeout=30", "-s"])

    output = ran.stdout + ran.stderr
    assert ran.returncode == 0, output
    assert sorted(re.findall(r"TIMEOUT \S+ \S+", ran.stdout)) == [
        "TIMEOUT test_explicit 5", "TIMEOUT test_process 90", "TIMEOUT test_unmarked session"], output


@pytest.mark.process("a child pytest session run with --timeout=30 over a tree_audit case and a tree_audit case with its own timeout mark")
def test_a_tree_audit_case_without_its_own_timeout_mark_gets_90_s_and_an_explicit_mark_wins_3662(tmp_path):
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pytest\n"
        "def seen(request):\n"
        "    mark = request.node.get_closest_marker('timeout')\n"
        "    print('TIMEOUT %s %s' % (request.node.name, mark.args[0] if mark else 'session'))\n"
        "@pytest.mark.tree_audit('a probe sweep')\n"
        "def test_audit(request):\n"
        "    seen(request)\n"
        "@pytest.mark.tree_audit('a probe sweep')\n"
        "@pytest.mark.timeout(5)\n"
        "def test_audit_explicit(request):\n"
        "    seen(request)\n")

    ran = child_pytest(tmp_path, probe, os.environ, ["--timeout=30", "-s"])

    output = ran.stdout + ran.stderr
    assert ran.returncode == 0, output
    assert sorted(re.findall(r"TIMEOUT \S+ \S+", ran.stdout)) == [
        "TIMEOUT test_audit 90", "TIMEOUT test_audit_explicit 5"], output


@pytest.mark.process("a child pytest session whose parametrized pair and third case each write a file into their tmp_path")
def test_each_case_gets_a_private_empty_tmp_path_that_exists_and_a_file_left_in_one_is_absent_from_the_next(tmp_path):
    seen = tmp_path / "seen.txt"
    probe = tmp_path / "test_probe.py"
    probe.write_text(
        "import pathlib\n"
        "import pytest\n"
        "SEEN = pathlib.Path(%r)\n"
        "def check(tmp_path):\n"
        "    assert tmp_path.exists() and tmp_path.is_dir()\n"
        "    assert list(tmp_path.iterdir()) == []\n"
        "    (tmp_path / 'left.txt').write_text('left')\n"
        "    with SEEN.open('a') as log:\n"
        "        log.write(str(tmp_path) + '\\n')\n"
        "@pytest.mark.parametrize('n', [1, 2])\n"
        "def test_pair(tmp_path, n):\n"
        "    check(tmp_path)\n"
        "def test_third(tmp_path):\n"
        "    check(tmp_path)\n" % str(seen))

    ran = child_pytest(tmp_path, probe, os.environ, plugins=["private_tmp_path"])

    output = ran.stdout + ran.stderr
    assert ran.returncode == 0, output
    assert "3 passed" in output, output
    paths = seen.read_text().split()
    assert len(paths) == 3 and len(set(paths)) == 3, paths


@pytest.mark.process("a child pytest session whose case runs a real git config over inherited safe.directory entries")
def test_6051_a_case_that_runs_git_after_hermetic_environment_still_sees_every_inherited_safe_directory_entry(tmp_path):
    probe = tmp_path / "test_probe.py"
    seen = tmp_path / "seen.json"
    probe.write_text(
        "import json, subprocess\n"
        "import pytest\n"
        "@pytest.mark.process('git config over the command scope')\n"
        "def test_probe():\n"
        "    ran = subprocess.run(['git', 'config', '--show-scope', '--get-all', 'safe.directory'],\n"
        "                         capture_output=True, text=True)\n"
        "    open(%r, 'w').write(json.dumps(ran.stdout.splitlines()))\n" % str(seen))
    inherited = [("safe.directory", "/planted/second"), ("protocol.allow", "never"),
                 ("safe.directory", "/planted/first")]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
    env["GIT_CONFIG_COUNT"] = str(len(inherited))
    for number, (key, value) in enumerate(inherited):
        env["GIT_CONFIG_KEY_%d" % number], env["GIT_CONFIG_VALUE_%d" % number] = key, value

    ran = child_pytest(tmp_path, probe, env)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert [line for line in json.loads(seen.read_text()) if line.startswith("command\t")] == [
        "command\t/planted/second", "command\t/planted/first"]


@pytest.mark.process("a child pytest session whose case runs a real git config over settings inherited through GIT_CONFIG_GLOBAL, GIT_CONFIG_SYSTEM and GIT_CONFIG_PARAMETERS")
def test_6051_a_case_that_runs_git_after_hermetic_environment_sees_no_setting_inherited_through_git_config_global_system_or_parameters(tmp_path):
    probe = tmp_path / "test_probe.py"
    seen = tmp_path / "seen.json"
    look = ["git", "config", "--get-regexp", "^planted[.]"]
    probe.write_text(
        "import json, subprocess\n"
        "import pytest\n"
        "@pytest.mark.process('git config over every scope')\n"
        "def test_probe():\n"
        "    ran = subprocess.run(%r, capture_output=True, text=True)\n"
        "    open(%r, 'w').write(json.dumps([ran.returncode, ran.stdout.splitlines()]))\n" % (look, str(seen)))
    for scope in ("global", "system"):
        (tmp_path / scope).write_text("[planted]\n\t%s = yes\n" % scope)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
    env.update(GIT_CONFIG_GLOBAL=str(tmp_path / "global"), GIT_CONFIG_SYSTEM=str(tmp_path / "system"),
               GIT_CONFIG_PARAMETERS="'planted.parameters=yes'")
    inherited = subprocess.run(look, env=env, cwd=tmp_path, capture_output=True, text=True)
    assert inherited.stdout.splitlines() == ["planted.system yes", "planted.global yes", "planted.parameters yes"]

    ran = child_pytest(tmp_path, probe, env)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert json.loads(seen.read_text()) == [1, []]


@pytest.mark.process("the gh stub serve_through_gh puts on PATH, asked for the open issues and pull requests")
def test_6315_the_gh_stub_answers_a_header_bearing_read_of_the_open_issues_and_pull_requests_with_an_untagged_head_and_the_listing(
        tmp_path, monkeypatch):
    conftest = importlib.import_module("conftest")
    prs = tmp_path / "prs.json"
    prs.write_text('[{"number": 70}]')
    conftest.serve_through_gh(tmp_path / "listing", monkeypatch, prs=prs)([(0, "7\n")])
    paths = ("repos/{owner}/{repo}/issues?state=open", "repos/{owner}/{repo}/pulls?state=open")

    runs = [subprocess.run(["gh", "api", "-i", path], capture_output=True, text=True) for path in paths]

    assert [run.returncode for run in runs] == [0, 0]
    heads, bodies = zip(*(re.split(r"\r?\n\r?\n", run.stdout, maxsplit=1) for run in runs), strict=True)
    assert [head.startswith("HTTP/") and "etag:" not in head.lower() for head in heads] == [True, True]
    assert [[entry["number"] for entry in json.loads(body)] for body in bodies] == [[7], [70]]
