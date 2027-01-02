"""Shared constants and helpers of the tests_frozen_rerecord earlier-step cases."""

# Names, not literals, in calls: a literal suite path reads as a nested run.
SUITE = "tests/test_suite.py"


GO_SUITE = "suite_test.go"


LEDGER = ".tdd/ledger.md"


OLDER = "def test_older_case():\n    assert True\n"


PINNED = OLDER + "\n\ndef test_pinned_2199():\n    assert %s\n"


STEPS = "step one adds a case", "step two ⟦diff-checked⟧ ⟦criterion 1⟧", "step three adds another"


def _based(root, fed_commits, branch="main", also=()):
    """root holding tests/ and .tdd/, the suite holding OLDER committed as "base" with the files `also` names; returns
    the fed_commits log."""
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / ".tdd").mkdir()
    (root / SUITE).write_text(OLDER)
    repo = fed_commits(root=root, branch=branch)
    repo.add("tests", *also)
    repo.commit("base")
    return repo
