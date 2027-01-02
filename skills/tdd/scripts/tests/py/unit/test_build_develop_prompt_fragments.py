"""The green freeze slot fillers of build_develop_prompt.py are read from prompt fragments, not constants."""
import importlib.util

import pytest

from conftest import SCRIPTS

FREEZE = "_develop-green-freeze-rule.md"
GUARD = "_develop-guard-subject-grant.md"
REPAIR = "_develop-repair-test-edit.md"


def scripts_tree(tmp_path):
    scripts = tmp_path / "scripts"
    (scripts / "veri").mkdir(parents=True)
    module_path = scripts / "veri" / "build_develop_prompt.py"
    module_path.write_bytes((SCRIPTS / "veri" / "build_develop_prompt.py").read_bytes())
    prompts = scripts / "prompts"
    prompts.mkdir()
    (prompts / "develop-green.md").write_bytes(b"[{{FREEZE_RULE}}]{{REPLACES_CASE}}{{SUITE_REPAIR}}\n")
    (prompts / "_develop-shared.md").write_bytes(b"shared\n")
    (prompts / "_develop-green-suite-repair.md").write_bytes(b"sr\n")
    loader = importlib.util.spec_from_file_location("fragments_build_develop_prompt", module_path)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"spec\n")
    return module, scripts / "prompts", str(spec)


def render_green(module, spec, step, capsysbinary):
    code = module.main(["green", spec, step, "make test", "tp", "tid", "make unit"])
    return (code, *capsysbinary.readouterr())


def test_green_freeze_slot_fillers_are_read_from_their_prompt_fragments(tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / FREEZE).write_bytes(b"PLANTED-FREEZE\n")
    (prompts / GUARD).write_bytes(b"PLANTED-GUARD\n")
    (prompts / REPAIR).write_bytes(b"PLANTED-REPAIR\n")

    plain = render_green(module, spec, "step", capsysbinary)
    guarded = render_green(module, spec, "step ⟦guard-subject: t.py⟧", capsysbinary)
    repair = render_green(module, spec, "step ⟦suite-repair⟧", capsysbinary)

    assert [(code, b"PLANTED-FREEZE" in out, b"PLANTED-GUARD" in out, b"PLANTED-REPAIR" in out)
            for code, out, _ in (plain, guarded, repair)] == [
        (0, True, False, False),
        (0, True, True, False),
        (0, False, False, True),
    ]


def test_an_include_the_builder_refuses_inside_a_freeze_fragment_exits_2_naming_the_refused_partial(
        tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / FREEZE).write_bytes(b"loop {{INCLUDE:%s}}\n" % FREEZE.encode())

    assert render_green(module, spec, "step", capsysbinary) == (
        2, b"", b"partial includes itself: " + str(prompts).encode() + b"/" + FREEZE.encode() + b"\n")


