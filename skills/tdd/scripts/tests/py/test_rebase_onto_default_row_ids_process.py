"""Cases for the requirement row ids rebase_onto_default.py renumbers or refuses, with a real process."""
import importlib
import subprocess

import pytest

from rebase_onto_default_process_support import _4922_table


@pytest.fixture
def rebase_onto_default():
    return importlib.import_module("veri.rebase_onto_default")


@pytest.mark.process("git: a real clone whose branch added a requirement row the moved origin main also added under another unit")
def test_4922_a_branch_row_whose_id_the_new_base_took_is_renumbered_after_the_rebase(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def table(unit, rows):
        return f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n" + "".join(
            f"| {i} | {text} | because |\n" for i, text in rows) + "\n"

    def requirements(a_rows, b_rows):
        return table("a.md", a_rows) + table("b.md", b_rows)

    base = requirements([("PL1", "a one"), ("PL2", "a two"), ("PL3", "a three")],
                        [("PL4", "b one"), ("PL5", "b two"), ("PL6", "b three")])
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(base)
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "REQUIREMENTS.md").write_text(requirements(
        [("PL1", "a one"), ("PL2", "a two"), ("PL3", "a three")],
        [("PL4", "b one"), ("PL5", "b two"), ("PL6", "b three"), ("PL267", "the branch's row")]))
    git(clone, "commit", "-q", "-am", "docs: the run's row (#4922)")
    (seed / "REQUIREMENTS.md").write_text(requirements(
        [("PL1", "a one"), ("PL2", "a two"), ("PL3", "a three"), ("PL267", "main's row")],
        [("PL4", "b one"), ("PL5", "b two"), ("PL6", "b three")]))
    git(seed, "commit", "-q", "-am", "docs: another run's row (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    ids = [line.split("|")[1].strip() for line in (clone / "REQUIREMENTS.md").read_text().splitlines()
           if line.startswith("| PL")]
    rows = {line.split("|")[1].strip(): line.split("|")[2].strip()
            for line in (clone / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PL")}
    assert (code, sorted(ids) == sorted(set(ids)), rows.get("PL267"), rows.get("PL268"),
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, True, "main's row", "the branch's row", "")


@pytest.mark.process("git: a real clone whose branch holds rows the renumbering must leave alone beside one it must renumber")
def test_4922_rows_without_a_letters_then_digits_id_and_files_the_branch_did_not_change_are_left_alone(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    root_base = f"## a.md\n\n{head}| PL1 | one | because |\n\n"
    odd_rows = "| 12 | numeric id | because |\n| x-9 | dashed id | because |\n|\n| PL7\n"
    docs_base = f"## d.md\n\n{head}| PL1 | d one | because |\n| PL1 | d one again | because |\n".replace("\n", "\r\n").encode()
    docs_main = docs_base + b"| PL2 | d two | because |\r\n"
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "docs").mkdir()
    (seed / "REQUIREMENTS.md").write_text(root_base)
    (seed / "docs" / "REQUIREMENTS.md").write_bytes(docs_base)
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "REQUIREMENTS.md").write_text(root_base + f"## b.md\n\n{head}{odd_rows}| PL267 | the branch's row | because |\n")
    (clone / "sub").mkdir()
    new_file = f"## n.md\n\n{head}| PL267 | new file row | because |\n"
    (clone / "sub" / "REQUIREMENTS.md").write_text(new_file)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "docs: the run's rows (#4922)")
    (seed / "REQUIREMENTS.md").write_text(f"## c.md\n\n{head}| PL267 | main's row | because |\n\n" + root_base)
    (seed / "docs" / "REQUIREMENTS.md").write_bytes(docs_main)
    git(seed, "commit", "-q", "-am", "docs: another run's rows (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    text = (clone / "REQUIREMENTS.md").read_text()
    assert (code, "| PL267 | main's row |" in text, "| PL268 | the branch's row |" in text,
            odd_rows in text, (clone / "sub" / "REQUIREMENTS.md").read_text(),
            (clone / "docs" / "REQUIREMENTS.md").read_bytes(),
            git(clone, "log", "--format=%s", "--", "docs/REQUIREMENTS.md"),
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, True, True, True, new_file, docs_main, "docs: another run's rows (#2)\ninitial", "")


@pytest.mark.process("git: a real clone whose branch collides on a row ID in a nested REQUIREMENTS.md and in a file of another name")
def test_4922_a_collision_in_a_nested_requirements_file_is_renumbered_and_one_in_another_file_is_not(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    head = "| ID | Requirement | Why |\n|---|---|---|\n"

    def nested(a_extra="", b_extra=""):
        return (f"## a.md\n\n{head}| PL1 | a one | because |\n{a_extra}\n"
                f"## b.md\n\n{head}| PL2 | b one | because |\n{b_extra}")

    def notes(top="", bottom=""):
        return top + "x\n" * 8 + bottom

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "deep" / "er").mkdir(parents=True)
    (seed / "deep" / "er" / "REQUIREMENTS.md").write_text(nested())
    (seed / "notes.md").write_text(notes())
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "deep" / "er" / "REQUIREMENTS.md").write_text(nested(b_extra="| PL267 | the branch's row | because |\n"))
    (clone / "notes.md").write_text(notes(bottom="| PL267 | branch note | because |\n"))
    git(clone, "commit", "-q", "-am", "docs: the run's rows (#4922)")
    (seed / "deep" / "er" / "REQUIREMENTS.md").write_text(nested(a_extra="| PL267 | main's row | because |\n"))
    (seed / "notes.md").write_text(notes(top="| PL267 | main note | because |\n"))
    git(seed, "commit", "-q", "-am", "docs: another run's rows (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    text = (clone / "deep" / "er" / "REQUIREMENTS.md").read_text()
    other = (clone / "notes.md").read_text()
    assert (code, "| PL267 | main's row |" in text, "| PL268 | the branch's row |" in text,
            "| PL267 | main note |" in other, "| PL267 | branch note |" in other,
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, True, True, True, True, "")


def _4922_rebase(monkeypatch, tmp_path, run_cli, rebase_onto_default, base, branch, main):
    """Rebase a clone whose branch wrote <branch> over <base> onto an origin main that wrote <main>; the rebased file."""
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(base)
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "REQUIREMENTS.md").write_text(branch)
    git(clone, "commit", "-q", "-am", "docs: the run's rows (#4922)")
    (seed / "REQUIREMENTS.md").write_text(main)
    git(seed, "commit", "-q", "-am", "docs: another run's rows (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    return code, (clone / "REQUIREMENTS.md").read_text(), git(clone, "status", "--porcelain=v1", "--untracked-files=all")


@pytest.mark.process("git: a real clone whose branch reworded a row the moved origin main still holds under its ID")
def test_4922_a_row_the_branch_reworded_keeps_its_id_after_the_rebase(monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one"), ("PL2", "a two")], [("PL3", "b one")]
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", [("PL1", "a one"), ("PL2", "a two, reworded")]) + _4922_table("b.md", b),
        main=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL4", "main's row")]))

    assert (code, "| PL2 | a two, reworded |" in text, "| PL4 | main's row |" in text, "PL5" in text, status) == (
        0, True, True, False, "")


@pytest.mark.process("git: a real clone whose branch added two rows whose IDs the moved origin main also added")
def test_4922_two_branch_rows_whose_ids_the_new_base_took_get_two_distinct_free_ids(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL3", "branch three"), ("PL4", "branch four")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three"), ("PL4", "main four")]) + _4922_table("b.md", b))

    assert (code, "| PL3 | main three |" in text, "| PL4 | main four |" in text,
            "| PL5 | branch three |" in text, "| PL6 | branch four |" in text, status) == (0, True, True, True, True, "")


