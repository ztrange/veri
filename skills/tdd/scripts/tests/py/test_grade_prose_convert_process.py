"""Cases for grade-prose.sh that start a real process: the tree's signature formula and --convert."""
import os
import re
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from grade_prose_process_support import PROSE, REQUIREMENTS, SCRIPTS, STUB


@pytest.mark.process("grade-prose.sh launching a stub claude, then the tree's own prose-owed.sh")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_a_unit_graded_on_a_tree_carrying_its_own_signature_formula_is_still_owed_nothing_by_that_trees_prose_owed(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    # prompts/ stays out: copied without its REQUIREMENTS.md, each prompt file would print `(no rows)` (#4384).
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md", "prompts"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}

    graded = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    assert (graded.returncode, owed.returncode, owed.stdout.split()) == (0, 0, []), \
        (graded.returncode, graded.stderr, owed.returncode, owed.stdout, owed.stderr)


@pytest.mark.process("grade-prose.sh launching a stub claude against a tree whose own signature raises")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_a_passing_grade_whose_tree_formula_cannot_be_obtained_writes_no_line_and_names_the_disagreement(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    raise RuntimeError(\"tree-formula-broken\")"))
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}

    graded = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)

    named = ("signature-formula-disagreement" in graded.stderr, "guide/unit.md" in graded.stderr,
             re.search(r"\b[0-9a-f]{64}\b", graded.stderr) is not None)
    assert (graded.returncode, graded.stdout, named, (tmp_path / "guide" / "GRADED").exists()) == (2, "", (True, True, True), False), \
        (graded.returncode, graded.stdout, graded.stderr)


@pytest.mark.process("grade-prose.sh --convert against a tree whose own signature raises")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_on_a_tree_whose_signature_raises_exits_2_naming_the_disagreement_and_the_unit_and_leaves_graded_byte_identical(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    raise RuntimeError(\"tree-formula-broken\")"))
    before = (tmp_path / "guide" / "GRADED").read_bytes()

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)

    named = ("signature-formula-disagreement" in converted.stderr, "guide/unit.md" in converted.stderr)
    assert (converted.returncode, named, (tmp_path / "guide" / "GRADED").read_bytes()) == (2, (True, True), before), \
        (converted.returncode, converted.stdout, converted.stderr)


@pytest.mark.process("grade-prose.sh --convert against a tree whose own signature formula differs")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_resigns_the_listed_unit_under_the_trees_formula_and_leaves_a_same_signed_unlisted_units_line_byte_identical(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "guide" / "other.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    graded_file = tmp_path / "guide" / "GRADED"
    listed_line = graded_file.read_text().splitlines()[0]
    unlisted_line = listed_line.replace("guide/unit.md", "guide/other.md", 1)
    graded_file.write_text(listed_line + "\n" + unlisted_line + "\n")
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    lines = graded_file.read_text().splitlines()
    assert (converted.returncode, "guide/unit.md" in owed.stdout.split(), lines[1:], lines[0] != listed_line) == (0, False, [unlisted_line], True), \
        (converted.returncode, converted.stderr, owed.stdout, lines)


@pytest.mark.process("grade-prose.sh --convert against a tree whose own grade_prose.py differs only by a comment")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_4336_convert_leaves_the_graded_file_of_a_unit_both_formulas_sign_alike_untouched_bytes_and_mtime(tmp_path):
    import os
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    module = tree_scripts / "veri" / "grade_prose.py"
    module.write_text(module.read_text() + "\n# the same formula, in a file whose content differs\n")
    graded_file = tmp_path / "guide" / "GRADED"
    os.utime(graded_file, ns=(1_000_000_000_000_000_000, 1_000_000_000_000_000_000))
    before = (graded_file.read_bytes(), graded_file.stat().st_mtime_ns)

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)

    after = (graded_file.read_bytes(), graded_file.stat().st_mtime_ns)
    assert (converted.returncode, after == before) == (0, True), (converted.returncode, converted.stderr, before, after)


@pytest.mark.process("grade-prose.sh --convert against a listed unit whose GRADED line is stale under both formulas")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_leaves_a_listed_units_stale_graded_line_byte_identical_and_the_unit_owed(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    graded_file = tmp_path / "guide" / "GRADED"
    fields = graded_file.read_text().splitlines()[0].split(" ")
    fields[1] = "0" * len(fields[1])
    graded_file.write_text(" ".join(fields) + "\n")
    before = graded_file.read_bytes()
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    assert (converted.returncode, graded_file.read_bytes(), "guide/unit.md" in owed.stdout.split()) == (0, before, True), \
        (converted.returncode, converted.stderr, owed.stdout, graded_file.read_text())


@pytest.mark.process("grade-prose.sh --convert in a tree with no root REQUIREMENTS.md")
def test_2483_convert_in_a_tree_with_no_root_requirements_md_exits_0_with_nothing_on_stderr(tmp_path):
    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25,
                               env={"VERI_HOME": os.environ["VERI_HOME"],
                                    "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path),
                                    "VERI_VENV": INTERPRETER_VENV})

    assert (converted.returncode, converted.stderr) == (0, ""), (converted.returncode, converted.stderr)


@pytest.mark.process("grade-prose.sh --convert against a tree listing units only in a per-directory REQUIREMENTS.md")
@pytest.mark.tree_audit("copies the skill's scripts into a scratch tree")
def test_2483_convert_resigns_a_unit_listed_only_in_a_per_directory_requirements_md_with_no_root_list(tmp_path):
    import shutil

    tree_scripts = tmp_path / "skills" / "tdd" / "scripts"
    shutil.copytree(SCRIPTS, tree_scripts, ignore=shutil.ignore_patterns("tests", "__pycache__", "REQUIREMENTS.md"))
    shutil.copy(SCRIPTS.parent / "grader.conf", tmp_path / "skills" / "tdd" / "grader.conf")
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "guide" / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(tmp_path / "record.txt")}
    signed = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "guide/REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=25, env=env)
    assert signed.returncode == 0, signed.stderr
    graded_file = tmp_path / "guide" / "GRADED"
    before = graded_file.read_text()
    module = tree_scripts / "veri" / "grade_prose.py"
    source = module.read_text()
    formula = "parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]"
    assert formula in source
    module.write_text(source.replace(formula, formula + "\n    parts.append(\"tree-formula\")"))

    converted = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--convert"], cwd=tmp_path,
                               capture_output=True, text=True, timeout=25, env=env)
    owed = subprocess.run([str(tree_scripts / "prose-owed.sh"), str(tmp_path)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=25, env=env)

    assert (converted.returncode, graded_file.read_text() != before, "guide/unit.md" in owed.stdout.split()) == (0, True, False), \
        (converted.returncode, converted.stderr, owed.stdout, graded_file.read_text())
