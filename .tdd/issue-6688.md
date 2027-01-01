# Plan for #6688 — A stray unreadable git file above a worktree stops veri

- [x] From a linked worktree outside its plain clone, below a directory whose `.git` file is not valid UTF-8, `run_dir.main_tree_from_files` answers the clone, where it now stops with `UnicodeDecodeError` (one small case in `unit/test_run_dir.py`, the layout written by hand, no git) ⟦criterion 1⟧ ⟂ refactor pending
