"""Cases for veri/verify.py that start a real process: a verifier leaf that changed the tree, a mode or HEAD."""
import importlib
import json
import subprocess

import pytest

from test_supervise_process import checked_head
from verify_process_support import (
    SCRIPTS,
    based,
    git_state,
    no_ambient_leaf_args,  # noqa: F401
    tamper_scratch,
)


@pytest.mark.process("a real git scratch repository whose verifier leaf chmods a tracked executable")
def test_verify_sh_accepts_a_pass_from_a_verifier_leaf_that_changed_only_a_tracked_files_mode_and_restores_the_mode_with_no_relaunch_3087(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {"tool.sh": "#!/bin/sh\n"})
    (repo / "tool.sh").chmod(0o755)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "make tool executable"], check=True)
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": "chmod 644 tool.sh",
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}
    env.update(checked_head(repo))
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, (repo / "tool.sh").stat().st_mode & 0o777) == (0, 0o755)


@pytest.mark.process("a real git scratch repository whose verifier leaf makes a committed non-executable file executable")
def test_verify_sh_accepts_a_pass_from_a_verifier_leaf_that_made_a_committed_100644_file_executable_and_restores_100644_3087(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {"tool.sh": "#!/bin/sh\n"})
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": "chmod 755 tool.sh",
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}
    env.update(checked_head(repo))
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
    assert (code, (repo / "tool.sh").stat().st_mode & 0o777, status) == (0, 0o644, "")


@pytest.mark.process("a real git scratch repository whose verifier leaf chmods a tracked executable with a non-ASCII name")
def test_verify_sh_restores_the_mode_of_a_tracked_file_with_a_non_ascii_name_and_ends_with_a_clean_tree_3087(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {"\u00e9.sh": "#!/bin/sh\n"})
    (repo / "\u00e9.sh").chmod(0o755)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "make it executable"], check=True)
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": "chmod 644 \u00e9.sh",
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}
    env.update(checked_head(repo))
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout
    assert (code, (repo / "\u00e9.sh").stat().st_mode & 0o777, status) == (0, 0o755, "")


@pytest.mark.process("a real git scratch repository whose verifier leaf turns a tracked executable into a symlink")
def test_verify_sh_still_refuses_a_verifier_leaf_that_turned_a_tracked_file_into_a_symlink_with_exit_2_3087(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {"tool.sh": "#!/bin/sh\n"})
    (repo / "tool.sh").chmod(0o755)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "make tool executable"], check=True)
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": "rm tool.sh; ln -s src.txt tool.sh",
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}
    env.update(checked_head(repo))
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, "tool.sh" in out, "full suite are green" in out) == (2, True, False)


@pytest.mark.process("a real git scratch repository whose verifier leaf chmods a tracked executable")
def test_verify_sh_exits_2_naming_the_cause_when_restoring_a_mode_raises_3087(run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {"tool.sh": "#!/bin/sh\n"})
    (repo / "tool.sh").chmod(0o755)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "make tool executable"], check=True)
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": "chmod 644 tool.sh",
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}
    env.update(checked_head(repo))
    verify = importlib.import_module("veri.verify")

    def broken_chmod(path, mode):
        raise PermissionError("chmod refused for the test")

    monkeypatch.setattr(verify.os, "chmod", broken_chmod)

    code, out, err = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                      "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, "chmod refused for the test" in err, "full suite are green" in out) == (2, True, False)


@pytest.mark.process("a real git scratch repository whose verifier leaf chmods and rewrites a tracked executable")
def test_verify_sh_still_refuses_a_verifier_leaf_that_changed_both_the_mode_and_the_content_of_a_tracked_file_with_exit_2_3087(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {"tool.sh": "#!/bin/sh\n"})
    (repo / "tool.sh").chmod(0o755)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "make tool executable"], check=True)
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude),
           "VERI_TEST_FAKE_MUTATE": 'chmod 644 tool.sh; printf "the verifier rewrote this\\n" > tool.sh',
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}
    env.update(checked_head(repo))
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (code, "tool.sh" in out, "full suite are green" in out) == (2, True, False)


