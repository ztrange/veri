"""In-process cases for veri/replaced_code.py, the module replaced-code.sh is a shim over."""
import importlib
import json
import os
import re
import shutil
import subprocess
import time

import pytest

import process_fakes
from repo_builder import commit_all, git, new_repo

SURROUND = "pin the region src/parse.py:10-80 behind bin/parse ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
BUILD = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
MIGRATE = "move the callers and delete the region ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧"


def test_6329_replacement_group_is_printed_as_one_entry_naming_the_region_and_the_component_still_at_head(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"

    def commit(done, *written, gone=()):
        ticked = [f"- [x] {SURROUND} ⟂ seam done ⟂ surround done\n", f"- [x] {BUILD}\n"][:done]
        opened = [f"- [ ] {step}\n" for step in (SURROUND, BUILD, MIGRATE)[done:]]
        ledger.write_text("".join(ticked + opened), encoding="utf-8")
        for path in written:
            (tmp_path / path).write_text(f"# {path}\n", encoding="utf-8")
        for path in gone:
            (tmp_path / path).unlink()
        repo.add(".tdd/issue-7.md", *written, *gone)
        repo.commit(f"step {done}")

    commit(0, "src/parse.py")
    commit(1, "src/seam.py", "tests/test_pins.py")
    commit(2, "src/plan.py", "src/scratch.py", "tests/test_plan.py")
    commit(2, gone=("src/scratch.py",))
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")

    def tree(rev):
        name = rev.rstrip("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(line, paths):
        end = "\0" if " -z " in line else "\n"
        return 0, "".join(path + end for path in sorted(paths)), ""

    def diff(line, **kwargs):
        revs = [word for part in line.split()[2:] for word in part.split("..") if word[:1] == "c" or word[:4] == "HEAD"]
        before, after = tree(revs[0]), tree(revs[1])
        paths = set(after) - set(before)
        if "--diff-filter=A" not in line.split():
            paths |= {path for path in before if before[path] != after.get(path)}
        return listed(line, paths)

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": diff,
        "git diff": diff,
        "git ls-tree": lambda line, **kwargs: listed(
            line, tree(next(word for word in line.split() if word == "HEAD" or word[1:2].isdigit()))),
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)
    bare_code, bare_out, bare_err = run_cli(replaced_code, [], cwd=tmp_path)

    assert (code, out.splitlines()[:1]) == (0, ["## Replaced code"])
    assert (out.count("src/parse.py:10-80"), out.count("src/plan.py")) == (1, 1)
    assert [path for path in ("src/seam.py", "src/scratch.py", "tests/") if path in out] == []
    assert (bare_code, bare_out) == (2, "")
    assert "usage: replaced-code.sh <n>" in bare_err


@pytest.mark.parametrize("named, region", [
    ("src/parse.py:10-80", "src/parse.py:10-80"),
    ("`parse()` in `src/parse.py`", "`parse()` in `src/parse.py`"),
], ids=["line range", "symbol"])
def test_6329_old_code_line_is_exactly_the_region_the_surround_step_names(
    named, region, tmp_path, run_cli, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text(
        f"- [x] pin the region {named} behind `bin/parse` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
        " ⟂ seam done ⟂ surround done\n", encoding="utf-8")
    fake_processes.answers({"git ls-tree": (0, "", "")})

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    assert (code, [line for line in out.splitlines() if line.startswith("- Old code:")]) == (0, [f"- Old code: {region}"])


def test_6329_old_code_of_a_step_naming_no_file_is_its_text_without_the_ledger_marks(tmp_path, run_cli, fake_processes):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text(
        "- [x] pin how a plan is read ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done ⟂ surround done\n",
        encoding="utf-8")
    fake_processes.answers({"git ls-tree": (0, "", "")})

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    old = [line for line in out.splitlines() if line.startswith("- Old code:")]
    assert (code, old) == (0, ["- Old code: pin how a plan is read"])


def test_6329_each_entry_lists_one_bullet_per_odd_behaviour_recorded_for_its_region_and_no_other(
    tmp_path, run_cli, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    pinned = " ⟂ seam done ⟂ surround done"
    render = "pin the region `render()` in `src/render.py` behind `bin/render` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    empty, hyphen, tab = "an empty title gives none", "a trailing hyphen is kept", "a tab is drawn as two spaces"
    (records / "issue-7.md").write_text(
        f"- [x] {SURROUND}{pinned}\n- [x] {render}{pinned}\n"
        f"\n## Odd behaviour kept\n\n- src/parse.py:10-80: {empty}\n- src/parse.py:10-80: {hyphen}\n"
        f"\n## Odd behaviour kept\n\n- `render()` in `src/render.py`: {tab}\n", encoding="utf-8")
    fake_processes.answers({"git ls-tree": (0, "", "")})

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    bullets = [[[behaviour for behaviour in (empty, hyphen, tab) if behaviour in line]
                for line in entry.splitlines() if line.lstrip().startswith("- ")]
               for entry in out.split("- Old code:")[1:]]
    listed = [[held for held in entry if held] for entry in bullets]
    assert (code, listed) == (0, [[[empty], [hyphen]], [[tab]]])


def test_6329_odd_behaviour_of_a_region_naming_no_file_is_recorded_and_listed_under_the_steps_text(
    tmp_path, run_cli, fake_processes
):
    tick_ledger = importlib.import_module("veri.tick_ledger")
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    ledger = records / "issue-7.md"
    ledger.write_text(
        "- [ ] pin how a plan is read ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done\n", encoding="utf-8")
    behaviour = "a blank line ends the plan"
    (records / "develop-surround.out").write_text(
        json.dumps({"type": "result", "result": f"ODD: {behaviour}\n"}) + "\n", encoding="utf-8")
    fake_processes.answers({"git ls-tree": (0, "", "")})

    ticked = tick_ledger.main(["--phase", "surround", str(ledger), "pin how a plan is read"])
    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    recorded = [line for line in ledger.read_text(encoding="utf-8").splitlines() if line.endswith(behaviour)]
    listed = [line for line in out.splitlines() if behaviour in line]
    assert (ticked, recorded) == (0, [f"- pin how a plan is read: {behaviour}"])
    assert (code, len(listed)) == (0, 1)


def test_6329_odd_behaviour_of_a_step_naming_several_regions_is_recorded_and_listed_under_all_of_them(
    tmp_path, run_cli, fake_processes
):
    tick_ledger = importlib.import_module("veri.tick_ledger")
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    ledger = records / "issue-7.md"
    ledger.write_text(
        "- [ ] pin `render()` in `src/render.py` and src/parse.py:10-80 behind `bin/render` "
        "⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done\n", encoding="utf-8")
    behaviour = "a blank line ends the plan"
    (records / "develop-surround.out").write_text(
        json.dumps({"type": "result", "result": f"ODD: {behaviour}\n"}) + "\n", encoding="utf-8")
    fake_processes.answers({"git ls-tree": (0, "", "")})

    ticked = tick_ledger.main(["--phase", "surround", str(ledger), "src/parse.py:10-80"])
    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    regions = "`render()` in `src/render.py`, src/parse.py:10-80"
    recorded = [line for line in ledger.read_text(encoding="utf-8").splitlines() if line.endswith(behaviour)]
    listed = [line for line in out.splitlines() if behaviour in line]
    assert (ticked, recorded) == (0, [f"- {regions}: {behaviour}"])
    assert (code, listed) == (0, [f"- Odd behaviour kept: {behaviour}"])


def test_6329_entry_of_a_region_recorded_as_having_none_says_there_was_no_odd_behaviour(
    tmp_path, run_cli, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text(
        f"- [x] {SURROUND} ⟂ seam done ⟂ surround done\n"
        "\n## Odd behaviour kept\n\n- src/parse.py:10-80: none\n", encoding="utf-8")
    fake_processes.answers({"git ls-tree": (0, "", "")})

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    odd = [line for line in out.splitlines() if "odd behaviour" in line.lower()]
    assert (code, odd) == (0, ["- Odd behaviour kept: none"])


def test_6329_entry_of_a_region_the_ledger_records_nothing_for_says_the_odd_behaviour_is_unknown(
    tmp_path, run_cli, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text(f"- [x] {SURROUND} ⟂ seam done ⟂ surround done\n", encoding="utf-8")
    fake_processes.answers({"git ls-tree": (0, "", "")})

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    odd = [line for line in out.splitlines() if "odd behaviour" in line.lower()]
    assert (code, odd) == (0, ["- Odd behaviour kept: unknown"])


def test_6329_ledger_with_no_surround_step_exits_3_and_prints_nothing(tmp_path, run_cli):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text(
        "- [x] parse reads a plan ⟦criterion 1⟧\n- [ ] parse names a bad line ⟦criterion 2⟧\n", encoding="utf-8")

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    assert (code, out) == (3, "")


def test_6329_invalid_timeout_is_ignored_when_the_ledger_has_no_surround_step(tmp_path, run_cli):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text("- [x] parse reads a plan ⟦criterion 1⟧\n", encoding="utf-8")

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path, env={"VERI_REPLACED_CODE_TIMEOUT": "0"})

    assert (code, out) == (3, "")


def test_6329_new_component_is_unknown_when_the_replacement_commits_left_no_non_test_file_at_head(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    ledger = records / "issue-7.md"
    for done in range(3):
        ticked = [f"- [x] {SURROUND} ⟂ seam done ⟂ surround done\n", f"- [x] {BUILD}\n"][:done]
        opened = [f"- [ ] {step}\n" for step in (SURROUND, BUILD)[done:]]
        ledger.write_text("".join(ticked + opened), encoding="utf-8")
        repo.add(".tdd/issue-7.md")
        repo.commit(f"step {done}")
    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": (0, "src/scratch.py\0tests/test_plan.py\0", ""),
        "git ls-tree": (0, "src/parse.py\0tests/test_plan.py\0", ""),
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    new = [line for line in out.splitlines() if line.startswith("- New component:")]
    assert (code, new) == (0, ["- New component: unknown"])


def test_6329_two_regions_are_printed_as_two_entries_in_ledger_order_each_naming_only_its_own_component(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    plan = [
        (SURROUND, " ⟂ seam done ⟂ surround done", "src/parse_seam.py"),
        (BUILD, "", "src/plan.py"),
        (MIGRATE, " ⟂ migrate done ⟂ contract-b done", "src/parse_caller.py"),
        ("the new component names a bad line ⟦replacement⟧ ⟦criterion 1⟧", "", "src/plan_errors.py"),
        ("pin the region src/render.py:5-40 behind bin/render ⟦phases: seam,surround⟧ ⟦criterion 1⟧",
         " ⟂ seam done ⟂ surround done", "src/render_seam.py"),
        ("the new component draws a plan ⟦replacement⟧ ⟦criterion 1⟧", "", "src/draw.py"),
        ("move the renderers and delete the region ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧",
         " ⟂ migrate done ⟂ contract-b done", "src/render_caller.py"),
    ]
    for done in range(len(plan) + 1):
        ledger.write_text("".join(
            f"- [x] {step}{marks}\n" if at < done else f"- [ ] {step}\n" for at, (step, marks, _) in enumerate(plan)
        ), encoding="utf-8")
        written = [plan[done - 1][2]] if done else ["src/parse.py", "src/render.py"]
        for path in written:
            (tmp_path / path).write_text(f"# {path}\n", encoding="utf-8")
        repo.add(".tdd/issue-7.md", *written)
        repo.commit(f"step {done}")

    def paths(rev):
        number = int((repo.head if rev.startswith("HEAD") else rev.removesuffix("~1"))[1:]) - rev.endswith("~1")
        return set(repo.snapshots[f"c{number}"][1])

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: (
            0, "".join(path + "\0" for path in sorted(paths(line.split()[-1]) - paths(line.split()[-2]))), ""),
        "git ls-tree": lambda line, **kwargs: (0, "".join(path + "\0" for path in sorted(paths("HEAD"))), ""),
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    named = [line for line in out.splitlines() if line.startswith(("- Old code:", "- New component:"))]
    assert (code, named) == (0, [
        "- Old code: src/parse.py:10-80",
        "- New component: src/plan.py, src/plan_errors.py",
        "- Old code: src/render.py:5-40",
        "- New component: src/draw.py",
    ])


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


def test_6329_step_naming_two_regions_lists_both_and_takes_its_before_figures_from_the_first(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    ledger = records / "issue-7.md"
    surround = SURROUND.replace("src/parse.py:10-80", "src/parse.py:3-12 and `render()` in `src/render.py`")
    pinned = f"- [x] {surround} ⟂ seam done ⟂ surround done"

    def body(count):
        return "".join(f"    part_{at} = text\n" for at in range(count))

    old = {
        "src/parse.py": "import re\n\ndef parse(text):\n" + body(3) + "".join(f"after_{at} = {at}\n" for at in range(30)),
        "src/render.py": "def render(text):\n" + body(19),
    }
    for surround_line, build_box, files in (
        (f"- [ ] {surround}", " ", old),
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

    old_code = [line for line in out.splitlines() if line.startswith("- Old code:")]
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    before = {cells[0]: cells[1] for cells in rows if cells[0] in ("lines", "longest function")}
    assert (code, old_code, before) == (
        0, ["- Old code: src/parse.py:3-12, `render()` in `src/render.py`"], {"lines": "10", "longest function": "4"})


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


def note_expired_timeouts(monkeypatch, now):
    noted = []

    def noting(wait):
        def waiting(child, *args, **kwargs):
            try:
                return wait(child, *args, **kwargs)
            except subprocess.TimeoutExpired as expired:
                noted.append(expired.timeout)
                now[0] += expired.timeout
                raise
        return waiting

    for name in ("communicate", "wait"):
        monkeypatch.setattr(process_fakes.FakePopen, name, noting(getattr(process_fakes.FakePopen, name)))
    return noted


def test_6329_test_run_still_going_when_the_allowance_is_spent_is_stopped_and_its_side_reads_unknown(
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
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        if not handed:
            return 0, "", ""
        if handed.group(1) == "tests/test_reads.py::test_reads":
            return process_fakes.HANGS
        now[0] += 1.23
        return 0, "", ""

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake = fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git worktree add": (0, "", ""),
        "git worktree remove": (0, "", ""),
        "git worktree prune": (0, "", ""),
    }, default=one_test_file)

    bounds = note_expired_timeouts(monkeypatch, now)

    monkeypatch.setattr(os, "getpgid", lambda pid: pid)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: [
        child.send_signal(signum) for child in fake.popens if child.pid == pgid])

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path, env={"VERI_REPLACED_CODE_TIMEOUT": "7"})

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [cells[1:] for cells in rows if cells[0] == "test seconds"]) == (0, [["1.2", "unknown"]])
    assert bounds and all(0 < bound <= 7 for bound in bounds)
    assert [child for child in fake.popens if child.returncode is None and not child.signals] == []


def test_6329_test_runs_of_one_call_share_one_allowance_each_given_only_what_the_earlier_ones_left(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    marks = " ⟂ seam done ⟂ surround done"
    plan = [
        (SURROUND, marks, {"tests/test_parse_pins.py": "def test_pins_parse():\n    pass\n"}),
        (BUILD, "", {"src/plan.py": "def plan(text):\n    return text\n",
                     "tests/test_reads.py": "def test_reads():\n    pass\n"}),
        ("pin the region src/render.py:5-40 behind bin/render ⟦phases: seam,surround⟧ ⟦criterion 1⟧", marks,
         {"tests/test_render_pins.py": "def test_pins_render():\n    pass\n"}),
        ("the new component draws a plan ⟦replacement⟧ ⟦criterion 1⟧", "",
         {"src/draw.py": "def draw(plan):\n    return plan\n",
          "tests/test_draws.py": "def test_draws():\n    pass\n"}),
    ]
    first = {"CLAUDE.md": 'veri: one test file: runcase "$1"\n', "src/parse.py": "def parse(text):\n    return text\n",
             "src/render.py": "def render(plan):\n    return plan\n"}
    retired = {"tests/test_parse_pins.py": None, "tests/test_render_pins.py": None}

    for done, files in enumerate([first, *(files for _, _, files in plan), retired]):
        ledger.write_text("".join(
            f"- [x] {step}{ends}\n" if at < done else f"- [ ] {step}\n" for at, (step, ends, _) in enumerate(plan)
        ), encoding="utf-8")
        for path, text in files.items():
            if text is None:
                (tmp_path / path).unlink()
            else:
                (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit(f"step {done}")

    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))

    takes = {"tests/test_parse_pins.py::test_pins_parse": 3.0, "tests/test_reads.py::test_reads": 3.0}

    def one_test_file(line, **kwargs):
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        if not handed:
            return 0, "", ""
        if handed.group(1) not in takes:
            return process_fakes.HANGS
        now[0] += takes[handed.group(1)]
        return 0, "", ""

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake = fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git worktree add": (0, "", ""),
        "git worktree remove": (0, "", ""),
        "git worktree prune": (0, "", ""),
    }, default=one_test_file)

    waited = note_expired_timeouts(monkeypatch, now)

    monkeypatch.setattr(os, "getpgid", lambda pid: pid)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: [
        child.send_signal(signum) for child in fake.popens if child.pid == pgid])

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path, env={"VERI_REPLACED_CODE_TIMEOUT": "10"})

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    seconds = [cells[1:] for cells in rows if cells[0] == "test seconds"]
    assert (code, seconds, sum(waited), now[0] - 1000) == (
        0, [["3.0", "3.0"], ["unknown", "unknown"]], pytest.approx(4), pytest.approx(10))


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


