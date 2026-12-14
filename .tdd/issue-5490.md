# Plan for #5490 — Four process cases assume a non-root user (chmod 000, /dev's owner), so make test is red as root in a Claude Code cloud session

- [ ] as uid 0, the three verify cases' git reads the tree without CAP_DAC_OVERRIDE and CAP_DAC_READ_SEARCH, so the leaf's mode-000 file is unreadable to it and verify.py refuses ⟦criterion 1⟧
- [ ] as uid 0, the 3966 owned-by-another-user case names a closed directory under tmp_path chowned to another uid ⟦criterion 2⟧
