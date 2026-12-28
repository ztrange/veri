"""The guards conftest.py enforces, driven in-process through pytester with conftest as a plugin."""
import _io
import builtins
import io
import os
import pathlib
import posix
import subprocess

import pytest

import conftest
import small_case_guard

pytest_plugins = ["pytester"]


def test_the_no_test_runner_guard_fails_a_planted_case_that_starts_pytest_or_a_bash_suite_naming_the_case_and_command(pytester):
    pytester.makepyfile(test_planted="""
        import subprocess

        def test_starts_pytest():
            subprocess.run(["python3", "-m", "pytest", "inner_probe.py"])

        def test_starts_suite():
            subprocess.run(["bash", "skills/tdd/scripts/tests/inner.test.sh"])
    """)

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=2)
    output = result.stdout.str()
    assert "test_planted.py::test_starts_pytest starts pytest: python3 -m pytest inner_probe.py" in output
    assert "test_planted.py::test_starts_suite starts a bash suite: bash skills/tdd/scripts/tests/inner.test.sh" in output


def test_the_no_test_runner_guard_fails_a_planted_case_that_starts_git_with_dash_c_on_the_repository_or_from_the_module_directory_naming_the_case_and_path(pytester):
    repository = pathlib.Path(conftest.__file__).resolve().parents[5]
    module_directory = pathlib.Path(conftest.__file__).resolve().parents[3] / "veri"
    pytester.makepyfile(test_planted="""
        import subprocess

        def test_starts_git_with_dash_c():
            subprocess.run(["git", "-C", %r, "status"])

        def test_starts_git_from_the_module_directory():
            subprocess.run(["git", "status"], cwd=%r)
    """ % (str(repository), str(module_directory)))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=2)
    output = result.stdout.str()
    assert "test_planted.py::test_starts_git_with_dash_c starts git against the repository the tests live in: %s (git -C %s status)" % (repository, repository) in output
    assert "test_planted.py::test_starts_git_from_the_module_directory starts git against the repository the tests live in: %s (git status)" % module_directory in output


def test_the_directory_listing_guard_fails_a_planted_unmarked_case_that_lists_a_repository_directory_naming_the_case_while_a_tree_audit_mark_passes(pytester):
    repository = pathlib.Path(conftest.__file__).resolve().parents[5]
    pytester.makepyfile(test_planted="""
        import os
        import pytest

        def test_lists_unmarked():
            os.listdir(%r)

        @pytest.mark.tree_audit("the repository root")
        def test_lists_marked():
            os.listdir(%r)
    """ % (str(repository), str(repository)))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=1, passed=1)
    output = result.stdout.str()
    assert "test_planted.py::test_lists_unmarked lists the repository directory %s: mark it tree_audit" % repository in output
    assert "test_lists_marked lists" not in output


def test_the_push_backoff_guard_fails_a_planted_small_case_that_reaches_the_retry_backoff_without_veri_push_backoff_naming_the_case(pytester):
    pytester.makepyfile(test_planted="""
        import subprocess

        def test_waits_the_default_backoff(monkeypatch):
            import veri.push_branch as push_branch

            def fake_run(args, **kwargs):
                return subprocess.CompletedProcess(args, 1, stdout="boom\\n")

            monkeypatch.setattr(subprocess, "run", fake_run)
            push_branch.main([])
    """)

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=1)
    assert "test_planted.py::test_waits_the_default_backoff reached the push backoff without setting VERI_PUSH_BACKOFF" in result.stdout.str()


