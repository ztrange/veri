"""The root CLAUDE.md, loaded by every leaf and conductor session, stays under its byte cap."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]

# The cap is never raised to fit a fix: a fix that needs room moves something out of CLAUDE.md.
CAP = 6000


def test_claude_md_is_under_the_byte_cap():
    size = len((ROOT / "CLAUDE.md").read_bytes())
    assert size < CAP, f"CLAUDE.md is {size} B, cap {CAP} B"
