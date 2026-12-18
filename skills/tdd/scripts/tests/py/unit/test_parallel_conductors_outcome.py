"""In-process cases for parallel-conductors' report line, read from the open PRs through main."""
import importlib
import json
import subprocess

import pytest


class Finished:
    pid = 424242

    def poll(self):
        return 0

    def wait(self, timeout=None):
        return 0


@pytest.fixture
def parallel_conductors(tmp_path, monkeypatch):
    module = importlib.import_module("veri.parallel_conductors")
    monkeypatch.setattr(module, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(module, "solvable_in_scope", lambda: (0, ["7"]))
    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: Finished())
    monkeypatch.setattr(subprocess, "run", lambda args, **kwargs: subprocess.CompletedProcess(
        args, 0, "%s\n" % (tmp_path / ".git"), ""))
    return module


@pytest.mark.parametrize("where, said", [
    ({"isCrossRepository": True}, []),
    ({"head": {"repo": None}, "base": {"repo": {"full_name": "o/r"}}}, []),
    ({"isCrossRepository": False}, ["#7 — done https://github.com/o/r/pull/70"]),
])
def test_a_ready_pr_closing_the_issue_reports_the_run_done_only_when_its_head_is_in_this_repository_3977(
        parallel_conductors, monkeypatch, tmp_path, run_cli, where, said):
    # A stranger's ready fork PR saying Closes #7 must not turn a run's empty outcome into `done <fork url>`.
    prs = json.dumps([dict({"body": "Closes #7", "isDraft": False, "url": "https://github.com/o/r/pull/70"}, **where)])
    monkeypatch.setattr(parallel_conductors, "open_pulls_text", lambda fields: prs)

    code, out, err = run_cli(parallel_conductors, [], cwd=tmp_path, env={"VERI_RUN_TIMEOUT": "60"})

    assert [line for line in out.splitlines() if line.startswith("#7")] == said
