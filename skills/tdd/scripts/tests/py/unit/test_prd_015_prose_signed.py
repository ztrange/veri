"""PRD 015: skills/vplan/SKILL.md is signed against VPL1-VPL30."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]


def test_veri_plan_requirements_list_vpl1_to_vpl30_in_order():
    ids = re.findall(r"^\| (VPL\d+) \|", (ROOT / "skills/vplan/REQUIREMENTS.md").read_text(), re.M)

    assert ids == ["VPL%d" % n for n in range(1, 31)], ids


def test_veri_file_requirements_list_f1_naming_feature_f13_and_f14():
    rows = {m[0]: m[1] for m in re.findall(r"^\| (F\d+) \| (.*)$", (ROOT / "skills/vfile/REQUIREMENTS.md").read_text(), re.M)}

    assert "feature" in rows.get("F1", "") and "F13" in rows and "F14" in rows, sorted(rows)
