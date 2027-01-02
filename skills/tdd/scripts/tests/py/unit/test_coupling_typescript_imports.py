"""In-process cases for veri/coupling.py: TypeScript imports and re-exports by path, and type-only ones (#6114)."""
import importlib

import pytest
from coupling_support import range_git, write


@pytest.fixture
def coupling():
    return importlib.import_module("veri.coupling")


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
