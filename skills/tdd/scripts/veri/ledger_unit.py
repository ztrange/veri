"""The unit a skill-edit step names, unit_of; ledger re-exports it."""
import re

HEADING_UNIT_RE = re.compile(r"(?:[^`]*(?<=\s)`(?=\S)[^`]*`)*+[^`]*(?=`)")


def unit_of(text):
    """The unit a skill-edit step names: its first path-shaped backticked span, or None.

    A heading unit (`<file>#<heading>`) runs past inner pairs, each opened by a backtick that whitespace precedes
    and a non-space follows, to the first other backtick, so a heading holding backticks stays whole and one
    closed by punctuation ends there, before any later span; with no such backtick it is the plain span.
    """
    for match in re.finditer(r"`([^`]+)`", text):
        span = match.group(1)
        if "/" in span or span.endswith(".md"):
            heading = HEADING_UNIT_RE.match(text, match.start(1)) if "#" in span else None
            return heading.group() if heading else span
    return None
