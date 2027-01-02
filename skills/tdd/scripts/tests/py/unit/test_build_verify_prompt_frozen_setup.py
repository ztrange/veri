"""In-process cases for veri/build_verify_prompt.py: an earlier frozen case's setup outside its body, JS and TS included (059.4)."""
import importlib
import importlib.util

import pytest
from build_verify_prompt_support import tracked_tree  # noqa: F401


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


@pytest.mark.parametrize("frozen, old, new", [
    ("import os\n\nimport pytest\n\n\n"
     "@pytest.fixture(autouse=True)\ndef _seed_5980(monkeypatch):\n    monkeypatch.setenv(\"ROWS_5980\", \"123\")\n\n\n"
     "def test_pinned_5980():\n    data = os.environ[\"ROWS_5980\"]\n    assert len(data) > 0\n",
     "    monkeypatch.setenv(\"ROWS_5980\", \"123\")", "    monkeypatch.setenv(\"ROWS_5980\", \"1\")"),
    ("class TestRows5980:\n    def setup_method(self):\n        self.rows = [1, 2, 3]\n\n"
     "    def test_pinned_5980(self):\n        assert len(self.rows) > 0\n",
     "        self.rows = [1, 2, 3]", "        self.rows = [1]"),
    ("import pytest\n\n\n"
     "@pytest.fixture(params=[1, 2, 3])\ndef rows_5980(request):\n    return request.param\n\n\n"
     "def test_pinned_5980(rows_5980):\n    assert rows_5980 > 0\n",
     "@pytest.fixture(params=[1, 2, 3])", "@pytest.fixture(params=[1])"),
    ("ROWS_5980 = [1, 2, 3]\n\n\n"
     "def test_pinned_5980():\n    assert len(ROWS_5980) > 0\n",
     "ROWS_5980 = [1, 2, 3]", "ROWS_5980 = [1]"),
], ids=["autouse_fixture", "setup_method", "fixture_decorator", "module_level_value"])
def test_green_and_refactor_prompts_carry_an_earlier_frozen_cases_setup_change_made_outside_its_body_and_named_helpers_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, frozen, old, new):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes its setup"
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
    (tmp_path / suite).write_text(frozen.replace(old, new))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    results = []
    for argv in (["green", str(spec), suite, "test_pinned_5980"],
                 ["--step-green", "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"]):
        code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", *argv], cwd=tmp_path)
        section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
        results.append((code, [line for line in ("-" + old, "+" + new) if line not in section.splitlines()]))

    assert results == [(0, []), (0, [])]


@pytest.mark.parametrize("frozen, old, new, carried", [
    ("ROWS_5980: list = [1, 2, 3]\n\n\n"
     "def test_pinned_5980():\n    assert len(ROWS_5980) > 0\n",
     "ROWS_5980: list = [1, 2, 3]", "ROWS_5980: list = [1]", True),
    ("ROWS_5980 = [1, 2, 3]\nROWS_5980 += [4]\n\n\n"
     "def test_pinned_5980():\n    assert len(ROWS_5980) > 0\n",
     "ROWS_5980 += [4]", "ROWS_5980 += []", True),
    ("import os\n\nimport pytest\n\n\n"
     "@pytest.fixture(autouse=True)\nasync def _seed_5980(monkeypatch):\n    monkeypatch.setenv(\"ROWS_5980\", \"123\")\n\n\n"
     "def test_pinned_5980():\n    data = os.environ[\"ROWS_5980\"]\n    assert len(data) > 0\n",
     "    monkeypatch.setenv(\"ROWS_5980\", \"123\")", "    monkeypatch.setenv(\"ROWS_5980\", \"1\")", True),
    ("class TestRows5980:\n    async def setup_method(self):\n        self.rows = [1, 2, 3]\n\n"
     "    def test_pinned_5980(self):\n        assert len(self.rows) > 0\n",
     "        self.rows = [1, 2, 3]", "        self.rows = [1]", True),
    ("UNREAD_5980 = [1, 2, 3]\n\n\n"
     "def test_pinned_5980():\n    assert 1 + 1 == 2\n",
     "UNREAD_5980 = [1, 2, 3]", "UNREAD_5980 = [1]", False),
    ("import pytest\n\n\n"
     "@pytest.fixture\ndef unread_5980():\n    return [1, 2, 3]\n\n\n"
     "def test_pinned_5980():\n    assert 1 + 1 == 2\n",
     "    return [1, 2, 3]", "    return [1]", False),
], ids=["annotated_value", "augmented_value", "async_autouse_fixture", "async_setup_method",
        "unread_module_value", "unrequested_fixture"])
