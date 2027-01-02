"""In-process cases for veri/replaced_code.py: the Test seconds row of an entry."""
import importlib
import os
import re
import shutil
import time

import pytest
from replaced_code_support import BUILD, MIGRATE, SURROUND


def test_6329_test_seconds_after_is_the_measured_time_of_the_components_own_cases_never_a_pin(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"

    def case(name):
        return f"def {name}():\n    pass\n\n\n"

    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
                                    "src/parse.py": "def parse(text):\n    return text\n",
                                    "tests/test_plan.py": case("test_older")}),
        (pinned, " ", {"tests/test_pins.py": case("test_pins_parse")}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n",
                       "tests/test_plan.py": case("test_older") + case("test_reads"),
                       "tests/test_errors.py": case("test_names_a_bad_line")}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    takes = {"tests/test_plan.py::test_reads": 1.23, "tests/test_errors.py::test_names_a_bad_line": 2.14,
             "tests/test_plan.py::test_older": 70.0, "tests/test_pins.py::test_pins_parse": 40.0}
    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))

    def one_test_file(line, **kwargs):
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        now[0] += takes.get(handed.group(1), 0) if handed else 0
        return 0, "", ""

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
    }, default=one_test_file)

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [cells[2] for cells in rows if cells[0] == "test seconds"]) == (0, ["3.4"])


def test_6329_test_seconds_after_is_unknown_when_the_replacement_commits_left_no_added_case_at_head(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"
    opened, moved = f"- [ ] {MIGRATE}", f"- [x] {MIGRATE} ⟂ migrate done ⟂ contract-b done"
    older = "def test_older():\n    pass\n"

    for surround_line, build_box, migrate_line, files in (
        (f"- [ ] {SURROUND}", " ", opened, {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
                                            "src/parse.py": "def parse(text):\n    return text\n",
                                            "tests/test_plan.py": older}),
        (pinned, " ", opened, {"tests/test_pins.py": "def test_pins_parse():\n    pass\n"}),
        (pinned, "x", opened, {"src/plan.py": "def plan(text):\n    return text\n",
                               "tests/test_plan.py": older + "\n\ndef test_reads():\n    pass\n"}),
        (pinned, "x", moved, {"tests/test_plan.py": older}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n{migrate_line}\n", encoding="utf-8")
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
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [cells[2] for cells in rows if cells[0] == "test seconds"]) == (0, ["unknown"])


def test_6329_test_seconds_before_is_the_measured_time_of_the_retired_pins_in_a_worktree_of_the_surround_end(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"
    retire = "delete the pins ⟦retire-pins⟧ ⟦criterion 1⟧"
    opened, retired = f"- [ ] {retire}", f"- [x] {retire}"

    def case(name):
        return f"def {name}():\n    pass\n\n\n"

    for surround_line, build_box, retire_line, files in (
        (f"- [ ] {SURROUND}", " ", opened, {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
                                            "src/parse.py": "def parse(text):\n    return text\n",
                                            "tests/test_plan.py": case("test_older")}),
        (f"- [ ] {SURROUND} ⟂ seam done", " ", opened, {"src/seam.py": "from parse import parse\n"}),
        (pinned, " ", opened, {"tests/test_pins.py": case("test_pins_parse"),
                               "tests/test_plan.py": case("test_older") + case("test_pins_a_bad_line")}),
        (pinned, "x", opened, {"src/plan.py": "def plan(text):\n    return text\n",
                               "tests/test_reads.py": case("test_reads")}),
        (pinned, "x", retired, {"tests/test_pins.py": None, "tests/test_plan.py": case("test_older")}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n{retire_line}\n", encoding="utf-8")
        for path, text in files.items():
            if text is None:
                (tmp_path / path).unlink()
            else:
                (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    takes = {"tests/test_pins.py::test_pins_parse": 1.23, "tests/test_plan.py::test_pins_a_bad_line": 2.14,
             "tests/test_plan.py::test_older": 70.0, "tests/test_reads.py::test_reads": 30.0}
    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    worktrees = {}

    def add_worktree(line, **kwargs):
        path, rev = [word for word in fake.argvs[-1][fake.argvs[-1].index("add") + 1:]
                     if not word.startswith("-")]
        path = os.path.realpath(os.path.join(kwargs.get("cwd") or os.getcwd(), path))
        worktrees[path] = rev
        for name, text in tree(rev).items():
            os.makedirs(os.path.dirname(os.path.join(path, name)), exist_ok=True)
            with open(os.path.join(path, name), "w", encoding="utf-8") as handle:
                handle.write(text)
        return 0, "", ""

    def remove_worktree(line, **kwargs):
        shutil.rmtree(os.path.join(kwargs.get("cwd") or os.getcwd(), fake.argvs[-1][-1]))
        return 0, "", ""

    def one_test_file(line, **kwargs):
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        if not handed:
            return 0, "", ""
        at = os.path.realpath(kwargs.get("cwd") or os.getcwd())
        file, name = handed.group(1).split("::")
        if f"def {name}(" not in tree(worktrees.get(at, "HEAD")).get(file, ""):
            return 4, "", "not found"
        now[0] += takes[handed.group(1)]
        return 0, "", ""

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake = fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git worktree add": add_worktree,
        "git worktree remove": remove_worktree,
        "git worktree prune": (0, "", ""),
    }, default=one_test_file)

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    before = [cells[1] for cells in rows if cells[0] == "test seconds"]
    left = [path for path in worktrees if os.path.exists(path)]
    switched = [argv for argv in fake.argvs if {"checkout", "switch", "reset"} & set(argv)]
    assert (code, before, list(worktrees.values()), left, switched) == (0, ["3.4"], ["c3"], [], [])


def test_6329_test_seconds_before_is_unknown_when_the_surround_commits_added_no_test_case(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"
    older = "def test_older():\n    pass\n"

    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
                                    "src/parse.py": "def parse(text):\n    return text\n",
                                    "tests/test_plan.py": older}),
        (pinned, " ", {"tests/test_pins.py": "def helper():\n    pass\n"}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n",
                       "tests/test_plan.py": older + "\n\ndef test_reads():\n    pass\n"}),
        (pinned, "x", {"tests/test_pins.py": None}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            if text is None:
                (tmp_path / path).unlink()
            else:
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
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git worktree add": (0, "", ""),
        "git worktree remove": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [cells[1] for cells in rows if cells[0] == "test seconds"]) == (0, ["unknown"])


@pytest.mark.parametrize("failing, row", [
    ("tests/test_pins.py::test_pins_parse", ["unknown", "2.1"]),
    ("tests/test_reads.py::test_reads", ["1.2", "unknown"]),
], ids=["before", "after"])
def test_6329_test_seconds_is_unknown_on_the_side_whose_test_run_exits_non_zero(
    failing, row, tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"

    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
                                    "src/parse.py": "def parse(text):\n    return text\n"}),
        (pinned, " ", {"tests/test_pins.py": "def test_pins_parse():\n    pass\n"}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n",
                       "tests/test_reads.py": "def test_reads():\n    pass\n"}),
        (pinned, "x", {"tests/test_pins.py": None}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            if text is None:
                (tmp_path / path).unlink()
            else:
                (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    takes = {"tests/test_pins.py::test_pins_parse": 1.23, "tests/test_reads.py::test_reads": 2.14}
    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))

    def one_test_file(line, **kwargs):
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        if not handed:
            return 0, "", ""
        now[0] += takes[handed.group(1)]
        return int(handed.group(1) == failing), "", ""

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git worktree add": (0, "", ""),
        "git worktree remove": (0, "", ""),
    }, default=one_test_file)

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [cells[1:] for cells in rows if cells[0] == "test seconds"]) == (0, [row])


