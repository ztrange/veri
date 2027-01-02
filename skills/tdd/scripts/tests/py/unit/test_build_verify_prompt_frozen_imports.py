"""In-process cases for veri/build_verify_prompt.py: an earlier frozen case's imported helpers (059.4)."""
import importlib
import importlib.util

import pytest
from build_verify_prompt_support import tracked_tree  # noqa: F401


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def test_green_prompt_carries_the_diff_of_an_imported_helper_module_helper_an_earlier_frozen_case_uses_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite, module = "tests/test_suite.py", "tests/helpers_5980.py"
    earlier, current = "step one adds a case", "step two reshapes its imported setup"
    helper = "def scaled_5980():\n    factor = 10\n    return [row * factor for row in [1, 2, 3]]\n"
    frozen = ("from helpers_5980 import scaled_5980\n\n\n"
              "def test_pinned_5980():\n    data = scaled_5980()\n    assert len(data) > 0\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / module).write_text(helper)
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / module).write_text(helper.replace("factor = 10", "factor = 0"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    expected = ("test_pinned_5980", "def scaled_5980():", "-    factor = 10", "+    factor = 0")
    assert (code, [text for text in expected if text not in section]) == (0, [])


def test_green_prompt_prints_no_earlier_frozen_cases_heading_when_only_an_imported_production_function_changes_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite, module = "tests/test_suite.py", "app_5980.py"
    earlier, current = "step one adds a case", "step two changes the code it calls"
    production = "def total_5980():\n    factor = 10\n    return factor * 6\n"
    frozen = ("from app_5980 import total_5980\n\n\n"
              "def test_pinned_5980():\n    data = total_5980()\n    assert data >= 0\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / module).write_text(production)
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests", module)
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / module).write_text(production.replace("factor = 10", "factor = 0"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    assert (code, "### Earlier frozen cases this step changed" in out) == (0, False)


def test_green_prompt_carries_the_diff_of_a_dotted_imported_helper_a_frozen_case_reaches_through_its_own_helper_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite, module = "tests/test_suite.py", "tests/helpers_5980.py"
    earlier, current = "step one adds a case", "step two reshapes its imported setup"
    helper = "def scaled_5980():\n    factor = 10\n    return [row * factor for row in [1, 2, 3]]\n"
    frozen = ("from tests.helpers_5980 import scaled_5980\n\n\n"
              "def _rows_5980():\n    return scaled_5980()\n\n\n"
              "def test_pinned_5980():\n    data = _rows_5980()\n    assert len(data) > 0\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / module).write_text(helper)
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / module).write_text(helper.replace("factor = 10", "factor = 0"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    expected = ("test_pinned_5980", "def scaled_5980():", "-    factor = 10", "+    factor = 0")
    assert (code, [text for text in expected if text not in section]) == (0, [])


@pytest.mark.parametrize("imports, call", [
    ("import helpers_5980", "helpers_5980.scaled_5980()"),
    ("from . import helpers_5980", "helpers_5980.scaled_5980()"),
    ("from .helpers_5980 import scaled_5980", "scaled_5980()"),
], ids=["import_module", "from_dot_import_module", "from_dot_module_import_name"])
def test_green_prompt_carries_the_diff_of_a_helper_module_helper_reached_through_each_import_form_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, imports, call):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite, module = "tests/test_suite.py", "tests/helpers_5980.py"
    earlier, current = "step one adds a case", "step two reshapes its imported setup"
    helper = "def scaled_5980():\n    factor = 10\n    return [row * factor for row in [1, 2, 3]]\n"
    frozen = ("%s\n\n\n"
              "def test_pinned_5980():\n    data = %s\n    assert len(data) > 0\n" % (imports, call))
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / module).write_text(helper)
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / module).write_text(helper.replace("factor = 10", "factor = 0"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    expected = ("test_pinned_5980", "def scaled_5980():", "-    factor = 10", "+    factor = 0")
    assert (code, [text for text in expected if text not in section]) == (0, [])


@pytest.mark.parametrize("suite, imports, call", [
    ("tests/test_suite.py", "import other_5980, helpers_5980", "helpers_5980.scaled_5980()"),
    ("tests/test_suite.py", "from . import other_5980, helpers_5980", "helpers_5980.scaled_5980()"),
    ("tests/test_suite.py", "from . import (\n    other_5980,\n    helpers_5980,\n)", "helpers_5980.scaled_5980()"),
    ("tests/unit/test_suite.py", "from ..helpers_5980 import scaled_5980", "scaled_5980()"),
], ids=["import_second_module", "from_dot_import_second_module", "from_dot_import_parenthesized", "two_dots"])
def test_green_prompt_carries_the_diff_of_a_helper_module_helper_whatever_import_statement_names_the_module_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, suite, imports, call):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    module = "tests/helpers_5980.py"
    earlier, current = "step one adds a case", "step two reshapes its imported setup"
    helper = "def scaled_5980():\n    factor = 10\n    return [row * factor for row in [1, 2, 3]]\n"
    frozen = ("%s\n\n\n"
              "def test_pinned_5980():\n    data = %s\n    assert len(data) > 0\n" % (imports, call))
    (tmp_path / suite).parent.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("# base\n")
    (tmp_path / module).write_text(helper)
    (tmp_path / "tests" / "other_5980.py").write_text("OTHER = 1\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / module).write_text(helper.replace("factor = 10", "factor = 0"))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_pinned_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    expected = ("test_pinned_5980", "def scaled_5980():", "-    factor = 10", "+    factor = 0")
    assert (code, [text for text in expected if text not in section]) == (0, [])
