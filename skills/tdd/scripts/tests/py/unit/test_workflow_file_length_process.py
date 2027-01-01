"""The file-length step of .github/workflows/ci.yml's gates job, taken out of the file and run with bash."""
import os
import re

import pytest

import repo_builder
import step_script
from conftest import ROOT, SCRIPTS

CI_YML = ROOT / ".github/workflows/ci.yml"
EXPRESSIONS = {"github.event.repository.default_branch": "main"}


def lines(count):
    return "x\n" * count


def gates_steps():
    """The lines of each step of the `gates` job, comment lines and blank lines dropped."""
    steps, job = [], None
    for line in CI_YML.read_text(encoding="utf-8").split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        found = re.match(r"  ([^\s:]+):\s*$", line)
        if found:
            job = found.group(1)
        elif job == "gates" and line.startswith("      - "):
            steps.append([line.replace("- ", "  ", 1)])
        elif job == "gates" and steps and line.startswith("        "):
            steps[-1].append(line)
    return steps


def block(step, key):
    """The value of <step>'s <key>: its inline text, or the lines under it with their common indent removed."""
    for number, line in enumerate(step):
        found = re.match(rf"        {key}:\s*(.*)$", line)
        if not found:
            continue
        inline = found.group(1).strip()
        if inline and inline[0] not in "|>":
            return inline
        under = []
        for follower in step[number + 1:]:
            if not follower.startswith("          "):
                break
            under.append(follower)
        indent = min((len(each) - len(each.lstrip()) for each in under), default=0)
        return (" " if inline.startswith(">") else "\n").join(each[indent:] for each in under)
    return ""


def evaluated(text):
    """<text> with each `${{ }}` expression replaced as Actions replaces it before the shell sees it."""
    return re.sub(r"\$\{\{\s*(.*?)\s*\}\}", lambda found: EXPRESSIONS[found.group(1)], text)


def run_step(step, repo):
    env = {name: value for name, value in os.environ.items() if not name.startswith("GITHUB_")}
    for entry in block(step, "env").split("\n"):
        if entry:
            name, value = entry.split(":", 1)
            env[name] = evaluated(value.strip().strip("'\""))
    return step_script.run_script(evaluated(block(step, "run")), cwd=repo, env=env)


@pytest.mark.process("the gates job's file-length step run by bash, and git in a repository built by repo_builder")
def test_ci_yml_gates_file_length_step_fails_naming_only_the_new_long_file_of_a_branch_main_has_moved_past(tmp_path):
    steps = gates_steps()
    texts = ["\n".join(step) for step in steps]
    found = [number for number, step in enumerate(steps) if "file-length.sh" in block(step, "run")]
    assert len(found) == 1, "gates steps running file-length.sh"
    at = found[0]
    for earlier in ("uses: actions/checkout@", "uses: actions/setup-python@"):
        assert any(earlier in text for text in texts[:at]), earlier
    assert any(block(step, "run") == "make test" for step in steps[at + 1:])
    job = re.search(r"(?ms)^  gates:$(.*?)(?=^  [^\s#]|\Z)", CI_YML.read_text(encoding="utf-8")).group(1)
    tolerated = [block(steps[at], "continue-on-error"), *re.findall(r"(?m)^    continue-on-error:(.*)$", job)]
    assert tolerated == [""]

    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.commit_all(repo, "base", **{"untouched.py": lines(600), "recorded.py": lines(600)})
    repo_builder.git(repo, "checkout", "-q", "-b", "feature")
    repo_builder.commit_all(repo, "branch", **{
        "new_long.py": lines(301),
        "recorded.py": lines(590),
        ".tdd__issue-1-file-length": "recorded.py | 590 | left\n",
    })
    repo_builder.git(repo, "checkout", "-q", "main")
    moved = repo_builder.commit_all(repo, "shorten", **{"untouched.py": lines(450)})
    repo_builder.git(repo, "update-ref", "refs/remotes/origin/main", moved)
    repo_builder.git(repo, "checkout", "-q", "feature")
    repo_builder.git(repo, "branch", "-q", "-D", "main")
    (repo / "skills/tdd").mkdir(parents=True)
    (repo / "skills/tdd/scripts").symlink_to(SCRIPTS, target_is_directory=True)

    ran = run_step(steps[at], repo)

    named = [line for line in ran.stdout.splitlines() if ".py" in line]
    assert (ran.returncode != 0, named) == (True, ["new_long.py 301 300"]), ran.stderr

    repo_builder.git(repo, "rm", "-q", "new_long.py")
    repo_builder.git(repo, "commit", "-q", "-m", "drop the long file")

    ran = run_step(steps[at], repo)

    assert ran.returncode == 0, ran.stdout + ran.stderr
