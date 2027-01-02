"""In-process cases for veri/replaced_code.py, the module replaced-code.sh is a shim over."""
import importlib
import json

import pytest
from replaced_code_support import BUILD, MIGRATE, SURROUND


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
