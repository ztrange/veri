"""In-process cases for veri/tick_ledger.py, the module tick-ledger.sh is a shim over."""
import importlib
import os

import pytest

KEPT_FLAGS = ("--refactor-pending", "--phase <phase>", "--phase-owed <phase>", "--surround-short",
              "--already-holds <reason-file>", "--case <id>", "<ledger-file> <matcher>")


def is_usage(err):
    """True when <err> is the one usage line of tick-ledger.sh, naming each kept flag."""
    text = err.decode() if isinstance(err, bytes) else err
    lines = text.splitlines()
    return (len(lines) == 1 and text.endswith("\n") and lines[0].startswith("usage: tick-ledger.sh ")
            and all(flag in lines[0] for flag in KEPT_FLAGS))


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


def test_main_refuses_a_missing_or_empty_ledger_file_with_the_usage_line_and_exits_3_leaving_an_unmatched_ledger_untouched(
        tmp_path, capsysbinary, tick_ledger):
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(b"- [ ] alpha\n")
    results = {}
    for argv in ([], [""], ["--refactor-pending"], ["--refactor-pending", ""], [str(ledger), "zeta"]):
        code = tick_ledger.main(argv)
        out, err = capsysbinary.readouterr()
        results[tuple(argv)] = (code, out, "usage" if is_usage(err) else err)

    assert results == {
        (): (2, b"", "usage"),
        ("",): (2, b"", "usage"),
        ("--refactor-pending",): (2, b"", "usage"),
        ("--refactor-pending", ""): (2, b"", "usage"),
        (str(ledger), "zeta"): (3, b"", b""),
    }
    assert ledger.read_bytes() == b"- [ ] alpha\n"


def test_main_ticks_the_matching_step_in_place_marking_it_refactor_pending_only_with_the_flag(
        tmp_path, capsysbinary, tick_ledger):
    seed = (b"# Plan for #42\n\n- [ ] add lowercasing\n- [ ] collapse to single hyphen\n"
            b"- [ ] strip edge hyphens\n")
    results = {}
    for flag in (["--refactor-pending"], []):
        ledger = tmp_path / f"ledger{len(flag)}.md"
        ledger.write_bytes(seed)
        code = tick_ledger.main([*flag, str(ledger), "collapse to single hyphen"])
        out, _ = capsysbinary.readouterr()
        results[tuple(flag)] = (code, out, ledger.read_bytes())

    assert results == {
        ("--refactor-pending",): (0, b"", "# Plan for #42\n\n- [ ] add lowercasing\n"
                                  "- [x] collapse to single hyphen ⟂ refactor pending\n"
                                  "- [ ] strip edge hyphens\n".encode()),
        (): (0, b"", b"# Plan for #42\n\n- [ ] add lowercasing\n- [x] collapse to single hyphen\n"
                     b"- [ ] strip edge hyphens\n"),
    }


def test_main_returns_0_for_a_tick_3_for_an_unmatched_matcher_and_2_for_no_argument_every_exit_inside_0_to_3(
        tmp_path, capsysbinary, tick_ledger):
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(b"- [ ] alpha\n- [ ] beta\n")
    codes = [tick_ledger.main(argv) for argv in ([str(ledger), "alpha"], [str(ledger), "zeta"], [])]
    capsysbinary.readouterr()

    assert codes == [0, 3, 2]
    assert all(0 <= code <= 3 for code in codes)


def test_main_rewrites_the_ledger_as_printf_over_a_command_substitution_collapsing_trailing_newlines_adding_a_final_one_and_dropping_nul(
        tmp_path, capsysbinary, tick_ledger):
    results = {}
    for seed in (b"- [ ] a\n\n\n", b"- [ ] a", b"- [ ] a\0z"):
        ledger = tmp_path / f"ledger{len(results)}.md"
        ledger.write_bytes(seed)
        code = tick_ledger.main([str(ledger), "a"])
        capsysbinary.readouterr()
        results[seed] = (code, ledger.read_bytes())

    assert results == {
        b"- [ ] a\n\n\n": (0, b"- [x] a\n"),
        b"- [ ] a": (0, b"- [x] a\n"),
        b"- [ ] a\0z": (0, b"- [x] az\n"),
    }