def test_the_small_case_guard_fails_a_planted_unmarked_case_that_starts_git_naming_the_case_before_any_process_starts_while_a_process_marked_case_is_not_refused(pytester, monkeypatch):
    started = []

    def record(self, args, *rest, **kwargs):
        started.append(list(args))

    monkeypatch.setattr(subprocess.Popen, "__init__", record)
    pytester.makepyfile(test_planted="""
        import subprocess
        import pytest

        def test_starts_git_unmarked():
            subprocess.Popen(["git", "--version"])

        @pytest.mark.process("git as a child")
        def test_starts_git_marked():
            subprocess.Popen(["git", "--version"])
    """)

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", "-rf", plugins=[conftest, small_case_guard])

    result.assert_outcomes(failed=1, passed=1)
    assert "FAILED test_planted.py::test_starts_git_unmarked - AssertionError: a small case started git" in result.stdout.str()
    assert started == [["git", "--version"]]


def test_the_permission_bits_guard_fails_a_planted_case_that_chmods_a_file_naming_the_file_and_line_and_a_reasonless_or_caseless_exemption_fails_the_run_while_a_good_one_passes(pytester, monkeypatch):
    source = (
        "import os\n"
        "\n"
        "def test_takes_bits(tmp_path):\n"
        "    victim = tmp_path / 'victim'\n"
        "    victim.write_text('x')\n"
        "    os.chmod(victim, 0o444)\n"
    )
    line = source.splitlines().index("    os.chmod(victim, 0o444)") + 1
    path = pytester.makepyfile(test_planted=source)

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=1)
    output = result.stdout.str()
    assert "test_planted.py::test_takes_bits takes permission bits off" in output
    assert "victim with chmod at %s:%d" % (path, line) in output

    exempt = "test_planted.py::test_takes_bits"
    monkeypatch.setitem(conftest.PERMISSION_BITS_EXEMPT, exempt, "")
    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])
    assert "permission-bits exemption table: %s: exemption carries no reason" % exempt in result.stderr.str()

    monkeypatch.setitem(conftest.PERMISSION_BITS_EXEMPT, exempt, "the case plants the chmod")
    monkeypatch.setitem(conftest.PERMISSION_BITS_EXEMPT, "test_planted.py::test_gone", "names nothing")
    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])
    assert "test_planted.py::test_gone: exemption names no existing case" in result.stderr.str()

    monkeypatch.delitem(conftest.PERMISSION_BITS_EXEMPT, "test_planted.py::test_gone")
    monkeypatch.setattr(os, "chmod", lambda *args, **kwargs: None)
    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])
    result.assert_outcomes(passed=1)


def test_the_system_location_guard_fails_planted_cases_that_read_mkdir_or_create_a_system_location_naming_the_file_and_line_while_tmp_and_tempfile_cases_pass_and_a_reasonless_exemption_fails_the_run(pytester, monkeypatch, tmp_path):
    inherited = tmp_path / "inherited"
    inherited.mkdir()
    monkeypatch.setenv("TMPDIR", str(inherited))
    monkeypatch.setattr(conftest.tempfile, "tempdir", str(inherited))
    monkeypatch.setattr(builtins, "open", _io.open)
    monkeypatch.setattr(io, "open", _io.open)
    monkeypatch.setattr(os, "open", posix.open)
    monkeypatch.setattr(os, "mkdir", posix.mkdir)
    calls = {
        "reads": "open('/etc/veri-planted').read()",
        "mkdirs": "os.mkdir('/veri-planted')",
        "creates": "os.open('/etc/veri-planted', os.O_CREAT | os.O_WRONLY)",
        "reads_through_pathlib": "pathlib.Path('/etc/veri-planted').read_text()",
        "mkdirs_through_pathlib": "pathlib.Path('/veri-planted').mkdir()",
    }
    source = "import os\nimport pathlib\nimport tempfile\n\n"
    for name, call in calls.items():
        source += "def test_%s():\n    %s\n\n" % (name, call)
    source += (
        "def test_mkdirs_tmp_itself():\n"
        "    pathlib.Path('/tmp').mkdir(exist_ok=True)\n"
        "\n"
        "def test_creates_and_removes_a_directory_under_tmp():\n"
        "    planted = pathlib.Path('/tmp/veri-planted-%d' % os.getpid())\n"
        "    planted.mkdir()\n"
        "    planted.rmdir()\n"
        "\n"
        "def test_opens_a_tempfile():\n"
        "    with tempfile.TemporaryFile() as handle:\n"
        "        handle.write(b'x')\n"
    )
    lines = source.splitlines()
    path = pytester.makepyfile(test_planted=source)

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=len(calls), passed=3)
    output = result.stdout.str()
    for name, call in calls.items():
        line = lines.index("    " + call) + 1
        assert "the system location" in output
        assert "at %s:%d" % (path, line) in output
        assert "test_planted.py::test_%s " % name in output

    exempt = "test_planted.py::test_reads"
    monkeypatch.setitem(conftest.SYSTEM_LOCATION_EXEMPT, exempt, "")
    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])
    assert "system-location exemption table: %s: exemption carries no reason" % exempt in result.stderr.str()


