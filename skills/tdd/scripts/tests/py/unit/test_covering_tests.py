"""In-process cases for veri/covering_tests.py, which parses a red report's `COVERING_TESTS:` line, and for
red-half.sh's stop on a `HOLDS` report naming those ids (PRD 044.2, D7, D8, RD115)."""
import importlib

import pytest
from test_red_half import BRANCH_BASE, LEDGER, STEP, Fake

TRACKED = "tests/test_b.py\n"
COVERED = "".join("def test_%s():\n    pass\n" % case for case in ("two", 1, 2, 3, 4, 5))
WEB_A = "describe('GET /a', () => {\n  it('answers a page', () => {});\n  it('answers', () => {});\n});\n"
WEB_B = "describe('POST /b', () => {\n  it('refuses an empty body', () => {});\n});\n"
HOLDS = ("TEST_PATH:\nTARGET_TEST:\nAGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: tests/test_b.py::test_two\n"
         "WHY: already covered\n")


@pytest.fixture
def red(monkeypatch, run_cli, tmp_path):
    """red(report) runs red-half for issue 12 from the main tree on <report> as develop-red's, `git ls-files` listing
    TRACKED; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    red_half = importlib.import_module("veri.red_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    for name, text in (("issue-12-branch-base", BRANCH_BASE + "\n"),
                       ("issue-12-preflight", "worktree=%s\nfast_cmd=make unit\n" % wt),
                       ("issue-12.md", LEDGER % STEP), ("issue-12-spec.md", "# spec\n"), ("develop-red.out", "{}\n")):
        (wt / ".tdd" / name).write_text(text)
    (wt / "tests").mkdir()
    (wt / "tests" / "test_b.py").write_text(COVERED)

    def go(report):
        fake = Fake({("git", "ls-files"): (0, TRACKED)}, report=report)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(red_half, ["12"], cwd=str(tmp_path))
        return code, out, err, fake

    return go


def test_red_half_on_a_holds_report_naming_one_tracked_id_stops_at_red_2_with_exit_1_naming_the_id(red):
    code, out, err, fake = red(HOLDS)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 COVERING_TESTS: tests/test_b.py::test_two")
    assert "verdict-red" not in fake.launched()


def test_red_half_on_a_holds_report_whose_covering_tests_line_holds_no_id_exits_2(red):
    code, out, err, fake = red(HOLDS.replace(" tests/test_b.py::test_two", ""))

    assert (code, out.splitlines()[-1]) == (2, "stopped at 2 COVERING_TESTS: holds no id")
    assert "verdict-red" not in fake.launched()


def test_red_half_on_a_holds_report_whose_covering_tests_line_holds_6_tracked_ids_exits_2(red):
    six = " | ".join("tests/test_b.py::test_%d" % k for k in range(1, 7))
    code, out, err, fake = red(HOLDS.replace("tests/test_b.py::test_two", six))

    assert code == 2, (out, err)
    assert out.splitlines()[-1].startswith("stopped at 2 COVERING_TESTS: holds ")
    assert out.splitlines()[-1].endswith(" ids, at most 5")
    assert "verdict-red" not in fake.launched()


def test_red_half_on_a_holds_report_whose_covering_tests_line_holds_5_tracked_ids_stops_naming_those_5(red):
    five = " | ".join("tests/test_b.py::test_%d" % k for k in range(1, 6))
    code, out, err, fake = red(HOLDS.replace("tests/test_b.py::test_two", five))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 COVERING_TESTS: " + five)
    assert "verdict-red" not in fake.launched()


def test_red_half_on_a_holds_report_whose_covering_tests_line_holds_an_untracked_id_exits_2(red):
    code, out, err, fake = red(HOLDS.replace("tests/test_b.py::test_two", "tests/test_c.py::test_two"))

    assert (code, out.splitlines()[-1]) == (2, "stopped at 2 COVERING_TESTS: tests/test_c.py is not tracked")
    assert "verdict-red" not in fake.launched()


def _web(monkeypatch, tmp_path):
    """Runs the case in <tmp_path>, holding web/a.test.ts and web/b.test.ts, which define the cases it names."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "a.test.ts").write_text(WEB_A)
    (tmp_path / "web" / "b.test.ts").write_text(WEB_B)


