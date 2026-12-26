"""Source-text audit of the shipped modules: the starts of `gh` without `github.bounded` that the source checks name.

Each case's subject is source text: a planted package, read as text.
"""
import pytest
import test_github_redaction
from test_no_graphql_gh_calls import gh_starts

from tree_index import VeriModules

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


HELD_AND_HANDED_ON = """\
import subprocess
import queued_merge_common as common


def held():
    argv = ("gh", "api", "user")
    subprocess.run(argv)


def handed_on(pid):
    common.network_gate(pid, "gh", "api", "user")
"""


def test_the_source_check_fails_on_a_gh_argv_held_in_a_variable_or_handed_to_network_gate(tmp_path):
    """Its subject is source text: a planted package, read as text."""
    (tmp_path / "offender.py").write_text(HELD_AND_HANDED_ON, encoding="utf-8")
    check = test_github_redaction.test_every_gh_command_line_a_veri_module_names_goes_through_github_bounded_or_carries_no_body_issue_3960

    with pytest.raises(AssertionError) as failed:
        check(VeriModules(tmp_path))

    assert [site in str(failed.value) for site in ("offender.py:6 (held)", "offender.py:11 (handed_on)")] == [True, True]
