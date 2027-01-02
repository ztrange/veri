"""What the in-process cases for veri/ready_check.py share: the answers under which every row holds, and the run over them."""
import json
import os
import re

import pytest

WORKFLOW = "on:\n  pull_request:\n  push:\n    branches: [main]\n"


ONE_TEST_FILE = "detect-test-command.sh --tier one test file"


@pytest.fixture(autouse=True)
def outside_this_repository(monkeypatch, tmp_path):
    """A row run in-process reads the repository of the working directory: a scratch one, never veri's own."""
    monkeypatch.chdir(tmp_path)


def holding(**overrides):
    """The answers under which every row ready-check.sh prints holds, with <overrides> (command prefix → answer) on top."""
    table = {
        "git rev-parse --git-dir": (0, ".git\n", ""),
        "git symbolic-ref": (0, "origin/main\n", ""),
        "git ls-tree": (0, ".github/workflows/ci.yml\n", ""),
        "git show": (0, WORKFLOW, ""),
        "git ls-files": (0, "tests/test_x.py\n", ""),
        "git check-ignore": (0, "", ""),
        "gh auth status": (0, "", ""),
        "gh api user": (0, "{}", ""),
        "gh api repos/{owner}/{repo}": (0, '{"permissions": {"push": true}}', ""),
        "gh label list": (0, '[{"name": "ready-for-agent"}, {"name": "pr-ready"}, {"name": "bailed"}, {"name": "parked"}, '
                             '{"name": "stopped"}]', ""),
        "detect-test-command.sh": (0, "make test\n", ""),
        "gh api -i user": (0, "HTTP/2.0 200 OK\r\nX-Oauth-Scopes: repo, workflow\r\n\r\n{}", ""),
        "git remote get-url --push origin": (0, "git@github.com:o/r.git\n", ""),
        "gh api repos/{owner}/{repo}/labels/": (0, "{}", ""),
        "gh api repos/{owner}/{repo}/actions/runs?per_page=1": (0, "{}", ""),
        "git rev-parse --git-common-dir": (0, ".git\n", ""),
        "git push --dry-run --no-verify origin": (0, "", ""),
        "git config --get core.sshCommand": (1, "", ""),
        "git worktree": (0, "", ""),
        "git rev-parse --verify": (0, "c0ffee\n", ""),
        "detach-command.sh": (0, "", ""),
        "claude -p": lambda line, **kwargs: probe_answer()(line, **kwargs),
    }
    table.update(overrides)
    return table


def check(ready_check, run_cli, fake_processes, tmp_path, **overrides):
    """ready-check.sh run over <tmp_path> under holding(**overrides): (exit code, stdout lines)."""
    fake_processes.answers(holding(**overrides))
    home = tmp_path / "scratch-home"
    home.mkdir(exist_ok=True)
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    return code, out.splitlines()


NOT_FOUND = (1,'{"message": "Not Found", "status": "404"}', "gh: Not Found (HTTP 404)\n")


ACTIONS_RUNS = "gh api repos/{owner}/{repo}/actions/runs?per_page=1"


WITH_WORKFLOWS = {"git symbolic-ref": (0, "origin/main\n", ""), "git ls-tree": (0, ".github/workflows/ci.yml\n", "")}


def tree_state(root):
    noted = os.path.join(os.environ["VERI_HOME"], "gh-calls", "")
    return {os.path.join(d, f): open(os.path.join(d, f), "rb").read() for d, _, files in os.walk(root) for f in files
            if f"{os.sep}.tdd" not in os.path.join(d, f) and not os.path.join(d, f).startswith(noted)}


TIERS = {"detect-test-command.sh --tier fast": (0, "make unit\n", ""), "detect-test-command.sh --tier all": (0, "make test\n", "")}


PROBE = "claude -p --model haiku --permission-mode bypassPermissions --output-format json"


NO_DENIALS = '{"type": "result", "is_error": false, "permission_denials": []}'


def probe_answer(bash=True, write=True, shape=True, result=NO_DENIALS, code=0, seen=None):
    """A `claude -p` answer that, as the model would, creates the Bash, the Write and the shape nonce file it was asked for in
    its working directory (each only when told to; a string writes that instead of the nonce), then prints <result>."""
    def answer(line, cwd=None, env=None, **kwargs):
        nonce = re.search(r"nonce ([0-9a-f]+)", line).group(1)
        if seen is not None:
            seen.append({"cwd": cwd, "env": env, "nonce": nonce})
        for wanted, path in ((bash, "bash-probe.txt"), (write, "write-probe.txt"), (shape, "shape-probe.txt")):
            if wanted:
                with open(os.path.join(cwd, path), "w") as probe:
                    probe.write(nonce if wanted is True else wanted)
        return code, result, ""
    return answer