def test_6329_test_seconds_is_unknown_on_both_sides_when_the_repo_declares_no_one_test_file_command(
    tmp_path, run_cli, fed_commits, fake_processes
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
        (f"- [ ] {surround}", " ", {"CLAUDE.md": "veri: fast tests: runfast\nveri: all tests: runall\n",
                                    "src/parse.py": "def parse(text):\n    return text\n"}),
        (pinned, " ", {"tests/test_pins.py": "def test_pins_parse():\n    pass\n"}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n",
                       "tests/test_reads.py": "def test_reads():\n    pass\n"}),
        (pinned, "x", {"tests/test_pins.py": None}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            if text is None:
                (tmp_path / path).unlink()
            else:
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
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git show": lambda line, **kwargs: (0, tree(line.split()[-1].split(":")[0])[line.split()[-1].split(":")[1]], ""),
        "git worktree add": (0, "", ""),
        "git worktree remove": (0, "", ""),
    }, default=(0, "", ""))

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    figures = {cells[0]: cells[1:] for cells in rows if cells[0] in ("lines", "longest function", "test seconds")}
    assert (code, figures) == (0, {"lines": ["2", "2"], "longest function": ["2", "2"],
                                   "test seconds": ["unknown", "unknown"]})


def test_6329_test_seconds_before_is_unknown_when_git_cannot_make_the_temporary_worktree(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"

    for surround_line, build_box, files in (
        (f"- [ ] {SURROUND}", " ", {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
                                    "src/parse.py": "def parse(text):\n    return text\n"}),
        (pinned, " ", {"tests/test_pins.py": "def test_pins_parse():\n    pass\n"}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n",
                       "tests/test_reads.py": "def test_reads():\n    pass\n"}),
        (pinned, "x", {"tests/test_pins.py": None}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            if text is None:
                (tmp_path / path).unlink()
            else:
                (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))

    def one_test_file(line, **kwargs):
        if re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ \S+', line):
            now[0] += 2.14
        return 0, "", ""

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git worktree add": (128, "", "fatal: could not create work tree dir\n"),
        "git worktree remove": (128, "", "fatal: is not a working tree\n"),
        "git worktree prune": (0, "", ""),
    }, default=one_test_file)

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [cells[1:] for cells in rows if cells[0] == "test seconds"]) == (0, [["unknown", "2.1"]])
