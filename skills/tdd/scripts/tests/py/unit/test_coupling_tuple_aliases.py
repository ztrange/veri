"""In-process cases for veri/coupling.py: a tuple's script name reaching a call through an alias or attribute (#6510)."""
import importlib

import pytest
from coupling_support import range_git, write


@pytest.fixture
def coupling():
    return importlib.import_module("veri.coupling")


@pytest.mark.parametrize("call", [
    'run(\n    args=N\n)\n',
    'M = K = N\nrun(M)\n',
    'self.m = N\nrun(self.m)\n',
], ids=["keyword alone on its line", "chained alias", "attribute alias"])
def test_a_script_name_in_a_tuple_passed_by_a_keyword_line_or_a_chained_or_attribute_alias_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("held", [
    'N = ("a.py",)\nM = N\nrun(M)\n',
    'N = ["a.py"]\nM = N\nrun(M)\n',
    'N = ("a.py",)\nM = N\nK = M\nrun(K)\n',
    'N = ["a.py"]\nM = N\nK = M\nrun(K)\n',
], ids=["tuple alias", "list alias", "tuple second alias", "list second alias"])
def test_a_script_name_in_a_tuple_or_list_whose_alias_is_passed_whole_to_a_call_is_still_counted_6510(
        held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": held}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("assignment", [
    'N = (\n    "c.sh", "a.py",\n)\n',
    'N = [\n    "c.sh", "a.py",\n]\n',
], ids=["tuple", "list"])
def test_a_script_name_in_a_tuple_or_list_assigned_over_several_lines_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_a_script_name_in_a_tuple_assigned_by_a_chained_assignment_to_names_never_passed_makes_no_pair_exit_3_6510(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'A = B = ("a.py",)\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("call", ["run(A)\n", "run(B)\n"], ids=["first name", "second name"])
def test_a_script_name_in_a_tuple_assigned_by_a_chained_assignment_with_either_name_passed_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'A = B = ("a.py",)\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("assignment", ['N = ("a.py",)\n', 'N = ["a.py"]\n'], ids=["tuple", "list"])
def test_a_script_name_in_a_tuple_or_list_passed_whole_to_a_call_in_a_python_file_that_does_not_parse_is_still_counted_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment + 'run(N)\nprint "x"\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("held", [
    'class C:\n    N = ("a.py",)\n\n    def f(self):\n        run(self.N)\n',
    'class C:\n    N = ["a.py"]\n\n    @classmethod\n    def f(cls):\n        run(cls.N)\n',
    'class C:\n    N = ("a.py",)\n\n\nrun(C.N)\n',
], ids=["through self", "through cls", "through the class name"])
def test_a_script_name_in_a_tuple_or_list_held_as_a_class_attribute_and_passed_whole_is_still_counted_6510(
        held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": held}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("call", [
    'run((N,))\n',
    'run((x, N))\n',
    'run(x or (N, 1))\n',
    'run(N if y else x)\n',
], ids=["tuple alone", "tuple after another element", "tuple behind an or", "first branch of a conditional"])
def test_a_script_name_in_a_tuple_reaching_a_call_inside_a_tuple_or_as_a_first_branch_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("alias", [
    'M: tuple = N\n',
    'M, K = N, 1\n',
    'M += N\n',
    '(M := N)\n',
], ids=["annotated", "unpacking", "augmented", "walrus"])
def test_a_script_name_in_a_tuple_whose_alias_by_another_assignment_form_is_passed_whole_is_still_counted_6510(
        alias, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + alias + 'run(M)\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("assignment", [
    'M = (N, 1)\n',
    'M = [*N, "x"]\n',
    'M = N + x\n',
    'M = x or N\n',
    'M = N if y else x\n',
    'M = N[:]\n',
], ids=["inside a tuple", "splatted into a list", "joined", "behind an or", "first branch of a conditional",
        "whole slice"])
def test_a_script_name_in_a_tuple_put_whole_into_a_passed_name_by_an_expression_is_still_counted_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + assignment + 'run(M)\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("held", [
    'class C:\n    N: tuple = ("a.py",)\n\n    def f(self):\n        run(self.N)\n',
    'class C:\n    N: list = ["a.py"]\n\n\nrun(C.N)\n',
    'class C:\n    if x:\n        N = ("a.py",)\n\n    def f(self):\n        run(self.N)\n',
    'class C:\n    if x:\n        N = ["a.py"]\n\n\nrun(C.N)\n',
], ids=["annotated through self", "annotated through the class name", "under an if through self",
        "under an if through the class name"])
