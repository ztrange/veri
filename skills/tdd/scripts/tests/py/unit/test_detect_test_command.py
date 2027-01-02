"""In-process cases for veri/detect_test_command.py, the module detect-test-command.sh is a shim over."""
import importlib
import re

import pytest

from conftest import ROOT, SCRIPTS


@pytest.fixture
def detect():
    return importlib.import_module("veri.detect_test_command")


def test_main_returns_3_with_nothing_for_a_makefile_without_a_test_target(tmp_path, capsys, detect):
    (tmp_path / "Makefile").write_text("build:\n\tcc main.c\n")

    assert (detect.main([str(tmp_path)]), capsys.readouterr().out) == (3, "")


def test_main_answers_from_the_working_directory_when_the_root_is_empty(tmp_path, capsys, monkeypatch, detect):
    (tmp_path / "Makefile").write_text("test:\n\t./run\n")
    monkeypatch.chdir(tmp_path)

    assert (detect.main([""]), capsys.readouterr().out) == (0, "make test\n")


def test_main_finds_tests_under_a_root_whose_name_holds_glob_characters(tmp_path, capsys, detect):
    root = tmp_path / "r[x]"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_a.py").write_text("")
    (tmp_path / "rx" / "tests").mkdir(parents=True)

    assert (detect.main([str(root)]), capsys.readouterr().out) == (0, "python3 -m unittest discover -q\n")


def test_main_answers_the_issue_bodys_marker_bare_or_backticked_and_falls_through_without_one(tmp_path, capsys, detect):
    def answer(*argv):
        return detect.main(list(argv)), capsys.readouterr().out

    node = tmp_path / "node"
    node.mkdir()
    (node / "package.json").write_text('{"scripts":{"test":"jest"}}\n')
    inference = tmp_path / "inference"
    inference.mkdir()
    (inference / "Makefile").write_text("test:\n\techo hi\n")
    (inference / "pytest.ini").write_text("")
    none = tmp_path / "none"
    (none / "src").mkdir(parents=True)
    (none / "README.md").write_text("# demo\n\nRun the test suite however you like.\n")
    silent = tmp_path / "silent.md"
    silent.write_text("## Notes\n\nNo line here names the run command; `make docs-test` appears in prose only.\n")
    midline = tmp_path / "midline.md"
    midline.write_text("## Notes\n\n`web/app.js`, `web/style.css`. Test command: `make docs-test`. More prose.\n")
    linestart = tmp_path / "linestart.md"
    linestart.write_text("## Notes\n\nTest command: `make docs-test`. `docs/page.html` is GENERATED — never hand-edit it.\n")
    bare = tmp_path / "bare.md"
    bare.write_text("## Notes\n\nTest command: bin/run --all\n")
    fixtures = SCRIPTS / "tests" / "fixtures" / "detect-test-command"

    untouched = [answer(*flag, str(repo)) for repo in (node, inference, none) for flag in (["--issue", str(silent)], [])]
    stated = [answer("--issue", str(body), str(inference)) for body in (midline, linestart, bare)]
    real = [answer("--issue", str(fixtures / f"issue-{n}.md"), str(inference)) for n in (71, 75, 80, 123)]

    assert (untouched, stated, real) == (
        [(0, "npm test\n")] * 2 + [(0, "make test\n")] * 2 + [(3, "")] * 2,
        [(0, "make docs-test\n"), (0, "make docs-test\n"), (0, "bin/run --all\n")],
        [(0, "make docs-test\n")] * 4,
    )


