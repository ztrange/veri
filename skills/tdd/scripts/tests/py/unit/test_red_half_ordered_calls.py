"""In-process cases for veri/red_half.py's ordered list of inner calls and what each prints (#4026, #6441)."""
import importlib
import os

import pytest
from red_half_support import REPLACES, REPORT, Fake, make_red


@pytest.fixture
def red(monkeypatch, run_cli, tmp_path):
    """The shared red runner (red_half_support.make_red) for this file's cases."""
    return make_red(monkeypatch, run_cli, tmp_path)


READ = ("extract-result.sh", "step-cost.sh", "step-budget.sh")  # their stdout is read as a figure or a report


def test_4026_every_inner_call_prints_its_name_and_exit_then_its_stdout_and_its_stderr(red):
    class Marked(Fake):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) in READ:
                return code, out, err
            return code, "OUT<%d>\n" % len(self.calls) + out, "ERR<%d>\n" % len(self.calls)

    code, out, err, fake = red(fake=Marked())

    lines = out.splitlines()
    for i, c in enumerate(fake.calls, 1):
        if c[0] in READ or c[1][:1] == ("rev-parse",):  # the step start, read quietly into its record
            continue
        assert "OUT<%d>" % i in lines and "ERR<%d>" % i in err
        named = lines[lines.index("OUT<%d>" % i) - 1]
        assert named.startswith(c[0]) and named.endswith(" exit %d" % (3 if c[0] in (
            "stop-requested.sh", "red-divergence.sh") else 0))


def test_4026_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order(red):
    expected = ("refresh-spec.sh", "build-develop-prompt.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh",
                "run-leaf.sh", "wait-leaf.sh", "step-cost.sh", "step-budget.sh", "extract-result.sh",
                "red-divergence.sh", "unreplaced-cases.sh", "tests-frozen.sh", "event.sh", "run-verdict.sh",
                "red-setup.sh", "comment.sh")
    code, out, err, fake = red(step=REPLACES)

    made = [c[0] for c in fake.calls if c[0] != "git"]
    made += [os.path.basename(a) for c in fake.calls if c[0] == "detach-leaf.sh" for a in c[1] if a.endswith(".sh")]
    assert code == 0
    assert set(made) | {"event.sh"} == set(expected)
    firsts = [made.index(name) for name in expected if name in made and name not in (
        "supervise.sh", "run-leaf.sh", "run-verdict.sh")]
    assert firsts == sorted(firsts)


def test_6441_a_plain_steps_passes_makes_fails_at_base_as_a_listed_call_in_the_lists_order(red):
    red_half = importlib.import_module("veri.red_half")

    code, out, err, fake = red(fake=Fake(report=REPORT.replace("UNMODIFIED: FAILS", "UNMODIFIED: PASSES")))

    launch_only = ("git", "supervise.sh", "run-leaf.sh", "run-verdict.sh")
    made = [name for name in dict.fromkeys(fake.names()) if name not in launch_only]
    assert "fails-at-base.sh" in made, (code, out, err)
    assert made == [name for name in red_half.CALLS if name in made]