@pytest.mark.process("git: a real repository and the temporary worktree of it that the pins run in")
def test_6329_no_temporary_worktree_is_left_on_disk_or_listed_when_the_pins_run_fails(tmp_path, run_cli):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = new_repo(tmp_path / "repo")
    ran_in = tmp_path / "ran-in"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"
    ledger = ".tdd__issue-7.md"

    commit_all(repo, "plan", **{
        ledger: f"- [ ] {SURROUND}\n- [ ] {BUILD}\n",
        "CLAUDE.md": f"veri: one test file: pwd -P >> '{ran_in}'; touch left-by-the-run; exit 1\n",
        "src__parse.py": "def parse(text):\n    return text\n",
    })
    commit_all(repo, "surround", **{
        ledger: f"{pinned}\n- [ ] {BUILD}\n",
        "tests__test_pins.py": "def test_pins_parse():\n    pass\n",
    })
    (repo / "tests" / "test_pins.py").unlink()
    commit_all(repo, "replacement", **{
        ledger: f"{pinned}\n- [x] {BUILD}\n",
        "src__plan.py": "def plan(text):\n    return text\n",
    })

    code, out, _ = run_cli(replaced_code, ["7"], cwd=repo)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    before = [cells[1] for cells in rows if cells[0] == "test seconds"]
    trees = ran_in.read_text().splitlines()
    listed = [line.removeprefix("worktree ") for line in git(repo, "worktree", "list", "--porcelain").splitlines()
              if line.startswith("worktree ")]
    here = os.path.realpath(repo)
    assert (code, before, len(trees), here in trees) == (0, ["unknown"], 1, False)
    assert ([tree for tree in trees if os.path.exists(tree)], listed) == ([], [here])


