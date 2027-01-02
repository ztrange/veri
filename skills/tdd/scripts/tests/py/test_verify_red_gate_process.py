"""Cases for veri/verify.py that start a real process: verify.sh red and the lint gate of its test command."""
import os
import subprocess
import sys

import pytest

from conftest import INTERPRETER_VENV
from test_supervise_process import checked_step
from verify_process_support import (
    SCRIPTS,
    based,
    no_ambient_leaf_args,  # noqa: F401
    with_origin_head,
)


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a real lint gate and a real test runner, around a stub claude")
def test_verify_sh_red_whose_lint_gate_fails_on_its_tree_but_passes_without_it_exits_1_with_a_gate_reason_and_launches_no_verifier(
        tmp_path):
    with_origin_head(tmp_path)
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def commit(message):
        for argv in (["add", "-A"], ["commit", "-q", "-m", message]):
            subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, env={**os.environ, **identity})

    (tmp_path / "tests").mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "lint.sh").write_text(
        "if grep -n '^ *unused = ' tests/test_slugify.py; then\n"
        "  echo \"tests/test_slugify.py:3: F841 local variable 'unused' is assigned to but never used\"; exit 1\n"
        "fi\n")
    (tmp_path / "run-tests.sh").write_text("echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'\nexit 1\n")
    (tmp_path / "tests" / "test_slugify.py").write_text("def test_other():\n    assert True\n")
    commit("base")
    (tmp_path / "tests" / "test_slugify.py").write_text(
        "def test_other():\n    assert True\n\n\ndef test_lowercases():\n    unused = 1\n    assert 1 == 2\n")
    commit("red")
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh lint.sh && sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "tests/test_slugify.py", "test_lowercases"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    first = done.stdout.splitlines()[0] if done.stdout else ""
    assert (done.returncode, first.startswith("GATE:"), "sh lint.sh" in first, "F841" in first,
            launched.exists()) == (1, True, True, True, False), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a typecheck gate and a real test runner, around a stub claude")
def test_red_gate_still_refuses_ts2307_with_another_error(tmp_path):
    with_origin_head(tmp_path)
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def commit(message):
        for argv in (["add", "-A"], ["commit", "-q", "-m", message]):
            subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, env={**os.environ, **identity})

    (tmp_path / "src").mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "typecheck.sh").write_text(
        "if [ -e src/a.test.ts ]; then\n"
        "  echo \"src/a.test.ts(2,34): error TS2307: Cannot find module './a' or its corresponding type declarations.\"\n"
        "  echo \"src/a.test.ts(5,9): error TS2322: Type 'string' is not assignable to type 'number'.\"\n"
        "  exit 1\n"
        "fi\n")
    (tmp_path / "test.sh").write_text("echo 'FAILED src/a.test.ts - boom'\nexit 1\n")
    commit("base")
    (tmp_path / "src" / "a.test.ts").write_text("import { a } from './a'\n")
    commit("red")
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh typecheck.sh && sh test.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "src/a.test.ts", "a"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    first = done.stdout.splitlines()[0] if done.stdout else ""
    assert (done.returncode, first.startswith("GATE: sh typecheck.sh fails on the Red's tree"),
            launched.exists()) == (1, True, False), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a typecheck gate and a real test runner, around a stub claude")
