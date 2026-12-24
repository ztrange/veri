"""In-process tests_frozen cases on what it reads from git: subprocess is faked through fake_processes, so
case_history's own readers run."""
import importlib

import pytest

case_identity = importlib.import_module("veri.case_identity")
frozen_record = importlib.import_module("veri.frozen_record")


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


GREEN, HEAD = "a" * 40, "b" * 40
STEP = "step A adds the case"
LEDGER = ".tdd/issue-9.md"
CASE_FILE, HELPER_FILE = "pkg/case_test.go", "pkg/helper_test.go"
BODY = "func TestOne(t *testing.T) {\n\tcheck(t, 1)\n}\n"
HELPER = ('func check(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n'
          '\tif x > 1 {\n\t\tt.Fatal("b")\n\t}\n}\n')
DROPPED = HELPER.replace('\t\tt.Fatal("b")\n', "")


def _git(root, commits):
    """A fake git over `commits` ({sha: {path: text}}), answering a commit by its sha or by HEAD."""
    def answer(line, **_):
        args = line.split()[1:]
        if args == ["rev-parse", "--show-toplevel"]:
            return 0, "%s\n" % root, ""
        if args[0] == "rev-parse":
            rev = args[-1].removesuffix("^{commit}")
            return 0, "%s\n" % {"HEAD": HEAD}.get(rev, rev), ""
        if args[0] == "show":
            rev, path = args[-1].split(":", 1)
            return 0, commits[{"HEAD": HEAD}.get(rev, rev)][path], ""
        if args[0] == "ls-tree":
            rev = {"HEAD": HEAD}.get(args[2], args[2])
            return 0, "".join(path + "\n" for path in commits[rev] if path.startswith(args[-1])), ""
        if args[0] == "log":
            return 0, "", ""
        raise AssertionError("unexpected process: %s" % line)
    return answer


def test_rerecord_refactored_skips_a_go_case_whose_sibling_helper_lost_an_assertion_line_since_green_6289(
        tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / CASE_FILE).write_text(BODY)
    (tmp_path / HELPER_FILE).write_text(DROPPED)
    (tmp_path / LEDGER).write_text("- [x] %s\n" % STEP)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    (body,) = case_identity.bodies_of(BODY, "TestOne")
    record = tmp_path / frozen_record.record_path(STEP)
    record.write_text("".join(frozen_record.case_lines(CASE_FILE, "TestOne", body)) + frozen_record.helpers_line(
        CASE_FILE, "TestOne", case_identity.helper_digest(HELPER, body)) + "\n")
    recorded = record.read_bytes()
    fake_processes.answers({"git": _git(tmp_path, {
        GREEN: {CASE_FILE: BODY, HELPER_FILE: HELPER},
        HEAD: {CASE_FILE: BODY, HELPER_FILE: DROPPED}})})

    err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, GREEN], env={"VERI_ISSUE": "9"}, cwd=tmp_path)[2]

    skipped = [line for line in err.splitlines() if line.startswith("skipped: ")]
    reason = "assertion lines of case plus helpers differ from green's"
    assert (skipped, record.read_bytes()) == (["skipped: %s TestOne (%s)" % (CASE_FILE, reason)], recorded), err


def test_rerecord_refactored_given_a_green_sha_naming_no_commit_skips_the_case_and_raises_nothing_6289(
        tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / CASE_FILE).write_text(BODY)
    (tmp_path / LEDGER).write_text("- [x] %s\n" % STEP)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    (body,) = case_identity.bodies_of(BODY, "TestOne")
    record = tmp_path / frozen_record.record_path(STEP)
    record.write_text("".join(frozen_record.case_lines(CASE_FILE, "TestOne", body)))
    recorded = record.read_bytes()
    git = _git(tmp_path, {HEAD: {CASE_FILE: BODY}})
    unknown = "c" * 40

    def refusing(line, **kwargs):
        if unknown in line:
            return 128, "", "fatal: bad object %s\n" % unknown
        return git(line, **kwargs)
    fake_processes.answers({"git": refusing})

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, unknown], env={"VERI_ISSUE": "9"},
                           cwd=tmp_path)

    skipped = [line for line in err.splitlines() if line.startswith("skipped: ")]
    reason = "body digest matches neither green nor HEAD"
    assert (code, skipped, record.read_bytes()) == (
        0, ["skipped: %s TestOne (%s)" % (CASE_FILE, reason)], recorded), err


def test_rerecord_refactored_run_again_judges_green_by_the_text_git_answers_the_second_time_6289(
        tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / CASE_FILE).write_text(BODY)
    (tmp_path / HELPER_FILE).write_text(DROPPED)
    (tmp_path / LEDGER).write_text("- [x] %s\n" % STEP)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    (body,) = case_identity.bodies_of(BODY, "TestOne")
    record = tmp_path / frozen_record.record_path(STEP)
    record.write_text("".join(frozen_record.case_lines(CASE_FILE, "TestOne", body)))
    commits = {GREEN: {CASE_FILE: BODY, HELPER_FILE: HELPER}, HEAD: {CASE_FILE: BODY, HELPER_FILE: DROPPED}}
    fake_processes.answers({"git": _git(tmp_path, commits)})

    def skipped():
        err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, GREEN], env={"VERI_ISSUE": "9"}, cwd=tmp_path)[2]
        return [line for line in err.splitlines() if line.startswith("skipped: ")]

    first = skipped()
    commits[GREEN][HELPER_FILE] = DROPPED
    second = skipped()

    reason = "assertion lines of case plus helpers differ from green's"
    assert (first, second) == (["skipped: %s TestOne (%s)" % (CASE_FILE, reason)], [])


def test_rerecord_refactored_rerecords_two_go_cases_from_a_git_that_shows_each_path_at_a_revision_once_6289(
        tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    cases = ("TestOne", "TestTwo")
    green = "\n".join("func %s(t *testing.T) {\n\tcheck(t, 1)\n}\n" % case for case in cases)
    head = green.replace("\tcheck(t, 1)\n", "\tt.Parallel()\n\tcheck(t, 1)\n")
    (tmp_path / CASE_FILE).write_text(head)
    (tmp_path / HELPER_FILE).write_text(HELPER)
    (tmp_path / LEDGER).write_text("- [x] %s\n" % STEP)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    record = tmp_path / frozen_record.record_path(STEP)
    record.write_text("".join(line for case in cases for line in frozen_record.case_lines(
        CASE_FILE, case, case_identity.bodies_of(green, case)[0])))
    git = _git(tmp_path, {GREEN: {CASE_FILE: green, HELPER_FILE: HELPER},
                          HEAD: {CASE_FILE: head, HELPER_FILE: HELPER}})
    shown = set()

    def once(line, **kwargs):
        if line.startswith("git show "):
            spec = line.split()[-1]
            if spec in shown:
                return 128, "", "fatal: %s was already shown\n" % spec
            shown.add(spec)
        return git(line, **kwargs)
    fake_processes.answers({"git": once})

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, GREEN], env={"VERI_ISSUE": "9"},
                           cwd=tmp_path)

    expected = ""
    for case in cases:
        (body,) = case_identity.bodies_of(head, case)
        expected += "".join(frozen_record.case_lines(CASE_FILE, case, body)) + frozen_record.helpers_line(
            CASE_FILE, case, case_identity.helper_digest(HELPER, body)) + "\n"
    assert (code, record.read_text()) == (0, expected), err
