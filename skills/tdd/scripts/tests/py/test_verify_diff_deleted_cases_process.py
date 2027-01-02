"""Cases for veri/verify.py that start a real process: verify.sh diff on cases deleted or moved, in pytest, Go and JavaScript."""
import importlib
import subprocess

import pytest

from repo_builder import new_repo
from verify_process_support import (
    SPEC,
    no_ambient_leaf_args,  # noqa: F401
)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_verify_sh_diff_still_launches_the_leaf_for_a_pytest_case_an_earlier_step_added_and_this_step_moved_to_another_file_under_the_same_name_1486(
        run_cli, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    (repo / "tests" / "test_moved.py").write_text("def test_other():\n    pass\n")
    branch_base = commit("branch base")
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_refuses_start():\n    pass\n")
    step_base = commit("an earlier step adds test_refuses_start")
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    (repo / "tests" / "test_moved.py").write_text(
        "def test_other():\n    pass\n\n\ndef test_refuses_start():\n    pass\n")
    commit("this step moves test_refuses_start to test_moved.py")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "no test fakes X any longer ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, "test_refuses_start" in out, started.exists()) == (0, False, True)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_verify_sh_diff_still_launches_the_leaf_and_returns_its_verdict_when_the_step_deletes_only_a_pytest_case_that_existed_at_the_branch_base_1486(
        run_cli, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_start.py").write_text(
        "def test_keeps():\n    pass\n\n\ndef test_fakes_x():\n    pass\n")
    branch_base = commit("branch base")
    (repo / "tests" / "test_other.py").write_text("def test_added_earlier():\n    pass\n")
    step_base = commit("an earlier step adds an unrelated case")
    (repo / "tests" / "test_start.py").write_text("def test_keeps():\n    pass\n")
    commit("this step deletes test_fakes_x, which predates the branch")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "no test fakes X any longer ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, "test_fakes_x" in out, started.exists(), out == "fine.\n") == (0, False, True, True)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2897_verify_sh_diff_exits_1_with_the_deleted_cases_line_for_a_go_test_func_removed_from_a_test_go_file(
        run_cli, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "pkg").mkdir()
    (repo / "pkg" / "start_test.go").write_text("package pkg\n\nfunc TestKeeps(t *testing.T) {\n}\n")
    branch_base = commit("branch base")
    (repo / "pkg" / "start_test.go").write_text(
        "package pkg\n\nfunc TestKeeps(t *testing.T) {\n}\n\nfunc TestDropped2897(t *testing.T) {\n\tif 3 != 3 {\n\t\tt.Fatal()\n\t}\n}\n")
    step_base = commit("an earlier step adds TestDropped2897")
    (repo / "pkg" / "start_test.go").write_text("package pkg\n\nfunc TestKeeps(t *testing.T) {\n}\n")
    commit("this step removes TestDropped2897")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip(), started.exists()) == (
        1, "step deleted test cases an earlier step added: pkg/start_test.go::TestDropped2897", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2897_verify_sh_diff_exits_1_with_the_deleted_cases_line_for_an_it_case_removed_from_a_test_js_file(
        run_cli, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message):
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    (repo / "web").mkdir()
    (repo / "web" / "start.test.js").write_text('it("keeps", () => {\n});\n')
    branch_base = commit("branch base")
    (repo / "web" / "start.test.js").write_text(
        'it("keeps", () => {\n});\n\nit("dropped2897", () => {\n  expect(3).toBe(3);\n});\n')
    step_base = commit("an earlier step adds dropped2897")
    (repo / "web" / "start.test.js").write_text('it("keeps", () => {\n});\n')
    commit("this step removes dropped2897")
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)

    assert (code, out.strip().startswith("step deleted test cases an earlier step added: web/start.test.js::"),
            started.exists()) == (1, True, False), out