def test_a_reasonless_starts_pytest_or_starts_git_exemption_and_a_whole_file_starts_git_exemption_with_the_runs_git_with_no_cwd_reason_fail_the_run_naming_the_entry_while_a_case_level_one_and_a_whole_file_one_with_another_reason_pass(pytester, monkeypatch):
    pytester.makepyfile(test_planted="def test_plain():\n    pass\n")

    def run():
        return pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    monkeypatch.setitem(conftest.STARTS_PYTEST_EXEMPT, "test_planted.py::test_plain", "")
    assert "starts-pytest exemption table: test_planted.py::test_plain: exemption carries no reason" in run().stderr.str()
    monkeypatch.delitem(conftest.STARTS_PYTEST_EXEMPT, "test_planted.py::test_plain")

    monkeypatch.setitem(conftest.STARTS_GIT_IN_REPOSITORY_EXEMPT, "test_planted.py::test_plain", "")
    assert "starts-git exemption table: test_planted.py::test_plain: exemption carries no reason" in run().stderr.str()
    monkeypatch.delitem(conftest.STARTS_GIT_IN_REPOSITORY_EXEMPT, "test_planted.py::test_plain")

    monkeypatch.setitem(conftest.STARTS_GIT_IN_REPOSITORY_EXEMPT, "test_planted.py", conftest.RUNS_GIT_WITH_NO_CWD)
    assert "starts-git exemption table: test_planted.py: whole-file exemption with the runs-git-with-no-cwd reason" in run().stderr.str()

    monkeypatch.setitem(conftest.STARTS_GIT_IN_REPOSITORY_EXEMPT, "test_planted.py", "the whole file reads the repository's HEAD")
    monkeypatch.setitem(conftest.STARTS_GIT_IN_REPOSITORY_EXEMPT, "test_planted.py::test_plain", conftest.RUNS_GIT_WITH_NO_CWD)
    run().assert_outcomes(passed=1)