def test_4907_ids_returns_a_line_holding_no_pipe_as_one_whole_id_spaces_and_angle_included(monkeypatch, tmp_path):
    covering_tests = importlib.import_module("veri.covering_tests")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "backend" / "src" / "routes").mkdir(parents=True)
    (tmp_path / "backend" / "src" / "routes" / "admin-externos.test.ts").write_text(
        "describe('GET /admin/externos', () => {\n  it('?q= answers a full page', () => {});\n});\n")
    spaced = "backend/src/routes/admin-externos.test.ts::GET /admin/externos > ?q= answers a full page"

    assert covering_tests.ids(spaced, {"backend/src/routes/admin-externos.test.ts"}) == [spaced]


def test_4907_ids_splits_a_line_on_space_pipe_space_into_whole_ids(monkeypatch, tmp_path):
    covering_tests = importlib.import_module("veri.covering_tests")
    _web(monkeypatch, tmp_path)
    a = "web/a.test.ts::GET /a > answers a page"
    b = "web/b.test.ts::POST /b > refuses an empty body"

    assert covering_tests.ids(a + " | " + b, {"web/a.test.ts", "web/b.test.ts"}) == [a, b]


@pytest.mark.parametrize("pipe", ["  | ", "  |  "])
def test_4907_ids_strips_the_extra_spaces_around_a_pipe_from_each_id(pipe, monkeypatch, tmp_path):
    covering_tests = importlib.import_module("veri.covering_tests")
    _web(monkeypatch, tmp_path)
    a = "web/a.test.ts::GET /a > answers a page"
    b = "web/b.test.ts::POST /b > refuses an empty body"

    assert covering_tests.ids(a + pipe + b, {"web/a.test.ts", "web/b.test.ts"}) == [a, b]


@pytest.mark.parametrize("line, refusal", [
    (" | ".join("web/a.test.ts::case %d" % k for k in range(1, 7)), "COVERING_TESTS: holds 6 ids, at most 5"),
    ("web/a.test.ts::GET /a > answers | web/z.test.ts::GET /z > answers", "COVERING_TESTS: web/z.test.ts is not tracked"),
    ("", "COVERING_TESTS: holds no id"),
])
def test_4907_ids_still_refuses_more_than_most_an_untracked_path_or_an_empty_line(line, refusal, monkeypatch, tmp_path):
    covering_tests = importlib.import_module("veri.covering_tests")
    _web(monkeypatch, tmp_path)

    with pytest.raises(ValueError) as refused:
        covering_tests.ids(line, {"web/a.test.ts"})

    assert str(refused.value) == refusal


def test_5380_ids_refuses_a_case_its_tracked_file_does_not_define_as_the_pin_check_does(monkeypatch, tmp_path):
    covering_tests = importlib.import_module("veri.covering_tests")
    pins = importlib.import_module("veri.verify_prompt_pins")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a_test.py").write_text("def test_yes():\n    pass\n")
    monkeypatch.setattr(pins.git, "out", lambda *args: "a_test.py\0")
    pin_reason = pins.pin_ids_refusal(("a_test.py::nope",)).rpartition("': ")[2]

    with pytest.raises(ValueError) as refused:
        covering_tests.ids("a_test.py::nope", {"a_test.py"})

    assert (pin_reason, str(refused.value).endswith(pin_reason)) == ("a_test.py does not define nope", True)


def test_5380_ids_accepts_an_id_over_a_file_kind_case_reader_does_not_read_as_the_pin_check_does(monkeypatch, tmp_path):
    covering_tests = importlib.import_module("veri.covering_tests")
    pins = importlib.import_module("veri.verify_prompt_pins")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "notes.txt").write_text("x\n")
    monkeypatch.setattr(pins.git, "out", lambda *args: "notes.txt\0")

    assert (pins.pin_ids_refusal(("notes.txt::x",)), covering_tests.ids("notes.txt::x", {"notes.txt"})) == (
        "", ["notes.txt::x"])


def test_5380_ids_still_returns_an_id_whose_case_its_tracked_file_defines_and_a_bare_tracked_path(monkeypatch, tmp_path):
    covering_tests = importlib.import_module("veri.covering_tests")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a_test.py").write_text("def test_yes():\n    pass\n")

    assert covering_tests.ids("a_test.py::test_yes | a_test.py", {"a_test.py"}) == ["a_test.py::test_yes", "a_test.py"]
