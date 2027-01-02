"""In-process cases for veri/coupling.py: tables of the forms in which a held script name is or is not counted (#6510)."""
import importlib

import pytest
from coupling_support import range_git, write


@pytest.fixture
def coupling():
    return importlib.import_module("veri.coupling")


@pytest.mark.parametrize("use", [
    'if (f((N))) {}\n',
    'if (run(N)) {}\n',
    'if (x && run(N)) {}\n',
    'notif(N)\n',
    'run(x ? \n  f(y) : N)\n',
    'if (a=b=N) { run(a) }\n',
    'if (a\t=\tb\t=\tN) { run(a) }\n',
    'if (a  =  b  =  N) { run(a) }\n',
    'if (a = o.mm = N) { run(o.mm) }\n',
    'const M = N \t;\nrun(M)\n',
    'export\tconst\tM = N\nrun(M)\n',
    'A\t=\tB  =  N\nrun(A)\n',
    'o.mm = o.kk = N\nrun(o.kk)\n',
    'if (aa = bb = N) { run(aa) }\n',
    'if (o.mm = a = N) { run(o.mm) }\n',
    'if (a = o.mm = b = N) { run(a) }\n',
    'if (a  =  b  =  c  =  N) { run(a) }\n',
    'run(x\n  ? y\n  : N)\n',
    'run(x ?\n  y\n  : N)\n',
    '`{ ${run(N)}`\n',
    '`${ {aaaaaaaaaaaa}; run(N) }`\n',
])
def test_a_script_name_in_a_declared_list_passed_to_a_call_in_any_of_these_javascript_forms_is_still_counted_6510(
        use, coupling):
    assert coupling.invoking("a", ".js", b'const N = ["a.js"];\n' + use.encode())


@pytest.mark.parametrize("text", [
    'const N = [run("a.js"), 1];',
    'const N = [run(x)("a.js"), 1];',
    'const N = [t[0]("a.js"), 1];',
    'const N = [run!("a.js"), 1];',
    'const N = [t["a.js"], 1];',
    'const NAMES = ["a.js"];\nrun(NAMES);',
    'AA = BB = ["a.js"];\nrun(AA);',
    'N == ["a.js"];',
])
def test_a_bare_script_name_in_a_javascript_list_a_call_reaches_or_no_assignment_holds_is_still_counted_6510(
        text, coupling):
    assert coupling.invoking("a", ".js", text.encode())


UNPARSED_HELD = 'print "x"\nN = ("a.py",)\n'


@pytest.mark.parametrize("text", [
    'N = ("a.py",)\ndef f(M=N, /): run(M)',
    'N = ("a.py",)\ndef f(*, a, b=N): run(b)',
    'N = ("a.py")',
    'N = (X["a.py"],)',
    UNPARSED_HELD + 'f"{run(N)}"',
    UNPARSED_HELD + 'F"{run(N)}"',
    UNPARSED_HELD + 'fr"{run(N)}"',
    UNPARSED_HELD + 'fR"{run(N)}"',
    UNPARSED_HELD + 'Fr"{run(N)}"',
    UNPARSED_HELD + 'FR"{run(N)}"',
    UNPARSED_HELD + 'rf"{run(N)}"',
    UNPARSED_HELD + 'rF"{run(N)}"',
    UNPARSED_HELD + 'Rf"{run(N)}"',
    UNPARSED_HELD + 'RF"{run(N)}"',
    UNPARSED_HELD + '"""a"""\nrun(N)\n"""b"""',
    UNPARSED_HELD + "'''a'''\nrun(N)\n'''b'''",
])
def test_a_script_name_reaching_a_call_or_held_in_no_tuple_of_its_own_is_still_counted_6510(text, coupling):
    assert coupling.invoking("a", ".py", text.encode())


@pytest.mark.parametrize("text", [
    'class C:\n    def f(self):\n        N = ("a.py",)\n    def g(self): run(self.N)',
    'class C:\n    N = ("a.py",)\n    K = 1\n    def f(self): run(self.K)',
    'x = 1\nlonger = 22\nN = ("a.py",)',
])
def test_a_script_name_in_a_tuple_that_no_call_receives_in_any_of_these_python_forms_is_not_counted_6510(
        text, coupling):
    assert not coupling.invoking("a", ".py", text.encode())