@pytest.mark.process("a real git scratch repository whose global config sets an external diff driver, color.ui=always and a textconv filter")
def test_verify_sh_saves_the_same_refusal_diff_whatever_the_global_git_config_says_1846(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {".gitattributes": "*.txt diff=shout\n"})
    driver = tmp_path / "external-driver"
    driver.write_text("#!/bin/sh\necho EXTERNAL-DRIVER-OUTPUT\n")
    driver.chmod(0o755)
    (tmp_path / ".gitconfig").write_text(
        "[diff]\n\texternal = %s\n[color]\n\tui = always\n[diff \"shout\"]\n\ttextconv = tr a-z A-Z <\n" % driver)
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude),
           "VERI_TEST_FAKE_MUTATE": 'printf "the verifier rewrote this\\n" > src.txt',
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    saved = list((repo / ".tdd").glob("*.diff"))
    text = saved[0].read_text() if saved else ""
    assert (code, [line for line in text.splitlines() if not line.startswith("index ")]) == (2, [
        "diff --git a/src.txt b/src.txt", "--- a/src.txt", "+++ b/src.txt", "@@ -1 +1 @@",
        "-the developer committed this", "+the verifier rewrote this"])


@pytest.mark.process("a real git scratch repository under the repo's own .gitignore that the verifier leaf writes into")
@pytest.mark.parametrize("tracked, mutation, verdict, expected_code, named", [
    ({}, 'mkdir -p projects/docs/.tdd && printf "{}\\n" > projects/docs/.tdd/events.jsonl',
     "VERDICT: PASS\nREASON: Target test and full suite are green.", 0, ["full suite are green"]),
    ({}, 'mkdir -p a/b/.tdd && printf "log\\n" > a/b/.tdd/run.log',
     "VERDICT: REJECT\nREASON: The target test still fails.", 1, ["target test still fails"]),
    ({".tdd/issue-569.md": "- [ ] a step\n"},
     'printf -- "- [x] a step\\n" > .tdd/issue-569.md && mkdir -p projects/docs/.tdd'
     ' && printf "{}\\n" > projects/docs/.tdd/events.jsonl',
     "VERDICT: PASS\nREASON: Target test and full suite are green.", 2,
     ["modified the repository", ".tdd/issue-569.md"]),
    ({"projects/docs/doomed.txt": "the developer committed this too\n"},
     'printf "the verifier rewrote this\\n" > src.txt && rm projects/docs/doomed.txt'
     ' && printf "new\\n" > projects/docs/added.txt && mkdir -p projects/docs/.tdd'
     ' && printf "{}\\n" > projects/docs/.tdd/events.jsonl',
     "VERDICT: PASS\nREASON: Target test and full suite are green.", 2,
     ["modified the repository", "src.txt", "projects/docs/doomed.txt", "projects/docs/added.txt"]),
])
def test_verify_sh_under_the_repos_own_gitignore_accepts_nested_run_state_and_refuses_an_edited_root_ledger_or_tracked_path_naming_each_569(
        tracked, mutation, verdict, expected_code, named, run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, (SCRIPTS.parents[2] / ".gitignore").read_bytes(), tracked)
    ignored = [subprocess.run(["git", "-C", str(repo), "check-ignore", "--no-index", "-q", path]).returncode == 0
               for path in (".tdd/issue-569.md", ".tdd/issue-569-spec.md")]
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation, "VERI_TEST_FAKE_OUT_TEXT": verdict,
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    assert (ignored, code, [n for n in named if n not in out], "modified the repository" in out) == (
        [False, True], expected_code, [], expected_code == 2)


@pytest.mark.process("a real git scratch repository that ignores nothing, around a stub supervise.sh that changes nothing")
def test_verify_sh_accepts_a_pass_with_no_relaunch_where_tdd_is_not_ignored_taking_its_own_prompt_file_for_no_change_6540(
        run_cli, tmp_path, monkeypatch):
    repo, _ = tamper_scratch(tmp_path, monkeypatch, b"", {})
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    launches = tmp_path / "launches"
    supervise = tmp_path / "supervise-pass"
    supervise.write_text("#!/bin/sh\necho launch >> %s\nprintf 'VERDICT: PASS\\nREASON: fine.\\n'\n" % launches)
    supervise.chmod(0o755)
    verify = importlib.import_module("veri.verify")
    sibling = verify.sibling
    monkeypatch.setattr(verify, "sibling", lambda name: str(supervise) if name == "supervise.sh" else sibling(name))

    code, out, err = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                      "tests/test_slugify.py", "test_lowercases"], env={"HOME": str(tmp_path)}, cwd=repo)

    assert (code, launches.read_text().splitlines(), (repo / ".tdd" / "verify-green.prompt").is_file()) == (
        0, ["launch"], True), (out, err)


