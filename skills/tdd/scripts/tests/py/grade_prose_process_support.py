"""What the cases for grade-prose.sh in a real process share: the stub claude, a requirements list and a unit's prose."""
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]


STUB = """#!/bin/sh
{ printf '%s\\n' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}'
"""


REQUIREMENTS = """## guide/unit.md

| ID | Requirement | Why |
|---|---|---|
| A1 | The widget is blue. | because |
| A2 | The widget never hums. | because |
"""


PROSE = "The widget is painted a deep blue.\nIt stays silent.\n"


def rows_stub(fails):
    """A grader that answers exactly the rows its prompt asks about: FAIL with its reason for each id in fails, PASS for the rest."""
    arms = "".join('    %s) body="$body\\n$id: FAIL - %s"; verdict=REJECT ;;\n' % (i, r) for i, r in fails.items())
    return """#!/bin/sh
{ printf '%s\\n' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"
body=""; verdict=PASS
for id in $(sed -n '/^Requirements:$/,$ s/^\\([A-Z][0-9]*\\): .*/\\1/p' "$VERI_TEST_STUB_RECORD"); do
  case "$id" in
""" + arms + """    *) body="$body\\n$id: PASS - ok" ;;
  esac
done
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"BEGIN GRADES'"$body"'\\nVERDICT: '"$verdict"'\\nEND GRADES"}'
"""
