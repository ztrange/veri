"""Source-text audit of the shipped modules: the starts of `gh` without `github.bounded` that `gh_starts` names.

Each case's subject is source text: a planted package, read as text.
"""
from test_no_graphql_gh_calls import gh_starts

PLANTED = """\
import subprocess
import fused
import github

subprocess.run(("gh", "api", "user"))
fused.call("gh", "api", "user")
fused.checked(1, "gh", "api", "user")
fused.call("gh", "api", "user", run=github.bounded)
fused.checked(1, "gh", "api", "user", run=github.bounded)
argv = ("gh", "api", "user")
"""


def test_a_tuple_argv_and_a_helper_start_of_gh_without_github_bounded_are_named_by_file_and_line(tmp_path):
    """Its subject is source text: a planted package, read as text."""
    (tmp_path / "offender.py").write_text(PLANTED, encoding="utf-8")

    assert sorted(f.split(" ")[0] for f in gh_starts(tmp_path)) == ["offender.py:5", "offender.py:6", "offender.py:7"]


POPEN_FAMILY = """\
import subprocess

subprocess.Popen(("gh", "api", "user"))
subprocess.check_output(("gh", "api", "user"))
subprocess.check_call(("gh", "api", "user"))
subprocess.call(("gh", "api", "user"))
"""


def test_a_tuple_argv_of_gh_handed_to_popen_check_output_check_call_or_call_is_named_by_file_and_line(tmp_path):
    """Its subject is source text: a planted package, read as text."""
    (tmp_path / "offender.py").write_text(POPEN_FAMILY, encoding="utf-8")

    assert sorted(f.split(" ")[0] for f in gh_starts(tmp_path)) == [
        "offender.py:3", "offender.py:4", "offender.py:5", "offender.py:6"]


RUN_SCRIPT = """\
import fused
import github

fused.run_script("gh", "api", "user")
fused.run_script("gh", "api", "user", run=github.bounded)
"""


def test_a_run_script_start_of_gh_without_github_bounded_is_named_by_file_and_line(tmp_path):
    """Its subject is source text: a planted package, read as text."""
    (tmp_path / "offender.py").write_text(RUN_SCRIPT, encoding="utf-8")

    assert [f.split(" ")[0] for f in gh_starts(tmp_path)] == ["offender.py:4"]