def test_6329_exits_2_when_the_git_binary_cannot_be_started(tmp_path, run_cli, fake_processes):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text(f"- [x] {SURROUND} ⟂ seam done ⟂ surround done\n", encoding="utf-8")
    fake_processes.answers({"git ": FileNotFoundError(2, "No such file or directory", "git")})

    code, _, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    assert code == 2


def test_6329_exits_2_when_the_ledger_cannot_be_read(tmp_path, run_cli):
    replaced_code = importlib.import_module("veri.replaced_code")

    code, _, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    assert code == 2


@pytest.mark.parametrize("value", ["0", "1.5"])
def test_6329_exits_2_when_the_timeout_is_not_a_whole_number_of_at_least_1(value, tmp_path, run_cli):
    replaced_code = importlib.import_module("veri.replaced_code")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7.md").write_text(f"- [x] {SURROUND} ⟂ seam done ⟂ surround done\n", encoding="utf-8")

    code, _, err = run_cli(replaced_code, ["7"], cwd=tmp_path, env={"VERI_REPLACED_CODE_TIMEOUT": value})

    assert (code, "VERI_REPLACED_CODE_TIMEOUT" in err) == (2, True)


def test_6329_each_of_two_regions_reads_its_before_figures_where_its_own_surround_phase_ended(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    marks, moved = " ⟂ seam done ⟂ surround done", " ⟂ migrate done ⟂ contract-b done"

    def function(name, body, after=0):
        return (f"def {name}(text):\n" + "".join(f"    part_{at} = text\n" for at in range(body))
                + "".join(f"after_{at} = {at}\n" for at in range(after)))

    plan = [
        (SURROUND.replace("10-80", "1-100"), marks,
         {"src/parse.py": function("parse", 4, after=2), "tests/test_parse_pins.py": "def test_pins_parse():\n    pass\n"}),
        (BUILD, "", {"src/plan.py": "def plan(text):\n    return text\n"}),
        (MIGRATE, moved, {"src/parse.py": "from plan import plan\n", "tests/test_parse_pins.py": None}),
        ("pin the region src/render.py:1-100 behind bin/render ⟦phases: seam,surround⟧ ⟦criterion 1⟧", marks,
         {"src/render.py": function("render", 8, after=3),
          "tests/test_render_pins.py": "def test_pins_render():\n    pass\n"}),
        ("the new component draws a plan ⟦replacement⟧ ⟦criterion 1⟧", "",
         {"src/draw.py": "def draw(plan):\n    return plan\n"}),
        ("move the renderers and delete the region ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧", moved,
         {"src/render.py": "from draw import draw\n", "tests/test_render_pins.py": None}),
    ]
    first = {"CLAUDE.md": 'veri: one test file: runcase "$1"\n', "src/parse.py": function("parse", 1),
             "src/render.py": function("render", 1)}

    ends = []
    for done, files in enumerate([first, *(files for _, _, files in plan)]):
        ledger.write_text("".join(
            f"- [x] {step}{tail}\n" if at < done else f"- [ ] {step}\n" for at, (step, tail, _) in enumerate(plan)
        ), encoding="utf-8")
        for path, text in files.items():
            if text is None:
                (tmp_path / path).unlink()
            else:
                (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit(f"step {done}")
        ends.append(repo.head)

    takes = {(ends[1], "tests/test_parse_pins.py::test_pins_parse"): 1.23,
             (ends[4], "tests/test_render_pins.py::test_pins_render"): 2.54}
    now = [1000.0]
    for clock in ("monotonic", "perf_counter", "time"):
        monkeypatch.setattr(time, clock, lambda: now[0])
        monkeypatch.setattr(time, clock + "_ns", lambda: int(now[0] * 1e9))
    worktrees = {}

    def add_worktree(line, **kwargs):
        path, rev = fake.argvs[-1][-2:]
        worktrees[path] = rev
        return 0, "", ""

    def one_test_file(line, **kwargs):
        handed = re.fullmatch(r'(?:ba)?sh -c runcase "\$1" \S+ (\S+)', line)
        if not handed:
            return 0, "", ""
        ran = worktrees.get(kwargs.get("cwd")), handed.group(1)
        now[0] += takes.get(ran, 0)
        return int(ran not in takes), "", ""

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake = fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
        "git worktree add": add_worktree,
        "git worktree remove": (0, "", ""),
        "git worktree prune": (0, "", ""),
    }, default=one_test_file)

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    before = []
    for entry in out.split("- Old code:")[1:]:
        rows = [[cell.strip() for cell in line.strip("|").split("|")]
                for line in entry.splitlines() if line.startswith("|")]
        before.append({cells[0]: cells[1] for cells in rows if cells[0] in ("lines", "longest function", "test seconds")})
    assert (code, before) == (0, [
        {"lines": "7", "longest function": "5", "test seconds": "1.2"},
        {"lines": "12", "longest function": "9", "test seconds": "2.5"},
    ])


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


