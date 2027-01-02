"""In-process cases for veri/replaced_code.py: the allowance, output and worktree of its test runs."""
import importlib
import os
import re
import subprocess
import time

import pytest
from replaced_code_support import BUILD, SURROUND

import process_fakes
from repo_builder import commit_all, git, new_repo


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
