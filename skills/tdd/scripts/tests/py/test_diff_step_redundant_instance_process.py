"""Cases for diff-step.sh on a ⟦redundant-case⟧ removal step of a parametrized test's instances (PRD 060.5, #6105) that start a real process."""
import ast
import importlib
import os
import re
import subprocess

import pytest

import repo_builder
from diff_step_redundant_process_support import PATCH, STAYS, SUITE, removal_repo


def tree_state(wt):
    """(SUITE's text, HEAD sha, tracked changes) of <wt>."""
    status = subprocess.run(["git", "-C", str(wt), "status", "--porcelain", "--untracked-files=no"],
                            capture_output=True, text=True, check=True)
    return (wt / SUITE).read_text(), repo_builder.git(wt, "rev-parse", "HEAD"), status.stdout.strip()


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_an_unproven_instance_of_a_parametrized_test_is_put_back_without_its_proven_sibling(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    test = SUITE + "::test_adds_value"
    proven, unproven, kept = test + "[1]", test + "[2]", test + "[3]"
    suite = ("import pytest\n" + STAYS + '\n\n@pytest.mark.parametrize("value", [1, 2, 3])\n'
             "def test_adds_value(value):\n    assert add(value, 0) == value\n")
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add zero; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (proven, kept, unproven, kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, kept, patch) for deleted, patch in
        [(proven, PATCH), (unproven, ".tdd/redundant-2.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two instances")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if unproven in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: suite.replace("[1, 2, 3]", "[3]")})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    values = [ast.literal_eval(decorator.args[1]) for node in ast.parse(text).body
              if isinstance(node, ast.FunctionDef) and node.name == "test_adds_value"
              for decorator in node.decorator_list]
    assert ["%s[%s]" % (test, value) for found in values for value in found] == [unproven, kept]

    def outside_the_values(source):
        return re.sub(r'(parametrize\("value", )\[[^\]]*\]', r"\1[]", source)

    assert outside_the_values(text) == outside_the_values(suite)
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_proven_parametrized_instance_stays_deleted_when_an_unproven_case_of_another_file_is_restored(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    test = SUITE + "::test_adds_value"
    proven, proven_kept = test + "[1]", test + "[2]"
    other, other_patch = "tests/test_more.py", ".tdd/redundant-2.patch"
    unproven, unproven_kept = other + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    suite = ("import pytest\n" + STAYS + '\n\n@pytest.mark.parametrize("value", [1, 2])\n'
             "def test_adds_value(value):\n    assert add(value, 0) == value\n")
    deleted_suite = suite.replace("[1, 2]", "[2]")
    other_stays = "def test_nothing():\n    pass\n"
    other_redundant = "\n\ndef test_adds_once_more():\n    pass\n"
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (proven, proven_kept, unproven, unproven_kept))
    report = "SUITE: make unit 2 passed\nREMOVED: %s | %s | %s | %s\nREMOVED: %s | %s | %s | %s\n" % (
        SUITE, proven, proven_kept, PATCH, other, unproven, unproven_kept, other_patch)
    wt, base = removal_repo(tmp_path, **{SUITE: suite, other: other_stays + other_redundant})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if unproven in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: deleted_suite, other: other_stays})
        if script == "step-tick.sh":
            left["at_tick"] = ((wt / SUITE).read_text(), (wt / other).read_text(), tree_state(wt)[2])
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert left["at_tick"] == (deleted_suite, other_stays + other_redundant, "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("argnames,entries,ids,instances", [
    ("value", ["1", "2", "3"], ["one", "two", "three"], ["one", "two", "three"]),
    ("value", ['pytest.param(%d, id="%s")' % pair for pair in [(1, "one"), (2, "two"), (3, "three")]], None,
     ["one", "two", "three"]),
    ("value,zero", ["(1, 0)", "(2, 0)", "(3, 0)"], None, ["1-0", "2-0", "3-0"]),
    ("value", ["-1", "2", "3"], None, ["-1", "2", "3"]),
], ids=["ids-list", "pytest-param-id", "tuple-of-values", "negative-number"])
def test_6105_a_proven_instance_of_any_id_form_stays_deleted_when_its_unproven_sibling_is_put_back(
        argnames, entries, ids, instances, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, unproven, kept = ["%s::test_adds_value[%s]" % (SUITE, instance) for instance in instances]

    def suite_of(first):
        listed = ", ".join(entries[index] for index in first)
        named = "" if ids is None else ", ids=[%s]" % ", ".join('"%s"' % ids[index] for index in first)
        return ('import pytest\n%s\n\n@pytest.mark.parametrize("%s", [%s]%s)\ndef test_adds_value(%s):\n'
                "    assert add(value, 0) == value\n" % (STAYS, argnames, listed, named, argnames.replace(",", ", ")))

    suite = suite_of([0, 1, 2])
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add zero; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (proven, kept, unproven, kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, kept, patch) for deleted, patch in
        [(proven, PATCH), (unproven, ".tdd/redundant-2.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two instances")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if unproven in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: suite_of([2])})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(suite_of([1, 2])))
    assert changes == ""