def run_2897_diff(run_cli, tmp_path, path, base_text, added_text, final_text):
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)

    def commit(message, text):
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              capture_output=True).stdout.decode().strip()

    (repo / ".gitignore").write_text(".tdd/\n")
    branch_base = commit("branch base", base_text)
    step_base = commit("an earlier step adds cases", added_text)
    commit("this step edits them", final_text)
    started = tmp_path / "started"
    claude = tmp_path / "claude-record"
    claude.write_text('#!/bin/sh\necho started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    claude.chmod(0o755)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")
    code, out, _ = run_cli(
        verify, ["--step", "the case names what it asserts ⟦diff-checked⟧", "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"},
        cwd=repo)
    return code, out.strip(), started.exists()


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2897_verify_sh_diff_does_not_refuse_a_non_test_go_func_removed_from_a_test_go_file(run_cli, tmp_path):
    keep = "package pkg\n\nfunc TestKeeps(t *testing.T) {\n}\n"
    code, out, started = run_2897_diff(run_cli, tmp_path, "pkg/start_test.go", keep,
                                       keep + "\nfunc helper2897() {\n}\n", keep)

    assert (code, "deleted test cases" in out, started) == (0, False, True), out


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2897_verify_sh_diff_refuses_an_indented_it_case_removed_by_deleting_its_describe_in_a_test_js_file(
        run_cli, tmp_path):
    keep = 'it("keeps", () => {\n});\n'
    block = 'describe("group2897", () => {\n  it("nested2897", () => {\n    expect(3).toBe(3);\n  });\n});\n'
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.test.js", keep, keep + "\n" + block, keep)

    assert (code, out, started) == (
        1, "step deleted test cases an earlier step added: web/start.test.js::nested2897", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2897_verify_sh_diff_does_not_refuse_an_it_case_removed_from_a_plain_js_file(run_cli, tmp_path):
    keep = 'it("keeps", () => {\n});\n'
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/helpers.js", keep,
                                       keep + '\nit("dropped2897", () => {\n  run();\n});\n', keep)

    assert (code, "deleted test cases" in out, started) == (0, False, True), out


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_3110_verify_sh_diff_refuses_a_single_quoted_it_case_removed_from_a_test_js_file(run_cli, tmp_path):
    keep = "it('keeps', () => {\n});\n"
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.test.js", keep,
                                       keep + "\nit('dropped3110', () => {\n  expect(3).toBe(3);\n});\n", keep)

    assert (code, out, started) == (
        1, "step deleted test cases an earlier step added: web/start.test.js::dropped3110", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_3110_verify_sh_diff_refuses_a_backtick_it_case_removed_from_a_test_js_file(run_cli, tmp_path):
    keep = "it(`keeps`, () => {\n});\n"
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.test.js", keep,
                                       keep + "\nit(`dropped3110`, () => {\n  expect(3).toBe(3);\n});\n", keep)

    assert (code, out, started) == (
        1, "step deleted test cases an earlier step added: web/start.test.js::dropped3110", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_3110_verify_sh_diff_refuses_a_double_quoted_test_case_removed_from_a_test_js_file(run_cli, tmp_path):
    keep = 'test("keeps", () => {\n});\n'
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.test.js", keep,
                                       keep + '\ntest("dropped3110", () => {\n  expect(3).toBe(3);\n});\n', keep)

    assert (code, out, started) == (
        1, "step deleted test cases an earlier step added: web/start.test.js::dropped3110", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_3110_verify_sh_diff_refuses_a_single_quoted_test_case_removed_from_a_test_js_file(run_cli, tmp_path):
    keep = "test('keeps', () => {\n});\n"
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.test.js", keep,
                                       keep + "\ntest('dropped3110', () => {\n  expect(3).toBe(3);\n});\n", keep)

    assert (code, out, started) == (
        1, "step deleted test cases an earlier step added: web/start.test.js::dropped3110", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_3110_verify_sh_diff_refuses_a_double_quoted_it_case_removed_from_a_spec_js_file(run_cli, tmp_path):
    keep = 'it("keeps", () => {\n});\n'
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.spec.js", keep,
                                       keep + '\nit("dropped3110", () => {\n  expect(3).toBe(3);\n});\n', keep)

    assert (code, out, started) == (
        1, "step deleted test cases an earlier step added: web/start.spec.js::dropped3110", False)


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_3110_verify_sh_diff_does_not_refuse_a_single_quoted_test_case_kept_in_a_spec_js_file_that_is_otherwise_edited(
        run_cli, tmp_path):
    keep = 'it("keeps", () => {\n});\n'
    case = "\ntest('kept3110', () => {\n  expect(3).toBe(3);\n});\n"
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.spec.js", keep, keep + case,
                                       keep.replace("keeps", "keeps edited") + case)

    assert (code, "deleted test cases" in out, started) == (0, False, True), out


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_3110_verify_sh_diff_does_not_refuse_a_single_quoted_test_case_renamed_in_a_spec_js_file(run_cli, tmp_path):
    keep = 'it("keeps", () => {\n});\n'
    body = "', () => {\n  expect(3).toBe(3);\n});\n"
    code, out, started = run_2897_diff(run_cli, tmp_path, "web/start.spec.js", keep,
                                       keep + "\ntest('old3110" + body, keep + "\ntest('new3110" + body)

    assert (code, "deleted test cases" in out, started) == (0, False, True), out


@pytest.mark.process("a real git scratch repository whose history the diff check reads, and a stub claude that records any start")
def test_2897_verify_sh_diff_does_not_refuse_a_go_test_renamed_in_a_test_go_file_with_its_body_unchanged(
        run_cli, tmp_path):
    keep = "package pkg\n\nfunc TestKeeps(t *testing.T) {\n}\n"
    body = "{\n\tif 3 != 3 {\n\t\tt.Fatal()\n\t}\n}\n"
    code, out, started = run_2897_diff(run_cli, tmp_path, "pkg/start_test.go", keep,
                                       keep + "\nfunc TestOld2897(t *testing.T) " + body,
                                       keep + "\nfunc TestNew2897(t *testing.T) " + body)

    assert (code, "deleted test cases" in out, started) == (0, False, True), out