def test_the_system_location_guard_refuses_the_same_path_shapes_whatever_their_spelling_and_lets_the_lookalikes_through(pytester):
    refused = {
        "str_under_etc": "'/etc/veri-absent'",
        "one_component_below_root": "'/veri-absent'",
        "bytes_under_etc": "b'/etc/veri-absent'",
        "dot_dot_into_etc": "'/tmp/../etc/veri-absent'",
        "trailing_slash": "'/etc/'",
        "double_leading_slash_etc": "'//etc/veri-absent'",
        "double_leading_slash_tmp_itself": "'//tmp'",
        "pathlike_under_root": "pathlib.Path('/etc/veri-absent')",
        "dot_dot_out_of_tmp": "'/tmp/../root/veri-absent'",
    }
    allowed = {
        "tmp_child": "'/tmp/veri-absent'",
        "dot_dot_into_tmp": "'/etc/../tmp/veri-absent'",
        "tmp_lookalike_child": "'/tmpx/veri-absent'",
        "etc_lookalike_child": "'/etcetera/veri-absent'",
        "var_child": "'/var/veri-absent/x'",
        "root_itself": "'/'",
        "relative": "'veri-absent'",
        "double_leading_slash_tmp_child": "'//tmp/veri-absent'",
        "tempdir_child": "os.path.join(tempfile.gettempdir(), 'veri-absent')",
        "file_descriptor": "os.dup(0)",
    }
    source = "import os\nimport pathlib\nimport tempfile\n\n"
    for name, shape in {**refused, **allowed}.items():
        source += "def test_%s():\n    try:\n        open(%s).close()\n    except OSError:\n        pass\n\n" % (name, shape)
    pytester.makepyfile(test_planted=source)

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", "-rA", plugins=[conftest])

    result.assert_outcomes(failed=len(refused), passed=len(allowed))
    output = result.stdout.str()
    for name, path in {
        "str_under_etc": "/etc/veri-absent",
        "one_component_below_root": "/veri-absent",
        "bytes_under_etc": "/etc/veri-absent",
        "dot_dot_into_etc": "/tmp/../etc/veri-absent",
        "trailing_slash": "/etc/",
        "double_leading_slash_etc": "//etc/veri-absent",
        "double_leading_slash_tmp_itself": "//tmp",
        "pathlike_under_root": "/etc/veri-absent",
        "dot_dot_out_of_tmp": "/tmp/../root/veri-absent",
    }.items():
        assert "test_planted.py::test_%s opens the system location %s at " % (name, path) in output
    for name in allowed:
        assert "PASSED test_planted.py::test_%s" % name in output


def test_the_guards_survive_a_faked_subprocess_run_and_ignore_a_suite_path_passed_to_echo_and_name_the_system_locations_root_root_and_proc_and_a_pathlib_open_read(pytester):
    repository = pathlib.Path(conftest.__file__).resolve().parents[5]
    module_directory = pathlib.Path(conftest.__file__).resolve().parents[3] / "veri"
    pytester.makepyfile(test_planted="""
        import os
        import pathlib
        import subprocess

        def fake(args, **kwargs):
            return subprocess.CompletedProcess(args, 0, '', '')

        def test_git_from_the_module_directory_with_run_faked(monkeypatch):
            monkeypatch.setattr(subprocess, 'run', fake)
            subprocess.run(['git', 'worktree', 'list'], cwd=%r)

        def test_git_with_no_cwd_with_run_faked(monkeypatch):
            monkeypatch.setattr(subprocess, 'run', fake)
            monkeypatch.chdir(%r)
            subprocess.run(['git', 'rev-parse', '--show-toplevel'])

        def test_git_with_no_cwd_with_run_faked_by_its_dotted_string(monkeypatch):
            monkeypatch.setattr('subprocess.run', fake)
            monkeypatch.chdir(%r)
            subprocess.run(['git', 'rev-parse', '--show-toplevel'])

        def test_echo_carries_a_suite_path(monkeypatch):
            monkeypatch.setattr(subprocess, 'run', fake)
            subprocess.run(['echo', 'tests/nested.test.sh', 'tests/py/test_x.py::test_y', 'pytest_leg.py'])

        def test_reads_root():
            open('/.veri-probe-absent').read()

        def test_reads_root_home():
            open('/root/.profile').read()

        def test_reads_proc():
            open('/proc/self/status').read()

        def test_reads_through_pathlib_open():
            pathlib.Path('/etc/hosts').open().read()
    """ % (str(module_directory), str(repository), str(repository)))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=7, passed=1)
    output = result.stdout.str()
    for name, directory, command in (
        ("test_git_from_the_module_directory_with_run_faked", module_directory, "git worktree list"),
        ("test_git_with_no_cwd_with_run_faked", repository, "git rev-parse --show-toplevel"),
        ("test_git_with_no_cwd_with_run_faked_by_its_dotted_string", repository, "git rev-parse --show-toplevel"),
    ):
        assert "test_planted.py::%s starts git against the repository the tests live in: %s (%s)" % (name, directory, command) in output
    assert "test_planted.py::test_echo_carries_a_suite_path" not in output.replace("PASSED", "")
    for location in ("/.veri-probe-absent", "/root/.profile", "/proc/self/status", "/etc/hosts"):
        assert "opens the system location %s at " % location in output


