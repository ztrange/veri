"""In-process cases for veri/build_verify_prompt.py: the plan prompt, its touching cases and its legacy slot."""
import importlib
import importlib.util
import re

import pytest
from build_verify_prompt_support import (
    SPEC_TEXT,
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


def test_verify_plan_carries_only_the_issue_spec_and_the_ledger_and_no_cycle_phase_prompt_carries_a_ledger(
        tmp_path, spec, run_cli, build_verify_prompt):
    ledger = tmp_path / "rationale-ledger.md"
    ledger.write_text("# Plan for #439\n\n- [ ] LEDGER-BODY-MARKER a plan step no cycle verifier may be shown "
                      "⟦criterion 1⟧\n")
    leak_step = "RATIONALE-LEAK the developer chose a launcher script because bash -c broke the quoting"
    problems = []

    code, plan_only, _ = run_cli(build_verify_prompt, ["--step", leak_step, "plan", spec, str(ledger),
                                                        "test_rationale_leak"])
    if code != 0:
        problems.append(f"the plan call exited {code}")
    if 'slugify("Hello & World/Foo")' not in plan_only:
        problems.append("the plan prompt drops the issue spec")
    if "LEDGER-BODY-MARKER" not in plan_only:
        problems.append("the plan prompt drops the ledger")
    if "RATIONALE-LEAK" in plan_only:
        problems.append("the plan prompt carries the --step text")
    if "test_rationale_leak" in plan_only:
        problems.append("the plan prompt carries the fourth positional")
    for phase in ("red", "green", "refactor", "pin"):
        fast = ["--fast-cmd", "make unit"] if phase in ("green", "refactor") else []
        fast += ["--step-green", "0123abc"] if phase == "refactor" else []
        fast += ["--branch-base", "3f9a1c0"] if phase == "pin" else []
        slot = "0123abc" if phase == "refactor" else "test_slugify_lowercases"
        path = ledger.name if phase == "pin" else str(ledger)
        slot = path + "::" + slot if phase == "pin" else slot
        _, cycle, _ = run_cli(build_verify_prompt, [*fast, phase, spec, path, slot], cwd=tmp_path)
        if path not in cycle:
            problems.append(f"verify-{phase} drops the path it was given")
        if "LEDGER-BODY-MARKER" in cycle:
            problems.append(f"verify-{phase} carries the ledger's text")

    assert problems == []


TOUCHING = "### Test cases touching the files the plan names"


def touching_section(out):
    if TOUCHING not in out:
        return None
    return out.split(TOUCHING, 1)[1].split("\n### ", 1)[0]


def plan_in_tree(tmp_path, run_cli, module, files, steps, env=None):
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(SPEC_TEXT)
    ledger = tmp_path / ".tdd" / "issue-1.md"
    ledger.parent.mkdir(exist_ok=True)
    ledger.write_text("# Plan for #1\n\n" + "".join(f"- [ ] {step} ⟦criterion 1⟧\n" for step in steps))
    return run_cli(module, ["plan", str(spec_file), str(ledger)], env=env, cwd=tmp_path)


ROUTE_TREE = {
    "scripts/route.py": "def route():\n    return None\n",
    "tests/test_route.py": ("import route\n\n\ndef test_route_answers():\n    assert route.route() is None\n\n\n"
                            "def test_route_refuses():\n    CASE_BODY_MARKER = 1\n"),
}


def test_3919_plan_lists_after_the_ledger_the_case_names_of_a_test_file_holding_the_stem_of_a_path_a_step_names(
        tmp_path, run_cli, build_verify_prompt):
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, ROUTE_TREE,
                                ["the router answers through scripts/route.py"])
    section = touching_section(out)

    assert (code, section is not None) == (0, True)
    assert out.index("scripts/route.py ⟦criterion 1⟧") < out.index(TOUCHING)
    assert ("tests/test_route.py" in section, "test_route_answers" in section, "test_route_refuses" in section,
            "CASE_BODY_MARKER" in section) == (True, True, True, False)


def test_3919_plan_lists_the_cases_touching_a_file_a_step_names_by_its_basename_alone(
        tmp_path, run_cli, build_verify_prompt):
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, ROUTE_TREE,
                                ["the router answers through `route.py`."])
    section = touching_section(out) or ""

    assert (code, "tests/test_route.py" in section, "test_route_answers" in section) == (0, True, True)


