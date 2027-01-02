"""In-process cases for veri/revise.py: what holds for every phase, and an OUTCOME: IMPOSSIBLE line (#4435)."""
import pytest
from revise_support import RED_REPORT, STEP, Fake, _diff_files, _red, _refactor, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


WHY = "OUTCOME: IMPOSSIBLE — the step asks for two behaviours"


def _phase(revise, phase):
    """The files a REJECT of <phase> leaves; the fixture's keyword arguments for its call."""
    if phase == "red":
        _red(revise)
    elif phase == "refactor":
        _refactor(revise)
    elif phase == "diff":
        _diff_files(revise)
        return {"missing": ("red-half",)}
    return {}


@pytest.mark.parametrize("phase", ["red", "green", "refactor", "diff"])
@pytest.mark.parametrize("line", ["OUTCOME: IMPOSSIBLE", WHY])
def test_4435_both_forms_of_outcome_impossible_the_revise_prompts_ask_for_stop_every_phase_exit_1(revise, phase, line):
    """`OUTCOME: REWRITTEN | IMPOSSIBLE — <why>` (develop-revise.md, develop-revise-diff.md) is routed, as is the bare
    `OUTCOME: IMPOSSIBLE` develop-revise.md asks for with a MISSING_TEST: line: neither is another attempt."""
    kw = _phase(revise, phase)
    report = (RED_REPORT if phase == "red" else "OUTCOME: REWRITTEN\n") + line + "\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", phase), **kw)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 " + line), err
    assert fake.launched() == ["revise-%s-1" % phase]


@pytest.mark.parametrize("line", ["OUTCOME: IMPOSSIBLE—no spaces round the dash", "OUTCOME: IMPOSSIBLEX",
                                  "OUTCOME: REWRITTEN — IMPOSSIBLE was not the answer"])
def test_4435_an_outcome_line_of_neither_form_routes_nothing(revise, line):
    """The match is the prompts' two forms exactly, no looser."""
    code, out, err, fake = revise(fake=Fake(report="OUTCOME: REWRITTEN\n" + line + "\n"))

    assert not out.splitlines()[-1].startswith("stopped at 3"), out
    assert "verdict-green" in fake.launched()


def test_4435_an_outcome_impossible_line_with_no_dash_routes_nothing(revise):
    code, out, err, fake = revise(fake=Fake(report="OUTCOME: REWRITTEN\nOUTCOME: IMPOSSIBLE foo\n"))

    assert not out.splitlines()[-1].startswith("stopped at 3"), out
    assert "verdict-green" in fake.launched()


@pytest.mark.parametrize("phase", ["red", "green", "refactor"])
def test_4500_with_no_veri_issue_exported_it_builds_the_revise_prompt_with_the_runs_issue_and_step_and_launches(
        revise, phase):
    """build-develop-prompt.sh refuses a revise prompt without VERI_ISSUE, so revise.sh hands it VERI_ISSUE=<n> and
    VERI_STEP, as its leaf launch does, rather than relying on the caller's environment."""
    _phase(revise, phase)
    report = RED_REPORT if phase == "red" else "OUTCOME: REWRITTEN\n"
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "revise-%s-1" % phase): (3, "")}, report=report),
                                  argv=("12", phase))

    env = fake.call("build-develop-prompt.sh")[3] or {}
    assert (env.get("VERI_ISSUE"), env.get("VERI_STEP")) == ("12", STEP)
    assert fake.launched() == ["revise-%s-1" % phase]
    assert code == 3, err


def test_4860_red_refactor_and_diff_re_verifies_run_no_tier_through_timed_test_run(revise):
    _red(revise)
    red = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT), argv=("12", "red"),
                 missing=("red-half",))[3]
    _refactor(revise)
    refactor = revise(argv=("12", "refactor"))[3]
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    diff = revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "verdict-diff"): (3, "")})[3]

    assert [fake.launched()[-1] for fake in (red, refactor, diff)] == ["verdict-red", "verdict-refactor",
                                                                     "verdict-diff"]
    assert [name for fake in (red, refactor, diff) for name in fake.names()
            if name in ("timed-test-run.sh", "affected-suites.sh")] == []
