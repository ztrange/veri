"""In-process cases for veri/run_leaf.py, the module run-leaf.sh is a shim over."""
import importlib


def launched_argv(tmp_path, monkeypatch, run_cli, fake_processes, extra=()):
    run_leaf = importlib.import_module("veri.run_leaf")
    prompt = tmp_path / "leaf.prompt"
    prompt.write_text("hello")
    for name, value in (("HOME", str(tmp_path)), ("TMPDIR", str(tmp_path)), ("CLAUDE_BIN", "/stub/claude")):
        monkeypatch.setenv(name, value)
    launched = fake_processes.answers({"claude": FileNotFoundError(2, "No such file or directory")})
    run_cli(run_leaf, [str(prompt), *extra])
    [(argv, _)] = launched.seen
    return list(argv)


def test_leaf_argv_with_veri_leaf_tools_unset_passes_a_default_tools_list_naming_the_tools_the_leaf_prompts_use_3180(
        monkeypatch, tmp_path, run_cli, fake_processes):
    monkeypatch.delenv("VERI_LEAF_TOOLS", raising=False)

    argv = launched_argv(tmp_path, monkeypatch, run_cli, fake_processes)

    tools = argv[argv.index("--tools") + 1].split(",") if "--tools" in argv else []
    assert {"Bash", "Read", "Edit", "Write", "Grep", "Glob"} - set(tools) == set()


def test_leaf_argv_with_veri_leaf_tools_set_passes_exactly_that_list_and_not_the_default_3180(
        monkeypatch, tmp_path, run_cli, fake_processes):
    monkeypatch.setenv("VERI_LEAF_TOOLS", "Read,Grep")

    argv = launched_argv(tmp_path, monkeypatch, run_cli, fake_processes)

    assert (argv.count("--tools"), argv[argv.index("--tools") + 1]) == (1, "Read,Grep")


def test_leaf_argv_with_veri_leaf_tools_set_empty_passes_an_empty_tools_value_not_the_default_3180(
        monkeypatch, tmp_path, run_cli, fake_processes):
    monkeypatch.setenv("VERI_LEAF_TOOLS", "")

    argv = launched_argv(tmp_path, monkeypatch, run_cli, fake_processes)

    assert (argv.count("--tools"), argv[argv.index("--tools") + 1]) == (1, "")


def test_leaf_argv_keeps_a_tools_flag_in_the_callers_arguments_and_adds_no_second_one_3180(
        monkeypatch, tmp_path, run_cli, fake_processes):
    monkeypatch.setenv("VERI_LEAF_TOOLS", "Read,Grep")

    argv = launched_argv(tmp_path, monkeypatch, run_cli, fake_processes, extra=["--tools", "Bash"])

    assert (argv.count("--tools"), argv[-2:]) == (1, ["--tools", "Bash"])
