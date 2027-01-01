"""In-process cases for pr-checks.sh's file-length stop (veri/pr_checks.py)."""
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
