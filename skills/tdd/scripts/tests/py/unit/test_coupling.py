"""In-process cases for veri/coupling.py, the module coupling.sh is a shim over (#4124, PRD 032.8)."""
import importlib
import os

import pytest


@pytest.fixture
def coupling():
    return importlib.import_module("veri.coupling")


def range_git(fake_processes, changed, tracked=()):
    """Answers the git calls of a run: the base resolves, `diff --name-only` names <changed>, and `ls-files` lists
    <tracked> as the files git does not ignore."""
    def answer(line, **kwargs):
        if line.startswith("git rev-parse --show-toplevel"):
            return 0, os.getcwd() + "\n", ""
        if line.startswith("git rev-parse"):
            return 0, "abc\n", ""
        if line.startswith("git diff"):
            return 0, "".join(f + "\0" for f in changed), ""
        if line.startswith("git ls-files"):
            return 0, "".join(f + "\0" for f in tracked), ""
        raise AssertionError("unexpected command: %s" % line)

    return fake_processes.answers({"git": answer})


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def test_each_same_extension_non_test_pair_importing_each_other_one_of_them_changed_is_printed_in_byte_order(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/b.py": "import a\n", "src/a.py": "import b\nimport Z\n",
            "src/c.py": "import a\n",
            "src/d.py": "import e\n", "src/e.py": "import d\n",
            "src/f.js": "require('./g')\n", "src/g.py": "f = 1\n",
            "docs/h.md": "i\n", "docs/i.md": "h\n",
            "tests/test_j.py": "import a\n", "src/Z.py": "import a\n"}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/b.py", "src/Z.py", "src/f.js", "docs/h.md", "tests/test_j.py"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: src/Z.py src/a.py\nmutual: src/a.py src/b.py\n", "")


def test_no_pair_exits_3_printing_nothing_and_a_base_that_does_not_resolve_exits_2_with_one_stderr_line(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/a.py": "import b\n", "src/b.py": "x = 1\n"}
    write(tmp_path, tree)
    monkeypatch.chdir(tmp_path)
    range_git(fake_processes, ["src/a.py"], list(tree))
    results = [(coupling.main(["base"]),) + tuple(capsys.readouterr())]
    fake_processes.answers({"git": (128, "", "fatal: bad revision\n")})
    results.append((coupling.main(["nope"]),) + tuple(capsys.readouterr()))
    assert results == [(3, "", ""), (2, "", "coupling: cannot resolve 'nope'\n")]


@pytest.mark.parametrize("mention", [
    '"""Events the revise phase writes."""\n',
    "# the revise phase writes these\n",
    "revise = 1\n",
    "def write(revise):\n    return revise\n",
    "def write(step):\n    return step.revise\n",
    'PHASE = "revise"\n',
    'print("revise.sh: %s" % error)\n',
    'def journals(who="revise.sh"):\n    return who\n',
    'if "revise.py" not in command:\n    pass\n',
    'def mine(args):\n    return f"veri/revise.py {args} " in args\n',
    'x = 1  # import revise\n',
    'import revise_extra\nPHASE = "revise"\n',
    'from pkg import prerevise\nPHASE = "revise"\n',
    'rm -f $DIR/revise.pyc\n',
], ids=["docstring", "comment", "variable", "parameter", "attribute", "string literal", "message prefix",
        "keyword label", "membership test", "path inside a longer string", "import inside a comment",
        "import of a longer module name", "from-import of a longer name",
        "path with a longer extension"])
def test_a_file_that_only_holds_the_others_stem_as_a_word_and_does_not_import_it_makes_no_pair_exit_3_4556(
        mention, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"veri/event.py": mention, "veri/revise.py": "import event\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("tree", [
    {"bin/a.sh": 'exec "$(dirname "$0")/b.sh" "$@"\n', "bin/b.sh": '. "$(dirname "$0")/a.sh"\n'},
    {"bin/a.py": 'run([os.path.join(here, "b.sh")])\n', "bin/b.py": 'run(["python3", "a.py"])\n'},
    {"bin/a.js": "const b = require('./b')\n", "bin/b.js": "import { a } from './a.js'\n"},
    {"bin/a.sh": '$S/b.sh --flag "$@"\n', "bin/b.sh": 'next="$HERE/a.sh"\n'},
], ids=["shell scripts by path", "python modules running each other's script", "javascript modules",
        "unquoted shell command and an assigned path"])
