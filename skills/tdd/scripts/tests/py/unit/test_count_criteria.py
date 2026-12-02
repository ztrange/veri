"""In-process cases for veri/count_criteria.py, the module count-criteria.sh is a shim over."""
import importlib

BODY = """## Problem

- [ ] not a criterion, under another heading

## Acceptance criteria

- [ ] one
- [ ] two

```
- [ ] fenced, not a criterion
```

- [ ] three
- [ ] four

## Blocked by

None.
"""


def test_four_criteria_print_4_and_exit_0(run_cli, tmp_path):
    count_criteria = importlib.import_module("veri.count_criteria")
    body = tmp_path / "body.md"
    body.write_text(BODY)
    code, out, err = run_cli(count_criteria, [str(body)])
    assert (code, out) == (0, "4\n")


def test_no_argument_prints_the_usage_on_stderr_and_exits_2(run_cli):
    count_criteria = importlib.import_module("veri.count_criteria")
    code, out, err = run_cli(count_criteria, [])
    assert (code, out, err) == (2, "", count_criteria.USAGE + "\n")


def test_five_criteria_print_5_and_exit_1(run_cli, tmp_path):
    count_criteria = importlib.import_module("veri.count_criteria")
    body = tmp_path / "body.md"
    body.write_text("## Acceptance criteria\n\n" + "".join(f"- [ ] {n}\n" for n in range(1, 6)))
    code, out, err = run_cli(count_criteria, [str(body)])
    assert (code, out) == (1, "5\n")


def test_an_extra_argument_prints_the_usage_on_stderr_and_exits_2_without_counting(run_cli, tmp_path):
    count_criteria = importlib.import_module("veri.count_criteria")
    body = tmp_path / "body.md"
    body.write_text("## Acceptance criteria\n\n- [ ] one\n")
    code, out, err = run_cli(count_criteria, [str(body), "extra"])
    assert (code, out, err) == (2, "", count_criteria.USAGE + "\n")


def test_a_missing_file_exits_2_with_a_message_on_stderr_and_nothing_on_stdout(run_cli, tmp_path):
    count_criteria = importlib.import_module("veri.count_criteria")
    code, out, err = run_cli(count_criteria, [str(tmp_path / "absent.md")])
    assert (code, out) == (2, "")
    assert err != ""
