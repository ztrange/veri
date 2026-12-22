"""build-verify-prompt.sh's diff of the earlier frozen cases the uncommitted tree changes."""
import difflib

import case_history
import case_reader
import frozen_record
import run_dir
import tunables
from tests_frozen_rerecord import earlier_records

HEADING = "### Earlier frozen cases this step changed"


def _frozen_body(name, case, digest):
    for rev in ["HEAD", *case_history.revisions(name)]:
        body = case_history.cases_at(rev, name).get(case)
        if body is not None and frozen_record.body_digest(body) == digest:
            return body
    return None


def section(step):
    lines = []
    for ledger in (run_dir.ledger("", tunables.read("VERI_ISSUE")), ".tdd/ledger.md"):
        try:
            with open(ledger, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            break
        except OSError:
            continue
    parts = []
    for _, _, held in earlier_records(lines, step):
        records = [r for r in map(frozen_record.body_record, held) if r]
        for name, case, digest in records:
            try:
                with open(name, encoding="utf-8", errors="replace") as handle:
                    now = [b for c, b in case_reader.cut_cases(handle.read()) if c == case]
            except OSError:
                continue
            if not now or any(frozen_record.body_digest(b) == digest for b in now):
                continue
            frozen = _frozen_body(name, case, digest)
            if frozen is None:
                continue
            parts.append("#### %s (%s)\n\n```diff\n%s\n```" % (case, name, "\n".join(difflib.unified_diff(
                frozen.splitlines(), now[0].splitlines(), "frozen/" + name, name, lineterm=""))))
    return ("%s\n\n%s\n" % (HEADING, "\n\n".join(parts))).encode() if parts else b""
