"""In-process cases for veri/replaced_code.py: the Longest function row of an entry."""
import importlib

import pytest
from replaced_code_support import BUILD, SURROUND


def test_6329_longest_function_row_gives_the_longest_function_or_method_of_the_region_and_of_the_component(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"

    def body(indent, count):
        return "".join(f"{indent}part_{at} = text\n" for at in range(count))

    old = ("".join(f"above_{at} = {at}\n" for at in range(9))
           + "class Parser:\n    def read(self, text):\n" + body("        ", 11)
           + "\n\ndef parse(text):\n" + body("    ", 4)
           + "".join(f"between_{at} = {at}\n" for at in range(60))
           + "\n\ndef below_the_region(text):\n" + body("    ", 29))
    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"src/parse.py": old}),
        (pinned, " ", {}),
        (pinned, "x", {
            "src/plan.py": "def plan(text):\n    a = text\n    return a\n",
            "src/plan_errors.py": "class PlanError(Exception):\n    def name(self, text):\n" + body("        ", 5),
        }),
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
    assert (code, [row[1:] for row in rows if row[0] == "longest function"]) == (0, [["12", "6"]])


def test_6329_longest_function_counts_async_def_functions_and_methods(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"

    def body(indent, count):
        return "".join(f"{indent}part_{at} = text\n" for at in range(count))

    old = ("".join(f"above_{at} = {at}\n" for at in range(9))
           + "async def fetch(text):\n" + body("    ", 11)
           + "\n\ndef parse(text):\n" + body("    ", 4))
    new = ("class Plan:\n    async def load(self, text):\n" + body("        ", 5)
           + "\n\ndef plan(text):\n" + body("    ", 2))
    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"src/parse.py": old}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": new}),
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
    assert (code, [row[1:] for row in rows if row[0] == "longest function"]) == (0, [["12", "6"]])


def test_6329_longest_function_skips_a_function_that_starts_inside_the_region_and_ends_past_its_last_line(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"

    def body(indent, count):
        return "".join(f"{indent}part_{at} = text\n" for at in range(count))

    old = ("".join(f"above_{at} = {at}\n" for at in range(9))
           + "def parse(text):\n" + body("    ", 4)
           + "".join(f"between_{at} = {at}\n" for at in range(62))
           + "def crosses_the_last_line(text):\n" + body("    ", 29))
    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"src/parse.py": old}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    a = text\n    return a\n"}),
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
    assert (code, [row[1:] for row in rows if row[0] == "longest function"]) == (0, [["5", "3"]])


def test_6329_longest_function_skips_a_function_that_starts_before_the_regions_first_line_and_ends_inside_it(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"

    def body(indent, count):
        return "".join(f"{indent}part_{at} = text\n" for at in range(count))

    old = ("def crosses_the_first_line(text):\n" + body("    ", 29)
           + "def parse(text):\n" + body("    ", 4)
           + "".join(f"between_{at} = {at}\n" for at in range(60)))
    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"src/parse.py": old}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    a = text\n    return a\n"}),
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
    assert (code, [row[1:] for row in rows if row[0] == "longest function"]) == (0, [["5", "3"]])


@pytest.mark.parametrize("region, old_file, old, new, row", [
    ("src/parse.sh:1-3", "src/parse.sh", 'parse() {\n  cat "$1"\n}\n',
     "def plan(text):\n    a = text\n    return a\n", ["unknown", "3"]),
    ("src/parse.py:1-2", "src/parse.py", "def parse(text):\n    return text\n",
     "def plan(text):\n    return (\n", ["2", "unknown"]),
], ids=["before not python", "after python that does not parse"])
def test_6329_longest_function_is_unknown_on_a_side_whose_functions_cannot_be_read(
    region, old_file, old, new, row, tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = SURROUND.replace("src/parse.py:10-80", region)
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {old_file: old}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": new}),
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
    assert (code, [cells[1:] for cells in rows if cells[0] == "longest function"]) == (0, [row])


def test_6329_longest_function_is_unknown_on_a_side_whose_python_holds_no_function(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = SURROUND.replace("src/parse.py:10-80", "src/parse.py:1-2")
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"src/parse.py": "SEPARATOR = ','\nFIELDS = 3\n"}),
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": "class PlanError(Exception):\n    code = 2\n"}),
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
    figures = {cells[0]: cells[1:] for cells in rows if cells[0] in ("lines", "longest function")}
    assert (code, figures) == (0, {"lines": ["2", "2"], "longest function": ["unknown", "unknown"]})
