### `send_parts` journals the url of a `step-done` comment without its trailing newline ⟦replacement⟧ ⟦criterion 1⟧
- test-only | Duplicated Code: Extract Function — in `skills/tdd/scripts/tests/py/unit/test_comment_send_parts.py`, both cases repeat the import, `.git` and chdir setup and the reading of `events.jsonl`; move each into a helper in that file, keeping the expected values literal