def test_2100_every_case_runs_with_veri_pytest_legs_pointing_into_its_own_tmp_path_so_a_leg_it_starts_never_registers_in_the_machines_real_registry(tmp_path):
    legs = pathlib.Path(os.environ.get("VERI_PYTEST_LEGS", ""))
    assert legs.is_absolute() and legs.parent == tmp_path, legs


def test_2198_live_conductor_fails_at_setup_when_the_pid_file_attribute_it_patches_does_not_exist(monkeypatch, tmp_path):
    import importlib

    import pytest

    monkeypatch.delattr(importlib.import_module("pid_file"), "ps_field")

    with pytest.raises(AttributeError, match="ps_field"):
        conftest.live_conductor(monkeypatch, tmp_path, 2198)


def test_2246_the_inherited_tmpdir_guard_fails_planted_cases_that_create_in_it_through_mkdir_open_or_os_open_naming_the_path_while_a_case_writing_under_its_own_tmpdir_passes(pytester, monkeypatch, tmp_path):
    inherited = tmp_path / "inherited"
    inherited.mkdir()
    monkeypatch.setenv("TMPDIR", str(inherited))
    monkeypatch.setattr(conftest.tempfile, "tempdir", str(inherited))
    pytester.makepyfile(test_planted="""
        import os
        import pathlib

        INHERITED = pathlib.Path(%r)

        def test_leaks_through_mkdir():
            (INHERITED / "leak-mkdir").mkdir()

        def test_leaks_through_open():
            with open(INHERITED / "leak-open", "w") as handle:
                handle.write("x")

        def test_leaks_through_os_open():
            os.close(os.open(str(INHERITED / "leak-os-open"), os.O_CREAT | os.O_WRONLY))

        def test_writes_under_its_own_tmpdir():
            assert pathlib.Path(os.environ["TMPDIR"]) != INHERITED
            made = pathlib.Path(os.environ["TMPDIR"]) / "fine"
            made.mkdir()
            made.rmdir()
    """ % str(inherited))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=3, passed=1)
    output = result.stdout.str()
    for leak in ("leak-mkdir", "leak-open", "leak-os-open"):
        assert "the inherited TMPDIR" in output
        assert str(inherited / leak) in output


def test_the_inherited_tmpdir_guard_still_fails_creation_outside_a_checkout_that_sits_under_it_naming_the_path_issue_6551(pytester, monkeypatch, tmp_path):
    inherited = tmp_path / "inherited"
    checkout = inherited / "checkout"
    checkout.mkdir(parents=True)
    monkeypatch.setenv("TMPDIR", str(inherited))
    monkeypatch.setattr(conftest.tempfile, "tempdir", str(inherited))
    monkeypatch.setattr(conftest, "ROOT", checkout)
    monkeypatch.setattr(conftest, "ROOT_NAME", str(checkout))
    pytester.makepyfile(test_planted="""
        import os
        import pathlib

        INHERITED = pathlib.Path(%r)

        def test_leaks_through_mkdir():
            (INHERITED / "checkout-sibling-mkdir").mkdir()

        def test_leaks_through_open():
            with open(INHERITED / "leak-open", "w") as handle:
                handle.write("x")

        def test_leaks_through_os_open():
            os.close(os.open(str(INHERITED / "checkout-sibling-os-open"), os.O_CREAT | os.O_WRONLY))
    """ % str(inherited))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=3)
    output = result.stdout.str()
    assert "the inherited TMPDIR" in output
    for leak in ("checkout-sibling-mkdir", "leak-open", "checkout-sibling-os-open"):
        assert str(inherited / leak) in output


