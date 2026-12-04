"""PRD 026.5 (RM9): no tracked non-prose file outside specs/, docs/adr/, .tdd/ and skills/tdd/ names vcoord or a coordinator."""
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[5]
EXCLUDED = ("specs", "docs/adr", ".tdd", "skills/tdd")


def sweep(root):
    """Every file:line of a non-prose file naming vcoord or a coordinator."""
    run = subprocess.run(
        ["git", "-C", str(root), "grep", "-n", "-I", "-i", "-E", "vcoord|coordinator", "--", ".",
         ":(exclude)*.md", ":(exclude,glob)**/GRADED"]
        + [":(exclude)" + p for p in EXCLUDED],
        capture_output=True, text=True)
    assert run.returncode in (0, 1), run.stderr
    return sorted({":".join(line.split(":", 2)[:2]) for line in run.stdout.splitlines()})


@pytest.mark.process("git grep over the repository this suite runs in")
def test_no_tracked_file_outside_specs_adr_tdd_and_skills_tdd_names_vcoord_or_a_coordinator_4102():
    hits = sweep(ROOT)
    assert hits == [], "vcoord or coordinator named at: " + ", ".join(hits)


def _repo(tmp_path, files):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    return tmp_path


@pytest.mark.process("git init, add and grep over a throwaway repository")
def test_sweep_names_a_non_prose_file_and_skips_a_markdown_file(tmp_path):
    repo = _repo(tmp_path, {"Makefile": "# coordinator\n", "notes.md": "coordinator\n",
                            "GRADED": "coordinator\n", "skills/vdev/GRADED": "coordinator\n"})
    assert sweep(repo) == ["Makefile:1"]
