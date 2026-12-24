"""comment.sh and resume-clean.sh through their shims, on a real git repository with a stub gh: what a held comment
survives between two comment.sh processes."""
import os
import pathlib
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo
from stub_script import write_stub

SCRIPTS = pathlib.Path(__file__).resolve().parents[2]

# Each posted body lands in its own file under $GH_LOG.
GH = """for arg in "$@"; do
  case "$arg" in
    body=*) n=$(ls "$GH_LOG" | wc -l | tr -d ' '); printf '%s' "${arg#body=}" > "$GH_LOG/post-$n" ;;
  esac
done
echo https://github.com/o/r/issues/12#issuecomment-1
"""


@pytest.mark.process("comment.sh and resume-clean.sh through their shims on a real git repository, gh a stub")
def test_held_text_outlives_a_resume_clean_and_goes_out_after_the_step_done_text(tmp_path):
    bin_dir, log = tmp_path / "bin", tmp_path / "gh-log"
    bin_dir.mkdir()
    log.mkdir()
    write_stub(bin_dir / "gh", GH)
    wt = new_repo(tmp_path / "wt")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Issue 12\n\n- [x] the widget answers ⟦criterion 1⟧\n")
    git(wt, "add", "-f", ".tdd/issue-12.md")
    commit_all(wt, "init", **{".gitignore": ".tdd/*\n", "widget.txt": "committed\n"})
    (wt / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/test_widget.py\nTARGET_TEST: test_answers\nFAIL_OUTPUT: assert 0 == 1\n"
        "PREDICTED_FAILURE: assert 0 == 1\n")
    (wt / ".tdd" / "develop-green.out").write_text("IMPL_PATH: widget.txt\nSUITE: 3 passed\n")
    env = dict(os.environ, PATH="%s:%s" % (bin_dir, os.environ["PATH"]), GH_LOG=str(log), VERI_GH_DRIVER="auto")

    def run(*argv):
        ran = subprocess.run([str(SCRIPTS / argv[0]), *argv[1:]], cwd=wt, env=env, capture_output=True, text=True,
                             stdin=subprocess.DEVNULL)
        assert ran.returncode == 0, (argv, ran.stdout, ran.stderr)

    run("comment.sh", "12", "red")
    run("comment.sh", "12", "green")
    posted_before_the_restart = list(log.iterdir())
    (wt / "widget.txt").write_text("half done\n")
    (wt / "stray.txt").write_text("stray\n")
    run("resume-clean.sh")
    run("comment.sh", "12", "step-done")

    assert posted_before_the_restart == []
    assert [(wt / "widget.txt").read_text(), (wt / "stray.txt").exists()] == ["committed\n", False]
    posts = [p.read_text() for p in sorted(log.iterdir())]
    assert [[line for line in post.splitlines() if line.startswith("### ")] for post in posts] == [
        ["### ✅ Step done", "### 🔴 Red", "### 🟢 Green"]]
    assert "Test: tests/test_widget.py :: test_answers" in posts[0]
    assert "Suite: 3 passed" in posts[0]
