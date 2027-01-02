"""In-process cases for veri/build_verify_prompt.py: the green paragraphs a step's trailing marks choose."""
import importlib
import importlib.util
import re

import pytest
from build_verify_prompt_support import (
    tracked_tree,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def test_main_renders_a_ci_repair_green_prompt_judged_by_ci_evidence_and_not_by_the_revert_goes_red_check_and_an_unmarked_green_prompt_carries_no_such_paragraph_1473(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')

    def rendered(step):
        code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit", "green", str(spec),
                                         "tests/py/test_zorblat.py", "test_zorblat_frobs_a_nitz"])
        out, _ = capsysbinary.readouterr()
        assert code == 0
        return re.sub(rb"\s+", b" ", out)

    marked = rendered("zorblat sorts on CI only ⟦ci-repair⟧ ⟦criterion 1⟧")
    unmarked = rendered("zorblat sorts ⟦criterion 1⟧")

    line = next(line for line in (SCRIPTS / "prompts" / "_verify-green-ci-repair.md").read_bytes().splitlines()
                if line and b"{{" not in line)
    line = re.sub(rb"\s+", b" ", line)

    assert (line in marked, line in unmarked) == (True, False)


def test_main_renders_the_fixture_repair_paragraph_in_the_green_prompt_of_a_marked_step_only_rejecting_a_named_path_or_hunk_and_passing_only_when_confined_1021(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"The awake-clock stub must not leak wall time.\n")
    marked = ("the case passes under load: repairs the fixture 'awake-clock' in tests/zorblat.test.sh, "
              "reproduced by a case in tests/zorblat.test.sh ⟦fixture-repair⟧ ⟦criterion 1⟧")
    unmarked = "the case passes under load ⟦criterion 1⟧"

    def rendered(step, phase, third):
        code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit",
                                         *(["--step-green", "0123abc"] if phase == "refactor" else []), phase, str(spec),
                                         "tests/zorblat.test.sh", third])
        out, _ = capsysbinary.readouterr()
        assert code == 0
        return re.sub(rb"\s+", b" ", out)

    base = "a" * 40
    prompts = {"marked green": rendered(marked, "green", "case"), "unmarked green": rendered(unmarked, "green", "case"),
               "marked red": rendered(marked, "red", "case"), "marked refactor": rendered(marked, "refactor", base)}
    line = next(line for line in (SCRIPTS / "prompts" / "_verify-green-fixture-repair.md").read_bytes().splitlines()
                if line and b"{{" not in line)
    line = re.sub(rb"\s+", b" ", line)

    assert {key: line in prompt for key, prompt in prompts.items()} == {
        "marked green": True, "unmarked green": False, "marked red": False, "marked refactor": False}


def _fragment_line(name):
    line = next(line for line in (SCRIPTS / "prompts" / name).read_bytes().splitlines() if line.strip() and b"{{" not in line)
    return re.sub(rb"\s+", b" ", line).strip()


def test_main_gives_a_green_prompt_the_replaces_case_paragraph_only_to_a_step_whose_trailing_marks_include_the_mark_not_one_that_mentions_it_in_prose_or_backticks_1538(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')

    def rendered(step):
        code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit", "green", str(spec),
                                         "tests/py/test_zorblat.py", "test_zorblat_frobs_a_nitz"])
        out, _ = capsysbinary.readouterr()
        assert code == 0
        return re.sub(rb"\s+", b" ", out)

    paragraph = _fragment_line("_verify-green-replaces-case.md")
    mention = "zorblat reads the ⟦replaces-case⟧ mark, quoted as `⟦replaces-case⟧` in prose"
    marked = rendered(f"{mention} ⟦replaces-case⟧ ⟦criterion 1⟧")
    mentioned = rendered(f"{mention} ⟦criterion 1⟧")

    assert [paragraph in marked, paragraph in mentioned] == [True, False]


def _green_paragraph_by_trailing_marker(tmp_path, capsysbinary, build_verify_prompt, mark, paragraph):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')

    def rendered(step):
        code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit", "green", str(spec),
                                         "tests/py/test_zorblat.py", "test_zorblat_frobs_a_nitz"])
        out, _ = capsysbinary.readouterr()
        assert code == 0
        return re.sub(rb"\s+", b" ", out)

    mention = f"zorblat reads the ⟦{mark}⟧ mark mid-sentence"
    return [paragraph in rendered(f"{mention} ⟦criterion 1⟧"),
            paragraph in rendered(f"{mention} ⟦{mark}⟧ ⟦criterion 1⟧")]


def test_main_renders_no_suite_repair_green_paragraph_for_a_step_naming_the_mark_mid_sentence_without_ending_in_it_1919(
        tmp_path, capsysbinary, build_verify_prompt):
    assert _green_paragraph_by_trailing_marker(
        tmp_path, capsysbinary, build_verify_prompt, "suite-repair", _fragment_line("_verify-green-suite-repair.md")) == [False, True]


def test_main_renders_no_ci_repair_green_paragraph_for_a_step_naming_the_mark_mid_sentence_without_ending_in_it_1919(
        tmp_path, capsysbinary, build_verify_prompt):
    assert _green_paragraph_by_trailing_marker(
        tmp_path, capsysbinary, build_verify_prompt, "ci-repair", _fragment_line("_verify-green-ci-repair.md")) == [False, True]


