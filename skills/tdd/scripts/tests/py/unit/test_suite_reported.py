"""suite-reported.sh's computation, run in-process."""
import suite_reported


def test_suite_reported_develop_diff_possible_bug_without_suite_line_exit_0_no_report_missing_event_5597(run_cli, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd/develop-diff.out").write_text(
        "POSSIBLE-BUG: tests/test_a.py::test_split expects [300, 300, 300], code yields [300, 300, 299]\n")

    code, _, _ = run_cli(suite_reported, ["develop-diff"], env={"VERI_ISSUE": "1"}, cwd=tmp_path)

    events = tmp_path / ".tdd/events.jsonl"
    assert code == 0
    assert not events.exists() or "report-missing" not in events.read_text()


def test_suite_reported_revise_diff_possible_bug_without_suite_line_exit_0_no_report_missing_event_5597(run_cli, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd/revise-diff-1.out").write_text(
        "POSSIBLE-BUG: tests/test_a.py::test_split expects [300, 300, 300], code yields [300, 300, 299]\n")

    code, _, _ = run_cli(suite_reported, ["revise-diff-1"], env={"VERI_ISSUE": "1"}, cwd=tmp_path)

    events = tmp_path / ".tdd/events.jsonl"
    assert code == 0
    assert not events.exists() or "report-missing" not in events.read_text()
