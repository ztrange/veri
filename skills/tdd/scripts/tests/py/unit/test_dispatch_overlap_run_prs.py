"""In-process cases for veri/dispatch.py: which pull requests and paths the overlap guard counts."""
import contextlib
import importlib

import pytest
from dispatch_support import (
    _REAL,
    _overlap_case,
    _serve_pulls,
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)
from veri import github_pulls


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def _real_overlap_reads(monkeypatch, dispatch, prs, bodies, diffs):
    monkeypatch.setattr(dispatch, "run_pr_paths", _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: prs)
    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", lambda number: diffs[number])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: bodies[issue])


def test_main_counts_only_a_path_an_issue_body_names_in_backticks_not_one_it_names_in_prose_issue_3478(
        monkeypatch, capsys, tmp_path, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12", "15", "18"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Change `{path}` and the `conductor` wording.\n",
                         "15": f"Touches {path} too, named in prose; run `make test`.\n",
                         "18": "Nothing named.\n", "80": "Other work.\n"},
                        {90: [path, "conductor"]})

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], f"skip 12 {path} https://github.com/o/r/pull/90\n")


def test_main_counts_only_an_open_draft_pr_on_a_tdd_branch_as_a_run_pr_issue_3478(
        monkeypatch, tmp_path, dispatch):
    path, other = "skills/tdd/scripts/veri/dispatch.py", "skills/tdd/scripts/veri/dispatch_reads.py"

    def pr(number, draft, head):
        return {"number": number, "url": f"https://github.com/o/r/pull/{number}", "isCrossRepository": False, "isDraft": draft,
                "headRefName": head, "headRefOid": "aaa"}

    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["15", "12"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [pr(90, True, "tdd/80-run"), pr(91, False, "tdd/81-ready"), pr(92, True, "fix-by-hand")],
                        {"12": f"Change `{path}`.\n", "15": f"Change `{other}`.\n", "80": "Other work.\n"},
                        {90: [other], 91: [path], 92: [path]})

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert launches == ["12"]


def test_main_launches_an_issue_naming_only_the_veri_readme_and_scripts_md_both_changed_by_an_open_run_draft_pr_with_no_skip_line_issue_5277(
        monkeypatch, capsys, tmp_path, dispatch):
    readme, scripts = "skills/tdd/scripts/veri/README.md", "skills/tdd/SCRIPTS.md"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Update `{readme}` and `{scripts}`.\n"},
                        {90: [readme, scripts]})

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (launches, capsys.readouterr().out) == (["12"], "")


def test_main_launches_an_issue_naming_only_requirements_md_and_graded_paths_changed_by_an_open_run_draft_pr_with_no_skip_line_issue_5277(
        monkeypatch, capsys, tmp_path, dispatch):
    paths = ["skills/tdd/REQUIREMENTS.md", "skills/tdd/GRADED", "docs/adr/GRADED"]
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": "Update " + ", ".join(f"`{p}`" for p in paths) + ".\n"},
                        {90: paths})

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (launches, capsys.readouterr().out) == (["12"], "")


def test_main_still_skips_an_issue_naming_a_module_an_open_run_draft_pr_changes_beside_index_files_it_also_changes_naming_the_module_issue_5277(
        monkeypatch, capsys, tmp_path, dispatch):
    readme, scripts, module = "skills/tdd/scripts/veri/README.md", "skills/tdd/SCRIPTS.md", "skills/tdd/scripts/veri/dispatch.py"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["12", "15"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Update `{readme}`, `{scripts}` and `{module}`.\n", "15": "Nothing named.\n", "80": "Other work.\n"},
                        {90: [readme, scripts, module]})

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], f"skip 12 {module} https://github.com/o/r/pull/90\n")


def test_5288_main_launches_an_issue_naming_a_path_changed_by_the_draft_pr_of_a_run_blocked_by_that_issue(
        monkeypatch, capsys, tmp_path, dispatch):
    path = "f.go"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["15"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-refactor", "headRefOid": "aaa"}],
                        {"15": f"Cover `{path}`.\n", "80": f"Refactor `{path}`.\n\n## Blocked by\n\n- #15\n"},
                        {90: [path]})

    with contextlib.suppress(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["15"], "")


