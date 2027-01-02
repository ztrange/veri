"""In-process cases for veri/green_half.py: the judged tree recorded green for the baseline's full tier (#5586)."""
import importlib
import os

import pytest
from green_half_support import (
    Fake,
    make_green,
)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


def test_5586_a_verify_green_pass_records_the_judged_tree_green_so_baseline_full_tier_prints_skip(
        green, run_cli, tmp_path):
    """A PASS records its tree under the key a green baseline uses; --green then prints skip for that tree."""
    baseline = importlib.import_module("veri.baseline_full_tier")
    tree = "e" * 40

    class Recording(Fake):
        def __call__(self, name, *args, cwd=None, **kw):
            if os.path.basename(name) == "baseline-full-tier.sh":
                self.calls.append(("baseline-full-tier.sh", args, cwd, None, kw))
                code, out, err = run_cli(baseline, list(args), cwd=str(tmp_path))
                return code, out, err
            if os.path.basename(name) == "git" and args and args[-1].endswith("^{tree}"):
                return 0, tree + "\n", ""
            return super().__call__(name, *args, cwd=cwd, **kw)

    (green.wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make test\n" % green.wt)
    code, _, _, _ = green(fake=Recording())
    assert code == 0

    asked, printed, _ = run_cli(baseline, ["--green", "12", tree, "make unit", "make test"], cwd=str(tmp_path))
    assert (asked, printed.strip()) == (0, "skip")


def test_5586_a_verify_green_reject_records_no_green_tree_so_baseline_full_tier_still_prints_run(
        green, run_cli, tmp_path):
    """A REJECT writes no record for the tree it judged; --green still prints run for it."""
    baseline = importlib.import_module("veri.baseline_full_tier")
    tree = "e" * 40

    class Recording(Fake):
        def __call__(self, name, *args, cwd=None, **kw):
            if os.path.basename(name) == "baseline-full-tier.sh":
                self.calls.append(("baseline-full-tier.sh", args, cwd, None, kw))
                code, out, err = run_cli(baseline, list(args), cwd=str(tmp_path))
                return code, out, err
            if os.path.basename(name) == "git" and args and args[-1].endswith("^{tree}"):
                return 0, tree + "\n", ""
            return super().__call__(name, *args, cwd=cwd, **kw)

    (green.wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\nfull_cmd=make test\n" % green.wt)
    code, _, _, _ = green(fake=Recording(answers={("wait-leaf.sh", "verdict-green"): (1, "")}))
    assert code == 1

    asked, printed, _ = run_cli(baseline, ["--green", "12", tree, "make unit", "make test"], cwd=str(tmp_path))
    assert (asked, printed.strip()) == (0, "run")
