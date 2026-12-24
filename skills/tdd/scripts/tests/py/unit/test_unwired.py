"""In-process cases for veri/unwired.py, the module unwired.sh is a shim over (#4121, PRD 032.6)."""
import importlib
import os

import pytest


@pytest.fixture
def unwired():
    return importlib.import_module("veri.unwired")


def range_git(fake_processes, added, tracked=()):
    """Answers the git calls of a run: the tree is a work tree, the base resolves, `diff --diff-filter=A` names
    <added>, `ls-files` lists <tracked> as the files git does not ignore, and `ls-tree` lists the <tracked> files
    not in <added> as the files of the branch base."""
    def answer(line, **kwargs):
        args = list(fake.argvs[-1])
        if args[:3] == ["git", "rev-parse", "--show-toplevel"]:
            return 0, os.getcwd() + "\n", ""
        if args[:2] == ["git", "rev-parse"]:
            return 0, "true\n", ""
        if args[:2] == ["git", "diff"]:
            return 0, "".join(f + "\0" for f in added), ""
        if args[:2] == ["git", "ls-files"]:
            return 0, "".join(f + "\0" for f in tracked), ""
        if args[:2] == ["git", "ls-tree"]:
            return 0, "".join(f + "\0" for f in tracked if f not in added), ""
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"git": answer})
    return fake


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def test_an_added_non_test_file_no_other_non_test_file_names_is_printed_and_exits_1(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"src/orphan.py": "x = 1\n", "src/used-one.py": "y = 2\n", "src/main.py": "import used_one\n",
            "tests/test_orphan.py": "import orphan\n", ".tdd/issue-7.md": ""}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/orphan.py", "src/used-one.py", "tests/test_orphan.py", ".tdd/issue-7.md"],
              list(tree))
    monkeypatch.chdir(tmp_path)
    assert (unwired.main(["base"]),) + tuple(capsys.readouterr()) == (1, "src/orphan.py\n", "")


def test_every_added_file_named_exits_0_printing_nothing_and_a_range_adding_none_exits_3(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"src/used.py": "y = 2\n", "src/main.py": "from used import y\n", "tests/test_new.py": "",
            ".tdd/issue-7.md": ""}
    write(tmp_path, tree)
    monkeypatch.chdir(tmp_path)
    results = []
    for added in (["src/used.py", "tests/test_new.py"], ["tests/test_new.py", ".tdd/issue-7.md"]):
        range_git(fake_processes, added, list(tree))
        results.append((unwired.main(["base"]),) + tuple(capsys.readouterr()))
    assert results == [(0, "", ""), (3, "", "")]


