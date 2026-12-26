"""Source-text audit of SKILL.md: no `gh issue`, `gh pr`, `gh repo` or `gh auth status` call, each of which goes through GraphQL.

Each case's subject is source text: SKILL.md, planted or shipped, read as text.
"""
import ast
import re

import pytest

GH_CALL = re.compile(r"(^|[^A-Za-z0-9_.-])gh\s+((issue|pr|repo)(\s|$)|auth\s+status([^A-Za-z0-9_-]|$))")


def calls(skill):
    return [
        f"SKILL.md:{number} calls a gh subcommand that goes through GraphQL: {line}"
        for number, line in enumerate(skill.read_text(encoding="utf-8", errors="surrogateescape").splitlines(), 1)
        if GH_CALL.search(line)
    ]


def plant(tmp_path, call):
    skill = tmp_path / "SKILL.md"
    skill.write_text("\n".join(["# Procedure", "", f"- `{call}` succeeds."]) + "\n", encoding="utf-8")
    return skill


def test_a_gh_auth_status_call_planted_in_skill_md_is_named_as_file_line_and_a_clean_one_passes(tmp_path):
    """Its subject is source text: a planted SKILL.md, read as text."""
    found = calls(plant(tmp_path, "gh auth status"))
    clean = calls(plant(tmp_path, "gh api user"))

    assert ([f.split(" ")[0] for f in found], clean) == (["SKILL.md:3"], [])


def is_gh(node):
    return isinstance(node, ast.Constant) and node.value == "gh"


def starts_gh(node):
    if isinstance(node, ast.List):
        return bool(node.elts) and is_gh(node.elts[0])
    if not isinstance(node, ast.Call):
        return False
    func = ast.unparse(node.func)
    if func in ("subprocess.run", "subprocess.Popen", "subprocess.check_output", "subprocess.check_call", "subprocess.call"):
        return any(isinstance(a, ast.Tuple) and any(map(is_gh, a.elts[:1])) for a in node.args[:1])
    bounded = any(k.arg == "run" and ast.unparse(k.value) == "github.bounded" for k in node.keywords)
    return func in ("fused.call", "fused.checked", "fused.run_script") and any(map(is_gh, node.args)) and not bounded


def gh_starts(package):
    return gh_starts_in(
        (module.name, ast.parse(module.read_text(encoding="utf-8", errors="surrogateescape")))
        for module in sorted(package.glob("*.py")))


def gh_starts_in(trees):
    """`trees` is (file name, parsed tree) pairs."""
    found = []
    for name, tree in trees:
        if name == "github.py":
            continue
        for node in ast.walk(tree):
            if starts_gh(node):
                found.append(f"{name}:{node.lineno} starts a gh process outside the GitHub port")
    return found


def test_a_gh_process_started_outside_github_py_is_named_as_file_line_and_the_shipped_tree_passes_1974(tmp_path):
    """Its subject is source text: a planted package, read as text."""
    (tmp_path / "offender.py").write_text("import subprocess\n\nsubprocess.run(['gh', 'api', 'user'])\n", encoding="utf-8")
    (tmp_path / "github.py").write_text("import subprocess\n\nsubprocess.run(['gh', 'api', 'user'])\n", encoding="utf-8")

    assert [f.split(" ")[0] for f in gh_starts(tmp_path)] == ["offender.py:3"]


@pytest.mark.tree_audit("every module under skills/tdd/scripts/veri/")
def test_no_module_but_github_py_starts_a_gh_process_1974(veri_modules_index):
    assert gh_starts_in((f"{name}.py", veri_modules_index.tree(name)) for name in veri_modules_index.names) == []
