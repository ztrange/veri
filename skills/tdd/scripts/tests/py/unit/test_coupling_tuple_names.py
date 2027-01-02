"""In-process cases for veri/coupling.py: a script name held in a tuple or list, passed whole or never passed (#6510)."""
import importlib

import pytest
from coupling_support import range_git, write


@pytest.fixture
def coupling():
    return importlib.import_module("veri.coupling")


@pytest.mark.parametrize("call", [
    'fused.script("a.py")\n',
    'run(["a.py", "x"])\n',
    'run(("a.py", "x"))\n',
    'CMD = ["a.py", "x"]\nrun(CMD)\n',
    'CMD = ("a.py", "x")\nrun(CMD)\n',
    'CMD = ["a.py", "x"]\nrun(here, CMD)\n',
    'CMD = ("a.py", "x")\nrun(here, CMD)\n',
    'CMD = ["a.py", "x"]\nrun(*CMD)\n',
    'CMD = ("a.py", "x")\nrun(*CMD)\n',
    'CMD = ["a.py", "x"]\nrun(args=CMD)\n',
    'CMD = ("a.py", "x")\nrun(args=CMD)\n',
    'N = (run("a.py"), 1)\n',
    'N = (run(x)(g(), "a.py"), 1)\n',
], ids=["argument", "direct list", "direct tuple", "named list", "named tuple", "list after another argument",
        "tuple after another argument", "splatted list", "splatted tuple", "list by keyword", "tuple by keyword",
        "call in a tuple never passed", "chained call in a tuple never passed"])
def test_a_bare_script_name_passed_to_a_call_is_still_counted_beside_a_tuple_never_passed_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'NEXT_SCRIPTS = ("a.py", "c.sh")\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


def test_a_bare_script_name_in_a_call_after_a_parenthesis_in_a_tuple_never_passed_is_still_counted_6510(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n",
            "veri/b.py": 'NEXT_SCRIPTS = ("a.py", "c.sh")\nM = (f(x)("a.py"), 1)\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


def test_a_bare_script_name_in_a_call_after_a_subscript_in_a_tuple_never_passed_is_still_counted_6510(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n",
            "veri/b.py": 'NEXT_SCRIPTS = ("a.py", "c.sh")\nM = (X[0]("a.py"), 1)\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


def test_a_script_name_only_held_in_a_tuple_and_printed_by_element_makes_no_pair_exit_3_6510(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n",
            "veri/b.py": 'NEXT_SCRIPTS = ("a.sh", "b.sh")\n'
                         'sys.stdout.write("next=%s\\n" % (NEXT_SCRIPTS[0] + " " + n))\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'def f():\n    N = ("a.py",)\n',
    'N: tuple = ("a.py",)\n',
    'N = (("a.py",), 1)\n',
], ids=["indented", "annotated", "nested"])
def test_a_script_name_in_an_indented_annotated_or_nested_tuple_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'N = (1, ("a.py",))\n',
    'N = ((1,), "a.py")\n',
    'N = (("b",), ("c", "a.py"))\n',
], ids=["in a later group", "after the first group", "in the second group"])
def test_a_script_name_past_the_first_innermost_group_of_a_tuple_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'N = ("a.py", f())\n',
    'N = ("a.py", X[0])\n',
], ids=["beside a call", "beside a subscript"])
def test_a_script_name_in_a_tuple_never_passed_beside_a_call_or_subscript_it_is_no_argument_of_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'N = ("(", "a.py")\n',
    'N = (")", "a.py")\n',
    'N = ["[", "a.py"]\n',
    'N = ["]", "a.py"]\n',
], ids=["opening round", "closing round", "opening square", "closing square"])
def test_a_script_name_after_a_string_holding_an_unmatched_bracket_in_a_tuple_never_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'N = ("\\"(", "a.py")\n',
    "N = ('\\'(', 'a.py')\n",
], ids=["double quoted", "single quoted"])
def test_a_script_name_after_a_string_holding_an_escaped_quote_before_an_unmatched_bracket_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("call", [
    'N = ("a.py",)\nrun(x + N)\n',
    'N = ("a.py",)\nrun(N[:])\n',
], ids=["joined to another tuple", "whole slice"])
def test_a_script_name_in_a_tuple_reaching_a_call_whole_through_an_expression_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("call", [
    'N = ("a.py",)\nrun(x if y else N)\n',
    'N = ("a.py",)\nrun(x or N)\n',
], ids=["conditional", "boolean"])
def test_a_script_name_in_a_tuple_reaching_a_call_whole_through_a_conditional_or_boolean_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("call", [
    'N = ("a.py",)\nrun(x and N)\n',
    'N = ["a.py"]\nrun(x and N)\n',
], ids=["tuple", "list"])
def test_a_script_name_in_a_tuple_or_list_reaching_a_call_whole_through_an_and_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("mention", [
    'for N in xs:\n    pass\n',
    'msg = "one or N"\n',
    'msg = "one and N"\n',
    'msg = "nothing else N"\n',
], ids=["or ending a longer word", "or inside a string", "and inside a string", "else inside a string"])
def test_a_script_name_in_a_tuple_whose_name_only_follows_a_word_ending_or_a_string_makes_no_pair_exit_3_6510(
        mention, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + mention}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("mention", [
    'msg = """\nnothing else N\n"""\n',
    'msg = """\none or N\n"""\n',
    "msg = '''\none and N\n'''\n",
], ids=["else", "or", "and in single quotes"])
def test_a_script_name_in_a_tuple_whose_name_only_follows_a_word_inside_a_multiline_string_makes_no_pair_exit_3_6510(
        mention, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + mention}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("mention", [
    'msg = "use (N)"\n',
    'msg = "a, N"\n',
    'msg = "a * N"\n',
    'msg = "x = N"\n',
    'msg = "a + N"\n',
    'msg = """\nuse (N)\n"""\n',
    'msg = """\na, N\n"""\n',
    'msg = """\na * N\n"""\n',
    "msg = '''\nx = N\n'''\n",
    "msg = '''\na + N\n'''\n",
], ids=["paren", "comma", "star", "equals", "plus", "multiline paren", "multiline comma", "multiline star",
        "multiline equals", "multiline plus"])
