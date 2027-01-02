"""In-process cases for veri/replaced_code.py: the before figures when the ledger names several regions."""
import importlib
import re
import time

from replaced_code_support import BUILD, MIGRATE, SURROUND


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
