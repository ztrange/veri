"""In-process cases for veri/setting.py, the module setting.sh is a shim over."""
import importlib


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