def test_a_script_name_in_a_tuple_whose_name_only_follows_punctuation_inside_a_string_makes_no_pair_exit_3_6510(
        mention, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + mention}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("ext, imports, call", [
    ("py", "import b\n", 'N = ("a.py",)\nmsg = f"{run(N)}"\n'),
    ("py", "import b\n", 'N = ("a.py",)\nmsg = f"""\n{run(N)}\n"""\n'),
    ("js", 'import "./b.js";\n', 'N = ["a.js"]\nmsg = `${run(N)}`\n'),
], ids=["f-string", "triple-quoted f-string", "javascript template"])
def test_a_script_name_in_a_tuple_passed_whole_to_a_call_inside_a_string_placeholder_is_still_counted_6510(
        ext, imports, call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    a, b = "veri/a." + ext, "veri/b." + ext
    tree = {a: imports, b: call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: %s %s\n" % (a, b), "")


@pytest.mark.parametrize("ext, imports, call", [
    ("py", "import b\n", 'N = ("a.py",)\nmsg = f"{run(N, {})}"\n'),
    ("py", "import b\n", 'N = ("a.py",)\nmsg = f"{run(N, x={1: 2})}"\n'),
    ("py", "import b\n", 'N = ("a.py",)\nmsg = f"{run(N, {1: {2: {}}})}"\n'),
    ("js", 'import "./b.js";\n', 'N = ["a.js"]\nmsg = `${run(N, {x: {}})}`\n'),
], ids=["empty braces", "braces by keyword", "braces nested three deep", "javascript template"])
def test_a_script_name_in_a_tuple_passed_whole_inside_a_placeholder_holding_braces_is_still_counted_6510(
        ext, imports, call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    a, b = "veri/a." + ext, "veri/b." + ext
    tree = {a: imports, b: call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: %s %s\n" % (a, b), "")


@pytest.mark.parametrize("mention", [
    'msg = "use {run(N)}"\n',
    'msg = "set {x, N}"\n',
    'msg = f"{{run(N)}}"\n',
], ids=["call in braces in a plain string", "set in braces in a plain string", "escaped braces of an f-string"])
def test_a_script_name_in_a_tuple_whose_name_only_stands_in_braces_that_are_no_placeholder_makes_no_pair_exit_3_6510(
        mention, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + mention}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", [
    'N = ("a.py", "c.sh")\n',
    'N = ("c.sh", "a.py")\n',
    'N = ("a.py", "c.sh")\nsys.stdout.write(N[0] + " " + n)\n',
    'N = ("c.sh", "a.py")\nsys.stdout.write(N[1] + " " + n)\n',
    'N = ["a.py", "c.sh"]\n',
    'N = ["c.sh", "a.py"]\n',
    'N = ["a.py", "c.sh"]\nsys.stdout.write(N[0] + " " + n)\n',
    'N = ["c.sh", "a.py"]\nsys.stdout.write(N[1] + " " + n)\n',
], ids=["tuple first never used", "tuple later never used", "tuple first element taken",
        "tuple later element taken", "list first never used", "list later never used", "list first element taken",
        "list later element taken"])
def test_a_script_name_at_any_position_of_a_tuple_or_list_never_used_or_taken_by_element_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("call", [
    'N = ("a.py",)\nrun([N])\n',
    'N = ("a.py",)\nrun([N, x])\n',
    'N = ["a.py"]\nrun([N])\n',
    'N = ["a.py"]\nrun([N, x])\n',
], ids=["tuple alone", "tuple before another element", "list alone", "list before another element"])
def test_a_script_name_in_a_tuple_or_list_passed_by_name_inside_a_list_to_a_call_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("prefix", ["rf", "fr", "F"])
def test_a_script_name_in_a_tuple_passed_whole_in_a_placeholder_of_an_rf_fr_or_capital_f_string_is_still_counted_6510(
        prefix, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\nmsg = %s"{run(N)}"\n' % prefix}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


def test_a_script_name_in_a_tuple_annotated_with_brackets_dots_commas_and_a_bar_never_passed_makes_no_pair_exit_3_6510(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N: typing.Tuple[str, ...] | None = ("a.py",)\n'}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("assignment", ['N = ("a.py",)\n', 'N = ["a.py"]\n'], ids=["tuple", "list"])
def test_a_script_name_in_a_tuple_or_list_whose_name_only_starts_a_longer_name_passed_makes_no_pair_exit_3_6510(
        assignment, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": assignment + "run(Nx)\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("call", [
    'N = ("a.py",)\nrun(\n    N\n)\n',
    'N = ("a.py",)\nrun(x,\n    N)\n',
], ids=["after a parenthesis", "after a comma"])
def test_a_script_name_in_a_tuple_passed_by_name_on_the_line_after_a_parenthesis_or_comma_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


@pytest.mark.parametrize("ext, declaration", [
    ("js", 'const N = ["a.js"]\n'),
    ("js", 'let N = ["a.js"]\n'),
    ("js", 'var N = ["a.js"]\n'),
    ("js", 'export const N = ["a.js"]\n'),
    ("ts", 'const N: string[] = ["a.ts"]\n'),
    ("ts", 'export const N: string[] = ["a.ts"]\n'),
], ids=["const", "let", "var", "export const", "annotated const", "annotated export const"])
def test_a_script_name_in_a_list_declared_by_javascript_or_typescript_passed_whole_is_still_counted_6510(
        ext, declaration, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a." + ext: 'import "./b.%s";\n' % ext, "veri/b." + ext: declaration + "run(N)\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: veri/a.%s veri/b.%s\n" % (ext, ext), "")


@pytest.mark.parametrize("call", ["spawn(...N)\n", 'spawn("x", ...N)\n', "run([...N])\n"],
                         ids=["only argument", "after another argument", "inside a list"])
def test_a_script_name_in_a_declared_list_passed_whole_to_a_call_through_a_spread_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.js": 'import "./b.js";\n', "veri/b.js": 'const N = ["a.js"]\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.js veri/b.js\n", "")


@pytest.mark.parametrize("call", [
    "run(x ? y : N)\n",
    "run(x ? N : y)\n",
    "run(x || N)\n",
    "run(x && N)\n",
    "run(x ?? N)\n",
], ids=["second branch of a conditional", "first branch of a conditional", "or", "and", "nullish"])
def test_a_script_name_in_a_declared_list_passed_whole_to_a_call_through_a_conditional_or_boolean_is_still_counted_6510(
        call, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.js": 'import "./b.js";\n', "veri/b.js": 'const N = ["a.js"]\n' + call}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.js veri/b.js\n", "")


@pytest.mark.parametrize("ext, imports, held", [
    ("py", "import b\n", 'N = ("a.py",)\nx == N\n'),
    ("py", "import b\n", 'N = ("a.py",)\nx != N\n'),
    ("py", "import b\n", 'N = ("a.py",)\nx <= N\n'),
], ids=["equal", "not equal", "less or equal"])
def test_a_script_name_in_a_tuple_or_list_whose_name_is_only_compared_makes_no_pair_exit_3_6510(
        ext, imports, held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a." + ext: imports, "veri/b." + ext: held}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("comparison", ["x >= N\n", "(N == x)\n", "x == y or N == z\n"],
                         ids=["greater or equal", "left side after a parenthesis", "left side after or"])
def test_a_script_name_in_a_tuple_whose_name_is_compared_on_either_side_after_anything_makes_no_pair_exit_3_6510(
        comparison, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": 'N = ("a.py",)\n' + comparison}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("held", [
    'N = ("a.py",)\nif x == N: run(N)\n',
    'N = ["a.py"]\nif x == N: run(N)\n',
    'N = ("a.py",)\nif x == N: run(args=N)\n',
    'N = ["a.py"]\nif x == N: run(args=N)\n',
], ids=["tuple", "list", "tuple by keyword", "list by keyword"])
def test_a_script_name_in_a_tuple_or_list_whose_name_is_compared_and_passed_whole_is_still_counted_6510(
        held, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/a.py": "import b\n", "veri/b.py": held}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")
