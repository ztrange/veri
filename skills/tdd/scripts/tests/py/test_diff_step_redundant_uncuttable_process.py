"""Cases for diff-step.sh on a ⟦redundant-case⟧ removal step whose parametrized instance cannot be singled out (PRD 060.5, #6105) that start a real process."""
import ast
import importlib
import os
import subprocess

import pytest

import repo_builder
from diff_step_redundant_process_support import DELETED, KEPT, PATCH, REDUNDANT, STAYS, SUITE, removal_repo


def tree_state(wt):
    """(SUITE's text, HEAD sha, tracked changes) of <wt>."""
    status = subprocess.run(["git", "-C", str(wt), "status", "--porcelain", "--untracked-files=no"],
                            capture_output=True, text=True, check=True)
    return (wt / SUITE).read_text(), repo_builder.git(wt, "rev-parse", "HEAD"), status.stdout.strip()


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("declared,decorators,thinned,instance,kept_instance", [
    ("VALUES = [1, 2, 3]\n", '@pytest.mark.parametrize("value", VALUES)\ndef test_adds_value(value):\n',
     ("[1, 2, 3]", "[2, 3]"), "1", "3"),
    ("", '@pytest.mark.parametrize("zero", [0])\n@pytest.mark.parametrize("value", [1, 2, 3])\n'
     "def test_adds_value(value, zero):\n", ("[1, 2, 3]", "[2, 3]"), "1-0", "3-0"),
], ids=["value-list-is-a-name", "stacked-parametrize"])
def test_6105_a_proven_instance_the_decorator_cannot_single_out_is_put_back_with_its_unproven_neighbour(
        declared, decorators, thinned, instance, kept_instance, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    test = SUITE + "::test_adds_value"
    inseparable, kept = "%s[%s]" % (test, instance), "%s[%s]" % (test, kept_instance)
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    parametrized = "\n\n" + declared + decorators + "    assert add(value, 0) == value\n"
    suite = "import pytest\n" + STAYS + REDUNDANT + proven_redundant + parametrized
    deleted_suite = "import pytest\n" + STAYS + parametrized.replace(*thinned)
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: deleted_suite})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse("import pytest\n" + STAYS + REDUNDANT + parametrized))
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parametrized,thinned,instance,kept_instance", [
    ('@pytest.mark.parametrize("value", [1, 2, 3], ids=str)\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 2, 3]", "[2, 3]"), "test_adds_value[1]", "test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [1, 2, 3])\nclass TestAdds:\n    def test_adds_value(self, value):\n'
     "        assert add(value, 0) == value\n", ("[1, 2, 3]", "[2, 3]"),
     "TestAdds::test_adds_value[1]", "TestAdds::test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [pytest.param(1), pytest.param(2), pytest.param(3)])\n'
     "def test_adds_value(value):\n    assert add(value, 0) == value\n", ("pytest.param(1), ", ""),
     "test_adds_value[1]", "test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [[1], [2], [3]])\ndef test_adds_value(value):\n'
     "    assert add(value, []) == value\n", ("[[1], ", "["), "test_adds_value[value0]", "test_adds_value[value2]"),
    ('@pytest.mark.parametrize("value", [1, 1, 2])\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 1, 2]", "[1, 2]"), "test_adds_value[1_0]", "test_adds_value[2]"),
], ids=["ids-function", "class-parametrize", "pytest-param-without-id", "non-literal-value", "equal-values"])
def test_6105_a_proven_instance_of_any_other_uncuttable_form_is_put_back_with_no_bail(
        parametrized, thinned, instance, kept_instance, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    inseparable, kept = "%s::%s" % (SUITE, instance), "%s::%s" % (SUITE, kept_instance)
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    head, parametrized = "import pytest\n" + STAYS, "\n\n" + parametrized
    suite = head + REDUNDANT + proven_redundant + parametrized
    deleted_suite = head + parametrized.replace(*thinned)
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: deleted_suite})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(head + REDUNDANT + parametrized))
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_proven_instance_whose_value_list_is_passed_by_keyword_is_put_back_beside_a_proven_deletion(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    inseparable, kept = SUITE + "::test_adds_value[1]", SUITE + "::test_adds_value[2]"
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    head = "import pytest\n" + STAYS
    parametrized = ('\n\n@pytest.mark.parametrize("value", argvalues=[1, 2])\n'
                    "def test_adds_value(value):\n    assert add(value, 0) == value\n")
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: head + REDUNDANT + proven_redundant + parametrized})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: head + parametrized.replace("[1, 2]", "[2]")})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert text == head + REDUNDANT + parametrized
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parametrized,thinned,instance,kept_instance", [
    ('@pytest.mark.parametrize("value", [pytest.param(1), pytest.param(2), pytest.param(3)])\n'
     "def test_adds_value(value):\n    assert add(value, 0) == value\n", ("pytest.param(1), ", ""),
     "test_adds_value[1]", "test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [[1], [2], [3]])\ndef test_adds_value(value):\n'
     "    assert add(value, []) == value\n", ("[[1], ", "["), "test_adds_value[value0]", "test_adds_value[value2]"),
    ('@pytest.mark.parametrize("value", [1, 1, 2])\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 1, 2]", "[1, 2]"), "test_adds_value[1_0]", "test_adds_value[2]"),
], ids=["pytest-param-without-id", "non-literal-value", "equal-values"])
def test_6105_a_removal_step_whose_only_proven_instance_cannot_be_singled_out_is_ticked_with_nothing_deleted(
        parametrized, thinned, instance, kept_instance, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    inseparable, kept = "%s::%s" % (SUITE, instance), "%s::%s" % (SUITE, kept_instance)
    head, parametrized = "import pytest\n" + STAYS, "\n\n" + parametrized
    suite = head + REDUNDANT + parametrized
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    base = repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: head + parametrized.replace(*thinned)})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert left["at_tick"] == (suite, base, "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parametrized,thinned,test", [
    ('@pytest.mark.parametrize("value", [1, 2, 3])\nclass TestAdds:\n    def test_adds_value(self, value):\n'
     "        assert add(value, 0) == value\n", ("[1, 2, 3]", "[3]"), "TestAdds::test_adds_value"),
    ('VALUES = [1, 2, 3]\n@pytest.mark.parametrize("value", VALUES)\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 2, 3]\n", "[3]\n"), "test_adds_value"),
], ids=["class-parametrize", "value-list-is-a-name"])
def test_6105_two_unproven_instances_that_cannot_be_singled_out_are_both_put_back_beside_a_proven_deletion(
        parametrized, thinned, test, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    first, second, kept = ["%s::%s[%d]" % (SUITE, test, value) for value in (1, 2, 3)]
    head, parametrized = "import pytest\n" + STAYS, "\n\n" + parametrized
    suite = head + REDUNDANT + parametrized
    deleted_suite = head + parametrized.replace(*thinned)
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add zero; %s, covered by kept %s: both add two numbers; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (first, kept, second, kept, DELETED, KEPT))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(first, kept, PATCH), (second, kept, ".tdd/redundant-2.patch"),
         (DELETED, KEPT, ".tdd/redundant-3.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (0 if DELETED in table.read() else 1), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                                      **{SUITE: deleted_suite})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, head_sha, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(head + parametrized))
    assert changes == ""
    assert repo_builder.git(wt, "merge-base", left["sha"], head_sha) == left["sha"]


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_proven_instance_whose_id_two_entries_match_is_put_back_beside_a_proven_deletion(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    ambiguous, kept = SUITE + "::test_is_set[x]", SUITE + "::test_is_set[1]"
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    head = "import pytest\n" + STAYS
    parametrized = ('\n\nx = 5\n\n\n@pytest.mark.parametrize("value", [x, "x", 1])\n'
                    "def test_is_set(value):\n    assert value\n")
    step = ("delete the redundant cases %s, covered by kept %s: both read a set value; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (ambiguous, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(ambiguous, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: head + REDUNDANT + proven_redundant + parametrized})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: head + parametrized.replace('[x, "x", 1]', "[x, 1]")})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.unparse(ast.parse(text)) == ast.unparse(ast.parse(head + REDUNDANT + parametrized))
    assert changes == ""
