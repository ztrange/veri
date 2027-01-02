"""In-process cases for veri/build_verify_prompt.py: the dual-stub, migrate, contract, pin, surround, break and rebase phases."""
import importlib
import importlib.util
import os
import re

import pytest
from build_verify_prompt_support import (
    SPEC_TEXT,
    TESTPATH,
    USAGE,
    make_spec,
    tracked_tree,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


@pytest.fixture
def spec(tmp_path):
    return make_spec(tmp_path)


def test_main_refuses_a_dual_stub_or_a_migrate_call_without_fast_cmd_with_exit_2_and_its_message_then_the_usage_line(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    results = {}
    for phase in ("dual-stub", "migrate"):
        code = build_verify_prompt.main([phase, str(spec), "t", "0123abc"])
        results[phase] = (code, *capsysbinary.readouterr())

    assert results == {
        phase: (2, b"", f"build-verify-prompt: {phase} needs --fast-cmd '<fast-tier test command>'\n".encode() + USAGE)
        for phase in ("dual-stub", "migrate")}


def test_main_admits_a_dual_stub_migrate_contract_a_or_contract_b_base_sha_only_as_7_to_40_lowercase_hex_and_refuses_any_other_with_exit_2_as_refactor_does(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    s = str(spec)
    phases = ("refactor", "dual-stub", "migrate", "contract-a", "contract-b")

    def run(argv):
        code = build_verify_prompt.main(argv)
        return (code, *capsysbinary.readouterr())

    def bad_sha(phase, value):
        return (2, b"", b"build-verify-prompt: " + phase.encode() + b" needs <base-sha>"
                b" as 7-40 lowercase hex characters, got '" + value + b"'\n" + USAGE)

    refused = {(phase, value): run(["--fast-cmd", "m", phase, s, "t", *([value.decode()] if value else [])])
               for phase in phases for value in (b"0123ABC", b"012345", b"0123abc\n", b"")}
    assert refused == {(phase, value): bad_sha(phase, value)
                       for phase in phases for value in (b"0123ABC", b"012345", b"0123abc\n", b"")}

    admitted = {phase: run(["--fast-cmd", "m", *(["--step-green", "0123abc"] if phase == "refactor" else []),
                            phase, s, "t", "0123456789abcdef0123456789abcdef01234567"])[::2]
                for phase in phases}
    assert admitted == dict.fromkeys(phases, (0, b""))


def test_main_of_both_prompt_builders_refuses_an_unknown_phase_with_exit_2_naming_migrate_contract_a_and_contract_b_among_the_phases_it_accepts(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    builders = {"build-develop-prompt": (importlib.import_module("veri.build_develop_prompt"),
                                         ["bogus", str(spec), "step", "make test"]),
                "build-verify-prompt": (build_verify_prompt, ["bogus", str(spec), "t"])}

    def answer(module, argv):
        code = module.main(argv)
        _, err = capsysbinary.readouterr()
        accepted = re.search(rb"unknown phase 'bogus' \(want ([^)]*)\)", err)
        named = accepted.group(1).split(b"|") if accepted else []
        return code, [phase for phase in ("migrate", "contract-a", "contract-b")
                      if phase.encode() not in named]

    assert {name: answer(*call) for name, call in builders.items()} == {
        "build-develop-prompt": (2, []), "build-verify-prompt": (2, [])}


@pytest.mark.parametrize("call", ["develop", "develop-revise", "verify"])
@pytest.mark.parametrize("phase", ["expand", "beside", "cover-new"])
def test_main_of_both_prompt_builders_refuses_a_removed_interface_phase_as_unknown_and_does_not_list_it_6742(
        tmp_path, monkeypatch, capsysbinary, build_verify_prompt, phase, call):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "7")
    (tmp_path / "spec.md").write_bytes(b"# spec\n")
    (tmp_path / "reason.txt").write_bytes(b"reason\n")
    develop = importlib.import_module("veri.build_develop_prompt")
    module, argv = {
        "develop": (develop, [phase, "spec.md", "step", "make test"]),
        "develop-revise": (develop, ["revise", phase, "spec.md", "step", "make test", "reason.txt"]),
        "verify": (build_verify_prompt, ["--fast-cmd", "make unit", phase, "spec.md", "t", "0123abc"]),
    }[call]

    code = module.main(argv)
    out, err = capsysbinary.readouterr()

    unknown = re.search(rb"unknown phase(?: to revise)? '%s' \(want [^)]*\bmigrate\b" % phase.encode(), err)
    listed = re.split(rb"[|\s()]+", err.replace(b"'%s'" % phase.encode(), b""))
    assert (code, out, bool(unknown), phase.encode() in listed) == (2, b"", True, False), err


def test_main_renders_the_dual_stub_migrate_contract_a_and_contract_b_verify_prompts_with_exit_0_no_stderr_and_each_its_own_phase_heading(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat(nitz) replaces frob(nitz, quux).\n")
    step = ("Interface change: frob(nitz, quux) becomes zorblat(nitz) "
            "⟦phases: dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion 2⟧")

    def rendered(phase):
        code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit",
                                         *(["--step-green", "0123abc"] if phase == "refactor" else []), phase, str(spec),
                                         "tests/py/test_zorblat.py", "0123abc"])
        out, err = capsysbinary.readouterr()
        return code, err, "## Phase: verify-%s" % phase in out.decode("utf-8", "surrogateescape")

    phases = ("dual-stub", "migrate", "contract-a", "contract-b")
    assert {phase: rendered(phase) for phase in phases} == {phase: (0, b"", True) for phase in phases}


def test_pin_refuses_missing_test_as_an_unknown_argument_with_exit_2_and_writes_no_prompt_5344(
        tmp_path, run_cli, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(SPEC_TEXT.encode())
    (tmp_path / "tests").mkdir()
    (tmp_path / TESTPATH).write_text("def test_slugify_lowercases():\n    pass\n")

    code, out, _ = run_cli(build_verify_prompt, [
        "--branch-base", "3f9a1c0", "--missing-test", "MISSING_TEST: slugify drops ampersands",
        "pin", str(spec), TESTPATH + "::test_slugify_lowercases"], cwd=tmp_path)

    assert (code, out) == (2, "")


def test_main_renders_a_verify_dual_stub_prompt_telling_the_blind_verifier_to_reject_a_diff_in_which_an_edited_case_does_not_stub_both_transports_or_fails_against_unmoved_production_or_weakens_an_assertion_2826(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"zorblat(nitz) is added beside frob(nitz, quux).\n")
    step = "Interface change: add zorblat(nitz) beside frob ⟦phases: dual-stub, migrate⟧ ⟦criterion 3⟧"

    code = build_verify_prompt.main(["--step", step, "--fast-cmd", "make unit", "dual-stub", str(spec),
                                     "tests/py/test_zorblat.py", "0123abc"])
    out, err = capsysbinary.readouterr()
    prompt = re.sub(rb"\s+", b" ", out)

    assert (code, err) == (0, b""), err
    assert (b"## Phase: verify-dual-stub" in prompt, b"git diff 0123abc..HEAD" in prompt) == (True,) * 2, out


def test_main_renders_the_pin_prompt_with_no_before_state_probe_and_refuses_a_non_hex_branch_base_2900(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"slugify must lowercase.\n")
    base = "3f9a1c07e2b4"
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_slugify.py").write_text("def test_slugify_lowercases():\n    pass\n")

    def run(argv):
        code = build_verify_prompt.main(argv)
        return (code, *capsysbinary.readouterr())

    pin = ["pin", str(spec), "tests/test_slugify.py", "tests/test_slugify.py::test_slugify_lowercases"]
    filled = run(["--branch-base", base, *pin])
    prompt = filled[1].decode("utf-8", "surrogateescape")
    refused = {value: run(["--branch-base", value, *pin])[::2] for value in ("nothex", "3f9a1C0", "3f9a1c0\n")}
    assert {
        "exit": filled[0],
        "names its test ids": "`tests/test_slugify.py tests/test_slugify.py::test_slugify_lowercases`" in prompt,
        "no before-state probe": "--before" not in prompt and base not in prompt,
        "no slot left": "{{BRANCH_BASE}}" not in prompt,
        "non-hex refusals": {value: (code, bool(err)) for value, (code, err) in refused.items()},
    } == {
        "exit": 0,
        "names its test ids": True,
        "no before-state probe": True,
        "no slot left": True,
        "non-hex refusals": {value: (2, True) for value in refused},
    }


def test_4107_surround_renders_verify_surround_md_from_the_pin_phase_s_inputs_alone_and_refuses_any_other_with_exit_2(
        tmp_path, spec, run_cli, build_verify_prompt):
    step = "wrap parse() in src/parse.py:10-80 through bin/parse \u27e6phases: seam,surround\u27e7 \u27e6criterion 1\u27e7"
    pin_inputs = ["--branch-base", "3f9a1c0", "surround", str(spec), "tests/test_parse_cli.py"]

    def render(argv):
        code, out, err = run_cli(build_verify_prompt, argv)
        return code, "## Phase: verify-surround" in out, "3f9a1c0" in out, err

    rendered = {"pin's inputs": render(pin_inputs),
                "pin's inputs and a target": render(pin_inputs + ["test_parse_prints_the_tree"]),
                "pin's inputs and its step": render(["--step", step] + pin_inputs)}
    refused = {name: run_cli(build_verify_prompt, argv)[::2] for name, argv in {
        "no branch base": ["surround", str(spec), "tests/test_parse_cli.py"],
        "a fast command": ["--fast-cmd", "make unit"] + pin_inputs,
        "a supersede base": ["--supersede-base", "3f9a1c0"] + pin_inputs,
        "a ledger": ["--ledger", str(tmp_path / "ledger.md")] + pin_inputs,
        "an extra positional": pin_inputs + ["test_parse_prints_the_tree", "extra"],
    }.items()}

    assert rendered == {name: (0, True, True, "") for name in rendered}
    assert {name: (code, "surround" in err or "too many" in err) for name, (code, err) in refused.items()} == {
        name: (2, True) for name in refused}


def test_4111_break_renders_verify_break_md_given_a_hex_base_sha_and_exits_2_for_any_other_value(
        spec, run_cli, build_verify_prompt):
    step = "wrap parse() in src/parse.py:10-80 through bin/parse \u27e6phases: seam,surround\u27e7 \u27e6criterion 1\u27e7"

    def run(*argv):
        code, out, err = run_cli(build_verify_prompt, ["--step", step, "--fast-cmd", "make unit", *argv])
        return code, "## Phase: verify-break" in out, argv[-1] in out if code == 0 else argv[-1] in err

    rendered = {sha: run("break", str(spec), "src/parse.py", sha) for sha in ("3f9a1c0", "3f9a1c0" * 5 + "abcde")}
    refused = {sha: run("break", str(spec), "src/parse.py", sha)[0]
               for sha in ("3f9a1c", "3F9A1C0", "3f9a1c0g", "HEAD", "3f9a1c0 ", "a" * 41)}
    no_sha = run_cli(build_verify_prompt, ["--fast-cmd", "make unit", "break", str(spec), "src/parse.py"])[0]
    no_fast = run_cli(build_verify_prompt, ["--step", step, "break", str(spec), "src/parse.py", "3f9a1c0"])[0]

    assert rendered == {sha: (0, True, True) for sha in rendered}
    assert (refused, no_sha, no_fast) == ({sha: 2 for sha in refused}, 2, 2)


def test_main_renders_the_rebase_prompt_naming_the_pre_existing_rerun_of_each_red_file_on_the_pre_rebase_sha_5127(
        spec, capsysbinary, build_verify_prompt):
    code = build_verify_prompt.main(["rebase", str(spec), "89abcde", "fedcba9"])
    out, _ = capsysbinary.readouterr()
    rerun = os.fsencode(str(SCRIPTS / "suite-red-resume.sh")) + b" pre-existing fedcba9 "
    assert (code, rerun in out, b"{{" in out) == (0, True, False)
