"""#5233: wrong_test_route reads no event log from a working directory outside the case's tmp_path."""
import importlib
import json
import shutil
import tempfile
from pathlib import Path

from conftest import bare_route

SPEC = ["--spec", ".tdd/issue-0-spec.md"]


def _workdir(with_event):
    root = tempfile.mkdtemp(prefix="veri-5233-")
    work = Path(root)
    suite = work / "tests" / "py" / "unit"
    suite.mkdir(parents=True)
    (suite / "test_ledger.py").write_text(
        "def test_main_returns_zero():\n    pass\n\n"
        "def test_main_counts_a_repair_text_as_a_repair():\n    pass\n")
    if with_event:
        (work / ".tdd").mkdir()
        (work / ".tdd" / "events.jsonl").write_text(
            json.dumps({"event": "reroute", "issue": "", "step": "", "kind": "red"}) + "\n")
    return work


def test_main_5233_routes_the_same_with_a_reroute_event_in_the_outside_working_directory_log(
        run_cli, tmp_path):
    wrong_test_route = importlib.import_module("veri.wrong_test_route")
    contradicted = "test_main_counts_a_repair_text_as_a_repair"
    report = tmp_path / "green-report.txt"
    report.write_text("SUITE: make test\nWRONG_TEST: %s asserts the opposite of the criterion\n" % contradicted
                      + "CONTRADICTS: %s\n" % contradicted)
    results = []
    for with_event in (False, True):
        work = _workdir(with_event)
        try:
            code, stdout, stderr = run_cli(
                wrong_test_route, SPEC + [str(report), "test_main_returns_zero"], cwd=work)
        finally:
            shutil.rmtree(work)
        results.append((code, bare_route(stdout)))

    assert results[1] == results[0]