def test_revise_slot_fillers_are_read_from_their_prompt_fragments(tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / "develop-revise.md").write_bytes(b"[{{TEST_REWRITE}}][{{WRONG_TEST_REPORT}}][{{WRONG_TEST_FORMAT}}]\n")
    (prompts / "_develop-revise-freeze-production.md").write_bytes(b"fp\n")
    (prompts / "_develop-green-freeze-rule.md").write_bytes(b"fr\n")
    slots = {"test-rewrite-grant": b"PLANTED-GRANT", "test-rewrite-none": b"PLANTED-NONE",
             "test-move-contract-a": b"PLANTED-MOVE", "wrong-test-report": b"PLANTED-REPORT",
             "wrong-test-format": b"PLANTED-FORMAT"}
    for slot, text in slots.items():
        (prompts / f"_develop-{slot}.md").write_bytes(text + b"\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"why\n")

    def render(revised):
        code = module.main(["revise", revised, spec, "step", "make test", str(reason)])
        return (code, *capsysbinary.readouterr())

    red, green, contract_a = render("red"), render("green"), render("contract-a")

    assert [(code, [slot for slot, text in slots.items() if text in out]) for code, out, _ in (red, green, contract_a)] == [
        (0, ["test-rewrite-grant"]),
        (0, ["test-rewrite-none", "wrong-test-report", "wrong-test-format"]),
        (0, ["test-move-contract-a"]),
    ]


def test_node_id_rule_and_each_red_lead_and_cases_variant_are_read_from_their_prompt_fragments(
        tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / "develop-red.md").write_bytes(b"[{{RED_LEAD}}][{{RED_CASES}}][{{NODE_ID_RULE}}]\n")
    slots = ("node-id-rule", "red-lead", "red-cases", "red-lead-replaces-case", "red-cases-replaces-case")
    for slot in slots:
        (prompts / f"_develop-{slot}.md").write_bytes(b"PLANTED-" + slot.upper().encode() + b"\n")

    def render(step):
        code = module.main(["red", spec, step, "make test"])
        return (code, *capsysbinary.readouterr())

    default, replaces = render("step"), render("step ⟦replaces-case⟧")

    assert [(code, [slot for slot in slots if b"PLANTED-" + slot.upper().encode() + b"]" in out or
                    b"PLANTED-" + slot.upper().encode() + b"\n" in out])
            for code, out, _ in (default, replaces)] == [
        (0, ["node-id-rule", "red-lead", "red-cases"]),
        (0, ["node-id-rule", "red-lead-replaces-case", "red-cases-replaces-case"]),
    ]


def test_a_slot_whose_fragment_is_missing_exits_2_naming_its_path_where_the_present_one_renders(
        tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / "develop-red.md").write_bytes(b"[{{NODE_ID_RULE}}]\n")
    fragment = prompts / "_develop-node-id-rule.md"
    fragment.write_bytes(b"PRESENT-RULE\n")

    def render():
        code = module.main(["red", spec, "step", "make test"])
        return (code, *capsysbinary.readouterr())

    present = render()
    fragment.unlink()
    absent = render()

    assert (present, absent) == ((0, b"[PRESENT-RULE]\n", b""),
                                 (2, b"", b"missing partial: " + str(fragment).encode() + b"\n"))


def test_6483_a_refactor_revise_whose_reason_has_test_change_lines_may_edit_those_cases_and_helpers_only_to_restore_the_check(
        tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / "develop-revise.md").write_bytes(b"[{{TEST_REWRITE}}]\n")
    (prompts / "_develop-test-rewrite-none.md").write_bytes(b"PLANTED-NONE\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"a check was lost\nTEST_CHANGE: tests/test_a.py::test_a\n")

    code = module.main(["revise", "refactor", spec, "step", "make test", str(reason)])

    assert (code, *capsysbinary.readouterr()) == (
        0, b"[PLANTED-NONE You may edit the cases the `TEST_CHANGE:` lines of the rejection reason name, "
           b"and the helpers they call, only to put the lost check back.]\n", b"")


def test_6483_a_refactor_revise_whose_reason_has_no_test_change_line_gets_no_edit_permission(
        tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / "develop-revise.md").write_bytes(b"[{{TEST_REWRITE}}]\n")
    (prompts / "_develop-test-rewrite-none.md").write_bytes(b"PLANTED-NONE\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"a helper is duplicated\n")

    code = module.main(["revise", "refactor", spec, "step", "make test", str(reason)])

    assert (code, *capsysbinary.readouterr()) == (0, b"[PLANTED-NONE]\n", b"")


def test_6483_a_non_refactor_revise_whose_reason_has_test_change_lines_gets_no_edit_permission(
        tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    (prompts / "develop-revise.md").write_bytes(b"[{{TEST_REWRITE}}]\n")
    (prompts / "_develop-test-rewrite-none.md").write_bytes(b"PLANTED-NONE\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"a check was lost\nTEST_CHANGE: tests/test_a.py::test_a\n")

    code = module.main(["revise", "green", spec, "step", "make test", str(reason)])

    assert (code, *capsysbinary.readouterr()) == (0, b"[PLANTED-NONE]\n", b"")


def test_6441_a_green_or_refactor_revise_prompt_drops_the_covering_tests_line_and_key_that_a_red_redo_keeps(
        tmp_path, capsysbinary):
    module, prompts, spec = scripts_tree(tmp_path)
    keys = (b"REPORT-FORMAT revise | keys OUTCOME: AGAINST_UNMODIFIED: PREDICTED_FAILURE: PREDICTION: FAIL_OUTPUT: "
            b"PREDICTION_NOTE: SETUP:? TEST_PATH:? TARGET_TEST:? COVERING_TESTS:? | suite exempt: x\n")
    template = b"OUTCOME: o\nTARGET_TEST: t\nCOVERING_TESTS: c\n" + keys
    (prompts / "develop-revise.md").write_bytes(template)
    (prompts / "_develop-revise-freeze-production.md").write_bytes(b"fp\n")
    (prompts / FREEZE).write_bytes(b"fr\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"why\n")

    def render(revised):
        code = module.main(["revise", revised, spec, "step", "make test", str(reason)])
        return (code, *capsysbinary.readouterr())

    red, green, refactor = render("red"), render("green"), render("refactor")

    stripped = (b"OUTCOME: o\nREPORT-FORMAT revise | keys OUTCOME: AGAINST_UNMODIFIED: PREDICTED_FAILURE: "
                b"PREDICTION: | suite exempt: x\n")
    assert (red, green, refactor) == ((0, template, b""), (0, stripped, b""), (0, stripped, b""))


@pytest.mark.parametrize("revised_phase", ["green", ""], ids=["green revise", "exhausted"])
def test_6725_worded_rewords_each_test_text_line_and_leaves_every_other_line_unchanged(revised_phase):
    from veri import rejection_reason

    reason = (b"REJECT\n"
              b"TEST_TEXT: \t  tests/test_a.py:7 a stale name \n"
              b"TEST_TEXT:tests/test_b.py:8\n"
              b"  veri/prod.py:12 a value is untested\n"
              b"the verifier wrote TEST_TEXT: tests/test_c.py:9\n")

    assert rejection_reason.worded(reason, revised_phase) == (
        b"REJECT\n"
        b"Frozen test text, which you may not edit, so not yours to fix: tests/test_a.py:7 a stale name \n"
        b"Frozen test text, which you may not edit, so not yours to fix: tests/test_b.py:8\n"
        b"  veri/prod.py:12 a value is untested\n"
        b"the verifier wrote TEST_TEXT: tests/test_c.py:9\n")


@pytest.mark.parametrize("revised_phase", ["red", "refactor", "diff"])
def test_6725_worded_leaves_a_test_text_line_unchanged_for_a_phase_that_may_be_handed_it(revised_phase):
    from veri import rejection_reason

    reason = (b"REJECT\n"
              b"TEST_TEXT: \t  tests/test_a.py:7 a stale name \n"
              b"TEST_TEXT:tests/test_b.py:8\n")

    assert rejection_reason.worded(reason, revised_phase) == reason


@pytest.mark.parametrize("reason", [
    b"a check was lost\nTEST_CHANGE: tests/test_a.py::test_a\nTEST_CHANGE: tests/test_b.py::test_b\n",
    b"a check was lost\nTEST_CHANGE: ::test_a\n",
], ids=["two named cases", "a blank before the colons"])
def test_6725_edit_grant_permits_the_named_cases_once_for_a_reason_with_test_change_lines(reason):
    from veri import rejection_reason

    assert rejection_reason.edit_grant(reason, "refactor") == (
        b" You may edit the cases the `TEST_CHANGE:` lines of the rejection reason name, "
        b"and the helpers they call, only to put the lost check back.")


@pytest.mark.parametrize("reason", [
    b"a check was lost\nveri/prod.py:12 a value is untested\n",
    b"a check was lost\nTEST_CHANGE: tests/test_a.py\nveri/prod.py::value is untested\n",
    b"a check was lost\nTEST_CHANGE: tests/test_a.py::\nveri/prod.py:12 a value is untested\n",
    b"a check was lost\nthe verifier wrote TEST_CHANGE: tests/test_a.py::test_a\n",
], ids=["no test change line", "a file and no colons", "ends at its colons", "quoted mid-line"])
def test_6725_edit_grant_is_empty_for_a_refactor_whose_reason_names_no_case(reason):
    from veri import rejection_reason

    assert rejection_reason.edit_grant(reason, "refactor") == b""


@pytest.mark.parametrize("revised_phase", ["red", "green", "", "diff"], ids=["red", "green", "exhausted", "diff"])
def test_6725_edit_grant_is_empty_outside_a_refactor_though_a_line_names_a_case(revised_phase):
    from veri import rejection_reason

    reason = b"a check was lost\nTEST_CHANGE: tests/test_a.py::test_a\n"

    assert rejection_reason.edit_grant(reason, revised_phase) == b""
