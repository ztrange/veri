"""Cases for case_history.cases_added, which replacement_proof.py reads a step's added cases through."""
import importlib
import os

import pytest

from replacement_proof_support import make_fed_commits
from repo_builder import commit_all, git, new_repo


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


def pytest_cases(*names):
    return "".join(f"def test_{name}():\n    assert '{name}'\n\n\n" for name in names)


def go_cases(*names):
    return "package parse\n" + "".join(
        f'\nfunc Test_{name}(t *testing.T) {{\n\tt.Log("{name}")\n}}\n' for name in names)


def shell_cases(*names):
    return "python3 - <<'PY'\n" + pytest_cases(*names) + "PY\n"


@pytest.mark.process("git commits in a scratch repository, then cases_added reading them back")
@pytest.mark.parametrize("write, held, added, moved, answers", [
    (pytest_cases, "tests/test_held.py", "tests/test_added.py", "tests/test_moved.py",
     (["tests/test_held.py::test_new"], ["tests/test_added.py::test_new"], ["tests/test_moved.py::test_old"])),
    (go_cases, "held_test.go", "added_test.go", "moved_test.go",
     (["held_test.go"], ["added_test.go"], ["moved_test.go"])),
    (shell_cases, "tests/held.sh", "tests/added.sh", "tests/moved.sh",
     (["tests/held.sh"], ["tests/added.sh"], ["tests/moved.sh"])),
], ids=["pytest", "go", "shell"])
@pytest.mark.parametrize("change", ["adds-case", "new-file", "renamed-file"])
def test_6647_cases_added_answers_the_cases_a_steps_commit_put_under_a_path(
    tmp_path, monkeypatch, change, write, held, added, moved, answers
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    new_repo(tmp_path, "tdd/7-x")
    (tmp_path / held).parent.mkdir(exist_ok=True)
    (tmp_path / held).write_text(write("old"), encoding="utf-8")
    commit_all(tmp_path, "plan")
    if change == "adds-case":
        (tmp_path / held).write_text(write("old", "new"), encoding="utf-8")
    elif change == "new-file":
        (tmp_path / added).write_text(write("new"), encoding="utf-8")
    else:
        git(tmp_path, "mv", held, moved)
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    commit_all(tmp_path, "feat: the step")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert answered == answers[["adds-case", "new-file", "renamed-file"].index(change)]


@pytest.mark.process("git commits in a scratch repository, then cases_added reading them back")
@pytest.mark.parametrize("write, held, literal", [
    (pytest_cases, "tests/test_held.py", "'old'"),
    (go_cases, "held_test.go", '"old"'),
    (shell_cases, "tests/held.sh", "'old'"),
], ids=["pytest", "go", "shell"])
def test_6647_cases_added_answers_nothing_for_a_steps_commit_that_only_edits_a_cases_body(
    tmp_path, monkeypatch, write, held, literal
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    new_repo(tmp_path, "tdd/7-x")
    (tmp_path / held).parent.mkdir(exist_ok=True)
    (tmp_path / held).write_text(write("old"), encoding="utf-8")
    commit_all(tmp_path, "plan")
    (tmp_path / held).write_text(write("old").replace(literal, "'edited body'"), encoding="utf-8")
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    commit_all(tmp_path, "feat: the step")
    assert git(tmp_path, "diff", "--name-only", "HEAD~1", "HEAD").splitlines() == [".tdd/issue-7.md", held]
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert answered == []


@pytest.mark.process("git commits in a scratch repository, then cases_added reading them back")
def test_6647_cases_added_answers_the_cases_added_to_a_changed_test_file_whose_name_is_not_utf8(
    tmp_path, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    new_repo(tmp_path, "tdd/7-x")
    path = os.fsdecode(b"tests/test_held_\xff.py")
    content = tmp_path / "content"

    def stage(*names):
        content.write_text(pytest_cases(*names), encoding="utf-8")
        blob = git(tmp_path, "hash-object", "-w", "content")
        git(tmp_path, "update-index", "--add", "--cacheinfo", "100644", blob, path)
        git(tmp_path, "add", ".tdd/issue-7.md")

    stage("old")
    git(tmp_path, "commit", "-qm", "plan")
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    stage("old", "new")
    git(tmp_path, "commit", "-qm", "feat: the step")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert answered == [f"{path}::test_new"]


def test_6647_cases_added_reads_no_file_the_steps_commit_did_not_change(
    tmp_path, monkeypatch, fed_commits
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    case_history = importlib.import_module("case_history")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    repo = fed_commits(branch="tdd/7-x")
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_held.py").write_text(pytest_cases("old"), encoding="utf-8")
    (tmp_path / "tests" / "test_untouched.py").write_text(pytest_cases("other"), encoding="utf-8")
    (tmp_path / "notes.md").write_text("Call print(x) to see it.\n", encoding="utf-8")
    repo.add(".tdd/issue-7.md", "tests/test_held.py", "tests/test_untouched.py", "notes.md")
    repo.commit("plan")
    (tmp_path / "tests" / "test_held.py").write_text(pytest_cases("old", "new"), encoding="utf-8")
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    repo.add(".tdd/issue-7.md", "tests/test_held.py")
    repo.commit("feat: the step")
    read = set()

    def spy_on(name):
        real = getattr(case_history, name)

        def spy(rev, path, *args, **kwargs):
            read.add(path)
            return real(rev, path, *args, **kwargs)

        monkeypatch.setattr(case_history, name, spy)

    spy_on("text_at")
    spy_on("cases_at")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert (answered, sorted(read & {"tests/test_untouched.py", "notes.md"})) == (["tests/test_held.py::test_new"], [])


def test_6647_cases_added_reads_at_each_steps_commit_only_the_files_that_commit_changed(
    tmp_path, monkeypatch, fed_commits
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    case_history = importlib.import_module("case_history")
    steps = [f"the new component reads {what} ⟦replacement⟧ ⟦criterion 1⟧" for what in ("a plan", "a ledger")]
    held = ["tests/test_first.py", "tests/test_second.py"]
    repo = fed_commits(branch="tdd/7-x")
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text("".join(f"- [ ] {step}\n" for step in steps), encoding="utf-8")
    (tmp_path / "tests").mkdir()
    for path in held:
        (tmp_path / path).write_text(pytest_cases("old"), encoding="utf-8")
    repo.add(".tdd/issue-7.md", *held)
    repo.commit("plan")
    commits = []
    for done, path in enumerate(held, 1):
        (tmp_path / path).write_text(pytest_cases("old", "new"), encoding="utf-8")
        ledger.write_text("".join(f"- [{'x' if at < done else ' '}] {step}\n" for at, step in enumerate(steps)),
                          encoding="utf-8")
        repo.add(".tdd/issue-7.md", path)
        repo.commit(f"feat: step {done}")
        commits.append(case_history.commit_of("HEAD"))
    read = set()

    def spy_on(name):
        real = getattr(case_history, name)

        def spy(rev, path, *args, **kwargs):
            read.add((rev, path))
            return real(rev, path, *args, **kwargs)

        monkeypatch.setattr(case_history, name, spy)

    spy_on("text_at")
    spy_on("cases_at")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added(steps, "7")

    at_commits = sorted((rev, path) for rev, path in read if rev != "HEAD" and path in held)
    assert (answered, at_commits) == (
        [f"{path}::test_new" for path in held],
        sorted((rev, path) for sha, path in zip(commits, held, strict=True) for rev in (sha, sha + "~1")),
    )
