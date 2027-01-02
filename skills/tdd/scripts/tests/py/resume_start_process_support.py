"""Constants the resume-start.sh process cases share: the ledger, its plan and the git identity."""


LEDGER = ".tdd/issue-12.md"


STEP = "two docs ⟦diff-checked⟧ ⟦criterion 2⟧"


PLAN = "# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] %s\n" % STEP


IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_EDITOR": "true"}
