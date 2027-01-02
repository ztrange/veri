"""In-process cases for veri/build_verify_prompt.py: the red prompt, its replaces-case form and its fast check."""
import importlib
import importlib.util
import re

import pytest
from build_verify_prompt_support import (
    CLOSING,
    SPEC_TEXT,
    TESTPATH,
    make_spec,
    split_closing,
    tracked_tree,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


@pytest.fixture
def spec(tmp_path):
    return make_spec(tmp_path)


def test_main_renders_a_red_prompt_for_a_replaces_case_step_saying_one_replacement_case_per_named_case_judged_each_and_not_one_new_failing_test_while_one_without_the_mark_still_says_it_1537(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    marked = ('⟦replaces-case⟧ tests/zorblat.test.sh: "zorblat frobs a nitz", "zorblat quuxes a frob" '
              'move to tests/py/test_zorblat.py ⟦criterion 1⟧')
    plain = "zorblat frobs a nitz ⟦criterion 1⟧"

    def rendered(step):
        code = build_verify_prompt.main(["--step", step, "red", str(spec), "tests/py/test_zorblat.py", "test_zorblat"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    one_failing = "**one new failing test**"
    per_case = r"one replacement (test )?case per named case"
    code, prompt = rendered(marked)
    marked_result = (code, one_failing in prompt, re.search(per_case, prompt, re.I) is not None,
                     re.search(r"judge each", prompt, re.I) is not None)
    code, prompt = rendered(plain)
    plain_result = (code, one_failing in prompt, re.search(per_case, prompt, re.I) is not None)

    assert (marked_result, plain_result) == ((0, False, True, True), (0, True, False))


def test_main_renders_the_per_case_red_prompt_for_a_step_whose_text_ends_with_the_replaces_case_mark_not_at_its_start_1882(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    step = "tests/zorblat.test.sh: 'zorblat frobs a nitz' moves to tests/py/test_zorblat.py ⟦replaces-case⟧"

    code = build_verify_prompt.main(["--step", step, "red", str(spec), "tests/py/test_zorblat.py", "test_zorblat"])
    out, _ = capsysbinary.readouterr()
    prompt = re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    assert (code, "judge each of them" in prompt) == (0, True)


def test_verify_red_requires_a_bugs_observed_failure_to_match_what_happened_and_nothing_of_the_kind_without_a_bug_section(
        tmp_path, spec, run_cli, build_verify_prompt):
    bug_spec = tmp_path / "bug-spec.md"
    bug_spec.write_bytes(SPEC_TEXT.encode() + (
        '\n## Bug\n\n### What happened\n\nslugify returned "HELLO_WORLD" on the ampersanded seed.\n\n'
        '### Expected\n\nslugify returns "hello-world-foo".\n\n### Steps to reproduce\n\n'
        'Call slugify("Hello & World/Foo").\n\n### Environment\n\nveri on bash 5.2, macOS 15.\n').encode())
    bug_line = " ".join(next(line for line in (SCRIPTS / "prompts" / "_verify-red-bug.md").read_text().splitlines()
                             if line.strip() and "{{" not in line).split())
    problems = []

    code, bug_red, _ = run_cli(build_verify_prompt, ["red", str(bug_spec), TESTPATH, "test_slugify_lowercases"])
    _, red, _ = run_cli(build_verify_prompt, ["red", spec, TESTPATH, "test_slugify_lowercases"])
    if code != 0:
        problems.append(f"with a bug spec and red's own four positionals exited {code}, want 0")
    if 'slugify returned "HELLO_WORLD" on the ampersanded seed.' not in bug_red:
        problems.append("does not carry the bug report from the spec")
    if bug_line not in " ".join(bug_red.split()):
        problems.append("the bug render does not carry the bug fragment")
    if bug_line in " ".join(red.split()):
        problems.append("a spec with no Bug section still carries the bug fragment")

    assert problems == []


def test_main_renders_the_ordinary_red_prompt_for_a_step_mentioning_the_replaces_case_mark_only_in_its_prose_or_backticks_1538(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    prose = "the guard reads ⟦replaces-case⟧ only among trailing marks: replaces 'zorblat frobs a nitz' in tests/zorblat.test.sh ⟦criterion 1⟧"
    ticks = "a step that only quotes `⟦replaces-case⟧` as text ⟦criterion 1⟧"

    def rendered(step):
        code = build_verify_prompt.main(["--step", step, "red", str(spec), "tests/py/test_zorblat.py", "test_zorblat"])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    results = []
    for step in (prose, ticks):
        code, prompt = rendered(step)
        results.append((code, "**one new failing test**" in prompt,
                        re.search(r"one replacement (test )?case per named case", prompt, re.I) is not None))

    assert results == [(0, True, False)] * 2


def test_main_renders_a_red_prompt_with_fast_cmd_that_runs_it_once_and_rejects_a_red_failing_it_for_any_reason_but_the_targets_expected_failure_naming_the_file_and_the_error_2569(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n\nthe criteria\n")
    argv = ["red", str(spec), "tests/a.test.sh", "case one"]

    def run(args):
        code = build_verify_prompt.main(args)
        return (code, *capsysbinary.readouterr())

    code, out, err = run(["--fast-cmd", "npm run lint && npm test", *argv])
    prompt = " ".join(out.decode("utf-8", "surrogateescape").split())
    assert (code, err) == (0, b"")
    fast = " ".join((SCRIPTS / "prompts" / "_verify-red-fast.md").read_text()
                    .replace("{{FAST_CMD}}", "sh -c 'npm run lint && npm test'").split())
    assert fast in prompt


def test_main_renders_a_red_prompt_without_fast_cmd_byte_identical_to_the_template_without_the_fast_check_and_unchanged_by_veri_test_cmd_2569(
        tmp_path, capsysbinary, monkeypatch):
    assert b"{{RED_FAST_CHECK}}" in (SCRIPTS / "prompts" / "verify-red.md").read_bytes()
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    module_path = scripts / "veri" / "build_verify_prompt.py"
    module_path.write_bytes((SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    (scripts / "prompts").mkdir()
    for name, text in {
            "verify-red.md": b"{{SHARED}}\nspec: {{ISSUE_SPEC}}\nlast check.{{RED_FAST_CHECK}}\n\nPASS only if\n",
            "_shared.md": b"shared rules\n",
            "_verify-red-fast.md": b"FAST CHECK through {{FAST_CMD}}\n",
            "_verify-output-contract.md": CLOSING}.items():
        (scripts / "prompts" / name).write_bytes(text)
    loader = importlib.util.spec_from_file_location("nofast_build_verify_prompt", module_path)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"the criteria\n")
    argv = ["red", str(spec), "tests/a.test.sh", "case one"]

    def run():
        code = module.main(argv)
        out, err = capsysbinary.readouterr()
        return code, split_closing(out), err

    plain = run()
    monkeypatch.setenv("VERI_TEST_CMD", "pytest -k leaked_channel")
    with_env = run()

    expected = (0, (b"shared rules\nspec: the criteria\nlast check.\n\nPASS only if\n", True), b"")
    assert (plain, with_env) == (expected, expected)


def test_main_renders_a_red_prompt_with_fast_cmd_with_the_fast_check_fragments_trailing_newlines_stripped_6558(
        tmp_path, capsysbinary):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    module_path = scripts / "veri" / "build_verify_prompt.py"
    module_path.write_bytes((SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    (scripts / "prompts").mkdir()
    for name, text in {
            "verify-red.md": b"{{SHARED}}\nspec: {{ISSUE_SPEC}}\nlast check.{{RED_FAST_CHECK}}\n\nPASS only if\n",
            "_shared.md": b"shared rules\n",
            "_verify-red-fast.md": b"FAST CHECK\n\n\n",
            "_verify-output-contract.md": CLOSING}.items():
        (scripts / "prompts" / name).write_bytes(text)
    loader = importlib.util.spec_from_file_location("fast_build_verify_prompt", module_path)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"the criteria\n")

    code = module.main(["--fast-cmd", "make unit", "red", str(spec), "tests/a.test.sh", "case one"])
    out, err = capsysbinary.readouterr()

    expected = b"shared rules\nspec: the criteria\nlast check.\n\nFAST CHECK\n\nPASS only if\n"
    assert (code, split_closing(out), err) == (0, (expected, True), b"")
