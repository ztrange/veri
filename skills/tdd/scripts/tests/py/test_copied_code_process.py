"""Cases for copied-code.sh (PRD 063.1) that drive a real git repository."""
import re
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo

COPIED = """    handle = open(path)
    text = handle.read()
    handle.close()
    rows = text.splitlines()
    rows = [row for row in rows if row]
"""

REGION = "def read(path):\n" + COPIED + "    return rows\n"

LEDGER = """# Issue 12: replace the reader

- [x] surround `src/reader.py::read` through `bin/read` ⟦phases: seam,surround⟧ ⟦criterion 1⟧
- [ ] the store loads the rows of a file ⟦replacement⟧ ⟦criterion 1⟧
"""


def copied_code(repo, *args):
    return subprocess.run([str(SCRIPTS / "copied-code.sh"), *args], cwd=repo, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=60)


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_region_lines_added_uncommitted_to_a_tracked_file_exit_1_and_are_printed_with_their_place(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n\n\ndef load(path):\n" + COPIED + "    return tuple(rows)\n")

    found, bare = copied_code(repo, "12"), copied_code(repo)

    assert (found.returncode, found.stdout) == (1, "src/store.py:5-9\n" + COPIED), found.stderr
    assert (bare.returncode, bare.stderr.startswith("usage: copied-code.sh <n>")) == (2, True), bare.stderr


FIRST, SECOND, THIRD, FOURTH, FIFTH = COPIED.splitlines(keepends=True)


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("added", [
    FIRST + SECOND + THIRD + FOURTH,
    FIRST + SECOND + THIRD + "    path = None\n" + FOURTH + FIFTH + "    return rows\n",
], ids=["four-consecutive", "six-split-three-and-three"])
def test_6325_added_lines_with_no_run_of_five_region_lines_exit_3_and_print_nothing(tmp_path, added):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n\n\ndef load(path):\n" + added)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_region_lines_in_a_new_untracked_file_exit_1_and_are_printed_with_their_place(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "loader.py").write_text("def load(path):\n" + COPIED + "    return tuple(rows)\n")

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/loader.py:2-6\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_lines_copied_into_a_file_with_no_trailing_newline_are_printed_whole_with_their_place(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\nTAIL = 1",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\nTAIL = 1\n" + COPIED.removesuffix("\n"))

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:3-7\n" + COPIED), found.stderr


MORE = """    head = rows[0]
    tail = rows[1:]
    keys = head.split(",")
    pairs = [dict(zip(keys, row.split(","))) for row in tail]
    pairs.sort(key=str)
"""

TWO_RUN_REGION = "def read(path):\n" + COPIED + MORE + "    return pairs\n"

APART = "    path = None\n"

FILLER = "".join("    value_%d = %d\n%s" % (i, i, THIRD) for i in range(50))


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("added, runs", [
    ({"store": COPIED + APART + MORE}, [("store", 2, COPIED), ("store", 8, MORE)]),
    ({"store": COPIED, "writer": MORE}, [("store", 2, COPIED), ("writer", 2, MORE)]),
    ({"store": MORE + APART + COPIED}, [("store", 2, MORE), ("store", 8, COPIED)]),
    ({"store": COPIED + APART + COPIED}, [("store", 2, COPIED), ("store", 8, COPIED)]),
    ({"store": FILLER + COPIED + FILLER}, [("store", 102, COPIED)]),
], ids=["two-in-one-file", "one-in-each-of-two-files", "opposite-order", "same-run-twice", "in-a-long-block"])
def test_6325_every_copied_run_is_printed_with_its_own_place_and_lines(tmp_path, added, runs):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": TWO_RUN_REGION, "src__store.py": "import os\n",
                                       "src__writer.py": "import os\n", ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    for name, body in added.items():
        (repo / "src" / (name + ".py")).write_text("import os\n" + body)

    found = copied_code(repo, "12")

    printed = sorted(re.split(r"(?m)^(?=src/)", found.stdout)[1:])
    expected = sorted("src/%s.py:%d-%d\n%s" % (name, first, first + 4, lines) for name, first, lines in runs)
    assert (found.returncode, printed) == (1, expected), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_a_run_of_eight_region_lines_is_printed_once_and_whole(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": TWO_RUN_REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    eight = COPIED + "".join(MORE.splitlines(keepends=True)[:3])
    (repo / "src" / "store.py").write_text("import os\n" + eight)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-9\n" + eight), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_a_run_split_by_a_blank_line_git_keeps_as_context_exits_1_and_is_printed_whole(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n\nTAIL = 1\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    split = FIRST + SECOND + THIRD + "\n" + FOURTH + FIFTH
    (repo / "src" / "store.py").write_text("import os\n" + split + "TAIL = 1\n")

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-7\n" + split), found.stderr


TWO_GROUP_LEDGER = """# Issue 12: replace the reader and the parser

- [x] surround `src/reader.py::read` through `bin/read` ⟦phases: seam,surround⟧ ⟦criterion 1⟧
- [x] the store loads the rows of a file ⟦replacement⟧ ⟦criterion 1⟧
- [x] surround `src/parser.py::parse` through `bin/parse` ⟦phases: seam,surround⟧ ⟦criterion 1⟧
- [ ] the writer pairs the rows with their keys ⟦replacement⟧ ⟦criterion 1⟧
"""


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("copied, code, printed", [
    (MORE, 1, "src/store.py:2-6\n" + MORE),
    (COPIED, 3, ""),
], ids=["lines-of-the-second-region", "lines-of-the-first-region"])
def test_6325_a_step_of_the_second_group_is_compared_with_the_second_region_only(tmp_path, copied, code, printed):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__parser.py": "def parse(rows):\n" + MORE,
                                       "src__store.py": "import os\n", ".tdd__issue-12.md": TWO_GROUP_LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + copied)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (code, printed), found.stderr


LATER_GROUP_LEDGER = LEDGER + """- [ ] surround `src/parser.py::parse` through `bin/parse` ⟦phases: seam,surround⟧ ⟦criterion 1⟧
- [ ] the writer pairs the rows with their keys ⟦replacement⟧ ⟦criterion 1⟧
"""


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_a_later_groups_surround_step_already_in_the_ledger_is_not_the_region_compared_with(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__parser.py": "def parse(rows):\n" + MORE,
                                       "src__store.py": "import os\n", ".tdd__issue-12.md": LATER_GROUP_LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


LINES = [FIRST, SECOND, THIRD, FOURTH, FIFTH]

SPACED = "\n".join(LINES)


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("body, added, last", [
    (COPIED, "".join("    " + line for line in LINES), 6),
    (COPIED, "".join(line.replace("\n", "  \t\n") for line in LINES), 6),
    (COPIED, SPACED, 10),
    (SPACED, COPIED, 6),
], ids=["leading-whitespace", "trailing-whitespace", "blank-lines-in-the-added-only", "blank-lines-in-the-region-only"])
def test_6325_a_run_of_five_differing_in_edge_whitespace_or_blank_lines_only_exits_1(tmp_path, body, added, last):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": "def read(path):\n" + body + "    return rows\n",
                                       "src__store.py": "import os\n", ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + added)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-%d\n" % last + added), found.stderr


IMAGE = b"\x89PNG\r\n\x1a\n\xff\xfe\n"

ACCENTED = "src/dépôt store.py"


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("name, tracked, images", [
    ("src/store.py", True, True),
    (ACCENTED, True, False),
    (ACCENTED, False, False),
], ids=["beside-a-new-and-a-changed-image", "tracked-name-with-space-and-accent", "new-name-with-space-and-accent"])
def test_6325_five_copied_lines_exit_1_whatever_files_the_step_touched(tmp_path, name, tracked, images):
    repo = new_repo(tmp_path / "repo")
    (repo / "logo.png").write_bytes(IMAGE)
    before = {name.replace("/", "__"): "import os\n"} if tracked else {}
    base = commit_all(repo, "base", **{"src__reader.py": REGION, ".tdd__issue-12.md": LEDGER}, **before)
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / name).write_text("import os\n" + COPIED)
    if images:
        (repo / "logo.png").write_bytes(IMAGE + IMAGE)
        (repo / "icon.png").write_bytes(IMAGE)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "%s:2-6\n%s" % (name, COPIED)), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("region", [
    "`src/reader.py:5-9`",
    "`src/reader.py:5\u20139`",
    "lines `5-9` of `src/reader.py`",
    "lines `5\u20139` of `src/reader.py`",
], ids=["colon-hyphen", "colon-en-dash", "lines-of-hyphen", "lines-of-en-dash"])
def test_6325_a_region_worded_as_a_line_range_is_read(tmp_path, region):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": "import os\n\n\n" + REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER.replace("`src/reader.py::read`", region)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


