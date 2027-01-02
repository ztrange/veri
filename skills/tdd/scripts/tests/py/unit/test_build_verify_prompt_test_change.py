"""In-process cases for the test-change phase of veri/build_verify_prompt.py."""
import importlib
import re

import pytest


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def test_test_change_prompt_fills_its_slot_with_the_locked_body_and_the_body_at_head_and_no_commit_subject_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked = "def test_pinned_6483():\n    total = 6111\n    assert total == 6111\n"
    between, at_head, uncommitted = (locked.replace("6111", n) for n in ("6222", "6333", "6444"))
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("SUBJECT-BASE-6483")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("SUBJECT-LOCKED-6483")
    for subject, body in (("SUBJECT-BETWEEN-6483", between), ("SUBJECT-HEAD-6483", at_head)):
        (tmp_path / suite).write_text(body)
        repo.add("tests")
        repo.commit(subject)
    (tmp_path / suite).write_text(uncommitted)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec),
                                                 suite + "::test_pinned_6483"], cwd=tmp_path)

    section = out.partition("SLOT-BEGIN\n")[2].partition("\nSLOT-END")[0]
    assert (code, locked.rstrip() in section, at_head.rstrip() in section, "SUBJECT-" in out) == (0, True, True, False)


def test_test_change_prompt_holds_one_section_per_id_in_the_order_given_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds three cases"
    locked = "".join(f"def test_{name}_6483():\n    total = {n}\n    assert total\n\n\n"
                     for name, n in (("one", 6111), ("two", 6222), ("three", 6333)))
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("locked")
    (tmp_path / suite).write_text(locked.replace("total = 6", "total = 7"))
    repo.add("tests")
    repo.commit("head")
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")
    ids = [f"{suite}::test_{name}_6483" for name in ("three", "one", "two")]

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec), *ids],
                           cwd=tmp_path)

    section = out.partition("SLOT-BEGIN\n")[2].partition("\nSLOT-END")[0]
    assert (code, re.findall(r"tests/test_suite\.py::\w+|(?<=total = )\d+", section)) == (
        0, [ids[0], "6333", "7333", ids[1], "6111", "7111", ids[2], "6222", "7222"])


def test_test_change_prompt_carries_beside_each_body_the_helpers_it_calls_at_that_bodys_revision_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked, at_head, uncommitted = (
        f"def check_6483(total):\n    assert total == {n}\n\n\n"
        f"def test_pinned_6483():\n    check_6483({n})\n" for n in ("6111", "6333", "6444"))
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("locked")
    (tmp_path / suite).write_text(at_head)
    repo.add("tests")
    repo.commit("head")
    (tmp_path / suite).write_text(uncommitted)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec),
                                                 suite + "::test_pinned_6483"], cwd=tmp_path)

    section = out.partition("SLOT-BEGIN\n")[2].partition("\nSLOT-END")[0]
    before, _, after = section.partition("Body at HEAD:")
    assert (code, [re.findall(r"def check_6483\(total\):\n    assert total == (\d+)", half)
                   for half in (before, after)]) == (0, [["6111"], ["6333"]])


def test_test_change_prompt_exits_2_naming_the_id_no_earlier_steps_frozen_record_holds_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked = "def test_pinned_6483():\n    assert 6111\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("locked")
    (tmp_path / suite).write_text(locked + "\n\ndef test_never_locked_6483():\n    assert 6222\n")
    repo.add("tests")
    repo.commit("head")
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")
    unheld = suite + "::test_never_locked_6483"

    code, _, err = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec),
                                                 suite + "::test_pinned_6483", unheld], cwd=tmp_path)

    assert (code, unheld in err) == (2, True)


def test_test_change_prompt_exits_2_naming_the_id_whose_case_head_does_not_hold_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked = "def test_pinned_6483():\n    assert 6111\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("locked")
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / "tests" / "test_other.py").write_text(locked)
    repo.add("tests")
    repo.commit("head")
    (tmp_path / suite).write_text(locked)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")
    gone = suite + "::test_pinned_6483"

    code, _, err = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec), gone],
                           cwd=tmp_path)

    assert (code, gone in err) == (2, True)


def test_test_change_prompt_carries_the_locked_body_of_a_deleted_case_and_says_head_holds_no_such_case_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked = "def test_pinned_6483():\n    assert 6111\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("locked")
    (tmp_path / suite).write_text("# base\n")
    repo.add("tests")
    repo.commit("head")
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec),
                                                 suite + "::test_pinned_6483"], cwd=tmp_path)

    section = out.partition("SLOT-BEGIN\n")[2].partition("\nSLOT-END")[0]
    assert (code, locked.rstrip() in section, "HEAD holds no such case" in section) == (0, True, True)