def test_main_ticks_the_first_open_step_for_an_omitted_or_empty_matcher_ignores_arguments_after_the_second_and_reads_the_flag_only_first(
        tmp_path, capsysbinary, tick_ledger):
    results = {}
    for argv in ([], [""], ["--refactor-pending"]):
        ledger = tmp_path / f"ledger{len(results)}.md"
        ledger.write_bytes(b"- [ ] a\n- [ ] b\n")
        code = tick_ledger.main([str(ledger), *argv])
        results[tuple(argv)] = (code, *capsysbinary.readouterr(), ledger.read_bytes())

    assert results == {
        (): (0, b"", b"", b"- [x] a\n- [ ] b\n"),
        ("",): (0, b"", b"", b"- [x] a\n- [ ] b\n"),
        ("--refactor-pending",): (3, b"", b"", b"- [ ] a\n- [ ] b\n"),
    }


def test_main_leaves_an_empty_ledger_unwritten_with_exit_3_marks_a_crlf_step_after_its_cr_and_skips_a_lower_and_upper_x_step(
        tmp_path, capsysbinary, tick_ledger):
    results = {}
    for flag, seed, matcher in (
            ([], b"", "a"),
            (["--refactor-pending"], b"- [ ] a\r\n", "a"),
            ([], b"- [x] a\n- [X] a\n- [ ] a\n", "a")):
        ledger = tmp_path / f"ledger{len(results)}.md"
        ledger.write_bytes(seed)
        os.utime(ledger, ns=(0, 0))
        code = tick_ledger.main([*flag, str(ledger), matcher])
        results[seed] = (code, *capsysbinary.readouterr(), ledger.read_bytes(), ledger.stat().st_mtime_ns == 0)

    assert results == {
        b"": (3, b"", b"", b"", True),
        b"- [ ] a\r\n": (0, b"", b"", "- [x] a\r ⟂ refactor pending\n".encode(), False),
        b"- [x] a\n- [X] a\n- [ ] a\n": (0, b"", b"", b"- [x] a\n- [X] a\n- [x] a\n", False),
    }


def test_main_returns_2_on_a_missing_ledger_with_one_stderr_line_naming_it(
        tmp_path, capsysbinary, tick_ledger):
    code = tick_ledger.main([str(tmp_path / "missing.md"), "a"])
    out, err = capsysbinary.readouterr()
    assert (code, out) == (2, b"")
    assert err.decode() == f"tick-ledger.sh: {tmp_path / 'missing.md'}: No such file or directory\n"


def test_main_returns_2_on_a_directory_as_the_ledger_with_one_stderr_line_naming_it(
        tmp_path, capsysbinary, tick_ledger):
    code = tick_ledger.main([str(tmp_path), "a"])
    out, err = capsysbinary.readouterr()
    assert (code, out) == (2, b"")
    assert err.decode() == f"tick-ledger.sh: {tmp_path}: Is a directory\n"


def test_main_ticks_a_criterion_notation_step_by_a_matcher_carrying_its_criterion_marker_and_marks_it_refactor_pending(
        tmp_path, capsysbinary, tick_ledger):
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes("- [x] add lowercasing ⟦criterion 1⟧\n- [ ] collapse to single hyphen ⟦criterion 1⟧\n"
                       "- [ ] strip edge hyphens\n".encode())
    code = tick_ledger.main(["--refactor-pending", str(ledger), "collapse to single hyphen ⟦criterion 1⟧"])
    out, _ = capsysbinary.readouterr()

    assert (code, out, ledger.read_bytes().decode().split("\n")[1]) == (
        0, b"", "- [x] collapse to single hyphen ⟦criterion 1⟧ ⟂ refactor pending")


def test_main_ticks_a_step_whose_prose_quotes_a_phases_marker_with_a_plain_tick_and_no_phase_refusal_1450(
        tmp_path, capsysbinary, tick_ledger):
    quoting = "- [ ] tick-ledger.sh refuses a step carrying ⟦phases: expand⟧ a plain tick ⟦criterion 2⟧"
    seed = ("# Plan for #42\n\n- [x] add lowercasing\n" + quoting + "\n- [ ] later\n").encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)

    code = tick_ledger.main(["--refactor-pending", str(ledger), "tick-ledger.sh refuses"])

    assert (code, *capsysbinary.readouterr(), ledger.read_bytes()) == (
        0, b"", b"", seed.replace(quoting.encode(), (quoting.replace("[ ]", "[x]") + " ⟂ refactor pending").encode()))


