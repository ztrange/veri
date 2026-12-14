"""In-process cases for owed-ops.sh: replays the operations a cloud session recorded owed."""
import importlib


def test_no_verb_or_a_verb_other_than_drain_prints_the_usage_line_exits_2_and_calls_neither_gh_nor_git(
        run_cli, fake_processes):
    fake = fake_processes.answers({})
    module = importlib.import_module("veri.owed_ops")

    results = [run_cli(module, argv) for argv in ([], ["replay"])]

    assert ([(code, out, "usage: owed-ops.sh drain" in err) for code, out, err in results], fake.calls) == (
        [(2, "", True), (2, "", True)], [])
