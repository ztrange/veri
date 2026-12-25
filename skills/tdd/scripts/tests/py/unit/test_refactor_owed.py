"""In-process cases for veri/refactor_owed.py, the module refactor-owed.sh is a shim over."""
import importlib
import io
import sys

import pytest

USAGE = (
    "refactor-owed: usage: refactor-owed.sh append <file> '<STEP>' [<bounds>] < leaf-report.txt\n"
    "                      refactor-owed.sh applied <file> '<transform>' <sha> '<subject>'\n"
    "                      refactor-owed.sh not-done <file> '<candidate>' <reason>\n"
    "                      refactor-owed.sh taken <file> '<candidate>'\n"
    "                      refactor-owed.sh clear <file> <reason>\n"
    "                      refactor-owed.sh render <file>\n"
    "                      refactor-owed.sh list <file>\n"
    "                      refactor-owed.sh step '<candidate>'\n"
)


@pytest.fixture
def refactor_owed():
    return importlib.import_module("veri.refactor_owed")


def test_main_refuses_a_missing_argument_or_unknown_verb_with_the_usage_text_and_answers_within_0_to_3(
        monkeypatch, capsys, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))

    for argv in ([], ["list"], ["", "f"], ["list", ""], ["bogus", "f"]):
        code = refactor_owed.main(argv)
        captured = capsys.readouterr()
        assert (argv, code, captured.out, captured.err) == (argv, 2, "", USAGE)
        assert (argv, sorted(p.name for p in tmp_path.iterdir())) == (argv, [])

    empty = tmp_path / "empty.md"
    empty.write_text("")
    for argv in (["list", str(tmp_path / "absent.md")], ["render", str(empty)]):
        code = refactor_owed.main(argv)
        captured = capsys.readouterr()
        assert (argv, code, captured.out) == (argv, 3, "")

    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | x\n"))
    code = refactor_owed.main(["append", str(owed), "S"])
    assert code == 0


def test_append_writes_a_test_only_line_under_the_step_as_test_only_candidate_answers_and_no_other_class_as_test_only(
        monkeypatch, tmp_path, refactor_owed):
    step = "append records a test-only candidate as test_only_candidate answers it"
    for line, transform in (
            ("CANDIDATES: test-only | fold the two fixtures into one", "fold the two fixtures into one"),
            ("CANDIDATES: structural | extract the parser", None),
            ("CANDIDATES: cosmetic | rename x to count", None),
            ("CANDIDATES: none", None)):
        owed = tmp_path / "owed.md"
        if owed.exists():
            owed.unlink()
        monkeypatch.setattr(sys, "stdin", io.StringIO(line + "\n"))
        code = refactor_owed.main(["append", str(owed), step])
        text = owed.read_text() if owed.exists() else ""
        assert (line, code) == (line, 0)
        if transform is None:
            assert (line, [owed_line for owed_line in text.splitlines() if owed_line.startswith("- test-only | ")]) == (line, [])
            if not line.startswith("CANDIDATES: structural"):
                assert (line, owed.exists()) == (line, False)
        else:
            assert (line, text) == (line, f"### {step}\n- test-only | {transform}\n")


def test_append_counts_only_an_unindented_candidate_line_and_records_its_transform_after_the_bar_and_its_blanks(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES:structural|a\n"
              "  CANDIDATES: structural | b\n"
              "CANDIDATES:   structural   |   e  \n"
              "CANDIDATES: structural | f | g\n"
              "CANDIDATES: structural |\n"
              "CANDIDATES: structural | h\r\n"
              "CANDIDATES: cosmetic | rename k\n"
              "junk line\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    code = refactor_owed.main(["append", str(owed), "S"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- a\n- e  \n- f | g\n- h\r\n")

    miscased = tmp_path / "miscased.md"
    capsys.readouterr()
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | a\nCANDIDATES: Structural | c\n"))
    code = refactor_owed.main(["append", str(miscased), "S"])
    assert (code, capsys.readouterr().err, miscased.exists()) == (
        2, "refactor-owed.sh: unknown candidate class 'Structural': CANDIDATES: Structural | c\n", False)


def test_append_writes_structural_before_test_only_and_appends_a_block_only_when_a_line_is_owed(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_bytes(b"prior\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: test-only | t1\n"
                                                  "CANDIDATES: structural | s1\n"
                                                  "CANDIDATES: test-only | t2\n"
                                                  "CANDIDATES: structural | s2"))
    code = refactor_owed.main(["append", str(owed), "", "src/a.sh", "tests/x"])
    assert (code, owed.read_bytes()) == (
        0, b"prior\n### \n- s1\n- s2\n- test-only | t1\n- test-only | t2\n")

    absent = tmp_path / "absent.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: cosmetic | rename k\njunk line\n"))
    code = refactor_owed.main(["append", str(absent), "S"])
    assert (code, absent.exists()) == (0, False)

    before = owed.read_bytes()
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: cosmetic | rename k\njunk line\n"))
    code = refactor_owed.main(["append", str(owed), "S"])
    assert (code, owed.read_bytes()) == (0, before)


