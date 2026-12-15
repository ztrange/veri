"""In-process cases for delete-run-records.sh: deletes a merged run's records from origin."""
import importlib


def test_no_argument_prints_the_usage_line_naming_the_script_exits_2_and_calls_neither_gh_nor_git_issue_5559(
        run_cli, fake_processes):
    fake = fake_processes.answers({})
    module = importlib.import_module("veri.delete_run_records")

    code, out, err = run_cli(module, [])

    assert (code, out, "delete-run-records.sh" in err, fake.calls) == (2, "", True, [])
