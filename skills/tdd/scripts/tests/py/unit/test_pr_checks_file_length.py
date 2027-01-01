"""In-process cases for pr-checks.sh's file-length stop (veri/pr_checks.py)."""
import pytest
import test_pr_checks

checks = test_pr_checks.checks


def test_6767_of_more_than_three_existing_files_the_stop_names_the_three_furthest_over_their_limit_after_the_new_ones(
        checks):
    new = ["src/new one.py 320 300", "tests/test_new.py 900 500"]
    over_50 = "src/a.py 450 400 reach 400"
    over_300 = "tests/test_big.py 1300 1000 reach 1100"
    over_500 = "src/c 9 d.py 900 400 reach 800"
    over_200 = "src/e.py 600 400 reach 400"
    printed = new + [over_50, over_300, over_500, over_200]
    code, out, err, _ = checks(answers={("file-length.sh", None): (1, "".join(line + "\n" for line in printed))})

    named = new + [over_500, over_300, over_200]
    assert (code, out.splitlines()[-1]) == (1, "stopped at file-length " + " || ".join(named)), out + err


def test_6767_an_existing_file_a_file_length_step_names_by_its_whole_path_is_not_named_again(checks):
    step = "- [%s] split `%s`, 450 lines over 400, to reach 400 ⟦file-length⟧ ⟦diff-checked⟧\n"
    ledger = (test_pr_checks.LEDGER + step % ("x", "src/calc.py") + step % (" ", "src/big file.py")
              + "- [x] add a function to `calc.py` ⟦criterion 1⟧\n")
    printed = "src/calc.py 900 400 reach 400\nsrc/big file.py 800 400 reach 400\ncalc.py 450 400 reach 400\n"
    code, out, err, _ = checks(answers={("file-length.sh", None): (1, printed)}, ledger=ledger)

    assert (code, out.splitlines()[-1]) == (1, "stopped at file-length calc.py 450 400 reach 400"), out + err


def test_6767_the_ledger_s_existing_file_steps_open_or_ticked_count_toward_the_three_and_new_file_steps_do_not(checks):
    step = "- [%s] split `%s`, %s ⟦file-length⟧ ⟦diff-checked⟧\n"
    ledger = (test_pr_checks.LEDGER + step % ("x", "src/done.py", "450 lines over 400, to reach 400")
              + step % (" ", "src/open.py", "900 lines over 400, to reach 800")
              + step % ("x", "src/new.py", "320 lines over 300"))
    printed = "src/a.py 450 400 reach 400\nsrc/open.py 900 400 reach 800\nsrc/b.py 700 400 reach 600\n"
    code, out, err, _ = checks(answers={("file-length.sh", None): (1, printed)}, ledger=ledger)

    assert (code, out.splitlines()[-1]) == (1, "stopped at file-length src/b.py 700 400 reach 600"), out + err


@pytest.mark.parametrize("text, named_again", [
    ("split src/calc.py, reach 400", False),
    ("split src/calc.py: reach 400", False),
    ("split src/calc.py. It has to reach 400", False),
    ("reach 400 by splitting src/calc.py.", False),
    ("split src/calc.pyi, reach 400", True),
    ("split src/calc.py.orig, reach 400", True),
    ("split lib/src/calc.py, reach 400", True),
])
def test_6767_a_file_length_step_names_a_file_by_its_whole_path_without_backticks(checks, text, named_again):
    ledger = test_pr_checks.LEDGER + "- [ ] %s ⟦file-length⟧ ⟦diff-checked⟧\n" % text
    asked = "src/calc.py 900 400 reach 400"
    other = "calc.py 450 400 reach 400"
    code, out, err, _ = checks(answers={("file-length.sh", None): (1, asked + "\n" + other + "\n")}, ledger=ledger)

    named = [asked, other] if named_again else [other]
    assert (code, out.splitlines()[-1]) == (1, "stopped at file-length " + " || ".join(named)), out + err


def test_6767_a_file_length_step_counts_toward_the_three_only_when_a_number_follows_its_reach(checks):
    step = "- [ ] split `%s`, %s ⟦file-length⟧ ⟦diff-checked⟧\n"
    ledger = (test_pr_checks.LEDGER + step % ("src/done.py", "450 lines over 400, to reach 400")
              + step % ("src/new.py", "320 lines, to reach at most 300 lines")
              + step % ("src/other.py", "out of reach of its limit at 320 lines"))
    over_50 = "src/a.py 450 400 reach 400"
    over_300 = "tests/test_big.py 1300 1000 reach 1100"
    over_500 = "src/c.py 900 400 reach 800"
    printed = "".join(line + "\n" for line in (over_50, over_300, over_500))
    code, out, err, _ = checks(answers={("file-length.sh", None): (1, printed)}, ledger=ledger)

    named = [over_500, over_300]
    assert (code, out.splitlines()[-1]) == (1, "stopped at file-length " + " || ".join(named)), out + err


def test_6767_a_ledger_holding_four_existing_file_steps_names_none_and_records_the_files_left_as_left_out_by_the_cap(
        checks):
    step = "- [x] split `src/done%d.py`, 450 lines over 400, to reach 400 ⟦file-length⟧ ⟦diff-checked⟧\n"
    ledger = test_pr_checks.LEDGER + "".join(step % i for i in range(4))
    printed = "src/a.py 450 400 reach 400\nsrc/b.py 900 400 reach 800\nsrc/c.py 700 400 reach 600\n"
    code, out, err, _ = checks(answers={("file-length.sh", None): (1, printed)}, ledger=ledger)

    assert code == 0, out + err
    left = "".join("%s | left out by the cap of 3 files a run\n" % row
                   for row in ("src/a.py | 450", "src/b.py | 900", "src/c.py | 700"))
    assert (checks.wt / ".tdd" / "issue-12-file-length").read_text() == left
