"""Shared paths, bodies and the based history for the in-process `check-earlier` cases of veri/tests_frozen.py."""
# Names, not literals, in calls: a literal suite path reads as a nested run.
SUITE = "tests/test_suite.py"


FIXTURE = "tests/test_fixture.py"


OLDER = "def test_older_case():\n    assert True\n"


def make_based(tmp_path, fed_commits):
    """tmp_path holding tests/ and .tdd/, the suite holding OLDER committed as "base"; returns the fed_commits log."""
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / SUITE).write_text(OLDER)
    repo = fed_commits()
    repo.add("tests")
    repo.commit("base")
    return repo