def test_the_inherited_tmpdir_guard_still_fails_creation_in_it_when_it_sits_inside_the_checkout_naming_the_path_issue_6551(pytester, monkeypatch, tmp_path):
    checkout = tmp_path / "checkout"
    inherited = checkout / "inherited"
    inherited.mkdir(parents=True)
    monkeypatch.setenv("TMPDIR", str(inherited))
    monkeypatch.setattr(conftest.tempfile, "tempdir", str(inherited))
    monkeypatch.setattr(conftest, "ROOT", checkout)
    monkeypatch.setattr(conftest, "ROOT_NAME", str(checkout))
    pytester.makepyfile(test_planted="""
        import os
        import pathlib

        INHERITED = pathlib.Path(%r)

        def test_leaks_through_mkdir():
            (INHERITED / "leak-mkdir").mkdir()

        def test_leaks_through_open():
            with open(INHERITED / "leak-open", "w") as handle:
                handle.write("x")

        def test_leaks_through_os_open():
            os.close(os.open(str(INHERITED / "leak-os-open"), os.O_CREAT | os.O_WRONLY))
    """ % str(inherited))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(failed=3)
    output = result.stdout.str()
    assert "the inherited TMPDIR" in output
    for leak in ("leak-mkdir", "leak-open", "leak-os-open"):
        assert str(inherited / leak) in output


def test_the_inherited_tmpdir_guard_lets_a_test_file_open_a_file_of_a_checkout_that_sits_under_it_through_open_or_os_open_issue_6551(pytester, monkeypatch, tmp_path):
    inherited = tmp_path / "inherited"
    checkout = inherited / "checkout"
    checkout.mkdir(parents=True)
    (checkout / "tracked").write_text("x")
    monkeypatch.setenv("TMPDIR", str(inherited))
    monkeypatch.setattr(conftest.tempfile, "tempdir", str(inherited))
    monkeypatch.setattr(conftest, "ROOT", checkout)
    monkeypatch.setattr(conftest, "ROOT_NAME", str(checkout))
    pytester.makepyfile(test_planted="""
        import os

        TRACKED = %r

        def test_reads_through_open():
            with open(TRACKED) as handle:
                assert handle.read() == "x"

        def test_reads_through_os_open():
            os.close(os.open(TRACKED, os.O_RDONLY))
    """ % str(checkout / "tracked"))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(passed=2)


def test_the_inherited_tmpdir_guard_lets_a_module_that_is_not_a_test_file_create_in_it_through_mkdir_open_or_os_open(pytester, monkeypatch, tmp_path):
    inherited = tmp_path / "inherited"
    inherited.mkdir()
    monkeypatch.setenv("TMPDIR", str(inherited))
    monkeypatch.setattr(conftest.tempfile, "tempdir", str(inherited))
    pytester.makepyfile(planted_helper="""
        import os

        def leak(inherited):
            os.mkdir(os.path.join(inherited, "leak-mkdir"))
            with open(os.path.join(inherited, "leak-open"), "w") as handle:
                handle.write("x")
            os.close(os.open(os.path.join(inherited, "leak-os-open"), os.O_CREAT | os.O_WRONLY))
    """)
    pytester.makepyfile(test_planted="""
        import planted_helper

        def test_a_helper_leaks():
            planted_helper.leak(%r)
    """ % str(inherited))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(passed=1)
    assert sorted(path.name for path in inherited.iterdir()) == ["leak-mkdir", "leak-open", "leak-os-open"]