def test_a_script_name_in_an_annotated_or_conditional_class_attribute_passed_whole_is_still_counted_6510(
        held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": held}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("assignment", ['N = ("a.py",)\n', 'N = ["a.py"]\n'], ids=["tuple", "list"])
def test_a_script_name_in_a_tuple_or_list_bound_by_a_walrus_inside_a_calls_arguments_is_still_counted_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment + 'run(M := N)\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("assignment", ['N: "tuple" = ("a.py",)\n', 'N: "list" = ["a.py"]\n'], ids=["tuple", "list"])
def test_a_script_name_in_a_string_annotated_tuple_or_list_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", ["N: 'tuple' = (\"a.py\",)\n", "N: 'list' = [\"a.py\"]\n"], ids=["tuple", "list"])
def test_a_script_name_in_a_single_quoted_string_annotated_tuple_or_list_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", ['N = \\\n("a.py",)\n', 'N = \\\n["a.py"]\n'], ids=["tuple", "list"])
def test_a_script_name_in_a_tuple_or_list_assigned_across_a_backslash_continued_line_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'N = \\\n    ("a.py",)\n',
    'N = \\\n    ["a.py"]\n',
    'N \\\n    = ("a.py",)\n',
    'N \\\n    = ["a.py"]\n',
], ids=["tuple after the equals", "list after the equals", "tuple before the equals", "list before the equals"])
def test_a_script_name_in_a_tuple_or_list_assigned_across_an_indented_backslash_continuation_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("held", [
    'N = ("a.py",)\nM = N[0]\nrun(M)\n',
    'N = ["a.py"]\nM = N[0]\nrun(M)\n',
], ids=["tuple element", "list element"])
def test_a_script_name_in_a_tuple_or_list_whose_element_or_method_answer_alone_is_passed_on_makes_no_pair_exit_3_6510(
        held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": held}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'N, K = ("a.py",), 1\n',
    'x = 1; N = ("a.py",)\n',
    'if x: N = ("a.py",)\n',
    'N += ("a.py",)\n',
], ids=["unpacking", "after a semicolon", "on the line of an if", "augmented"])
def test_a_script_name_in_a_tuple_bound_by_any_statement_form_of_a_parsed_python_file_and_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("use", [
    'def f(x=N): run(x)\n',
    'def f(*, x=N): run(x)\n',
    'g = lambda x=N: run(x)\n',
], ids=["positional default", "keyword-only default", "lambda default"])
def test_a_script_name_in_a_tuple_that_is_a_parameters_default_value_is_still_counted_6510(
        use, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + use}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("held", [
    '    for x in y:\n        N = ("a.py",)\n',
    '    while x:\n        N = ["a.py"]\n',
    '    with x:\n        N = ("a.py",)\n',
    '    try:\n        N = ["a.py"]\n    finally:\n        pass\n',
    '    try:\n        pass\n    except E:\n        N = ("a.py",)\n',
], ids=["for", "while", "with", "try", "except"])
def test_a_script_name_in_a_class_attribute_assigned_under_a_loop_with_or_try_and_passed_whole_is_still_counted_6510(
        held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": "class C:\n" + held + "\n    def f(self):\n        run(self.N)\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("held", [
    '    match x:\n        case 1:\n            N = ("a.py",)\n',
    '    try:\n        N = ["a.py"]\n    except* E:\n        pass\n',
    '    try:\n        pass\n    except* E:\n        N = ("a.py",)\n',
], ids=["match case", "try star", "except star"])
def test_a_script_name_in_a_class_attribute_assigned_under_a_match_or_try_star_and_passed_whole_is_still_counted_6510(
        held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": "class C:\n" + held + "\n    def f(self):\n        run(self.N)\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("condition", [
    "if (m = N) { run(m) }\n",
], ids=["assigned in an if"])
def test_a_script_name_in_a_declared_list_given_to_a_name_in_an_if_and_passed_through_it_is_still_counted_6510(
        condition, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.js": 'import "./b.js";\n', "veri/b.js": 'const N = ["a.js"]\n' + condition}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.js veri/b.js\n", "")


@pytest.mark.parametrize("condition", [
    "while (m = N) { run(m) }\n",
    "if ((m = N)) { run(m) }\n",
    "if (x && (m = N)) { run(m) }\n",
    "if (\n  m = N) { run(m) }\n",
    "if (o.m = N) { run(o.m) }\n",
    "if (a = m = N) { run(a) }\n",
], ids=["assigned in a while", "in its own parenthesis", "in a parenthesis after and", "on the line after the if",
        "to an attribute", "chained"])
def test_a_script_name_in_a_declared_list_given_to_a_name_anywhere_in_a_condition_and_passed_through_it_is_still_counted_6510(
        condition, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.js": 'import "./b.js";\n', "veri/b.js": 'const N = ["a.js"]\n' + condition}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.js veri/b.js\n", "")


@pytest.mark.parametrize("call", [
    "run(x\n  ? y\n  : N)\n",
    "run(x ?\n  y :\n  N)\n",
], ids=["operators leading their lines", "operators trailing their lines"])
def test_a_script_name_in_a_list_passed_through_a_conditional_over_several_lines_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.js": 'import "./b.js";\n', "veri/b.js": 'const N = ["a.js"]\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.js veri/b.js\n", "")


@pytest.mark.parametrize("call", [
    "run(x\n  ? y\n    + z\n  : N)\n",
    "run(x ?\n  f(y,\n    z) :\n  N)\n",
], ids=["other branch over lines", "other branch holding a call"])
def test_a_script_name_in_a_list_passed_through_a_conditional_whose_other_branch_spans_lines_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.js": 'import "./b.js";\n', "veri/b.js": 'const N = ["a.js"]\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.js veri/b.js\n", "")