def test_two_files_each_invoking_the_others_script_by_path_are_still_a_pair_4556(
        tree, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    a, b = sorted(tree)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: %s %s\n" % (a, b), "")


@pytest.mark.parametrize("tree", [
    {"veri/a.py": "import os, b as bee\n", "veri/b.py": "import veri.a\n"},
    {"veri/a.py": "from b import run\n", "veri/b.py": "from veri.a import x\n"},
    {"veri/a.py": "from veri import b\n", "veri/b.py": "from . import (\n    a,\n    c,\n)\n"},
], ids=["import", "from module import", "from package import module"])
def test_two_python_modules_each_importing_the_other_in_any_import_form_are_a_pair_4556(
        tree, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: veri/a.py veri/b.py\n", "")


def test_a_file_naming_the_others_path_only_in_a_comment_makes_no_pair_5417(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"infra/lib/backend-stack.ts": 'new URL("./health-handler.ts", import.meta.url)\n',
            "infra/lib/health-handler.ts": "// #2251: what X (infra/lib/backend-stack.ts) invokes the Lambda with\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    exit_and_output = (coupling.main(["base"]),) + tuple(capsys.readouterr())
    assert exit_and_output == (3, "", "")


@pytest.mark.parametrize("stem, ext, text, runs", [
    ('backend-stack', '.ts', b'// what X (infra/lib/backend-stack.ts) invokes the Lambda with.\n', False),
    ('backend-stack', '.ts', b'const a = 1; // (infra/lib/backend-stack.ts)\n', False),
    ('x', '.ts', b'/**\n * what X (infra/lib/x.ts) does\n */\n', False),
    ('x', '.ts', b'// see "infra/lib/x.ts"\n', False),
    ('x', '.ts', b'// see "infra/lib/x"\n', False),
    ('x', '.ts', b'run(["a //b", "infra/x.ts"])\n', True),
    ('x', '.ts', b"run(['a //b', 'infra/x.ts'])\n", True),
    ('x', '.ts', b"run([`a //b`, 'infra/x.ts'])\n", True),
    ('x', '.sh', b"x='a # b'; bash infra/x.sh\n", True),
    ('x', '.ts', b'const s = `a // b`; node infra/lib/x.ts\n', True),
    ('x', '.js', b'// see infra/lib/x.js\n', False),
    ('x', '.sh', b"echo 'run infra/x.sh first'\n", False),
    ('x', '.py', b'"""Run it.\nsee infra/x.py"""\n', False),
    ('x', '.sh', b'python3 infra/x.py\n', True),
    ('x', '.ts', b'x = "a\n// see "infra/lib/x.ts"\n', False),
    ('x', '.ts', b"x = 'a\n// see 'infra/lib/x.ts'\n", False),
    ('x', '.ts', b'x = `a\n// see "infra/lib/x.ts" `\n', False),
    ('x', '.ts', b"/* from './lib/x' */\n", False),
    ('x', '.ts', b'/* a */ node infra/lib/x.ts /* b */\n', True),
    ('x', '.ts', b'# see infra/lib/x.ts\n', False),
    ('x', '.ts', b'echo ${#a} && node infra/lib/x.ts\n', True),
    ('x', '.ts', b'curl http://h && node infra/lib/x.ts\n', True),
    ('x', '.ts', b'dir=${0%/*}\nnode infra/lib/x.ts\nname=${f##*/}\n', True),
    ('x', '.ts', b'for f in lib/*; do :; done\nnode infra/lib/x.ts\nls a/*/b\n', True),
    ('x', '.ts', b'y=${x//a/b}; node infra/lib/x.ts\n', True),
    ('x', '.py', b'n = t // 2; subprocess.run(["node", "infra/lib/x.py"])\n', True),
    ('x', '.ts', b'curl file:///tmp/a && node infra/lib/x.ts\n', True),
    ('x', '.sh', b'x="a # b"; bash infra/x.sh\n', True),
    ('x', '.py', b'print("a # b"); subprocess.run(["node", "infra/lib/x.py"])\n', True),
    ('x', '.py', b'# see infra/lib/x.py\n', False),
    ('x', '.ts', b'const s = "a"; // see infra/lib/x.ts\n', False),
    ('x', '.ts', b'const s = ""; // see "infra/lib/x.ts"\n', False),
    ('x', '.ts', b"const s = ''; // see 'infra/lib/x.ts'\n", False),
    ('x', '.ts', b'const s = ``; // see ` "infra/lib/x.ts"\n', False),
])
def test_a_file_runs_the_others_script_by_path_only_outside_comments_and_longer_strings_5417(
        stem, ext, text, runs, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"infra/%s%s" % (stem, ext): "node infra/other%s\n" % ext, "infra/other%s" % ext: text.decode()}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    expected = (0, "mutual: %s %s\n" % tuple(sorted(tree)), "") if runs else (3, "", "")
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == expected


@pytest.mark.parametrize("statement", [
    "import { %s } from '%s';\n",
    "import {\n  %s,\n} from '%s';\n",
    "import { type T, %s } from '%s';\n",
], ids=["one line", "several lines", "a type and a value"])
def test_two_typescript_files_importing_values_from_each_other_by_parent_relative_path_are_a_pair_6114(
        statement, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/beta/access.ts": statement % ("save", "../order-book/store") + "export const load = 1;\n",
            "src/order-book/store.ts": statement % ("load", "../beta/access") + "export const save = 1;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: src/beta/access.ts src/order-book/store.ts\n", "")


def test_two_typescript_files_importing_values_from_each_other_by_alias_path_are_a_pair_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/alpha/lambda.ts": "import { save } from '@/beta/store';\nexport const load = 1;\n",
            "src/beta/store.ts": "import { load } from '@/alpha/lambda';\nexport const save = 1;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: src/alpha/lambda.ts src/beta/store.ts\n", "")


@pytest.mark.parametrize("statement", [
    "import lambda, { Ref } from '../beta/lambda';\n",
    "import { Ref } from '../beta/lambda.ts';\n",
], ids=["a default import named like the stem", "with its extension"])
def test_a_relative_import_of_a_same_named_file_elsewhere_makes_no_pair_exit_3_6114(
        statement, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/alpha/lambda.ts": "import { makeSync } from './sync';\n",
            "src/alpha/sync.ts": statement,
            "src/beta/lambda.ts": "export const Ref = 1;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("statement", [
    "import lambda, { $ref } from '../beta/lambda';\n",
    "import lambda, { /* a */ Ref } from '../beta/lambda';\n",
    "import lambda = require('../beta/lambda');\n",
], ids=["a dollar name beside the default", "a comment in the braces", "import equals require"])
def test_a_name_bound_like_the_stem_from_a_same_named_file_elsewhere_makes_no_pair_exit_3_6114(
        statement, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/alpha/lambda.ts": "import { makeSync } from './sync';\n",
            "src/alpha/sync.ts": statement,
            "src/beta/lambda.ts": "export const Ref = 1;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_two_typescript_files_importing_values_from_each_other_by_js_extension_specifier_are_a_pair_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/alpha/lambda.ts": "import { save } from './store.js';\nexport const load = 1;\n",
            "src/alpha/store.ts": "import { load } from './lambda.js';\nexport const save = 1;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: src/alpha/lambda.ts src/alpha/store.ts\n", "")


def test_typescript_files_importing_values_from_each_other_by_mjs_cjs_or_jsx_specifier_are_a_pair_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/esm/lambda.mts": "import { save } from './store.mjs';\nexport const load = 1;\n",
            "src/esm/store.mts": "import { load } from './lambda.mjs';\nexport const save = 1;\n",
            "src/cjs/access.cts": "import { put } from './queue.cjs';\nexport const get = 1;\n",
            "src/cjs/queue.cts": "import { get } from './access.cjs';\nexport const put = 1;\n",
            "src/view/panel.tsx": "import { draw } from './button.jsx';\nexport const open = 1;\n",
            "src/view/button.tsx": "import { open } from './panel.jsx';\nexport const draw = 1;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: src/cjs/access.cts src/cjs/queue.cts\n"
           "mutual: src/esm/lambda.mts src/esm/store.mts\n"
           "mutual: src/view/button.tsx src/view/panel.tsx\n", "")