def test_red_gate_lets_a_ts2307_only_typecheck_failure_through_to_the_verifier(tmp_path):
    with_origin_head(tmp_path)
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def commit(message):
        for argv in (["add", "-A"], ["commit", "-q", "-m", message]):
            subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, env={**os.environ, **identity})

    (tmp_path / "src").mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "typecheck.sh").write_text(
        "if [ -e src/a.test.ts ]; then\n"
        "  echo \"src/a.test.ts(2,34): error TS2307: Cannot find module './a' or its corresponding type declarations.\"\n"
        "  exit 1\n"
        "fi\n")
    (tmp_path / "test.sh").write_text("echo 'FAILED src/a.test.ts - boom'\nexit 1\n")
    commit("base")
    (tmp_path / "src" / "a.test.ts").write_text("import { a } from './a'\n")
    commit("red")
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh typecheck.sh && sh test.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "src/a.test.ts", "a"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (done.returncode, "GATE:" in done.stdout, launched.exists()) == (0, False, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a typecheck gate and a real test runner, around a stub claude")
def test_red_gate_lets_a_ts2305_only_typecheck_failure_through_to_the_verifier(tmp_path):
    with_origin_head(tmp_path)
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def commit(message):
        for argv in (["add", "-A"], ["commit", "-q", "-m", message]):
            subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, env={**os.environ, **identity})

    (tmp_path / "src").mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "typecheck.sh").write_text(
        "if [ -e src/a.test.ts ]; then\n"
        "  echo \"src/a.test.ts(2,34): error TS2305: Module './a' has no exported member 'b'.\"\n"
        "  exit 1\n"
        "fi\n")
    (tmp_path / "test.sh").write_text("echo 'FAILED src/a.test.ts - boom'\nexit 1\n")
    commit("base")
    (tmp_path / "src" / "a.test.ts").write_text("import { b } from './a'\n")
    commit("red")
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh typecheck.sh && sh test.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "src/a.test.ts", "a"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (done.returncode, "GATE:" in done.stdout, launched.exists()) == (0, False, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a passing lint gate and a real test runner, around a stub claude")
def test_verify_sh_red_whose_lint_gate_passes_and_whose_only_failure_is_the_target_test_launches_the_verifier_and_its_pass_stands(
        tmp_path):
    head = with_origin_head(tmp_path)
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "lint.sh").write_text("echo 'lint: all clean'\n")
    (tmp_path / "run-tests.sh").write_text("echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'\nexit 1\n")
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh lint.sh && sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "tests/test_slugify.py", "test_lowercases"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (done.returncode, "GATE:" in done.stdout, launched.exists()) == (0, False, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a passing lint gate, an empty segment and a real test runner, around a stub claude")
def test_verify_sh_red_whose_test_command_has_an_empty_gate_segment_runs_and_reports_no_empty_gate_and_launches_the_verifier(
        tmp_path):
    head = with_origin_head(tmp_path)
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "lint.sh").write_text("echo 'lint: all clean'\n")
    (tmp_path / "run-tests.sh").write_text("echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'\nexit 1\n")
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh lint.sh && && sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "tests/test_slugify.py", "test_lowercases"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (done.returncode, "GATE:" in done.stdout, launched.exists()) == (0, False, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a real lint gate and a real test runner, around a stub claude")
def test_verify_sh_red_whose_lint_gate_written_with_surrounding_whitespace_fails_exits_1_with_a_gate_reason_naming_the_trimmed_command(
        tmp_path):
    with_origin_head(tmp_path)
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def commit(message):
        for argv in (["add", "-A"], ["commit", "-q", "-m", message]):
            subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, env={**os.environ, **identity})

    (tmp_path / "tests").mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "lint.sh").write_text(
        "if grep -n '^ *unused = ' tests/test_slugify.py; then\n"
        "  echo \"tests/test_slugify.py:3: F841 local variable 'unused' is assigned to but never used\"; exit 1\n"
        "fi\n")
    (tmp_path / "run-tests.sh").write_text("echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'\nexit 1\n")
    (tmp_path / "tests" / "test_slugify.py").write_text("def test_other():\n    assert True\n")
    commit("base")
    (tmp_path / "tests" / "test_slugify.py").write_text(
        "def test_other():\n    assert True\n\n\ndef test_lowercases():\n    unused = 1\n    assert 1 == 2\n")
    commit("red")
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "   sh lint.sh   && sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "tests/test_slugify.py", "test_lowercases"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    first = done.stdout.splitlines()[0] if done.stdout else ""
    assert (done.returncode, first.startswith("GATE: sh lint.sh fails on the Red's tree")) == (1, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a failing lint gate printing a padded line and a real test runner, around a stub claude")
def test_verify_sh_red_whose_failing_lint_gate_prints_its_offending_line_padded_with_whitespace_exits_1_with_that_line_trimmed(
        tmp_path):
    head = with_origin_head(tmp_path)
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "lint.sh").write_text(
        "echo \"   tests/test_slugify.py:3: F841 local variable 'unused' is never used   \"\nexit 1\n")
    (tmp_path / "run-tests.sh").write_text("echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'\nexit 1\n")
    claude = tmp_path / "claude-pass"
    claude.write_text("#!/bin/sh\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh lint.sh && sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "tests/test_slugify.py", "test_lowercases"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    first = done.stdout.splitlines()[0] if done.stdout else ""
    assert (done.returncode, first) == (
        1, "GATE: sh lint.sh fails on the Red's tree: tests/test_slugify.py:3: F841 local variable 'unused' is never used"
    ), done.stdout + done.stderr


@pytest.mark.process("verify.sh green run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a failing lint gate and a real test runner, around a stub claude")
def test_verify_sh_green_with_the_same_test_command_whose_lint_gate_fails_is_not_refused_with_a_gate_reason_and_launches_the_verifier(
        tmp_path):
    head = with_origin_head(tmp_path)
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "lint.sh").write_text("echo \"tests/test_slugify.py:3: F841 local variable 'unused' is never used\"; exit 1\n")
    (tmp_path / "run-tests.sh").write_text("echo 'all passed'\n")
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh lint.sh && sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "--fast-cmd", "make unit", "green", "spec.md", "tests/test_slugify.py"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (done.returncode, "GATE:" in done.stdout, launched.exists()) == (0, False, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD chains a lint gate red on both trees and a real test runner, around a stub claude")
def test_verify_sh_red_whose_lint_gate_fails_on_the_tree_without_the_red_too_exits_2_naming_the_gate_as_red_before_the_red_and_launches_no_verifier(
        tmp_path):
    with_origin_head(tmp_path)
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def commit(message):
        for argv in (["add", "-A"], ["commit", "-q", "-m", message]):
            subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, env={**os.environ, **identity})

    (tmp_path / "tests").mkdir()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "lint.sh").write_text("echo 'src/legacy.py:9: E999 syntax error'\nexit 1\n")
    (tmp_path / "run-tests.sh").write_text("echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'\nexit 1\n")
    (tmp_path / "tests" / "test_slugify.py").write_text("def test_other():\n    assert True\n")
    commit("base")
    (tmp_path / "tests" / "test_slugify.py").write_text(
        "def test_other():\n    assert True\n\n\ndef test_lowercases():\n    assert 1 == 2\n")
    commit("red")
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh lint.sh && sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "tests/test_slugify.py", "test_lowercases"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (done.returncode, "GATE:" in done.stdout, "sh lint.sh" in done.stderr,
            "red before the Red" in done.stderr, "pre-existing" in done.stderr,
            launched.exists()) == (2, False, True, True, True, False), done.stdout + done.stderr