@pytest.mark.parametrize("ext, call", [
    ("py", 'run([N])\n'),
    ("py", 'run(x, N)\n'),
    ("py", 'run(*N)\n'),
    ("py", 'run(x + N)\n'),
    ("js", 'run(...N)\n'),
    ("py", 'run(x if y else N)\n'),
    ("py", 'run(x or N)\n'),
    ("py", 'run(x and N)\n'),
    ("py", 'run(N[:])\n'),
    ("py", 'M = N\nK = M\nrun(K)\n'),
    ("py", 'A = B = N\nrun(A)\n'),
    ("py", 'A = B = N\nrun(B)\n'),
    ("py", 'obj.M = N\nrun(obj.M)\n'),
], ids=["after a bracket", "after a comma", "after a star", "after a plus", "after a spread", "after else", "after or",
        "after and", "whole slice", "alias of an alias", "chained alias first name", "chained alias second name",
        "attribute alias"])
def test_a_script_name_in_a_tuple_or_list_reaching_a_call_by_any_form_in_a_file_read_as_text_is_still_counted_6510(
        ext, call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    imports, held = {"py": ("import b\n", 'print "x"\nN = ("a.py",)\n'),
                     "js": ('import "./b.js";\n', 'const N = ["a.js"]\n')}[ext]
    tree = {"veri/a." + ext: imports, "veri/b." + ext: held + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: veri/a.%s veri/b.%s\n" % (ext, ext), "")


@pytest.mark.parametrize("use", [
    'A = B = N\nrun(A)\n',
    'A = B = N\nrun(B)\n',
    'print "x"\nA = B = N\nmsg = rf"{run(A)}"\n',
    'print "x"\nA = B = N\nmsg = fr"{run(B)}"\n',
    'print "x"\nA = B = N\nmsg = RF"{run(A)}"\n',
    'print "x"\nA = B = N\nmsg = F"{run(B)}"\n',
], ids=["parses, first name", "parses, second name", "does not parse, rf", "does not parse, fr", "does not parse, RF",
        "does not parse, F"])
def test_a_script_name_in_a_tuple_passed_through_either_name_of_a_chained_alias_is_still_counted_6510(
        use, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + use}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("ext, held", [
    ("py", 'N: tuple[str, int] = ("a.py",)\n'),
    ("py", 'x: int\nN = ("a.py",)\n'),
], ids=["annotation holding a comma", "beside an annotation with no value"])
def test_a_script_name_in_a_tuple_never_passed_in_a_file_on_either_reading_path_makes_no_pair_exit_3_6510(
        ext, held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    imports = {"py": "import b\n", "js": 'import "./b.js";\n'}[ext]
    tree = {"veri/a." + ext: imports, "veri/b." + ext: held}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")
