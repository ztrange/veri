"""The signatures that stamp graded prose, pinned as exact values, and the prose-owed listing built on them.

A signature that drifts re-opens every graded unit (prose-owed lists it as owed), so the digests below are literal:
changing the formula, a unit's text cut or the grader.conf parse must change them on purpose, never by a refactor."""
import hashlib
import importlib
import importlib.util
import os
import shutil
import sys
from pathlib import Path

import pytest

MODEL = "grader-model-1"

UNITS = {
    "plain.md": "The widget is blue.\n",
    "no-newline.md": "The widget is blue.",
    "empty.md": "",
    "sections.md": "# Top\nintro\n## Part one\nfirst\n```\n## Part two\ndecoy\n```\n## Part two\nsecond\nline\n## Part three\nthird\n",
    "unicode.md": "Der Käfer ist blau — 青い.\n",
}
UNIT_NAMES = ["plain.md", "no-newline.md", "empty.md", "sections.md#Part two", "sections.md#Part one",
              "unicode.md"]
ROW = "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n| A2 | It is round \\| flat. | because |\n"

PINS = {
    "plain.md": "3a0cd88c3f8b7b366e8dd51e6228a17c7f12d5aa52d7f0a1c4818e64260b79d2",
    "no-newline.md": "34c9a41856a9f1f37b97ff4a0073979b80c3d4e59ab7ee587d51d64f4c0d8821",
    "empty.md": "0dfad5ea9d8e0285c5d1e4b6c224bb16f562599b3e6860ac75a6b9bd6dcc7a93",
    "sections.md#Part two": "57265dd0e3b29a981fdeb5eb18d691d784ec2053f668b6c8fb2fe61377ecd5fe",
    "sections.md#Part one": "539b30f097346c6be960d3a7191c6e63c04a0d1568ec23efbe7ad1309753cbc9",
    "unicode.md": "03367441b15ed2d415bb2d8747b74b7c707763923136148fd07b90940e3e91b3",
}


@pytest.fixture
def grade_prose(monkeypatch):
    module = importlib.import_module("veri.grade_prose")
    monkeypatch.setattr(module, "grader_model", lambda: MODEL)
    return module


def _tree(root):
    for name, text in UNITS.items():
        (root / name).write_text(text)
    (root / "REQUIREMENTS.md").write_text("".join(f"## {unit}\n\n{ROW}\n" for unit in UNIT_NAMES))


