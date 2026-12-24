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


PARENT = "c" * 40
SHORT = HEAD[:7]
PARALLEL = BODY.replace("\tcheck(t, 1)\n", "\tt.Parallel()\n\tcheck(t, 1)\n")
GONE = "func TestGone(t *testing.T) {\n\tcheck(t, 2)\n}\n"


def _git_reading_each_commit_once(root, commits, spellings, log):
    """_git over `commits` with `spellings` ({spelling: sha}) resolved and `log` answering every git log; a second show
    of a path at one commit under any spelling, or a second resolving of one spelling, fails."""
    git, shown, resolved = _git(root, commits), set(), set()

    def answer(line, **kwargs):
        args = line.split()[1:]
        if args[0] == "log":
            return 0, "".join(rev + "\n" for rev in log), ""
        if args[0] == "rev-parse" and args[-1] != "--show-toplevel":
            spelling = args[-1].removesuffix("^{commit}")
            if spelling in resolved:
                return 128, "", "fatal: %s was already resolved\n" % spelling
            resolved.add(spelling)
            return 0, "%s\n" % spellings.get(spelling, spelling), ""
        if args[0] == "show":
            rev, path = args[-1].split(":", 1)
            read = (spellings.get(rev, rev), path)
            if read in shown:
                return 128, "", "fatal: %s:%s was already shown\n" % read
            shown.add(read)
            return git("git show %s:%s" % read, **kwargs)
        if args[0] == "ls-tree":
            args[2] = spellings.get(args[2], args[2])
            return git(" ".join(["git", *args]), **kwargs)
        return git(line, **kwargs)
    return answer


@pytest.mark.parametrize("green, head_body, gone", [
    pytest.param(HEAD, BODY, False, id="HEAD-and-the-full-green-sha"),
    pytest.param(SHORT, BODY, False, id="HEAD-and-a-short-green-sha"),
    pytest.param(GREEN, PARALLEL, True, id="green-parent-and-its-full-sha"),
])
def test_rerecord_refactored_reads_a_path_at_a_commit_once_however_the_revision_is_spelled_6289(
        green, head_body, gone, tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / CASE_FILE).write_text(head_body)
    (tmp_path / HELPER_FILE).write_text(HELPER)
    (tmp_path / LEDGER).write_text("- [x] %s\n" % STEP)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    (body,) = case_identity.bodies_of(BODY, "TestOne")
    (new,) = case_identity.bodies_of(head_body, "TestOne")
    (missing,) = case_identity.bodies_of(GONE, "TestGone")
    kept = "".join(frozen_record.case_lines(CASE_FILE, "TestGone", missing)) if gone else ""
    if gone:
        (tmp_path / ".tdd/verify-refactor-frozen-shown").write_text(
            "%s\tTestOne\t%s\n" % (CASE_FILE, frozen_record.body_digest(new)))
    record = tmp_path / frozen_record.record_path(STEP)
    record.write_text("".join(frozen_record.case_lines(CASE_FILE, "TestOne", body)) + kept)
    at_head, earlier = {CASE_FILE: head_body, HELPER_FILE: HELPER}, {CASE_FILE: BODY, HELPER_FILE: HELPER}
    fake_processes.answers({"git": _git_reading_each_commit_once(
        tmp_path, {HEAD: at_head, GREEN: earlier, PARENT: earlier},
        {"HEAD": HEAD, SHORT: HEAD, GREEN + "^": PARENT}, [PARENT] if gone else [])})

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, green], env={"VERI_ISSUE": "9"},
                           cwd=tmp_path)

    expected = "".join(frozen_record.case_lines(CASE_FILE, "TestOne", new)) + frozen_record.helpers_line(
        CASE_FILE, "TestOne", case_identity.helper_digest(HELPER, new)) + "\n" + kept
    assert (code, record.read_text()) == (0, expected), err