def test_main_skips_a_marker_quoted_inside_a_backtick_span_and_answers_a_stated_one(tmp_path, capsys, detect):
    def answer(*argv):
        return detect.main(list(argv)), capsys.readouterr().out

    def body(name, text):
        path = tmp_path / f"{name}.md"
        path.write_text(text)
        return str(path)

    node = tmp_path / "node"
    node.mkdir()
    (node / "package.json").write_text('{"scripts":{"test":"jest"}}\n')
    made = tmp_path / "made"
    made.mkdir()
    (made / "Makefile").write_text("test:\n\techo hi\n")
    intro = "# Leaves run one suite instead of the full one\n\nSince #120 a leaf takes its command from the issue body: {}, and #131 made that line count mid-sentence.\n\n## Notes\n\n"
    quoted = body("quoted", intro.format("the `Test command:` line names it") + "Test command: make test\n")
    only_quoted = body("only-quoted", intro.format("the `Test command:` line names it") + "Files: `skills/tdd/scripts/detect-test-command.sh`.\n")
    absent = body("absent", intro.format("a line in its Notes names it") + "Files: `skills/tdd/scripts/detect-test-command.sh`.\n")
    then_stated = body("then-stated", "## Notes\n\nA leaf takes its command from the `Test command:` line, so: Test command: `make docs-test`. More prose.\n")
    docs_quoted = body("docs-quoted", "# Rule 0 answers a development issue with its own suite\n\nA docs issue writes `Test command: make docs-test` in its Notes, so every leaf on it runs the docs suite. This issue is not a docs issue.\n\n## Notes\n\nFiles: `skills/tdd/scripts/detect-test-command.sh`.\n\nTest command: make test\n")
    issue_144 = str(SCRIPTS / "tests" / "fixtures" / "detect-test-command" / "issue-144.md")

    got = [
        answer("--issue", quoted, str(node)),
        answer("--issue", only_quoted, str(node)),
        answer("--issue", absent, str(node)),
        answer("--issue", then_stated, str(made)),
        answer("--issue", docs_quoted, str(node)),
        answer("--issue", issue_144, str(node)),
    ]

    assert got == [
        (0, "make test\n"),
        (0, "npm test\n"),
        (0, "npm test\n"),
        (0, "make docs-test\n"),
        (0, "make test\n"),
        (0, "make test\n"),
    ]


def test_main_answers_package_json_ahead_of_makefile_and_names_the_node_runner_by_lockfile(tmp_path, capsys, detect):
    def answer(repo):
        return detect.main([str(repo)]), capsys.readouterr().out

    override = tmp_path / "node-and-make"
    override.mkdir()
    (override / "package.json").write_text('{"scripts":{"test":"jest"}}\n')
    (override / "Makefile").write_text("test:\n\techo hi\n")
    lockfiles = {"npm": None, "pnpm": ("pnpm-lock.yaml", "lockfileVersion: 9.0\n"), "yarn": ("yarn.lock", "# yarn lockfile v1\n")}
    for runner, lockfile in lockfiles.items():
        repo = tmp_path / f"node-{runner}"
        repo.mkdir()
        (repo / "package.json").write_text('{"scripts":{"test":"jest"}}\n')
        if lockfile:
            (repo / lockfile[0]).write_text(lockfile[1])

    assert [answer(override)] + [answer(tmp_path / f"node-{runner}") for runner in lockfiles] == [
        (0, "npm test\n"),
        (0, "npm test\n"),
        (0, "pnpm test\n"),
        (0, "yarn test\n"),
    ]


def test_main_answers_pytest_from_its_config_files_after_a_makefile_test_target_and_ahead_of_go_mod(tmp_path, capsys, detect):
    def repo(name, **files):
        root = tmp_path / name
        root.mkdir()
        for file, text in files.items():
            (root / file.replace("_", ".")).write_text(text)
        return detect.main([str(root)]), capsys.readouterr().out

    makefile = "test:\n\techo hi\n"
    setup_cfg = "[tool:pytest]\naddopts = -ra\n"

    got = [
        repo("make-over-pytest", Makefile=makefile, pytest_ini=""),
        repo("py-pytest-ini", pytest_ini=""),
        repo("py-pyproject", pyproject_toml='[tool.pytest.ini_options]\naddopts = "-ra"\n'),
        repo("py-setup-cfg", setup_cfg=setup_cfg),
        repo("setupcfg-no-pytest", setup_cfg="[metadata]\nname = demo\n"),
        repo("setupcfg-vs-makefile", setup_cfg=setup_cfg, Makefile=makefile),
        repo("setupcfg-vs-go-mod", setup_cfg=setup_cfg, go_mod=""),
    ]

    assert got == [
        (0, "make test\n"),
        (0, "pytest -q\n"),
        (0, "pytest -q\n"),
        (0, "pytest -q\n"),
        (3, ""),
        (0, "make test\n"),
        (0, "pytest -q\n"),
    ]