def test_green_and_refactor_prompts_carry_an_earlier_frozen_cases_annotated_augmented_or_async_setup_change_and_only_what_it_depends_on_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, frozen, old, new, carried):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes its setup"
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
    (tmp_path / suite).write_text(frozen.replace(old, new))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    wanted = ["-" + old, "+" + new] if carried else []
    results = []
    for argv in (["green", str(spec), suite, "test_pinned_5980"],
                 ["--step-green", "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"]):
        code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", *argv], cwd=tmp_path)
        section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
        results.append((code, "\n### Earlier frozen cases this step changed\n" in out,
                        [line for line in wanted if line not in section.splitlines()]))

    assert results == [(0, carried, []), (0, carried, [])]


_APPENDED_5980 = "ROWS_5980 = []\nROWS_5980.append(123)\n"


@pytest.mark.parametrize("frozen, old, new", [
    (_APPENDED_5980 + "\n\n"
     "def test_pinned_5980():\n    assert len(ROWS_5980) > 0\n",
     "ROWS_5980.append(123)", "ROWS_5980.append(1)"),
    ("ROWS_5980 = []\nROWS_5980.extend([1, 2, 3])\n\n\n"
     "def test_pinned_5980():\n    assert len(ROWS_5980) > 0\n",
     "ROWS_5980.extend([1, 2, 3])", "ROWS_5980.extend([1])"),
    ("import os\n\nif os.sep:\n    ROWS_5980 = [1, 2, 3]\n\n\n"
     "def test_pinned_5980():\n    assert len(ROWS_5980) > 0\n",
     "    ROWS_5980 = [1, 2, 3]", "    ROWS_5980 = [1]"),
    ("import pytest\n\n" + _APPENDED_5980 + "\n\n"
     "@pytest.fixture\ndef inner_5980():\n    return ROWS_5980\n\n\n"
     "@pytest.fixture\ndef outer_5980(inner_5980):\n    return inner_5980\n\n\n"
     "def test_pinned_5980(outer_5980):\n    assert len(outer_5980) > 0\n",
     "ROWS_5980.append(123)", "ROWS_5980.append(1)"),
    (_APPENDED_5980 + "\n\n"
     "def rows_5980():\n    return ROWS_5980\n\n\n"
     "def test_pinned_5980():\n    assert len(rows_5980()) > 0\n",
     "ROWS_5980.append(123)", "ROWS_5980.append(1)"),
    (_APPENDED_5980 + "\n\n"
     "class TestRows5980:\n    def setup_method(self):\n        self.rows = ROWS_5980\n\n"
     "    def test_pinned_5980(self):\n        assert len(self.rows) > 0\n",
     "ROWS_5980.append(123)", "ROWS_5980.append(1)"),
    (_APPENDED_5980 + "TOTAL_5980 = sum(ROWS_5980)\n\n\n"
     "def test_pinned_5980():\n    assert TOTAL_5980 > 0\n",
     "ROWS_5980.append(123)", "ROWS_5980.append(1)"),
    ("import os\n\nimport pytest\n\n" + _APPENDED_5980 +
     "pytestmark = pytest.mark.usefixtures(\"seed_5980\")\n\n\n"
     "@pytest.fixture\ndef seed_5980(monkeypatch):\n    monkeypatch.setenv(\"ROWS_5980\", str(ROWS_5980))\n\n\n"
     "def test_pinned_5980():\n    assert os.environ[\"ROWS_5980\"]\n",
     "ROWS_5980.append(123)", "ROWS_5980.append(1)"),
], ids=["append", "extend", "if_assignment", "through_fixture", "through_helper", "through_setup_method",
        "through_module_value", "through_pytestmark"])
