"""In-process cases for veri/file_length.py, the module file-length.sh is a shim over."""
import importlib
import pathlib

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]


def test_main_given_no_argument_or_two_prints_the_usage_line_on_stderr_and_exits_2(run_cli):
    assert (SCRIPTS / "file-length.sh").is_file()
    file_length = importlib.import_module("veri.file_length")

    results = [run_cli(file_length, argv) for argv in ([], ["main", "HEAD"])]

    assert results == [(2, "", "usage: file-length.sh <base>\n")] * 2
