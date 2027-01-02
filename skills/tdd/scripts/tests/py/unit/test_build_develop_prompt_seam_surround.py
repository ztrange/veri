"""In-process cases for veri/build_develop_prompt.py: the seam and surround prompts."""
import importlib
import importlib.util

import pytest
from build_develop_prompt_support import runs_issue_number  # noqa: F401

from conftest import SCRIPTS


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def test_main_renders_develop_seam_md_carrying_the_step_for_the_seam_phase_and_refuses_it_short_of_its_arguments_4106(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n\n## Legacy\n")
    step = "wrap parse() in src/parse.py:10-80 through the `parse` CLI ⟦phases: seam,surround⟧ ⟦criterion 1⟧"

    code = build_develop_prompt.main(["seam", str(spec), step, "make test"])
    out, err = capsysbinary.readouterr()
    short = build_develop_prompt.main(["seam", str(spec), step])
    short_err = capsysbinary.readouterr().err

    assert (code, err, b"## Phase: develop-seam" in out, step.encode() in out) == (0, b"", True, True)
    assert (short, b"seam needs 4 arguments" in short_err) == (2, True)


def test_main_renders_develop_surround_md_for_the_surround_phase_and_a_revise_of_surround_that_may_rewrite_the_step_s_cases_4107(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n\n## Legacy\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REASON: a case imports parse_inner from inside the region\n")
    step = "wrap parse() in src/parse.py:10-80 through the `parse` CLI \u27e6phases: seam,surround\u27e7 \u27e6criterion 1\u27e7"
    prompts = SCRIPTS / "prompts"
    rewrite = (prompts / "_develop-test-rewrite-surround.md").read_bytes().rstrip(b"\n")
    none = (prompts / "_develop-test-rewrite-none.md").read_bytes().rstrip(b"\n")

    code = build_develop_prompt.main(["surround", str(spec), step, "make test"])
    out, err = capsysbinary.readouterr()
    short = build_develop_prompt.main(["surround", str(spec), step])
    short_err = capsysbinary.readouterr().err
    revised = build_develop_prompt.main(["revise", "surround", str(spec), step, "make test", str(reason)])
    revise_out, revise_err = capsysbinary.readouterr()

    assert (code, err, b"## Phase: develop-surround" in out, step.encode() in out) == (0, b"", True, True)
    assert (short, b"surround needs 4 arguments" in short_err) == (2, True)
    assert (revised, revise_err, b"(redoing surround)" in revise_out, b"a case imports parse_inner" in revise_out,
            rewrite in revise_out, none in revise_out) == (0, b"", True, True, True, False)