def test_green_and_refactor_prompts_carry_an_earlier_frozen_cases_setup_change_made_by_a_module_statement_that_is_no_top_level_assignment_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, frozen, old, new):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes its setup"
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
    (tmp_path / suite).write_text(frozen.replace(old, new))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    results = []
    for argv in (["green", str(spec), suite, "test_pinned_5980"],
                 ["--step-green", "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"]):
        code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", *argv], cwd=tmp_path)
        section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
        results.append((code, [line for line in ("-" + old, "+" + new) if line not in section.splitlines()]))

    assert results == [(0, []), (0, [])]


@pytest.mark.parametrize("block", [
    "if sys:\n    pytestmark = pytest.mark.usefixtures(\"seed\")\n",
    "try:\n    pytestmark = pytest.mark.usefixtures(\"seed\")\nexcept ImportError:\n    pytestmark = []\n",
    "with contextlib.nullcontext():\n    pytestmark = pytest.mark.usefixtures(\"seed\")\n",
], ids=["if", "try", "with"])
def test_green_and_refactor_prompts_carry_an_earlier_frozen_cases_setup_change_reached_only_through_a_pytestmark_assigned_in_a_module_block_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, block):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    suite = "tests/test_suite.py"
    earlier, current = "step one adds a case", "step two reshapes its setup"
    frozen = ("import contextlib\nimport os\nimport sys\n\nimport pytest\n\n" + block + "\n\n"
              "@pytest.fixture\ndef seed(monkeypatch):\n    monkeypatch.setenv(\"ROWS_5980\", \"123\")\n\n\n"
              "def test_pinned_5980():\n    assert os.environ[\"ROWS_5980\"]\n")
    old, new = "    monkeypatch.setenv(\"ROWS_5980\", \"123\")", "    monkeypatch.setenv(\"ROWS_5980\", \"1\")"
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
    (tmp_path / suite).write_text(frozen.replace(old, new))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    results = []
    for argv in (["green", str(spec), suite, "test_pinned_5980"],
                 ["--step-green", "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"]):
        code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", *argv], cwd=tmp_path)
        section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
        results.append((code, [line for line in ("-" + old, "+" + new) if line not in section.splitlines()]))

    assert results == [(0, []), (0, [])]