def test_3919_plan_counts_dash_and_underscore_alike_so_a_step_naming_wrong_test_route_sh_lists_a_file_mentioning_wrong_test_route(
        tmp_path, run_cli, build_verify_prompt):
    tree = {"scripts/wrong-test-route.sh": "exit 0\n",
            "tests/test_reroute.py": "from veri import wrong_test_route\n\n\ndef test_reroutes_once():\n    pass\n"}
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree,
                                ["wrong-test-route.sh answers prep after the free reroute"])
    section = touching_section(out) or ""

    assert (code, "tests/test_reroute.py" in section, "test_reroutes_once" in section) == (0, True, True)


def test_3919_plan_lists_no_case_of_a_test_file_holding_the_stem_only_inside_a_longer_word(
        tmp_path, run_cli, build_verify_prompt):
    tree = {"scripts/route.py": "def route():\n    return None\n",
            "tests/test_router.py": "import router\n\n\ndef test_router_routes():\n    assert router.routes\n"}
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree, ["route.py answers"])
    section = touching_section(out)

    assert (code, section is not None, "test_router_routes" in (section or "")) == (0, True, False)


NO_TOUCHING = "No test case touches a file the plan names."


def test_3919_plan_section_is_the_one_no_case_line_when_no_step_names_a_file_or_no_test_file_touches_one(
        tmp_path, run_cli, build_verify_prompt):
    renders = {}
    for name, steps in (("names-none", ["the router answers"]), ("touched-by-none", ["helper.py answers"])):
        files = dict(ROUTE_TREE, **{"scripts/helper.py": "pass\n"})
        code, out, _ = plan_in_tree(tmp_path / name, run_cli, build_verify_prompt, files, steps)
        renders[name] = (code, (touching_section(out) or "").strip())

    assert renders == dict.fromkeys(renders, (0, NO_TOUCHING))


def route_cases(*names):
    return "import route\n" + "".join(f"\n\ndef {name}():\n    pass\n" for name in names)


def test_3919_plan_lists_at_most_veri_plan_touching_cases_names_default_100_then_one_more_cases_line_per_file_left_over(
        tmp_path, run_cli, build_verify_prompt):
    small = {"scripts/route.py": "pass\n",
             "tests/test_a.py": route_cases("test_a1", "test_a2"),
             "tests/test_b.py": route_cases("test_b1", "test_b2", "test_b3"),
             "tests/test_c.py": route_cases("test_c1")}
    big = {"scripts/route.py": "pass\n", "tests/test_many.py": route_cases(*(f"test_n{i}" for i in range(101)))}
    _, default, _ = plan_in_tree(tmp_path / "default", run_cli, build_verify_prompt, big, ["route.py answers"])
    _, capped, _ = plan_in_tree(tmp_path / "capped", run_cli, build_verify_prompt, small, ["route.py answers"],
                                env={"VERI_PLAN_TOUCHING_CASES": "3"})

    def listed(out):
        section = touching_section(out) or ""
        return (sorted(set(re.findall(r"\btest_[abc]\d\b|\btest_n\d+\b", section))),
                [line for line in section.splitlines() if "more cases" in line])

    assert listed(capped) == (["test_a1", "test_a2", "test_b1"],
                              ["tests/test_b.py: 2 more cases", "tests/test_c.py: 1 more cases"])
    assert (len(listed(default)[0]), listed(default)[1]) == (100, ["tests/test_many.py: 1 more cases"])


def test_3919_plan_refuses_a_veri_plan_touching_cases_that_is_not_a_whole_number_free_text_included_with_exit_2_one_line_naming_it_and_no_prompt(
        tmp_path, run_cli, build_verify_prompt):
    smuggled = "100 RATIONALE-LEAK the developer chose a launcher because bash -c broke the quoting"
    results = {}
    for value in ("abc", "-1", "1.5", " 7", smuggled):
        code, out, err = plan_in_tree(tmp_path / str(len(results)), run_cli, build_verify_prompt, ROUTE_TREE,
                                      ["route.py answers"], env={"VERI_PLAN_TOUCHING_CASES": value})
        results[value] = (code, out, len(err.splitlines()), "VERI_PLAN_TOUCHING_CASES" in err)

    assert results == dict.fromkeys(results, (2, "", 1, True))


def test_3919_plan_lists_no_case_of_a_touching_test_file_under_dot_git_dot_tdd_dot_venv_or_node_modules(
        tmp_path, run_cli, build_verify_prompt):
    hidden = {f"{where}/tests/test_route.py": route_cases(f"test_hidden_in_{where.strip('.').replace('/', '_')}")
              for where in (".git", ".tdd", ".venv", "node_modules", "pkg/node_modules")}
    tree = dict(hidden, **{"scripts/route.py": "pass\n", "tests/test_route.py": route_cases("test_listed")})
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree, ["route.py answers"])
    section = touching_section(out) or ""

    assert (code, "test_listed" in section, re.findall(r"test_hidden_in_\w+", section)) == (0, True, [])