@pytest.mark.process("git: a real clone whose branch added a row under an ID the moved origin main does not hold")
def test_4922_a_branch_row_whose_id_the_new_base_does_not_hold_keeps_it_and_the_rebase_adds_no_commit(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL4", "branch four")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three")]) + _4922_table("b.md", b))
    commits = subprocess.run(["git", "-C", str(tmp_path / "clone"), "log", "--format=%s", "origin/main..HEAD"],
                             check=True, text=True, stdout=subprocess.PIPE).stdout.splitlines()

    assert (code, "| PL4 | branch four |" in text, "| PL3 | main three |" in text, "PL5" in text, commits, status) == (
        0, True, True, False, ["docs: the run's rows (#4922)"], "")


@pytest.mark.process("git: a real clone whose branch already holds a duplicate requirement ID before an unrelated rebase")
def test_5098_a_duplicate_id_the_branch_tip_already_held_exits_2_naming_it_and_its_file_and_adds_no_renumber_commit(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("X1", "A.")]))
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/5098-a-run")
    (clone / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("X1", "A.")]) + _4922_table("b.md", [("X1", "B.")]))
    git(clone, "commit", "-q", "-am", "docs: a duplicate within the branch (#5098)")
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    subjects = git(clone, "log", "--format=%s", "origin/main..HEAD").splitlines()
    assert (code, "X1" in err, "REQUIREMENTS.md" in err,
            "docs: renumber requirement rows the rebase base already holds" in subjects) == (2, True, True, False), err


