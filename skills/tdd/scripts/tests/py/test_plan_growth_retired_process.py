"""PRD 047.3 (#4953): a run's plan grows as far as it needs, so no tracked file names the growth bound's knob,
its `split` subcommand or its three bail causes outside the records that say they are gone."""
import subprocess

import pytest

import conftest
from conftest import ROOT

# Spelled in parts, so this file names none of them whole.
RETIRED = (
    "VERI_STEP_" + "GROWTH_PERCENT",
    "ledger-growth.sh " + "split",
    "step-" + "too-big",
    "prep-" + "owed",
    "tidy-first-" + "owed",
)

ADR = ROOT / "docs" / "adr" / "0042-a-plan-grows-as-far-as-it-needs.md"
SUPERSEDED = ROOT / "docs" / "adr" / "0022-the-ledger-grows-mid-run.md"


def git_grep_argv(tokens):
    """The `git grep` naming every tracked file that holds any token whole, outside .tdd/, specs/ and docs/adr/."""
    patterns = [arg for token in tokens for arg in ("-e", token)]
    return ["git", "-C", str(ROOT), "grep", "-l", "-F", *patterns, "--", ".", ":!.tdd", ":!specs", ":!docs/adr"]


def test_4953_the_grep_names_every_token_and_excludes_only_the_run_records_the_specs_and_the_adrs():
    argv = git_grep_argv(RETIRED)

    assert (
        [argv[i + 1] for i, arg in enumerate(argv) if arg == "-e"],
        argv[argv.index("--") + 1:],
    ) == (list(RETIRED), [".", ":!.tdd", ":!specs", ":!docs/adr"])


def test_4953_adr_0042_supersedes_only_adr_0022s_growth_bound_and_adr_0022_points_to_it():
    adr = " ".join(ADR.read_text().split())
    superseded = SUPERSEDED.read_text()

    assert (
        "supersedes ADR-0022's plan-growth bound only" in adr,
        "the rest of ADR-0022" in adr and "stands" in adr,
        "[ADR-0042](0042-a-plan-grows-as-far-as-it-needs.md)" in superseded,
    ) == (True, True, True)


@pytest.mark.process("git: git grep -l -F over the repository's tracked files")
@pytest.mark.tree_audit("every tracked file outside .tdd/, specs/ and docs/adr/")
def test_4953_no_tracked_file_names_the_retired_plan_growth_bound(monkeypatch, request):
    monkeypatch.setitem(conftest.STARTS_GIT_IN_REPOSITORY_EXEMPT, conftest.case_tail(request),
                        "the repository's own tracked files are the subject")
    found = subprocess.run(git_grep_argv(RETIRED), capture_output=True, text=True)

    assert (found.returncode, found.stdout) == (1, ""), found.stderr