def test_main_renders_a_check_that_every_case_the_step_asks_for_exists_and_passes_only_in_the_last_listed_phase_1495(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat(nitz) replaces frob(nitz, quux), with a case refusing a sibling start.\n")
    step = ("Interface change: frob(nitz, quux) becomes zorblat(nitz) "
            "⟦phases: dual-stub, migrate, contract-a⟧ ⟦criterion 2⟧")

    def rendered(phase):
        code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit",
                                         *(["--step-green", "0123abc"] if phase == "refactor" else []), phase, str(spec),
                                         "tests/py/test_zorblat.py", "0123abc"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    check = (r"(?m)(^|\s)\d+\. [^.]{0,200}(case|test)[^.]{0,200}(exists?|present)[^.]{0,60}HEAD"
             r"[^.]{0,200}pass[^.]{0,200}\.[^.]{0,200}REJECT[^.]{0,100}(missing|absent)")
    carries = {phase: (lambda result: (result[0], re.search(check, result[1], re.I) is not None))(rendered(phase))
               for phase in ("migrate", "contract-a")}

    assert carries == {"migrate": (0, False), "contract-a": (0, True)}


def test_main_renders_no_every_case_exists_check_in_the_dual_stub_or_migrate_prompt_of_a_step_listing_dual_stub_migrate_contract_a_1495(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat(nitz) replaces frob(nitz, quux), with a case refusing a sibling start.\n")
    step = ("Interface change: frob(nitz, quux) becomes zorblat(nitz) "
            "⟦phases: dual-stub, migrate, contract-a⟧ ⟦criterion 2⟧")

    def rendered(phase):
        code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit",
                                         *(["--step-green", "0123abc"] if phase == "refactor" else []), phase, str(spec),
                                         "tests/py/test_zorblat.py", "0123abc"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    carries = {phase: (lambda result: (result[0], "Every case the step asks for exists" in result[1]))(rendered(phase))
               for phase in ("dual-stub", "migrate")}

    assert carries == {"dual-stub": (0, False), "migrate": (0, False)}


def test_main_numbers_the_last_phase_check_4_in_contract_a_6558(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat(nitz) replaces frob(nitz, quux).\n")
    step = ("Interface change: frob(nitz, quux) becomes zorblat(nitz) "
            "⟦phases: dual-stub, migrate, contract-a⟧ ⟦criterion 2⟧")

    code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit", "contract-a", str(spec),
                                     "tests/py/test_zorblat.py", "0123abc"])
    out, _ = capsysbinary.readouterr()

    assert (code, re.findall(rb"(?m)^(\d+)\. \*\*Every case the step asks for exists", out)) == (0, [b"4"])


def test_main_numbers_the_last_phase_check_5_in_migrate_6558(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat(nitz) replaces frob(nitz, quux).\n")
    step = ("Interface change: frob(nitz, quux) becomes zorblat(nitz) "
            "⟦phases: dual-stub, migrate⟧ ⟦criterion 2⟧")

    code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit", "migrate", str(spec),
                                     "tests/py/test_zorblat.py", "0123abc"])
    out, _ = capsysbinary.readouterr()

    assert (code, re.findall(rb"(?m)^(\d+)\. \*\*Every case the step asks for exists", out)) == (0, [b"5"])


def test_main_exits_2_naming_the_fixture_repair_partial_when_it_is_missing_for_a_marked_green_step_1021(
        tmp_path, capsysbinary):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    (scripts / "prompts").mkdir()
    (scripts / "veri" / "build_verify_prompt.py").write_bytes((SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    for name in ("verify-green.md", "_shared.md"):
        (scripts / "prompts" / name).write_bytes(b"x\n")
    loader = importlib.util.spec_from_file_location("build_verify_prompt_no_fixture_partial",
                                                    scripts / "veri" / "build_verify_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    step = ("the case passes under load: repairs the fixture 'awake-clock' in tests/zorblat.test.sh, "
            "reproduced by a case in tests/zorblat.test.sh ⟦fixture-repair⟧ ⟦criterion 1⟧")

    code = module.main(["--step", step, "--fast-cmd", "make unit", "green", str(spec), "t.py", "test_x"])

    assert (code, *capsysbinary.readouterr()) == (
        2, b"", f"build-verify-prompt: cannot read '{scripts / 'prompts' / '_verify-green-fixture-repair.md'}'\n".encode())


def test_4709_a_step_only_quoting_fixture_repair_in_its_prose_gets_no_fixture_repair_paragraph(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"The awake-clock stub must not leak wall time.\n")
    step = "document the `⟦fixture-repair⟧` mark in `a.md` ⟦criterion 1⟧"

    code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit", "green", str(spec),
                                     "tests/zorblat.test.sh", "case"])
    out, _ = capsysbinary.readouterr()
    line = next(line for line in (SCRIPTS / "prompts" / "_verify-green-fixture-repair.md").read_bytes().splitlines()
                if line and b"{{" not in line)

    assert (code, re.sub(rb"\s+", b" ", line) in re.sub(rb"\s+", b" ", out)) == (0, False)