def test_5288_main_skips_an_issue_naming_a_path_changed_by_the_draft_pr_of_a_run_not_blocked_by_that_issue(
        monkeypatch, capsys, tmp_path, dispatch):
    path = "f.go"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["16"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-refactor", "headRefOid": "aaa"}],
                        {"16": f"Cover `{path}`.\n", "80": f"Refactor `{path}`.\n\n## Blocked by\n\n- #15\n"},
                        {90: [path]})

    with contextlib.suppress(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == ([], f"skip 16 {path} https://github.com/o/r/pull/90\nqueue-blocked https://github.com/o/r/pull/90\n")


@pytest.mark.parametrize("run_body", [
    "## Blocked by\n\n- #150\n",
    "Follows up #15.\n\n## Blocked by\n\n- #7\n",
    "## Blocked by\n\n- #7\n\n## Notes\n\n- #15\n",
    "## Blocked by\n\n- 15\n",
], ids=["longer-number", "outside-section", "later-section", "bare-number"])
def test_5288_main_still_skips_an_issue_the_blocked_by_section_of_a_run_does_not_name_as_hash_number(
        monkeypatch, capsys, tmp_path, dispatch, run_body):
    path = "f.go"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["15"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-refactor", "headRefOid": "aaa"}],
                        {"15": f"Cover `{path}`.\n", "80": f"Refactor `{path}`.\n\n" + run_body},
                        {90: [path]})

    with contextlib.suppress(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == ([], f"skip 15 {path} https://github.com/o/r/pull/90\nqueue-blocked https://github.com/o/r/pull/90\n")


def test_main_reads_the_queue_at_most_once_per_overlap_poll_window_while_everything_overlaps_yet_reports_a_conductor_exit_on_the_next_pass_issue_3478(
        monkeypatch, tmp_path, dispatch):
    times = [0, 10, 70, 80, 90]
    queue_reads = []
    path = "skills/tdd/scripts/veri/dispatch.py"
    _, waits = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: queue_reads.append(times[len(waits)]) or ["12"], {}, None,
        waits_before_stop=len(times))
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/80-other", "headRefOid": "aaa"}],
                        {"12": f"Change `{path}`.\n", "80": "Other work.\n"}, {90: [path]})
    (tmp_path / ".tdd" / "wt" / "5").mkdir(parents=True)
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"] if len(waits) < 4 else [])
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### ✅ Done — https://github.com/o/r/pull/9\n")

    code = dispatch.main(["--target", "2"])

    assert (code, queue_reads, len(waits)) == (0, [0, 70], 4)


@pytest.mark.parametrize("where, launched, said", [
    ({"isCrossRepository": True}, ["7"], ""),
    ({"head": {"ref": "tdd/9-x", "sha": "aaa", "repo": None}, "base": {"repo": {"full_name": "o/r"}}}, ["7"], ""),
    ({"isCrossRepository": False}, [],
     "skip 7 skills/tdd/scripts/veri/dispatch_reads.py https://github.com/o/r/pull/90\nqueue-blocked https://github.com/o/r/pull/90\n"),
])
def test_main_counts_a_draft_on_a_tdd_branch_as_a_run_pr_only_when_its_head_is_in_this_repository_issue_3975(
        monkeypatch, capsys, tmp_path, dispatch, where, launched, said):
    # A fork's draft on tdd/9-x, which anyone can open, must not make dispatch skip #7 (PRD 022.16, OV1).
    path = "skills/tdd/scripts/veri/dispatch_reads.py"
    launches, _ = _overlap_case(monkeypatch, tmp_path, dispatch, lambda: ["7"], {}, None)
    _real_overlap_reads(monkeypatch, dispatch,
                        [dict({"number": 90, "url": "https://github.com/o/r/pull/90", "isDraft": True,
                               "headRefName": "tdd/9-x", "headRefOid": "aaa"}, **where)],
                        {"7": f"Change `{path}`.\n", "9": "Other work.\n"}, {90: [path]})

    try:
        dispatch.main(["--target", "1"])
    except _StopWaiting:
        pass

    assert (launches, capsys.readouterr().out) == (launched, said)


def test_launchable_ignores_the_candidates_own_run_draft_pr_naming_a_path_it_changes_and_prints_no_skip_issue_3690(
        monkeypatch, capsys, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    dispatch._reads.clear()
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 88, "url": "https://github.com/o/r/pull/88", "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/86-x", "headRefOid": "aaa"}],
                        {"86": f"Change `{path}`.\n"},
                        {88: [path]})

    result = dispatch.launchable("86", dispatch.run_pr_paths(), set())

    assert (result, capsys.readouterr().out) == (True, "")


def test_launchable_still_skips_for_another_issues_run_draft_pr_changing_a_path_the_candidate_names_issue_3690(
        monkeypatch, capsys, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    url = "https://github.com/o/r/pull/89"
    dispatch._reads.clear()
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 89, "url": url, "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/87-x", "headRefOid": "bbb"}],
                        {"86": f"Change `{path}`.\n", "87": "Other work.\n"},
                        {89: [path]})

    result = dispatch.launchable("86", dispatch.run_pr_paths(), set())

    assert (result, capsys.readouterr().out) == (False, f"skip 86 {path} {url}\n")


def test_launchable_skips_for_a_run_draft_pr_whose_issue_number_merely_starts_with_the_candidates_issue_3690(
        monkeypatch, capsys, dispatch):
    path = "skills/tdd/scripts/veri/dispatch.py"
    url = "https://github.com/o/r/pull/90"
    dispatch._reads.clear()
    _real_overlap_reads(monkeypatch, dispatch,
                        [{"number": 90, "url": url, "isCrossRepository": False, "isDraft": True,
                          "headRefName": "tdd/36860-x", "headRefOid": "ccc"}],
                        {"3686": f"Change `{path}`.\n", "36860": "Other work.\n"},
                        {90: [path]})

    result = dispatch.launchable("3686", dispatch.run_pr_paths(), set())

    assert (result, capsys.readouterr().out) == (False, f"skip 3686 {path} {url}\n")