def test_a_relative_js_specifier_in_a_shell_or_python_file_refers_to_no_same_named_script_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"bin/a.sh": "node './b.js'\n", "bin/b.sh": "node './a.js'\n",
            "lib/c.py": "run(['node', './d.js'])\n", "lib/d.py": "run(['node', './c.js'])\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_a_type_only_import_on_one_line_or_several_is_no_reference_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/gamma/access.ts": "import type { D } from '../delta/store';\n",
            "src/delta/store.ts": "import type { G } from '../gamma/access';\n",
            "src/lines/panel.ts": "import type {\n  B,\n} from '@/lines/button';\n",
            "src/lines/button.ts": "import type {\n  P,\n} from '@/lines/panel';\n",
            "src/one/queue.ts": "import type { W } from './worker';\nexport const put = 1;\n",
            "src/one/worker.ts": "import { put } from './queue';\nexport type W = number;\n",
            "src/sole/reader.ts": "import type D from './writer';\n",
            "src/sole/writer.ts": "import type R from './reader';\n",
            "src/star/left.ts": "import type * as N from './right';\n",
            "src/star/right.ts": "import type * as M from './left';\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", ""), "every type-only import form"


def test_a_value_import_beside_the_words_import_type_is_still_a_reference_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/note/a.ts": "// we import type names too\nimport { b } from './b';\n",
            "src/note/b.ts": "import type from './a';\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (0, "mutual: src/note/a.ts src/note/b.ts\n", "")


