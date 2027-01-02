"""In-process cases for veri/coupling.py: a path that may or may not end in the other file (#6562)."""
import importlib
import os

import pytest
from coupling_support import range_git, write


@pytest.fixture
def coupling():
    return importlib.import_module("veri.coupling")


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
