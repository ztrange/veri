"""In-process cases for veri/file_length.py, the module file-length.sh is a shim over."""
import importlib
import pathlib

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]


def test_main_given_no_argument_or_two_prints_the_usage_line_on_stderr_and_exits_2(run_cli):
    assert (SCRIPTS / "file-length.sh").is_file()
    file_length = importlib.import_module("veri.file_length")

    results = [run_cli(file_length, argv) for argv in ([], ["main", "HEAD"])]

    assert [(code, out) for code, out, _ in results] == [(2, "")] * 2
    for _, _, err in results:
        lines = err.splitlines()
        assert len(lines) == 1, err
        assert lines[0].startswith("usage: file-length.sh ") and lines[0].endswith("<base>"), err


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


def test_main_names_a_file_length_line_with_no_value_on_stderr_and_exits_2(tmp_path, run_cli, fake_processes):
    file_length = importlib.import_module("veri.file_length")
    fake_processes.answers({"git": (0, "", "")})
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("# notes\n")
    without_line = run_cli(file_length, ["main"], cwd=str(tmp_path))
    claude_md.write_text("# notes\n\nveri: file length:\n")

    code, out, err = run_cli(file_length, ["main"], cwd=str(tmp_path))

    assert without_line == (0, "", "")
    assert (code, out, "veri: file length:" in err) == (2, "", True), err


@pytest.mark.parametrize("rest", ["   ", "\t", " ``"], ids=["spaces", "tab", "empty-backticks"])
def test_main_names_a_file_length_line_with_a_blank_value_on_stderr_and_exits_2(tmp_path, run_cli, fake_processes, rest):
    file_length = importlib.import_module("veri.file_length")
    fake_processes.answers({"git": (0, "", "")})
    (tmp_path / "CLAUDE.md").write_text(f"# notes\n\nveri: file length:{rest}\n")

    code, out, err = run_cli(file_length, ["main"], cwd=str(tmp_path))

    assert (code, out, "veri: file length:" in err) == (2, "", True), err


@pytest.mark.parametrize("rest", ["\r", "  \r", " ``\r", "\f", " ``  "], ids=[
    "carriage-return", "spaces-carriage-return", "empty-backticks-carriage-return", "form-feed", "empty-backticks-spaces"])
def test_main_refuses_a_value_blank_in_any_way_and_still_reads_the_declared_form(tmp_path, run_cli, fake_processes, rest):
    file_length = importlib.import_module("veri.file_length")
    fake_processes.answers({"git diff": lambda line, **_: (0, "long.py\0" if "--diff-filter=A" in line.split() else "", ""),
                            "git check-attr": (0, "long.py\0linguist-generated\0unspecified\0", "")})
    (tmp_path / "long.py").write_text("x = 1\n" * 101)
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("# notes\n\nveri: file length: new 100/200, existing 50/60\n")
    declared = run_cli(file_length, ["main"], cwd=str(tmp_path))
    claude_md.write_bytes(f"# notes\n\nveri: file length:{rest}\n".encode())

    code, out, err = run_cli(file_length, ["main"], cwd=str(tmp_path))

    assert declared == (1, "long.py 101 100\n", "")
    assert (code, out, "veri: file length:" in err) == (2, "", True), err


@pytest.mark.parametrize("days", [[], ["0"], ["x"], ["7", "main"]], ids=["no-days", "zero", "not-a-number", "two-arguments"])
def test_main_refuses_idle_without_one_whole_number_of_days_with_the_usage_line_and_exit_2(
        tmp_path, run_cli, fake_processes, days):
    file_length = importlib.import_module("veri.file_length")
    fake_processes.answers({"git": (0, "", "")})
    usage = "usage: file-length.sh --idle <days> | [--unrecorded] <base>"

    code, out, err = run_cli(file_length, ["--idle", *days], cwd=str(tmp_path))

    assert (code, out) == (2, "")
    assert err == usage + "\n"
    assert f"\n# {usage}\n" in (SCRIPTS / "file-length.sh").read_text()
    assert usage not in run_cli(file_length, ["--idle", "1"], cwd=str(tmp_path))[2]