def test_3919_verify_plan_carries_no_tdd_file_naming_a_steps_file_no_step_text_and_no_fourth_positional_through_the_touching_cases(
        tmp_path, run_cli, build_verify_prompt):
    files = dict(ROUTE_TREE, **{".tdd/tests/test_route_reason.py": (
        "import route\n\n\ndef test_RATIONALE_LEAK_route_was_kept_because_bash_c_broke_the_quoting():\n"
        "    'RATIONALE-LEAK-MARKER the developer chose a launcher script'\n")})
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    ledger = tmp_path / ".tdd" / "issue-1.md"
    ledger.write_text("# Plan for #1\n\n- [ ] route.py answers ⟦criterion 1⟧\n")
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(SPEC_TEXT)

    code, out, _ = run_cli(build_verify_prompt, ["--step", "STEP-LEAK the developer reasoned about quoting", "plan",
                                                 str(spec_file), str(ledger), "test_positional_leak"], cwd=tmp_path)
    section = touching_section(out) or ""

    assert (code, "test_route_answers" in section) == (0, True)
    assert [leak for leak in ("RATIONALE", "STEP-LEAK", "test_positional_leak") if leak in out] == []


def test_3919_plan_still_renders_when_a_touching_test_file_cannot_be_read_or_holds_a_case_call_that_never_closes(
        tmp_path, run_cli, build_verify_prompt):
    tree = dict(ROUTE_TREE, **{"tests/route.test.js": "const route = require('route')\nit('never closes', () => {\n"})
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_gone.py").symlink_to(tmp_path / "nowhere.py")
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree, ["route.py answers"])
    section = touching_section(out) or ""

    assert (code, "test_route_answers" in section, "never closes" in section) == (0, True, False)


def test_3919_plan_lists_only_test_files_git_tracks_not_an_untracked_one_nor_one_in_a_gitignored_directory(
        tmp_path, run_cli, build_verify_prompt, fake_processes):
    tree = dict(ROUTE_TREE, **{"tests/test_untracked.py": route_cases("test_untracked_case"),
                               "build/tests/test_ignored.py": route_cases("test_ignored_case"),
                               ".gitignore": "build/\n"})
    fake_processes.answers({"git ls-files": (0, "scripts/route.py\0tests/test_route.py\0.gitignore\0", "")})
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree, ["route.py answers"])
    section = touching_section(out) or ""

    assert (code, "test_route_answers" in section, re.findall(r"test_(?:untracked|ignored)_case", section)) == (
        0, True, [])


def test_3919_plan_exits_2_with_one_stderr_line_naming_git_ls_files_and_no_prompt_when_git_ls_files_fails(
        tmp_path, run_cli, build_verify_prompt, fake_processes):
    fake_processes.answers({"git ls-files": (128, "", "fatal: not a git repository\n")})
    code, out, err = plan_in_tree(tmp_path, run_cli, build_verify_prompt, ROUTE_TREE, ["route.py answers"])

    assert (code, out, len(err.splitlines()), "build-verify-prompt:" in err, "git ls-files" in err,
            "not a git repository" in err) == (2, "", 1, True, True, True)


def test_3919_plan_never_follows_a_test_file_that_is_a_symbolic_link_to_a_file_outside_the_repository(
        tmp_path, run_cli, build_verify_prompt):
    outside = tmp_path / "outside" / "test_elsewhere.py"
    outside.parent.mkdir()
    outside.write_text(route_cases("test_outside_case"))
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "tests" / "test_linked.py").symlink_to(outside)
    code, out, _ = plan_in_tree(repo, run_cli, build_verify_prompt, ROUTE_TREE, ["route.py answers"])
    section = touching_section(out) or ""

    assert (code, "test_route_answers" in section, "test_outside_case" in section) == (0, True, False)


def test_3919_plan_states_each_touching_test_file_whose_cases_it_cannot_read_within_the_cap_and_never_then_says_no_case_touches(
        tmp_path, run_cli, build_verify_prompt, fake_processes):
    tree = {"scripts/route.py": "pass\n",
            "tests/route_test.rs": "use route;\n\n#[test]\nfn routes() {}\n",
            "tests/route.test.js": "const route = require('route')\nit('never closes', () => {\n",
            "tests/conftest.py": "import route\n"}
    tracked = "scripts/route.py\0tests/route_test.rs\0tests/route.test.js\0tests/conftest.py\0tests/test_gone.py\0"
    fake_processes.answers({"git ls-files": (0, tracked, "")})
    _, whole, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree, ["route.py answers"])
    _, capped, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree, ["route.py answers"],
                                env={"VERI_PLAN_TOUCHING_CASES": "1"})

    def stated(out):
        section = touching_section(out) or ""
        return [line for line in section.splitlines() if "not readable" in line], NO_TOUCHING in section

    assert stated(whole) == (["tests/route.test.js: cases not readable", "tests/route_test.rs: cases not readable",
                              "tests/test_gone.py: cases not readable"], False)
    assert stated(capped) == (["tests/route.test.js: cases not readable",
                               "2 more test files whose cases are not readable"], False)