def test_main_without_a_tier_leaves_every_single_command_answer_as_today_and_exits_3_on_claude_md_tier_markers_alone(tmp_path, capsys, detect):
    body = tmp_path / "tier-issue-body.md"
    body.write_text("## Notes\n\nTest command: bin/issue-suite\n")
    shapes = {
        "npm": ({"package.json": '{"scripts":{"test":"jest"}}\n'}, "npm test"),
        "pnpm": ({"package.json": '{"scripts":{"test":"jest"}}\n', "pnpm-lock.yaml": "lockfileVersion: 9.0\n"}, "pnpm test"),
        "yarn": ({"package.json": '{"scripts":{"test":"jest"}}\n', "yarn.lock": "# yarn lockfile v1\n"}, "yarn test"),
        "make": ({"Makefile": "test:\n\techo hi\n"}, "make test"),
        "pytest.ini": ({"pytest.ini": ""}, "pytest -q"),
        "pyproject.toml": ({"pyproject.toml": '[tool.pytest.ini_options]\naddopts = "-ra"\n'}, "pytest -q"),
        "setup.cfg": ({"setup.cfg": "[tool:pytest]\naddopts = -ra\n"}, "pytest -q"),
        "go.mod": ({"go.mod": ""}, "go test ./..."),
        "Cargo.toml": ({"Cargo.toml": ""}, "cargo test"),
        "unittest": ({"tests/test_foo.py": "import unittest\n"}, "python3 -m unittest discover -q"),
        "issue": ({"Makefile": "test:\n\techo hi\n"}, "bin/issue-suite"),
        "markers-only": ({}, None),
    }

    got, want = {}, {}
    for shape, (files, command) in shapes.items():
        repo = tmp_path / f"untiered-{shape}"
        repo.mkdir()
        (repo / "CLAUDE.md").write_text("# demo\n\nveri: fast tests: bin/fast-suite\nveri: all tests: bin/all-suite\n")
        for name, text in files.items():
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text(text)
        argv = ["--issue", str(body), str(repo)] if shape == "issue" else [str(repo)]
        got[shape] = (detect.main(argv), capsys.readouterr().out)
        want[shape] = (0, command + "\n") if command else (3, "")

    assert got == want