def test_rerecord_rebased_rerecords_a_go_case_from_a_git_that_shows_each_path_at_a_commit_once_6289(
        tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    before, rebased = BODY + "\n" + HELPER, BODY + "\n" + DROPPED
    (tmp_path / CASE_FILE).write_text(rebased)
    (tmp_path / LEDGER).write_text("- [x] %s\n" % STEP)
    (body,) = case_identity.bodies_of(before, "TestOne")
    record = tmp_path / frozen_record.record_path(STEP)
    case_line = "".join(frozen_record.case_lines(CASE_FILE, "TestOne", body))
    record.write_text(case_line + frozen_record.helpers_line(
        CASE_FILE, "TestOne", case_identity.helper_digest(before, body)) + "\n")
    upstream = "d" * 40
    git = _git_reading_each_commit_once(
        tmp_path, {GREEN: {CASE_FILE: before}, HEAD: {CASE_FILE: rebased}, upstream: {CASE_FILE: rebased}},
        {"HEAD": HEAD, "origin/main": upstream}, [])

    def with_origin(line, **kwargs):
        if line.startswith("git symbolic-ref "):
            return 0, "origin/main\n", ""
        return git(line, **kwargs)
    fake_processes.answers({"git": with_origin})

    code, _, err = run_cli(tests_frozen, ["rerecord-rebased", LEDGER, GREEN], env={"VERI_ISSUE": "9"},
                           cwd=tmp_path)

    expected = case_line + frozen_record.helpers_line(
        CASE_FILE, "TestOne", case_identity.helper_digest(rebased, body)) + "\n"
    assert (code, record.read_text()) == (0, expected), err


def test_rerecord_refactored_over_two_suite_repair_steps_shows_the_ledger_at_each_commit_once_6289(
        tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    one, two = "step A adds the case ⟦suite-repair⟧", "step B repairs the case ⟦suite-repair⟧"
    planned, ticked_one, ticked_two = "1" * 40, "2" * 40, "3" * 40
    ledgers = {planned: "- [ ] %s\n- [ ] %s\n" % (one, two), ticked_one: "- [x] %s\n- [ ] %s\n" % (one, two),
               ticked_two: "- [x] %s\n- [x] %s\n" % (one, two)}
    (tmp_path / CASE_FILE).write_text(BODY)
    (tmp_path / HELPER_FILE).write_text(HELPER)
    (tmp_path / LEDGER).write_text(ledgers[ticked_two])
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    (old,) = case_identity.bodies_of(PARALLEL, "TestOne")
    (body,) = case_identity.bodies_of(BODY, "TestOne")
    record = tmp_path / frozen_record.record_path(one)
    repaired = {CASE_FILE: BODY, HELPER_FILE: HELPER}
    git = _git(tmp_path, {GREEN: repaired, HEAD: repaired,
                          GREEN + "^": {CASE_FILE: PARALLEL, HELPER_FILE: HELPER}})
    own = {"%s..%s" % (planned, ticked_one): "4" * 40, "%s..%s" % (ticked_one, ticked_two): GREEN}

    def answer(line, shown, **kwargs):
        args = line.split()[1:]
        if args[0] == "log" and args[-1].endswith(LEDGER):
            return 0, "".join(rev + "\n" for rev in ledgers), ""
        if args[0] == "rev-list":
            return 0, own[args[-1]] + "\n", ""
        if args[0] == "show" and args[-1].endswith(LEDGER):
            rev = args[-1].split(":", 1)[0]
            if shown is not None and rev in shown:
                return 128, "", "fatal: the ledger at %s was already shown\n" % rev
            if shown is not None:
                shown.add(rev)
            return 0, ledgers[rev], ""
        return git(line, **kwargs)

    def closed(shown):
        record.write_text("".join(frozen_record.case_lines(CASE_FILE, "TestOne", old)))
        fake_processes.answers({"git": lambda line, **kwargs: answer(line, shown, **kwargs)})
        code, _, err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, GREEN], env={"VERI_ISSUE": "9"},
                               cwd=tmp_path)
        return (code, record.read_text()), err

    repeats_answered, _ = closed(None)
    repeats_failed, err = closed(set())

    expected = "".join(frozen_record.case_lines(CASE_FILE, "TestOne", body)) + frozen_record.helpers_line(
        CASE_FILE, "TestOne", case_identity.helper_digest(HELPER, body)) + "\n"
    assert repeats_answered == (0, expected)
    assert repeats_failed == repeats_answered, err