def test_a_type_only_import_below_the_first_line_is_no_reference_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/low/a.ts": "export const a = 1;\nimport type { B } from './b';\n",
            "src/low/b.ts": "import { a } from './a';\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_two_typescript_files_re_exporting_values_from_each_other_by_relative_path_are_a_pair_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/beta/access.ts": "export { save } from '../order-book/store';\nexport const load = 1;\n",
            "src/order-book/store.ts": "export * from '../beta/access';\nexport const save = 1;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: src/beta/access.ts src/order-book/store.ts\n", "")


def test_a_type_only_re_export_on_one_line_or_several_is_no_reference_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/gamma/access.ts": "export type { D } from '../delta/store';\n",
            "src/delta/store.ts": "export type { G } from '../gamma/access';\n",
            "src/lines/panel.ts": "export type {\n  B,\n} from '@/lines/button';\n",
            "src/lines/button.ts": "export type {\n  P,\n} from '@/lines/panel';\n",
            "src/one/queue.ts": "export type { W } from './worker';\nexport const put = 1;\n",
            "src/one/worker.ts": "import { put } from './queue';\nexport type W = number;\n",
            "src/star/left.ts": "export type * from './right';\n",
            "src/star/right.ts": "export type * as M from './left';\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", ""), "every type-only re-export form"


def test_an_import_whose_every_name_carries_an_inline_type_is_no_reference_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/gamma/access.ts": "import { type D, type E } from '../delta/store';\n",
            "src/delta/store.ts": "import { type G } from '../gamma/access';\n",
            "src/lines/panel.ts": "import {\n  type B,\n  type C,\n} from '@/lines/button';\n",
            "src/lines/button.ts": "import {\n  type P,\n} from '@/lines/panel';\n",
            "src/one/queue.ts": "import { type W } from './worker';\nexport const put = 1;\n",
            "src/one/worker.ts": "import { put } from './queue';\nexport type W = number;\n"}
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def queues_and_workers(braces):
    """A queue/worker pair under src/<name> for each entry of <braces>, the queue's import braces holding its text."""
    value = "import { put } from './queue';\nexport type W = number;\nexport type X = number;\n"
    typed = "import {\n%s} from './worker';\nexport const put = 1;\n"
    tree = {}
    for name, held in braces.items():
        tree["src/%s/queue.ts" % name] = typed % held
        tree["src/%s/worker.ts" % name] = value
    return tree


