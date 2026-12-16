"""PRD 055.1: only the procedure a run follows is graded (D1)."""
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[6]
UNGRADED_TDD_DOCS = {"SCRIPTS", "JOURNAL", "PUBLISHED", "REQUIREMENTS"}
SKILL_DIRS = "vbail vdev vfile vgroom vhandoff vinstall vish vjudge vmerge voutage vplan vready vreport vstatus vstop".split()


def _in_procedure_set(unit):
    path = unit.split("#", 1)[0]
    if re.fullmatch(r"skills/tdd/[^/]+\.md", path):
        return Path(path).stem not in UNGRADED_TDD_DOCS
    if re.fullmatch(r"skills/tdd/scripts/prompts/[^/]+\.md", path):
        return Path(path).name != "REQUIREMENTS.md"
    return re.fullmatch(r"skills/v[^/]*/SKILL\.md", path) is not None


def _tracked(root, name):
    homes = [
        ".", "docs/adr", "operator", ".github/workflows", "skills/tdd", "skills/tdd/scripts/prompts",
        "skills/tdd/scripts/tests/py", *("skills/" + n for n in SKILL_DIRS),
    ]
    return [root / h / name for h in homes if (root / h / name).is_file()]


def _listed_units(root):
    units = []
    for f in _tracked(root, "REQUIREMENTS.md"):
        in_fence = False
        for line in f.read_text().splitlines():
            if line.startswith("```"):
                in_fence = not in_fence
            elif not in_fence and line.startswith("## "):
                units.append((str(f.relative_to(root)), line[3:].strip()))
    for f in _tracked(root, "GRADED"):
        for line in f.read_text().splitlines():
            if line.strip():
                units.append((str(f.relative_to(root)), unquote(line.split(" ")[0])))
    return units


def test_every_graded_unit_is_in_the_procedure_set():
    outside = [f"{src}: {unit}" for src, unit in _listed_units(ROOT) if not _in_procedure_set(unit)]

    assert outside == [], outside
