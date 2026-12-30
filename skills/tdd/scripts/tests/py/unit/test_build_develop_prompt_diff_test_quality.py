"""A `⟦test-quality⟧` step's develop-diff and revise-diff prompts carry the test-quality fragment, no other step's do (#4120)."""
import importlib

import pytest

from conftest import SCRIPTS

FRAGMENT = (SCRIPTS / "prompts" / "_develop-diff-test-quality.md").read_bytes().rstrip(b"\n")
MARKED = "fix tests/test_a.py::test_b, weak-assertion ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧"
PLAIN = "drop the dead helper ⟦diff-checked⟧ ⟦criterion 2⟧"


@pytest.fixture
def bdp():
    return importlib.import_module("veri.build_develop_prompt")


def render(bdp, tmp_path, argv):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    parsed = bdp.arguments([str(spec) if arg == "<spec>" else arg for arg in argv])
    step = parsed.args[1]
    return bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False))


def test_the_diff_prompt_carries_the_fragment_for_a_test_quality_step_only(bdp, tmp_path, monkeypatch):
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the flip stayed green\n")
    monkeypatch.setenv("VERI_ISSUE", "7")

    carried = [FRAGMENT in render(bdp, tmp_path, argv) for argv in (
        ["diff", "<spec>", MARKED, "make test", "make unit"],
        ["diff", "<spec>", PLAIN, "make test", "make unit"],
        ["revise", "diff", "<spec>", MARKED, "make test", str(reason), "make unit"],
        ["revise", "diff", "<spec>", PLAIN, "make test", str(reason), "make unit"],
    )]

    assert carried == [True, False, True, False]


def test_the_diff_prompt_carries_the_redundant_fragment_for_a_redundant_case_step_only(bdp, tmp_path):
    fragment = (SCRIPTS / "prompts" / "_develop-diff-redundant.md").read_bytes().rstrip(b"\n")
    redundant = "delete tests/test_a.py::test_b, kept tests/test_a.py::test_c ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧"

    carried = [fragment in render(bdp, tmp_path, ["diff", "<spec>", step, "make test", "make unit"])
               for step in (redundant, MARKED, PLAIN)]

    assert carried == [True, False, False]


def test_6574_the_diff_prompt_carries_the_retire_pins_fragment_for_a_retire_pins_step_only(bdp, tmp_path, monkeypatch):
    path = SCRIPTS / "prompts" / "_develop-diff-retire-pins.md"
    fragment = path.read_bytes().rstrip(b"\n") if path.exists() else None
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"a break of the caller went unnoticed\n")
    monkeypatch.setenv("VERI_ISSUE", "7")
    retire = "delete the pins of `read` ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 3⟧"

    carried = [fragment is not None and fragment in render(bdp, tmp_path, argv) for step in (retire, MARKED, PLAIN)
               for argv in (["diff", "<spec>", step, "make test", "make unit"],
                            ["revise", "diff", "<spec>", step, "make test", str(reason), "make unit"])]

    assert carried == [True, True, False, False, False, False]
