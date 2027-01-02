"""What the verify-branch stage's unit files share: the branch base and the readers of the appended repair steps."""


BASE = "abc1234def5678"


def open_repairs(wt):
    return [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n")
            if line.startswith("- [ ] ") and "⟦branch-repair⟧" in line]


def named(steps, *texts):
    return [any(text in step for step in steps) for text in texts]
