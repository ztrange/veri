"""In-process cases for veri/legacy_functions.py, the module legacy-functions.sh is a shim over."""
import importlib
import json
import os

import pytest

GOOD = "FUNCTION: src/a.py | frob | legacy\nMUTATION: src/a.py | return 1 | return 2\n"


@pytest.fixture
def legacy_functions():
    return importlib.import_module("veri.legacy_functions")


def with_git(fake_processes, table, status=""):
    """The fake answering `git status` with <status>, any other git call with nothing, the rest from <table>."""
    return fake_processes.answers({"git": (0, "", ""), "git status": (0, status, ""), **table})


@pytest.mark.parametrize("report", [
    None,
    "I looked at the plan.\n",
    GOOD + "FUNCTION: src/a.py | nitz\n",
    "FUNCTION: src/a.py | nitz | legacy\n" + GOOD,
    GOOD + "FUNCTION: src/a.py | nitz | legacy\nMUTATION: src/a.py | return 3\n",
], ids=["no-file", "no-function-line", "two-fields",
        "first-without-mutation", "two-field-mutation"])
def test_a_report_that_cannot_be_read_exits_2_with_one_stderr_line_probing_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions, request, report):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    if report is not None:
        (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    probeable = {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": (1, "", "")}
    probed = request.node.callspec.id in ("first-without-mutation", "two-field-mutation")
    fake = fake_processes.answers(probeable if probed else {}, default=(0, "", ""))

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False), report


def test_an_unreadable_mutation_line_beside_a_readable_one_exits_2_probing_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + "MUTATION: src/a.py | return 1\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": (1, "", "")})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False)


def test_a_legacy_function_with_no_mutation_line_exits_2_though_every_break_could_be_probed(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + "FUNCTION: src/a.py | nitz | legacy\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": (1, "", "")})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False)


@pytest.mark.parametrize("line", [
    "FUNCTION: src/a.py | nitz | watched | extra\n",
    "MUTATION: src/a.py | return 1 | return None | extra\n",
], ids=["function", "mutation"])
def test_a_report_line_with_more_than_three_fields_exits_2_probing_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions, line):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": GOOD + line}) + "\n")
    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": (1, "", "")})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False)


@pytest.mark.parametrize("report", [
    "FUNCTION: none\n",
    "FUNCTION: src/a.py | frob | watched\nFUNCTION: src/a.py | nitz | watched\n",
], ids=["none", "all-watched"])
def test_a_report_naming_no_legacy_function_exits_3_and_leaves_an_empty_record(
        tmp_path, run_cli, fake_processes, legacy_functions, report):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    with_git(fake_processes, {})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (3, "")


def test_legacy_functions_whose_breaks_all_stay_unnoticed_are_recorded_and_a_watched_one_is_not(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text(
        "def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n\n\ndef quux():\n    return 5\n")
    (tmp_path / ".tdd").mkdir()
    report = (GOOD + "MUTATION: src/a.py | return 1 | return None\n"
              "FUNCTION: src/a.py | nitz | watched\n"
              "FUNCTION: src/a.py | quux | legacy\nMUTATION: src/a.py | return 5 | return 6\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": (1, "", "")})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (0, "src/a.py | frob\nsrc/a.py | quux\n")


def test_a_break_only_the_all_tier_command_notices_keeps_its_function_out_of_the_record(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = ("FUNCTION: src/a.py | frob | legacy\n"
              "MUTATION: src/a.py | return 1 | return 2\n"
              "MUTATION: src/a.py | return 1 | return None\n"
              "FUNCTION: src/a.py | nitz | legacy\n"
              "MUTATION: src/a.py | return 3 | return 4\n"
              "MUTATION: src/a.py | return 3 | return None\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    probed = []

    def detected(line, **_):
        return 0, "make unit\n" if "fast" in line.split() else "make test\n", ""

    def only_the_all_tier_notices(line, **_):
        words = fake.argvs[-1]
        end = words.index("--")
        broken = tuple(words[end - 3:end])
        probed.append(broken)
        killed = broken[1:] == ("return 1", "return None") and "make test" in " ".join(words[end + 1:])
        return 0 if killed else 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": detected, "mutation-probe.sh": only_the_all_tier_notices})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None, sorted(probed)) == (0, "src/a.py | nitz\n", [
        ("src/a.py", "return 1", "return 2"),
        ("src/a.py", "return 1", "return None"),
        ("src/a.py", "return 3", "return 4"),
        ("src/a.py", "return 3", "return None"),
    ])