@pytest.mark.parametrize("ext, text", [
    (".js", 'const N = ["a.js"];\nrun(cmd=N)'),
    (".py", UNPARSED_HELD + 'run(args=N)'),
    (".py", 'run(N := ("a.py",))'),
    (".py", 'def f(x=("a.py",)): run(x)'),
], ids=["javascript by keyword", "unparsed python by keyword", "walrus argument", "parameter default"])
def test_a_script_name_in_a_tuple_or_list_passed_whole_by_keyword_or_by_name_is_still_counted_6510(
        ext, text, coupling):
    assert coupling.invoking("a", ext, text.encode())


@pytest.mark.parametrize("ext, text", [
    (".js", 'const N = ["a.js"];\nconst A = N;\nconst B = N;\nrun(B)'),
    (".js", 'const N = ["a.js"];\nif (x) {}\nif (m = N) { run(m) }'),
    (".js", 'const N = ["a.js"];\nif (m = N, k = N) { run(k) }'),
    (".js", 'const A = B = ["a.js"];\nrun(B)'),
    (".js", 'const NAMES = ["a.js"];\nif (m = NAMES) { run(m) }'),
    (".js", 'const NAMES = ["a.js"];\nconst Mmm = NAMES;\nrun(Mmm)'),
    (".js", 'const N = ["a.js"];\nrun(\n  M = N\n)'),
    (".js", 'const N = ["a.js"];\n`${x} ${run(N)}`'),
    (".py", 'A = B = ("a.py",)\nrun(B)'),
    (".py", 'N = obj.x = ("a.py",)\nrun(obj.x)'),
    (".py", 'N = ("a.py",)\ndef f(z, y, M=N): run(M)'),
    (".py", 'N = ("a.py",)\ndef f(z, y, /, M=N): run(M)'),
    (".py", 'N = ("a.py",)\ndef f(z, M=N, /): run(M)'),
    (".py", 'N = ("a.py",)\ndef f(a=1, M=N): run(M)'),
    (".py", 'N = ("a.py",)\ndef f(mm=N): run(mm)'),
    (".py", 'N = ("a.py",)\nA, M = 1, N\nrun(M)'),
    (".py", 'N = ("a.py",)\nrun(a=1, b=N)'),
    (".py", 'class Cee:\n    K = 1\n    NN = ("a.py",)\nrun(Cee.NN)'),
    (".py", 'class C:\n    K = 1\n    NN = ("a.py",)\n    def f(self): run(self.NN)'),
])
def test_a_script_name_in_a_tuple_or_list_reaching_a_call_through_a_later_name_parameter_or_element_is_still_counted_6510(
        ext, text, coupling):
    assert coupling.invoking("a", ext, text.encode())


@pytest.mark.parametrize("ext, text", [
    (".py", 'x = 1  # run("a.py")'),
    (".py", '# run("a.py")'),
    (".py", 'N = ("a.py",)\nM = x\nrun(M)'),
    (".py", 'N = ("a.py", "a.py")'),
    (".py", 'M = ("bbbbbbbbbbbbbbbb",)\nN = ("a.py",)'),
], ids=["trailing comment", "comment line", "beside an alias of another name", "held twice",
        "python beside another list"])
def test_a_script_name_only_in_a_comment_or_a_never_passed_tuple_or_list_beside_others_is_not_counted_6510(
        ext, text, coupling):
    assert not coupling.invoking("a", ext, text.encode())


