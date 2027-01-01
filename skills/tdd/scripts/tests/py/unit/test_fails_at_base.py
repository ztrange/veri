"""Unit cases for fails-at-base.sh, its git calls and its base run replaced."""
import subprocess

import pytest

import fails_at_base


def test_6441_an_unexpected_exception_in_judge_replaces_the_earlier_record_with_the_answer_2(tmp_path, monkeypatch, run_cli):
    step, case = "old still answers as it did", "tests/test_old.py::test_old"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("- [ ] %s\n" % step)
    record = tmp_path / ".tdd" / "fails-at-base.record"
    record.write_text("an earlier record\n")
    monkeypatch.setattr(fails_at_base, "run_git",
                        lambda *args, cwd=None: subprocess.CompletedProcess(args, 0, b"%s\n" % bytes(tmp_path)))

    def read_branch_base(top, n):
        raise RuntimeError("boom")

    monkeypatch.setattr(fails_at_base, "read_branch_base", read_branch_base)

    code, _, err = run_cli(fails_at_base, ["7", case], cwd=tmp_path)

    assert (code, "RuntimeError: boom" in err, record.read_text()) == (2, True, "%s\n%s\n2\n" % (step, case)), err


@pytest.mark.parametrize("make", [lambda path: None, lambda path: path.mkdir()], ids=["missing", "directory"])
def test_6701_run_setup_answers_none_and_starts_no_process_when_claude_md_cannot_be_read(
        tmp_path, fake_processes, make):
    make(tmp_path / "CLAUDE.md")
    fake = fake_processes.answers({}, default=(1, "", ""))

    assert (fails_at_base.run_setup(str(tmp_path)), fake.calls) == (None, [])
