"""In-process cases for veri/replacement_proof.py: a ready group that extends a component an earlier group created."""
import importlib
import json

import pytest

from replacement_proof_support import (
    MIGRATE_DONE,
    MIGRATE_OPEN,
    REPLACEMENT_DONE,
    SEAM_DONE,
    make_fed_commits,
)


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


def test_6916_files_also_prints_the_component_file_the_ready_group_extended_that_an_earlier_group_added(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    lines = [
        SEAM_DONE,
        REPLACEMENT_DONE,
        MIGRATE_DONE.replace("the callers", "the first callers"),
        SEAM_DONE.replace("parse", "dump"),
        REPLACEMENT_DONE.replace("reads", "writes"),
        REPLACEMENT_DONE.replace("reads", "drops"),
        MIGRATE_OPEN,
    ]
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
    commit(1)
    commit(2, "component.py", "kept.py", "pinned.py", "dropped.py", "existing.py", "tests/test_component.py")
    commit(3, "caller.py")
    commit(4, "pinned.py")
    commit(5, "component.py", "own.py", "dropped.py", "existing.py", "caller.py", "tests/test_component.py")
    commit(6, gone=("dropped.py",))
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")

    def tree(rev):
        name = rev.rstrip("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(line, paths):
        end = "\0" if " -z " in line else "\n"
        return 0, "".join(path + end for path in sorted(paths)), ""

    def diff(line, **kwargs):
        words = line.split()
        revs = [word for part in words[2:] for word in part.split("..") if word[:1] == "c" or word[:4] == "HEAD"]
        before, after = tree(revs[0]), tree(revs[1])
        changed = {path: "A" if path not in before else "D" if path not in after else "M"
                   for path in set(before) | set(after) if before.get(path) != after.get(path)}
        wanted = next((word.split("=")[1] for word in words if word.startswith("--diff-filter=")), "AMD")
        return listed(line, [path for path, kind in changed.items() if kind in wanted])

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": diff,
        "git diff": diff,
        "git ls-tree": lambda line, **kwargs: listed(
            line, tree(next(word for word in line.split() if word == "HEAD" or word[1:2].isdigit()))),
    })

    code, out, _ = run_cli(replacement_proof, ["7", "--files"], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (0, ["component.py", "own.py"])


def feed_git_trees(repo, fake_processes):
    """Answers git's tree and diff listings from <repo>'s snapshots."""
    def tree(rev):
        name = rev.rstrip("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(line, paths):
        end = "\0" if " -z " in line else "\n"
        return 0, "".join(path + end for path in sorted(paths)), ""

    def diff(line, **kwargs):
        words = line.split()
        revs = [word for part in words[2:] for word in part.split("..") if word[:1] == "c" or word[:4] == "HEAD"]
        before, after = tree(revs[0]), tree(revs[1])
        changed = {path: "A" if path not in before else "D" if path not in after else "M"
                   for path in set(before) | set(after) if before.get(path) != after.get(path)}
        wanted = next((word.split("=")[1] for word in words if word.startswith("--diff-filter=")), "AMD")
        return listed(line, [path for path, kind in changed.items() if kind in wanted])

    fake_processes.answers({
        **repo.git_answers(),
        "git commit": (0, "", ""),
        "git diff-tree": diff,
        "git diff": diff,
        "git ls-tree": lambda line, **kwargs: listed(
            line, tree(next(word for word in line.split() if word == "HEAD" or word[1:2].isdigit()))),
    })


def test_6916_each_row_also_runs_the_cases_of_the_earlier_groups_that_added_or_changed_the_extended_file(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ran = []

    def probe(row, command):
        ran.append(sorted(argument for argument in command if "::" in argument))
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"

    def seam(name):
        return SEAM_DONE.replace("parse", name)

    def built(what):
        return REPLACEMENT_DONE.replace("reads a plan", what)

    def migrate(which):
        return MIGRATE_DONE.replace("the callers", f"the {which} callers")

    lines = [
        seam("parse"), built("reads a plan"), built("checks a plan"), migrate("first"),
        seam("dump"), built("writes a plan"), migrate("second"),
        seam("load"), built("has a neighbour"), migrate("third"),
        seam("emit"), built("drops a plan"), MIGRATE_OPEN,
    ]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]

    def commit(done, *written, case=None):
        ledger.write_text("".join(lines[:done] + opened[done:]), encoding="utf-8")
        for path in written:
            body = "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6))
            (tmp_path / path).write_text(f"{body}# {path} after {done}\n", encoding="utf-8")
        if case:
            (tmp_path / "tests" / f"test_{case}.py").write_text(f"def test_{case}():\n    pass\n", encoding="utf-8")
            written = (*written, f"tests/test_{case}.py")
        repo.add(".tdd/issue-7.md", *written)
        repo.commit(f"step {done}")

    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    repo.add("CLAUDE.md")
    commit(0, "existing.py")
    commit(1, case="pin_adder")
    commit(2, "component.py", case="adder")
    commit(3, "helper.py", case="adder_more")
    commit(4, "caller.py")
    commit(5, case="pin_changer")
    commit(6, "component.py", case="changer")
    commit(7, "caller.py")
    commit(8, case="pin_bystander")
    commit(9, "other.py", "existing.py", case="bystander")
    commit(10, "caller.py")
    commit(11, case="pin_ready")
    commit(12, "component.py", "existing.py", case="ready")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    feed_git_trees(repo, fake_processes)

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    cases = [f"tests/test_{name}.py::test_{name}" for name in ("adder", "adder_more", "changer", "ready")]
    assert (code, err, ran) == (0, "", [cases] * 5)


def test_6916_files_lists_no_record_under_tdd_as_a_file_the_ready_group_extended(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    ledger = records / "issue-7.md"
    lines = [
        SEAM_DONE,
        REPLACEMENT_DONE,
        MIGRATE_DONE.replace("the callers", "the first callers"),
        SEAM_DONE.replace("parse", "dump"),
        REPLACEMENT_DONE.replace("reads", "writes"),
        MIGRATE_OPEN,
    ]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]
    extended = ["component.py", ".tdd/issue-7-refactor-owed.md", ".tdd/issue-7-metrics.md"]

    def commit(done, *written):
        ledger.write_text("".join(lines[:done] + opened[done:]), encoding="utf-8")
        for path in written:
            (tmp_path / path).write_text(f"# {path} after {done}\n", encoding="utf-8")
        repo.add(".tdd/issue-7.md", *written)
        repo.commit(f"step {done}")

    commit(0)
    commit(1)
    commit(2, *extended)
    commit(3)
    commit(4)
    commit(5, *extended)
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    feed_git_trees(repo, fake_processes)

    code, out, _ = run_cli(replacement_proof, ["7", "--files"], cwd=tmp_path)

    assert (code, out.splitlines()) == (0, ["component.py"])


def test_6916_each_row_also_runs_the_cases_of_the_replacement_steps_after_an_earlier_groups_migrate_step(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ran = []

    def probe(row, command):
        ran.append(sorted(argument for argument in command if "::" in argument))
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"

    def seam(name):
        return SEAM_DONE.replace("parse", name)

    def built(what):
        return REPLACEMENT_DONE.replace("reads a plan", what)

    def migrate(which):
        return MIGRATE_DONE.replace("the callers", f"the {which} callers")

    lines = [
        seam("parse"), built("reads a plan"), migrate("first"),
        built("moves a caller again"), built("moves a caller once more"),
        seam("load"), built("has a neighbour"), migrate("second"),
        built("moves the neighbour's caller again"),
        seam("emit"), built("drops a plan"), MIGRATE_OPEN,
    ]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]

    def commit(done, *written, case=None):
        ledger.write_text("".join(lines[:done] + opened[done:]), encoding="utf-8")
        for path in written:
            body = "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6))
            (tmp_path / path).write_text(f"{body}# {path} after {done}\n", encoding="utf-8")
        if case:
            (tmp_path / "tests" / f"test_{case}.py").write_text(f"def test_{case}():\n    pass\n", encoding="utf-8")
            written = (*written, f"tests/test_{case}.py")
        repo.add(".tdd/issue-7.md", *written)
        repo.commit(f"step {done}")

    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    repo.add("CLAUDE.md")
    commit(0)
    commit(1, case="pin_adder")
    commit(2, "component.py", case="adder")
    commit(3, "caller.py")
    commit(4, "caller.py", case="adder_again")
    commit(5, "caller.py", case="adder_once_more")
    commit(6, case="pin_bystander")
    commit(7, "other.py", case="bystander")
    commit(8, "caller.py")
    commit(9, "caller.py", case="bystander_again")
    commit(10, case="pin_ready")
    commit(11, "component.py", case="ready")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    feed_git_trees(repo, fake_processes)

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    cases = [f"tests/test_{name}.py::test_{name}" for name in ("adder", "adder_again", "adder_once_more", "ready")]
    assert (code, err, ran) == (0, "", [cases] * 5)
    case_history = importlib.import_module("case_history")
    assert case_history.kept_answers is None

    def failing_probe(row, command):
        raise RuntimeError("the probe broke")

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", failing_probe)

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, "the probe broke" in err, case_history.kept_answers) == (2, True, None)


def test_6916_earlier_groups_js_case_file_also_holding_a_ready_groups_pin_exits_2_naming_it_and_runs_no_probe(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    lines = [
        SEAM_DONE,
        REPLACEMENT_DONE,
        MIGRATE_DONE.replace("the callers", "the first callers"),
        SEAM_DONE.replace("parse", "dump"),
        REPLACEMENT_DONE.replace("reads", "writes"),
        MIGRATE_OPEN,
    ]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]

    def commit(done, written):
        ledger.write_text("".join(lines[:done] + opened[done:]), encoding="utf-8")
        for path, text in written.items():
            (tmp_path / path).write_text(text, encoding="utf-8")
        repo.add(".tdd/issue-7.md", *written)
        repo.commit(f"step {done}")

    def component(after):
        return "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)) + f"# {after}\n"

    def case(name):
        return f'test("{name}", () => {{\n  expect({name}()).toBe(1);\n}});\n'

    shared = "tests/component.test.js"
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    repo.add("CLAUDE.md")
    commit(0, {})
    commit(1, {})
    commit(2, {"component.py": component("added"), shared: case("earlierOwn")})
    commit(3, {})
    commit(4, {shared: case("earlierOwn") + "\n" + case("readyPin")})
    commit(5, {"component.py": component("extended"), "tests/ready.test.js": case("readyOwn")})
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    feed_git_trees(repo, fake_processes)

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), shared in err, probed) == (2, 1, True, [])


