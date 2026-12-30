"""What veri writes in a comment: the headings its own comments open with, and the redaction each body passes
through before it is posted. github.py re-exports both."""
import os
import re

from redaction import PATH_END, PATH_START, redact_local

PARKED_HEADING = "### ⏸ Parked"
# How every comment veri posts on an issue begins, whichever module posts it (comment.py's kinds, park_issue,
# pointer_comment, preflight_refused, conductor_launch's needs-user note): a reader that wants a human's words, not
# veri's own, skips a body starting with one.
# tests/py/unit/test_veri_comment_prefixes.py fails on a posted heading not here.
VERI_COMMENT_PREFIXES = (
    PARKED_HEADING, "### ▶️ Resuming", "### ⛔ Bailed", "### ✅ Done", "### ✅ Step done", "### 📍 Run state",
    "### ⏹️ Stopped", "### ⛔ Preflight refused", "### 🔴 Red", "### 🟢 Green", "### 🛠️ Refactor", "### 🔎 ",
    "### 🗺️ ", "### 📊 Metrics", "### ♻️ Revise ", "### 📌 Already satisfied", "### 🪦 Retired",
    "### ✅ Landed", "### ✏️ Row reworded",
    "needs-user: the conductor stopped without a verdict.",
)

# An absolute local path redact_local leaves (another account's home, any temp or /private path): to `<path>`, whole,
# from its prefix at a path boundary (`/homepage` is not one) to its last character that is not `,` `.` `;` or `:`.
_LOCAL_PATH = re.compile(PATH_START + r"(?:/System/Volumes/Data)?(?:/private)?"
                        r"/(?:Users|home|tmp|var/folders|private)" + PATH_END
                        + r"(?:/[^\s\"'`<>()\[\]]*(?<![,.;:]))?")


_TEMP_SCRIPT = re.compile(r"<tmp>(?:/[^\s/\"'`<>()\[\]]+)+/([\w.-]+\.sh)(?![\w./-])")


def published(text):
    """<text> as a comment veri posts publishes it: this machine's paths, host and account names redacted as a PR body's
    are (`~` for the home directory), then any other absolute local path replaced by `<path>`, save that one ending in a
    `.sh` file keeps that last component (`<path>/run-conductor.sh`); a path redact_local left under `<tmp>` is
    rewritten only when it so ends, else kept as it was."""
    redacted = _TEMP_SCRIPT.sub(r"<path>/\1", redact_local(text, os.getcwd()))
    return _LOCAL_PATH.sub(_redacted_path, redacted)


def _redacted_path(match):
    script = re.search(r"/([\w.-]+\.sh)$", match.group(0))
    return "<path>/" + script.group(1) if script else "<path>"
