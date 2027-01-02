"""In-process cases for veri/replaced_code.py: the before figures of a region named by a symbol."""
import importlib

import pytest
from replaced_code_support import BUILD


def test_6329_old_code_of_a_symbol_region_written_without_parentheses_is_read_for_its_before_lines(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = "pin the region `parse` in `src/parse.py` behind `bin/parse` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    old = ("import re\n\n\ndef parse(text):\n" + "".join(f"    part_{at} = text\n" for at in range(6))
           + "\n\ndef other():\n    pass\n")
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"src/parse.py": old}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n"}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(tree("HEAD")),
        "git show": lambda line, **kwargs: (0, tree(line.split()[-1].split(":")[0])[line.split()[-1].split(":")[1]], ""),
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [row[1:] for row in rows if row[0] == "lines"]) == (0, [["7", "2"]])


@pytest.mark.parametrize("name, old, figures", [
    ("Parser", "import re\n\n\nclass Parser:\n    kind = 1\n\n    def read(self, text):\n"
     + "".join(f"        part_{at} = text\n" for at in range(4)) + "\n\ndef other():\n    pass\n",
     {"lines": "8", "longest function": "5"}),
    ("parse", "import re\n\n\nasync def parse(text):\n" + "".join(f"    part_{at} = text\n" for at in range(6))
     + "\n\ndef other():\n    pass\n",
     {"lines": "7", "longest function": "7"}),
], ids=["class", "async-function"])
def test_6329_symbol_region_naming_a_top_level_class_or_async_function_has_its_before_figures_read(
    name, old, figures, tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = f"pin the region `{name}` in `src/parse.py` behind `bin/parse` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"src/parse.py": old}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n"}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(tree("HEAD")),
        "git show": lambda line, **kwargs: (0, tree(line.split()[-1].split(":")[0])[line.split()[-1].split(":")[1]], ""),
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, {row[0]: row[1] for row in rows if row[0] in figures}) == (0, figures)


@pytest.mark.parametrize("name, old", [
    ("read", "class Parser:\n    def read(self, text):\n        return text\n"),
    ("split", "def parse(text):\n    def split(part):\n        return part\n    return split(text)\n"),
], ids=["method", "nested-function"])
def test_6329_symbol_region_naming_a_method_or_nested_definition_has_unknown_before_figures(
    name, old, tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = f"pin the region `{name}` in `src/parse.py` behind `bin/parse` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"src/parse.py": old}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n"}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(tree("HEAD")),
        "git show": lambda line, **kwargs: (0, tree(line.split()[-1].split(":")[0])[line.split()[-1].split(":")[1]], ""),
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    figures = {row[0]: row[1:] for row in rows if row[0] in ("lines", "longest function")}
    assert (code, figures) == (0, {"lines": ["unknown", "2"], "longest function": ["unknown", "2"]})
