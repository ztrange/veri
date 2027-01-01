"""In-process cases for veri/file_length.py, the module file-length.sh is a shim over."""
import importlib
import pathlib

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]


def test_main_given_no_argument_or_two_prints_the_usage_line_on_stderr_and_exits_2(run_cli):
    assert (SCRIPTS / "file-length.sh").is_file()
    file_length = importlib.import_module("veri.file_length")

    results = [run_cli(file_length, argv) for argv in ([], ["main", "HEAD"])]

    assert results == [(2, "", "usage: file-length.sh <base>\n")] * 2


@pytest.mark.parametrize("line", [
    "veri: file length: new 100/200",
    "veri: file length: new 100/200, existing 50/6.5",
    "veri: file length: new 100/200, existing 50/60 lines",
], ids=["missing-existing", "limit-not-whole", "trailing-text"])
def test_main_names_a_file_length_line_of_another_form_on_stderr_and_exits_2(tmp_path, run_cli, line):
    file_length = importlib.import_module("veri.file_length")
    (tmp_path / "CLAUDE.md").write_text(f"# notes\n\n{line}\n")

    code, out, err = run_cli(file_length, ["main"], cwd=str(tmp_path))

    assert (code, out, line in err) == (2, "", True), err
