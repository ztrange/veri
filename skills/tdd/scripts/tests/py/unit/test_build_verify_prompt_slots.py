"""In-process cases for veri/build_verify_prompt.py: the includes it resolves and the slots it fills."""
import importlib
import importlib.util
import shutil

import pytest
from build_verify_prompt_support import (
    CLOSING,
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


def scratch(tmp_path, name, drop=(), templates=None):
    scripts = tmp_path / name
    (scripts / "veri").mkdir(parents=True)
    module_path = scripts / "veri" / "build_verify_prompt.py"
    module_path.write_bytes((SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    shutil.copytree(SCRIPTS / "prompts", scripts / "prompts")
    for gone in drop:
        (scripts / "prompts" / gone).unlink()
    for template, text in (templates or {}).items():
        (scripts / "prompts" / template).write_bytes(text)
    loader = importlib.util.spec_from_file_location(f"{name}_build_verify_prompt", module_path)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module, scripts / "prompts"


def rendered(tmp_path, capsysbinary, name, templates, argv):
    module, _ = scratch(tmp_path, name, templates=templates)
    code = module.main(argv)
    out, _ = capsysbinary.readouterr()
    assert code == 0
    return out.decode("utf-8", "surrogateescape")


EMPTY_TOUCHING_SECTION = (b"\n\n### Test cases touching the files the plan names\n\n"
                          b"No test case touches a file the plan names.")


def without_touching_cases(body):
    """The render with exactly the plan phase's empty touching-cases section (#3919) cut out, as it renders where no
    test file touches a file the plan names; anything else added to the render still shows."""
    return body.replace(EMPTY_TOUCHING_SECTION, b"", 1)


def test_main_resolves_includes_recursively_before_substitution_in_the_template_shared_and_the_replaces_case_and_suite_repair_paragraphs_leaves_them_literal_elsewhere_and_refuses_a_missing_or_self_including_partial(
        tmp_path, capsysbinary):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    module_path = scripts / "veri" / "build_verify_prompt.py"
    module_path.write_bytes((SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    loader = importlib.util.spec_from_file_location("include_build_verify_prompt", module_path)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    prompts = scripts / "prompts"
    prompts.mkdir()
    for name, text in {
        "verify-red.md": b"{{SHARED}}\n{{STEP}}spec: {{ISSUE_SPEC}}\nbug: {{BUG_REPRODUCTION}}\n{{INCLUDE:_a.md}}\n",
        "_a.md": b"a[{{INCLUDE:_b.md}}{{INCLUDE:_b.md}}] {{TEST_PATH}}\n",
        "_b.md": b"b={{TARGET_TEST}}\n",
        "_shared.md": b"shared {{INCLUDE:_b.md}}\n",
        "_verify-output-contract.md": CLOSING,
        "_verify-red-bug.md": b"repro {{INCLUDE:_b.md}}\n",
        "verify-green.md": b"g{{REPLACES_CASE}}{{SUITE_REPAIR}}\n",
        "_verify-green-replaces-case.md": b"rc {{INCLUDE:_b.md}}\n",
        "_verify-green-suite-repair.md": b"sr {{INCLUDE:_b.md}}\n",
        "verify-plan.md": b"{{ISSUE_SPEC}}|{{REFACTOR_PLAN}}|{{LEDGER}}\n",
        "_verify-plan-refactor.md": b"plan {{INCLUDE:_b.md}}\n",
        "verify-pin.md": b"{{INCLUDE:_nope.md}}\n",
        "verify-rebase.md": b"{{INCLUDE:_loop1.md}}\n",
        "_loop1.md": b"{{INCLUDE:_loop2.md}}\n",
        "_loop2.md": b"{{INCLUDE:_loop1.md}}\n",
        "verify-transform.md": b"x{{INCLUDE:}}y\n",
    }.items():
        (prompts / name).write_bytes(text)
    bug_spec = tmp_path / "bug.md"
    bug_spec.write_bytes(b"## Bug\nspec {{INCLUDE:_b.md}}\n")
    refactor_spec = tmp_path / "refactor.md"
    refactor_spec.write_bytes(b"## Refactor\nspec {{INCLUDE:_b.md}}\n")
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"spec\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(b"ledger {{INCLUDE:_b.md}}\n")
    (tmp_path / "t").write_bytes(b"the pin id's tracked test file\n")
    p = str(prompts).encode()
    closed = []

    def run(argv):
        code = module.main(argv)
        out, err = capsysbinary.readouterr()
        body, ok = split_closing(out)
        if code == 0:
            closed.append(ok)
        return (code, without_touching_cases(body), err)

    assert [
        run(["--step", "step {{INCLUDE:_b.md}}", "red", str(bug_spec), "tp", "tid"]),
        run(["--step", "⟦replaces-case⟧ ⟦suite-repair⟧", "--fast-cmd", "m", "green", str(spec), "tp", "tid"]),
        run(["--fast-cmd", "m", "green", str(spec), "tp", "tid"]),
        run(["plan", str(refactor_spec), str(ledger)]),
        run(["--branch-base", "3f9a1c0", "pin", str(spec), "t"]),
        run(["rebase", str(spec), "0123abc", "0123abd"]),
        run(["--fast-cmd", "m", "transform", str(spec), "rec", "0123abc"]),
    ] == [
        (0, b"shared b=tid\n### The step under judgement\n\nstep {{INCLUDE:_b.md}}\n\n"
            b"Your verdict is about this criterion only: the spec below is the whole issue, and its other\n"
            b"criteria belong to other steps of the plan.\n\n"
            b"spec: ## Bug\nspec {{INCLUDE:_b.md}}\nbug: repro {{INCLUDE:_b.md}}\na[b=tidb=tid] tp\n", b""),
        (0, b"g\n\nrc b=tid\n\nsr b=tid\n", b""),
        (0, b"g\n", b""),
        (0, b"## Refactor\nspec {{INCLUDE:_b.md}}|plan {{INCLUDE:_b.md}}|ledger {{INCLUDE:_b.md}}\n", b""),
        (2, b"", b"missing partial: " + p + b"/_nope.md\n"),
        (2, b"", b"partial includes itself: " + p + b"/_loop1.md\n"),
        (0, b"xy\n", b"cat: " + p + b"/: Is a directory\n"),
    ]
    assert closed == [True] * 5
    no_base = run(["pin", str(spec), "t"])
    assert (no_base[0], no_base[1], b"--branch-base" in no_base[2]) == (2, b"", True)

    (prompts / "_verify-green-replaces-case.md").write_bytes(b"rc {{INCLUDE:_gone.md}}\n")
    (prompts / "_verify-green-suite-repair.md").write_bytes(b"sr {{INCLUDE:_verify-green-suite-repair.md}}\n")
    replaces_case = run(["--step", "⟦replaces-case⟧", "--fast-cmd", "m", "green", str(spec), "tp", "tid"])
    suite_repair = run(["--step", "⟦suite-repair⟧", "--fast-cmd", "m", "green", str(spec), "tp", "tid"])
    (prompts / "_shared.md").write_bytes(b"shared {{INCLUDE:_gone.md}}\n")
    assert [replaces_case, suite_repair, run(["red", str(spec), "tp", "tid"])] == [
        (2, b"", b"missing partial: " + p + b"/_gone.md\n"),
        (2, b"", b"partial includes itself: " + p + b"/_verify-green-suite-repair.md\n"),
        (2, b"", b"missing partial: " + p + b"/_gone.md\n"),
    ]


def test_main_substitutes_sequentially_globally_and_literally_in_order_filling_each_slot_from_its_phases_argument_and_a_diff_render_runs_fast_cmd_then_the_affected_suites(
        tmp_path, capsysbinary, build_verify_prompt):
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)  # veri's own tree: today's run line (#4105)
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    module_path = scripts / "veri" / "build_verify_prompt.py"
    module_path.write_bytes((SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    loader = importlib.util.spec_from_file_location("substitution_build_verify_prompt", module_path)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    prompts = scripts / "prompts"
    prompts.mkdir()
    template = (b"{{SHARED}}|{{STEP}}|{{ISSUE_SPEC}}|{{BUG_REPRODUCTION}}|{{REFACTOR_PLAN}}|{{REPLACES_CASE}}|"
                b"{{SUITE_REPAIR}}|{{LEDGER}}|{{TEST_PATH}}|{{TARGET_TEST}}|{{BASE_SHA}}|{{STEP_BASE_SHA}}|"
                b"{{FAST_CMD}}|{{ONTO_SHA}}|{{PRE_REBASE_SHA}}|{{TIMED_TEST_RUN}}\n")
    for phase in ("red", "green", "plan", "rebase", "diff"):
        (prompts / f"verify-{phase}.md").write_bytes(template)
    (prompts / "_shared.md").write_bytes(b"sh\n")
    (prompts / "_verify-output-contract.md").write_bytes(CLOSING)
    (prompts / "_verify-green-replaces-case.md").write_bytes(b"rc\n")
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"spec {{TEST_PATH}} {{STEP}} {{SHARED}} {{BASE_SHA}} & \\1\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(b"ledger & \\1 {{STEP}}\n\n")
    timed = str(scripts / "timed-test-run.sh").encode()

    closed = []

    def run(main, argv):
        code = main(argv)
        out, err = capsysbinary.readouterr()
        if main is not module.main:
            return (code, out, err)
        body, ok = split_closing(out)
        closed.append(ok)
        return (code, without_touching_cases(body), err)

    def block(step):
        return (b"### The step under judgement\n\n" + step + b"\n\n"
                b"Your verdict is about this criterion only: the spec below is the whole issue, and its other\n"
                b"criteria belong to other steps of the plan.\n\n")

    def rendered(*fields):
        return b"|".join(fields) + b"|" + timed + b"\n"

    assert [
        run(module.main, ["--step", "st & \\0", "--fast-cmd", "a & b \\1 /x", "--branch-base", "0123abc", "diff", str(spec), "4567def"]),
        run(module.main, ["rebase", str(spec), "89abcde", "fedcba9"]),
        run(module.main, ["plan", str(spec), str(ledger)]),
        run(module.main, ["red", str(spec), "tp"]),
        run(module.main, ["--step", "⟦replaces-case⟧", "--fast-cmd", "m", "green", str(spec), "tp", "tid"]),
    ] == [
        (0, rendered(b"sh", block(b"st & \\0"), b"spec 4567def {{STEP}} {{SHARED}} 0123abc & \\1", b"", b"", b"", b"",
                     b"", b"4567def", b"the target test", b"0123abc", b"4567def", b"a & b \\1 /x", b"", b""), b""),
        (0, rendered(b"sh", b"", b"spec 89abcde {{STEP}} {{SHARED}} fedcba9 & \\1", b"", b"", b"", b"",
                     b"", b"89abcde", b"fedcba9", b"fedcba9", b"", b"", b"89abcde", b"fedcba9"), b""),
        (0, rendered(b"sh", b"", b"spec " + str(ledger).encode() + b" {{STEP}} {{SHARED}}  & \\1", b"", b"", b"", b"",
                     b"ledger & \\1 {{STEP}}", str(ledger).encode(), b"the target test", b"", b"", b"", b"", b""), b""),
        (0, rendered(b"sh", b"", b"spec tp {{STEP}} {{SHARED}}  & \\1", b"", b"", b"", b"",
                     b"", b"tp", b"the target test", b"", b"", b"", b"", b""), b""),
        (0, rendered(b"sh", block("⟦replaces-case⟧".encode()), b"spec tp {{STEP}} {{SHARED}} tid & \\1", b"", b"",
                     b"\n\nrc", b"", b"", b"tp", b"tid", b"tid", b"", b"m", b"", b""), b""),
    ]
    assert closed == [True] * 5

    code, out, err = run(build_verify_prompt.main, ["--step", "s", "--fast-cmd", "make unit && a/b", "--branch-base", "0123abc", "diff",
                                                    str(spec), "4567def"])
    real_timed = f"{SCRIPTS}/timed-test-run.sh".encode()
    assert (code, err, b"git diff 0123abc..HEAD" in out, b"git diff 4567def..HEAD" in out,
            b"       " + real_timed + b" fast '' sh -c 'make unit && a/b'\n"
            b"       " + real_timed + b" changed '<the test files you ran>' make test TESTS=\"<those paths>\"\n"
            in out) == (0, b"", True, True, True)


@pytest.mark.tree_audit("the templates under prompts/")
def test_main_refuses_diff_without_fast_cmd_reads_the_refactor_plan_replaces_case_and_suite_repair_paragraphs_for_their_phase_alone_renders_the_comment_rules_byte_identical_unmarked_green_and_resolves_or_refuses_includes(
        tmp_path, capsysbinary, build_verify_prompt):
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)  # veri's own tree: today's run line (#4105)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'slugify("Hello & World/Foo") must return "hello-world-foo" \xe2\x80\x94 see {ref}\\n done.\n')
    refactor_spec = tmp_path / "refactor-spec.md"
    refactor_spec.write_bytes(spec.read_bytes() + b"\n## Refactor\n\nRun kind: refactor. This issue changes structure, not behaviour.\n")
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes("# Plan for #426\n\n- [ ] A verdict launcher script runs verify.sh with the step title"
                       " as an argument ⟦criterion 1⟧\n".encode())
    s, rs, testpath = str(spec), str(refactor_spec), "tests/test_slugify.py"
    replaces_step = '⟦replaces-case⟧ tests/zorblat.test.sh: "zorblat frobs a nitz" moves to tests/py/test_zorblat.py ⟦criterion 1⟧'
    repair_step = ("fix the full-suite failure: skills/tdd/scripts/tests/zorblat.test.sh — FAIL - zorblat frobs a nitz; "
                   "skills/tdd/scripts/tests/quux.test.sh — FAIL - quux & {nitz} round-trips ⟦suite-repair⟧")
    unmarked_step = 'tests/zorblat.test.sh: "zorblat frobs a nitz" replaces-case moves to tests/py ⟦added⟧ ⟦criterion 4⟧'
    green_args = ["--fast-cmd", "make unit", "green", s, testpath, "test_slugify_lowercases"]

    def run(main, argv):
        code = main(argv)
        return (code, *capsysbinary.readouterr())

    def fragment_line(name):
        lines = (SCRIPTS / "prompts" / name).read_bytes().splitlines()
        return next(line for line in lines[1:] if line and b"{{" not in line)

    def cksum(data):
        crc = 0
        tail, n = b"", len(data)
        while n:
            tail, n = tail + bytes([n & 0xFF]), n >> 8
        for byte in data + tail:
            crc ^= byte << 24
            for _ in range(8):
                crc = ((crc << 1) ^ 0x04C11DB7 if crc & 0x80000000 else crc << 1) & 0xFFFFFFFF
        return f"{~crc & 0xFFFFFFFF} {len(data)}"

    def green_sum(step_args):
        code, out, _ = run(build_verify_prompt.main, [*step_args, *green_args])
        contract = open(f"{SCRIPTS}/prompts/_verify-output-contract.md", "rb").read().rstrip(b"\n")
        out = out.rstrip(b"\n")
        out = out.removesuffix(contract).rstrip(b"\n") if contract else out
        body = out.replace(str(SCRIPTS).encode(), b"@SCRIPTS@") + b"\n"
        return code, cksum(body)

    def unreadable_paragraph(name, paragraph, marked, unmarked):
        module, _ = scratch(tmp_path, name, drop=[paragraph])
        refused = run(module.main, marked)
        return (refused[0], refused[1], paragraph.encode() in refused[2],
                [run(module.main, argv)[0] for argv in unmarked])

    diff_no_fast = run(build_verify_prompt.main, ["--step", "s", "--branch-base", "0123abcdef", "diff", s, "4567abcdef"])
    plan = run(build_verify_prompt.main, ["plan", s, str(ledger)])[1]
    rf_plan = run(build_verify_prompt.main, ["plan", rs, str(ledger)])
    green = run(build_verify_prompt.main, green_args)[1]
    replaces_green = run(build_verify_prompt.main, ["--step", replaces_step, "--fast-cmd", "make unit", "green", s,
                                                    "tests/py/test_zorblat.py", "test_zorblat_frobs_a_nitz"])
    repair_green = run(build_verify_prompt.main, ["--step", repair_step, "--fast-cmd", "make unit", "green", s,
                                                  "skills/tdd/scripts/tests/zorblat.test.sh", "zorblat frobs a nitz"])
    included, _ = scratch(tmp_path, "included", templates={
        "verify-red.md": b"before {{INCLUDE:_probe-outer.md}} after\n",
        "_probe-outer.md": b"outer {{INCLUDE:_probe-inner.md}} end\n",
        "_probe-inner.md": b"inner judges {{TEST_PATH}}\n"})
    dangling, dangling_prompts = scratch(tmp_path, "dangling", templates={
        "verify-red.md": b"before {{INCLUDE:_probe-absent.md}} after\n"})
    cycle, _ = scratch(tmp_path, "cycle", templates={
        "verify-red.md": b"before {{INCLUDE:_probe-cycle-a.md}} after\n",
        "_probe-cycle-a.md": b"a {{INCLUDE:_probe-cycle-b.md}}\n",
        "_probe-cycle-b.md": b"b {{INCLUDE:_probe-cycle-a.md}}\n"})
    red_args = ["red", s, testpath, "test_slugify_lowercases"]
    include_run = run(included.main, red_args)
    real_contract = (SCRIPTS / "prompts" / "_verify-output-contract.md").read_bytes()
    include_body, include_ok = split_closing(include_run[1], real_contract)
    include_closed = (include_run[0], include_body, include_run[2], include_ok)
    dangling_run = run(dangling.main, red_args)
    cycle_run = run(cycle.main, red_args)

    assert {
        "diff without fast-cmd": (diff_no_fast[0], diff_no_fast[1], diff_no_fast[2] != b""),
        "refactor plan": (rf_plan[0], fragment_line("_verify-plan-refactor.md") in rf_plan[1],
                          fragment_line("_verify-plan-refactor.md") in plan),
        "refactor plan unreadable": unreadable_paragraph(
            "no-refactor-plan", "_verify-plan-refactor.md", ["plan", rs, str(ledger)],
            [["red", rs, testpath, "test_slugify_lowercases"]]),
        "replaces-case": (replaces_green[0], fragment_line("_verify-green-replaces-case.md") in replaces_green[1],
                          fragment_line("_verify-green-replaces-case.md") in green),
        "suite-repair": (repair_green[0], fragment_line("_verify-green-suite-repair.md") in repair_green[1],
                         fragment_line("_verify-green-suite-repair.md") in green),
        "replaces-case unreadable": unreadable_paragraph(
            "no-replaces-case", "_verify-green-replaces-case.md",
            ["--step", replaces_step, "--fast-cmd", "make unit", "green", s, "tests/py/test_zorblat.py",
             "test_zorblat_frobs_a_nitz"],
            [green_args]),
        "suite-repair unreadable": unreadable_paragraph(
            "no-suite-repair", "_verify-green-suite-repair.md",
            ["--step", repair_step, "--fast-cmd", "make unit", "green", s, "skills/tdd/scripts/tests/zorblat.test.sh",
             "zorblat frobs a nitz"],
            [green_args, ["--step", repair_step, "red", s, "skills/tdd/scripts/tests/zorblat.test.sh",
                          "zorblat frobs a nitz"]]),
        "#671 byte-identity": [green_sum(["--step", unmarked_step]), green_sum([])],
        "#703 include": include_closed,
        "#703 missing partial": (dangling_run[0], dangling_run[1],
                                 str(dangling_prompts / "_probe-absent.md").encode() in dangling_run[2]),
        "#703 self-including partial": (cycle_run[0], cycle_run[1], b"_probe-cycle-a.md" in cycle_run[2]),
    } == {
        "diff without fast-cmd": (2, b"", True),
        "refactor plan": (0, True, False),
        "refactor plan unreadable": (2, b"", True, [0]),
        "replaces-case": (0, True, False),
        "suite-repair": (0, True, False),
        "replaces-case unreadable": (2, b"", True, [0]),
        "suite-repair unreadable": (2, b"", True, [0, 0]),
        "#671 byte-identity": [(0, "3824513610 10609"), (0, "442608753 10333")],
        "#703 include": (0, f"before outer inner judges {testpath} end after\n".encode(), b"", True),
        "#703 missing partial": (2, b"", True),
        "#703 self-including partial": (2, b"", True),
    }


def test_the_green_prompt_fills_discarded_exit_with_the_discarded_exit_script_beside_the_build_script_4758(
        tmp_path, capsysbinary):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    (scripts / "veri" / "build_verify_prompt.py").write_bytes(
        (SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    (scripts / "prompts").mkdir()
    (scripts / "prompts" / "verify-green.md").write_bytes(b"{{SHARED}}omissions: {{DISCARDED_EXIT}}\n")
    (scripts / "prompts" / "_shared.md").write_bytes(b"shared rules\n\n")
    (scripts / "prompts" / "_verify-output-contract.md").write_bytes(CLOSING)
    loader = importlib.util.spec_from_file_location("discarded_exit_build_verify_prompt",
                                                    scripts / "veri" / "build_verify_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")

    code = module.main(["--fast-cmd", "make unit", "green", str(spec), "tests/test_a.py", "test_a"])
    prompt = capsysbinary.readouterr()[0].decode("utf-8", "surrogateescape")

    assert code == 0
    assert f"omissions: {scripts}/discarded-exit.sh\n" in prompt
    assert "{{DISCARDED_EXIT}}" not in prompt


def test_main_fills_affected_suites_in_a_verify_template_with_the_absolute_path_of_the_skills_own_affected_suites_script_5259(
        tmp_path, capsysbinary):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    (scripts / "veri" / "build_verify_prompt.py").write_bytes(
        (SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    (scripts / "prompts").mkdir()
    (scripts / "prompts" / "verify-red.md").write_bytes(b"{{SHARED}}\nrun {{AFFECTED_SUITES}} HEAD\n")
    (scripts / "prompts" / "_shared.md").write_bytes(b"shared rules\n")
    (scripts / "prompts" / "_verify-output-contract.md").write_bytes(CLOSING)
    loader = importlib.util.spec_from_file_location(
        "affected_build_verify_prompt", scripts / "veri" / "build_verify_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")

    assert module.main(["red", str(spec), "tests/a.test.sh"]) == 0
    out, _ = capsysbinary.readouterr()

    assert split_closing(out)[0] == f"shared rules\nrun {scripts}/affected-suites.sh HEAD\n".encode()


def test_main_fills_break_check_in_a_verify_template_with_the_absolute_path_of_break_check_sh_beside_it_6558(
        tmp_path, capsysbinary, spec):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    (scripts / "veri" / "build_verify_prompt.py").write_bytes(
        (SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    (scripts / "prompts").mkdir()
    (scripts / "prompts" / "verify-red.md").write_bytes(b"run {{BREAK_CHECK}} breaks\n")
    (scripts / "prompts" / "_shared.md").write_bytes(b"shared rules\n")
    (scripts / "prompts" / "_verify-output-contract.md").write_bytes(CLOSING)
    loader = importlib.util.spec_from_file_location(
        "break_check_build_verify_prompt", scripts / "veri" / "build_verify_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)

    assert module.main(["red", str(spec), "tests/test_a.py"]) == 0
    out, _ = capsysbinary.readouterr()

    assert split_closing(out)[0] == f"run {scripts}/break-check.sh breaks\n".encode()


def test_main_fills_mutation_probe_in_a_verify_template_with_the_absolute_path_of_mutation_probe_sh_beside_it_6558(
        tmp_path, capsysbinary, spec):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    (scripts / "veri" / "build_verify_prompt.py").write_bytes(
        (SCRIPTS / "veri" / "build_verify_prompt.py").read_bytes())
    (scripts / "prompts").mkdir()
    (scripts / "prompts" / "verify-red.md").write_bytes(b"run {{MUTATION_PROBE}} probes\n")
    (scripts / "prompts" / "_shared.md").write_bytes(b"shared rules\n")
    (scripts / "prompts" / "_verify-output-contract.md").write_bytes(CLOSING)
    loader = importlib.util.spec_from_file_location(
        "mutation_probe_build_verify_prompt", scripts / "veri" / "build_verify_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)

    assert module.main(["red", str(spec), "tests/test_a.py"]) == 0
    out, _ = capsysbinary.readouterr()

    assert split_closing(out)[0] == f"run {scripts}/mutation-probe.sh probes\n".encode()