def test_legacy_functions_that_each_have_a_break_killed_exit_3_and_leave_an_empty_record(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = (GOOD + "MUTATION: src/a.py | return 1 | return None\n"
              "FUNCTION: src/a.py | nitz | legacy\nMUTATION: src/a.py | return 3 | return 4\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def one_break_of_each_is_killed(line, **_):
        words = fake.argvs[-1]
        new = words[words.index("--") - 1]
        return 0 if new in ("return None", "return 4") else 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": one_break_of_each_is_killed})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (3, "")


def test_a_function_whose_first_break_is_killed_is_watched_though_its_later_break_survives(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + "MUTATION: src/a.py | return 1 | return None\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def only_the_first_is_killed(line, **_):
        words = fake.argvs[-1]
        return 0 if words[words.index("--") - 1] == "return 2" else 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": only_the_first_is_killed})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (3, "")


@pytest.mark.parametrize("old", ["return 3"], ids=["probe-answers-2"])
def test_a_break_that_gets_no_answer_exits_2_and_writes_no_record(
        tmp_path, run_cli, fake_processes, legacy_functions, old):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + f"FUNCTION: src/a.py | nitz | legacy\nMUTATION: src/a.py | {old} | return 4\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def no_answer_for_nitz(line, **_):
        words = fake.argvs[-1]
        broken = words[words.index("--") - 2]
        return 1 if broken == "return 1" else 2, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": no_answer_for_nitz})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, False)


def test_a_later_break_of_a_function_that_gets_no_answer_exits_2_and_writes_no_record(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + "MUTATION: src/a.py | return 1 | return None\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def no_answer_for_the_second(line, **_):
        words = fake.argvs[-1]
        return 2 if words[words.index("--") - 1] == "return None" else 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": no_answer_for_the_second})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, False)


@pytest.mark.parametrize("status, path", [
    (" M src/other.py\n", "src/other.py"),
    ("?? src/a.py.orig\n", "src/a.py.orig"),
], ids=["modified-tracked", "untracked-orig"])
def test_a_working_tree_the_leaf_left_changed_exits_2_naming_the_path_probing_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions, status, path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": GOOD}) + "\n")
    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": (1, "", "")}, status)

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, [path in line for line in err.splitlines()],
            [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, [True], [], False)


def test_more_than_one_argument_exits_2_with_the_usage_line(tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(
        json.dumps({"type": "result", "result": "FUNCTION: none\n"}) + "\n")
    with_git(fake_processes, {})

    code, _, err = run_cli(legacy_functions, ["7", "8"], cwd=tmp_path)

    assert (code, err) == (2, "usage: legacy-functions.sh <n>\n")


def test_a_compound_all_tier_command_is_handed_to_each_break_as_one_shell_command_line(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": GOOD}) + "\n")
    probed = []

    def unnoticed(line, **_):
        words = fake.argvs[-1]
        command = words[words.index("--") + 1:]
        probed.append([*command[:-1], command[-1].rstrip("\n")])
        return 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make lint && make test\n", ""),
                                     "mutation-probe.sh": unnoticed})

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert probed == [["sh", "-c", "make lint && make test"]]


def test_no_all_tier_command_exits_2_with_one_stderr_line_probing_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": GOOD}) + "\n")
    fake = with_git(fake_processes, {"detect-test-command.sh": (3, "", ""), "mutation-probe.sh": (1, "", "")})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False)


def test_a_function_or_mutation_mention_inside_a_prose_line_is_not_parsed(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = ("Below is one FUNCTION: line per function.\n"
              "FUNCTION: src/a.py | frob | legacy\n"
              "The break tried is on the MUTATION: line.\n"
              "MUTATION: src/a.py | return 1 | return 2\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": (1, "", "")})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (0, "src/a.py | frob\n")


def test_trailing_spaces_tabs_and_a_carriage_return_on_a_report_line_are_ignored(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = ("FUNCTION: src/a.py | frob | legacy  \t\r\n"
              "MUTATION: src/a.py | return 1 | return 2 \t\r\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    probed = []

    def unnoticed(line, **_):
        words = fake.argvs[-1]
        end = words.index("--")
        probed.append(tuple(words[end - 3:end]))
        return 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": unnoticed})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None, probed) == (
        0, "src/a.py | frob\n", [("src/a.py", "return 1", "return 2")])


def test_a_mutation_line_before_the_first_function_line_is_ignored(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = "MUTATION: src/a.py | return 1 | return None\n" + GOOD
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    probed = []

    def unnoticed(line, **_):
        words = fake.argvs[-1]
        end = words.index("--")
        probed.append(tuple(words[end - 3:end]))
        return 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": unnoticed})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None, probed) == (
        0, "src/a.py | frob\n", [("src/a.py", "return 1", "return 2")])


def test_an_unknown_status_followed_by_readable_mutation_lines_exits_2_probing_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + "FUNCTION: src/a.py | nitz | untested\nMUTATION: src/a.py | return 3 | return 4\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": (1, "", "")})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False)


def test_the_record_is_named_after_the_issue_number_given_and_no_other_record_is_written(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": GOOD}) + "\n")
    with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": (1, "", "")})

    code, _, _ = run_cli(legacy_functions, ["41"], cwd=tmp_path)

    records = {record.name: record.read_text() for record in (tmp_path / ".tdd").glob("issue-*-legacy")}
    assert (code, records) == (0, {"issue-41-legacy": "src/a.py | frob\n"})


def test_tabs_or_several_spaces_after_the_colon_of_a_report_line_read_as_one_space(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = ("FUNCTION: \t  src/a.py | frob | legacy\n"
              "MUTATION:   \tsrc/a.py | return 1 | return 2\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    probed = []

    def unnoticed(line, **_):
        words = fake.argvs[-1]
        end = words.index("--")
        probed.append(tuple(words[end - 3:end]))
        return 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": unnoticed})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None, probed) == (
        0, "src/a.py | frob\n", [("src/a.py", "return 1", "return 2")])


def test_an_unreadable_function_line_before_a_good_one_exits_2_probing_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = "FUNCTION: src/a.py | nitz\n" + GOOD
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": (1, "", "")})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in fake.calls if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False)


def test_an_earlier_functions_unanswered_break_exits_2_and_writes_no_record_though_a_later_one_is_answered(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + "FUNCTION: src/a.py | nitz | legacy\nMUTATION: src/a.py | return 3 | return 4\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def no_answer_for_frob(line, **_):
        words = fake.argvs[-1]
        return 2 if words[words.index("--") - 2] == "return 1" else 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""),
                                     "mutation-probe.sh": no_answer_for_frob})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, False)