def test_append_with_no_step_argument_writes_the_block_under_an_empty_step_heading(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | x\n"))
    code = refactor_owed.main(["append", str(owed)])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### \n- x\n")


def test_append_reading_the_real_stdin_as_bytes_keeps_a_crlf_lines_carriage_return_in_the_transform(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"CANDIDATES: structural | h\r\n")))
    code = refactor_owed.main(["append", str(owed), "S"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- h\r\n")


def test_append_writes_a_structural_transform_holding_non_utf8_bytes_to_the_owed_file_verbatim(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"CANDIDATES: structural | caf\xe9 \xff\xfe\n")))
    code = refactor_owed.main(["append", str(owed), "S"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- caf\xe9 \xff\xfe\n")


def test_append_records_every_structural_transform_test_only_when_every_bound_on_the_first_line_is_a_test_file(
        monkeypatch, tmp_path, refactor_owed):
    for bounds, all_test in (
            ("a/tests/x,", True), ("x.test.sh", True), ("tests/a\nsrc/b", True),
            (",", False), ("tests/x,,tests/y", False), ("contests/x", False), ("src/tests", False),
            ("Tests/x", False), (" tests/x", False), ("a.tested.sh", False), ("pkg/x.test", False)):
        owed = tmp_path / "owed.md"
        if owed.exists():
            owed.unlink()
        monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | s\n"))
        code = refactor_owed.main(["append", str(owed), "S", bounds])
        written = owed.read_bytes() if owed.exists() else b""
        expected = b"### S\n- test-only | s\n" if all_test else b"### S\n- s\n"
        assert (bounds, code, written) == (bounds, 0, expected)


def test_render_prints_the_file_under_refactor_owed_with_test_only_lines_moved_under_a_heading_of_their_own(
        monkeypatch, capsys, tmp_path, refactor_owed):
    heading = "## Refactor owed\n\n"
    test_only = ("\n### Test-only\n\n"
                 "These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, Python test_*.py and *_test.py); the structural pass does not work them.\n\n")
    mixed = tmp_path / "mixed.md"
    mixed.write_text("### S1\n- a\n- test-only | t1\njunk line\n  - test-only | indented\n"
                     "### S2\n- test-only | t2\n")
    structural = tmp_path / "structural.md"
    structural.write_text("### S1\n- a\njunk line\n")
    newline = tmp_path / "newline.md"
    newline.write_text("\n")
    directory = tmp_path / "dd"
    directory.mkdir()
    for path, expected in (
            (mixed, heading + "### S1\n- a\njunk line\n  - test-only | indented\n"
             + test_only + "- t1\n- t2\n"),
            (structural, heading + "### S1\n- a\njunk line\n"),
            (newline, heading + "\n"),
            (directory, heading)):
        code = refactor_owed.main(["render", str(path)])
        captured = capsys.readouterr()
        assert (path.name, code, captured.out) == (path.name, 0, expected)


def test_render_and_list_print_an_owed_file_holding_non_utf8_bytes_verbatim_and_return_0(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_bytes(b"### S\n- caf\xe9 \xff\n- test-only | t\xe9\n")
    for verb, expected in (
            ("render", b"## Refactor owed\n\n### S\n- caf\xe9 \xff\n"
             b"\n### Test-only\n\n"
             b"These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, Python test_*.py and *_test.py); the structural pass does not work them.\n\n"
             b"- t\xe9\n"),
            ("list", b"caf\xe9 \xff\n")):
        stdout = io.TextIOWrapper(io.BytesIO(), write_through=True)
        monkeypatch.setattr(sys, "stdout", stdout)
        code = refactor_owed.main([verb, str(owed)])
        stdout.flush()
        assert (verb, code, stdout.buffer.getvalue()) == (verb, 0, expected)


def test_list_prints_each_structural_transform_once_most_occurrences_first_and_returns_3_when_none_is_left(
        monkeypatch, capsys, tmp_path, refactor_owed):
    mixed = tmp_path / "mixed.md"
    mixed.write_text("-x\n- d\n- a\njunk line\n### S1\n- b\n- a\n- test-only | t\n  - c\n"
                     "- tab\there\n### S2\n- b\n- a\n")
    empty_transforms = tmp_path / "empty-transforms.md"
    empty_transforms.write_text("- \n- \n- z\n")
    empty_last = tmp_path / "empty-last.md"
    empty_last.write_text("- z\n- z\n- \n")
    test_only = tmp_path / "test-only.md"
    test_only.write_text("### S\n- test-only | t1\n- test-only | t2\n")
    only_empty = tmp_path / "only-empty.md"
    only_empty.write_text("### S\n- \n- \n")
    newline = tmp_path / "newline.md"
    newline.write_text("\n")
    directory = tmp_path / "dd"
    directory.mkdir()
    for path, expected in (
            (mixed, (0, "a\nb\nd\ntab\there\n")),
            (empty_transforms, (0, "\nz\n")),
            (empty_last, (0, "z\n")),
            (test_only, (3, "")),
            (only_empty, (3, "")),
            (newline, (3, "")),
            (directory, (3, ""))):
        code = refactor_owed.main(["list", str(path)])
        captured = capsys.readouterr()
        assert (path.name, code, captured.out) == (path.name, *expected)


def test_applied_takes_a_candidate_off_every_step_render_lists_as_owed_and_lists_it_as_applied_naming_the_sha_952(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract venv_path_advice\n### S2\n- extract venv_path_advice\n")
    code = refactor_owed.main(["applied", str(owed), "extract venv_path_advice", "1a9ce1d"])
    capsys.readouterr()
    assert code == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    assert code == 0
    assert [line for line in out.splitlines() if line == "- extract venv_path_advice"] == []
    assert [line for line in out.splitlines() if "extract venv_path_advice" in line and "1a9ce1d" in line] != []


def test_render_still_lists_as_owed_under_its_step_a_candidate_no_applied_call_named_beside_an_applied_one_952(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract venv_path_advice\n- fold the two awk passes into one\n"
                    "### S2\n- extract venv_path_advice\n- name the bounds walk once\n")
    code = refactor_owed.main(["applied", str(owed), "extract venv_path_advice", "1a9ce1d"])
    capsys.readouterr()
    assert code == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    owed_section = out.split("\n### Applied")[0]
    assert (code, owed_section) == (
        0, "## Refactor owed\n\n### S1\n- fold the two awk passes into one\n"
           "### S2\n- name the bounds walk once\n")


def test_main_refuses_an_uppercase_verb_and_returns_1_naming_the_file_when_the_append_write_fails(
        monkeypatch, capsys, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    owed = tmp_path / "owed.md"
    owed.write_text("- a\n")
    code = refactor_owed.main(["LIST", str(owed)])
    captured = capsys.readouterr()
    assert (code, captured.out, captured.err) == (2, "", USAGE)

    directory = tmp_path / "owed-dir"
    directory.mkdir()
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | x\n"))
    code = refactor_owed.main(["append", str(directory), "S"])
    captured = capsys.readouterr()
    assert (code, captured.out) == (1, "")
    assert len(captured.err.splitlines()) == 1
    assert str(directory) in captured.err


def test_main_answers_every_refactor_owed_contract_case_outside_the_floor_as_the_bash_suite_asserts(
        monkeypatch, capsys, tmp_path, refactor_owed):
    fold = "fold verify.sh's two mktemp calls into one helper"
    hoist = "hoist the ledger path into one variable"
    rename = "rename $tmp to $prompt_file, which is what it holds"
    split = "split the verdict parser out of run-leaf.sh"
    fixtures = "fold the three answers_none fixtures into one helper"
    ledger = "rename $owed_file to $ledger in the list cases"
    lib_walk = "merge the full-path check at lib-walk.test.sh:45 into the /lib/<name>.sh loop"
    test_bounds = "skills/tdd/scripts/tests/unit/lib-walk.test.sh,skills/tdd/scripts/tests/py/conftest.py"
    mixed_bounds = "skills/tdd/scripts/refactor-owed.sh,skills/tdd/scripts/tests/refactor-owed.test.sh"
    test_only_heading = ("### Test-only\n\n"
                         "These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, Python test_*.py and *_test.py); the structural pass does not work them.\n\n")

    def run(argv, report=""):
        monkeypatch.setattr(sys, "stdin", io.StringIO(report))
        code = refactor_owed.main(argv)
        return code, capsys.readouterr().out

    def append(owed, step, *lines, bounds=()):
        report = "".join(f"{line}\n" for line in lines)
        return run(["append", str(owed), step, *bounds], report)[0]

    def under_step(text, step, transform):
        lines = text.splitlines()
        heading = lines.index(f"### {step}")
        return f"- {transform}" in lines[heading + 1:]

    owed = tmp_path / "two-appends.md"
    first, second = ("refactor-owed.sh append writes only the structural CANDIDATES lines",
                     "two append calls for different steps keep both steps")
    assert append(owed, first, 'RESULT: applied "x", suite green', "FLAGS: none",
                  f"CANDIDATES: structural | {fold}") == 0
    assert append(owed, second, "CANDIDATES: cosmetic | reflow the header",
                  f"CANDIDATES: structural | {hoist}") == 0
    text = owed.read_text()
    assert all(w in text for w in (first, second, fold, hoist))

    owed = tmp_path / "render.md"
    append(owed, "first step", "FLAGS: none", f"CANDIDATES: structural | {fold}")
    append(owed, "second step", f"CANDIDATES: structural | {hoist}", f"CANDIDATES: structural | {rename}")
    code, out = run(["render", str(owed)])
    assert (code, out.startswith("## Refactor owed\n")) == (0, True)
    assert all((under_step(out, "first step", fold), under_step(out, "second step", hoist),
                under_step(out, "second step", rename)))

    code, out = run(["list", str(owed)])
    assert (code, out) == (0, f"{fold}\n{hoist}\n{rename}\n")
    absent, empty = tmp_path / "absent.md", tmp_path / "empty.md"
    empty.write_text("")
    for path in (absent, empty):
        assert run(["list", str(path)]) == (3, "")

    owed = tmp_path / "order.md"
    append(owed, "first step", f"CANDIDATES: structural | {fold}", f"CANDIDATES: structural | {hoist}")
    append(owed, "second step", f"CANDIDATES: structural | {hoist}", f"CANDIDATES: structural | {rename}")
    append(owed, "third step", f"CANDIDATES: structural | {rename}", f"CANDIDATES: structural | {hoist}",
           f"CANDIDATES: structural | {split}")
    assert run(["list", str(owed)]) == (0, f"{hoist}\n{rename}\n{fold}\n{split}\n")

    owed = tmp_path / "test-only.md"
    step = "refactor-owed.sh append keeps a test-only candidate under its step"
    assert append(owed, step, f"CANDIDATES: test-only | {fixtures}") == 0
    assert under_step(owed.read_text(), step, f"test-only | {fixtures}")
    assert run(["list", str(owed)]) == (3, "")

    alone, both = tmp_path / "alone.md", tmp_path / "both.md"
    append(alone, "first step", f"CANDIDATES: structural | {fold}", f"CANDIDATES: structural | {hoist}")
    append(alone, "second step", f"CANDIDATES: structural | {hoist}")
    append(both, "first step", f"CANDIDATES: test-only | {fixtures}", f"CANDIDATES: structural | {fold}",
           f"CANDIDATES: test-only | {ledger}", f"CANDIDATES: structural | {hoist}")
    append(both, "second step", f"CANDIDATES: test-only | {fixtures}", f"CANDIDATES: structural | {hoist}",
           f"CANDIDATES: test-only | {ledger}")
    alone_listed = run(["list", str(alone)])
    assert run(["list", str(both)]) == alone_listed == (0, f"{hoist}\n{fold}\n")

    owed = tmp_path / "render-test-only.md"
    append(owed, "first step", f"CANDIDATES: structural | {fold}", f"CANDIDATES: test-only | {fixtures}")
    append(owed, "second step", f"CANDIDATES: test-only | {ledger}", f"CANDIDATES: structural | {hoist}")
    code, out = run(["render", str(owed)])
    section = out[out.index("### Test-only"):] if "### Test-only" in out else ""
    assert (code, out.startswith("## Refactor owed\n"), section) == (
        0, True, f"{test_only_heading}- {fixtures}\n- {ledger}\n")
    assert [out.count(t) for t in (fixtures, ledger)] == [1, 1]

    owed = tmp_path / "structural-only.md"
    append(owed, "first step", f"CANDIDATES: structural | {fold}", "CANDIDATES: cosmetic | rename $tmp")
    assert run(["render", str(owed)]) == (0, f"## Refactor owed\n\n### first step\n- {fold}\n")

    owed = tmp_path / "test-bounds.md"
    assert append(owed, "a step that touched only test files", 'RESULT: applied "x"', "FLAGS: none",
                  f"CANDIDATES: structural | {lib_walk}", bounds=(test_bounds,)) == 0
    assert run(["list", str(owed)]) == (3, "")
    code, out = run(["render", str(owed)])
    section = out[out.index("### Test-only"):] if "### Test-only" in out else ""
    assert (code, f"- {lib_walk}" in section, out.count(lib_walk)) == (0, True, 1)

    unbounded, bounded = tmp_path / "unbounded.md", tmp_path / "bounded.md"
    for path, bounds in ((unbounded, ()), (bounded, (mixed_bounds,))):
        append(path, "a first step", "CANDIDATES: structural | name the bounds walk once",
               "CANDIDATES: structural | fold the two awk passes into one", bounds=bounds)
        append(path, "a second step", "CANDIDATES: structural | fold the two awk passes into one",
               bounds=bounds)
    want = (0, "fold the two awk passes into one\nname the bounds walk once\n")
    assert run(["list", str(unbounded)]) == run(["list", str(bounded)]) == want


def test_render_prints_no_heading_for_a_step_whose_only_leftovers_are_test_only_and_lists_them_under_test_only_989(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: test-only | fold helper A\n"))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    section = out[out.index("### Test-only"):] if "### Test-only" in out else ""
    assert (code, [line for line in out.splitlines() if line == "### step one"], section) == (
        0, [], "### Test-only\n\n"
               "These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, Python test_*.py and *_test.py); the structural pass does not work them.\n\n"
               "- fold helper A\n")


def test_render_prints_the_structural_steps_heading_and_bullet_and_not_a_test_only_steps_heading_989(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: test-only | fold helper A\n"))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | real one\n"))
    assert refactor_owed.main(["append", str(owed), "step two", "b.sh"]) == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    assert (code, [line for line in out.splitlines() if line == "### step one"],
            "### step two\n- real one\n" in out) == (0, [], True)


def test_render_prints_no_heading_for_a_step_whose_every_structural_bullet_is_applied_and_lists_them_under_applied_989(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "o2.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | x\n"))
    assert refactor_owed.main(["append", str(owed), "step A", "b.sh"]) == 0
    assert refactor_owed.main(["applied", str(owed), "x", "abc123"]) == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    section = out[out.index("### Applied"):] if "### Applied" in out else ""
    assert (code, [line for line in out.splitlines() if line == "### step A"], section) == (
        0, [], "### Applied\n\n- x — abc123\n")


@pytest.mark.parametrize("reason", ["budget-spent", "no-predicate", "transform-rejected", "uncovered"])
def test_render_lists_a_not_done_candidate_with_its_reason_under_not_done_only_and_list_omits_it_1963(
        capsys, tmp_path, refactor_owed, reason):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    assert refactor_owed.main(["not-done", str(owed), candidate, reason]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    heads = [i for i, line in enumerate(lines) if line == "### Not done"]
    after = lines[heads[0] + 1:] if heads else []
    section = after[:next((i for i, line in enumerate(after) if line.startswith("### ")), len(after))]
    listed = refactor_owed.main(["list", str(owed)])
    assert (code, len(heads), [line for line in section if candidate in line and reason in line],
            sum(candidate in line for line in lines), listed, capsys.readouterr().out) == (
        0, 1, [line for line in section if candidate in line and reason in line], 1, 3, "")
    assert [line for line in section if candidate in line and reason in line]


def test_list_omits_a_candidate_recorded_as_applied_and_still_prints_the_ones_not_applied_1023(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S7\n- extract the shared partial\n- fold the two awk passes into one\n"
                    "### S8\n- extract the shared partial\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), "extract the shared partial", "2130b6c1d"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (
        0, "fold the two awk passes into one\nname the bounds walk once\n")


def test_list_prints_an_unapplied_out_of_scope_candidate_like_a_structural_one_most_occurrences_first_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- fold the two awk passes into one\n- out-of-scope | rename the lib helper\n"
                    "- out-of-scope | drop the dead branch in lib\n- test-only | tidy the fixture\n"
                    "### S2\n- out-of-scope | rename the lib helper\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), "out-of-scope | drop the dead branch in lib", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (
        0, "rename the lib helper\nfold the two awk passes into one\nname the bounds walk once\n")


def test_list_exits_3_printing_nothing_when_every_structural_candidate_is_recorded_as_applied_1023(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S7\n- extract the shared partial\n### S8\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), "extract the shared partial", "2130b6c1d"]) == 0
    assert refactor_owed.main(["applied", str(owed), "name the bounds walk once", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (3, "")


def test_append_records_only_the_other_structural_candidate_for_one_with_only_whitespace_after_the_bar_820(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural |  \t \n"
                                                  "CANDIDATES: structural | extract the parser\n"))
    code = refactor_owed.main(["append", str(owed), "S"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- extract the parser\n")


@pytest.mark.parametrize("cls", ["cosmetic", "test-only", "out-of-scope"])
def test_append_records_only_the_other_structural_candidate_and_nothing_for_an_empty_candidate_of_another_class_1035(
        cls, monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"CANDIDATES: {cls} |\n"
                                                  "CANDIDATES: structural | extract the parser\n"))
    code = refactor_owed.main(["append", str(owed), "S"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- extract the parser\n")


def test_render_prints_one_blank_line_between_refactor_owed_and_the_first_subsection_when_no_step_entry_is_left_1018(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- x\n### S2\n- test-only | t\n")
    assert refactor_owed.main(["applied", str(owed), "x", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    assert (code, out.partition("\nThese change")[0]) == (0, "## Refactor owed\n\n### Test-only\n")


def test_render_prints_nothing_and_returns_0_when_no_step_entry_test_only_or_applied_transform_is_left_1018(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n### S2\n")

    code = refactor_owed.main(["render", str(owed)])
    assert (code, capsys.readouterr().out) == (0, "")


def test_render_prints_the_same_bytes_as_before_1018_for_an_owed_file_with_a_step_entry_left_1018(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- a\n- test-only | t\n- out-of-scope | o\n### S2\n- x\n")
    assert refactor_owed.main(["applied", str(owed), "x", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["render", str(owed)])
    assert (code, capsys.readouterr().out) == (
        0, "## Refactor owed\n\n### S1\n- a\n- o\n"
           "\n### Test-only\n\n"
           "These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, Python test_*.py and *_test.py); the structural pass does not work them.\n\n"
           "- t\n"
           "\n### Applied\n\n- x — abc1234\n")


def test_append_list_and_render_answer_a_structural_and_cosmetic_report_as_before_test_only_existed(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "issue-505-refactor-owed.md"
    for step, report in (
            ("first step",
             'RESULT: applied "split the verdict parser out of run-leaf.sh", suite green\n'
             "FLAGS: none\n"
             "CANDIDATES: structural | fold verify.sh's two mktemp calls into one helper\n"
             "CANDIDATES: cosmetic | reflow the header comment to ninety columns\n"
             "CANDIDATES: structural | hoist the ledger path into one variable\n"),
            ("second step",
             'RESULT: applied "name the ledger path once", suite green\n'
             "FLAGS: none\n"
             "CANDIDATES: cosmetic | rename $tmp to $prompt_file\n"
             "CANDIDATES: structural | hoist the ledger path into one variable\n")):
        monkeypatch.setattr(sys, "stdin", io.StringIO(report))
        assert refactor_owed.main(["append", str(owed), step]) == 0
    want_owed = ("### first step\n"
                 "- fold verify.sh's two mktemp calls into one helper\n"
                 "- hoist the ledger path into one variable\n"
                 "### second step\n"
                 "- hoist the ledger path into one variable\n")
    assert (capsys.readouterr(), owed.read_text()) == (("", ""), want_owed)

    code = refactor_owed.main(["list", str(owed)])
    assert (code, *capsys.readouterr()) == (
        0, "hoist the ledger path into one variable\nfold verify.sh's two mktemp calls into one helper\n", "")

    code = refactor_owed.main(["render", str(owed)])
    assert (code, *capsys.readouterr()) == (0, "## Refactor owed\n\n" + want_owed, "")


def test_list_omits_and_render_shows_once_under_not_done_a_not_done_candidate_that_is_also_a_step_bullet_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    owed.write_text(f"### S1\n- {candidate}\n- name the bounds walk once\n")
    assert refactor_owed.main(["not-done", str(owed), candidate, "budget-spent"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done")
    assert (listed, listing, code, sum(candidate in line for line in lines),
            f"- {candidate} — budget-spent" in lines[head + 1:]) == (
        0, "name the bounds walk once\n", 0, 1, True)


def test_list_omits_and_render_shows_only_under_applied_an_out_of_scope_candidate_recorded_applied_with_the_listed_text_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "rename the lib helper"
    owed.write_text(f"### S1\n- out-of-scope | {candidate}\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), candidate, "abc1234"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Applied")
    assert (listed, listing, code, sum(candidate in line for line in lines),
            f"- {candidate} — abc1234" in lines[head + 1:]) == (
        0, "name the bounds walk once\n", 0, 1, True)


def test_render_emits_no_out_of_scope_heading_and_prints_an_out_of_scope_candidate_exactly_once_1963(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    transform = "extract the shared parser across the other scripts"
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"CANDIDATES: out-of-scope | {transform}\n"))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0

    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    assert (code, [line for line in lines if line.lower().startswith("### out-of-scope")],
            sum(transform in line for line in lines)) == (0, [], 1)


def test_applied_records_the_commit_subject_beside_the_sha_and_render_prints_it_while_a_row_without_one_renders_as_before_and_list_omits_both_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract the parser\n- name the walk once\n- keep me\n")
    subject = "refactor: extract the parser (#12)"
    assert refactor_owed.main(["applied", str(owed), "extract the parser", "abc1234", subject]) == 0
    assert refactor_owed.main(["applied", str(owed), "name the walk once", "def5678"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Applied")
    applied = lines[head + 1:]
    assert (listed, listing, code,
            any("extract the parser" in line and "abc1234" in line and subject in line for line in applied),
            "- name the walk once — def5678" in applied) == (0, "keep me\n", 0, True, True)


def test_list_omits_and_render_shows_once_under_not_done_an_out_of_scope_candidate_recorded_not_done_with_the_listed_text_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "rename the lib helper"
    owed.write_text(f"### S1\n- out-of-scope | {candidate}\n- name the bounds walk once\n")
    assert refactor_owed.main(["not-done", str(owed), candidate, "budget-spent"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done")
    assert (listed, listing, code, sum(candidate in line for line in lines),
            f"- {candidate} — budget-spent" in lines[head + 1:]) == (
        0, "name the bounds walk once\n", 0, 1, True)


def test_append_records_an_out_of_bounds_candidate_under_its_own_class_and_list_does_not_print_it_2305(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: structural | fold the two awk passes into one\n"
              "CANDIDATES: test-only | tidy the fixture\n"
              "CANDIDATES: out-of-scope | rename the lib helper\n"
              "CANDIDATES: out-of-bounds | drop the dead branch in an untouched script\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0

    code = refactor_owed.main(["list", str(owed)])
    assert (owed.read_text().splitlines(), code, capsys.readouterr().out) == (
        ["### step one", "- fold the two awk passes into one", "- test-only | tidy the fixture",
         "- out-of-scope | rename the lib helper",
         "- out-of-bounds | drop the dead branch in an untouched script"],
        0, "fold the two awk passes into one\nrename the lib helper\n")


def test_append_records_an_in_step_candidate_whose_cover_answered_no_and_list_prints_its_transform_2305(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: in-step | lib/a.sh,lib/b.sh | fold the two awk passes into one\n"
              "COVERED: no\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (0, "fold the two awk passes into one\n")


def test_append_records_nothing_for_an_in_step_candidate_whose_cover_answered_yes_2305(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: in-step | a.sh | fold x\n"
              "COVERED: yes\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    assert (refactor_owed.main(["append", str(owed), "step one", "a.sh"]), owed.exists()) == (0, False)


def test_append_exits_2_naming_an_unknown_class_on_stderr_and_records_nothing_2305(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: structural | extract the parser\n"
              "CANDIDATES: in-steps | a.sh | fold x\n"
              "COVERED: no\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    code = refactor_owed.main(["append", str(owed), "step one", "a.sh"])
    captured = capsys.readouterr()
    assert (code, captured.out, "in-steps" in captured.err, owed.exists()) == (2, "", True, False)


def test_append_records_only_the_in_step_candidate_whose_own_cover_answered_no_2349(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: in-step | a.sh | fold the covered pass\n"
              "COVERED: yes\n"
              "CANDIDATES: in-step | b.sh | fold the uncovered pass\n"
              "COVERED: no\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    code = refactor_owed.main(["append", str(owed), "step one", "a.sh,b.sh"])
    assert (code, owed.read_text().splitlines()) == (0, ["### step one", "- fold the uncovered pass"])


def test_append_2893_records_a_structural_transform_test_only_when_the_bounds_are_go_and_js_spec_test_files(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | t\n"))
    code = refactor_owed.main(["append", str(owed), "S", "pkg/x_test.go,src/foo.spec.ts"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- test-only | t\n")


def test_not_done_records_an_out_of_bounds_candidate_and_render_shows_it_under_not_done_with_its_reason_3237(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    code = refactor_owed.main(["not-done", str(owed), candidate, "out-of-bounds"])
    capsys.readouterr()
    rendered = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done") if "### Not done" in lines else len(lines)
    assert (code, rendered, f"- {candidate} — out-of-bounds" in lines[head + 1:]) == (0, 0, True)


def test_not_done_still_exits_2_and_writes_nothing_for_a_reason_outside_the_five_3237(
        tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    code = refactor_owed.main(["not-done", str(owed), "inline the one-use wrapper in lib", "out-of-bound"])
    assert (code, owed.exists()) == (2, False)


def test_not_done_records_a_candidate_with_the_reason_testability_4117(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"

    code = refactor_owed.main(["not-done", str(owed), "zorblat refuses an empty nitz: 4 stubs and setup (a spy)",
                               "testability"])

    assert (code, owed.read_text() if owed.exists() else None) == (
        0, "not-done | testability | zorblat refuses an empty nitz: 4 stubs and setup (a spy)\n")


def test_not_done_records_a_coupling_candidate_that_refactor_candidates_lists_and_list_does_not_print_4124(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    code = refactor_owed.main(["not-done", str(owed), "mutual reference: src/a.py src/b.py", "coupling"])
    listed = refactor_owed.main(["list", str(owed)])
    candidates = importlib.import_module("veri.refactor_candidates")
    assert (code, listed, capsys.readouterr().out, list(candidates.rows(owed.read_text()))) == (
        0, 3, "", ["- coupling | mutual reference: src/a.py src/b.py"])


def test_a_second_coupling_row_replaces_the_first_and_keeps_every_other_row_4124(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### step A\n- inline x\nnot-done | budget-spent | inline x\n")
    codes = [refactor_owed.main(["not-done", str(owed), "mutual reference: a.py b.py", "coupling"]),
             refactor_owed.main(["not-done", str(owed), "mutual reference: c.py d.py", "coupling"])]
    assert (codes, owed.read_text()) == ([0, 0], "### step A\n- inline x\nnot-done | budget-spent | inline x\n"
                                                 "not-done | coupling | mutual reference: c.py d.py\n")


def test_clear_drops_the_coupling_row_keeps_every_other_row_and_refuses_another_reason_4124(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### step A\n- inline x\nnot-done | budget-spent | inline x\n"
                    "not-done | coupling | mutual reference: a.py b.py\n")
    codes = [refactor_owed.main(["clear", str(owed), "coupling"]),
             refactor_owed.main(["clear", str(owed), "budget-spent"]),
             refactor_owed.main(["clear", str(tmp_path / "missing.md"), "coupling"])]
    assert (codes, owed.read_text()) == ([0, 2, 0], "### step A\n- inline x\nnot-done | budget-spent | inline x\n")


def test_render_prints_no_line_for_a_taken_row_and_the_candidate_only_as_its_step_bullet_6009(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract venv_path_advice\ntaken | extract venv_path_advice\n")

    code = refactor_owed.main(["render", str(owed)])

    assert (code, capsys.readouterr().out) == (0, "## Refactor owed\n\n### S1\n- extract venv_path_advice\n")


def test_not_done_records_a_no_progress_candidate_and_render_shows_it_under_not_done_with_its_reason_6009(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    code = refactor_owed.main(["not-done", str(owed), candidate, "no-progress"])
    capsys.readouterr()
    rendered = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done") if "### Not done" in lines else len(lines)
    assert (code, rendered, f"- {candidate} — no-progress" in lines[head + 1:]) == (0, 0, True)


def test_taken_appends_one_taken_row_and_leaves_the_candidate_listed_beside_a_longer_taken_one_6009(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    before = "### S1\n- extract the parser\ntaken | extract the parser into its own module\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), "extract the parser"])
    capsys.readouterr()

    assert (code, owed.read_text()) == (0, before + "taken | extract the parser\n")
    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (0, "extract the parser\n")


def test_taken_exits_1_and_leaves_the_file_unchanged_on_a_candidate_already_taken_6009(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    before = "### S1\n- extract the parser\ntaken | extract the parser\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), "extract the parser"])

    assert (code, owed.read_text()) == (1, before)


def test_taken_exits_2_not_the_already_taken_1_when_the_row_cannot_be_written_6009(tmp_path, refactor_owed):
    unwritable = tmp_path / "owed.md"
    unwritable.mkdir()

    code = refactor_owed.main(["taken", str(unwritable), "extract the parser"])

    assert code == 2


def test_step_with_no_candidate_exits_2_and_names_the_step_verb_on_its_own_line_right_after_list_6159(
        capsys, refactor_owed):
    code = refactor_owed.main(["step"])

    captured = capsys.readouterr()
    lines = [line.strip() for line in captured.err.splitlines()]
    after = lines.index("refactor-owed.sh list <file>") + 1
    assert (code, captured.out, lines[after:after + 1]) == (2, "", ["refactor-owed.sh step '<candidate>'"])


def test_step_prints_the_candidates_head_and_its_backtick_quoted_paths_and_none_of_its_other_prose_6159(
        capsys, refactor_owed):
    text = ("Deep Nesting: Extract Function — the loop in `skills/tdd/scripts/veri/walk.py` repeats what "
            "`skills/tdd/scripts/lib/shim-python.sh` already does, so I would fold them")

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (
        0, "Deep Nesting: Extract Function — in skills/tdd/scripts/veri/walk.py, "
           "skills/tdd/scripts/lib/shim-python.sh\n")


def test_step_prints_the_head_alone_for_a_candidate_with_a_dash_and_no_backtick_quoted_path_6159(
        capsys, refactor_owed):
    text = "Long Method: Extract Function — the launch loop does three things, so I would split it"

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (0, "Long Method: Extract Function\n")


def test_step_prints_a_candidate_with_no_dash_whole_even_when_it_holds_a_backtick_quoted_path_6159(
        capsys, refactor_owed):
    text = "Long Method: Extract Function in `skills/tdd/scripts/veri/walk.py`"

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (0, f"{text}\n")


@pytest.mark.parametrize("prefix", ["out-of-scope | ", "test-only | "])
def test_step_prints_for_a_prefixed_candidate_the_line_it_prints_without_the_prefix_6159(
        capsys, refactor_owed, prefix):
    text = "Long Method: Extract Function — the loop in `skills/tdd/scripts/veri/walk.py` does three things"

    code = refactor_owed.main(["step", prefix + text])

    assert (code, capsys.readouterr().out) == (
        0, "Long Method: Extract Function — in skills/tdd/scripts/veri/walk.py\n")


def test_step_prints_a_slashless_span_as_a_path_only_when_it_is_the_file_name_of_a_tracked_file_6159(
        capsys, fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "skills/tdd/scripts/veri/run_leaf.py\0", "")})
    text = "Long Method: Extract Function — `run_leaf.main` in `run_leaf.py` repeats `launch_and_relay`"

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (0, "Long Method: Extract Function — in run_leaf.py\n")


def test_step_leaves_out_a_backtick_quoted_span_holding_a_slash_and_whitespace_and_keeps_the_path_6159(
        capsys, refactor_owed):
    text = ("Long Method: Extract Function — I would not `rm a/b because slow` while "
            "`skills/tdd/scripts/veri/walk.py` does three things")

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (
        0, "Long Method: Extract Function — in skills/tdd/scripts/veri/walk.py\n")


SPLIT_A = "Large Module: Extract Class — `src/a.py` is over 400 lines; move `parse` and `read` out"
MOVE_A = "Large Module: Move Function — move `read` and `parse` out of `src/a.py`"
TEST_FILE = "tests/test_a.py"


@pytest.mark.parametrize("earlier, outcome, later", [
    pytest.param(SPLIT_A, "not-done | transform-rejected | ", MOVE_A.replace("Large Module", "Long Function"),
                 id="another smell"),
    pytest.param(SPLIT_A.replace("Large Module: ", ""), "not-done | transform-rejected | ",
                 MOVE_A.replace("Large Module: ", ""), id="no smell"),
    pytest.param(SPLIT_A, "not-done | transform-rejected | ", MOVE_A.replace("`src/a.py`", "`src/a.py` and `src/b.py`"),
                 id="another non-test file"),
    pytest.param(SPLIT_A.replace("src/a.py", TEST_FILE), "not-done | transform-rejected | ",
                 MOVE_A.replace("src/a.py", TEST_FILE), id="no non-test file"),
    pytest.param(f"{SPLIT_A} of `a.py`", "not-done | transform-rejected | ",
                 "Large Module: Move Function — move `write` and `dump` out of `a.py`, that is `src/a.py`",
                 id="only the file's name shared"),
    pytest.param(SPLIT_A, "applied | 1a2b3c4 | ", MOVE_A, id="applied"),
    pytest.param(SPLIT_A, "not-done | budget-spent | ", MOVE_A, id="budget-spent"),
    pytest.param(SPLIT_A, None, MOVE_A, id="no outcome"),
])
def test_taken_records_a_candidate_whose_earlier_taken_one_is_another_idea_or_not_settled_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, outcome, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0src/b.py\0tests/test_a.py\0", "")})
    owed = tmp_path / "owed.md"
    recorded = f"{outcome}{earlier}\n" if outcome else ""
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\n{recorded}"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


def test_taken_records_a_candidate_sharing_only_words_that_name_no_smell_with_a_rejected_one_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    earlier = "Cleanup: Rename — tidy `parse` in `src/a.py`"
    later = "Cleanup: Inline — fold `parse` in `src/a.py`"
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


UNNAMED_A = "Large Module: Extract Class — split the reading half out of `src/a.py`"


@pytest.mark.parametrize("earlier, reason, later", [
    pytest.param(SPLIT_A, "transform-rejected",
                 "Large Module: Extract Class — `parse` and `read` make `src/a.py` too long; give them a module",
                 id="reworded sentence"),
    pytest.param(SPLIT_A, "no-predicate", MOVE_A, id="different technique"),
    pytest.param(SPLIT_A, "uncovered", UNNAMED_A, id="later names no identifier"),
    pytest.param(UNNAMED_A, "transform-rejected", MOVE_A, id="earlier names no identifier"),
    pytest.param(SPLIT_A, "no-predicate", f"{MOVE_A}, updating `tests/test_a.py`", id="also names a test file"),
    pytest.param(SPLIT_A, "transform-rejected", MOVE_A.replace("`read`", "`write`"),
                 id="one identifier shared, each naming another"),
])
def test_taken_exits_1_on_the_same_idea_as_an_earlier_candidate_that_was_not_applied_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, reason, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0tests/test_a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | {reason} | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (1, before)


def test_taken_exits_1_when_only_a_middle_one_of_several_unapplied_candidates_is_the_same_idea_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0src/b.py\0", "")})
    first = SPLIT_A.replace("Large Module", "Long Function")
    last = SPLIT_A.replace("src/a.py", "src/b.py")
    owed = tmp_path / "owed.md"
    before = (f"### S1\n- {first}\n- {SPLIT_A}\n- {last}\n- {MOVE_A}\n"
              f"taken | {first}\nnot-done | transform-rejected | {first}\n"
              f"taken | {SPLIT_A}\nnot-done | no-predicate | {SPLIT_A}\n"
              f"taken | {last}\nnot-done | uncovered | {last}\n")
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), MOVE_A])

    assert (code, owed.read_text()) == (1, before)


def test_applied_on_a_not_done_candidate_drops_its_row_alone_so_it_renders_only_as_applied_6234(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- inline x\n- name the walk once\n"
                    "not-done | transform-rejected | inline x\nnot-done | budget-spent | name the walk once\n")
    code = refactor_owed.main(["applied", str(owed), "inline x", "1a9ce1d"])
    capsys.readouterr()

    rendered = refactor_owed.main(["render", str(owed)])

    candidates = importlib.import_module("veri.refactor_candidates")
    assert (code, rendered, capsys.readouterr().out, list(candidates.rows(owed.read_text()))) == (
        0, 0, "## Refactor owed\n\n### Not done\n\n- name the walk once — budget-spent\n"
              "\n### Applied\n\n- inline x — 1a9ce1d\n",
        ["- budget-spent | name the walk once"])


def test_not_done_step_failed_replaces_the_candidates_earlier_row_and_keeps_every_other_row_6234(
        tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    kept = ("### S1\n- inline x\n- inline x in y\n- name the walk once\n"
            "not-done | transform-rejected | inline x in y\nnot-done | budget-spent | name the walk once\n")
    owed.write_text(kept + "not-done | transform-rejected | inline x\n")

    code = refactor_owed.main(["not-done", str(owed), "inline x", "step-failed"])

    assert (code, owed.read_text()) == (0, kept + "not-done | step-failed | inline x\n")


QUEUE = "Long Parameter List: Introduce Parameter Object — `queue` in `src/a.py` takes too many parameters"
QUEUE_5 = QUEUE.replace("`queue`", "`queue(top, issue, kind, body, taken)`")
QUEUE_6 = QUEUE.replace("`queue`", "`queue(top, issue, kind, body, taken, head)`")


@pytest.mark.parametrize("earlier, later", [
    pytest.param(QUEUE_5, QUEUE, id="only the earlier quotes parameters"),
    pytest.param(QUEUE, QUEUE_5, id="only the later quotes parameters"),
    pytest.param(QUEUE_5, QUEUE_6, id="different parameters"),
])
def test_taken_exits_1_on_a_rejected_candidate_quoting_the_same_function_as_a_call_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (1, before)


def test_taken_records_a_candidate_quoting_another_function_with_the_same_parameters_as_a_rejected_one_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    later = QUEUE_5.replace("`queue(", "`render(")
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {QUEUE_5}\n- {later}\ntaken | {QUEUE_5}\nnot-done | transform-rejected | {QUEUE_5}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


FILELESS = ("Long Parameter List: Introduce Parameter Object — `queue(top, issue, kind, body, taken)` "
            "takes 5 parameters; pass a `Comment`")


@pytest.mark.parametrize("earlier, later", [
    pytest.param(FILELESS, QUEUE, id="the earlier names no file"),
    pytest.param(QUEUE, FILELESS, id="the later names no file"),
    pytest.param(FILELESS, "Long Parameter List: Introduce Parameter Object — `queue` takes too many parameters",
                 id="neither names a file"),
])
def test_taken_exits_1_on_a_fileless_candidate_whose_first_identifier_is_a_rejected_ones_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (1, before)


@pytest.mark.parametrize("earlier, later", [
    pytest.param(FILELESS, "Long Parameter List: Introduce Parameter Object — `render` in `src/a.py` takes "
                 "5 parameters; pass a `Comment`", id="only a later identifier shared"),
    pytest.param("Long Parameter List: Introduce Parameter Object — the writer takes too many parameters",
                 "Long Parameter List: Introduce Parameter Object — the reader takes too many parameters",
                 id="neither backticks any"),
])
def test_taken_records_a_fileless_candidate_whose_first_identifier_is_not_a_rejected_ones_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


TEST_ONLY_QUEUE = QUEUE.replace("src/a.py", TEST_FILE)


@pytest.mark.parametrize("earlier, later", [
    pytest.param(FILELESS, TEST_ONLY_QUEUE, id="the later names only a test file"),
    pytest.param(TEST_ONLY_QUEUE, FILELESS, id="the earlier names only a test file"),
])
def test_taken_records_a_fileless_and_a_test_only_candidate_of_one_smell_and_identifier_as_two_ideas_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0tests/test_a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")