@pytest.mark.parametrize("ext, text", [
    (".py", 'N = ("a.py",)\nrun({*N})'),
    (".py", 'N = ("a.py",)\nrun({N})'),
    (".py", 'N = ("a.py",)\nrun({"args": N})'),
    (".py", 'N = ("a.py",)\nrun(env={"A": N})'),
    (".py", 'N = ("a.py",)\nrun({**{"a": N}})'),
    (".py", 'N = ("a.py",)\nasync def f(): run(await N)'),
    (".py", 'N = ("a.py",)\nrun([n for n in N])'),
    (".py", 'N = ("a.py",)\nrun(n for n in N)'),
    (".py", 'N = ("a.py",)\nrun({n: 1 for n in N})'),
    (".py", 'N = ("a.py",)\nrun([N for x in y])'),
    (".py", 'N = ("a.py",)\nM = {"args": N}\nrun(M)'),
    (".py", 'N = ("a.py",)\nrun(lambda: N)'),
    (".py", 'N = ("a.py",)\nrun(*(x or [N]))'),
    (".js", 'const N = ["a.js"];\nrun({ args: N })'),
    (".js", 'const N = ["a.js"];\nrun({ N })'),
    (".js", 'const N = ["a.js"];\nrun({N})'),
    (".js", 'const N = ["a.js"];\nrun({ a: 1, args: N })'),
    (".js", 'const N = ["a.js"];\nrun({ "args": N })'),
    (".js", 'const N = ["a.js"];\nrun({\n  args: N,\n})'),
    (".js", 'const N = ["a.js"];\nrun(await N)'),
    (".js", 'const N = ["a.js"];\nM = { args: N }\nrun(M)'),
    (".js", 'const N = ["a.js"];\nrun({ ...N })'),
    (".js", 'const N = ["a.js"];\nrun([{ args: N }])'),
    (".js", 'const N = ["a.js"];\nrun([{ N }])'),
    (".js", 'const N = ["a.js"];\nrun(x, { N })'),
    (".js", 'const N = ["a.js"];\nM = { N }\nrun(M)'),
    (".js", 'const N = ["a.js"];\nrun({ a: { N } })'),
    (".js", 'const N = ["a.js"];\nrun(x ? { N } : 0)'),
    (".js", 'const N = ["a.js"];\nrun(x || { N })'),
    (".js", 'const N = ["a.js"];\nrun(x && { N })'),
    (".js", 'const N = ["a.js"];\nconst A = N;\nrun({ A })'),
    (".js", 'const NAMES = ["a.js"];\nrun({ NAMES })'),
])
def test_a_script_name_in_a_tuple_or_list_reaching_a_call_inside_any_other_expression_is_still_counted_6510(
        ext, text, coupling):
    assert coupling.invoking("a", ext, text.encode())


@pytest.mark.parametrize("ext, text", [
    (".py", 'N = ("a.py",)\nrun(x in N)'),
    (".py", 'N = ("a.py",)\nrun(N == x)'),
    (".py", 'N = ("a.py",)\nrun(N[0])'),
    (".py", 'N = ("a.py",)\nrun(f"{N[0]}")'),
    (".py", 'N = ("a.py",)\nwhile x in N: run(x)'),
    (".py", 'N = ("a.py",)\nrun(N := x)'),
])
def test_a_script_name_in_a_tuple_or_list_only_tested_compared_indexed_or_formatted_is_not_counted_6510(
        ext, text, coupling):
    assert not coupling.invoking("a", ext, text.encode())