def test_6329_test_run_is_given_480_seconds_when_no_timeout_is_set(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replaced_code = importlib.import_module("veri.replaced_code")
    monkeypatch.delenv("VERI_REPLACED_CODE_TIMEOUT", raising=False)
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
        (pinned, " ", {}),
        (pinned, "x", {"src/plan.py": "def plan(text):\n    return text\n",
                       "tests/test_reads.py": "def test_reads():\n    pass\n"}),
    ):
        ledger.write_text(f"{surround_line}\n- [{build_box}] {BUILD}\n", encoding="utf-8")
        for path, text in files.items():
            (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *files)
        repo.commit("step")

    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    def one_test_file(line, **kwargs):
        return process_fakes.HANGS if "runcase" in line else (0, "", "")

    def tree(rev):
        name = rev.removesuffix("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(paths):
        return 0, "".join(path + "\0" for path in sorted(paths)), ""

    fake = fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": lambda line, **kwargs: listed(set(tree(line.split()[-1])) - set(tree(line.split()[-2]))),
        "git ls-tree": lambda line, **kwargs: listed(
            tree(next(word for word in line.split() if re.fullmatch(r"HEAD|c\d+", word)))),
    }, default=one_test_file)
    waited = note_expired_timeouts(monkeypatch, now)
    monkeypatch.setattr(os, "getpgid", lambda pid: pid)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: [
        child.send_signal(signum) for child in fake.popens if child.pid == pgid])

    code, out, _ = run_cli(replaced_code, ["7"], cwd=tmp_path)

    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|")]
    assert (code, [row[1:] for row in rows if row[0] == "test seconds"], waited) == (0, [["unknown", "unknown"]], [480])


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