STEPS = "# Plan for #42\n\n- [ ] add lowercasing\n- [ ] collapse to single hyphen\n- [ ] strip edge hyphens\n"


def test_cli_ticks_the_matching_step_in_place_leaving_the_other_steps_open(tmp_path, run_cli, tick_ledger):
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(STEPS)

    code, out, err = run_cli(tick_ledger, [str(ledger), "collapse to single hyphen"])

    assert (code, out, err, ledger.read_text()) == (
        0, "", "", STEPS.replace("- [ ] collapse", "- [x] collapse"))


def test_cli_exits_2_with_one_stderr_line_naming_a_directory_ledger_and_the_reason_without_a_traceback(
        tmp_path, run_cli, tick_ledger):
    ledger = tmp_path / "dir-ledger.md"
    ledger.mkdir()

    code, out, err = run_cli(tick_ledger, [str(ledger), "collapse to single hyphen"])

    assert (code, out, err.count("\n"), str(ledger) in err, "directory" in err.lower(), "Traceback" in err) == (
        2, "", 1, True, True, False)


def test_cli_exits_2_with_one_stderr_line_naming_a_ledger_path_that_does_not_exist_without_a_traceback(
        tmp_path, run_cli, tick_ledger):
    ledger = tmp_path / "absent-ledger.md"

    code, out, err = run_cli(tick_ledger, [str(ledger), "collapse to single hyphen"])

    assert (code, out, err.count("\n"), str(ledger) in err, "Traceback" in err) == (2, "", 1, True, False)


def test_cli_exits_2_with_one_path_and_reason_stderr_line_for_a_ledger_path_running_through_a_regular_file_writing_nothing(
        tmp_path, run_cli, tick_ledger):
    plain = tmp_path / "plain-file"
    plain.write_text("not a directory\n")
    ledger = plain / "issue-42.md"

    code, out, err = run_cli(tick_ledger, [str(ledger), "collapse to single hyphen"])

    assert (code, out, err.count("\n"), err.startswith(f"tick-ledger.sh: {ledger}: "),
            len(err) > len(f"tick-ledger.sh: {ledger}: ") + 1, "Traceback" in err, plain.read_text()) == (
        2, "", 1, True, True, False, "not a directory\n")


def test_cli_of_tick_ledger_and_clear_refactor_pending_exit_3_on_no_match_and_0_on_a_tick_or_clear(
        tmp_path, run_cli, tick_ledger):
    clear = importlib.import_module("veri.clear_refactor_pending")
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(STEPS)

    tick_miss = run_cli(tick_ledger, [str(ledger), "nonexistent step"])[0]
    tick_hit = run_cli(tick_ledger, ["--refactor-pending", str(ledger), "collapse to single hyphen"])[0]
    clear_miss = run_cli(clear, [str(ledger), "nonexistent step"])[0]
    clear_hit = run_cli(clear, [str(ledger), "collapse to single hyphen"])[0]

    assert (tick_miss, tick_hit, clear_miss, clear_hit) == (3, 0, 3, 0)
    assert ledger.read_text() == STEPS.replace("- [ ] collapse", "- [x] collapse")


def test_cli_without_refactor_pending_ticks_an_unchecked_suite_repair_line_leaving_no_refactor_pending_mark_2099(
        tmp_path, run_cli, tick_ledger):
    ledger = tmp_path / "issue-42.md"
    ledger.write_text("- [x] add lowercasing\n- [ ] fix the full-suite failure: suite_x ⟦suite-repair⟧\n")

    code = run_cli(tick_ledger, [str(ledger), "⟦suite-repair⟧"])[0]

    assert code == 0
    assert ledger.read_text() == "- [x] add lowercasing\n- [x] fix the full-suite failure: suite_x ⟦suite-repair⟧\n"


def test_tick_ticks_through_typed_parameters_exactly_as_main_does_with_the_matching_flags(
        tmp_path, capsysbinary, tick_ledger):
    seed = b"# Plan for #42\n\n- [ ] add lowercasing\n- [ ] collapse to single hyphen\n"
    results = {}
    for kind, call in (
            ("main", lambda ledger: tick_ledger.main(["--refactor-pending", str(ledger), "collapse"])),
            ("tick", lambda ledger: tick_ledger.tick(str(ledger), "collapse", mark=tick_ledger.Mark(pending=True)))):
        ledger = tmp_path / f"{kind}.md"
        ledger.write_bytes(seed)
        code = call(ledger)
        results[kind] = (code, *capsysbinary.readouterr(), ledger.read_bytes())

    assert results["tick"] == results["main"]
    assert results["tick"][0] == 0 and b"refactor pending" in results["tick"][3]