def test_each_break_runs_the_command_of_the_all_tier_and_of_no_other_tier(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": GOOD}) + "\n")
    probed = []

    def detected(line, **_):
        words = fake.argvs[-1]
        tier = words[words.index("--tier") + 1] if "--tier" in words else "all"
        return 0, "make test\n" if tier == "all" else f"make another-tier # {tier}\n", ""

    def unnoticed(line, **_):
        probed.append(fake.argvs[-1][-1].rstrip("\n"))
        return 1, "", ""

    fake = with_git(fake_processes, {"detect-test-command.sh": detected, "mutation-probe.sh": unnoticed})

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert probed == ["make test"]


def test_the_one_stderr_line_on_a_report_that_cannot_be_read_names_the_report_file(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(
        json.dumps({"type": "result", "result": "I looked at the plan.\n"}) + "\n")
    with_git(fake_processes, {})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, [".tdd/develop-legacy.out" in line for line in err.splitlines()]) == (2, [True])


def test_6535_a_report_whose_only_function_is_uncalled_with_a_proof_line_exits_3_and_leaves_an_empty_record(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / ".tdd").mkdir()
    report = ("FUNCTION: src/a.py | unused | uncalled\n"
              "PROOF: git grep -n unused prints its definition only\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    with_git(fake_processes, {})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (3, "")


def test_6535_an_uncalled_function_beside_an_unnoticed_legacy_one_leaves_the_legacy_one_alone_in_the_record(
        tmp_path, run_cli, fake_processes, legacy_functions):
    (tmp_path / ".tdd").mkdir()
    report = ("FUNCTION: src/a.py | unused | uncalled\n"
              "PROOF: git grep -n unused prints its definition only\n" + GOOD)
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": (1, "", "")})

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (0, "src/a.py | frob\n")


@pytest.mark.parametrize("after", [
    "",
    "FUNCTION: src/a.py | frob | watched\nPROOF: git grep -n unused prints its definition only\n",
    "PROOF:\n",
], ids=["no-proof", "proof-after-next-function", "empty-proof"])
def test_6535_an_uncalled_line_without_its_proof_exits_2_naming_the_report_and_recording_nothing(
        tmp_path, run_cli, fake_processes, legacy_functions, after):
    (tmp_path / ".tdd").mkdir()
    report = "FUNCTION: src/a.py | unused | uncalled\n" + after
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    with_git(fake_processes, {})

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, [".tdd/develop-legacy.out" in line for line in err.splitlines()],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, [True], False)


def watch_probe_limits(tmp_path, fake_processes):
    """A two-break report whose breaks go unnoticed; the list filled with the probe limit each one is run with."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + "MUTATION: src/a.py | return 1 | return None\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    reached = []

    def unnoticed(line, env=None, **_):
        reached.append((os.environ if env is None else env).get("VERI_MUTATION_PROBE_TIMEOUT"))
        return 1, "", ""

    with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": unnoticed})
    return reached


@pytest.mark.parametrize("limit", ["100", ""], ids=["number", "set-but-empty"])
def test_a_set_probe_timeout_reaches_every_probe_unchanged_whatever_all_tier_time_is_recorded_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, limit):
    reached = watch_probe_limits(tmp_path, fake_processes)
    (tmp_path / ".tdd" / "issue-7-preflight").write_text("full=1200\n")

    run_cli(legacy_functions, ["7"], env={"VERI_MUTATION_PROBE_TIMEOUT": limit}, cwd=tmp_path)

    assert reached == [limit, limit]


def test_an_unset_probe_timeout_and_no_recorded_all_tier_time_give_every_probe_1800_seconds_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, monkeypatch):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    reached = watch_probe_limits(tmp_path, fake_processes)

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert reached == ["1800", "1800"]


def test_an_unset_probe_timeout_gives_every_probe_twice_the_baselines_all_tier_seconds_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, monkeypatch):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    reached = watch_probe_limits(tmp_path, fake_processes)
    (tmp_path / ".tdd" / "issue-7-preflight").write_text("full=1200\n")

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert reached == ["2400", "2400"]


def test_the_baselines_all_tier_seconds_are_read_from_one_line_among_the_preflight_files_others_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, monkeypatch):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    reached = watch_probe_limits(tmp_path, fake_processes)
    (tmp_path / ".tdd" / "issue-7-preflight").write_text(
        "full_cmd=make test\nbaseline=92\nfull=1200\nfull_tier_mode=run\n")

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert reached == ["2400", "2400"]


def test_a_baseline_whose_double_is_below_the_default_leaves_every_probe_1800_seconds_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, monkeypatch):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    reached = watch_probe_limits(tmp_path, fake_processes)
    (tmp_path / ".tdd" / "issue-7-preflight").write_text("full=60\n")

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert reached == ["1800", "1800"]


def test_an_unset_probe_timeout_gives_every_probe_twice_the_latest_green_all_tier_runs_seconds_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, monkeypatch):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    reached = watch_probe_limits(tmp_path, fake_processes)
    (tmp_path / ".tdd" / "issue-7-preflight").write_text("full=1200\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event":"test-run","tier":"all","suites":"","seconds":2000,"status":0}\n'
        '{"event":"test-run","tier":"all","suites":"","seconds":1500,"status":0}\n'
        '{"event":"test-run","tier":"all","suites":"","seconds":5000,"status":1}\n'
        '{"event":"test-run","tier":"all","suites":"","seconds":0,"status":0,"reused":1}\n'
        '{"event":"test-run","tier":"changed","suites":"a","seconds":4000,"status":0}\n'
    )

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert reached == ["3000", "3000"]


def test_a_baseline_longer_than_the_latest_green_all_tier_run_sets_every_probes_limit_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, monkeypatch):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    reached = watch_probe_limits(tmp_path, fake_processes)
    (tmp_path / ".tdd" / "issue-7-preflight").write_text("full=2000\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event":"test-run","tier":"all","suites":"","seconds":1000,"status":0}\n'
    )

    run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert reached == ["4000", "4000"]


def test_an_unset_probe_timeout_leaves_another_environment_variable_reaching_every_probe_unchanged_6598(
        tmp_path, run_cli, fake_processes, legacy_functions, monkeypatch):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    watch_probe_limits(tmp_path, fake_processes)
    reached = []

    def unnoticed(line, env=None, **_):
        reached.append((os.environ if env is None else env).get("VERI_6598_BYSTANDER"))
        return 1, "", ""

    with_git(fake_processes, {"detect-test-command.sh": (0, "make test\n", ""), "mutation-probe.sh": unnoticed})

    run_cli(legacy_functions, ["7"], env={"VERI_6598_BYSTANDER": "kept as it was"}, cwd=tmp_path)

    assert reached == ["kept as it was", "kept as it was"]
