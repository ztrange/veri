"""In-process cases for veri/replaced_code.py: what reads unknown when git cannot give it."""
import importlib
import re
import time

import pytest
from replaced_code_support import BUILD, SURROUND


@pytest.mark.parametrize("error", [LookupError, OSError])
@pytest.mark.parametrize("lost, component, figures", [
    ("pin the region", "src/plan.py",
     {"lines": ["2", "2"], "longest function": ["2", "2"], "test seconds": ["unknown", "2.1"]}),
    ("the new component", "unknown",
     {"lines": ["2", "unknown"], "longest function": ["2", "unknown"], "test seconds": ["1.2", "unknown"]}),
], ids=["surround step", "replacement step"])
def test_6329_what_is_read_from_a_steps_own_commits_is_unknown_when_they_cannot_be_found(
    lost, component, figures, error, tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    case_history = importlib.import_module("case_history")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    surround = SURROUND.replace("10-80", "1-2")
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"

    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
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

    found = case_history.step_commits

    def step_commits(step, issue):
        if step.startswith(lost):
            raise error("no commits of this step")
        return found(step, issue)

    monkeypatch.setattr(case_history, "step_commits", step_commits)
    takes = {"tests/test_pins.py::test_pins_parse": 1.23, "tests/test_reads.py::test_reads": 2.14}
    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))

    def one_test_file(line, **kwargs):
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        if handed:
            now[0] += takes[handed.group(1)]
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
        "git show": lambda line, **kwargs: (0, tree(line.split()[-1].split(":")[0])[line.split()[-1].split(":")[1]], ""),
        "git worktree add": (0, "", ""),
        "git worktree remove": (0, "", ""),
    }, default=one_test_file)

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    named = [line for line in out.splitlines() if line.startswith(("- Old code:", "- New component:"))]
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    printed = {cells[0]: cells[1:] for cells in rows if cells[0] in ("lines", "longest function", "test seconds")}
    assert (code, named, printed) == (
        0, ["- Old code: src/parse.py:1-2", f"- New component: {component}"], figures)


@pytest.mark.parametrize("failing, component, after", [
    ("git diff-tree", "unknown", "unknown"),
    ("git ls-tree", "unknown", "unknown"),
    ("git show", "src/plan.py", "unknown"),
], ids=["diff-tree listing", "ls-tree listing", "show of a component file"])
def test_6329_what_a_git_that_exits_non_zero_was_reading_of_the_component_is_unknown_and_the_rest_is_printed(
    failing, component, after, tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    case_history = importlib.import_module("case_history")
    shown_by_git = case_history.text_at
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    surround = SURROUND.replace("10-80", "1-2")
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"

    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", {"CLAUDE.md": 'veri: one test file: runcase "$1"\n',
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

    fed_text_at = case_history.text_at

    def text_at(rev, path, quiet=False):
        read = shown_by_git if (rev, path) == ("HEAD", "src/plan.py") else fed_text_at
        return read(rev, path, quiet)

    monkeypatch.setattr(case_history, "text_at", text_at)
    takes = {"tests/test_pins.py::test_pins_parse": 1.23, "tests/test_reads.py::test_reads": 2.14}
    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))

    def one_test_file(line, **kwargs):
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        if handed:
            now[0] += takes[handed.group(1)]
        return 0, "", ""

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    failed = (128, "", "fatal: unable to read tree\n")

    def diff_tree(line, **kwargs):
        if failing == "git diff-tree":
            return failed
        return listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2])))

    def ls_tree(line, **kwargs):
        words = line.split()
        if "--" in words:
            return 0, words[-1] + "\n", ""
        if failing == "git ls-tree":
            return failed
        return listed(tree("HEAD"))

    def show(line, **kwargs):
        if failing == "git show":
            return failed
        rev, path = line.split()[-1].split(":", 1)
        return 0, tree(rev)[path], ""

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": diff_tree,
        "git ls-tree": ls_tree,
        "git show": show,
        "git worktree add": (0, "", ""),
        "git worktree remove": (0, "", ""),
    }, default=one_test_file)

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    named = [line for line in out.splitlines() if line.startswith(("- Old code:", "- New component:", "- Odd"))]
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    printed = {cells[0]: cells[1:] for cells in rows if cells[0] in ("lines", "longest function", "test seconds")}
    assert (code, named, printed) == (
        0,
        ["- Old code: src/parse.py:1-2", f"- New component: {component}", "- Odd behaviour kept: unknown"],
        {"lines": ["2", after], "longest function": ["2", after], "test seconds": ["1.2", "2.1"]})