@pytest.mark.parametrize("unit", UNIT_NAMES)
def test_the_signature_of_a_fixed_unit_is_the_pinned_digest(tmp_path, monkeypatch, grade_prose, unit):
    _tree(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert grade_prose.signature("REQUIREMENTS.md", unit) == PINS[unit]


def test_the_signature_is_the_sha256_of_the_unit_text_the_claims_and_the_model_joined_by_nul(tmp_path, monkeypatch, grade_prose):
    _tree(tmp_path)
    monkeypatch.chdir(tmp_path)
    claims = "A1\tThe widget is blue.\nA2\tIt is round | flat.\n"

    expected = hashlib.sha256(("\0".join(["The widget is blue.\n", claims, MODEL])).encode("utf-8")).hexdigest()

    assert grade_prose.signature("REQUIREMENTS.md", "plain.md") == expected


def test_the_grader_model_is_the_first_value_line_of_grader_conf(tmp_path, monkeypatch):
    module = importlib.import_module("veri.grade_prose")
    scripts = tmp_path / "skills" / "tdd" / "scripts"
    scripts.mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("# comment\n\nmodel = 'claude-x-4'\nother=ignored\n")
    monkeypatch.setattr(module, "SCRIPTS", str(scripts))

    assert module.grader_model() == "claude-x-4"


def test_the_graded_path_is_the_skills_graded_file_or_the_one_beside_the_unit(grade_prose):
    assert importlib.import_module("veri.graded_file").graded_path("skills/tdd/SKILL.md#x") == str(Path("skills/tdd/GRADED"))
    assert importlib.import_module("veri.graded_file").graded_path("docs/adr/0001-demo.md") == str(Path("docs/adr/GRADED"))
    assert importlib.import_module("veri.graded_file").graded_path("README.md") == "GRADED"


def test_signer_runs_the_trees_own_copy_of_grade_prose_when_the_tree_has_one(tmp_path, monkeypatch, grade_prose):
    _tree(tmp_path)
    own = Path(grade_prose.__file__)
    tree_file = tmp_path / "skills" / "tdd" / "scripts" / "veri" / "grade_prose.py"
    tree_file.parent.mkdir(parents=True)
    shutil.copy(own, tree_file)
    tree_file.write_text(tree_file.read_text() + "\nTREE_COPY = True\n")
    monkeypatch.chdir(tmp_path)

    tree = grade_prose.signer()

    tree.grader_model = lambda: MODEL
    assert tree is not grade_prose and tree.TREE_COPY is True
    assert tree.signature("REQUIREMENTS.md", "plain.md") == grade_prose.signature("REQUIREMENTS.md", "plain.md")


def test_signer_loads_a_trees_grade_prose_that_imports_a_sibling_the_running_dir_lacks(
        tmp_path, monkeypatch, grade_prose, request):
    _tree(tmp_path)
    tree_dir = tmp_path / "skills" / "tdd" / "scripts" / "veri"
    tree_dir.mkdir(parents=True)
    (tree_dir / "tree_only_sibling.py").write_text("MARK = 'from the tree'\n")
    (tree_dir / "grade_prose.py").write_text(
        "import tree_only_sibling\n" + Path(grade_prose.__file__).read_text())
    request.addfinalizer(lambda: sys.modules.pop("tree_only_sibling", None))
    monkeypatch.chdir(tmp_path)

    tree = grade_prose.signer()

    tree.grader_model = lambda: MODEL
    assert tree.tree_only_sibling.MARK == "from the tree"
    assert str(tree_dir) not in sys.path
    assert tree.signature("REQUIREMENTS.md", "plain.md") == PINS["plain.md"]


def _restore_modules_on_teardown(request):
    before = dict(sys.modules)

    def restore():
        for name in set(sys.modules) - set(before):
            del sys.modules[name]
        sys.modules.update(before)
    request.addfinalizer(restore)


def test_signer_leaves_no_module_it_loaded_from_the_trees_dir_in_sys_modules(
        tmp_path, monkeypatch, grade_prose, request):
    """A sibling only the tree has must not stay importable by the running process after signer() returns."""
    _tree(tmp_path)
    tree_dir = tmp_path / "skills" / "tdd" / "scripts" / "veri"
    tree_dir.mkdir(parents=True)
    (tree_dir / "tree_only_sibling.py").write_text("MARK = 'from the tree'\n")
    (tree_dir / "grade_prose.py").write_text(
        "import tree_only_sibling\n" + Path(grade_prose.__file__).read_text())
    _restore_modules_on_teardown(request)
    monkeypatch.chdir(tmp_path)

    tree = grade_prose.signer()

    assert tree.tree_only_sibling.MARK == "from the tree"
    assert "tree_only_sibling" not in sys.modules


def test_a_lazy_import_after_signer_still_resolves_to_the_running_dirs_copy_of_a_sibling_the_tree_also_has(
        tmp_path, monkeypatch, grade_prose, request):
    _tree(tmp_path)
    tree_dir = tmp_path / "skills" / "tdd" / "scripts" / "veri"
    tree_dir.mkdir(parents=True)
    (tree_dir / "graded_file.py").write_text("MARK = 'from the tree'\n")
    (tree_dir / "grade_prose.py").write_text(
        "import graded_file\n" + Path(grade_prose.__file__).read_text())
    _restore_modules_on_teardown(request)
    monkeypatch.delitem(sys.modules, "graded_file", raising=False)
    monkeypatch.chdir(tmp_path)

    grade_prose.signer()
    import graded_file

    assert not hasattr(graded_file, "MARK")
    assert Path(graded_file.__file__).parent == Path(grade_prose.__file__).parent


@pytest.mark.parametrize("split_off", ["graded_file", "grader_leaf"])
def test_a_pre_split_snapshot_can_load_this_grade_prose_for_its_stamp_formula(
        tmp_path, monkeypatch, grade_prose, split_off):
    """A run pinned to a snapshot older than the split has no graded_file or grader_leaf, yet its signer() loads the
    tree's grade_prose.py by path: the stamp formula must load and sign without them."""
    _tree(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(sys.modules, split_off, None)
    spec = importlib.util.spec_from_file_location("tree_grade_prose", grade_prose.__file__)
    tree = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(tree)

    tree.grader_model = lambda: MODEL
    assert tree.signature("REQUIREMENTS.md", "plain.md") == PINS["plain.md"]


def test_signer_is_the_running_module_when_the_tree_has_no_copy(tmp_path, monkeypatch, grade_prose):
    monkeypatch.chdir(tmp_path)

    assert grade_prose.signer() is grade_prose


def _graded(root, lines):
    (root / "GRADED").write_text("".join(line + "\n" for line in lines))


def test_prose_owed_lists_the_stale_and_the_unsigned_units_and_the_orphan_and_not_the_current_one(
        tmp_path, monkeypatch, run_cli, grade_prose):
    owed = importlib.import_module("veri.prose_owed")
    _tree(tmp_path)
    (tmp_path / "REQUIREMENTS.md").write_text("".join(f"## {unit}\n\n{ROW}\n" for unit in ["plain.md", "empty.md", "unicode.md"]))
    _graded(tmp_path, [f"plain.md {PINS['plain.md']} 2026-01-01 g1 t1", "empty.md deadbeef 2026-01-01 g2 t1",
                       "gone.md cafe 2026-01-01 g3 t1"])

    code, out, err = run_cli(owed, [str(tmp_path)])

    assert (code, out.split("\n")[:-1]) == (1, ["empty.md", "unicode.md", "gone.md (orphan)"]), (code, out, err)


def test_resign_rewrites_only_the_line_of_that_unit_carrying_that_signature(tmp_path, monkeypatch):
    graded_file = importlib.import_module("veri.graded_file")
    _graded(tmp_path, ["plain.md old 2026-01-01 g1 t1", "empty.md old 2026-01-01 g2 t1",
                       "plain.md other 2026-01-01 g3 t1"])
    monkeypatch.chdir(tmp_path)

    graded_file.resign("plain.md", "old", "new")

    assert (tmp_path / "GRADED").read_text().splitlines() == [
        "plain.md new 2026-01-01 g1 t1", "empty.md old 2026-01-01 g2 t1", "plain.md other 2026-01-01 g3 t1"]


def test_record_graded_stamps_the_first_twelve_hex_digits_of_the_grader_template_hash(tmp_path, monkeypatch):
    graded_file = importlib.import_module("veri.graded_file")
    template = hashlib.sha256(importlib.import_module("veri.grader_leaf").GRADER_INSTRUCTIONS.encode("utf-8")).hexdigest()
    monkeypatch.chdir(tmp_path)

    graded_file.record_graded("plain.md", "sig", "gid")

    assert (tmp_path / "GRADED").read_text().split()[4] == template[:12]


def test_convert_resigns_a_listed_unit_graded_under_the_running_formula_to_the_trees_signature(
        tmp_path, monkeypatch, grade_prose):
    _tree(tmp_path)
    tree_dir = tmp_path / "skills" / "tdd" / "scripts" / "veri"
    tree_dir.mkdir(parents=True)
    (tree_dir / "grade_prose.py").write_text(
        Path(grade_prose.__file__).read_text()
        + "\ngrader_model = lambda: 'grader-model-1'\n_old = stamp\ndef stamp(parts):\n    return _old(parts + ['x'])\n")
    (tmp_path / "REQUIREMENTS.md").write_text(f"## plain.md\n\n{ROW}\n")
    _graded(tmp_path, [f"plain.md {PINS['plain.md']} 2026-01-01 g1 t1"])
    monkeypatch.chdir(tmp_path)
    tree_sig = grade_prose.signer().signature("REQUIREMENTS.md", "plain.md")

    code = grade_prose.convert("REQUIREMENTS.md")

    assert (code, tree_sig != PINS["plain.md"], (tmp_path / "GRADED").read_text()) == (
        None, True, f"plain.md {tree_sig} 2026-01-01 g1 t1\n")


def test_signer_compares_the_trees_grade_prose_by_bytes_not_by_size_and_mtime(tmp_path, monkeypatch, grade_prose):
    _tree(tmp_path)
    own = Path(grade_prose.__file__)
    tree_file = tmp_path / "skills" / "tdd" / "scripts" / "veri" / "grade_prose.py"
    tree_file.parent.mkdir(parents=True)
    text = own.read_text()
    tree_file.write_text(text.replace("entry point", "entry_point", 1))
    os.utime(tree_file, ns=(own.stat().st_atime_ns, own.stat().st_mtime_ns))
    assert (tree_file.stat().st_size, tree_file.stat().st_mtime_ns) == (own.stat().st_size, own.stat().st_mtime_ns)
    monkeypatch.chdir(tmp_path)

    tree = grade_prose.signer()

    assert tree is not grade_prose and "entry_point" in tree.__doc__
