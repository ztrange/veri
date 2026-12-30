"""plan-publish.sh's module in a process of its own, its output read through pipes, while the develop-legacy leaf is
still running: the real detach-leaf.sh launches a stand-in supervisor that holds its stderr until the case releases it."""
import os
import pathlib
import subprocess
import sys
import time

import pytest

from repo_builder import git
from stub_script import write_stub

SCRIPTS = pathlib.Path(__file__).resolve().parents[2]

DRIVER = """import sys
sys.path.insert(0, sys.argv[1])
import fused
import plan_publish
fused.SCRIPTS = sys.argv[2]
sys.exit(plan_publish.main(sys.argv[3:]))
"""

SUPERVISOR = """echo held >&2
i=0
while [ ! -e "$RELEASE" ]; do
  i=$((i + 1))
  if [ "$i" -gt 200 ]; then : > "$GAVE_UP"; break; fi
  sleep 0.1
done
: > "$ENDED"
"""

INNER = {
    "scope-check.sh": "exit 0\n",
    "ledger-steps.sh": "printf '1\\topen\\tone\\n'\n",
    "push-branch.sh": "exit 0\n",
    "comment.sh": "exit 0\n",
    "refresh-spec.sh": "exit 0\n",
    "build-develop-prompt.sh": "exit 0\n",
    "stop-requested.sh": "exit 3\n",
    "wait-leaf.sh": "exit 3\n",
    "supervise.sh": SUPERVISOR,
}


@pytest.mark.process("plan_publish in its own process and the real detach-leaf.sh, the supervisor and gh stubs")
def test_6598_plan_publish_read_through_a_pipe_returns_3_while_develop_legacy_still_runs(tmp_path):
    scripts, bin_dir, wt = tmp_path / "scripts", tmp_path / "bin", tmp_path / "wt"
    scripts.mkdir()
    for name, body in INNER.items():
        write_stub(scripts / name, body)
    write_stub(scripts / "detach-leaf.sh", 'exec "%s" "$@"\n' % (SCRIPTS / "detach-leaf.sh"))
    bin_dir.mkdir()
    write_stub(bin_dir / "gh", 'case "$*" in *pulls\\?head=*) echo https://github.com/o/r/pull/34 ;; esac\n')
    release, gave_up, ended = tmp_path / "release", tmp_path / "gave-up", tmp_path / "ended"
    env = dict(os.environ, PATH="%s:%s" % (bin_dir, os.environ["PATH"]), VERI_GH_DRIVER="auto",
               RELEASE=str(release), GAVE_UP=str(gave_up), ENDED=str(ended))
    git(tmp_path, "init", "-q", "-b", "feature-12", "wt")
    (wt / ".git" / "info").mkdir(exist_ok=True)
    (wt / ".git" / "info" / "exclude").write_text(".tdd/\n")
    git(wt, "commit", "-q", "--allow-empty", "-m", "init")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=true\nfull_cmd=true\ndefault_branch=main\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text("# Issue 12\n\n- [ ] one ⟦criterion 1⟧\n")
    (tmp_path / "title").write_text("WIP: feat: a thing (#12)\n")
    call = [sys.executable, "-B", "-c", DRIVER, str(SCRIPTS / "veri"), str(scripts), "12", str(tmp_path / "title")]

    try:
        ran = subprocess.run(call, cwd=wt, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             timeout=60)
        outlasted_the_leaf = gave_up.exists()
    finally:
        release.touch()
        for _ in range(200):
            if ended.exists():
                break
            time.sleep(0.05)

    err = wt / ".tdd" / "develop-legacy.err"
    assert (ran.returncode, ran.stdout.splitlines()[-1:], (wt / ".tdd" / "issue-12-plan-publish-wait").exists(),
            outlasted_the_leaf, err.read_text() if err.exists() else None) \
        == (3, ["waiting on develop-legacy"], True, False, "held\n"), (ran.stdout, ran.stderr)