def test_a_several_line_all_inline_type_import_with_a_comment_in_its_braces_is_no_reference_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = queues_and_workers({"above": "  // the worker's shapes, both erased\n  type W,\n  type X,\n",
                               "after": "  type W, // erased\n  type X, // erased too\n",
                               "block": "  /* erased */\n  type W,\n  type X,\n"})
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_a_several_line_all_inline_type_import_with_a_comma_in_a_brace_comment_is_no_reference_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = queues_and_workers({"last": "  type W,\n  type X // last, erased\n",
                               "block": "  type W /* a, b */,\n  type X,\n"})
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_a_several_line_type_only_statement_with_a_quote_in_a_brace_comment_is_no_reference_exit_3_6114(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    value = "import { put } from './queue';\nexport type W = number;\n"
    typed = "%s type {\n%s} from './worker';\nexport const put = 1;\n"
    held = {"apostrophe": ("import", "  // the worker's shape\n  W,\n"),
            "double": ("import", "  W, /* a 12\" queue */\n"),
            "exported": ("export", "  // the worker's shape\n  W,\n"),
            "reexported": ("export", "  W, /* the \"worker\" shape */\n")}
    tree = {}
    for name, (keyword, braces) in held.items():
        tree["src/%s/queue.ts" % name] = typed % (keyword, braces)
        tree["src/%s/worker.ts" % name] = value
    write(tmp_path, tree)
    range_git(fake_processes, list(tree), list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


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


@pytest.mark.parametrize("text", [
    "import w from '/src/widget'\n",
    "import(/* @vite-ignore */ '/src/widget')\n",
    "require(__dirname + '/widget')\n",
    "require(__dirname + '/../src/widget')\n",
    "require(path.join(\n  __dirname,\n  '/widget'\n))\n",
    "call('/widget')\n",
    "import w from '@/widget'\n",
    "import w from 'src/widget'\n",
])
def test_an_extensionless_path_that_may_name_the_other_typescript_file_keeps_the_pair_6562(
        text, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/widget.ts": "import { page } from './page'\n", "src/page.ts": text}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/page.ts"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: src/page.ts src/widget.ts\n", "")


@pytest.mark.parametrize("widget, text", [
    ("my-src/my-widget.ts", "call('/my-src/my-widget')\n"),
    ("widget.ts", "call('/widget')\n"),
    ("src/widget.ts", "call('/api/widget')\nimport w from './widget'\n"),
    ("src/widget.ts", "call('/api/widget')\nimport w from '@/widget'\n"),
    ("src/widget.ts", "fetch('https://h.example/api/widget')\nimport w from './widget'\n"),
    ("src/widget.ts", "fetch('https://h.example/api/widget')\nimport w from '@/widget'\n"),
    ("src/widget.ts", "call('/api/widget.ts')\n"),
    ("src/widget.ts", "fetch('https://h.example/api/widget.ts')\n"),
])
def test_a_typescript_pair_with_a_path_that_still_counts_is_reported_6562(
        widget, text, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    page = os.path.join(os.path.dirname(widget), "page.ts")
    tree = {widget: "import { page } from './page'\n", page: text}
    write(tmp_path, tree)
    range_git(fake_processes, [page], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: %s %s\n" % tuple(sorted((page, widget))), "")


@pytest.mark.parametrize("ext, back, text", [
    ("rb", "require_relative './page'\n", "require '/opt/lib/widget'\n"),
    ("sh", ". './page.sh'\n", ". '/opt/lib/widget'\n"),
])
def test_a_path_that_is_not_the_end_of_the_other_file_of_another_language_still_keeps_the_pair_6562(
        ext, back, text, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    widget, page = "src/widget." + ext, "src/page." + ext
    tree = {widget: back, page: text}
    write(tmp_path, tree)
    range_git(fake_processes, [page], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (
        0, "mutual: %s %s\n" % (page, widget), "")


@pytest.mark.parametrize("ext, text", [
    *((ext, "call('/api/widget')\n") for ext in ("js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts")),
    ("ts", "{ path: \"/api/widget\" }\n"),
    ("ts", "fetch(API + '/api/widget')\n"),
])
def test_a_rooted_path_that_is_not_the_end_of_the_other_javascript_or_typescript_file_makes_no_pair_exit_3_6562(
        ext, text, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    widget, page = "src/widget." + ext, "src/page." + ext
    tree = {widget: "import { page } from './page'\n", page: text}
    write(tmp_path, tree)
    range_git(fake_processes, [page], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("scheme", ["http", "https", "ws", "wss"])
def test_a_web_address_ending_in_the_others_stem_in_a_typescript_file_makes_no_pair_exit_3_6562(
        scheme, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/widget.ts": "import { page } from './page'\n",
            "src/page.ts": "fetch('%s://h.example/api/widget')\n" % scheme}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/page.ts"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_a_web_address_with_a_dot_dot_segment_in_a_typescript_file_makes_no_pair_exit_3_6562(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/widget.ts": "import { page } from './page'\n",
            "src/page.ts": "fetch('https://h.example/a/../api/widget')\n"}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/page.ts"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


def test_a_rooted_path_with_dots_inside_a_segment_name_in_a_typescript_file_makes_no_pair_exit_3_6562(
        tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/widget.ts": "import { page } from './page'\n", "src/page.ts": "call('/api..v2/widget')\n"}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/page.ts"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")


@pytest.mark.parametrize("text", ["call('/api/my-widget')\n", "fetch('https://h.example/api/my-widget')\n"])
def test_a_path_that_is_not_the_end_of_a_dashed_typescript_file_makes_no_pair_exit_3_6562(
        text, tmp_path, monkeypatch, capsys, coupling, fake_processes):
    tree = {"src/my-widget.ts": "import { page } from './page'\n", "src/page.ts": text}
    write(tmp_path, tree)
    range_git(fake_processes, ["src/page.ts"], list(tree))
    monkeypatch.chdir(tmp_path)
    assert (coupling.main(["base"]),) + tuple(capsys.readouterr()) == (3, "", "")
