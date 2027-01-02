"""In-process cases for veri/setting.py, the module setting.sh is a shim over."""
import importlib
import tomllib

import pytest


def test_main_prints_the_string_veri_toml_gives_the_setting_as_toml_reads_it_the_root_defaulting_to_the_cwd(
        run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    root = tmp_path / "project"
    root.mkdir()
    (root / "veri.toml").write_text(
        "[other]\n"
        "one_file = 'not this one'\n"
        "\n"
        "[commands]\n"
        "one_file = 'make test TESTS=\"$1\"'\n"
        'lint = "ruff check \\"a b\\" \\u0041 # kept"  # dropped\n',
        encoding="utf-8",
    )
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    named_root = run_cli(setting, ["commands.one_file", str(root)], cwd=elsewhere)
    default_root = run_cli(setting, ["commands.lint"], cwd=root)
    no_argument = run_cli(setting, [], cwd=root)

    assert named_root == (0, 'make test TESTS="$1"\n', "")
    assert default_root == (0, 'ruff check "a b" A # kept\n', "")
    assert no_argument[:2] == (2, "")
    assert "setting.sh <table>.<key> [repo-root]" in no_argument[2]


def test_main_prints_nothing_and_exits_3_when_veri_toml_is_there_and_does_not_hold_the_key_or_its_table(
        run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    (tmp_path / "veri.toml").write_text(
        "[other]\n"
        "lint = 'not this one'\n"
        "\n"
        "[commands]\n"
        "fast = 'make unit'\n",
        encoding="utf-8",
    )

    key_absent = run_cli(setting, ["commands.lint", str(tmp_path)])
    table_absent = run_cli(setting, ["absent.fast", str(tmp_path)])

    assert key_absent == (3, "", "")
    assert table_absent == (3, "", "")


def test_main_prints_nothing_and_exits_3_when_the_repo_root_holds_no_veri_toml(run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    root = tmp_path / "project"
    root.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    for other in (tmp_path, elsewhere):
        (other / "veri.toml").write_text("[commands]\nfast = 'make unit'\n", encoding="utf-8")

    named_root = run_cli(setting, ["commands.fast", str(root)], cwd=elsewhere)
    default_root = run_cli(setting, ["commands.fast"], cwd=root)

    assert named_root == (3, "", "")
    assert default_root == (3, "", "")


def test_main_exits_2_on_a_veri_toml_that_is_not_toml_with_one_stderr_line_naming_it_and_the_readers_reason(
        run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    broken = {
        "no_equals": "[commands]\nfast 'make unit'\n",
        "twice": "[commands]\nfast = 'make unit'\nfast = 'make test'\n",
    }

    for name, text in broken.items():
        with pytest.raises(tomllib.TOMLDecodeError) as refused:
            tomllib.loads(text)
        root = tmp_path / name
        root.mkdir()
        (root / "veri.toml").write_text(text, encoding="utf-8")

        code, out, err = run_cli(setting, ["commands.fast", str(root)])

        assert (code, out) == (2, "")
        assert len(err.splitlines()) == 1
        assert "veri.toml" in err
        assert str(refused.value) in err


def test_main_exits_2_on_a_veri_toml_whose_bytes_are_not_utf8_with_one_stderr_line_naming_it_and_the_readers_reason(
        run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    config = tmp_path / "veri.toml"
    config.write_bytes(b'[commands]\nfast = "\xff"\n')
    with pytest.raises(UnicodeDecodeError) as refused, config.open("rb") as source:
        tomllib.load(source)

    code, out, err = run_cli(setting, ["commands.fast", str(tmp_path)])

    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1
    assert "veri.toml" in err
    assert str(refused.value) in err


def test_main_prints_nothing_and_exits_3_when_veri_toml_gives_the_table_name_a_value_that_is_not_a_table(
        run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    (tmp_path / "veri.toml").write_text(
        "number = 1\n"
        "string = 'fast'\n"
        "array = ['fast']\n",
        encoding="utf-8",
    )

    for table in ("number", "string", "array"):
        assert run_cli(setting, [f"{table}.fast", str(tmp_path)]) == (3, "", ""), table


def test_main_refuses_a_name_that_is_not_table_dot_key_or_a_third_argument_with_the_usage_line_and_exit_2(
        run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    (tmp_path / "veri.toml").write_text("[commands]\nfast = 'make unit'\n", encoding="utf-8")
    root = str(tmp_path)
    refused = (2, "", "usage: setting.sh <table>.<key> [repo-root]\n")

    for argv in (["commands", root], ["commands.", root], [".fast", root], ["commands.fast", root, "extra"]):
        assert run_cli(setting, argv) == refused, argv


def test_main_prints_a_value_that_is_not_a_string_as_json_on_one_line(run_cli, tmp_path):
    setting = importlib.import_module("veri.setting")
    (tmp_path / "veri.toml").write_text(
        "[repo]\n"
        "ci_on_pull_requests = false\n"
        "\n"
        "[file_length]\n"
        "new = [\n"
        "  300,\n"
        "  500,\n"
        "]\n"
        "\n"
        "[time_limits]\n"
        "step = 1800\n"
        "\n"
        "[other]\n"
        "mixed = ['src', true]\n",
        encoding="utf-8",
    )
    printed = {
        "repo.ci_on_pull_requests": "false\n",
        "file_length.new": "[300, 500]\n",
        "time_limits.step": "1800\n",
        "other.mixed": '["src", true]\n',
    }

    for name, out in printed.items():
        assert run_cli(setting, [name, str(tmp_path)]) == (0, out, ""), name