def test_main_with_a_tier_answers_from_its_claude_md_marker_and_falls_back_to_the_single_command_chain(tmp_path, capsys, detect):
    def repo(name, files):
        root = tmp_path / name
        root.mkdir()
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text)
        return str(root)

    makefile = "test:\n\techo hi\n"
    both = repo("tiered-both", {"Makefile": makefile, "CLAUDE.md": '# demo\n\nveri: fast tests: bin/fast-suite  --only "unit tier" -q\nveri: all tests: bin/all-suite  --every "suite there is" -v\n'})
    quoted = repo("tiered-anywhere-quoted", {"Makefile": makefile, "CLAUDE.md": (
        "# demo\n\n"
        "Leaves never read `veri: fast tests: bin/quoted-fast` as a declaration.\n"
        "In this repo the fast tier is veri: fast tests: `bin/real-fast -q`. More prose.\n"
        "Nor `veri: all tests: bin/quoted-all` either.\n"
        "And the full suite is veri: all tests: `bin/real-all -v`. More prose.\n"
    )})
    tierless = repo("tierless-claude-md", {"Makefile": makefile, "CLAUDE.md": "# demo\n\nThe fast tests and all tests are the same here.\n"})
    no_claude = repo("tierless-no-claude-md", {"go.mod": "module x\n"})
    all_only = repo("tiered-all-only", {"Makefile": makefile, "CLAUDE.md": "# demo\n\nveri: all tests: bin/all-only-suite --every -v\n"})
    issue_both = repo("tiered-issue-both", {"Makefile": makefile, "CLAUDE.md": "# demo\n\nveri: fast tests: bin/fast-suite --unit -q\nveri: all tests: bin/all-suite --every -v\n"})
    issue_all_only = repo("tiered-issue-all-only", {"Makefile": makefile, "CLAUDE.md": "# demo\n\nveri: all tests: bin/all-suite --every -v\n"})
    body = tmp_path / "tiered-issue-body.md"
    body.write_text('## Notes\n\nTest command: bin/issue-suite --only "this run" -q\n')
    veri = repo("veri-copy", {"CLAUDE.md": (ROOT / "CLAUDE.md").read_text()})

    cases = {
        ("both", "fast"): (["--tier", "fast", both], 'bin/fast-suite  --only "unit tier" -q'),
        ("both", "all"): (["--tier", "all", both], 'bin/all-suite  --every "suite there is" -v'),
        ("quoted", "fast"): (["--tier", "fast", quoted], "bin/real-fast -q"),
        ("quoted", "all"): (["--tier", "all", quoted], "bin/real-all -v"),
        ("tierless", "fast"): (["--tier", "fast", tierless], "make test"),
        ("tierless", "all"): (["--tier", "all", tierless], "make test"),
        ("no-claude-md", "fast"): (["--tier", "fast", no_claude], "go test ./..."),
        ("no-claude-md", "all"): (["--tier", "all", no_claude], "go test ./..."),
        ("all-only", "fast"): (["--tier", "fast", all_only], "make test"),
        ("issue-both", "fast"): (["--tier", "fast", "--issue", str(body), issue_both], "bin/fast-suite --unit -q"),
        ("issue-both", "all"): (["--tier", "all", "--issue", str(body), issue_both], 'bin/issue-suite --only "this run" -q'),
        ("issue-all-only", "fast"): (["--tier", "fast", "--issue", str(body), issue_all_only], "make test"),
        ("issue-all-only", "all"): (["--tier", "all", "--issue", str(body), issue_all_only], 'bin/issue-suite --only "this run" -q'),
        ("veri", "fast"): (["--tier", "fast", veri], "make unit"),
        ("veri", "all"): (["--tier", "all", veri], "make test"),
    }

    got, want = {}, {}
    for key, (argv, command) in cases.items():
        got[key] = (detect.main(argv), capsys.readouterr().out)
        want[key] = (0, command + "\n")

    assert got == want


def test_main_reads_tier_only_first_and_issue_only_first_or_after_tier_takes_any_tier_skips_a_missing_issue_and_exits_3_on_a_missing_root(tmp_path, capsys, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "Makefile").write_text("test:\n\techo hi\n")
    (repo / "CLAUDE.md").write_text("# demo\n\nveri: fast tests: bin/fast-suite\nveri: slow tests: bin/slow-suite\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: bin/issue-suite\n")
    missing = str(tmp_path / "no-such-body.md")

    cases = {
        "issue-before-tier": ["--issue", str(body), "--tier", "fast", str(repo)],
        "unvalidated-tier": ["--tier", "slow", str(repo)],
        "unvalidated-tier-reads-issue": ["--tier", "slow", "--issue", str(body), str(repo)],
        "fast-tier-skips-issue": ["--tier", "fast", "--issue", str(body), str(repo)],
        "missing-issue-file": ["--issue", missing, str(repo)],
        "missing-root": [str(tmp_path / "no-such-repo")],
    }

    got = {}
    for name, argv in cases.items():
        code = detect.main(argv)
        captured = capsys.readouterr()
        got[name] = (code, captured.out, captured.err)

    assert got == {
        "issue-before-tier": (0, "bin/issue-suite\n", ""),
        "unvalidated-tier": (0, "bin/slow-suite\n", ""),
        "unvalidated-tier-reads-issue": (0, "bin/issue-suite\n", ""),
        "fast-tier-skips-issue": (0, "bin/fast-suite\n", ""),
        "missing-issue-file": (0, "make test\n", ""),
        "missing-root": (3, "", ""),
    }


