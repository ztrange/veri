# Plan for #5487 — Unmarked-case directory-listing guard misses pathlib glob on Python 3.13, so make unit is red there

- [x] an unmarked case that lists a repository directory through pathlib rglob or iterdir, os.walk or glob.glob fails naming the case and the directory on both 3.12 and 3.13, while one listing its own tmp_path passes ⟦criterion 2⟧
- [x] the planted unmarked case that globs skills/tdd/scripts fails on Python 3.13 naming the case and the directory, as on 3.12 ⟦criterion 1⟧
- [x] make unit is green on a 3.13 venv and on a 3.12 venv ⟦criterion 3⟧
