"""In-process cases for veri/replacement_proof.py: which group is proved and what its commits added."""
import importlib
import json

import pytest

from replacement_proof_support import (
    MIGRATE_DONE,
    MIGRATE_OPEN,
    REPLACEMENT_DONE,
    REPLACEMENT_OPEN,
    SEAM_DONE,
    make_fed_commits,
)


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


@pytest.mark.parametrize("file, cases", [
    ("tests/component.test.js",
     'test("f1", () => {\n  expect(f1()).toBe(1);\n});\n\ntest("f2", () => {\n  expect(f2()).toBe(2);\n});\n'),
    ("component_test.go",
     "func TestF1(t *testing.T) {\n\tcheck(t, f1(), 1)\n}\n\nfunc TestF2(t *testing.T) {\n\tcheck(t, f2(), 2)\n}\n"),
], ids=["js", "go"])
def test_6324_js_or_go_test_file_the_group_added_cases_to_is_run_as_the_whole_file_once_per_row(
    tmp_path, run_cli, fed_commits, monkeypatch, file, cases
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ran = []

    def probe(row, command):
        ran.append([argument for argument in command if argument.startswith(file)])
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(cases, encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, ran) == (0, [[file]] * 5)


@pytest.mark.parametrize("file, pin, own", [
    ("tests/component.test.js",
     'test("pin", () => {\n  expect(f2()).toBe(2);\n});\n',
     'test("f1", () => {\n  expect(f1()).toBe(1);\n});\n'),
    ("component_test.go",
     "func TestPin(t *testing.T) {\n\tcheck(t, f2(), 2)\n}\n",
     "func TestF1(t *testing.T) {\n\tcheck(t, f1(), 1)\n}\n"),
], ids=["js", "go"])
def test_6324_js_or_go_test_file_also_holding_a_pin_exits_2_with_one_stderr_line_naming_it_and_runs_no_probe(
    tmp_path, run_cli, fed_commits, monkeypatch, file, pin, own
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    seam_open = SEAM_DONE.replace("[x]", "[ ]").split(" ⟂ ")[0] + "\n"
    replacement_open = REPLACEMENT_DONE.replace("[x]", "[ ]")
    ledger.write_text(seam_open + replacement_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / file).write_text(pin, encoding="utf-8")
    ledger.write_text(SEAM_DONE + replacement_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add(file, ".tdd/issue-7.md")
    repo.commit("test: pin the region")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(pin + "\n" + own, encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), file in err, probed) == (2, 1, True, [])


def test_6324_later_group_runs_only_its_own_cases_and_is_not_refused_for_an_earlier_groups_pin(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ran = []

    def probe(row, command):
        ran.append([argument for argument in command if argument.endswith(".test.js")])
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    ledger = records / "issue-7.md"
    done = [line.replace(old, new)
            for old, new in (("parse", "load"), ("parse", "parse"))
            for line in (SEAM_DONE, REPLACEMENT_DONE.replace("a plan", f"a plan to {new}"),
                         MIGRATE_DONE.replace("the region", f"the {new} region"))]
    lines = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in done]
    ledger.write_text("".join(lines), encoding="utf-8")
    repo.add("CLAUDE.md", "component.py", ".tdd/issue-7.md")
    repo.commit("plan")

    def case(name):
        return f'test("{name}", () => {{\n  expect({name}()).toBe(1);\n}});\n'

    shared, earlier, pins = "tests/component.test.js", "tests/earlier.test.js", "tests/pins.test.js"
    written = [(shared, case("earlierPin")), (earlier, case("earlierOwn")), None,
               (pins, case("laterPin")), (shared, case("earlierPin") + "\n" + case("laterOwn"))]
    for at, change in enumerate(written):
        lines[at] = done[at]
        ledger.write_text("".join(lines), encoding="utf-8")
        if change:
            (tmp_path / change[0]).write_text(change[1], encoding="utf-8")
            repo.add(change[0])
        repo.add(".tdd/issue-7.md")
        repo.commit(f"step {at + 1}")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, err, ran) == (0, "", [[shared]] * 5)


def test_6324_files_prints_the_non_test_files_the_group_replacement_commits_added_and_still_at_head_and_probes_nothing(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda *row: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    lines = [SEAM_DONE, REPLACEMENT_DONE, REPLACEMENT_DONE.replace("reads", "writes"), MIGRATE_OPEN]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]

    def commit(done, *written, gone=()):
        ledger.write_text("".join(lines[:done] + opened[done:]), encoding="utf-8")
        for path in written:
            (tmp_path / path).write_text(f"# {path} after {done}\n", encoding="utf-8")
        for path in gone:
            (tmp_path / path).unlink()
        repo.add(".tdd/issue-7.md", *written, *gone)
        repo.commit(f"step {done}")

    commit(0, "existing.py")
    commit(1, "seam.py", "tests/test_pins.py")
    commit(2, "reader.py", "dropped.py", "existing.py", "tests/test_reader.py")
    commit(3, "writer.py", "tests/test_writer.py", gone=("dropped.py",))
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

    code, out, _ = run_cli(replacement_proof, ["7", "--files"], cwd=tmp_path)

    assert (code, sorted(out.splitlines()), probed) == (0, ["reader.py", "writer.py"], [])


def test_6324_group_with_a_replacement_step_still_open_is_not_ready_though_a_proof_could_run_and_records_nothing(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda *row: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + REPLACEMENT_OPEN + MIGRATE_OPEN,
                      encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + REPLACEMENT_OPEN + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out, probed) == (2, "", [])
    assert (ledger.read_text(encoding="utf-8"), repo.head == built) == (
        SEAM_DONE + REPLACEMENT_DONE + REPLACEMENT_OPEN + MIGRATE_OPEN, True)


def test_6324_probe_runs_the_cases_added_by_every_replacement_step_of_the_group_not_only_the_first(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(command) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    second_done = REPLACEMENT_DONE.replace("reads", "writes")
    first_open, second_open = (line.replace("[x]", "[ ]") for line in (REPLACEMENT_DONE, second_done))
    ledger.write_text(SEAM_DONE + first_open + second_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    for done, name in ((REPLACEMENT_DONE + second_open, "reader"), (REPLACEMENT_DONE + second_done, "writer")):
        (tmp_path / "tests" / f"test_{name}.py").write_text(f"def test_{name}():\n    pass\n", encoding="utf-8")
        ledger.write_text(SEAM_DONE + done + MIGRATE_OPEN, encoding="utf-8")
        repo.add(f"tests/test_{name}.py", ".tdd/issue-7.md")
        repo.commit(f"feat: the new component {name}")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, err) == (0, "")
    own = ["tests/test_reader.py::test_reader", "tests/test_writer.py::test_writer"]
    assert [[argument for argument in command if "::" in argument] for command in probed] == [own] * 5


def test_6324_js_test_file_whose_added_cases_are_written_with_it_is_run_once_per_row(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/component.test.js"
    ran = []

    def probe(row, command):
        ran.append([argument for argument in command if argument.startswith(file)])
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text('it("f1", () => {\n  assert.equal(f1(), 1);\n});\n', encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, err, ran) == (0, "", [[file]] * 5)