@pytest.mark.process("git: a real clone whose branch repeats a row ID only in a tracked file other than REQUIREMENTS.md")
def test_5098_a_row_id_repeated_only_outside_a_requirements_file_is_not_refused_and_the_rebase_exits_0(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("X1", "A.")]))
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/5098-a-run")
    notes = _4922_table("a.md", [("X1", "A.")]) + _4922_table("b.md", [("X1", "B.")])
    (clone / "notes.md").write_text(notes)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "docs: notes repeating a row ID (#5098)")
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    rebased = git(clone, "merge-base", "--is-ancestor", "origin/main", "HEAD") == ""
    assert (code, rebased, (clone / "notes.md").read_text() == notes,
            git(clone, "log", "--format=%s", "origin/main..HEAD").splitlines()) == (
        0, True, True, ["docs: notes repeating a row ID (#5098)"]), err


@pytest.mark.process("git: a real clone whose branch added a (dropped) row under an ID the moved origin main also added")
def test_5098_a_dropped_row_whose_id_the_new_base_took_is_not_given_a_new_id_by_the_renumber(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    code, text, _ = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL3", "(dropped)")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three")]) + _4922_table("b.md", b))

    dropped = [line.split("|")[1].strip() for line in text.splitlines()
               if line.startswith("| PL") and line.split("|")[2].strip() == "(dropped)"]
    assert (code, "| PL3 | main three |" in text, dropped) == (0, True, ["PL3"]), text


@pytest.mark.process("git: a real clone whose branch base already held a duplicate requirement ID")
def test_5098_a_duplicate_id_the_branch_base_already_held_is_not_the_branchs_and_the_rebase_exits_0(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", [("PL1", "a one")]) + _4922_table("b.md", [("PL1", "b one")]),
        branch=_4922_table("a.md", [("PL1", "a one"), ("PL2", "a two")]) + _4922_table("b.md", [("PL1", "b one")]),
        main=_4922_table("a.md", [("PL1", "a one")]) + _4922_table("b.md", [("PL1", "b one"), ("PL3", "b three")]))

    assert (code, "| PL2 | a two |" in text, "| PL3 | b three |" in text, text.count("| PL1 |"), status) == (
        0, True, True, 2, ""), text


@pytest.mark.process("git: a real clone rebased twice after its (dropped) row kept an ID the moved origin main took")
def test_5098_a_second_rebase_after_a_dropped_row_kept_an_id_the_base_took_exits_0(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    first, _, _ = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL3", "(dropped)")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three")]) + _4922_table("b.md", b))
    seed, clone = tmp_path / "seed", tmp_path / "clone"
    (seed / "other.txt").write_text("another run's work\n")
    origin = str(tmp_path / "origin.git")
    for args in (["add", "-A"], ["commit", "-q", "-m", "feat: another run merged (#3)"], ["push", "-q", origin, "main"]):
        subprocess.run(["git", "-C", str(seed), *args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    second, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (first, second, (clone / "other.txt").is_file()) == (0, 0, True), err


@pytest.mark.process("git: a real clone whose branch deleted a REQUIREMENTS.md the moved origin main still holds")
def test_4922_a_branch_that_deleted_a_requirements_file_rebases_with_0_and_prints_both_shas(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "sub").mkdir()
    (seed / "sub" / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("PL1", "a one")]))
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    git(clone, "rm", "-q", "sub/REQUIREMENTS.md")
    git(clone, "commit", "-q", "-m", "docs: drop the sub requirements (#4922)")
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    pre, onto = git(clone, "rev-parse", "HEAD"), git(seed, "rev-parse", "HEAD")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (code, out, err, (clone / "sub" / "REQUIREMENTS.md").exists(), git(clone, "rev-parse", "HEAD~1"),
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, f"{pre}\n{onto}\n", "", False, onto, "")
