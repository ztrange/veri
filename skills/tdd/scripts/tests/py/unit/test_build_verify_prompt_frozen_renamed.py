"""In-process cases for veri/build_verify_prompt.py: an earlier frozen case the tree deletes or renames (059.4)."""
import importlib
import importlib.util

import pytest
from build_verify_prompt_support import tracked_tree  # noqa: F401


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def test_green_prompt_names_a_deleted_earlier_frozen_case_as_deleted_and_prints_its_frozen_body_as_removed_lines_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    kept_file, gone_file = "tests/test_suite.py", "tests/test_gone.py"
    earlier, current = "step one adds two cases", "step two drops them"
    cut = "def test_cut_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    gone = "def test_gone_5980():\n    word = 'abc'\n    assert word.upper() == 'ABC'\n"
    added = "def test_new_5980():\n    assert 1 + 1 == 2\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / kept_file).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / kept_file).write_text(cut)
    (tmp_path / gone_file).write_text(gone)
    run_cli(tests_frozen, ["record", "--step", earlier, kept_file, gone_file], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / kept_file).write_text(added)
    (tmp_path / gone_file).unlink()
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec),
                                                 kept_file, "test_new_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    named = [name for name in ("test_cut_5980", "test_gone_5980")
             if any(name in line and "deleted" in line.lower() for line in section.splitlines())]
    missing = ["-" + line for line in (cut + gone).splitlines() if "-" + line not in section.splitlines()]
    assert (code, named, missing) == (0, ["test_cut_5980", "test_gone_5980"], [])


def test_green_prompt_names_old_and_new_name_and_the_full_diff_of_a_renamed_earlier_frozen_case_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two renames it"
    frozen = "def test_old_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    renamed = "def test_new_5980():\n    data = [3, 3]\n    assert sum(data) == 6\n"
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
    (tmp_path / suite).write_text(renamed)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "green", str(spec), suite,
                                                 "test_new_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    named = [name for name in ("test_old_5980", "test_new_5980")
             if any(line.startswith("#### ") and name in line for line in section.splitlines())]
    wanted = ["-def test_old_5980():", "+def test_new_5980():", "-    data = [1, 2, 3]", "+    data = [3, 3]",
              "     assert sum(data) == 6"]
    missing = [line for line in wanted if line not in section.splitlines()]
    assert (code, named, missing) == (0, ["test_old_5980", "test_new_5980"], [])


def test_green_prompt_carries_the_helper_and_fixture_diff_beside_the_body_diff_of_a_renamed_earlier_frozen_case_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two renames it and reshapes its setup"
    frozen = ("import pytest\n\n\n"
              "@pytest.fixture\ndef rows_5980():\n    return [1, 2, 3]\n\n\n"
              "def _scaled_5980(rows):\n    factor = 10\n    return [row * factor for row in rows]\n\n\n"
              "def test_old_5980(rows_5980):\n    data = _scaled_5980(rows_5980)\n    assert len(data) > 0\n")
    changed = (frozen.replace("test_old_5980", "test_new_5980")
               .replace("return [1, 2, 3]", "return [1]").replace("factor = 10", "factor = 0"))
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
                                                 "test_new_5980"], cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    wanted = ["-def test_old_5980(rows_5980):", "+def test_new_5980(rows_5980):",
              "-    return [1, 2, 3]", "+    return [1]", "-    factor = 10", "+    factor = 0"]
    missing = [line for line in wanted if line not in section.splitlines()]
    assert (code, missing) == (0, [])


def test_refactor_prompt_names_a_deleted_earlier_frozen_case_as_deleted_and_prints_its_frozen_body_as_removed_lines_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    kept_file, gone_file = "tests/test_suite.py", "tests/test_gone.py"
    earlier, current = "step one adds two cases", "step two drops them"
    cut = "def test_cut_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    gone = "def test_gone_5980():\n    word = 'abc'\n    assert word.upper() == 'ABC'\n"
    added = "def test_new_5980():\n    assert 1 + 1 == 2\n"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / kept_file).write_text("# base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / kept_file).write_text(cut)
    (tmp_path / gone_file).write_text(gone)
    run_cli(tests_frozen, ["record", "--step", earlier, kept_file, gone_file], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / kept_file).write_text(added)
    (tmp_path / gone_file).unlink()
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "--step-green",
                                                 "1a2b3c4d5e6f", "refactor", str(spec), kept_file, "6f5e4d3c2b1a"],
                           cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    named = [name for name in ("test_cut_5980", "test_gone_5980")
             if any(name in line and "deleted" in line.lower() for line in section.splitlines())]
    missing = ["-" + line for line in (cut + gone).splitlines() if "-" + line not in section.splitlines()]
    assert (code, named, missing) == (0, ["test_cut_5980", "test_gone_5980"], [])


def test_refactor_prompt_names_old_and_new_name_and_the_full_diff_of_a_renamed_earlier_frozen_case_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two renames it"
    frozen = "def test_old_5980():\n    data = [1, 2, 3]\n    assert sum(data) == 6\n"
    renamed = "def test_new_5980():\n    data = [3, 3]\n    assert sum(data) == 6\n"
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
    (tmp_path / suite).write_text(renamed)
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", "--step-green",
                                                 "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"],
                           cwd=tmp_path)

    section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
    named = [name for name in ("test_old_5980", "test_new_5980")
             if any(line.startswith("#### ") and name in line for line in section.splitlines())]
    wanted = ["-def test_old_5980():", "+def test_new_5980():", "-    data = [1, 2, 3]", "+    data = [3, 3]",
              "     assert sum(data) == 6"]
    missing = [line for line in wanted if line not in section.splitlines()]
    assert (code, named, missing) == (0, ["test_old_5980", "test_new_5980"], [])