@pytest.mark.parametrize("suite, frozen, old, new, carried", [
    ("tests/suite.test.js",
     "describe('rows', () => {\n  let rows;\n  beforeEach(() => {\n    rows = [1, 2, 3];\n  });\n\n"
     "  it('pins 5980', () => {\n    expect(rows.length).toBeGreaterThan(0);\n  });\n});\n",
     "    rows = [1, 2, 3];", "    rows = [1];", True),
    ("tests/suite.test.ts",
     "let rows: number[];\nbeforeAll(async () => {\n  rows = [1, 2, 3];\n});\n\n"
     "it('pins 5980', () => {\n  expect(rows.length).toBeGreaterThan(0);\n});\n",
     "  rows = [1, 2, 3];", "  rows = [1];", True),
    ("tests/suite.test.ts",
     "const ROWS_5980: number[] = [1, 2, 3];\n\n"
     "it('pins 5980', () => {\n  expect(ROWS_5980.length).toBeGreaterThan(0);\n});\n",
     "const ROWS_5980: number[] = [1, 2, 3];", "const ROWS_5980: number[] = [1];", True),
    ("tests/suite.test.js",
     "const UNREAD_5980 = [1, 2, 3];\n\n"
     "it('pins 5980', () => {\n  expect(1 + 1).toBe(2);\n});\n",
     "const UNREAD_5980 = [1, 2, 3];", "const UNREAD_5980 = [1];", False),
], ids=["before_each", "before_all", "read_const", "unread_const"])
def test_green_and_refactor_prompts_carry_an_earlier_frozen_js_or_ts_cases_hook_or_read_const_change_and_no_unread_const_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, suite, frozen, old, new, carried):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    earlier, current = "step one adds a case", "step two reshapes its setup"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("// base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(frozen.replace(old, new))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    wanted = ["-" + old, "+" + new] if carried else []
    results = []
    for argv in (["green", str(spec), suite, "pins 5980"],
                 ["--step-green", "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"]):
        code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", *argv], cwd=tmp_path)
        section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
        results.append((code, "\n### Earlier frozen cases this step changed\n" in out,
                        [line for line in wanted if line not in section.splitlines()]))

    assert results == [(0, carried, []), (0, carried, [])]


_READS_ROWS_5980 = "it('pins 5980', () => {\n  expect(ROWS_5980).toBeDefined();\n});\n"


@pytest.mark.parametrize("suite, frozen, old, new", [
    ("tests/suite.test.js", "let ROWS_5980 = [1, 2, 3];\n\n" + _READS_ROWS_5980,
     "let ROWS_5980 = [1, 2, 3];", "let ROWS_5980 = [1];"),
    ("tests/suite.test.js", "var ROWS_5980 = [1, 2, 3];\n\n" + _READS_ROWS_5980,
     "var ROWS_5980 = [1, 2, 3];", "var ROWS_5980 = [1];"),
    ("tests/suite.test.ts", "export const ROWS_5980 = [1, 2, 3];\n\n" + _READS_ROWS_5980,
     "export const ROWS_5980 = [1, 2, 3];", "export const ROWS_5980 = [1];"),
    ("tests/suite.test.js",
     "describe('rows', () => {\n  const ROWS_5980 = [1, 2, 3];\n\n"
     "  it('pins 5980', () => {\n    expect(ROWS_5980).toBeDefined();\n  });\n});\n",
     "  const ROWS_5980 = [1, 2, 3];", "  const ROWS_5980 = [1];"),
    ("tests/suite.test.js", "const ROWS_5980 = [\n  1,\n\n  2,\n];\n\n" + _READS_ROWS_5980, "  2,", "  0,"),
    ("tests/suite.test.ts", "const ROWS_5980 = {\n  a: 1,\n// second\n  b: 2,\n};\n\n" + _READS_ROWS_5980,
     "  b: 2,", "  b: 0,"),
    ("tests/suite.test.js", "const ROWS_5980 = `\nalpha\nbeta\n`;\n\n" + _READS_ROWS_5980, "beta", "gamma"),
], ids=["top_let", "top_var", "export_const", "describe_const", "below_blank_line", "below_unindented_line",
        "template_literal"])
def test_green_and_refactor_prompts_carry_an_earlier_frozen_js_or_ts_cases_read_value_change_whole_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, suite, frozen, old, new):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    earlier, current = "step one adds a case", "step two reshapes its setup"
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("// base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(frozen.replace(old, new))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    results = []
    for argv in (["green", str(spec), suite, "pins 5980"],
                 ["--step-green", "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"]):
        code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", *argv], cwd=tmp_path)
        section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
        results.append((code, [line for line in ("-" + old, "+" + new) if line not in section.splitlines()]))

    assert results == [(0, []), (0, [])]


@pytest.mark.parametrize("member", [
    '")",', "`)`,", r"/\)/,", "0, // 1)", "0, /* ] */",
], ids=["quoted_string", "template_literal", "regex_literal", "line_comment", "block_comment"])
def test_green_and_refactor_prompts_carry_an_earlier_frozen_js_cases_value_change_past_a_bracket_in_a_literal_or_comment_059_4(
        tmp_path, run_cli, fed_commits, build_verify_prompt, member):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    earlier, current = "step one adds a case", "step two reshapes its setup"
    suite, old, new = "tests/suite.test.js", "  2,", "  7,"
    frozen = "const ROWS_5980 = [\n  %s\n\n%s\n];\n\n" % (member, old) + _READS_ROWS_5980
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / suite).write_text("// base\n")
    repo = fed_commits(root=tmp_path, branch="main")
    repo.add("tests")
    repo.commit("base")
    (tmp_path / suite).write_text(frozen)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=tmp_path)
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo.add("tests", ".tdd")
    repo.commit("red")
    (tmp_path / suite).write_text(frozen.replace(old, new))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    results = []
    for argv in (["green", str(spec), suite, "pins 5980"],
                 ["--step-green", "1a2b3c4d5e6f", "refactor", str(spec), suite, "6f5e4d3c2b1a"]):
        code, out, _ = run_cli(build_verify_prompt, ["--step", current, "--fast-cmd", "make unit", *argv], cwd=tmp_path)
        section = out.partition("\n### Earlier frozen cases this step changed\n")[2]
        results.append((code, [line for line in ("-" + old, "+" + new) if line not in section.splitlines()]))

    assert results == [(0, []), (0, [])]