@pytest.mark.process("git and sh: a real repository whose test runs print to the streams they are given")
def test_6329_what_the_test_runs_print_never_reaches_the_section_or_the_scripts_own_streams(tmp_path, run_cli, capfd):
    replaced_code = importlib.import_module("veri.replaced_code")
    repo = new_repo(tmp_path / "repo")
    ran = tmp_path / "ran"
    pinned = f"- [x] {SURROUND} ⟂ seam done ⟂ surround done"
    ledger = ".tdd__issue-7.md"

    commit_all(repo, "plan", **{
        ledger: f"- [ ] {SURROUND}\n- [ ] {BUILD}\n",
        "CLAUDE.md": f"veri: one test file: echo \"$1\" >> '{ran}'; echo runner-out; echo runner-err >&2\n",
        "src__parse.py": "def parse(text):\n    return text\n",
    })
    commit_all(repo, "surround", **{
        ledger: f"{pinned}\n- [ ] {BUILD}\n",
        "tests__test_pins.py": "def test_pins_parse():\n    pass\n",
    })
    (repo / "tests" / "test_pins.py").unlink()
    commit_all(repo, "replacement", **{
        ledger: f"{pinned}\n- [x] {BUILD}\n",
        "src__plan.py": "def plan(text):\n    return text\n",
        "tests__test_plan.py": "def test_reads():\n    pass\n",
    })
    capfd.readouterr()

    code, out, err = run_cli(replaced_code, ["7"], cwd=repo)

    leaked = capfd.readouterr()
    assert (code, ran.read_text().split()) == (0, ["tests/test_pins.py::test_pins_parse", "tests/test_plan.py::test_reads"])
    assert [text for text in (out, err, leaked.out, leaked.err) if "runner-" in text] == []