def test_rerecord_refactored_lists_a_directory_at_a_commit_once_when_a_short_green_sha_names_head_6289(
        tmp_path, run_cli, tests_frozen, fake_processes):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "pkg").mkdir()
    (tmp_path / CASE_FILE).write_text(BODY)
    (tmp_path / HELPER_FILE).write_text(HELPER)
    (tmp_path / LEDGER).write_text("- [x] %s\n" % STEP)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    (body,) = case_identity.bodies_of(BODY, "TestOne")
    record = tmp_path / frozen_record.record_path(STEP)
    record.write_text("".join(frozen_record.case_lines(CASE_FILE, "TestOne", body)))
    spellings = {"HEAD": HEAD, SHORT: HEAD}
    git = _git_reading_each_commit_once(tmp_path, {HEAD: {CASE_FILE: BODY, HELPER_FILE: HELPER}}, spellings, [])
    listed = set()

    def once(line, **kwargs):
        if line.startswith("git ls-tree "):
            args = line.split()
            directory = (spellings.get(args[3], args[3]), args[-1])
            if directory in listed:
                return 128, "", "fatal: %s:%s was already listed\n" % directory
            listed.add(directory)
        return git(line, **kwargs)
    fake_processes.answers({"git": once})

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, SHORT], env={"VERI_ISSUE": "9"},
                           cwd=tmp_path)

    expected = "".join(frozen_record.case_lines(CASE_FILE, "TestOne", body)) + frozen_record.helpers_line(
        CASE_FILE, "TestOne", case_identity.helper_digest(HELPER, body)) + "\n"
    assert (code, record.read_text()) == (0, expected), err


def test_rerecord_refactored_rerecords_two_go_cases_from_a_git_that_lists_each_directory_at_a_commit_once_6289(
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
    recorded = "".join(line for case in cases for line in frozen_record.case_lines(
        CASE_FILE, case, case_identity.bodies_of(green, case)[0]))
    git = _git(tmp_path, {GREEN: {CASE_FILE: green, HELPER_FILE: HELPER},
                          HEAD: {CASE_FILE: head, HELPER_FILE: HELPER}})

    def answer(line, listed, **kwargs):
        if listed is not None and line.startswith("git ls-tree "):
            args = line.split()
            directory = ({"HEAD": HEAD}.get(args[3], args[3]), args[-1])
            if directory in listed:
                return 128, "", "fatal: %s:%s was already listed\n" % directory
            listed.add(directory)
        return git(line, **kwargs)

    def closed(listed):
        record.write_text(recorded)
        fake_processes.answers({"git": lambda line, **kwargs: answer(line, listed, **kwargs)})
        code, _, err = run_cli(tests_frozen, ["rerecord-refactored", LEDGER, GREEN], env={"VERI_ISSUE": "9"},
                               cwd=tmp_path)
        return (code, record.read_text()), err

    repeats_answered, _ = closed(None)
    repeats_failed, err = closed(set())

    expected = ""
    for case in cases:
        (body,) = case_identity.bodies_of(head, case)
        expected += "".join(frozen_record.case_lines(CASE_FILE, case, body)) + frozen_record.helpers_line(
            CASE_FILE, case, case_identity.helper_digest(HELPER, body)) + "\n"
    assert repeats_answered == (0, expected)
    assert repeats_failed == repeats_answered, err