def test_main_keeps_a_markers_trailing_whitespace_answers_an_unclosed_backtick_and_skips_an_empty_command(tmp_path, capsys, detect):
    def answer(*argv):
        code = detect.main(list(argv))
        return code, capsys.readouterr().out

    def body(name, text):
        path = tmp_path / f"{name}.md"
        path.write_bytes(text)
        return str(path)

    made = tmp_path / "made"
    made.mkdir()
    (made / "Makefile").write_text("test:\n\techo hi\n")

    got = [
        answer("--issue", body("trailing", b"## Notes\n\nTest command: bin/run --all  \t\r\n"), str(made)),
        answer("--issue", body("unclosed", b"## Notes\n\nTest command: `make docs-test and the rest\n"), str(made)),
        answer("--issue", body("empty", b"## Notes\n\nTest command: `` and later Test command: make docs-test\n"), str(made)),
    ]

    assert got == [
        (0, "bin/run --all  \t\r\n"),
        (0, "make docs-test and the rest\n"),
        (0, "make docs-test\n"),
    ]


def test_main_hides_package_json_test_behind_an_object_valued_script_counts_a_makefile_test_assignment_and_looks_for_tests_one_level_deep(tmp_path, capsys, detect):
    def repo(name, files):
        root = tmp_path / name
        root.mkdir()
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text)
        return detect.main([str(root)]), capsys.readouterr().out

    got = [
        repo("spaced-package", {"package.json": '{\n  "scripts" : {\n    "test" : "jest"\n  }\n}\n'}),
        repo("object-before-test", {"package.json": '{"scripts":{"lint":{"cmd":"eslint"},"test":"jest"}}\n'}),
        repo("make-assignment", {"Makefile": "test := x\n"}),
        repo("nested-tests", {"tests/unit/test_foo.py": "import unittest\n"}),
    ]

    assert got == [
        (0, "npm test\n"),
        (3, ""),
        (0, "make test\n"),
        (3, ""),
    ]


def cli(run_cli, detect, *argv):
    return run_cli(detect, list(argv))


def test_cli_issue_body_first_test_command_beats_every_inference_printed_verbatim(tmp_path, run_cli, detect):
    repo = tmp_path / "issue-command"
    repo.mkdir()
    (repo / "package.json").write_text('{"scripts":{"test":"jest"}}\n')
    (repo / "Makefile").write_text("test:\n\techo hi\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: bin/docs-suite --only docs --strict\n\nTest command: make other-test\n")

    assert cli(run_cli, detect, "--issue", str(body), str(repo)) == (0, "bin/docs-suite --only docs --strict\n", "")


def test_cli_a_repo_matching_nothing_prints_nothing_and_exits_3(tmp_path, run_cli, detect):
    repo = tmp_path / "no-markers"
    (repo / "src").mkdir(parents=True)
    (repo / "README.md").write_text("# demo\n\nRun the test suite however you like.\n")
    (repo / "src" / "main.c").write_text("int main(void) { return 0; }\n")

    assert cli(run_cli, detect, str(repo)) == (3, "", "")


def test_cli_tier_and_issue_each_with_no_value_exit_2_with_empty_stdout(run_cli, detect):
    assert [cli(run_cli, detect, flag)[:2] for flag in ("--tier", "--issue")] == [(2, "")] * 2


def test_cli_tier_all_with_an_issue_command_equal_to_the_fast_tiers_prints_claude_mds_all_tests_command(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\nveri: all tests: `make test`\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make unit\n")

    fast = cli(run_cli, detect, "--tier", "fast", "--issue", str(body), str(repo))
    allt = cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo))

    assert (fast, allt) == ((0, "make unit\n", ""), (0, "make test\n", ""))


def test_cli_tier_all_without_an_all_tests_line_and_an_issue_command_equal_to_the_fast_tiers_prints_what_detection_finds(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\n")
    (repo / "Makefile").write_text("test:\n\techo hi\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make unit\n")

    fast = cli(run_cli, detect, "--tier", "fast", "--issue", str(body), str(repo))
    allt = cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo))

    assert (fast, allt) == ((0, "make unit\n", ""), (0, "make test\n", ""))