SEAM = "def load(path):\n    return tuple(read(path))\n\n\n"


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("step", [
    "surround `read` in `src/reader.py` through `load`",
    "surround `src/reader.py` `read` through `load`",
    "through `load`, surround `read` in `src/reader.py`",
    "through `load`, surround `src/reader.py` `read`",
], ids=["symbol-before-seam-after", "symbol-after-seam-after",
        "symbol-before-seam-first", "symbol-after-seam-first"])
def test_6325_a_region_worded_as_a_symbol_beside_its_file_is_read_and_never_the_seam(tmp_path, step):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{
        "src__reader.py": SEAM + REGION, "src__store.py": "import os\n",
        ".tdd__issue-12.md": LEDGER.replace("surround `src/reader.py::read` through `bin/read`", step)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("step", [
    "surround `read` of `src/reader.py` through `load`",
    "surround `src/reader.py`, function `read`, through `load`",
], ids=["symbol-of-file", "file-comma-function-symbol"])
def test_6325_a_region_worded_with_words_between_its_symbol_and_file_is_read_and_never_the_seam(tmp_path, step):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{
        "src__reader.py": SEAM + REGION, "src__store.py": "import os\n",
        ".tdd__issue-12.md": LEDGER.replace("surround `src/reader.py::read` through `bin/read`", step)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_a_symbol_with_a_signature_over_several_lines_is_read_to_its_last_line(tmp_path):
    repo = new_repo(tmp_path / "repo")
    region = "def read(\n    path,\n    encoding=None,\n):\n" + COPIED
    base = commit_all(repo, "base", **{"src__reader.py": region, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("step", [
    "wrap parse() in src/parse.py:10-80 through bin/parse",
    "wrap parse() in src/parse.py:10\u201380 through bin/parse",
    "surround parse() in src/parse.py through bin/parse",
    "surround src/parse.py::parse through bin/parse",
], ids=["line-range-hyphen", "line-range-en-dash", "call-in-file", "file-colons-symbol"])
def test_6325_a_region_worded_without_backquotes_is_read_and_never_the_seam(tmp_path, step):
    repo = new_repo(tmp_path / "repo")
    region = "def parse(path):\n" + COPIED + "".join("    pad_%d = %d\n" % (i, i) for i in range(65))
    base = commit_all(repo, "base", **{
        "src__parse.py": "import os\n" * 9 + region, "src__store.py": "import os\n",
        "bin__parse": "exec python3 src/parse.py\n",
        ".tdd__issue-12.md": LEDGER.replace("surround `src/reader.py::read` through `bin/read`", step)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


METHOD = "    def read(self, path):\n" + "".join("    " + line for line in LINES)

DECOY = "class Writer:\n    def read(self, path):\n        return path\n\n\n"


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("symbol, region", [
    ("Reader", "class Reader:\n" + METHOD),
    ("read", "async def read(path):\n" + COPIED),
    ("Reader.read", DECOY + "class Reader:\n" + METHOD),
], ids=["class", "async-def", "method"])
def test_6325_a_region_symbol_that_is_a_class_an_async_def_or_a_method_is_read_to_its_last_line(
        tmp_path, symbol, region):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": region, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER.replace("::read`", "::%s`" % symbol)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


SIBLING = "\n    def parse(self, rows):\n" + "".join("    " + line for line in MORE.splitlines(keepends=True))


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("step", [
    "surround `Reader.read` in `src/reader.py` through `load`",
    "surround Reader.read() in src/reader.py through bin/load",
    "surround src/reader.py::Reader.read through bin/load",
], ids=["backquoted-symbol-in-file", "call-in-file", "file-colons-symbol"])
def test_6325_a_method_worded_class_dot_method_is_read_as_that_method_in_every_other_wording(tmp_path, step):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{
        "src__reader.py": DECOY + "class Reader:\n" + METHOD + SIBLING, "src__store.py": "import os\n",
        ".tdd__issue-12.md": LEDGER.replace("surround `src/reader.py::read` through `bin/read`", step)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED + APART + MORE)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


JAVASCRIPT = """function read(path) {
    if (!path) {
        return [];
    }
    const text = load(path);
    const rows = text.split("\\n");
    const kept = rows.filter(Boolean);
    return kept;
}
"""

GO = """func read(path string) []string {
    if path == "" {
        return nil
    }
    text := load(path)
    rows := strings.Split(text, "\\n")
    kept := compact(rows)
    return kept
}
"""

SHELL = """read() {
    [ -n "$1" ] || {
        return 1
    }
    text=$(cat "$1")
    rows=$(printf '%s\\n' "$text")
    kept=$(printf '%s\\n' "$rows" | grep .)
    printf '%s\\n' "$kept"
}
"""


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("suffix, symbol", [("js", JAVASCRIPT), ("go", GO), ("sh", SHELL)],
                         ids=["javascript", "go", "shell"])
def test_6325_a_symbol_written_with_braces_is_read_to_its_last_line(tmp_path, suffix, symbol):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader." + suffix: symbol, "src__store." + suffix: "\n",
                                       ".tdd__issue-12.md": LEDGER.replace("reader.py", "reader." + suffix)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    last_five = "".join(symbol.splitlines(keepends=True)[-5:])
    (repo / "src" / ("store." + suffix)).write_text("\n" + last_five)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.%s:2-6\n%s" % (suffix, last_five)), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_a_braced_symbol_with_a_signature_over_several_lines_is_read_to_its_last_line(tmp_path):
    repo = new_repo(tmp_path / "repo")
    region = JAVASCRIPT.replace("function read(path) {", "function read(\n    path,\n) {")
    base = commit_all(repo, "base", **{"src__reader.js": region, "src__store.js": "\n",
                                       ".tdd__issue-12.md": LEDGER.replace("reader.py", "reader.js")})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    last_five = "".join(region.splitlines(keepends=True)[-5:])
    (repo / "src" / "store.js").write_text("\n" + last_five)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.js:2-6\n" + last_five), found.stderr


NEIGHBOUR = """    const first = items[0];
    const rest = items.slice(1);
    const names = first.split(",");
    const table = rest.map((item) => item.split(","));
    table.sort();
"""

END_OF_READ = "".join(JAVASCRIPT.splitlines(keepends=True)[-5:])

METHOD_OF_A_CLASS = "".join("    " + line for line in JAVASCRIPT.replace("function ", "").splitlines(keepends=True))


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("source, own", [
    ("function main(path) {\n    const items = read(path);\n" + NEIGHBOUR + "    return table;\n}\n\n" + JAVASCRIPT,
     END_OF_READ),
    ("function load_read(items) {\n" + NEIGHBOUR + "    return table;\n}\n\n" + JAVASCRIPT, END_OF_READ),
    ("class Reader {\n" + METHOD_OF_A_CLASS + "\n    parse(items) {\n" + NEIGHBOUR + "        return table;\n"
     "    }\n}\n", "".join(METHOD_OF_A_CLASS.splitlines(keepends=True)[-5:])),
], ids=["called-above", "longer-name-above", "method-before-a-method"])
def test_6325_a_javascript_symbol_is_read_from_its_own_definition_to_its_own_end(tmp_path, source, own):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.js": source, "src__store.js": "\n",
                                       ".tdd__issue-12.md": LEDGER.replace("reader.py", "reader.js")})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")

    (repo / "src" / "store.js").write_text("\n" + own)
    of_read = copied_code(repo, "12")
    (repo / "src" / "store.js").write_text("\n" + NEIGHBOUR)
    of_neighbour = copied_code(repo, "12")

    assert (of_read.returncode, of_read.stdout, of_neighbour.returncode, of_neighbour.stdout) == (
        1, "src/store.js:2-6\n" + own, 3, ""), of_read.stderr + of_neighbour.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("step", [
    "surround `src/reader.py` `Reader.read` through `load`",
    "surround `src/reader.py`, function `Reader.read`, through `load`",
], ids=["file-then-symbol", "file-comma-function-symbol"])
def test_6325_a_method_worded_with_its_file_first_is_read_as_that_method(tmp_path, step):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{
        "src__reader.py": DECOY + "class Reader:\n" + METHOD + SIBLING, "src__store.py": "import os\n",
        ".tdd__issue-12.md": LEDGER.replace("surround `src/reader.py::read` through `bin/read`", step)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")

    (repo / "src" / "store.py").write_text("import os\n" + COPIED)
    of_read = copied_code(repo, "12")
    (repo / "src" / "store.py").write_text("import os\n" + MORE)
    of_parse = copied_code(repo, "12")

    assert (of_read.returncode, of_read.stdout, of_parse.returncode, of_parse.stdout) == (
        1, "src/store.py:2-6\n" + COPIED, 3, ""), of_read.stderr + of_parse.stderr


CALLED_ABOVE = """function main(path) {
    if (read(path).length === 0) {
        return 0;
    }
    return 1;
}

""" + JAVASCRIPT

LONGER_NAME_ABOVE = "func spread(items []string) []string {\n" + NEIGHBOUR + "    return table\n}\n\n" + GO

ARROW = JAVASCRIPT.replace("function read(path) {", "const read = (path) => {").removesuffix("}\n") + "};\n"


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("suffix, symbol, source", [
    ("js", "read", CALLED_ABOVE),
    ("go", "read", LONGER_NAME_ABOVE),
    ("go", "read", GO.replace("func read(", "func (r *Reader) read(")),
    ("js", "Reader.read", "class Reader {\n" + METHOD_OF_A_CLASS + "}\n"),
    ("js", "read", ARROW),
    ("sh", "read", SHELL.replace("read() {", "function read {")),
    ("js", "read", JAVASCRIPT.replace("function read(", "function* read(")),
    ("js", "read", ARROW.replace("const read = ", "const read =\n    ")),
], ids=["javascript-called-higher-up", "go-below-a-longer-name", "go-method", "javascript-class-method",
        "javascript-arrow-constant", "shell-function-without-parentheses", "javascript-generator",
        "javascript-arrow-wrapped-after-equals"])
def test_6325_the_definition_of_a_braced_symbol_is_found_and_read_to_its_own_closing_brace(
        tmp_path, suffix, symbol, source):
    repo = new_repo(tmp_path / "repo")
    ledger = LEDGER.replace("reader.py::read", "reader.%s::%s" % (suffix, symbol))
    base = commit_all(repo, "base", **{"src__reader." + suffix: source, "src__store." + suffix: "\n",
                                       ".tdd__issue-12.md": ledger})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    definition = METHOD_OF_A_CLASS if symbol == "Reader.read" else source
    last_five = "".join(definition.splitlines(keepends=True)[-5:])
    (repo / "src" / ("store." + suffix)).write_text("\n" + last_five)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.%s:2-6\n%s" % (suffix, last_five)), found.stderr


CALL_WITH_OPTIONS = """read(path, {
        encoding: "utf8",
    });
}

""" + JAVASCRIPT


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("opening", [
    "async function main(path) {\n    await ",
    "function main(path) {\n    return ",
], ids=["awaited-call", "returned-call"])
def test_6325_a_call_after_another_word_that_opens_a_brace_is_not_taken_for_the_definition(tmp_path, opening):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.js": opening + CALL_WITH_OPTIONS, "src__store.js": "\n",
                                       ".tdd__issue-12.md": LEDGER.replace("reader.py", "reader.js")})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.js").write_text("\n" + END_OF_READ)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.js:2-6\n" + END_OF_READ), found.stderr


ONE_LINE_ABOVE = "function read(p) { return p; }\n\nfunction parse(items) {\n" + NEIGHBOUR + "    return table;\n}\n"


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_a_braced_symbol_written_on_one_line_is_read_as_that_line_alone(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.js": ONE_LINE_ABOVE, "src__store.js": "\n",
                                       ".tdd__issue-12.md": LEDGER.replace("reader.py", "reader.js")})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.js").write_text("\n" + NEIGHBOUR)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


SIGNATURE_WITH_CALLS = JAVASCRIPT.replace("function read(path) {",
                                          "function read(\n    path,\n    limit = count(),\n) {")

MENTIONED_ABOVE = """let read = 0;

function main(items) {
    if (read) {
        return 0;
    }
""" + NEIGHBOUR + "    return table;\n}\n\n" + JAVASCRIPT


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("source", [SIGNATURE_WITH_CALLS, MENTIONED_ABOVE],
                         ids=["signature-holding-parentheses", "name-mentioned-above"])
def test_6325_a_braced_definition_is_read_past_parentheses_in_its_signature_and_mentions_above_it(tmp_path, source):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.js": source, "src__store.js": "\n",
                                       ".tdd__issue-12.md": LEDGER.replace("reader.py", "reader.js")})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.js").write_text("\n" + END_OF_READ)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.js:2-6\n" + END_OF_READ), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_lines_of_the_regions_file_just_after_its_last_line_exit_3_and_print_nothing(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{
        "src__reader.py": REGION + MORE, "src__store.py": "import os\n",
        ".tdd__issue-12.md": LEDGER.replace("`src/reader.py::read`", "`src/reader.py:1-7`")})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + MORE)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_region_lines_added_to_test_files_only_exit_3_and_print_nothing(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "tests__builders.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "tests" / "builders.py").write_text("import os\n" + COPIED)
    (repo / "src" / "store.test.js").write_text(COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_lines_the_region_held_at_the_branch_base_exit_1_after_a_later_commit_changed_them(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    commit_all(repo, "an earlier step of the run", **{"src__reader.py": "def read(path):\n" + MORE
                                                     + "    return rows\n"})
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:2-6\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_lines_the_steps_green_and_refactor_commits_added_exit_1_on_a_clean_refactor_pending_step(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    head, tail = "import os\n\n\ndef load(path):\n", "    return tuple(rows)\n"
    pending = LEDGER.replace("- [ ] the store loads the rows of a file ⟦replacement⟧ ⟦criterion 1⟧",
                             "- [x] the store loads the rows of a file ⟦replacement⟧ ⟦criterion 1⟧ ⟂ refactor pending")
    commit_all(repo, "feat: the store loads the rows of a file (#12)",
               **{"src__store.py": head + FIRST + SECOND + tail, ".tdd__issue-12.md": pending})
    commit_all(repo, "refactor: read the rows in the store (#12)", **{"src__store.py": head + COPIED + tail})

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:5-9\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_lines_the_green_commit_added_exit_1_after_a_later_commit_added_a_ledger_step(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    pending = LEDGER.replace("- [ ] the store loads the rows of a file ⟦replacement⟧ ⟦criterion 1⟧",
                             "- [x] the store loads the rows of a file ⟦replacement⟧ ⟦criterion 1⟧ ⟂ refactor pending")
    commit_all(repo, "feat: the store loads the rows of a file (#12)",
               **{"src__store.py": "import os\n\n\ndef load(path):\n" + COPIED + "    return tuple(rows)\n",
                  ".tdd__issue-12.md": pending})
    commit_all(repo, "plan: add a step while the conductor is live (#12)",
               **{".tdd__issue-12.md": pending + "- [ ] the store skips a comment row ⟦criterion 1⟧\n"})

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:5-9\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_region_lines_an_earlier_done_steps_commit_added_exit_3_on_a_step_that_copied_nothing(tmp_path):
    repo = new_repo(tmp_path / "repo")
    ledger = LEDGER + "- [ ] the writer saves the rows to a file ⟦replacement⟧ ⟦criterion 1⟧\n"
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       "src__writer.py": "import os\n", ".tdd__issue-12.md": ledger})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    commit_all(repo, "feat: the store loads the rows of a file (#12)",
               **{"src__store.py": "import os\n\n\ndef load(path):\n" + COPIED + "    return tuple(rows)\n",
                  ".tdd__issue-12.md": ledger.replace("- [ ] the store loads", "- [x] the store loads")})
    (repo / "src" / "writer.py").write_text("import os\n\n\ndef save(path, rows):\n    path.write_text(rows)\n")

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("region", [
    "src/later.py::read",
    "src/reader.py::parse",
    "src/reader.py:2-20",
], ids=["file-not-at-base", "symbol-not-in-file", "range-past-the-end"])
def test_6325_a_region_that_cannot_be_read_at_the_branch_base_exits_2_naming_its_step(tmp_path, region):
    repo = new_repo(tmp_path / "repo")
    step = "surround `%s` through `bin/read`" % region
    base = commit_all(repo, "base", **{
        "src__reader.py": REGION, "src__store.py": "import os\n",
        ".tdd__issue-12.md": LEDGER.replace("surround `src/reader.py::read` through `bin/read`", step)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "later.py").write_text(REGION)
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout, step in found.stderr) == (2, "", True), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("ledger", [
    LEDGER.replace(" ⟦replacement⟧", ""),
    "".join(line for line in LEDGER.splitlines(keepends=True) if "⟦phases: seam,surround⟧" not in line),
], ids=["not-a-replacement-step", "no-surround-step-before-it"])
def test_6325_an_open_step_with_no_region_to_compare_with_exits_2_saying_so(tmp_path, ledger):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": ledger})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout, "no region" in found.stderr) == (2, "", True), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_a_run_with_no_branch_base_record_exits_2_naming_the_record(tmp_path):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n", ".tdd__issue-12.md": LEDGER})
    (repo / "src" / "store.py").write_text("import os\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout, "issue-12-branch-base" in found.stderr) == (2, "", True), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_region_lines_in_a_git_ignored_run_file_exit_3_and_print_nothing(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, ".gitignore": ".tdd/*\n!.tdd/issue-12.md\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / ".tdd" / "issue-12-reason.md").write_text("src/store.py:5-9\n" + COPIED)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


@pytest.mark.process("copied-code.sh and git on a real linked worktree")
def test_6325_in_a_linked_worktree_the_branch_base_is_read_from_the_main_working_trees_record(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, ".tdd__issue-12.md": LEDGER})
    linked = repo / ".tdd" / "wt" / "12"
    git(repo, "worktree", "add", "-q", "-b", "tdd/12-reader", str(linked))
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (linked / "src" / "loader.py").write_text("def load(path):\n" + COPIED + "    return tuple(rows)\n")

    found = copied_code(linked, "12")

    assert (found.returncode, found.stdout) == (1, "src/loader.py:2-6\n" + COPIED), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_unchanged_region_lines_of_a_modified_file_neither_count_as_copied_nor_join_a_run(tmp_path):
    repo = new_repo(tmp_path / "repo")
    kept = COPIED + APART + FIRST + SECOND + THIRD
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "def load(path):\n" + kept,
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("def load(path):\n" + kept + FOURTH + FIFTH)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


DECORATORS = "@first\n@second\n@third\n@fourth\n"


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("symbol, opening", [("read", "def read(path):\n"), ("Reader", "class Reader:\n")],
                         ids=["def", "class"])
def test_6325_a_decorated_python_region_starts_at_its_def_or_class_line(tmp_path, symbol, opening):
    repo = new_repo(tmp_path / "repo")
    body = "".join(COPIED.splitlines(keepends=True)[:4])
    base = commit_all(repo, "base", **{"src__reader.py": DECORATORS + opening + body, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER.replace("::read`", "::%s`" % symbol)})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n" + DECORATORS + opening + body)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/store.py:6-10\n" + opening + body), found.stderr