def test_the_real_pycache_guard_fails_a_planted_case_that_adds_changes_or_removes_a_file_in_veri_pycache_while_a_case_leaving_it_alone_passes_issue_3002(pytester, monkeypatch, tmp_path):
    scripts = tmp_path / "scripts"
    cache = scripts / "veri" / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "kept.pyc").write_bytes(b"kept")
    (cache / "doomed.pyc").write_bytes(b"doomed")
    monkeypatch.setattr(conftest, "SCRIPTS", scripts)
    pytester.makepyfile(test_planted="""
        import pathlib

        def cache():
            return pathlib.Path(%r)

        def test_adds():
            (cache() / "added.pyc").write_bytes(b"x")

        def test_changes():
            (cache() / "kept.pyc").write_bytes(b"changed")

        def test_removes():
            (cache() / "doomed.pyc").unlink()

        def test_leaves_alone():
            assert cache().is_dir()
    """ % str(cache))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", "-k", "adds or changes or removes", plugins=[conftest])
    result.assert_outcomes(failed=3)
    result.stdout.fnmatch_lines([
        "*_ test_adds _*",
        "E * AssertionError: the case left * changed: __pycache__/added.pyc",
        "*_ test_changes _*",
        "E * AssertionError: the case left * changed: __pycache__/kept.pyc",
        "*_ test_removes _*",
        "E * AssertionError: the case left * changed: __pycache__/doomed.pyc",
    ])

    for name in ("added.pyc",):
        (cache / name).unlink(missing_ok=True)
    (cache / "kept.pyc").write_bytes(b"kept")
    (cache / "doomed.pyc").write_bytes(b"doomed")
    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", "-k", "leaves_alone", plugins=[conftest])
    result.assert_outcomes(passed=1)


@pytest.mark.parametrize("racy_window", [conftest.RACY_NS, 0], ids=["racy-bytes", "stat-fingerprint-only"])
def test_the_real_pycache_guard_fails_a_same_size_rewrite_of_a_veri_pycache_file_that_restores_its_mtime_issue_3002(pytester, monkeypatch, tmp_path, racy_window):
    scripts = tmp_path / "scripts"
    cache = scripts / "veri" / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "kept.pyc").write_bytes(b"AAAA")
    monkeypatch.setattr(conftest, "SCRIPTS", scripts)
    monkeypatch.setattr(conftest, "RACY_NS", racy_window)
    pytester.makepyfile(test_planted="""
        import os
        import pathlib

        def test_rewrites_same_size_keeping_mtime():
            path = pathlib.Path(%r) / "kept.pyc"
            seen = path.stat()
            path.write_bytes(b"BBBB")
            os.utime(path, ns=(seen.st_atime_ns, seen.st_mtime_ns))
    """ % str(cache))

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*the case left * changed: __pycache__/kept.pyc*"])


def test_a_process_cases_supervisor_polls_at_a_sub_second_interval_whether_the_case_inherits_the_environment_or_builds_its_own_unless_the_case_sets_veri_poll(pytester, monkeypatch):
    started = []

    def record(self, args, *rest, **kwargs):
        started.append((list(args), kwargs.get("env")))

    monkeypatch.setattr(subprocess.Popen, "__init__", record)
    pytester.makepyfile(test_planted="""
        import os
        import subprocess
        import pytest

        @pytest.mark.process("a child")
        def test_inherits():
            assert float(os.environ["VERI_POLL"]) < 1
            subprocess.Popen(["true"])

        @pytest.mark.process("a child")
        def test_builds_its_own():
            subprocess.Popen(["true-own"], env={"PATH": "/bin"})

        @pytest.mark.process("a child")
        def test_sets_its_own():
            subprocess.Popen(["true-set"], env={"PATH": "/bin", "VERI_POLL": "1"})

        @pytest.mark.process("a child")
        def test_clears_it(monkeypatch):
            monkeypatch.delenv("VERI_POLL", raising=False)
            subprocess.Popen(["true-clear"], env={"PATH": "/bin"})
            subprocess.Popen(["true-clear-inherited"])
    """)

    result = pytester.runpytest_inprocess("-p", "no:cacheprovider", plugins=[conftest])

    result.assert_outcomes(passed=4)
    envs = {args[0]: env for args, env in started}
    assert envs["true-clear"] == {"PATH": "/bin"} and envs["true-clear-inherited"] is None
    assert float(envs["true-own"]["VERI_POLL"]) < 1 and envs["true-own"]["PATH"] == "/bin"
    assert envs["true-set"]["VERI_POLL"] == "1"
