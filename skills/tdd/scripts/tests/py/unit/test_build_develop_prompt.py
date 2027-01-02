"""In-process cases for veri/build_develop_prompt.py, the module build-develop-prompt.sh is a shim over: the bash contract it renders."""
import importlib
import importlib.util
import io
import os
import re
import sys

import pytest
from build_develop_prompt_support import runs_issue_number  # noqa: F401

from conftest import SCRIPTS


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_refuses_a_revise_prompt_whose_template_is_empty_with_exit_2_naming_the_phase_2137(
        tmp_path, capsysbinary):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (scripts / "veri" / source.name).write_bytes(source.read_bytes())
    (scripts / "prompts").mkdir()
    for source in (SCRIPTS / "prompts").iterdir():
        if source.is_file():
            (scripts / "prompts" / source.name).write_bytes(source.read_bytes())
    (scripts / "prompts" / "develop-revise.md").write_bytes(b"")
    loader = importlib.util.spec_from_file_location("build_develop_prompt_empty_revise",
                                                    scripts / "veri" / "build_develop_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)

    code = module.main(["revise", "transform", str(spec), "s", "make test", str(reason)])

    out, err = capsysbinary.readouterr()
    assert (code, out, b"transform" in err) == (2, b"", True)


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_refuses_the_first_unreadable_file_in_the_bash_order_with_no_usage_line_and_reads_only_the_files_the_phase_spec_and_step_select(
        tmp_path, capsysbinary):
    templates = ("develop-red.md", "develop-green.md", "develop-revise.md", "develop-revise-diff.md")
    partials = ("_develop-shared.md", "_develop-red-bug.md", "_develop-green-replaces-case.md",
                "_develop-green-suite-repair.md")

    def scripts_with(name, present):
        scripts = tmp_path / name / "scripts"
        (scripts / "veri").mkdir(parents=True)
        for source in (SCRIPTS / "veri").glob("*.py"):
            (scripts / "veri" / source.name).write_bytes(source.read_bytes())
        (scripts / "prompts").mkdir()
        for prompt in present:
            (scripts / "prompts" / prompt).write_bytes(prompt.encode() + b"\n")
        loader = importlib.util.spec_from_file_location(f"build_develop_prompt_{name}",
                                                        scripts / "veri" / "build_develop_prompt.py")
        module = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(module)
        return module, scripts / "prompts"

    def answer(module, argv):
        code = module.main(argv)
        return (code, *capsysbinary.readouterr())

    def cannot_read(path):
        return (2, b"", f"build-develop-prompt: cannot read '{path}'\n".encode())

    spec = tmp_path / "bug-spec.md"
    reason = tmp_path / "reason.md"
    step = "pin it ⟦replaces-case⟧ ⟦suite-repair⟧"
    argv = ["revise", "green", str(spec), step, "make test", str(reason)]
    order = ("develop-revise.md", "_develop-shared.md", str(spec), str(reason), "_develop-red-bug.md",
             "_develop-green-replaces-case.md", "_develop-green-suite-repair.md")
    results, expected = {}, {}
    for count, missing in enumerate(order):
        present = [name for name in order[:count] if not name.startswith(str(tmp_path))]
        module, prompts = scripts_with(f"order-{count}", present)
        if count == 3:
            spec.write_bytes(b"# spec\n\n## Bug \t\nit breaks\n")
        if count == 4:
            reason.write_bytes(b"rejected\n")
        results[("order", missing)] = answer(module, list(argv))
        expected[("order", missing)] = cannot_read(missing if missing.startswith(str(tmp_path))
                                                   else prompts / missing)

    module, prompts = scripts_with("no-bug-partial", (*templates, "_develop-shared.md",
                                                      "_develop-green-replaces-case.md",
                                                      "_develop-green-suite-repair.md"))
    green = ["green", str(spec), "pin it", "make test", "t.sh", "case", "make unit"]
    results[("bug", "green")] = answer(module, green)
    expected[("bug", "green")] = cannot_read(prompts / "_develop-red-bug.md")
    for heading in (b"## Bugs\n", b" ## Bug\n", b"## Bug report\n"):
        other = tmp_path / "other-spec.md"
        other.write_bytes(b"# spec\n\n" + heading + b"text\n")
        code, out, err = answer(module, ["green", str(other)] + green[2:])
        results[("not-bug", heading)] = (code, err)
        expected[("not-bug", heading)] = (0, b"")

    plain = tmp_path / "plain-spec.md"
    plain.write_bytes(b"# spec\n")
    module, prompts = scripts_with("no-green-partials", (*templates, *partials[:2]))
    for marker, partial in (("⟦replaces-case⟧", "_develop-green-replaces-case.md"),
                            ("⟦suite-repair⟧", "_develop-green-suite-repair.md")):
        for call in (["green", str(plain), f"x {marker}", "make test", "t.sh", "case", "make unit"],
                     ["revise", "green", str(plain), f"x {marker}", "make test", str(reason)]):
            results[("needs", marker, call[1])] = answer(module, call)
            expected[("needs", marker, call[1])] = cannot_read(prompts / partial)
        for call in (["red", str(plain), f"x {marker}", "make test"],
                     ["revise", "red", str(plain), f"x {marker}", "make test", str(reason)]):
            code, out, err = answer(module, call)
            results[("ignores", marker, call[1])] = (code, err)
            expected[("ignores", marker, call[1])] = (0, b"")

    for revised in ("red", "green", "refactor", "diff"):
        wanted = "develop-revise-diff.md" if revised == "diff" else "develop-revise.md"
        module, prompts = scripts_with(f"template-{revised}",
                                       [name for name in templates if name != wanted] + list(partials))
        call = ["revise", revised, str(plain), "s", "make test", str(reason), "make unit"]
        results[("template", revised)] = answer(module, call)
        expected[("template", revised)] = cannot_read(prompts / wanted)

    module, prompts = scripts_with("exhausted", ("develop-exhausted.md", "_develop-shared.md"))
    unread = tmp_path / "no-reason.md"
    results[("exhausted", "reason")] = answer(module, ["exhausted", str(plain), "s", "make test", str(unread)])
    expected[("exhausted", "reason")] = cannot_read(unread)

    assert results == expected
    module, prompts = scripts_with("directory-spec", (*templates, *partials))
    with pytest.raises(IsADirectoryError):
        module.main(["red", str(tmp_path), "s", "make test"])


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_renders_a_red_prompt_with_each_file_stripped_of_trailing_newlines_the_timed_test_run_path_as_reached_and_non_utf8_bytes_passed_through(
        tmp_path, capsysbinary):
    real = tmp_path / "real" / "scripts"
    (real / "veri").mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (real / "veri" / source.name).write_bytes(source.read_bytes())
    (real / "prompts").mkdir()
    (real / "prompts" / "develop-red.md").write_bytes(
        b"{{SHARED}}\n[{{STEP}}]\n[{{ISSUE_SPEC}}]\n[{{TEST_CMD}}]\n[{{TIMED_TEST_RUN}}]\n\n\n")
    (real / "prompts" / "_develop-shared.md").write_bytes(b"shared rules\n\n")
    link = tmp_path / "link"
    link.symlink_to(tmp_path / "real")
    loader = importlib.util.spec_from_file_location("build_develop_prompt_via_symlink",
                                                    link / "scripts" / "veri" / "build_develop_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec \xff\n\nbody\n\n\n")
    step = os.fsdecode(b"pin \xfe it")

    code = module.main(["red", str(spec), step, "make test"])

    assert (code, *capsysbinary.readouterr()) == (
        0,
        b"shared rules\n[pin \xfe it]\n[# spec \xff\n\nbody]\n[make test]\n["
        + os.fsencode(str(link / "scripts" / "timed-test-run.sh")) + b"]\n",
        b"")


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_drops_nul_bytes_from_the_template_the_shared_rules_and_the_spec_it_renders(tmp_path, capsysbinary):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (scripts / "veri" / source.name).write_bytes(source.read_bytes())
    (scripts / "prompts").mkdir()
    (scripts / "prompts" / "develop-red.md").write_bytes(b"te\x00mplate\n{{SHARED}}\n[{{ISSUE_SPEC}}]\n")
    (scripts / "prompts" / "_develop-shared.md").write_bytes(b"sha\x00red\n")
    loader = importlib.util.spec_from_file_location("build_develop_prompt_nul",
                                                    scripts / "veri" / "build_develop_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# sp\x00ec\x00\n")

    code = module.main(["red", str(spec), "s", "make test"])

    assert (code, *capsysbinary.readouterr()) == (0, b"template\nshared\n[# spec]\n", b"")


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_resolves_includes_in_the_template_the_shared_rules_and_the_green_paragraphs_before_substituting_and_leaves_them_literal_in_the_spec_step_reason_and_bug_paragraph(
        tmp_path, capsysbinary):
    def scripts_with(name, prompts):
        scripts = tmp_path / name / "scripts"
        (scripts / "veri").mkdir(parents=True)
        for source in (SCRIPTS / "veri").glob("*.py"):
            (scripts / "veri" / source.name).write_bytes(source.read_bytes())
        (scripts / "prompts").mkdir()
        for file, content in prompts.items():
            (scripts / "prompts" / file).write_bytes(content)
        loader = importlib.util.spec_from_file_location(f"build_develop_prompt_{name}",
                                                        scripts / "veri" / "build_develop_prompt.py")
        module = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(module)
        return module, os.fsencode(str(scripts / "prompts"))

    literal = b"{{INCLUDE:_s.md}}"
    prompts = {
        "develop-green.md": b"{{INCLUDE:_t.md}}\n{{SHARED}}\n[{{ISSUE_SPEC}}]\n[{{BUG_REPRODUCTION}}]\n"
                            b"[{{REPLACES_CASE}}]\n[{{SUITE_REPAIR}}]\n[{{STEP}}]\n",
        "develop-revise.md": b"[{{REJECTION_REASON}}]\n",
        "_t.md": b"tpl {{STEP}}\n",
        "_s.md": b"S\n",
        "_develop-shared.md": b"shared " + literal + b"\n",
        "_develop-red-bug.md": b"bug " + literal + b"\n",
        "_develop-green-replaces-case.md": b"rc " + literal + b"\n",
        "_develop-green-suite-repair.md": b"sr " + literal + b"\n",
    }
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"## Bug\nspec " + literal + b"\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"why " + literal + b"\n")
    step = "x {{INCLUDE:_s.md}} ⟦replaces-case⟧ ⟦suite-repair⟧"
    step_b = step.encode()
    results, expected = {}, {}

    def answer(key, module, argv):
        code = module.main(argv)
        results[key] = (code, *capsysbinary.readouterr())

    module, _ = scripts_with("render", prompts)
    answer("green", module, ["green", str(spec), step, "make test", "tp", "tt", "make unit"])
    expected["green"] = (0, b"tpl " + step_b + b"\nshared S\n[## Bug\nspec " + literal + b"]\n[bug " + literal
                         + b"]\n[\n\nrc S]\n[\n\nsr S]\n[" + step_b + b"]\n", b"")
    answer("plain green", module, ["green", str(spec), "plain", "make test", "tp", "tt", "make unit"])
    expected["plain green"] = (0, b"tpl plain\nshared S\n[## Bug\nspec " + literal + b"]\n[bug " + literal
                               + b"]\n[]\n[]\n[plain]\n", b"")
    answer("revise", module, ["revise", "red", str(spec), "s", "make test", str(reason)])
    expected["revise"] = (0, b"[why " + literal + b"]\n", b"")

    module, p = scripts_with("missing", {**prompts, "_develop-shared.md": b"shared {{INCLUDE:_gone.md}}\n"})
    answer("missing", module, ["green", str(spec), "plain", "make test", "tp", "tt", "make unit"])
    expected["missing"] = (2, b"", b"missing partial: " + p + b"/_gone.md\n")

    module, p = scripts_with("loop", {**prompts, "_develop-green-suite-repair.md": b"sr {{INCLUDE:_loop.md}}\n",
                                      "_loop.md": b"{{INCLUDE:_loop.md}}\n"})
    answer("loop", module, ["green", str(spec), step, "make test", "tp", "tt", "make unit"])
    expected["loop"] = (2, b"", b"partial includes itself: " + p + b"/_loop.md\n")

    assert results == expected


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_substitutes_every_placeholder_sequentially_globally_and_literally_in_the_bash_order_for_every_phase(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt):
    monkeypatch.delenv("VERI_REFACTOR_BUDGET", raising=False)
    names = ("SHARED", "ISSUE_SPEC", "BUG_REPRODUCTION", "REPLACES_CASE", "SUITE_REPAIR", "STEP", "TEST_CMD",
             "TEST_PATH", "TARGET_TEST", "FAST_CMD", "TIMED_TEST_RUN", "TOUCHED_FILES", "REFACTOR_BUDGET",
             "REVISE_PHASE", "REJECTION_REASON", "BRANCH", "REMOTE_SHA", "SPENT", "BUDGET", "ONTO_SHA",
             "PRE_REBASE_SHA", "CONFLICTING_FILES")
    template = b"".join(b"%s=[{{%s}}]\n" % (name.encode(), name.encode()) for name in names) + b"again {{STEP}}\n"
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (scripts / "veri" / source.name).write_bytes(source.read_bytes())
    (scripts / "prompts").mkdir()
    for phase in ("red", "green", "refactor", "cover", "transform", "diff", "structural", "predicate", "revise",
                  "revise-diff", "reconcile", "exhausted", "over-budget", "rebase"):
        (scripts / "prompts" / f"develop-{phase}.md").write_bytes(template)
    (scripts / "prompts" / "_develop-shared.md").write_bytes(b"shared & \\1\n")
    loader = importlib.util.spec_from_file_location("build_develop_prompt_cascade",
                                                    scripts / "veri" / "build_develop_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"spec {{STEP}} & \\1\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"why {{STEP}} {{BRANCH}} & \\1\n")
    s, r = str(spec), str(reason)
    step, cmd, fast = "step & \\1", "make test A=1&2 \\x", "make unit F=a&b/c \\y"

    common = {"SHARED": b"shared & \\1", "ISSUE_SPEC": b"spec step & \\1 & \\1", "STEP": step.encode(),
              "TEST_CMD": cmd.encode(), "TIMED_TEST_RUN": os.fsencode(str(scripts / "timed-test-run.sh"))}
    cases = {
        "red": (["red", s, step, cmd], {}),
        "cover": (["cover", s, step, cmd], {}),
        "transform": (["transform", s, step, cmd], {}),
        "diff": (["diff", s, step, cmd, fast], {"FAST_CMD": fast.encode()}),
        "green": (["green", s, step, cmd, "t/p&\\", "tt&\\", fast],
                  {"TEST_PATH": b"t/p&\\", "TARGET_TEST": b"tt&\\", "FAST_CMD": fast.encode()}),
        "refactor": (["refactor", s, step, cmd, "a.sh&\\"], {"TOUCHED_FILES": b"a.sh&\\", "REFACTOR_BUDGET": b"5"}),
        "structural": (["structural", s, step, cmd, "b.sh&\\"], {"TOUCHED_FILES": b"b.sh&\\"}),
        "predicate": (["predicate", s, step, cmd, "c.sh&\\"], {"TOUCHED_FILES": b"c.sh&\\"}),
        "revise green": (["revise", "green", s, step, cmd, r],
                         {"REVISE_PHASE": b"green", "REJECTION_REASON": b"why {{STEP}}  & \\1"}),
        "revise diff": (["revise", "diff", s, step, cmd, r, fast],
                        {"REVISE_PHASE": b"diff", "REJECTION_REASON": b"why {{STEP}}  & \\1",
                         "FAST_CMD": fast.encode()}),
        "exhausted": (["exhausted", s, step, cmd, r], {"REJECTION_REASON": b"why {{STEP}}  & \\1"}),
        "reconcile": (["reconcile", s, step, cmd, "tdd/1&\\", "abc&\\"],
                      {"BRANCH": b"tdd/1&\\", "REMOTE_SHA": b"abc&\\"}),
        "over-budget": (["over-budget", s, step, cmd, "1.5", "2"], {"SPENT": b"1.5", "BUDGET": b"2"}),
        "rebase": (["rebase", s, step, cmd, "onto&\\", "pre&\\", "x.sh&\\"],
                   {"ONTO_SHA": b"onto&\\", "PRE_REBASE_SHA": b"pre&\\", "CONFLICTING_FILES": b"x.sh&\\"}),
    }
    results, expected = {}, {}
    for key, (argv, values) in cases.items():
        code = module.main(argv)
        results[key] = (code, *capsysbinary.readouterr())
        values = {**common, **values}
        expected[key] = (0, b"".join(b"%s=[%s]\n" % (name.encode(), values.get(name, b"")) for name in names)
                         + b"again " + step.encode() + b"\n", b"")

    here = os.fsencode(str(SCRIPTS))
    for key, argv in (("real diff", ["diff", s, step, cmd, fast]),
                      ("real revise diff", ["revise", "diff", s, step, cmd, r, fast])):
        code = build_develop_prompt.main(argv)
        out, err = capsysbinary.readouterr()
        lines = out.split(b"\n")
        at = next((i for i, line in enumerate(lines) if b"timed-test-run.sh fast" in line), len(lines))
        results[key] = (code, lines[at:at + 2], err)
        expected[key] = (0, [b"       " + here + b"/timed-test-run.sh fast '' " + fast.encode(),
                             b"       " + here + b"/timed-test-run.sh changed '<the test files you ran>' make test TESTS=\"<those paths>\""], b"")

    assert results == expected


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_reads_veri_refactor_budget_for_the_refactor_phase_only_rendering_5_when_unset_or_empty_and_any_other_value_verbatim(
        tmp_path, capsysbinary, monkeypatch):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (scripts / "veri" / source.name).write_bytes(source.read_bytes())
    (scripts / "prompts").mkdir()
    for phase in ("red", "green", "refactor", "cover", "transform", "diff", "structural", "predicate", "revise",
                  "revise-diff", "reconcile", "exhausted", "over-budget", "rebase"):
        (scripts / "prompts" / f"develop-{phase}.md").write_bytes(b"budget=[{{REFACTOR_BUDGET}}]\n")
    (scripts / "prompts" / "_develop-shared.md").write_bytes(b"shared\n")
    loader = importlib.util.spec_from_file_location("build_develop_prompt_budget",
                                                    scripts / "veri" / "build_develop_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"why\n")
    s, r = str(spec), str(reason)

    def render(argv, budget):
        if budget is None:
            monkeypatch.delenv("VERI_REFACTOR_BUDGET", raising=False)
        else:
            monkeypatch.setenv("VERI_REFACTOR_BUDGET", budget)
        code = module.main(argv)
        return (code, *capsysbinary.readouterr())

    refactor = ["refactor", s, "step", "make test", "a.sh"]
    results = {budget: render(refactor, budget) for budget in (None, "", "3", "lots & \\1")}
    others = {
        "red": ["red", s, "step", "make test"],
        "green": ["green", s, "step", "make test", "t.sh", "case", "make unit"],
        "cover": ["cover", s, "step", "make test"],
        "transform": ["transform", s, "step", "make test"],
        "diff": ["diff", s, "step", "make test", "make unit"],
        "structural": ["structural", s, "step", "make test", "a.sh"],
        "predicate": ["predicate", s, "step", "make test", "a.sh"],
        "revise refactor": ["revise", "refactor", s, "step", "make test", r],
        "revise diff": ["revise", "diff", s, "step", "make test", r, "make unit"],
        "reconcile": ["reconcile", s, "step", "make test", "tdd/1", "abc"],
        "exhausted": ["exhausted", s, "step", "make test", r],
        "over-budget": ["over-budget", s, "step", "make test", "1", "2"],
        "rebase": ["rebase", s, "step", "make test", "onto", "pre", "x.sh"],
    }
    results.update({key: render(argv, "9") for key, argv in others.items()})

    assert results == {
        None: (0, b"budget=[5]\n", b""),
        "": (0, b"budget=[5]\n", b""),
        "3": (0, b"budget=[3]\n", b""),
        "lots & \\1": (0, b"budget=[lots & \\1]\n", b""),
        **{key: (0, b"budget=[]\n", b"") for key in others},
    }


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_answers_what_the_bash_contract_cases_before_the_out_of_scope_class_asserted(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt):
    monkeypatch.delenv("VERI_REFACTOR_BUDGET", raising=False)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux" \xe2\x80\x94 see {ref}\\n done.\n')
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    cmd = 'make test ZORBLAT=1 -- --only "frob & nitz/quux"'
    test_path, target = "tests/zorblat/test_frob & nitz.sh", "qwixtle seeds a newline-terminated block"
    touched = "scripts/zorblat.sh, tests/zorblat/test_frob & nitz.sh"
    reason_text = "REJECT: the case asserts on zorblat()'s log line, not its return value — & {tricky}\\chars."
    reason = tmp_path / "reason.md"
    reason.write_bytes(reason_text.encode() + b"\n")
    s, r = str(spec), str(reason)

    def answer(module, argv):
        code = module.main(argv)
        return (code, *capsysbinary.readouterr())

    prompts = {}
    for phase, argv in (("red", ["red", s, step, cmd]),
                        ("green", ["green", s, step, cmd, test_path, target, "make unit"]),
                        ("refactor", ["refactor", s, step, cmd, touched]),
                        ("revise", ["revise", "red", s, step, cmd, r])):
        code, out, err = answer(build_develop_prompt, argv)
        assert (phase, code) == (phase, 0)
        prompts[phase] = out
    red, green, refactor, revise = (prompts[p] for p in ("red", "green", "refactor", "revise"))

    def folded(prompt):
        return prompt.replace(b"\n", b" ")

    def says(prompt, pattern, flags=re.I):
        return re.search(pattern, folded(prompt), flags) is not None

    def any_line(prompt, pattern, flags=re.I):
        return any(re.search(pattern, line, flags) for line in prompt.split(b"\n"))

    checks = {
        "red carries spec, step, test command and AGAINST_UNMODIFIED": all(
            part in red for part in (b'zorblat("Frob & Nitz/Quux")', step.encode(), cmd.encode(),
                                     b"AGAINST_UNMODIFIED")),
        "green names the test path and target": test_path.encode() in green and target.encode() in green,
        "refactor carries touched files, the no-generality rule and RESULT:": (
            touched.encode() in refactor and b"RESULT:" in refactor),
        "revise carries the reason verbatim and IMPOSSIBLE": reason_text.encode() in revise and b"IMPOSSIBLE" in revise,
        "refactor requires a CANDIDATES: line, one per line, or none": any_line(refactor, rb"^CANDIDATES:", 0),
    }

    no_prompts = tmp_path / "no-prompts" / "veri"
    no_prompts.mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (no_prompts / source.name).write_bytes(source.read_bytes())
    loader = importlib.util.spec_from_file_location("build_develop_prompt_no_prompts",
                                                    no_prompts / "build_develop_prompt.py")
    without = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(without)
    absent = str(tmp_path / "absent.md")
    refusals = {
        "unknown phase": answer(build_develop_prompt, ["bogus", s, step, cmd]),
        "missing spec": answer(build_develop_prompt, ["red", absent, step, cmd]),
        "missing reason": answer(build_develop_prompt, ["revise", "red", s, step, cmd, absent]),
        "missing template": answer(without, ["red", s, step, cmd]),
        "unknown phase to revise": answer(build_develop_prompt, ["revise", "bogus", s, step, cmd, r]),
        "missing positionals": answer(build_develop_prompt, ["red", s]),
        "no arguments": answer(build_develop_prompt, []),
    }
    for label, (code, out, err) in refusals.items():
        checks[f"{label} exits 2 with a diagnostic and no prompt"] = code == 2 and out == b"" and err != b""
    checks["no arguments names build-develop-prompt.sh on a usage line"] = any(
        b"usage" in line.lower() and b"build-develop-prompt.sh" in line
        for line in refusals["no arguments"][2].split(b"\n"))

    assert checks == dict.fromkeys(checks, True)


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_answers_what_the_bash_contract_cases_from_the_out_of_scope_class_to_the_over_budget_reason_asserted(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt):
    monkeypatch.delenv("VERI_REFACTOR_BUDGET", raising=False)
    monkeypatch.chdir(tmp_path)
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")
    spec = tmp_path / "spec.md"
    spec_bytes = b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux" \xe2\x80\x94 see {ref}\\n done.\n'
    spec.write_bytes(spec_bytes)
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    cmd = 'make test ZORBLAT=1 -- --only "frob & nitz/quux"'
    test_path, target = "tests/zorblat/test_frob & nitz.sh", "qwixtle seeds a newline-terminated block"
    touched = "scripts/zorblat.sh, tests/zorblat/test_frob & nitz.sh"
    reason_text = "REJECT: the case asserts on zorblat()'s log line, not its return value — & {tricky}\\chars."
    reason = tmp_path / "reason.md"
    reason.write_bytes(reason_text.encode() + b"\n")
    s, r = str(spec), str(reason)
    absent = str(tmp_path / "absent.md")

    def answer(module, argv):
        code = module.main(argv)
        return (code, *capsysbinary.readouterr())

    def rendered(argv):
        code, out, _ = answer(build_develop_prompt, argv)
        return out if code == 0 else None

    def refused(argv):
        code, out, err = answer(build_develop_prompt, argv)
        return code == 2 and out == b"" and err != b""

    def folded(prompt):
        return prompt.replace(b"\n", b" ")

    def says(prompt, pattern, flags=re.I):
        return prompt is not None and re.search(pattern, folded(prompt), flags) is not None

    def any_line(prompt, pattern, flags=0):
        return prompt is not None and any(re.search(pattern, line, flags) for line in prompt.split(b"\n"))

    def both_ways(prompt, gap, a, b):
        return says(prompt, rb"%s[^.]{0,%d}%s|%s[^.]{0,%d}%s" % (a, gap, b, b, gap, a))

    def carries(prompt, *parts):
        return prompt is not None and all(
            (part.encode() if isinstance(part, str) else part) in prompt for part in parts)

    red = rendered(["red", s, step, cmd])
    green = rendered(["green", s, step, cmd, test_path, target, "make unit"])
    refactor = rendered(["refactor", s, step, cmd, touched])
    revise = rendered(["revise", "red", s, step, cmd, r])

    monkeypatch.setenv("VERI_REFACTOR_BUDGET", "37")
    budgeted = rendered(["refactor", s, step, cmd, touched])
    monkeypatch.delenv("VERI_REFACTOR_BUDGET")

    rc_branch, rc_sha = "tdd/232-zorblat-frob", "3f9a1c0b7e2d4a6f8c1b3e5d7f9a0c2e4b6d8f01"
    reconcile = rendered(["reconcile", s, step, cmd, rc_branch, rc_sha])

    fast_cmd = 'make unit ZORBLAT=fast -- --only "frob & nitz/quux"'
    fast_green = rendered(["green", s, step, cmd, test_path, target, fast_cmd])
    revise_green = rendered(["revise", "green", s, step, cmd, r])

    replaces_step = ('tests/zorblat.test.sh: "zorblat frobs a nitz" moves to '
                     'tests/py/test_zorblat.py ⟦replaces-case⟧ ⟦criterion 1⟧')
    prompts_dir = SCRIPTS / "prompts"
    replaces_text = (prompts_dir / "_develop-green-replaces-case.md").read_bytes().split(b"}}", 1)[1].strip()
    suite_repair_text = (prompts_dir / "_develop-green-suite-repair.md").read_bytes().strip()
    replaces_green = rendered(["green", s, replaces_step, cmd, "tests/py/test_zorblat.py",
                               "test_zorblat_frobs_a_nitz", "make unit"])

    repair_step = ("fix the full-suite failure: skills/tdd/scripts/tests/zorblat.test.sh — FAIL - zorblat frobs a nitz; "
                   "skills/tdd/scripts/tests/quux.test.sh — FAIL - quux & {nitz} round-trips ⟦suite-repair⟧")
    repair_named = ("skills/tdd/scripts/tests/zorblat.test.sh", "zorblat frobs a nitz",
                    "skills/tdd/scripts/tests/quux.test.sh", "quux & {nitz} round-trips")
    repair_green = rendered(["green", s, repair_step, "make test", repair_named[0], repair_named[1], "make unit"])
    repair_revise = rendered(["revise", "green", s, repair_step, "make test", r])
    single_step = ("fix the full-suite failure: skills/tdd/scripts/tests/zorblat.test.sh — FAIL - zorblat frobs a nitz "
                   "⟦suite-repair⟧")
    single_green = rendered(["green", s, single_step, "make test", repair_named[0], repair_named[1], "make unit"])
    verify_code, single_verify, _ = answer(build_verify_prompt, [
        "--step", single_step, "--fast-cmd", "make unit", "green", s, repair_named[0], repair_named[1]])

    unmodified = tmp_path / "unmodified"
    (unmodified / "veri").mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (unmodified / "veri" / source.name).write_bytes(source.read_bytes())
    (unmodified / "prompts").mkdir()
    for tpl in (SCRIPTS / "prompts").glob("*.md"):
        if tpl.name not in ("_develop-green-suite-repair.md", "_verify-green-suite-repair.md"):
            (unmodified / "prompts" / tpl.name).write_bytes(tpl.read_bytes().replace(b"{{SUITE_REPAIR}}", b""))

    def load(name):
        loader = importlib.util.spec_from_file_location(f"{name}_unmodified", unmodified / "veri" / f"{name}.py")
        module = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(module)
        return module

    scripts_dir = os.fsencode(os.path.dirname(os.path.dirname(os.path.abspath(build_develop_prompt.__file__))))

    def as_built_here(result):
        code, out, err = result
        return (code, out.replace(os.fsencode(str(unmodified)), scripts_dir),
                err.replace(os.fsencode(str(unmodified)), scripts_dir))

    plain = ["green", s, step, cmd, test_path, target, "make unit"]
    verify_plain = ["--step", step, "--fast-cmd", "make unit", "green", s, test_path, target]

    exhausted = rendered(["exhausted", s, step, cmd, r])

    over_budget = rendered(["over-budget", s, step, cmd, "3.47", "2.50"])
    over_budget_extra = rendered(["over-budget", s, step, cmd, "3.47", "2.50", r])

    checks = {
        "refactor carries VERI_REFACTOR_BUDGET as the budget": both_ways(budgeted, 80, rb"budget", rb"37"),
        "red predicts before the run and carries the prediction footer": (
            carries(red, b"PREDICTED_FAILURE:", b"PREDICTION_NOTE:")
            and says(red, rb"PREDICTION:[^.]{0,20}MATCHED", 0) and says(red, rb"PREDICTION:[^.]{0,20}DIVERGED", 0)),
        "reconcile carries sha, branch and a pinned --force-with-lease, no bare --force, refusing a missing sha": (
            carries(reconcile, rc_sha, rc_branch, f"--force-with-lease={rc_branch}:{rc_sha}")
            and refused(["reconcile", s, step, cmd, rc_branch, ""])),
        "green carries <fast-cmd> verbatim and refuses an empty one": (
            carries(fast_green, fast_cmd) and refused(["green", s, step, cmd, test_path, target, ""])),
        "revise ends with PREDICTED_FAILURE: and PREDICTION: MATCHED | DIVERGED": (
            carries(revise, b"PREDICTED_FAILURE:") and says(revise, rb"PREDICTION:[^.]{0,20}MATCHED", 0)
            and says(revise, rb"PREDICTION:[^.]{0,20}DIVERGED", 0)),
        "green offers SPLIT: lines": (
            any_line(green, rb"^SPLIT:")),
        "revise green offers the same SPLIT: lines": (
            any_line(revise_green, rb"^SPLIT:")),
        "green for a replaces-case step carries the replaces-case text and the plain green does not": (
            replaces_text in replaces_green and replaces_text not in green),
        "#690 green for a two-suite repair names both suites and cases and asks every listed suite green": (
            carries(repair_green, *repair_named) and suite_repair_text in repair_green),
        "#690 revise green for a two-suite repair does the same": (
            carries(repair_revise, *repair_named) and suite_repair_text in repair_revise),
        "#690 a one-suite repair names that suite and case in develop-green and verify-green": (
            carries(single_green, *repair_named[:2]) and verify_code == 0
            and carries(single_verify, *repair_named[:2])),
        "#690 develop-green without suite repair is byte-identical to the builder without it": (
            answer(build_develop_prompt, plain) == as_built_here(answer(load("build_develop_prompt"), plain))),
        "#690 verify-green without suite repair is byte-identical to the builder without it": (
            answer(build_verify_prompt, verify_plain) == as_built_here(answer(load("build_verify_prompt"), verify_plain))),
        "exhausted carries the step, the reason and the spec, refusing a missing reason": (
            carries(exhausted, step, reason_text, b'zorblat("Frob & Nitz/Quux")')
            and refused(["exhausted", s, step, cmd, absent])),
        "refactor reports FLAGS: lines in the three classes or none, no NEW_STEP:, defining each class": (
            any_line(refactor, rb"^FLAGS:") and not any_line(refactor, rb"^NEW_STEP:")),
        "over-budget carries the step, both figures and the spec": carries(
            over_budget, step, b"3.47", b"2.50", b'zorblat("Frob & Nitz/Quux")'),
        "over-budget asks for SPLIT: or NEEDS_USER:": (
            any_line(over_budget, rb"^SPLIT:") and any_line(over_budget, rb"^NEEDS_USER:")),
        "#3916 exhausted asks for SPLIT: or NEEDS_USER:": (
            any_line(exhausted, rb"^SPLIT:") and any_line(exhausted, rb"^NEEDS_USER:")),
        "over-budget with fewer than five arguments after the phase refuses": all(
            refused(["over-budget", *args]) for args in ([], [s], [s, step], [s, step, cmd], [s, step, cmd, "3.47"])),
        "over-budget ignores a reason file past <budget>": (
            over_budget is not None and over_budget_extra == over_budget
            and reason_text.encode() not in over_budget_extra),
    }

    assert checks == dict.fromkeys(checks, True)


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_answers_what_the_bash_contract_cases_from_the_rebase_prompt_to_the_end_asserted(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt):
    monkeypatch.delenv("VERI_REFACTOR_BUDGET", raising=False)
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")
    refactor_owed = importlib.import_module("veri.refactor_owed")
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux" \xe2\x80\x94 see {ref}\\n done.\n')
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    cmd = 'make test ZORBLAT=1 -- --only "frob & nitz/quux"'
    test_path, target = "tests/zorblat/test_frob & nitz.sh", "qwixtle seeds a newline-terminated block"
    reason_text = "REJECT: the case asserts on zorblat()'s log line, not its return value — & {tricky}\\chars."
    reason = tmp_path / "reason.md"
    reason.write_bytes(reason_text.encode() + b"\n")
    s, r = str(spec), str(reason)

    def answer(module, argv):
        code = module.main(argv)
        return (code, *capsysbinary.readouterr())

    def rendered(argv):
        code, out, _ = answer(build_develop_prompt, argv)
        return out if code == 0 else None

    def refused(argv):
        code, out, err = answer(build_develop_prompt, argv)
        return code == 2 and out == b"" and err != b""

    def folded(prompt):
        return prompt.replace(b"\n", b" ")

    def says(prompt, pattern, flags=re.I):
        return prompt is not None and re.search(pattern, folded(prompt), flags) is not None

    def lacks(prompt, pattern, flags=re.I):
        return prompt is not None and re.search(pattern, folded(prompt), flags) is None

    def any_line(prompt, pattern, flags=0):
        return prompt is not None and any(re.search(pattern, line, flags) for line in prompt.split(b"\n"))

    def both_ways(prompt, gap, a, b):
        return says(prompt, rb"%s[^.]{0,%d}%s|%s[^.]{0,%d}%s" % (a, gap, b, b, gap, a))

    def carries(prompt, *parts):
        return prompt is not None and all(
            (part.encode() if isinstance(part, str) else part) in prompt for part in parts)

    def scripts_with(name, prompts):
        scripts = tmp_path / name / "scripts"
        (scripts / "veri").mkdir(parents=True)
        for source in (SCRIPTS / "veri").glob("*.py"):
            (scripts / "veri" / source.name).write_bytes(source.read_bytes())
        (scripts / "prompts").mkdir()
        for tpl in (SCRIPTS / "prompts").glob("*.md"):
            (scripts / "prompts" / tpl.name).write_bytes(tpl.read_bytes())
        for file, content in prompts.items():
            (scripts / "prompts" / file).write_bytes(content)
        loader = importlib.util.spec_from_file_location(f"build_develop_prompt_{name}",
                                                        scripts / "veri" / "build_develop_prompt.py")
        module = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(module)
        return module, os.fsencode(str(scripts / "prompts"))

    red = rendered(["red", s, step, cmd])
    green = rendered(["green", s, step, cmd, test_path, target, "make unit"])
    revise = rendered(["revise", "red", s, step, cmd, r])

    rb_onto, rb_pre = "7c1e9a3f5b2d4e6a8c0f1b3d5e7a9c2e4f6b8d0a", "e2b4d6f8a0c1e3b5d7f9a1c3e5b7d9f0a2c4e6b8"
    rb_files = "skills/tdd/SKILL.md\nscripts/zorblat frob & nitz.sh"
    rebase = rendered(["rebase", s, step, cmd, rb_onto, rb_pre, rb_files])
    rb_lines = [line for line in (rebase or b"").split(b"\n") if line.strip()]

    cover = rendered(["cover", s, step, cmd])
    transform = rendered(["transform", s, step, cmd])

    structural_candidate = "extract the zorblat parser into its own module & {rename} it"
    issue_touched = "scripts/zorblat.sh, scripts/lib/frob & nitz.sh"
    structural = rendered(["structural", s, structural_candidate, cmd, issue_touched])
    predicate = rendered(["predicate", s, structural_candidate, cmd, issue_touched])

    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(
        b"RESULT: nothing left to tidy\nCANDIDATES: structural | extract the zorblat parser into its own module\n"
        b"FLAGS: none\n")))
    owed_code = refactor_owed.main(["append", str(owed), step])
    capsysbinary.readouterr()
    owed_lines = owed.read_text().split("\n") if owed.exists() else []
    step_at = owed_lines.index(f"### {step}") if f"### {step}" in owed_lines else None
    candidate_line = "- extract the zorblat parser into its own module"
    candidate_at = owed_lines.index(candidate_line) if candidate_line in owed_lines else None

    rk_step = 'grep -q "zorblat_parse" scripts/lib/zorblat-parser.sh'
    rk_predicate = tmp_path / "rk-predicate.md"
    rk_predicate.write_bytes(rk_step.encode() + b"\n")
    rk_dev = rendered(["transform", s, rk_step, cmd])
    rk_ver_code, rk_ver, _ = answer(build_verify_prompt, ["--step", rk_step, "--fast-cmd", "make unit", "transform", s, str(rk_predicate),
                                                          "0123abcdef"])
    rk_ver = rk_ver if rk_ver_code == 0 else None

    dd_step = "the dead counted line in the status suite is gone ⟦diff-checked⟧ ⟦criterion 5⟧"
    dd = rendered(["diff", s, dd_step, cmd, "make unit"])
    dd_empty_cmd = answer(build_develop_prompt, ["diff", s, dd_step, "", "make unit"])
    bogus_revise = answer(build_develop_prompt, ["revise", "bogus", s, step, cmd, r])
    revise_diff = rendered(["revise", "diff", s, dd_step, cmd, r, "make unit"])

    includes = {}
    module, _ = scripts_with("included", {"develop-red.md": b"before {{INCLUDE:_probe-partial.md}} after\n",
                                          "_probe-partial.md": b"partial runs {{TEST_CMD}}\n\n\n"})
    includes["included"] = answer(module, ["red", s, step, cmd])
    module, _ = scripts_with("nested", {"develop-red.md": b"before {{INCLUDE:_probe-outer.md}} after\n",
                                        "_probe-outer.md": b"outer {{INCLUDE:_probe-inner.md}} end\n",
                                        "_probe-inner.md": b"inner runs {{TEST_CMD}}\n"})
    includes["nested"] = answer(module, ["red", s, step, cmd])
    module, dangling = scripts_with("dangling", {"develop-red.md": b"before {{INCLUDE:_probe-absent.md}} after\n"})
    includes["dangling"] = answer(module, ["red", s, step, cmd])
    module, _ = scripts_with("cycle", {"develop-red.md": b"before {{INCLUDE:_probe-cycle-a.md}} after\n",
                                       "_probe-cycle-a.md": b"a {{INCLUDE:_probe-cycle-b.md}}\n",
                                       "_probe-cycle-b.md": b"b {{INCLUDE:_probe-cycle-a.md}}\n"})
    includes["cycle"] = answer(module, ["red", s, step, cmd])

    dd_fast = 'make unit ZORBLAT=fast -- --only "frob & nitz/quux"'
    scripts_dir = os.path.dirname(os.path.dirname(os.path.abspath(build_develop_prompt.__file__)))
    timed = os.fsencode(os.path.join(scripts_dir, "timed-test-run.sh"))
    fast_line = timed + b" fast '' " + dd_fast.encode()

    def runs_fast_then_affected(prompt):
        return (prompt is not None and fast_line in prompt
                and timed + b" changed " in prompt[prompt.index(fast_line) + len(fast_line):])

    ddf = rendered(["diff", s, dd_step, cmd, dd_fast])
    rdf = rendered(["revise", "diff", s, dd_step, cmd, r, dd_fast])

    checks = {
        "develop-rebase names both shas, every conflicting file and the test command, resolves by git rebase "
        "<onto-sha>, leaves the ledger's ticks and marks untouched, ends with REBASE: RESOLVED | FAILED, "
        "and refuses a missing argument": (
            carries(rebase, rb_onto, rb_pre, *rb_files.split("\n"), cmd)
            and rb_lines[-1].startswith(b"REBASE: RESOLVED | FAILED")
            and refused(["rebase", s, step, cmd, rb_onto, rb_pre, ""])
            and refused(["rebase", s, step, cmd, rb_onto, "", rb_files])),
        "cover and transform each print their own prompt carrying the step, and an unknown phase is refused": (
            carries(cover, step) and carries(transform, step) and cover not in (red, transform)
            and transform != red and refused(["covers", s, step, cmd])),
        "#679 develop-cover allows COVERED: unreachable only for a step that only deletes code no caller reaches": (
            any_line(cover, rb"^COVERED:.*unreachable")
),
        "#679 develop-cover allows COVERED: type-only only for a step that changes only types": (
            any_line(cover, rb"^COVERED:.*type-only")
),
        "#679 develop-cover says reshaped runtime code is never unreachable or type-only, and carries PROOF:": (
            any_line(cover, rb"^PROOF:")),
        "develop-refactor reports every other structural candidate on CANDIDATES: structural, which "
        "refactor-owed append records under the step's name": (
            owed_code == 0 and step_at is not None and candidate_at is not None and step_at < candidate_at),
        "develop-structural is bounded to the issue's touched files, one refactor: commit, no test file": (
            carries(structural, structural_candidate, issue_touched)),
        "#691 develop-predicate asks for one shell predicate, false now and true once applied, and refuses "
        "a missing argument": (
            carries(predicate, structural_candidate, issue_touched, cmd,
                    "PREDICATE: <command>", "PREDICATE: NONE — <why>")
            and refused(["predicate", s, structural_candidate, cmd, ""])),
        "#691 a refactor-kind step's transform prompts build from the step and its predicate record alone": (
            carries(rk_dev, rk_step) and carries(rk_ver, rk_step, str(rk_predicate))
            and all(lacks(p, rb"structural-predicate", 0) and lacks(p, rb"predicate leaf")
                    and lacks(p, rb"PREDICATE: NONE", 0) and lacks(p, rb"structural[* ]+pass")
                    for p in (rk_ver,))),
        "develop-diff makes and commits the change, no commit when unchanged, and adds no test": (
            carries(dd, dd_step, 'zorblat("Frob & Nitz/Quux")') and dd != red),
        "#995 develop-diff with an empty <test-cmd> exits 2 with 'missing <test-cmd>' first on stderr": (
            dd_empty_cmd[0] == 2 and dd_empty_cmd[1] == b""
            and dd_empty_cmd[2].split(b"\n")[0] == b"build-develop-prompt: missing <test-cmd>"),
        "#880 a revise of an unknown phase names red, green, refactor, transform and diff": (
            bogus_revise[0] == 2 and bogus_revise[1] == b""
            and all(p in bogus_revise[2].split(b"(want ")[1].split(b")")[0].split(b"|")
                    for p in (b"red", b"green", b"refactor", b"transform", b"diff"))),
        "#880 a revise of a diff-checked step carries the step and the rejection reason": carries(
            revise_diff, dd_step, reason_text),
        "#880 a revise of a diff-checked step asks for no test": (
            not carries(revise_diff, "AGAINST_UNMODIFIED:") and revise_diff is not None
            and b"PREDICTED_FAILURE:" not in revise_diff),
        "#703 an include is replaced by its partial, trailing newlines stripped, before the placeholders": (
            includes["included"][:2] == (0, f"before partial runs {cmd} after\n".encode())),
        "#703 an include inside an included partial is resolved recursively": (
            includes["nested"][:2] == (0, f"before outer inner runs {cmd} end after\n".encode())),
        "#703 an include naming an absent partial exits 2 naming its path, nothing on stdout": (
            includes["dangling"][:2] == (2, b"") and dangling + b"/_probe-absent.md" in includes["dangling"][2]),
        "#703 a partial including itself through another exits 2 naming it, nothing on stdout": (
            includes["cycle"][:2] == (2, b"") and b"_probe-cycle-a.md" in includes["cycle"][2]),
        "#974 the diff prompt runs the fast command through timed-test-run.sh fast, then the affected suites, "
        "both green": runs_fast_then_affected(ddf),
        "#974 diff with the fast command left out exits 2 with a diagnostic and no prompt": refused(
            ["diff", s, dd_step, cmd, ""]),
        "#974 the revise-diff prompt runs the fast command, then the affected suites, both green": (
            runs_fast_then_affected(rdf)),
        "#974 revise diff with the fast command left out exits 2 with a diagnostic and no prompt": refused(
            ["revise", "diff", s, dd_step, cmd, r]),
        "#990 the red prompt spells affected-suites.sh HEAD": carries(red, "affected-suites.sh HEAD"),
        "#990 the green prompt spells affected-suites.sh HEAD": carries(green, "affected-suites.sh HEAD"),
        "#990 the revise prompt spells affected-suites.sh HEAD": carries(revise, "affected-suites.sh HEAD"),
    }

    assert checks == dict.fromkeys(checks, True)


