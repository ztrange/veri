"""run_line.argv: the argv a command line runs as, `sh -c <line>` when it holds an unquoted shell operator."""
import importlib


def test_5109_argv_hands_a_line_with_an_unspaced_and_and_to_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv("make lint&& make test") == ["sh", "-c", "make lint&& make test"]


def test_5109_argv_splits_a_line_whose_only_operator_sits_inside_a_quoted_argument():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv("make test ARGS='a;b'") == ["make", "test", "ARGS=a;b"]


def test_5109_argv_splits_a_line_whose_only_and_and_sits_inside_a_double_quoted_argument():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv('make test ARGS="x && y"') == ["make", "test", "ARGS=x && y"]


def test_5109_argv_hands_a_line_with_an_unspaced_semicolon_to_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv("make lint; make unit") == ["sh", "-c", "make lint; make unit"]


def test_5109_argv_hands_a_line_with_an_unquoted_output_redirection_to_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv("make test >out.txt") == ["sh", "-c", "make test >out.txt"]


def test_5109_argv_hands_a_line_with_an_unquoted_input_redirection_to_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv("make test <in.txt") == ["sh", "-c", "make test <in.txt"]


def test_5109_argv_hands_a_line_with_a_hash_inside_a_word_before_an_operator_to_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv("make TESTS=a#b && make c") == ["sh", "-c", "make TESTS=a#b && make c"]


def test_5109_argv_splits_a_line_with_a_backslash_escaped_quote():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.argv("make a ARGS=it\\'s") == ["make", "a", "ARGS=it's"]


def test_5363_wrap_fast_returns_a_compound_command_as_a_quoted_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert run_line.wrap_fast("make unit && a/b") == "sh -c 'make unit && a/b'"


def test_6840_quiet_prefix_runs_the_veri_toml_quiet_command_without_a_claude_md_and_ahead_of_its_line(tmp_path):
    run_line = importlib.import_module("veri.run_line")
    toml = '[commands]\nquiet = "zorblat-quiet -q"\n'
    repos = {"declared_by_line": {"CLAUDE.md": "veri: quiet test files: zorblat-quiet -q\n"},
             "toml_alone": {"veri.toml": toml},
             "toml_and_line": {"veri.toml": toml, "CLAUDE.md": "veri: quiet test files: stale-quiet\n"}}
    for name, files in repos.items():
        (tmp_path / name).mkdir()
        for file, text in files.items():
            (tmp_path / name / file).write_text(text)
    prefix, changed = {}, {}
    for name in repos:
        prefix[name] = run_line.quiet_prefix(str(tmp_path / name))
        changed[name] = run_line.run_lines(str(tmp_path / name))[0]

    command = 'zorblat-quiet -q "$@"'
    runs_it = {name: (command in " ".join(prefix[name] or []), command in changed[name].decode()) for name in repos}
    assert runs_it == {name: (True, True) for name in repos}
    expected, line = prefix["declared_by_line"], changed["declared_by_line"]
    assert (prefix["toml_alone"], prefix["toml_and_line"]) == (expected, expected)
    assert (changed["toml_alone"], changed["toml_and_line"]) == (line, line)


def test_6840_full_line_in_veris_own_tree_without_a_branch_base_is_the_veri_toml_all_command_and_starts_no_git(
        tmp_path, monkeypatch):
    run_line = importlib.import_module("veri.run_line")

    def started(*args, **kwargs):
        raise AssertionError("git started: %r" % (args,))

    monkeypatch.setattr(run_line.git, "git", started)
    monkeypatch.setattr(run_line.git, "ok", started)
    repos = {"all_given": '[commands]\nall = "zorblat-all"\n',
             "all_absent": '[commands]\nfast = "zorblat-fast"\n',
             "no_file": None}
    for name, toml in repos.items():
        (tmp_path / name / run_line.PYTEST_DIR).mkdir(parents=True)
        (tmp_path / name / ".git").mkdir()
        (tmp_path / name / "CLAUDE.md").write_text("veri: all tests: stale-all\n")
        if toml is not None:
            (tmp_path / name / "veri.toml").write_text(toml)

    seen = {name: run_line.full_line(str(tmp_path / name)) for name in repos}

    assert seen == {"all_given": b"zorblat-all", "all_absent": b"make test", "no_file": b"make test"}
