"""tick-ledger.sh --already-holds: a step whose behaviour already holds is retired without a mutation claim."""
import importlib
import json

import pytest


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


def test_main_already_holds_retires_the_step_with_an_already_holds_step_event_and_no_mutation_claim_3100(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text("# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds; rerouted to pin step 4\n")

    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (0, "", 0), raising=False)

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    events_file = ledger.parent / "events.jsonl"
    events = [json.loads(line) for line in events_file.read_text().splitlines()] if events_file.exists() else []
    assert (code, ledger.read_text()) == (
        0, "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧ ⟂ retired already holds\n- [ ] b two ⟦criterion 2⟧\n"), err
    names = [event.get("event") for event in events]
    assert names.count("already-holds-step") == 1
    assert "-".join(["unpinnable", "step"]) not in names and "revise" not in names
    event = events[names.index("already-holds-step")]
    dumped = json.dumps(event, ensure_ascii=False)
    assert "a one" in dumped and "already holds; rerouted to pin step 4" in dumped
    assert "stays green" not in dumped and "mutation" not in dumped


def test_main_already_holds_refuses_a_reason_file_with_no_reason_text_and_leaves_ledger_and_events_untouched_3116(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    original = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(original)
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON:   \n\n")

    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (0, "", 0), raising=False)

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (1, original, False), err


def test_main_already_holds_refuses_an_empty_reason_file_and_leaves_ledger_and_events_untouched_3116(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    original = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(original)
    reason = tmp_path / "reason.txt"
    reason.write_text("")

    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (0, "", 0), raising=False)

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (1, original, False), err


def test_main_already_holds_event_records_the_first_reason_line_with_text_when_the_first_is_blank_3116(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text("# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON:   \nREASON: already holds; rerouted to pin step 4\n")

    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (0, "", 0), raising=False)

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    events = [json.loads(line) for line in (ledger.parent / "events.jsonl").read_text().splitlines()]
    event = next(e for e in events if e.get("event") == "already-holds-step")
    assert code == 0, err
    assert "- [x] a one" in ledger.read_text()
    assert event["reason"] == "already holds; rerouted to pin step 4", event


def test_main_already_holds_with_a_failing_case_exits_1_leaves_ledger_and_events_and_names_step_and_case_3305(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(before)
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds; rerouted to pin step 4\n")
    ran = []
    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (ran.append(case) or 1, "", 1), raising=False)

    code, out, err = run_cli(tick_ledger,
                             ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_gone",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (1, before, False), err
    assert "a one" in err and "tests/py/test_x.py::test_gone" in err
    assert ran == ["tests/py/test_x.py::test_gone"]


def test_main_already_holds_with_a_passing_case_retires_the_step_with_one_already_holds_step_event_3305(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text("# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds; rerouted to pin step 4\n")
    ran = []
    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (ran.append(case) or 0, "", 0), raising=False)

    code, out, err = run_cli(tick_ledger,
                             ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    events = [json.loads(line) for line in (ledger.parent / "events.jsonl").read_text().splitlines()]
    assert (code, ledger.read_text()) == (
        0, "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧ ⟂ retired already holds\n- [ ] b two ⟦criterion 2⟧\n"), err
    assert [e.get("event") for e in events].count("already-holds-step") == 1
    assert ran == ["tests/py/test_x.py::test_holds"]


def test_main_already_holds_with_no_case_exits_1_leaves_ledger_and_events_and_says_no_case_is_named_3305(
        tmp_path, run_cli, tick_ledger):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(before)
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds; rerouted to pin step 4\n")

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (1, before, False), err
    assert "a one" in err and "no case" in err


def test_run_case_in_a_repo_declaring_no_one_test_file_command_runs_make_test_tests_case_3425(
    tick_ledger, monkeypatch, tmp_path, fake_processes
):
    (tmp_path / "CLAUDE.md").write_text("veri: all tests: make test\n")
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({"": (0, b"", b"")})

    assert tick_ledger.run_case("TestIssue99CheckExitsZero") == (0, "make test TESTS=TestIssue99CheckExitsZero", 0)
    assert ["make", "test", "TESTS=TestIssue99CheckExitsZero"] in fake.argvs


def test_run_case_in_a_repo_declaring_a_one_test_file_command_runs_it_with_the_case_file_as_dollar_1_3425(
    tick_ledger, monkeypatch, tmp_path, fake_processes
):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./run-one "$1"\n')
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({"detect-test-command.sh": (0, './run-one "$1"\n', ""), "": (0, b"", b"")})

    assert tick_ledger.run_case("pkg/check_test.go::TestIssue99CheckExitsZero") == (0, './run-one "$1" pkg/check_test.go', 0)
    launched = fake.argvs
    case_runs = [argv for argv in launched if not str(argv[0]).endswith("detect-test-command.sh")]
    assert len(case_runs) == 1
    assert "./run-one" in " ".join(case_runs[0]) and case_runs[0][-1] == "pkg/check_test.go"
    assert not any("TESTS=" in arg for argv in case_runs for arg in argv)


def test_main_already_holds_exits_2_naming_the_case_never_run_when_its_file_path_does_not_exist_3425(
    tmp_path, run_cli, tick_ledger, fake_processes
):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    original = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(original)
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds\n")
    fake_processes.answers({"detect-test-command.sh": (0, './run-one "$1"\n', ""), "": (1, b"", b"")})

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "TestIssue99CheckExitsZero",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (2, original, False), err
    assert "TestIssue99CheckExitsZero" in err and "fails" not in err


def test_main_already_holds_exits_2_naming_the_case_never_run_when_the_command_reports_no_tests_ran_3425(
    tmp_path, run_cli, tick_ledger, fake_processes
):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    original = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(original)
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_holds():\n    pass\n")
    report = "collected 0 items\n\nno tests ran in 0.01s\n"
    fake_processes.answers({"detect-test-command.sh": (0, './run-one "$1"\n', ""), "": (5, report, "")})

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (2, original, False), err
    assert "tests/test_x.py::test_holds" in err and "never run" in err and "fails" not in err


def test_main_already_holds_exits_2_for_each_no_tests_ran_phrasing_on_its_own_3425(
    tmp_path, run_cli, tick_ledger, fake_processes
):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    original = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_holds():\n    pass\n")
    report = {}
    fake_processes.answers({"detect-test-command.sh": (0, './run-one "$1"\n', ""),
                            "": lambda line, **kwargs: (5, report["text"], "")})

    seen = {}
    for phrasing in ("no tests were collected", "no tests ran", "collected 0 items"):
        ledger.write_text(original)
        report["text"] = f"=== {phrasing} ===\n"
        code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/test_x.py::test_holds",
                                  str(ledger), "a one"],
                                 env={"VERI_ISSUE": "42"}, cwd=tmp_path)
        seen[phrasing] = (code, ledger.read_text(), "never run" in err and "fails" not in err)

    assert seen == {p: (2, original, True) for p in seen}