def _staged_builder(root, drop, strip=()):
    (root / "veri").mkdir(parents=True)
    for source in (SCRIPTS / "veri").glob("*.py"):
        (root / "veri" / source.name).write_bytes(source.read_bytes())
    (root / "prompts").mkdir()
    for tpl in (SCRIPTS / "prompts").glob("*.md"):
        if tpl.name not in drop:
            body = tpl.read_bytes()
            for placeholder in strip:
                body = body.replace(placeholder, b"")
            (root / "prompts" / tpl.name).write_bytes(body)
    (root.parent / "SMELLS.md").write_bytes((SCRIPTS.parent / "SMELLS.md").read_bytes())
    loader = importlib.util.spec_from_file_location(f"staged_{root.name}", root / "veri" / "build_develop_prompt.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module


def _spec_and_reason(tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_REFACTOR_BUDGET", "5")
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    return spec, reason


def _render_both(build_develop_prompt, staged, root, capsysbinary, argv):
    here = (build_develop_prompt.main(argv), *capsysbinary.readouterr())
    code, out, err = (staged.main(argv), *capsysbinary.readouterr())
    scripts_dir = os.fsencode(os.path.dirname(os.path.dirname(os.path.abspath(build_develop_prompt.__file__))))
    return here, (code, out.replace(os.fsencode(str(root)), scripts_dir), err.replace(os.fsencode(str(root)), scripts_dir))


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_renders_every_phase_other_than_over_budget_without_reading_the_over_budget_template_1468(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt):
    spec, reason = _spec_and_reason(tmp_path, monkeypatch)
    rc_sha = "3f9a1c0b7e2d4a6f8c1b3e5d7f9a0c2e4b6d8f01"
    staged = _staged_builder(tmp_path / "no-over-budget", drop=("develop-over-budget.md",))
    s, r, step = str(spec), str(reason), "frob a nitz"
    argvs = {
        "red": ["red", s, step, "make test"],
        "green": ["green", s, step, "make test", "tests/t.py", "test_a", "make unit"],
        "refactor": ["refactor", s, step, "make test", "a.py"],
        "revise red": ["revise", "red", s, step, "make test", r],
        "revise green": ["revise", "green", s, step, "make test", r],
        "revise refactor": ["revise", "refactor", s, step, "make test", r],
        "exhausted": ["exhausted", s, step, "make test", r],
        "reconcile": ["reconcile", s, step, "make test", "tdd/1-x", rc_sha],
    }

    differing = {}
    for label, argv in argvs.items():
        here, without = _render_both(build_develop_prompt, staged, tmp_path / "no-over-budget", capsysbinary, argv)
        if here[0] != 0 or here != without:
            differing[label] = (here[0], without[0])

    assert differing == {}


@pytest.mark.tree_audit("the modules under veri/ and the templates under prompts/")
def test_main_renders_revise_green_for_an_unmarked_step_as_the_builder_without_the_replaces_case_paragraph_does_1468(
        tmp_path, capsysbinary, monkeypatch, build_develop_prompt):
    spec, reason = _spec_and_reason(tmp_path, monkeypatch)
    staged = _staged_builder(tmp_path / "no-replaces", drop=("_develop-green-replaces-case.md",),
                             strip=(b"{{REPLACES_CASE}}",))
    step = 'tests/zorblat.test.sh: "zorblat frobs a nitz" replaces-case moves to tests/py ⟦added⟧ ⟦criterion 2⟧'

    here, without = _render_both(build_develop_prompt, staged, tmp_path / "no-replaces", capsysbinary,
                                 ["revise", "green", str(spec), step, "make test", str(reason)])

    assert here[0] == 0 and here == without
