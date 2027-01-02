"""In-process rerecord-earlier cases (PRD 017.9): the helpers line of an earlier step's record."""
import importlib

import pytest
from tests_frozen_rerecord_earlier_support import GO_SUITE, LEDGER, STEPS, SUITE, _based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def test_rerecord_earlier_leaves_one_helpers_line_from_head_for_a_go_case_whose_record_held_two_stale_ones_so_check_earlier_exits_0_2998(
        tmp_path, run_cli, tests_frozen, fed_commits):
    (tmp_path / ".tdd").mkdir()
    suite = tmp_path / GO_SUITE
    asserts = "".join("\tif x != %d {\n\t\tt.Fatal(\"bad %d\")\n\t}\n" % (n, n) for n in (1, 2, 3))
    repo = fed_commits()
    (tmp_path / "base.txt").write_text("base\n")
    repo.add("base.txt")
    repo.commit("base")
    earlier, edit, later = STEPS
    suite.write_text("func TestX(t *testing.T) {\n\tx := 1\n" + asserts + "}\n")
    run_cli(tests_frozen, ["record", "--step", earlier, GO_SUITE], cwd=tmp_path)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    stale = "".join("helpers: suite_test.go\tTestX\t%s\n" % (digit * 64) for digit in "67")
    record.write_text("".join(
        line + stale if line.startswith("body: ") else line for line in record.read_text().splitlines(keepends=True)))
    repo.add(GO_SUITE)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    suite.write_text("func requireAll(t *testing.T, x int) {\n" + asserts + "}\n\n"
                     "func TestX(t *testing.T) {\n\tx := 1\n\trequireAll(t, x)\n}\n")
    repo.add(GO_SUITE)
    repo.commit("edit moves the assertions into a helper")
    held = "89c6098cd66d9e23a99b94b50087662a42583a955cea3d9c9824516183c31467"

    run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]

    assert ([line for line in record.read_text().splitlines() if line.startswith("helpers: ")], checked) == (
        ["helpers: suite_test.go\tTestX\t%s" % held], (0, ""))


def test_rerecord_earlier_rewrites_body_and_helpers_lines_together_from_head_when_a_diff_checked_step_makes_a_case_call_a_new_helper_3052(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _based(tmp_path, fed_commits)
    suite = tmp_path / SUITE
    earlier, edit, later = STEPS
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef check_old(x):\n    assert x == 1\n\n\n"
                     "def test_pinned_3052():\n    check_old(1)\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef check_new(x):\n    assert x == 1\n    assert x < 2\n\n\n"
                     "def test_pinned_3052():\n    check_new(1)\n")
    repo.add("tests")
    repo.commit("edit makes the case call a new helper")
    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    held = [line.split("\t")[-1] for line in record.read_text().splitlines() if line.startswith("helpers: ")]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, held, code, out) == (0, ["d132b342692aa243c1bb8adc8cd7ec62a476af95c64ddc214e38ac0810a36e68"], 0, "")


def test_rerecord_earlier_leaves_no_helpers_line_for_a_case_that_calls_no_helper_at_head_3052(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = _based(tmp_path, fed_commits)
    suite = tmp_path / SUITE
    earlier, edit, later = STEPS
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef check_old(x):\n    assert x == 1\n\n\n"
                     "def test_pinned_3052():\n    check_old(1)\n")
    run_cli(tests_frozen, ["record", "--step", earlier, SUITE], cwd=tmp_path)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    identity, text = importlib.import_module("case_identity"), suite.read_text()
    stale = importlib.import_module("frozen_record").helpers_line(
        SUITE, "test_pinned_3052", identity.helper_digest(text, identity.bodies_of(text, "test_pinned_3052")[0])) + "\n"
    record.write_text("".join(
        line + stale if line.startswith("body: ") else line for line in record.read_text().splitlines(keepends=True)))
    assert stale in record.read_text()
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (earlier, edit, later))
    repo.add(LEDGER)
    repo.commit("ledger")
    suite.write_text("def test_older_case():\n    assert True\n\n\ndef test_pinned_3052():\n    assert 1 == 1\n")
    repo.add("tests")
    repo.commit("edit makes the case call no helper")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    held = [line for line in record.read_text().splitlines() if line.startswith(("body: ", "helpers: "))]

    assert (rerecorded, held) == (0, ["body: %s\ttest_pinned_3052\t" % SUITE + "3a958402a1ad1657cd57dce24295890403c63e887579509604bafe1893cdc00c"])


def test_rerecord_earlier_drops_the_helpers_line_of_a_case_that_calls_no_helper_any_more_so_check_earlier_exits_0_6833(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc = "tests/test_calc.py"
    check = "def check(x):\n    assert x == 1\n"
    calls, direct, kept = ("def test_h():\n    check(1)\n", "def test_h():\n    assert 1 == 1\n",
                           "def test_kept():\n    check(1)\n")
    text = "\n\n".join((check, calls, kept))
    identity = importlib.import_module("case_identity")
    held = {name: "helpers: %s\t%s\t%s" % (calc, name, identity.helper_digest(text, identity.bodies_of(text, name)[0]))
            for name in ("test_h", "test_kept")}
    repo = _based(tmp_path, fed_commits)
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    lines = []
    for line in record.read_text().splitlines():
        lines.append(line)
        if line.startswith("body: "):
            lines.append(held[line.split("\t")[1]])
    record.write_text("\n".join(lines) + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / calc).write_text("\n\n".join((check, direct, kept)))
    repo.add("tests")
    repo.commit("edit makes the case call no helper")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    left = [line for line in record.read_text().splitlines() if line.startswith("helpers: ")]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, left, code, out) == (0, [held["test_kept"]], 0, "")