def test_main_already_holds_exits_1_naming_the_case_fails_when_the_command_ran_it_and_it_failed_3425(
    tmp_path, run_cli, tick_ledger, fake_processes
):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    original = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(original)
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: already holds\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_holds():\n    assert False\n")
    failed = "collected 1 item\n\ntests/test_x.py F\n\n1 failed in 0.01s\n"
    passed = "collected 1 item\n\ntests/test_x.py .\n\n1 passed in 0.01s\n"

    def run_case(line, **kwargs):
        argv = fake.argvs[-1]
        ran_one_file = './run-one "$1"' in argv and "tests/test_x.py" in argv
        return (1, failed, "") if ran_one_file else (0, passed, "")

    fake = fake_processes.answers({"detect-test-command.sh": (0, './run-one "$1"\n', ""), "": run_case})

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (1, original, False), err
    assert "case tests/test_x.py::test_holds fails" in err and "never run" not in err


def test_main_already_holds_with_two_passing_cases_runs_both_and_retires_the_step_with_one_already_holds_step_event(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text("# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: covered by both cases\n")
    ran = []
    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (ran.append(case) or 0, "", 0))

    code, out, err = run_cli(tick_ledger,
                             ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_a",
                              "--case", "tests/py/test_y.py::test_b", str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    events = [json.loads(line) for line in (ledger.parent / "events.jsonl").read_text().splitlines()]
    assert (code, ledger.read_text()) == (
        0, "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧ ⟂ retired already holds\n- [ ] b two ⟦criterion 2⟧\n"), err
    assert sorted(ran) == ["tests/py/test_x.py::test_a", "tests/py/test_y.py::test_b"]
    assert [e.get("event") for e in events].count("already-holds-step") == 1


def test_main_already_holds_with_a_passing_and_a_failing_case_exits_1_leaving_ledger_and_events_untouched(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(before)
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: covered by both cases\n")
    ran = []
    results = {"tests/py/test_x.py::test_a": 0, "tests/py/test_y.py::test_b": 1}
    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (ran.append(case) or results[case], "", results[case]))

    code, out, err = run_cli(tick_ledger,
                             ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_a",
                              "--case", "tests/py/test_y.py::test_b", str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (1, before, False), err
    assert "tests/py/test_y.py::test_b" in err
    assert ran == ["tests/py/test_x.py::test_a", "tests/py/test_y.py::test_b"]


def test_main_already_holds_accepts_an_unlabelled_reason_file_and_records_its_first_line_as_the_reason_4908(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text("# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("the existing case already covers it\n")

    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (0, "", 0), raising=False)

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    events_file = ledger.parent / "events.jsonl"
    events = [json.loads(line) for line in events_file.read_text().splitlines()] if events_file.exists() else []
    held = [e for e in events if e.get("event") == "already-holds-step"]
    assert (code, ledger.read_text()) == (
        0, "# Plan for #42\n\n- [x] a one ⟦criterion 1⟧ ⟂ retired already holds\n- [ ] b two ⟦criterion 2⟧\n"), err
    assert [e["reason"] for e in held] == ["the existing case already covers it"]


def test_main_already_holds_refuses_a_blank_reason_file_naming_the_file_and_that_it_holds_no_non_empty_line_4908(
        tmp_path, run_cli, tick_ledger, monkeypatch):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    original = "# Plan for #42\n\n- [ ] a one ⟦criterion 1⟧\n- [ ] b two ⟦criterion 2⟧\n"
    ledger.write_text(original)
    reason = tmp_path / "reason.txt"
    reason.write_text("  \n\n\t\n")

    monkeypatch.setattr(tick_ledger, "run_case", lambda case, *rest, **kw: (0, "", 0), raising=False)

    code, out, err = run_cli(tick_ledger, ["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds",
                              str(ledger), "a one"],
                             env={"VERI_ISSUE": "42"}, cwd=tmp_path)

    assert (code, ledger.read_text(), (ledger.parent / "events.jsonl").exists()) == (1, original, False), err
    assert str(reason) in err and "non-empty line" in err, err