@pytest.mark.process("verify.sh red run as a real shim over veri/verify.py in a throwaway git repo whose"
                     " VERI_TEST_CMD is a single test runner whose only failure names the target test, around a stub claude")
def test_verify_sh_red_whose_test_command_is_a_single_runner_with_no_lint_gate_launches_the_verifier_and_is_not_rejected_with_a_gate_reason(
        tmp_path):
    head = with_origin_head(tmp_path)
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_slugify.py").write_text(
        "def test_lowercases():\n    stored, id = 1, 2\n    assert stored == 2\n")
    (tmp_path / "run-tests.sh").write_text(
        "echo 'FAILED tests/test_slugify.py::test_lowercases - assert 1 == 2'\nexit 1\n")
    launched = tmp_path / ".tdd" / "leaf-launched"
    claude = tmp_path / "claude-pass"
    claude.write_text(f"#!/bin/sh\ntouch {launched}\nprintf 'VERDICT: PASS\\nREASON: fine.'\n")
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           "VERI_TEST_CMD": "sh run-tests.sh",
           **checked_step(tmp_path, head)}

    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "red", "spec.md", "tests/test_slugify.py", "test_lowercases"],
        cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (done.returncode, "GATE:" in done.stdout, launched.exists()) == (0, False, True), done.stdout + done.stderr
