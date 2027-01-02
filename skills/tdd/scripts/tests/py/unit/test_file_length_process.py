"""Cases for veri/file_length.py that start a real process."""
import importlib
import pathlib

import pytest

import repo_builder


def lines(count):
    return "x\n" * count


def usage_line_of_a_refusal(result):
    code, out, err = result
    [line] = err.splitlines()
    assert (code, out, err) == (2, "", line + "\n")
    assert line.startswith("usage: file-length.sh ") and line.endswith("[--unrecorded] <base>"), line
    return line


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_only_the_source_files_added_since_the_base_and_over_their_limit_and_exits_1(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(301)})
    repo_builder.commit_all(repo, "add", **{
        "old.py": lines(302),
        "long.sh": lines(301),
        "test_long.py": lines(501),
        "exact.py": lines(300),
        "tests__exact.py": lines(500),
        "notes.md": lines(600),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["long.sh 301 300", "test_long.py 501 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_a_new_over_long_file_with_a_non_ascii_path_unquoted_under_the_default_quotepath(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "core.quotepath", "true")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(1)})
    repo_builder.commit_all(repo, "add", **{"café.py": lines(301)})

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["café.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_nothing_and_exits_0_when_no_file_new_since_the_base_is_over_its_limit(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(301)})
    repo_builder.commit_all(repo, "add", **{
        "old.py": lines(302),
        "exact.py": lines(300),
        "test_exact.py": lines(500),
        "notes.md": lines(600),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out) == (0, ""), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_does_not_print_an_over_long_file_renamed_and_edited_since_the_base_under_diff_renames_false(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "diff.renames", "false")
    body = "".join(f"line {number}\n" for number in range(301))
    base = repo_builder.commit_all(repo, "base", **{"old.py": body})
    (repo / "old.py").unlink()
    repo_builder.commit_all(repo, "move", **{
        "moved.py": body.replace("line 150\n", "changed\n"),
        "long.py": lines(301),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["long.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_does_not_print_a_new_symbolic_link_to_a_file_over_the_limit(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(301)})
    (repo / "link.py").symlink_to("old.py")
    repo_builder.commit_all(repo, "add", **{"long.py": lines(301)})

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["long.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_does_not_print_an_over_long_file_gitattributes_marks_linguist_generated(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(1)})
    repo_builder.commit_all(repo, "add", **{
        ".gitattributes": "b*.py linguist-generated\n"
                          "true.py linguist-generated=true\n"
                          "unset.py -linguist-generated\n"
                          "false.py linguist-generated=false\n",
        "bare.py": lines(301),
        "true.py": lines(301),
        "unset.py": lines(301),
        "false.py": lines(301),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["false.py 301 300", "unset.py 301 300"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_takes_the_new_file_limits_from_the_file_length_line_of_the_root_claude_md(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{
        "CLAUDE.md": "# notes\n\nveri: file length: new 100/200, existing 50/60\n",
    })
    repo_builder.commit_all(repo, "add", **{
        "long.py": lines(101),
        "test_long.py": lines(201),
        "exact.py": lines(100),
        "test_exact.py": lines(200),
    })

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["long.py 101 100", "test_long.py 201 200"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_nothing_says_why_on_stderr_and_exits_2_for_a_base_that_names_no_commit(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.commit_all(repo, "base", **{"long.py": lines(301)})

    code, out, err = run_cli(file_length, ["no-such-base"], cwd=str(repo))

    assert (code, out, "no-such-base" in err) == (2, "", True), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_prints_each_changed_existing_file_over_its_limit_and_not_cut_enough_with_the_length_to_reach(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    (repo / "bytes.py").write_bytes(b"\xff\n" * 600)
    (repo / "link.py").symlink_to("target_a.py")
    base = repo_builder.commit_all(repo, "base", **{
        ".gitattributes": "generated.py linguist-generated\n",
        "short_cut.py": lines(600),
        "test_short_cut.py": lines(1500),
        "grown.py": lines(600),
        "near.py": lines(450),
        "over.py": lines(390),
        "cut.py": lines(600),
        "test_cut.py": lines(1500),
        "at_limit.py": lines(390),
        "same.py": lines(600),
        "mode.py": lines(600),
        "generated.py": lines(600),
        "target_a.py": lines(600),
        "target_b.py": lines(600),
    })
    (repo / "bytes.py").write_bytes(b"\xff\n" * 550)
    (repo / "mode.py").chmod(0o755)
    (repo / "link.py").unlink()
    (repo / "link.py").symlink_to("target_b.py")
    repo_builder.commit_all(repo, "change", **{
        "short_cut.py": lines(501),
        "test_short_cut.py": lines(1301),
        "grown.py": lines(650),
        "near.py": lines(440),
        "over.py": lines(420),
        "cut.py": lines(500),
        "test_cut.py": lines(1300),
        "at_limit.py": lines(400),
        "generated.py": lines(650),
    })
    reach = [
        "bytes.py 550 400 reach 500",
        "grown.py 650 400 reach 500",
        "near.py 440 400 reach 400",
        "over.py 420 400 reach 400",
        "short_cut.py 501 400 reach 500",
        "test_short_cut.py 1301 1000 reach 1300",
    ]

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, reach), err

    repo_builder.commit_all(repo, "add", **{"added.py": lines(450)})

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["added.py 450 300", *reach]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_holds_a_renamed_and_edited_file_to_the_existing_limit_from_its_old_length_under_diff_renames_false(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "diff.renames", "false")
    edited = [f"edited {number}\n" for number in range(600)]
    same = "".join(f"same {number}\n" for number in range(600))
    base = repo_builder.commit_all(repo, "base", **{"old.py": "".join(edited), "still.py": same})
    (repo / "old.py").unlink()
    (repo / "still.py").unlink()
    repo_builder.commit_all(repo, "move", **{"moved.py": "".join(edited[:550]), "kept.py": same})

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["moved.py 550 400 reach 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_takes_the_existing_file_limits_from_the_file_length_line_of_the_root_claude_md(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{
        "CLAUDE.md": "# notes\n\nveri: file length: new 100/200, existing 50/60\n",
        "grown.py": lines(70),
        "test_grown.py": lines(80),
    })
    repo_builder.commit_all(repo, "change", **{"grown.py": lines(71), "test_grown.py": lines(81)})

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["grown.py 71 50 reach 50", "test_grown.py 81 60 reach 60"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_given_unrecorded_leaves_out_existing_files_a_record_added_or_changed_since_the_base_names(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    names = ["by_added.py", "pkg/by_change.py", "by_unchanged.py", "none.py"]
    base = repo_builder.commit_all(repo, "base", **{
        **{name.replace("/", "__"): lines(600) for name in names},
        ".tdd__issue-1-file-length": "pkg/by_change.py | 590 | left\n",
        ".tdd__issue-2-file-length": "by_unchanged.py | 590 | left\n",
    })
    repo_builder.commit_all(repo, "change", **{
        **{name.replace("/", "__"): lines(590) for name in names},
        ".tdd__issue-1-file-length": "pkg/by_change.py | 590 | left\nother.py | 590 | left\n",
        ".tdd__issue-3-file-length": "by_added.py | 590 | left\nlib/none.py | 590 | split like none.py\n",
        ".tdd__issue-3-notes": "none.py | 590 | left\n",
    })
    findings = {name: f"{name} 590 400 reach 500" for name in names}

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, [findings["by_unchanged.py"], findings["none.py"]]), err

    code, out, err = run_cli(file_length, [base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, sorted(findings.values())), err

    repo_builder.commit_all(repo, "record", **{
        ".tdd__issue-4-file-length": "by_unchanged.py | 590 | left\nnone.py | 590 | left\n",
    })

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, out) == (0, ""), err

    repo_builder.commit_all(repo, "new", **{
        "new.py": lines(301),
        ".tdd__issue-5-file-length": "new.py | 301 | left\n",
    })

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["new.py 301 300"]), err

    usage = usage_line_of_a_refusal(run_cli(file_length, [], cwd=str(repo)))
    script = pathlib.Path(__file__).resolve().parents[3] / "file-length.sh"
    assert f"# {usage}" in script.read_text().splitlines()


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_given_unrecorded_reads_no_record_from_a_path_that_goes_on_past_file_length(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    names = ["by_record.py", "by_bak.py", "by_old.py"]
    base = repo_builder.commit_all(repo, "base", **{name: lines(600) for name in names})
    repo_builder.commit_all(repo, "change", **{
        **{name: lines(590) for name in names},
        ".tdd__issue-1-file-length": "by_record.py | 590 | left\n",
        ".tdd__issue-1-file-length.bak": "by_bak.py | 590 | left\n",
        ".tdd__issue-2-file-length-old": "by_old.py | 590 | left\n",
    })

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["by_bak.py 590 400 reach 500", "by_old.py 590 400 reach 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_given_unrecorded_reads_no_record_from_a_tdd_directory_below_the_root(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    names = ["by_root.py", "by_nested.py"]
    base = repo_builder.commit_all(repo, "base", **{name: lines(600) for name in names})
    repo_builder.commit_all(repo, "change", **{
        **{name: lines(590) for name in names},
        ".tdd__issue-1-file-length": "by_root.py | 590 | left\n",
        "sub__.tdd__issue-1-file-length": "by_nested.py | 590 | left\n",
    })

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["by_nested.py 590 400 reach 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_given_unrecorded_reads_a_record_only_where_the_issue_is_a_number(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    names = ["by_number.py", "by_letter.py", "by_mixed.py", "by_empty.py"]
    base = repo_builder.commit_all(repo, "base", **{name: lines(600) for name in names})
    repo_builder.commit_all(repo, "change", **{
        **{name: lines(590) for name in names},
        ".tdd__issue-12-file-length": "by_number.py | 590 | left\n",
        ".tdd__issue-x-file-length": "by_letter.py | 590 | left\n",
        ".tdd__issue-1a-file-length": "by_mixed.py | 590 | left\n",
        ".tdd__issue--file-length": "by_empty.py | 590 | left\n",
    })
    findings = [f"{name} 590 400 reach 500" for name in ("by_empty.py", "by_letter.py", "by_mixed.py")]

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, findings), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_given_unrecorded_leaves_out_a_renamed_file_a_record_names_by_its_new_path(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    named = [f"named {number}\n" for number in range(600)]
    unnamed = [f"unnamed {number}\n" for number in range(600)]
    base = repo_builder.commit_all(repo, "base", **{"old_named.py": "".join(named), "old_unnamed.py": "".join(unnamed)})
    (repo / "old_named.py").unlink()
    (repo / "old_unnamed.py").unlink()
    repo_builder.commit_all(repo, "move", **{
        "new_named.py": "".join(named[:590]),
        "new_unnamed.py": "".join(unnamed[:590]),
        ".tdd__issue-1-file-length": "new_named.py | 590 | left\n",
    })

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["new_unnamed.py 590 400 reach 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_given_unrecorded_matches_a_path_containing_a_space_by_the_whole_path_before_the_bar(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    names = ["my file.py", "my other.py", "file.py"]
    base = repo_builder.commit_all(repo, "base", **{name: lines(600) for name in names})
    repo_builder.commit_all(repo, "change", **{
        **{name: lines(590) for name in names},
        ".tdd__issue-1-file-length": "my file.py | 590 | left\n",
    })

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, sorted(out.splitlines())) == (1, ["file.py 590 400 reach 500", "my other.py 590 400 reach 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_given_unrecorded_reads_no_record_from_a_look_alike_of_the_tdd_directory(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    names = ["by_record.py", "by_look_alike.py"]
    base = repo_builder.commit_all(repo, "base", **{name: lines(600) for name in names})
    repo_builder.commit_all(repo, "change", **{
        **{name: lines(590) for name in names},
        ".tdd__issue-1-file-length": "by_record.py | 590 | left\n",
        "xtdd__issue-1-file-length": "by_look_alike.py | 590 | left\n",
    })

    code, out, err = run_cli(file_length, ["--unrecorded", base], cwd=str(repo))

    assert (code, out.splitlines()) == (1, ["by_look_alike.py 590 400 reach 500"]), err


@pytest.mark.process("file-length's git calls in a repository built by repo_builder")
def test_main_refuses_unrecorded_after_the_base_with_the_usage_line_and_exit_2(tmp_path, run_cli):
    file_length = importlib.import_module("veri.file_length")
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(1)})

    usage_line_of_a_refusal(run_cli(file_length, [base, "--unrecorded"], cwd=str(repo)))