@pytest.mark.parametrize("ext, text", [
    (".js", 'class C {\n  args = ["a.js", "--x"];\n  go() { return spawn("node", this.args); }\n}'),
    (".ts", 'class C {\n  N: string[] = ["a.ts"];\n  go() { run(this.N); }\n}'),
    (".js", 'class C {\n  N = ["a.js"];\n}\nrun(C.N)'),
    (".py", 'print "x"\nclass C:\n    N = ("a.py",)\n    def f(self): run(self.N)'),
    (".sh", 'args=("a.sh" --x)\nbash "${args[@]}"'),
    (".sh", 'args=("a.sh" --x)\nbash ${args[@]}'),
    (".py", 'S = {"x": ["python3", "a.py"]}\nrun(S[k])'),
    (".py", 'S = {"x": ["python3", "a.py"]}\nfor k, c in S.items(): run(c)'),
    (".py", 'N = ("a.py",)\nfor c in (N, B): run(c)'),
    (".py", 'N = ("a.py",)\n[run(c) for c in [N]]'),
    (".py", 'N = [["python3", "a.py"], ["b.py"]]\nfor c in N: run(c)'),
    (".py", 'N = [["python3", "a.py"]]\n[run(c) for c in N]'),
    (".js", 'const N = ["a.js"];\nspawn("node", N.concat(extra))'),
    (".js", 'const N = ["a.js"];\nrun(N.slice())'),
    (".py", 'N = ("a.py",)\nrun(N.copy())'),
    (".py", 'class C:\n    N = ("a.py",)\nc = C()\nrun(c.N)'),
    (".py", 'class C:\n    N = ("a.py",)\n    def f(self): run(type(self).N)'),
    (".js", 'const N = ["a.js"];\nrun({ N, x })'),
    (".py", 'N = ("x/a.py",)'),
    pytest.param(".py", 'N = ("a.py",)\nx = ' + "+".join(["y"] * 3000) + "\nrun(N)", id="beside a long sum"),
    (".py", 'print "x"\nN = ("a.py",)\nrun(N.copy())'),
    (".py", 'N = ("a.py",)\nasync def f():\n    async for c in (N, B): run(c)'),
    (".py", 'N = ("a.py",)\nfor k, c in ((1, N), (2, B)): run(c)'),
    ("", 'args=("a.sh" --x)\nbash "${args[@]}"'),
    (".bash", 'args=("a.sh" --x)\nbash "${args[@]}"'),
])
def test_a_script_name_reaching_a_call_through_an_attribute_a_loop_a_copy_a_dict_or_a_shell_array_is_still_counted_6510(
        ext, text, coupling):
    assert coupling.invoking("a", ext, text.encode())


@pytest.mark.parametrize("ext, text", [
    (".py", 'N = ("a.py",)\nfor c in (N[0], B): run(c)'),
    (".py", 'N = ("a.py",)\nrun(c.N)'),
    (".py", 'é = "éé"; N = ("a.py",)'),
    (".py", 'x = 1\r\ny = 2\r\nN = ("a.py",)\r\n'),
])
def test_a_script_name_in_a_tuple_or_list_only_looped_over_sliced_or_named_like_an_attribute_is_not_counted_6510(
        ext, text, coupling):
    assert not coupling.invoking("a", ext, text.encode())


def reported(tmp_path, monkeypatch, fake_processes, capsys, coupling, text):
    """What coupling.main answers for `a.py` importing `b`, and `b.py` holding <text>."""
    tree = {"veri/a.py": "import b\n", "veri/b.py": text}
    write(tmp_path, tree)
    monkeypatch.chdir(tmp_path)
    range_git(fake_processes, ["veri/a.py"], list(tree))
    return (coupling.main(["base"]),) + tuple(capsys.readouterr())


@pytest.mark.parametrize("text", [
    'N = ("a.py", "c.py")\n',
    'N = ["c.py", "a.py"]\n',
    'N: tuple = ("a.py",)\n',
    'A = B = ("a.py",)\n',
    'N = ("a.sh", "b.sh")\nsys.stdout.write("next=%s\\n" % (N[0] + " " + n))\n',
    'N = ("a.py",)\nif x in N or y == N:\n    pass\n',
    'def f() -> int:\n    N = ("a.py",)\n    return x - 1\n',
    'é = "é"; N = ("a.py",)\n',
    'x = 1\nlonger = 2\nN = ("a.py",)\n',
    'if N == y:\n    pass\nN = ("a.py",)\n',
    'class C:\n    N = ("a.py",)\n\n    def f(self):\n        return self.N[0]\n',
    'N = (("a.py",), 1)\nM = (1, 2)\nrun(M[0])\n',
    'N = [["a.py"], 1]\n',
    'A, B = C = ("a.py",), ("x",)\n',
    'A, B = C = ("x",), ("a.py",)\nrun(A)\n',
    'N = ("a.py"\n"x",)\n',
    'N, M, K = ("a.py",), ("x",), ("y",)\nrun(K)\n',
    'class C:\n    K = 1\n\n    async def f(self):\n        N = ("a.py",)\n        run(self.N)\n',
    pytest.param('x = 1\n' * 30 + 'N = ("a.py",)\n', id="far down"),
    'class C:\n    K = 1\n\ndef f():\n    N = ("a.py",)\n    return x.N\n',
])
def test_a_script_name_in_a_python_list_only_indexed_compared_or_unused_makes_no_pair_exit_3_6510(
        text, tmp_path, monkeypatch, fake_processes, capsys, coupling):
    assert reported(tmp_path, monkeypatch, fake_processes, capsys, coupling, text) == (3, "", "")