def test_tick_returns_3_for_an_unmatched_step_2_for_a_phase_with_refactor_pending_and_2_for_an_empty_ledger_path(
        tmp_path, capsysbinary, tick_ledger):
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(b"- [ ] alpha\n")

    unmatched = tick_ledger.tick(str(ledger), "zeta")
    out_unmatched = capsysbinary.readouterr()
    both = tick_ledger.tick(str(ledger), "alpha", mark=tick_ledger.Mark(pending=True, phase="contract-a"))
    out_both = capsysbinary.readouterr()
    blank = tick_ledger.tick("", "alpha")
    out_blank = capsysbinary.readouterr()

    assert (unmatched, out_unmatched) == (3, (b"", b""))
    assert (both, out_both) == (2, (b"", b"tick-ledger.sh: --phase and --refactor-pending cannot be combined\n"))
    assert (blank, out_blank[0], is_usage(out_blank[1])) == (2, b"", True)
    assert ledger.read_bytes() == b"- [ ] alpha\n"


def test_tick_retire_already_holds_without_a_case_exits_1_naming_the_matcher_and_with_one_retires_with_its_own_event(
        tmp_path, capsys, monkeypatch, tick_ledger):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text("# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("VERDICT: REJECT\nREASON: the pin already holds\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "42")
    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (0, "", 0), raising=False)

    no_case = tick_ledger.tick(str(ledger), "a one", mark=tick_ledger.Mark(reason_file=str(reason)))
    err = capsys.readouterr().err
    held = tick_ledger.tick(str(ledger), "a one", cases=["tests/py/test_x.py::test_holds"],
                            mark=tick_ledger.Mark(reason_file=str(reason)))

    assert (no_case, err) == (1, "tick-ledger.sh: a one: no case is named\n")
    assert held == 0
    assert "retired already holds" in ledger.read_text()
    assert '"already-holds-step"' in (ledger.parent / "events.jsonl").read_text()


def test_cli_refuses_the_retired_unpinnable_flag_as_an_unknown_argument_with_exit_2_leaving_the_ledger_byte_identical(
        tmp_path, run_cli, tick_ledger):
    retired_flag = "--" + "unpin" + "nable"
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(STEPS)
    reason = tmp_path / "verify-pin.reason"
    reason.write_text("REASON: the case stays green on the before-state\n")

    code, out, err = run_cli(tick_ledger, [retired_flag, str(reason), str(ledger), "collapse to single hyphen"])

    assert (code, out, is_usage(err), retired_flag in err, ledger.read_text()) == (2, "", True, False, STEPS), err


def test_cli_refuses_any_argument_after_the_matcher_with_exit_2_and_the_usage_line_leaving_the_ledger_byte_identical_5187(
        tmp_path, run_cli, tick_ledger):
    ledger = tmp_path / "ledger.md"
    seed = b"- [ ] alpha\n- [ ] beta\n"
    results = {}
    for extra in (["--refactor-pending"], ["word"], [""], ["word", "more"]):
        ledger.write_bytes(seed)
        code, out, err = run_cli(tick_ledger, [str(ledger), "alpha", *extra])
        results[tuple(extra)] = (code, out, "usage" if is_usage(err) else err, ledger.read_bytes())

    assert results == {extra: (2, "", "usage", seed) for extra in results}


def test_5252_after_write_of_an_already_holds_tick_returns_the_exit_code_of_its_event_write_when_it_fails(
        tmp_path, tick_ledger, monkeypatch, fake_processes):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] Pin the thing \u27e6criterion 1\u27e7\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: it already holds\n")
    monkeypatch.setenv("VERI_AWAKE_CLOCK", str(tmp_path / "no-such-clock"))
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"detect-test-command.sh": (0, "stub-case-command\n", ""), "git": (0, "", ""),
                            "no-such-clock": (3, "", ""), "": (0, "1 passed\n", "")})

    code = tick_ledger.main(["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                             str(ledger), "Pin the thing"])

    ticked = "# Plan for #7\n\n- [x] Pin the thing \u27e6criterion 1\u27e7 \u27c2 retired already holds\n"
    assert (code, ledger.read_text()) == (3, ticked)