def test_6916_the_replacement_steps_of_groups_after_the_ready_group_add_no_cases_to_the_proof(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ran = []

    def probe(row, command):
        ran.append(sorted(argument for argument in command if "::" in argument))
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    lines = [
        SEAM_DONE,
        REPLACEMENT_DONE,
        MIGRATE_DONE.replace("the callers", "the first callers"),
        SEAM_DONE.replace("parse", "dump"),
        REPLACEMENT_DONE.replace("reads", "writes"),
        MIGRATE_OPEN,
        SEAM_DONE.replace("parse", "load"),
        REPLACEMENT_DONE.replace("reads", "drops"),
        REPLACEMENT_DONE.replace("reads", "copies"),
        MIGRATE_DONE.replace("the callers", "the later callers"),
    ]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]
    ticked = set()

    def commit(name, *written, tick=None, case=None):
        ticked.add(tick)
        ledger.write_text("".join(lines[at] if at in ticked else opened[at] for at in range(len(lines))),
                          encoding="utf-8")
        for path in written:
            body = "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6))
            (tmp_path / path).write_text(f"{body}# {path} after {name}\n", encoding="utf-8")
        if case:
            (tmp_path / "tests" / f"test_{case}.py").write_text(f"def test_{case}():\n    pass\n", encoding="utf-8")
            written = (*written, f"tests/test_{case}.py")
        repo.add(".tdd/issue-7.md", *written)
        repo.commit(name)

    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    repo.add("CLAUDE.md")
    commit("plan", "existing.py")
    commit("pin the first", tick=0, case="pin_adder")
    commit("build the first", "component.py", tick=1, case="adder")
    commit("migrate the first", "caller.py", tick=2)
    commit("pin the ready", tick=3, case="pin_ready")
    commit("build the ready", "component.py", tick=4, case="ready")
    commit("build a later one ahead", "component.py", tick=7, case="later_done")
    commit("work since the last tick", "component.py", case="later_open")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    feed_git_trees(repo, fake_processes)

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    cases = [f"tests/test_{name}.py::test_{name}" for name in ("adder", "ready")]
    assert (code, err, ran) == (0, "", [cases] * 5)
