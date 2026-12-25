"""In-process cases for veri/near_duplicates.py, the module near-duplicates.sh is a shim over."""
import importlib

import pytest

from repo_builder import commit_all, new_repo

USAGE = "usage: near-duplicates.sh <commit>\n"

TOTAL = """def total(items):
    sum_ = 0
    for item in items:
        sum_ += item.price
    return sum_
"""

WEIGHT = """
class Parcels:
    def weight(self):
        acc = 0
        for parcel in self:
            acc += parcel.mass
        return acc
"""


@pytest.fixture
def near_duplicates():
    return importlib.import_module("veri.near_duplicates")


def test_main_with_no_commit_returns_2_with_the_usage_line_on_stderr(capsys, near_duplicates, fake_processes):
    fake_processes()

    code = near_duplicates.main([])
    captured = capsys.readouterr()

    assert (code, captured.out) == (2, "")
    assert captured.err.endswith(USAGE)


def test_main_with_an_unresolvable_commit_returns_2_with_the_usage_line_on_stderr(
        monkeypatch, tmp_path, capsys, near_duplicates, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git rev-parse --verify --quiet": (1, "", "")}, default=(0, "", ""))

    code = near_duplicates.main(["deadbeefdeadbeefdeadbeefdeadbeefdeadbeef"])
    captured = capsys.readouterr()

    assert (code, captured.out) == (2, "")
    assert captured.err.endswith(USAGE)


@pytest.mark.process("git over a scratch repository whose commit added a renamed, reindented copy of an older function")
def test_an_added_function_repeating_an_older_one_in_the_same_file_prints_the_pair_added_block_first(
        tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "same-file")
    commit_all(repo, "feat: total", **{"src__calc.py": TOTAL})
    added = commit_all(repo, "feat: weight", **{"src__calc.py": TOTAL + WEIGHT})
    assert run_cli(near_duplicates, [added], cwd=repo) == (0, "src/calc.py:8-12 src/calc.py:1-5\n", "")


@pytest.mark.process("git over a scratch repository whose commit added a copy, in one file, of a function in another file it touched")
def test_an_added_function_repeating_one_in_another_touched_file_prints_the_pair_across_the_files(
        tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "two-files")
    commit_all(repo, "feat: total", **{"src__calc.py": TOTAL})
    added = commit_all(repo, "feat: weight", **{"src__calc.py": TOTAL + "\nTAX = 2\n", "src__parcels.py": WEIGHT.lstrip()})
    assert run_cli(near_duplicates, [added], cwd=repo) == (0, "src/parcels.py:2-6 src/calc.py:1-5\n", "")


@pytest.mark.process("git over a scratch repository whose commit added a copy of a function in a file it did not touch")
def test_an_older_copy_in_a_file_the_commit_did_not_touch_is_not_reported(tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "untouched")
    commit_all(repo, "feat: total", **{"src__calc.py": TOTAL})
    added = commit_all(repo, "feat: weight", **{"src__parcels.py": WEIGHT.lstrip()})
    untouched_copy = run_cli(near_duplicates, [added], cwd=repo)
    assert untouched_copy == (3, "", "")


@pytest.mark.process("git over a scratch repository whose commit added an unrelated line to a file already holding two copies")
def test_a_pair_neither_side_of_which_holds_an_added_line_is_never_printed(tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "old-pair")
    commit_all(repo, "feat: total and weight", **{"src__calc.py": TOTAL + WEIGHT})
    added = commit_all(repo, "feat: tax", **{"src__calc.py": TOTAL + WEIGHT + "\nTAX = 2\n"})
    assert run_cli(near_duplicates, [added], cwd=repo)[1] == ""


@pytest.mark.process("git over a scratch repository whose commit added a copy matching on two counting lines and many brace-only and blank ones")
def test_a_run_of_fewer_than_3_counting_lines_prints_nothing_however_many_brace_only_or_blank_lines_it_spans(
        tmp_path, near_duplicates, run_cli):
    older = "function total(items) {\n  {\n  }\n\n  return items;\n}\n"
    copy = "\nfunction weight(parcels) {\n    {\n    }\n\n    return parcels;\n}\n"
    repo = new_repo(tmp_path / "braces")
    commit_all(repo, "feat: total", **{"src__calc.js": older})
    added = commit_all(repo, "feat: weight", **{"src__calc.js": older + copy})
    assert run_cli(near_duplicates, [added], cwd=repo)[1] == ""


@pytest.mark.process("git over a scratch repository whose commit added a 6-line copy of an older function")
def test_one_maximal_6_line_repeat_prints_one_line_not_one_per_3_line_window(tmp_path, near_duplicates, run_cli):
    older = TOTAL.replace("    return sum_\n", "    sum_ = round(sum_)\n    return sum_\n")
    copy = "\ndef weight(parcels):\n  acc = 0\n  for parcel in parcels:\n    acc += parcel.mass\n  acc = round(acc)\n  return acc\n"
    repo = new_repo(tmp_path / "maximal")
    commit_all(repo, "feat: total", **{"src__calc.py": older})
    added = commit_all(repo, "feat: weight", **{"src__calc.py": older + copy})
    assert run_cli(near_duplicates, [added], cwd=repo) == (0, "src/calc.py:8-13 src/calc.py:1-6\n", "")


@pytest.mark.process("git over a scratch repository whose commit added a copy, in one test file, of a function in another test file")
def test_a_repeat_between_two_test_files_is_never_paired(tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "test-files")
    commit_all(repo, "test: total", **{"tests__test_calc.py": TOTAL})
    added = commit_all(repo, "test: weight", **{
        "tests__test_calc.py": TOTAL + "\nTAX = 2\n", "tests__test_parcels.py": WEIGHT.lstrip()})
    between_tests = run_cli(near_duplicates, [added], cwd=repo)
    assert between_tests == (3, "", "")


@pytest.mark.process("git over a scratch repository whose commit added a line repeating nothing")
def test_no_pair_exits_3_printing_nothing(tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "no-pair")
    commit_all(repo, "feat: total", **{"src__calc.py": TOTAL})
    added = commit_all(repo, "feat: tax", **{"src__calc.py": TOTAL + "\nTAX = 2\n"})
    assert run_cli(near_duplicates, [added], cwd=repo) == (3, "", "")


@pytest.mark.process("git over a scratch repository whose commit added the first 2 lines of a block whose last 3 lines were already there")
def test_a_block_only_partly_added_is_not_a_run_of_added_lines(tmp_path, near_duplicates, run_cli):
    tail = "    for parcel in parcels:\n        acc += parcel.mass\n    return acc\n"
    repo = new_repo(tmp_path / "partly-added")
    commit_all(repo, "feat: total", **{"src__calc.py": TOTAL + "\n" + tail})
    added = commit_all(repo, "feat: weight", **{"src__calc.py": TOTAL + "\ndef weight(parcels):\n    acc = 0\n" + tail})
    assert run_cli(near_duplicates, [added], cwd=repo) == (3, "", "")


@pytest.mark.process("git over a scratch repository whose commit added 5 lines alternating between two statement shapes")
def test_added_lines_overlapping_their_own_shifted_copy_are_not_a_pair(tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "self-overlap")
    commit_all(repo, "feat: seed", **{"src__calc.py": "SEED = 1\n"})
    added = commit_all(repo, "feat: calls", **{"src__calc.py": "SEED = 1\na = f(p)\nb += q\nc = f(r)\nd += s\ne = f(t)\n"})
    overlapping = run_cli(near_duplicates, [added], cwd=repo)
    assert overlapping == (3, "", "")


@pytest.mark.process("git over a scratch repository whose commit added a binary, non-UTF-8 file beside a text file holding a copy of an older function")
def test_5169_an_added_binary_file_is_skipped_and_the_text_files_pair_still_prints(tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "binary")
    commit_all(repo, "feat: total", **{"src__calc.py": TOTAL})
    (repo / "font.woff2").write_bytes(b"wOF2\x00\x01\x00\x00\x00\x00\x00\xf0\x28\x8c\x28")
    added = commit_all(repo, "feat: weight and font", **{"src__calc.py": TOTAL + WEIGHT})
    assert run_cli(near_duplicates, [added], cwd=repo) == (0, "src/calc.py:8-12 src/calc.py:1-5\n", "")


@pytest.mark.process("git over a scratch repository whose commit added a non-UTF-8 file with no NUL byte, which git diffs as text, beside a text file holding a copy of an older function")
def test_5169_an_added_non_utf8_file_git_diffs_as_text_is_skipped_and_the_text_files_pair_still_prints(tmp_path, near_duplicates, run_cli):
    repo = new_repo(tmp_path / "no-nul")
    commit_all(repo, "feat: total", **{"src__calc.py": TOTAL})
    (repo / "font.woff2").write_bytes(b"wOF2\xf0\x28\x8c\x28")
    added = commit_all(repo, "feat: weight and font", **{"src__calc.py": TOTAL + WEIGHT})
    assert run_cli(near_duplicates, [added], cwd=repo) == (0, "src/calc.py:8-12 src/calc.py:1-5\n", "")


def store(head, indent, tail):
    """Three methods of one class, each passing the same opening lines of an argument between <head> and <tail>."""
    methods = "".join(
        f"  async op{i}(id: string) {{\n{head}{indent}TableName: this.tables.leads,\n"
        f"{indent}Key: {{ contactId: id }},\n{indent}UpdateExpression: 'SET f{i} = :v{i}',\n{tail}  }}\n"
        for i in range(3))
    return "export class Store {\n" + methods + "}\n// step\n"


@pytest.mark.process("git over a scratch repository whose later commit re-indented lines that already repeated and changed the lines around them")
def test_6149_a_refactor_that_only_reindents_lines_already_repeated_prints_no_pair(tmp_path, near_duplicates, run_cli):
    old = store("    return held(\n      this.update({\n", "        ", "      }),\n    );\n")
    new = store("    return this.conditional({\n", "      ", "    });\n")
    repo = new_repo(tmp_path / "reindented")
    commit_all(repo, "feat: store", **{"store.ts": old.removesuffix("// step\n")})
    step = commit_all(repo, "feat: step", **{"store.ts": old})
    commit_all(repo, "refactor: Extract Function conditional", **{"store.ts": new})
    assert run_cli(near_duplicates, [step], cwd=repo) == (3, "", "")


@pytest.mark.process("git over a scratch repository whose later commit re-indented lines that already repeated and added a copy of an older function")
def test_6149_a_copy_added_beside_reindented_repeats_is_the_only_pair_printed(tmp_path, near_duplicates, run_cli):
    older = ("function total(items: Item[]) {\n  let sum = 0;\n  for (const item of items) sum += item.price;\n"
             "  return sum;\n}\n")
    copy = ("    function weight(parcels: Parcel[]) {\n      let acc = 0;\n"
            "      for (const parcel of parcels) acc += parcel.mass;\n      return acc;\n    }\n")
    old = older + store("    return held(\n      this.update({\n", "        ", "      }),\n    );\n")
    new = older + store("    return this.conditional({\n", "      ", "    });\n") + copy
    repo = new_repo(tmp_path / "reindented-and-copied")
    commit_all(repo, "feat: store", **{"store.ts": old.removesuffix("// step\n")})
    step = commit_all(repo, "feat: step", **{"store.ts": old})
    commit_all(repo, "refactor: Extract Function conditional", **{"store.ts": new})
    assert run_cli(near_duplicates, [step], cwd=repo) == (0, "store.ts:30-33 store.ts:1-4\n", "")


@pytest.mark.process("git over a scratch repository whose commit replaced api.ts with a flat list of six spreads of different builders")
def test_6267_a_flat_list_of_calls_differing_only_in_their_names_prints_no_pair_and_exits_3(
        tmp_path, near_duplicates, run_cli):
    builders = ("session", "lead", "report", "people", "admin", "conversation")
    spreads = "".join(f"    ...{name}Api(call),\n" for name in builders)
    repo = new_repo(tmp_path / "flat-list")
    commit_all(repo, "feat: api", **{"api.ts": "export const api = {}\n"})
    added = commit_all(repo, "refactor: split createApi", **{
        "api.ts": "export function createApi(call) {\n  return {\n" + spreads + "  }\n}\n"})
    assert run_cli(near_duplicates, [added], cwd=repo) == (3, "", "")


@pytest.mark.process("git over a scratch repository whose commit added a renamed copy of an older block of three differing statements")
def test_6267_a_renamed_copy_of_three_differing_statements_still_prints_the_pair_added_block_first(
        tmp_path, near_duplicates, run_cli):
    older = "total = sum(prices)\nlabel = money.format(total, 2)\nsend(inbox, subject=label)\n"
    copy = "mass = add(weights)\ntext = kilos.render(mass, 2)\nship(depot, note=text)\n"
    repo = new_repo(tmp_path / "three-statements")
    commit_all(repo, "feat: total", **{"src__calc.py": older})
    added = commit_all(repo, "feat: weight", **{"src__calc.py": older + "\nCARRIER = 'post'\n" + copy})
    assert run_cli(near_duplicates, [added], cwd=repo) == (0, "src/calc.py:6-8 src/calc.py:1-3\n", "")