def test_cli_issue_2766_test_command_line_governs_the_full_tier_and_never_the_fast_tier(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\nveri: all tests: `make everything`\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make test\n")

    fast = cli(run_cli, detect, "--tier", "fast", "--issue", str(body), str(repo))
    allt = cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo))

    assert (fast, allt) == ((0, "make unit\n", ""), (0, "make test\n", ""))


def test_cli_issue_3038_tier_all_with_an_issue_command_that_is_the_all_tests_command_plus_a_tests_selector_prints_the_all_tests_command(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\nveri: all tests: `make test`\n")
    body = tmp_path / "body.md"
    body.write_text('## Notes\n\nTest command: make test TESTS="path/to/one_file.py"\n')

    assert cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo)) == (0, "make test\n", "")


def test_cli_issue_3038_tier_all_with_a_tests_selector_command_and_no_all_tests_line_prints_the_issues_command(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make test TESTS=foo\n")

    assert cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo)) == (0, "make test TESTS=foo\n", "")


def test_cli_tier_all_keeps_an_issue_command_that_extends_the_all_tests_command_without_a_tests_selector(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\nveri: all tests: `make test`\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make test PY_SELECT=slow\n")

    assert cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo)) == (0, "make test PY_SELECT=slow\n", "")


def test_cli_tier_one_test_file_prints_the_command_of_the_claude_md_one_test_file_line(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text('# notes\n\nveri: fast tests: `make unit`\nveri: one test file: `npm test -- "$1"`\n')

    assert cli(run_cli, detect, "--tier", "one test file", str(repo)) == (0, 'npm test -- "$1"\n', "")


def test_cli_tier_one_test_file_without_a_claude_md_line_exits_3_even_with_a_makefile_test_target(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\n")
    (repo / "Makefile").write_text("test:\n\ttrue\n")

    assert cli(run_cli, detect, "--tier", "one test file", str(repo)) == (3, "", "")


def test_cli_tier_one_test_file_on_the_veri_repository_root_prints_make_test_tests_dollar_1(tmp_path, run_cli, detect):
    (tmp_path / "CLAUDE.md").write_bytes((ROOT / "CLAUDE.md").read_bytes())

    assert cli(run_cli, detect, "--tier", "one test file", str(tmp_path)) == (0, 'make test TESTS="$1"\n', "")


def test_cli_tier_one_test_file_ignores_the_issues_test_command_and_exits_3_without_a_claude_md_line(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make evil\n")

    assert cli(run_cli, detect, "--tier", "one test file", "--issue", str(body), str(repo)) == (3, "", "")


def test_cli_tier_lint_prints_the_command_of_the_claude_md_lint_line_4122(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: all tests: `make test`\nveri: lint: `ruff check .`\n")

    assert cli(run_cli, detect, "--tier", "lint", str(repo)) == (0, "ruff check .\n", "")


def test_cli_tier_lint_without_a_claude_md_lint_line_exits_3_printing_nothing_whatever_else_the_repo_or_issue_declares_4122(
        tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\nveri: all tests: `make test`\n"
                                    "veri: one test file: `make test TESTS=\"$1\"`\nveri: lint tests: `make lint`\n")
    (repo / "Makefile").write_text("test:\n\ttrue\nlint:\n\ttrue\n")
    (repo / "package.json").write_text('{"scripts": {"test": "jest", "lint": "eslint ."}}\n')
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make lint\n")

    assert {
        "no issue": cli(run_cli, detect, "--tier", "lint", str(repo)),
        "with an issue": cli(run_cli, detect, "--tier", "lint", "--issue", str(body), str(repo)),
    } == {"no issue": (3, "", ""), "with an issue": (3, "", "")}


def test_cli_tier_branch_checks_prints_the_command_of_the_claude_md_branch_checks_line_6126(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: all tests: `make test`\n"
                                    "veri: branch checks: `make audits SELECT='-m tree_audit'`\n")

    assert cli(run_cli, detect, "--tier", "branch checks", str(repo)) == (0, "make audits SELECT='-m tree_audit'\n", "")


def test_cli_tier_branch_checks_without_a_claude_md_branch_checks_line_exits_3_printing_nothing_whatever_else_the_repo_or_issue_declares_6126(
        tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `make unit`\nveri: all tests: `make test`\n"
                                    "veri: one test file: `make test TESTS=\"$1\"`\nveri: lint: `make lint`\n")
    (repo / "Makefile").write_text("test:\n\ttrue\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: make audits\n")

    assert {
        "no issue": cli(run_cli, detect, "--tier", "branch checks", str(repo)),
        "with an issue": cli(run_cli, detect, "--tier", "branch checks", "--issue", str(body), str(repo)),
    } == {"no issue": (3, "", ""), "with an issue": (3, "", "")}


def test_cli_help_prints_a_usage_line_listing_the_lint_tier_4122(run_cli, detect):
    code, out, err = cli(run_cli, detect, "--help")

    assert (code, bool(re.search(r"--tier [^\]]*\|lint[|\]]", out)), err) == (0, True, "")


def test_cli_help_and_the_shim_header_usage_lines_list_the_branch_checks_tier_6126(run_cli, detect):
    code, out, err = cli(run_cli, detect, "--help")
    header = [line for line in (SCRIPTS / "detect-test-command.sh").read_text().splitlines()
              if line.startswith("# usage:")]
    listed = re.compile(r'--tier [^\]]*\|"branch checks"[|\]]')

    assert (code, err, {"module": bool(listed.search(out)), "shim header": bool(listed.search("\n".join(header)))}) == (
        0, "", {"module": True, "shim header": True})


def test_issue_4335_tier_quiet_test_files_prints_the_command_of_the_claude_md_quiet_line(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: all tests: `make test`\n"
                                    "veri: one test file: `make test TESTS=\"$1\"`\n"
                                    "veri: quiet test files: `bin/quiet-run --dots`\n")
    (repo / "Makefile").write_text("test:\n\ttrue\n")
    (repo / "pytest.ini").write_text("[pytest]\n")

    assert cli(run_cli, detect, "--tier", "quiet test files", str(repo)) == (0, "bin/quiet-run --dots\n", "")


def test_issue_4335_tier_quiet_test_files_without_a_quiet_line_proposes_quiet_pytest_for_a_pytest_configured_repo(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: all tests: `pytest`\n")
    (repo / "pyproject.toml").write_text("[project]\nname = \"x\"\n\n[tool.pytest.ini_options]\ntestpaths = [\"tests\"]\n")

    assert cli(run_cli, detect, "--tier", "quiet test files", str(repo)) == (0, "pytest -q --no-header -rf\n", "")


def test_issue_4335_tier_quiet_test_files_without_a_quiet_line_proposes_silent_jest_for_a_jest_package_json(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "package.json").write_text('{\n  "name": "x",\n  "scripts": {\n    "test": "jest --ci"\n  }\n}\n')

    assert cli(run_cli, detect, "--tier", "quiet test files", str(repo)) == (0, "npx jest --silent\n", "")


@pytest.mark.parametrize("name, text", [
    ("Makefile", "test:\n\ttrue\n"),
    ("package.json", '{\n  "scripts": {\n    "test": "mocha"\n  }\n}\n'),
    ("go.mod", "module example.com/x\n\ngo 1.22\n"),
])
def test_issue_4335_tier_quiet_test_files_exits_3_printing_nothing_for_a_runner_it_cannot_recognise(tmp_path, run_cli, detect, name, text):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: all tests: `make test`\n")
    (repo / name).write_text(text)

    assert cli(run_cli, detect, "--tier", "quiet test files", str(repo)) == (3, "", "")


def test_issue_4335_tier_quiet_test_files_never_answers_with_the_issues_test_command(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: quiet test files: `bin/quiet-run --dots`\n")
    (repo / "Makefile").write_text("test:\n\ttrue\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: bin/docs-suite --strict\n")

    assert cli(run_cli, detect, "--tier", "quiet test files", "--issue", str(body), str(repo)) == (0, "bin/quiet-run --dots\n", "")


def test_issue_4335_tier_quiet_test_files_exits_3_when_jest_runs_under_a_script_other_than_test(tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "package.json").write_text('{\n  "scripts": {\n    "test": "mocha",\n    "lint": "jest"\n  }\n}\n')

    assert cli(run_cli, detect, "--tier", "quiet test files", str(repo)) == (3, "", "")


def test_cli_each_tier_takes_its_command_from_veri_toml_then_claude_md_then_inference_and_no_tier_stays_as_today(
        tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "pytest.ini").write_text("")
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `bin/md-fast`\nveri: all tests: `bin/md-all`\n")
    toml = "[other]\nfast = 'bin/other-table'\n\n[commands]\nfast = \"bin/toml-fast -k \\\"unit\\\"\"  # comment\n"
    (repo / "veri.toml").write_text(toml)

    def answers(*tiers):
        return [cli(run_cli, detect, *(["--tier", tier] if tier else []), str(repo)) for tier in tiers]

    assert answers("fast", "all", "quiet test files", None) == [
        (0, 'bin/toml-fast -k "unit"\n', ""),
        (0, "bin/md-all\n", ""),
        (0, "pytest -q --no-header -rf\n", ""),
        (0, "pytest -q\n", ""),
    ]

    (repo / "veri.toml").write_text(toml + "all = 'bin/toml-all'\n")

    assert answers(None) == [(0, "pytest -q\n", "")]


def test_cli_veri_toml_gives_the_all_one_test_file_quiet_lint_and_branch_checks_tiers_ahead_of_claude_md_and_the_issue_still_leads_all(
        tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "CLAUDE.md").write_text("# notes\n\nveri: all tests: `bin/md-all`\nveri: one test file: `bin/md-one \"$1\"`\n"
                                    "veri: quiet test files: `bin/md-quiet`\nveri: lint: `bin/md-lint`\n"
                                    "veri: branch checks: `bin/md-branch`\n")
    (repo / "veri.toml").write_text("[commands]\nall = 'bin/toml-all'\none_file = 'bin/toml-one \"$1\"'\n"
                                    "quiet = 'bin/toml-quiet'\nlint = 'bin/toml-lint'\n"
                                    "branch_checks = 'bin/toml-branch'\n")
    body = tmp_path / "body.md"
    body.write_text("## Notes\n\nTest command: bin/issue-suite\n")
    tiers = ("all", "one test file", "quiet test files", "lint", "branch checks")

    got = {tier: cli(run_cli, detect, "--tier", tier, str(repo)) for tier in tiers}
    got["all, with an issue"] = cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo))

    assert got == {
        "all": (0, "bin/toml-all\n", ""),
        "one test file": (0, 'bin/toml-one "$1"\n', ""),
        "quiet test files": (0, "bin/toml-quiet\n", ""),
        "lint": (0, "bin/toml-lint\n", ""),
        "branch checks": (0, "bin/toml-branch\n", ""),
        "all, with an issue": (0, "bin/issue-suite\n", ""),
    }


def test_cli_tier_all_with_an_issue_command_that_is_veri_tomls_all_command_plus_a_tests_selector_prints_the_all_command(
        tmp_path, run_cli, detect):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "veri.toml").write_text("[commands]\nall = 'bin/toml-all'\n")
    body = tmp_path / "body.md"

    def answer(command):
        body.write_text("## Notes\n\nTest command: %s\n" % command)
        return cli(run_cli, detect, "--tier", "all", "--issue", str(body), str(repo))

    commands = ('bin/toml-all TESTS="path/to/one_file.py"', "bin/toml-all PY_SELECT=slow", "bin/other TESTS=foo")

    assert [answer(command) for command in commands] == [
        (0, "bin/toml-all\n", ""),
        (0, "bin/toml-all PY_SELECT=slow\n", ""),
        (0, "bin/other TESTS=foo\n", ""),
    ]