def test_test_change_prompt_carries_a_go_cases_helpers_from_its_sibling_test_files_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite, sibling = "total_test.go", "helpers_test.go"
    earlier = "step one adds a case"
    helper = ("package total\n\nfunc check6483(t *testing.T, total int) {\n\tif total != %s {\n"
              "\t\tt.Fatal(total)\n\t}\n}\n")
    case = "package total\n\nfunc TestPinned6483(t *testing.T) {\n\tcheck6483(t, %s)\n}\n"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("package total\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add(suite)
    repo.commit("base")
    (tmp_path / suite).write_text(case % "6111")
    (tmp_path / sibling).write_text(helper % "6111")
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add(suite, sibling, ".tdd")
    repo.commit("locked")
    (tmp_path / suite).write_text(case % "6333")
    (tmp_path / sibling).write_text(helper % "6333")
    repo.add(suite, sibling)
    repo.commit("head")
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec),
                                                 suite + "::TestPinned6483"], cwd=tmp_path)

    section = out.partition("SLOT-BEGIN\n")[2].partition("\nSLOT-END")[0]
    before, _, after = section.partition("Body at HEAD:")
    assert (code, [re.findall(r"if total != (\d+)", half) for half in (before, after)]) == (0, [["6111"], ["6333"]])


def test_test_change_prompt_carries_a_moved_cases_helpers_from_the_file_it_moved_to_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite, moved = "tests/test_suite.py", "tests/test_moved.py"
    earlier = "step one adds a case"
    locked, at_head = (f"def check_6483(total):\n    assert total == {n}\n\n\n"
                       f"def test_pinned_6483():\n    check_6483({n})\n" for n in ("6111", "6333"))
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("locked")
    (tmp_path / suite).unlink()
    (tmp_path / moved).write_text(at_head)
    repo.add("tests")
    repo.commit("move the case", all=True)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec),
                                                 suite + "::test_pinned_6483"], cwd=tmp_path)

    section = out.partition("SLOT-BEGIN\n")[2].partition("\nSLOT-END")[0]
    before, _, after = section.partition("Body at HEAD:")
    assert (code, [re.findall(r"def check_6483\(total\):\n    assert total == (\d+)", half)
                   for half in (before, after)]) == (0, [["6111"], ["6333"]])


def test_test_change_prompt_takes_heads_locked_body_ahead_of_a_rebased_from_shas_6484(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    case_history = importlib.import_module("case_history")
    prompts = tmp_path / "prompts-6484"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    pre_rebase, on_head, at_tip = (f"def check_6484():\n    assert {n}\n\n\ndef test_pinned_6484():\n    check_6484()\n"
                                   for n in ("6222", "6111", "6333"))
    env = {"VERI_ISSUE": "12"}
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    base = repo.commit("base")
    (tmp_path / suite).write_text(pre_rebase)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], env=env, cwd=tmp_path)
    repo.add("tests")
    sha = repo.commit("locked, before the rebase")
    repo.checkout(base)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    (tmp_path / ".tdd" / "issue-12-rebased-from").write_text(sha + "\n")
    for subject, text in (("locked", on_head), ("tip", at_tip)):
        (tmp_path / suite).write_text(text)
        repo.add("tests")
        repo.commit(subject)
    monkeypatch.setattr(case_history, "revisions_of", lambda tip, path: [tip])
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec),
                                                 suite + "::test_pinned_6484"], env=env, cwd=tmp_path)

    locked = out.partition("Locked body:")[2].partition("Body at HEAD:")[0]
    assert (code, re.findall(r"def check_6484\(\):\n    assert (\d+)", locked)) == (0, ["6111"])


def test_test_change_prompt_exits_2_naming_the_id_whose_locked_body_no_revision_holds_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked = "def test_pinned_6483():\n    assert 6111\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    (tmp_path / suite).write_text(locked.replace("6111", "6222"))
    repo.add("tests", ".tdd")
    repo.commit("head")
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")
    lost = suite + "::test_pinned_6483"

    code, _, err = run_cli(build_verify_prompt, ["--branch-base", "0123abc", "test-change", str(spec), lost],
                           cwd=tmp_path)

    assert (code, lost in err) == (2, True)


def test_test_change_prompt_exits_2_when_given_a_step_6483(
        tmp_path, monkeypatch, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked = "def test_pinned_6483():\n    assert 6111\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n" % earlier)
    repo.add("tests", ".tdd")
    repo.commit("locked")
    (tmp_path / suite).write_text(locked.replace("6111", "6222"))
    repo.add("tests")
    repo.commit("head")
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", "STEP-TEXT-6483", "--branch-base", "0123abc",
                                                 "test-change", str(spec), suite + "::test_pinned_6483"],
                           cwd=tmp_path)

    assert (code, out) == (2, "")