def test_added_prose_config_and_data_files_and_github_paths_nothing_names_are_skipped_and_exit_3(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"README.md": "# scratch\n", ".github/workflows/lint.yml": "on: push\n", "conf.json": "{}\n",
            "src/main.py": "x = 1\n"}
    write(tmp_path, tree)
    range_git(fake_processes, ["README.md", ".github/workflows/lint.yml", "conf.json"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (unwired.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_an_added_code_file_under_github_nothing_names_is_skipped_and_exits_3(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {".github/scripts/x.py": "y = 1\n", "src/main.py": "z = 1\n"}
    write(tmp_path, tree)
    range_git(fake_processes, [".github/scripts/x.py"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (unwired.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_accepted_files_are_not_printed_so_a_range_whose_every_unnamed_file_is_accepted_exits_0(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"pkg/a.go": "package pkg\n", "pkg/b.go": "package pkg\n", "db/0001_init.py": "x = 1\n",
            ".tdd/issue-7-unwired-accepted": "pkg/a.go\ndb/0001_init.py\n"}
    write(tmp_path, tree)
    monkeypatch.chdir(tmp_path)
    accepted = ".tdd/issue-7-unwired-accepted"
    results = []
    for added in (["pkg/a.go", "db/0001_init.py"], ["pkg/a.go", "pkg/b.go", "db/0001_init.py"]):
        range_git(fake_processes, added, list(tree))
        results.append((unwired.main(["--accepted", accepted, "base"]),) + tuple(capsys.readouterr()))
    range_git(fake_processes, ["pkg/a.go"], list(tree))
    results.append((unwired.main(["--accepted", ".tdd/none", "base"]),) + tuple(capsys.readouterr()))
    assert results == [(0, "", ""), (1, "pkg/b.go\n", ""), (1, "pkg/a.go\n", "")]


def test_the_stem_inside_the_added_file_itself_is_no_caller(tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"src/orphan.py": "def orphan():\n    return orphan\n", "src/main.py": "x = 1\n"}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/orphan.py"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (unwired.main(["base"]),) + tuple(capsys.readouterr()) == (1, "src/orphan.py\n", "")


def test_a_base_that_does_not_resolve_or_a_directory_that_is_no_work_tree_exits_2_with_one_stderr_line(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    monkeypatch.chdir(tmp_path)
    results = []
    for failing in ("--is-inside-work-tree", "--verify"):
        def answer(line, failing=failing, **kwargs):
            if failing in line or not line.startswith("git rev-parse"):
                return 128, "", "fatal: no\n"
            return 0, (str(tmp_path) if "--show-toplevel" in line else "true") + "\n", ""

        fake_processes.answers({"git": answer})
        results.append((unwired.main(["nope"]),) + tuple(capsys.readouterr()))
    assert results == [(2, "", "unwired: not a git work tree\n"), (2, "", "unwired: cannot resolve 'nope'\n")]


def test_a_directory_where_git_answers_false_for_inside_work_tree_exits_2_with_one_stderr_line(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    def answer(line, **kwargs):
        if line.startswith("git rev-parse --is-inside-work-tree"):
            return 0, "false\n", ""
        if line.startswith("git rev-parse"):
            return 0, "abc\n", ""
        return 128, "", "fatal: this operation must be run in a work tree\n"

    fake_processes.answers({"git": answer})
    monkeypatch.chdir(tmp_path)
    assert (unwired.main(["base"]),) + tuple(capsys.readouterr()) == (2, "", "unwired: not a git work tree\n")


def run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, added):
    """Writes <tree>, runs unwired.main over a range adding <added>, and returns (exit, stdout, stderr)."""
    write(tmp_path, tree)
    range_git(fake_processes, added, list(tree))
    monkeypatch.chdir(tmp_path)
    return (unwired.main(["base"]),) + tuple(capsys.readouterr())


def test_issue_5015_a_go_file_whose_function_a_same_directory_same_package_file_calls_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"internal/pkg/foo.go": "package pkg\n\nfunc Run() { send() }\n",
            "internal/pkg/foo_send.go": "package pkg\n\nfunc send() {}\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["internal/pkg/foo_send.go"]) == (0, "", "")


@pytest.mark.parametrize("tree, added", [
    ({"pkg/sender.go": "package pkg\n\nfunc dispatch() {}\n",
      "other/foo.go": "package pkg\n\nfunc Run() { dispatch() }\n"}, "pkg/sender.go"),
    ({"pkg/sender.go": "package pkg\n\nfunc dispatch() {}\n",
      "pkg/foo.go": "package main\n\nfunc Run() { dispatch() }\n"}, "pkg/sender.go"),
    ({"pkg/sender.go": "package pkg\n\nfunc dispatch() {}\n",
      "pkg/foo.tmpl": "package pkg\n\nfunc Run() { dispatch() }\n"}, "pkg/sender.go"),
    ({"pkg/sender.go": "func dispatch() {}\n", "pkg/foo.go": "func Run() { dispatch() }\n"}, "pkg/sender.go"),
    ({"pkg/sender.tmpl": "package pkg\n\nfunc dispatch() {}\n",
      "pkg/foo.go": "package pkg\n\nfunc Run() { dispatch() }\n"}, "pkg/sender.tmpl"),
], ids=["caller-in-another-directory", "caller-of-another-package", "caller-not-a-go-file",
        "added-file-without-a-package-clause", "added-file-not-a-go-file"])
def test_issue_5015_an_added_file_whose_only_callers_are_not_go_files_of_its_directory_and_package_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, added):
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, [added]) == (1, added + "\n", "")


def test_issue_5015_a_go_file_whose_method_on_a_receiver_a_package_file_calls_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"pkg/server.go": "package pkg\n\nfunc Run(s *Server) { s.dispatch() }\n",
            "pkg/sender.go": "package pkg\n\nfunc (s *Server) dispatch() {}\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, ["pkg/sender.go"]) == (0, "", "")


@pytest.mark.parametrize("declared, used", [
    ("type Envelope struct{}", "var e Envelope"), ("var Outbox = 1", "_ = Outbox"),
    ("const Limit = 1", "_ = Limit")], ids=["type", "var", "const"])
def test_issue_5015_a_go_file_whose_type_variable_or_constant_a_package_file_references_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes, declared, used):
    tree = {"pkg/server.go": "package pkg\n\nfunc Run() {\n\t" + used + "\n}\n",
            "pkg/sender.go": "package pkg\n\n" + declared + "\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, ["pkg/sender.go"]) == (0, "", "")


def test_issue_5015_a_go_file_whose_declared_function_only_it_calls_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"pkg/server.go": "package pkg\n\nfunc Run() {}\n",
            "pkg/sender.go": "package pkg\n\nfunc dispatch() { dispatch() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["pkg/sender.go"]) == (1, "pkg/sender.go\n", "")


@pytest.mark.parametrize("declared, used", [
    ("const (\n\tLimit = 1\n)", "_ = Limit"), ("var (\n\tOutbox = 1\n)", "_ = Outbox"),
    ("type (\n\tEnvelope struct{}\n)", "var e Envelope")], ids=["const-block", "var-block", "type-block"])
def test_issue_5015_a_go_file_whose_grouped_declaration_a_package_file_references_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes, declared, used):
    tree = {"pkg/foo.go": "package pkg\n\nfunc Run() {\n\t" + used + "\n}\n",
            "pkg/consts.go": "package pkg\n\n" + declared + "\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, ["pkg/consts.go"]) == (0, "", "")


def test_issue_5015_go_files_of_a_package_new_at_the_branch_base_calling_each_other_are_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"newpkg/alpha.go": "package newpkg\n\nfunc Ping() { Pong() }\n",
            "newpkg/beta.go": "package newpkg\n\nfunc Pong() { Ping() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["newpkg/alpha.go", "newpkg/beta.go"]) == (1, "newpkg/alpha.go\nnewpkg/beta.go\n", "")


def test_issue_5015_a_go_file_whose_only_shared_name_is_the_blank_identifier_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"pkg/foo.go": "package pkg\n\nfunc Run() {\n\t_, err := f()\n\t_ = err\n}\n",
            "pkg/check.go": "package pkg\n\nimport \"io\"\n\nvar _ io.Reader = (*T)(nil)\n\ntype T struct{}\n\n"
                            "func helper() {}\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["pkg/check.go"]) == (1, "pkg/check.go\n", "")


def test_issue_5015_a_struct_field_inside_a_type_block_is_not_a_declared_name(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"pkg/foo.go": "package pkg\n\nfunc Run() {}\n",
            "pkg/settings.go": "package pkg\n\ntype (\n\tCfg struct {\n\t\tRun int\n\t}\n)\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["pkg/settings.go"]) == (1, "pkg/settings.go\n", "")


def test_issue_5015_a_name_inside_a_call_a_var_block_opens_is_not_a_declared_name(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"pkg/foo.go": "package pkg\n\nfunc Run() { _ = A }\n",
            "pkg/vals.go": "package pkg\n\nvar (\n\tx = f(\n\t\tA,\n\t)\n)\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["pkg/vals.go"]) == (1, "pkg/vals.go\n", "")


def test_issue_5207_a_skills_graded_signature_file_nothing_names_is_skipped_and_exits_3(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {".claude/skills/x/GRADED": "x.md abc 2026-01-01 id t\n", "src/main.py": "x = 1\n"}
    write(tmp_path, tree)
    range_git(fake_processes, [".claude/skills/x/GRADED"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (unwired.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_issue_5207_a_skills_graded_file_beside_an_unnamed_code_file_prints_only_the_code_file_and_exits_1(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {".claude/skills/x/GRADED": "doc.md abc 2026-01-01 id t\n", "x.py": "x = 1\n", "src/main.py": "y = 1\n"}
    write(tmp_path, tree)
    range_git(fake_processes, [".claude/skills/x/GRADED", "x.py"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (unwired.main(["base"]),) + tuple(capsys.readouterr()) == (1, "x.py\n", "")


def test_issue_5914_a_go_file_whose_exported_function_a_file_of_another_package_calls_through_its_import_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "a/b.go": "package a\n\nfunc F() {}\n",
            "main.go": "package main\n\nimport \"example.com/m/a\"\n\nfunc main() { a.F() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, ["a/b.go"]) == (0, "", "")


def test_issue_5914_a_go_file_whose_declared_names_a_caller_importing_its_package_does_not_name_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "a/b.go": "package a\n\nfunc F() {}\n",
            "a/c.go": "package a\n\nfunc G() {}\n",
            "main.go": "package main\n\nimport \"example.com/m/a\"\n\nfunc main() { a.G() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["a/b.go"]) == (1, "a/b.go\n", "")


def test_issue_5914_a_go_file_whose_function_a_caller_qualifies_by_a_different_import_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "a/b.go": "package a\n\nfunc F() {}\n",
            "main.go": "package main\n\nimport \"example.com/other/a\"\n\nfunc main() { a.F() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["a/b.go"]) == (1, "a/b.go\n", "")


def test_issue_5914_a_go_file_whose_function_a_caller_calls_without_importing_its_package_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "a/b.go": "package a\n\nfunc F() {}\n",
            "main.go": "package main\n\nfunc main() { a.F() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["a/b.go"]) == (1, "a/b.go\n", "")


def test_issue_5914_a_go_file_whose_exported_function_a_caller_calls_through_an_aliased_import_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "a/b.go": "package a\n\nfunc F() {}\n",
            "main.go": "package main\n\nimport x \"example.com/m/a\"\n\nfunc main() { x.F() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, ["a/b.go"]) == (0, "", "")


def test_issue_5914_a_go_file_whose_function_a_caller_calls_by_the_package_name_when_it_imports_only_under_an_alias_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "a/b.go": "package a\n\nfunc F() {}\n",
            "main.go": "package main\n\nimport x \"example.com/m/a\"\n\nfunc main() { a.F() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["a/b.go"]) == (1, "a/b.go\n", "")


def test_issue_6240_a_chain_of_added_go_files_a_base_file_of_their_package_calls_into_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"cmd/app/main.go": "package main\n\nfunc main() { first() }\n",
            "cmd/app/a_third.go": "package main\n\nfunc third() {}\n",
            "cmd/app/b_second.go": "package main\n\nfunc second() { third() }\n",
            "cmd/app/c_first.go": "package main\n\nfunc first() { second() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["cmd/app/a_third.go", "cmd/app/b_second.go", "cmd/app/c_first.go"]) == (0, "", "")


def test_issue_6240_two_added_go_files_calling_only_each_other_beside_a_base_file_of_their_package_are_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"cmd/app/main.go": "package main\n\nfunc main() {}\n",
            "cmd/app/alpha.go": "package main\n\nfunc Ping() { Pong() }\n",
            "cmd/app/beta.go": "package main\n\nfunc Pong() { Ping() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["cmd/app/alpha.go", "cmd/app/beta.go"]) == (1, "cmd/app/alpha.go\ncmd/app/beta.go\n", "")


def test_issue_6240_an_added_go_file_whose_only_caller_is_wired_by_its_stem_alone_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"newpkg/alpha.go": "package newpkg\n\nfunc alpha() { Pong() }\n",
            "newpkg/beta.go": "package newpkg\n\nfunc Pong() { alpha() }\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["newpkg/alpha.go", "newpkg/beta.go"]) == (1, "newpkg/beta.go\n", "")


def test_issue_6240_an_added_go_file_called_by_an_added_file_of_its_new_package_that_another_package_imports_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "main.go": "package main\n\nimport \"example.com/m/shapes\"\n\nfunc main() { shapes.Draw() }\n",
            "shapes/outline.go": "package shapes\n\nfunc Draw() { fill() }\n",
            "shapes/paint.go": "package shapes\n\nfunc fill() {}\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["shapes/outline.go", "shapes/paint.go"]) == (0, "", "")


def test_issue_6240_of_two_added_root_go_files_only_the_one_nothing_imports_and_calls_is_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "cmd/app/main.go": "package main\n\nimport \"example.com/m\"\n\nfunc main() { m.Draw() }\n",
            "outline.go": "package m\n\nfunc Draw() {}\n",
            "spare.go": "package m\n\nfunc Extra() {}\n"}
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree,
                  ["outline.go", "spare.go"]) == (1, "spare.go\n", "")


def test_issue_6240_an_added_root_go_file_a_base_root_file_of_its_package_calls_is_not_printed(
        tmp_path, monkeypatch, capsys, unwired, fake_processes):
    tree = {"go.mod": "module example.com/m\n\ngo 1.21\n",
            "main.go": "package main\n\nfunc main() { Extra() }\n",
            "helper.go": "package main\n\nfunc Extra() {}\n"}
    answered = unwired.git.out

    def refusing_the_filesystem_root(*args, **kwargs):
        if args[0] == "ls-tree" and "/" in args:
            raise unwired.git.GitFailed(args, 128, "fatal: /: '/' is outside repository")
        return answered(*args, **kwargs)

    monkeypatch.setattr(unwired.git, "out", refusing_the_filesystem_root)
    assert run_go(tmp_path, monkeypatch, capsys, unwired, fake_processes, tree, ["helper.go"]) == (0, "", "")
