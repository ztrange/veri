"""PRD 055.1: only the procedure a run follows is graded (D1)."""
import re
import struct
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[6]
UNGRADED_TDD_DOCS = {"SCRIPTS", "JOURNAL", "PUBLISHED", "REQUIREMENTS"}


def _in_procedure_set(unit):
    path = unit.split("#", 1)[0]
    if re.fullmatch(r"skills/tdd/[^/]+\.md", path):
        return Path(path).stem not in UNGRADED_TDD_DOCS
    if re.fullmatch(r"skills/tdd/scripts/prompts/[^/]+\.md", path):
        return Path(path).name != "REQUIREMENTS.md"
    return re.fullmatch(r"skills/v[^/]*/SKILL\.md", path) is not None


def _index_paths(root):
    git_dir = root / ".git"
    if git_dir.is_file():
        git_dir = Path(git_dir.read_text().split("gitdir:", 1)[1].strip())
    data = (git_dir / "index").read_bytes()
    version, count = struct.unpack(">II", data[4:12])
    pos, prev, paths = 12, b"", []
    for _ in range(count):
        flags = struct.unpack(">H", data[pos + 60:pos + 62])[0]
        start = pos + 62 + (2 if version >= 3 and flags & 0x4000 else 0)
        if version == 4:
            cut, shift = 0, 0
            while True:
                byte = data[start]
                start += 1
                cut |= (byte & 0x7F) << shift
                shift += 7
                if not byte & 0x80:
                    break
            end = data.index(b"\0", start)
            prev = prev[:len(prev) - cut] + data[start:end]
            pos = end + 1
        else:
            end = data.index(b"\0", start)
            prev = data[start:end]
            pos += ((end - pos + 8) // 8) * 8
        paths.append(prev.decode())
    return paths


def _tracked(root, name):
    return [root / p for p in _index_paths(root) if p.rsplit("/", 1)[-1] == name and (root / p).is_file()]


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
