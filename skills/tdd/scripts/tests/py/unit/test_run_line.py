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
