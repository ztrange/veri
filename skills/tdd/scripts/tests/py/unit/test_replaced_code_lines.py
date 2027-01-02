"""In-process cases for veri/replaced_code.py: the Lines row of an entry."""
import importlib

import pytest
from replaced_code_support import BUILD, MIGRATE, SURROUND


@pytest.mark.parametrize("named, at_surround, before", [
    ("src/parse.py:10-80", "".join(f"old_{at} = {at}\n" for at in range(100)), "71"),
    ("`parse()` in `src/parse.py`",
     "import re\n\n\ndef parse(text):\n" + "".join(f"    part_{at} = text\n" for at in range(6))
     + "\n\ndef other():\n    pass\n", "7"),
], ids=["line range", "symbol"])
def test_6329_lines_row_counts_the_old_code_when_surround_ended_and_the_component_files_at_head(
    named, at_surround, before, tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = f"pin the region {named} behind `bin/parse` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    seam, pinned = " ⟂ seam done", " ⟂ seam done ⟂ surround done"

    def commit(surround_line, build_box, migrate_line, files):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n{migrate_line}\n", encoding="utf-8")
        for path, text in files.items():
            (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    opened, moved = f"- [ ] {MIGRATE}", f"- [x] {MIGRATE} ⟂ migrate done ⟂ contract-b done"
    commit(f"- [ ] {surround}", " ", opened, {"src/parse.py": "def parse(text):\n    return text\n"})
    commit(f"- [ ] {surround}{seam}", " ", opened, {"src/parse.py": at_surround})
    commit(f"- [x] {surround}{pinned}", " ", opened, {})
    commit(f"- [x] {surround}{pinned}", "x", opened, {
        "src/plan.py": "def plan(text):\n    a = text\n    b = a\n    return b\n",
        "src/plan_errors.py": "class PlanError(Exception):\n    pass\n\n\nNAMES = ()\n",
    })
    commit(f"- [x] {surround}{pinned}", "x", moved, {"src/parse.py": "from plan import plan\n"})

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
    header = [row[1:] for row in rows if "before" in row]
    assert (code, header, [row[1:] for row in rows if row[0] == "lines"]) == (0, [["before", "after"]], [[before, "9"]])


@pytest.mark.parametrize("named", [
    "how a plan is read",
    "src/gone.py:10-80",
    "`render()` in `src/parse.py`",
], ids=["no file named", "file absent at that commit", "symbol not defined"])
def test_6329_lines_before_is_unknown_when_the_old_code_cannot_be_read(
    named, tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = f"pin the region {named} ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"src/parse.py": "def parse(text):\n    return text\n"}),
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

    def show(line, **kwargs):
        rev, path = line.split()[-1].split(":", 1)
        if not path:
            return 0, f"tree {rev}\n\n" + "".join(name + "\n" for name in sorted(tree(rev))), ""
        if path not in tree(rev):
            return 128, "", f"fatal: path '{path}' does not exist in '{rev}'\n"
        return 0, tree(rev)[path], ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            set(tree("HEAD")) & {line.split()[-1]} if "--" in line.split() else tree("HEAD")),
        "git show": show,
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [row[1:] for row in rows if row[0] == "lines"]) == (0, [["unknown", "2"]])


@pytest.mark.parametrize("file, source", [
    ("src/parse.sh", 'parse() {\n  cat "$1"\n}\n'),
    ("src/parse.py", "def parse(text):\n    return (\n"),
], ids=["not python", "python that does not parse"])
def test_6329_lines_before_is_unknown_when_the_symbols_file_cannot_be_parsed_as_python(
    file, source, tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = f"pin the region `parse()` in `{file}` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {file: source}),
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
    assert (code, [row[1:] for row in rows if row[0] == "lines"]) == (0, [["unknown", "2"]])


def test_6329_lines_before_is_unknown_when_no_committed_ledger_marks_the_surround_phase_done(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = f"- [ ] {SURROUND.replace('10-80', '1-2')} ⟂ seam done"
    for build_box, files in (
        (" ", {"src/parse.py": "def parse(text):\n    return text\n"}),
        ("x", {"src/plan.py": "def plan(text):\n    return text\n"}),
    ):
        ledger.write_text(f"{surround}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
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
    assert (code, [row[1:] for row in rows if row[0] == "lines"]) == (0, [["unknown", "2"]])


def test_6329_lines_before_is_unknown_when_the_named_range_holds_none_of_the_files_lines(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"src/parse.py": "def parse(text):\n    return text\n"}),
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
    assert (code, [row[1:] for row in rows if row[0] == "lines"]) == (0, [["unknown", "2"]])


BINARY = b"\x89PNG\r\n\x1a\n\x00\x00\xff\xfe\n"


@pytest.mark.parametrize("built", [
    {"tests/test_plan.py": b"def test_plan():\n    pass\n"},
    {"src/plan.py": b"def plan(text):\n    return text\n", "src/table.bin": BINARY},
], ids=["no file", "a file not text"])
def test_6329_lines_after_is_unknown_when_the_component_cannot_be_read(
    built, tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    surround = SURROUND.replace("10-80", "1-2")
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"src/parse.py": b"def parse(text):\n    return text\n"}),
        (pinned, " ", {}),
        (pinned, "x", built),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, data in files.items():
            (tmp_path / path).write_bytes(data)
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    def show(line, **kwargs):
        rev, path = line.split()[-1].split(":", 1)
        return 0, BINARY if path == "src/table.bin" else tree(rev)[path], ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(tree("HEAD")),
        "git show": show,
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [row[1:] for row in rows if row[0] == "lines"]) == (0, [["2", "unknown"]])


def test_6329_empty_component_file_counts_as_0_lines_never_as_unknown(tmp_path, run_cli, fed_commits, fake_processes):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = SURROUND.replace("10-80", "1-2")
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"src/parse.py": "def parse(text):\n    return text\n"}),
        (pinned, " ", {}),
        (pinned, "x", {"src/__init__.py": "", "src/plan.py": "def plan(text):\n    a = text\n    return a\n"}),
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

    def show(line, **kwargs):
        rev, path = line.split()[-1].split(":", 1)
        return 0, tree(rev)[path], ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(tree("HEAD")),
        "git show": show,
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    figures = {row[0]: row[2] for row in rows if row[0] in ("lines", "longest function")}
    assert (code, figures) == (0, {"lines": "3", "longest function": "3"})
