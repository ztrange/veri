# Plan for #5169 — near-duplicates.sh exits 2 with UnicodeDecodeError on a commit that adds a binary file, bailing the run no-verdict

- [x] A commit adding a binary, non-UTF-8 file beside a text file holding an added copy of an older function: near-duplicates.sh skips the binary file and still prints the text file's pair, exiting 0 rather than 2 (a process case over a scratch git repository, in skills/tdd/scripts/tests/py/unit/test_near_duplicates.py) ⟂ refactor pending
