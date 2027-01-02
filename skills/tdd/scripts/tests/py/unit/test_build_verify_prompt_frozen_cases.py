"""In-process cases for veri/build_verify_prompt.py: the diff of an earlier frozen case, its helpers and its fixtures (059.4)."""
import importlib
import importlib.util

import pytest
from build_verify_prompt_support import tracked_tree  # noqa: F401


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def test_green_prompt_carries_the_full_diff_of_an_earlier_frozen_case_the_uncommitted_tree_changes_under_its_own_heading_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes it"
    frozen = "def test_pinned_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    changed = "def test_pinned_5980():\n    data = [1]\n    assert sum(data) == 6\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(changed)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("### Earlier frozen cases this step changed")[2]
    assert (code, "-    data = [1, 2, 3]" in section, "+    data = [1]" in section) == (0, True, True)


def test_green_prompt_prints_no_earlier_frozen_cases_heading_when_the_tree_changes_no_frozen_case_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two adds another"
    frozen = "def test_pinned_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    added = "\n\ndef test_new_5980():\n    assert 1 + 1 == 2\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(frozen + added)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_new_5980"], cwd=tmp_path)

    assert (code, "### Earlier frozen cases this step changed" in out) == (0, False)


def test_refactor_prompt_carries_the_full_diff_of_an_earlier_frozen_case_the_tree_changes_under_its_own_heading_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes it"
    frozen = "def test_pinned_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    changed = "def test_pinned_5980():\n    data = [1]\n    assert sum(data) == 6\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(changed)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "--step-green",
                                                 "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"],
                           cwd=tmp_path)

    section = out.partition("### Earlier frozen cases this step changed")[2]
    assert (code, "-    data = [1, 2, 3]" in section, "+    data = [1]" in section) == (0, True, True)


def test_green_prompt_that_prints_an_earlier_frozen_case_diff_writes_verify_green_frozen_shown_naming_file_case_and_digest_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes it"
    frozen = "def test_pinned_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    changed = "def test_pinned_5980():\n    data = [1]\n    assert sum(data) == 6\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(changed)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    shown = tmp_path / ".tdd" / "verify-green-frozen-shown"
    lines = shown.read_text().splitlines() if shown.exists() else []
    fields = lines[0].replace("\t", " ").split() if lines else []
    assert (code, len(lines), fields) == (0, 1, [suite, "test_pinned_5980", "f8c6263bd5710552f0d068d5eae9eaae5aa197c5c366ad97d78503ac74727295"])


def test_green_prompt_carries_the_diff_of_a_helper_and_a_fixture_an_earlier_frozen_case_uses_when_only_their_text_changes_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes its setup"
    frozen = ("import pytest\n\n\n"
              "@pytest.fixture\ndef rows_5980():\n    return [1, 2, 3]\n\n\n"
              "def _scaled_5980(rows):\n    factor = 10\n    return [row * factor for row in rows]\n\n\n"
              "def test_pinned_5980(rows_5980):\n    data = _scaled_5980(rows_5980)\n    assert len(data) > 0\n")
    changed = frozen.replace("return [1, 2, 3]", "return [1]").replace("factor = 10", "factor = 0")
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(changed)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("### Earlier frozen cases this step changed")[2]
    expected = ("test_pinned_5980", "-    return [1, 2, 3]", "+    return [1]", "-    factor = 10", "+    factor = 0")
    assert (code, [text for text in expected if text not in section]) == (0, [])


def test_green_prompt_carries_the_diff_of_a_conftest_fixture_an_earlier_frozen_case_uses_when_only_conftest_changes_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite, conftest = "tests/test_suite.py", "tests/conftest.py"
    earlier, current = "step one adds a case", "step two reshapes its fixture"
    fixture = "import pytest\n\n\n@pytest.fixture\ndef rows_5980():\n    return [1, 2, 3]\n"
    frozen = "def test_pinned_5980(rows_5980):\n    assert len(rows_5980) > 0\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / conftest).write_text(fixture)
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / conftest).write_text(fixture.replace("return [1, 2, 3]", "return [1]"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("### Earlier frozen cases this step changed")[2]
    expected = ("test_pinned_5980", "-    return [1, 2, 3]", "+    return [1]")
    assert (code, [text for text in expected if text not in section]) == (0, [])


def test_green_prompt_carries_the_diff_of_a_parent_directory_conftest_fixture_an_earlier_frozen_case_uses_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite, conftest = "tests/unit/test_suite.py", "tests/conftest.py"
    earlier, current = "step one adds a case", "step two reshapes its fixture"
    fixture = ("import pytest\n\n\n"
               "@pytest.fixture\ndef rows_5980():\n    factor = 10\n    return [factor, factor * 2]\n")
    frozen = "def test_pinned_5980(rows_5980):\n    assert len(rows_5980) > 0\n"
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / conftest).write_text(fixture)
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / conftest).write_text(fixture.replace("factor = 10", "factor = 0"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    expected = ("test_pinned_5980", "-    factor = 10", "+    factor = 0")
    assert (code, [text for text in expected if text not in section]) == (0, [])


def test_green_prompt_prints_no_earlier_frozen_cases_heading_when_only_a_helper_no_frozen_case_uses_changes_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes an unrelated helper"
    frozen = ("def _used_5980():\n    return [1, 2, 3]\n\n\n"
              "def test_pinned_5980():\n    data = _used_5980()\n    assert sum(data) == 6\n")
    unused = "\n\ndef _unused_5980():\n    factor = 10\n    return factor\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen + unused)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(frozen + unused.replace("factor = 10", "factor = 0"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    assert (code, "### Earlier frozen cases this step changed" in out) == (0, False)


def test_refactor_prompt_carries_the_diff_of_a_helper_and_a_fixture_an_earlier_frozen_case_uses_when_only_their_text_changes_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes its setup"
    frozen = ("import pytest\n\n\n"
              "@pytest.fixture\ndef rows_5980():\n    return [1, 2, 3]\n\n\n"
              "def _scaled_5980(rows):\n    factor = 10\n    return [row * factor for row in rows]\n\n\n"
              "def test_pinned_5980(rows_5980):\n    data = _scaled_5980(rows_5980)\n    assert len(data) > 0\n")
    changed = frozen.replace("return [1, 2, 3]", "return [1]").replace("factor = 10", "factor = 0")
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(changed)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "--step-green",
                                                 "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"],
                           cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    expected = ("test_pinned_5980", "-    return [1, 2, 3]", "+    return [1]", "-    factor = 10", "+    factor = 0")
    assert (code, [text for text in expected if text not in section]) == (0, [])
