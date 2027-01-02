"""In-process cases for the tunables and arguments veri/parallel_conductors.py validates before it launches."""
import importlib

import pytest

from parallel_conductors_support import _boundaries


@pytest.fixture
def parallel_conductors():
    return importlib.import_module("veri.parallel_conductors")


@pytest.mark.parametrize("env, refusal", [
    ({"VERI_CONDUCTOR_CTX_BUDGET": "-1", "VERI_PARALLEL": "0", "VERI_MAX_ISSUES": ""},
     "parallel-conductors: VERI_CONDUCTOR_CTX_BUDGET must be a whole number >= 0: '-1'"),
    ({"VERI_CONDUCTOR_CTX_BUDGET": "", "VERI_PARALLEL": "", "VERI_MAX_ISSUES": "x"},
     "parallel-conductors: VERI_PARALLEL must be a whole number >= 1: ''"),
    ({"VERI_PARALLEL": "0"}, "parallel-conductors: VERI_PARALLEL must be a whole number >= 1: '0'"),
    ({"VERI_PARALLEL": "two", "VERI_MAX_ISSUES": "0"},
     "parallel-conductors: VERI_PARALLEL must be a whole number >= 1: 'two'"),
    ({"VERI_CONDUCTOR_CTX_BUDGET": "007", "VERI_MAX_ISSUES": ""},
     "parallel-conductors: VERI_MAX_ISSUES must be a whole number >= 1: ''"),
    ({"VERI_PARALLEL": "007", "VERI_MAX_ISSUES": "0"},
     "parallel-conductors: VERI_MAX_ISSUES must be a whole number >= 1: '0'"),
    ({"VERI_CONDUCTOR_CTX_BUDGET": "0", "VERI_PARALLEL": "007", "VERI_MAX_ISSUES": "007",
      "VERI_RUN_TIMEOUT": "soon", "VERI_POLL": "often"}, None),
])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_tunables_are_validated_in_order_naming_only_the_first_bad_one_and_a_refusal_returns_2_before_the_listing_is_read(
        env, refusal, capsys, monkeypatch, tmp_path, parallel_conductors):
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    work.mkdir()
    monkeypatch.chdir(work)

    def on_launch(sup):
        raise AssertionError("nothing should launch when no labelled issue is open")

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None, solvable=(3, ""))

    code = parallel_conductors.main([])
    out, err = capsys.readouterr()

    if refusal is None:
        assert (code, err, out.splitlines()[-1:]) == (3, "", ["stopped: nothing solvable"])
    else:
        assert (code, out, err.splitlines()) == (2, "", [refusal])
        assert (work / ".tdd" / "parallel.exit").read_text() == "2\n"


@pytest.mark.parametrize("max_issues, launched, code", [
    ("010", [str(n) for n in range(1, 9)], 0),
    ("08", [], 3),
    ("09", [], 3),
], ids=["010-is-octal-8", "08-is-no-number", "09-is-no-number"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_veri_max_issues_with_a_leading_zero_is_read_as_bash_s_bare_arithmetic_reads_it(
        max_issues, launched, code, capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.setenv("VERI_PARALLEL", "20")
    monkeypatch.setenv("VERI_MAX_ISSUES", max_issues)
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    numbers = []

    def on_launch(sup):
        numbers.append(sup.args[-1])
        (work / ".tdd" / ("conductor-%s.log" % sup.args[-1])).write_bytes(b"")
        sup.exit(0)

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None,
                solvable=(0, "\n".join(str(n) for n in range(1, 13)) + "\n"))

    returned = parallel_conductors.main([])
    out, _ = capsys.readouterr()

    assert (numbers, [line for line in out.splitlines() if line.startswith("stopped: ")], returned) == (
        launched, ["stopped: VERI_MAX_ISSUES reached"], code)


def test_any_argument_list_but_none_or_the_single_continue_on_bail_is_exit_2_with_the_usage_line_alone_on_stderr_and_no_conductor_launched(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    work = tmp_path / "repo"
    work.mkdir()
    launched = []

    def on_launch(sup):
        launched.append(sup.args[-1])
        sup.exit(0)

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None)
    refused = [["--repo", "o/r", "--continue-on-bail"], ["--repo", "o/r"], ["--continue-on-bail", "--continue-on-bail"],
               ["--continue-on-bail", "x"], ["foo"], ["--continue-on-bail=1"], [""]]
    seen = []
    for argv in refused:
        code, out, err = run_cli(parallel_conductors, argv, env={"VERI_GH_JSON": str(gh)}, cwd=work)
        seen.append((argv, code, out, err, list(launched)))
    assert seen == [(argv, 2, "", parallel_conductors.USAGE + "\n", []) for argv in refused]


def test_a_bad_veri_parallel_veri_max_issues_or_veri_conductor_ctx_budget_is_exit_2_naming_it_and_the_value_with_no_conductor_launched(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    work = tmp_path / "repo"
    work.mkdir()
    launched = []

    def on_launch(sup):
        launched.append(sup.args)

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None)
    bad = [("VERI_PARALLEL", "0", 1), ("VERI_PARALLEL", "two", 1), ("VERI_PARALLEL", "", 1),
           ("VERI_MAX_ISSUES", "abc", 1), ("VERI_MAX_ISSUES", "0", 1), ("VERI_MAX_ISSUES", "-1", 1),
           ("VERI_MAX_ISSUES", "1.5", 1), ("VERI_MAX_ISSUES", "", 1),
           ("VERI_CONDUCTOR_CTX_BUDGET", "abc", 0), ("VERI_CONDUCTOR_CTX_BUDGET", "1.5", 0),
           ("VERI_CONDUCTOR_CTX_BUDGET", "-1", 0)]
    seen, applied = [], []
    for name, value, _floor in bad:
        for var in applied:
            monkeypatch.delenv(var, raising=False)
        applied.append(name)
        env = {"VERI_GH_JSON": str(gh), name: value}
        code, out, err = run_cli(parallel_conductors, [], env=env, cwd=work)
        seen.append((name, value, code, out, err.splitlines(), list(launched)))
    want = [(name, value, 2, "",
             ["parallel-conductors: %s must be a whole number >= %d: '%s'" % (name, floor, value)], [])
            for name, value, floor in bad]
    assert seen == want