@pytest.mark.process("a real git scratch repository whose first verifier launch leaves an untracked file and whose second does not")
def test_verify_sh_relaunches_a_verifier_that_left_an_untracked_file_and_returns_the_relaunched_verdict_2561(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    mutation = '[ -e .tdd/second-launch ] || { : > .tdd/second-launch; printf "stray\\n" > riting.ts; }'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")
    before = git_state(repo)

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    saved = list((repo / ".tdd").glob("*.diff"))
    diff = saved[0].read_text() if saved else ""
    log_events = repo / ".tdd" / "events.jsonl"
    relaunches = [json.loads(line) for line in log_events.read_text().splitlines()
                  if '"relaunch"' in line] if log_events.is_file() else []
    assert (code, git_state(repo), "riting.ts" in diff,
            [(r["event"], r.get("cause") != "no-verdict") for r in relaunches]) == (
        0, before, True, [("relaunch", True)])


@pytest.mark.process("a real git scratch repository whose first verifier launch edits a tracked file and whose second does not")
def test_verify_sh_relaunches_a_verifier_that_edited_a_tracked_file_and_returns_the_relaunched_verdict_2561(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    mutation = '[ -e .tdd/second-launch ] || { : > .tdd/second-launch; printf "the verifier rewrote this\\n" > src.txt; }'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")
    before = git_state(repo)

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    log_events = repo / ".tdd" / "events.jsonl"
    relaunches = [json.loads(line) for line in log_events.read_text().splitlines()
                  if '"relaunch"' in line] if log_events.is_file() else []
    assert (code, git_state(repo), (repo / "src.txt").read_text(), [r.get("cause") for r in relaunches]) == (
        0, before, "the developer committed this\n", ["tree-change"])


@pytest.mark.process("a real git scratch repository whose first verifier launch commits and whose second does not")
def test_verify_sh_relaunches_a_verifier_that_moved_head_and_restores_head_and_the_tree_2561(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    mutation = ('[ -e .tdd/second-launch ] || { : > .tdd/second-launch; printf "the verifier committed this\\n" > src.txt;'
                ' git commit -q -a -m "the verifier committed"; }')
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")
    before = git_state(repo)

    code, _, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                  "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    log_events = repo / ".tdd" / "events.jsonl"
    relaunches = [json.loads(line) for line in log_events.read_text().splitlines()
                  if '"relaunch"' in line] if log_events.is_file() else []
    assert (code, git_state(repo), [r.get("cause") for r in relaunches]) == (0, before, ["tree-change"])


@pytest.mark.process("a real git scratch repository whose only verifier launch leaves an untracked file")
def test_verify_sh_refuses_a_verifier_that_left_an_untracked_file_without_a_relaunch_when_the_no_verdict_budget_is_0_2561(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    mutation = 'echo launch >> .tdd/launches; printf "stray\\n" > riting.ts'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")
    before = git_state(repo)

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    launches = (repo / ".tdd" / "launches").read_text().splitlines()
    assert (code, "verifier leaf modified the repository — verdict not accepted" in out, launches,
            git_state(repo)) == (2, True, ["launch"], before)


@pytest.mark.process("a real git scratch repository whose every verifier launch leaves a new untracked file")
def test_verify_sh_writes_one_tree_change_relaunch_then_refuses_when_every_launch_leaves_an_untracked_file_2561(
        run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    mutation = 'echo launch >> .tdd/launches; printf "stray\\n" > "riting-$(wc -l < .tdd/launches).ts"'
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_MUTATE": mutation,
           "VERI_TEST_FAKE_OUT_TEXT": "VERDICT: PASS\nREASON: Target test and full suite are green.",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **checked_head(repo)}
    verify = importlib.import_module("veri.verify")
    before = git_state(repo)

    code, out, _ = run_cli(verify, [*based(repo), "--fast-cmd", "make unit", "green", str(tmp_path / "spec.md"),
                                    "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    log_events = repo / ".tdd" / "events.jsonl"
    relaunches = [json.loads(line) for line in log_events.read_text().splitlines()
                  if '"relaunch"' in line] if log_events.is_file() else []
    assert (code, "verifier leaf modified the repository — verdict not accepted" in out,
            [r.get("cause") for r in relaunches], git_state(repo)) == (2, True, ["tree-change"], before)