def test_3919_plan_lists_first_the_files_touching_a_path_a_step_gives_in_full_then_by_hits_then_alphabetically(
        tmp_path, run_cli, build_verify_prompt):
    tree = {"skills/tdd/SCRIPTS.md": "# scripts\n", "scripts/build-verify-prompt.sh": "exit 0\n",
            "skills/x/route.py": "pass\n",
            "tests/test_y_bvp.py": ("from veri import build_verify_prompt\n" + "build_verify_prompt.main\n" * 4
                                    + "\n\ndef test_bvp_case():\n    pass\n"),
            "tests/test_z_route.py": "import route\n\n\ndef test_route_case():\n    pass\n",
            **{f"tests/test_a{i}_process.py": f"SCRIPTS = 1\n\n\ndef test_a{i}_case():\n    pass\n" for i in range(10)}}
    code, out, _ = plan_in_tree(tmp_path, run_cli, build_verify_prompt, tree,
                                ["SCRIPTS.md's build-verify-prompt.sh entry names skills/x/route.py"],
                                env={"VERI_PLAN_TOUCHING_CASES": "3"})
    section = touching_section(out) or ""

    assert (code, re.findall(r"^tests/\S+\.py$", section, re.M)) == (
        0, ["tests/test_z_route.py", "tests/test_y_bvp.py", "tests/test_a0_process.py"])


def test_4106_plan_fills_the_legacy_slot_with_the_legacy_fragment_for_a_legacy_spec_alone_and_with_no_new_input(
        tmp_path, spec, run_cli, build_verify_prompt):
    ledger = tmp_path / "ledger.md"
    ledger.write_text("# Plan for #4106\n\n- [ ] wrap the parser ⟦criterion 1⟧\n")
    legacy_spec = tmp_path / "legacy-spec.md"
    legacy_spec.write_text(open(spec).read() + "\n## Legacy\n\nRun kind: legacy.\n")
    refactor_spec = tmp_path / "refactor-spec.md"
    refactor_spec.write_text(open(spec).read() + "\n## Refactor\n\nRun kind: refactor.\n")
    fragment = (SCRIPTS / "prompts" / "_verify-plan-legacy.md").read_text().strip()

    outs = {name: run_cli(build_verify_prompt, ["plan", str(path), str(ledger)])
            for name, path in (("legacy", legacy_spec), ("plain", spec), ("refactor", refactor_spec))}

    assert {name: (code, fragment in out, "{{LEGACY_PLAN}}" in out) for name, (code, out, _) in outs.items()} == {
        "legacy": (0, True, False), "plain": (0, False, False), "refactor": (0, False, False)}


def test_6558_a_legacy_heading_adds_the_legacy_plan_paragraph_in_the_plan_phase_alone(tmp_path):
    optional_fragments = importlib.import_module("veri.verify_prompt_slots").optional_fragments
    spec = tmp_path / "spec.md"
    spec.write_text("the spec\n\n## Legacy\n\nRun kind: legacy.\n")

    added = {phase: "LEGACY_PLAN" in optional_fragments("wrap the parser", phase, "make unit", str(spec), "prompts")
             for phase in ("plan", "red", "green", "refactor", "diff", "branch")}

    assert added == {"plan": True, "red": False, "green": False, "refactor": False, "diff": False, "branch": False}


def test_6323_plan_fills_the_legacy_slot_for_a_ledger_holding_a_seam_surround_step_though_the_spec_has_no_legacy_section(
        tmp_path, spec, run_cli, build_verify_prompt):
    ledger = tmp_path / "ledger.md"
    ledger.write_text("# Plan for #6323\n\n- [ ] wrap parse() in src/parse.py:10-80 through bin/parse "
                      "⟦phases: seam,surround⟧ ⟦criterion 1⟧\n")
    fragment = (SCRIPTS / "prompts" / "_verify-plan-legacy.md").read_text().strip()

    code, out, _ = run_cli(build_verify_prompt, ["plan", str(spec), str(ledger)])

    assert (code, fragment in out, "{{LEGACY_PLAN}}" in out) == (0, True, False)