@pytest.mark.parametrize("text", [
    'fused.script("a.py")\n',
    'run(["a.py", "x"])\n',
    'N = ("a.py",)\nrun(N)\n',
    'N = ("a.py",)\nrun(*N)\n',
    'N = ("a.py",)\nrun({"args": N})\n',
    'N = ("a.py",)\nM = N\n',
    'N = ("a.py",)\nrun(N[:])\n',
    'N = ("a.py",)\nrun(N.copy())\n',
    'N = ("a.py",)\nfor s in N:\n    run(s)\n',
    'A = B = ("a.py",)\nrun(B)\n',
    'class C:\n    N = ("a.py",)\n\n    def f(self):\n        run(self.N)\n',
    'N = (["a.py"], 1)\nrun(N[0])\n',
    'N = (f("a.py"), 1)\n',
    'S = {"x": ["a.py"]}\nrun(S[k])\n',
    'x.N = ("a.py",)\n',
    'x.N = N = ("a.py",)\n',
    'A, B = C = ("a.py",), ("x",)\nrun(A)\n',
    'C = A, B = ("a.py",), ("x",)\nrun(A)\n',
    'A, B = C = ("a.py",), ("x",)\nrun(C)\n',
    'A = B, C = D = ("a.py",), ("x",)\nrun(B)\n',
    'N, K = ("a.py",), 1, 2\n',
    'N = ("a.py",)\nx = "\0"\n',
    'N, K = ("a.py",), 1\nrun(N)\n',
    'N, K = (("a.py",), 1), 1\nrun(N[0])\n',
    'N = ("x/a.py",)\n',
    'N, *K = ("a.py",), 1, 2\nrun(N)\n',
    'print "x"\nN = ("a.py",)\n',
    pytest.param('N = ("a.py",)\nrun(x[N])\n', id="as an index"),
    pytest.param('N = ("a.py",)\nx = ' + "+".join(["y"] * 100000) + "\n", id="too long to parse"),
    pytest.param('class C:\n    N = ("a.py",)\n    x = ' + "+".join(["y"] * 3000) + "\nrun(C.N)\n", id="long class"),
])
def test_a_script_name_in_a_call_or_in_a_python_list_put_to_any_other_use_is_still_counted_6510(
        text, tmp_path, monkeypatch, fake_processes, capsys, coupling):
    assert reported(tmp_path, monkeypatch, fake_processes, capsys, coupling, text) == (
        0, "mutual: veri/a.py veri/b.py\n", "")


def test_a_python_file_with_an_escape_python_warns_of_warns_of_nothing_6510(
        tmp_path, monkeypatch, fake_processes, capsys, coupling, recwarn):
    text = 'x = "\\d"\nN = ("a.py",)\n'
    assert reported(tmp_path, monkeypatch, fake_processes, capsys, coupling, text) == (3, "", "")
    assert not recwarn.list


@pytest.mark.parametrize("ext", ["py", "js"])
def test_a_dashed_script_name_passed_to_a_call_is_still_counted_6510(
        ext, tmp_path, monkeypatch, fake_processes, capsys, coupling):
    tree = {"veri/a-b." + ext: 'run(["c.%s"])\n' % ext, "veri/c." + ext: 'run(["a-b.%s"])\n' % ext}
    write(tmp_path, tree)
    monkeypatch.chdir(tmp_path)
    range_git(fake_processes, ["veri/c." + ext], list(tree))
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: veri/a-b.%s veri/c.%s\n" % (ext, ext), "")


@pytest.mark.parametrize("name, text", [
    ("js", 'const N = ["a.js"];\n'),
    ("js", 'N = ["a.js"];\n'),
    ("sh", 'N=("a.sh" "x")\n'),
])
def test_a_script_name_in_a_list_of_a_file_that_is_not_python_is_still_counted_6510(name, text, coupling):
    assert coupling.invoking("a", "." + name, text.encode())
