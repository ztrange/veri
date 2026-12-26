"""In-process cases for veri/surround_mutants.py, the module surround-mutants.sh is a shim over."""
import importlib

import pytest


@pytest.fixture
def surround_mutants():
    return importlib.import_module("veri.surround_mutants")


DEVELOPER = ("narration\nTEST_PATH: tests/test_parse_cli.py\n"
             "MUTANT: src/parse.py | return tree | return None\n"
             "MUTANT: src/parse.py | if strict: | if not strict:\n"
             "SUITE: GREEN — 4 passed\n")
VERIFIER = "MUTANT: src/parse.py | depth + 1 | depth\nVERDICT: PASS\nREASON: black-box\n"
COMMAND = ["make", "test", "TESTS=tests/test_parse_cli.py"]


def probe(*fields):
    return " ".join(("mutation-probe.sh",) + fields + ("--",) + tuple(COMMAND))


def reports(tmp_path, developer=DEVELOPER, verifier=VERIFIER):
    paths = []
    for name, text in (("develop-surround.out", developer), ("verify-surround.reason", verifier)):
        path = tmp_path / name
        path.write_text(text)
        paths.append(str(path))
    return paths


def test_main_runs_every_mutant_row_of_both_reports_through_mutation_probe_and_prints_one_line_per_row_ending_its_result_4108(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers({
        probe("src/parse.py", "return tree", "return None"): (0, "", ""),
        probe("src/parse.py", "if strict:", "if not strict:"): (1, "", "suite stayed green under the mutation\n"),
        probe("src/parse.py", "depth + 1", "depth"): (2, "", "file not mutated\n"),
    }, exact=True)

    code, out, _ = run_cli(surround_mutants, [*reports(tmp_path), "--", *COMMAND],
                           env={"VERI_SURROUND_MUTANTS": "1"})

    assert code == 2
    assert [line.rsplit(" ", 1)[1] for line in out.splitlines()] == ["red", "survived", "no-answer"]
    assert [argv[1:4] for argv in probes.argvs] == [
        ["src/parse.py", "return tree", "return None"], ["src/parse.py", "if strict:", "if not strict:"],
        ["src/parse.py", "depth + 1", "depth"]]
    assert all(argv[4:] == ["--", *COMMAND] for argv in probes.argvs)
    assert out.splitlines()[0].startswith("src/parse.py | return tree | return None")


ALL_RED = {probe("src/parse.py", "return tree", "return None"): (0, "", ""),
           probe("src/parse.py", "if strict:", "if not strict:"): (0, "", ""),
           probe("src/parse.py", "depth + 1", "depth"): (0, "", "")}


def test_main_exits_0_when_every_row_is_red_and_the_table_holds_at_least_veri_surround_mutants_rows_and_1_on_a_survivor_4108(
        tmp_path, run_cli, fake_processes, surround_mutants):
    fake_processes.answers(ALL_RED, exact=True)
    enough = run_cli(surround_mutants, [*reports(tmp_path), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "3"})
    fake_processes.answers({**ALL_RED, probe("src/parse.py", "if strict:", "if not strict:"): (1, "", "")}, exact=True)
    survivor = run_cli(surround_mutants, [*reports(tmp_path), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "3"})

    assert (enough[0], enough[1].splitlines()[-1].endswith(" red")) == (0, True)
    assert (survivor[0], survivor[1].splitlines()[-1].endswith(" red"),
            "src/parse.py | if strict: | if not strict: survived" in survivor[1].splitlines()) == (1, True, True)


def test_main_exits_1_with_its_last_line_short_k_of_n_when_every_row_is_red_but_too_few_counting_a_repeated_row_once_4108(
        tmp_path, run_cli, fake_processes, surround_mutants, monkeypatch):
    monkeypatch.delenv("VERI_SURROUND_MUTANTS", raising=False)
    fake_processes.answers(ALL_RED, exact=True)
    repeated = VERIFIER + "MUTANT: src/parse.py | return tree | return None\n"

    code, out, err = run_cli(surround_mutants, [*reports(tmp_path, verifier=repeated), "--", *COMMAND])

    assert (code, out.splitlines()[-1], len(out.splitlines()), err) == (1, "short 3 of 5", 4, "")


def test_main_exits_2_for_no_command_an_unreadable_report_a_malformed_mutant_line_or_a_row_the_probe_could_not_answer_4108(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers(ALL_RED, exact=True)
    developer, verifier = reports(tmp_path)
    malformed = tmp_path / "malformed.out"
    malformed.write_text("MUTANT: src/parse.py | return tree\n")
    blank = tmp_path / "blank.out"
    blank.write_text("MUTANT: src/parse.py |  | return None\n")

    def answer(argv, env=None):
        return run_cli(surround_mutants, argv, env={"VERI_SURROUND_MUTANTS": "1", **(env or {})})

    refusals = {
        "no --": answer([developer, verifier]),
        "nothing after --": answer([developer, verifier, "--"]),
        "no report": answer(["--", *COMMAND]),
        "unreadable report": answer([developer, str(tmp_path / "absent.out"), "--", *COMMAND]),
    }
    unapplied = {
        "two fields": answer([str(malformed), "--", *COMMAND]),
        "an empty field": answer([str(blank), "--", *COMMAND]),
    }
    started = len(probes.calls)
    fake_processes.answers({**ALL_RED, probe("src/parse.py", "depth + 1", "depth"): (2, "", "file not mutated\n")},
                           exact=True)
    no_answer = answer([developer, verifier, "--", *COMMAND])

    assert {name: (code, out, bool(err)) for name, (code, out, err) in refusals.items()} == {
        name: (2, "", True) for name in refusals}
    assert {name: code for name, (code, _, _) in unapplied.items()} == {name: 2 for name in unapplied}
    assert started == 0
    assert (no_answer[0], no_answer[1].splitlines()[-1], "file not mutated" in no_answer[2]) == (
        2, "src/parse.py | depth + 1 | depth no-answer", True)


@pytest.mark.parametrize("value", ["0", "abc", "1.5", "-3", ""])
def test_main_refuses_a_veri_surround_mutants_that_is_not_a_whole_number_of_at_least_1_with_exit_2_and_one_line_naming_it_4108(
        tmp_path, run_cli, fake_processes, surround_mutants, value):
    probes = fake_processes.answers(ALL_RED, exact=True)
    tunables = importlib.import_module("veri.tunables")

    code, out, err = run_cli(surround_mutants, [*reports(tmp_path), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": value})

    assert tunables.default("VERI_SURROUND_MUTANTS") == "5"
    assert (code, out, len(err.splitlines()), "VERI_SURROUND_MUTANTS" in err, probes.calls) == (
        (1, "src/parse.py | return tree | return None red\nsrc/parse.py | if strict: | if not strict: red\n"
            "src/parse.py | depth + 1 | depth red\nshort 3 of 5\n", 0, False, probes.calls)
        if value == "" else (2, "", 1, True, []))


def test_rows_reads_a_mutant_row_continuing_onto_following_lines_as_one_row_with_old_and_new_joined_by_newlines_5929(
        surround_mutants):
    text = ("MUTANT: src/a.py | x = 1\ny = 2 | x = 2\ny = 3\n\n"
            "MUTANT: src/b.py | z | w\nSUITE: GREEN — 1 passed\n")

    assert surround_mutants.rows(text) == [("src/a.py", "x = 1\ny = 2", "x = 2\ny = 3"), ("src/b.py", "z", "w")]


def test_main_probes_a_mutant_row_spanning_several_lines_with_its_joined_old_and_new_and_answers_by_the_probe_5929(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers({
        probe("src/a.py", "x = 1\ny = 2", "x = 2\ny = 3"): (0, "", ""),
    }, exact=True)
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: src/a.py | x = 1\ny = 2 | x = 2\ny = 3\nSUITE: GREEN — 1 passed\n")

    code, out, err = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"})

    assert (code, [argv[1:4] for argv in probes.argvs]) == (0, [["src/a.py", "x = 1\ny = 2", "x = 2\ny = 3"]])
    assert out == "src/a.py | x = 1\ny = 2 | x = 2\ny = 3 red\n"


def test_main_refuses_a_mutant_row_still_lacking_three_non_empty_fields_after_its_continuation_lines_are_joined_5929(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers(ALL_RED, exact=True)
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: src/a.py | x = 1\ny = 2\n")

    code, out, err = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"})

    assert (code, out, probes.calls) == (2, "src/a.py | x = 1\ny = 2 unapplied\n", [])
    assert "a MUTANT: line needs three non-empty fields" in err
    assert "MUTANT: src/a.py | x = 1\ny = 2" in err


def test_main_runs_a_row_whose_old_holds_a_backslash_pipe_that_is_in_the_file_as_written_6148(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers({probe("f.txt", r"a \| b", r"a \| c"): (0, "", "")}, exact=True)
    (tmp_path / "f.txt").write_text("a \\| b\na | b\n")
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: f.txt | a \\| b | a \\| c\n")

    code, out, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"},
                           cwd=str(tmp_path))

    assert (code, out, [argv[1:4] for argv in probes.argvs]) == (
        0, "f.txt | a \\| b | a \\| c red\n", [["f.txt", r"a \| b", r"a \| c"]])


def test_main_hands_a_row_holding_backslash_pipes_whose_file_does_not_exist_to_the_probe_as_written_6148(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers({probe("absent.txt", r"a \| b", r"a \| c"): (2, "", "file not mutated\n")},
                                    exact=True)
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: absent.txt | a \\| b | a \\| c\n")

    code, out, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"},
                           cwd=str(tmp_path))

    assert (code, out, [argv[1:4] for argv in probes.argvs]) == (
        2, "absent.txt | a \\| b | a \\| c no-answer\n", [["absent.txt", r"a \| b", r"a \| c"]])


def test_main_runs_a_row_writing_a_file_s_pipes_as_backslash_pipes_with_plain_pipes_and_answers_by_the_probe_6148(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers({probe("f.txt", "a || b", "b || a"): (0, "", ""),
                                     probe("f.txt", "a || b", "a"): (1, "", "")},
                                    default=(2, "", "file not mutated\n"), exact=True)
    (tmp_path / "f.txt").write_text("if a || b; then echo yes; fi\n")
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: f.txt | a \\|\\| b | b \\|\\| a\nMUTANT: f.txt | a \\|\\| b | a\n")

    code, out, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"},
                           cwd=str(tmp_path))

    assert ([argv[1:4] for argv in probes.argvs], [line.rsplit(" ", 1)[1] for line in out.splitlines()], code) == (
        [["f.txt", "a || b", "b || a"], ["f.txt", "a || b", "a"]], ["red", "survived"], 1)


def test_main_keeps_a_new_holding_a_backslash_pipe_when_old_without_one_is_in_a_file_holding_one_elsewhere_6148(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers({probe("f.txt", "x = 1", r"x = a\|b"): (0, "", "")},
                                    default=(2, "", "file not mutated\n"), exact=True)
    (tmp_path / "f.txt").write_text("x = 1\ngrep 'c\\|d' log\n")
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: f.txt | x = 1 | x = a\\|b\n")

    code, out, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"},
                           cwd=str(tmp_path))

    assert ([argv[1:4] for argv in probes.argvs], out, code) == (
        [["f.txt", "x = 1", r"x = a\|b"]], "f.txt | x = 1 | x = a\\|b red\n", 0)


def test_main_runs_a_new_holding_backslash_pipes_as_plain_pipes_when_old_is_in_a_file_holding_no_backslash_pipe_6148(
        tmp_path, run_cli, fake_processes, surround_mutants):
    probes = fake_processes.answers({probe("f.txt", "a && b", "a || b"): (0, "", "")},
                                    default=(2, "", "unexpected row\n"), exact=True)
    (tmp_path / "f.txt").write_text("if a && b; then echo yes; fi\n")
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: f.txt | a && b | a \\|\\| b\n")

    code, _, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"},
                         cwd=str(tmp_path))

    assert ([argv[1:4] for argv in probes.argvs], code) == ([["f.txt", "a && b", "a || b"]], 0)


def test_main_prints_unapplied_for_a_row_whose_old_is_not_in_its_file_and_decides_the_exit_by_the_other_rows_6332(
        tmp_path, run_cli, fake_processes, surround_mutants):
    fake_processes.answers({probe("f.txt", "x = 1", "x = 2"): (0, "", "")},
                           default=(2, "", "mutation-probe.sh: file not mutated\n"), exact=True)
    (tmp_path / "f.txt").write_text("x = 1\n")
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: f.txt | y = 1 | y = 2\nMUTANT: f.txt | x = 1 | x = 2\n")

    code, out, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "2"},
                           cwd=str(tmp_path))

    assert (out.splitlines(), code) == (
        ["f.txt | y = 1 | y = 2 unapplied", "f.txt | x = 1 | x = 2 red", "short 1 of 2"], 1)


def test_main_prints_unapplied_for_a_row_whose_old_is_in_its_file_more_than_once_and_decides_the_exit_by_the_other_rows_6332(
        tmp_path, run_cli, fake_processes, surround_mutants):
    fake_processes.answers({probe("f.txt", "b = 1", "b = 3"): (0, "", "")},
                           default=(2, "", "mutation-probe.sh: = 1 has 2 occurrences, not one\n"), exact=True)
    (tmp_path / "f.txt").write_text("a = 1\nb = 1\n")
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: f.txt | = 1 | = 2\nMUTANT: f.txt | b = 1 | b = 3\n")

    code, out, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"},
                           cwd=str(tmp_path))

    assert (out.splitlines(), code) == (["f.txt | = 1 | = 2 unapplied", "f.txt | b = 1 | b = 3 red"], 0)


def test_main_prints_a_malformed_row_as_read_with_unapplied_and_decides_the_exit_by_the_other_rows_6332(
        tmp_path, run_cli, fake_processes, surround_mutants):
    fake_processes.answers({probe("f.txt", "b = 1", "b = 3"): (0, "", "")},
                           default=(2, "", "unexpected row\n"), exact=True)
    (tmp_path / "f.txt").write_text("a = 1\nb = 1\n\nif a or b:\n")
    report = tmp_path / "develop-surround.out"
    report.write_text("MUTANT: f.txt | b = 1\n\nif a | b = 2\n\nif a\nMUTANT: f.txt | b = 1 | b = 3\n")

    code, out, _ = run_cli(surround_mutants, [str(report), "--", *COMMAND], env={"VERI_SURROUND_MUTANTS": "1"},
                           cwd=str(tmp_path))

    assert (out.splitlines(), code) == (["f.txt | b = 1 unapplied", "f.txt | b = 1 | b = 3 red"], 0)
