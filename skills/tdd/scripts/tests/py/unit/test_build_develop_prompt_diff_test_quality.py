"""A `⟦test-quality⟧` step's develop-diff and revise-diff prompts carry the test-quality fragment, no other step's do (#4120)."""
import importlib

import pytest

from conftest import SCRIPTS

FRAGMENT = (SCRIPTS / "prompts" / "_develop-diff-test-quality.md").read_bytes().rstrip(b"\n")
MARKED = "fix tests/test_a.py::test_b, weak-assertion ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧"
PLAIN = "drop the dead helper ⟦diff-checked⟧ ⟦criterion 2⟧"


@pytest.fixture
def bdp():
    return importlib.import_module("veri.build_develop_prompt")


def render(bdp, tmp_path, argv):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    parsed = bdp.arguments([str(spec) if arg == "<spec>" else arg for arg in argv])
    step = parsed.args[1]
    return bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False))


def test_the_diff_prompt_carries_the_fragment_for_a_test_quality_step_only(bdp, tmp_path, monkeypatch):
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the flip stayed green\n")
    monkeypatch.setenv("VERI_ISSUE", "7")

    carried = [FRAGMENT in render(bdp, tmp_path, argv) for argv in (
        ["diff", "<spec>", MARKED, "make test", "make unit"],
        ["diff", "<spec>", PLAIN, "make test", "make unit"],
        ["revise", "diff", "<spec>", MARKED, "make test", str(reason), "make unit"],
        ["revise", "diff", "<spec>", PLAIN, "make test", str(reason), "make unit"],
    )]

    assert carried == [True, False, True, False]


def test_the_diff_prompt_carries_the_redundant_fragment_for_a_redundant_case_step_only(bdp, tmp_path):
    fragment = (SCRIPTS / "prompts" / "_develop-diff-redundant.md").read_bytes().rstrip(b"\n")
    redundant = "delete tests/test_a.py::test_b, kept tests/test_a.py::test_c ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧"

    carried = [fragment in render(bdp, tmp_path, ["diff", "<spec>", step, "make test", "make unit"])
               for step in (redundant, MARKED, PLAIN)]

    assert carried == [True, False, False]


def test_6574_the_diff_prompt_carries_the_retire_pins_fragment_for_a_retire_pins_step_only(bdp, tmp_path, monkeypatch):
    path = SCRIPTS / "prompts" / "_develop-diff-retire-pins.md"
    fragment = path.read_bytes().rstrip(b"\n") if path.exists() else None
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"a break of the caller went unnoticed\n")
    monkeypatch.setenv("VERI_ISSUE", "7")
    retire = "delete the pins of `read` ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 3⟧"

    carried = [fragment is not None and fragment in render(bdp, tmp_path, argv) for step in (retire, MARKED, PLAIN)
               for argv in (["diff", "<spec>", step, "make test", "make unit"],
                            ["revise", "diff", "<spec>", step, "make test", str(reason), "make unit"])]

    assert carried == [True, True, False, False, False, False]


def test_6660_the_diff_prompt_carries_the_extra_code_fragment_for_an_extra_code_step_only(bdp, tmp_path, monkeypatch):
    path = SCRIPTS / "prompts" / "_develop-diff-extra-code.md"
    fragment = path.read_bytes().rstrip(b"\n") if path.exists() else None
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "7")
    extra = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    reasoned = "fix what verify-branch rejected: a cam sticks ⟦diff-checked⟧ ⟦branch-repair⟧"
    unmarked = extra.replace(" ⟦branch-repair⟧", "")

    carried = [fragment is not None and fragment in render(bdp, tmp_path, argv)
               for step in (extra, reasoned, unmarked, PLAIN)
               for argv in (["diff", "<spec>", step, "make test", "make unit"],
                            ["revise", "diff", "<spec>", step, "make test", str(reason), "make unit"])]

    assert carried == [True, True, False, False, False, False, False, False]


def test_6715_the_extra_code_prompt_lists_the_ledgers_removed_behaviours_without_their_reasons(bdp, tmp_path, monkeypatch):
    fragment = (SCRIPTS / "prompts" / "_develop-diff-extra-code.md").read_bytes().rstrip(b"\n")
    extra_code = importlib.import_module("veri.extra_code")
    removed = ["a cam lifts", "the gauge reads psi | bar"]
    needed = "a sluice opens"
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] %s\n\n## Extra code this run removed\n\n"
        "- %s | QUOIN asks for it nowhere\n- %s | TENON is unnamed | MORTISE too\n"
        % (extra_code.step([*removed, needed]), *removed))
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "12")
    step = extra_code.step(["a spring recoils"])

    seen = []
    for argv in (["diff", str(spec), step, "make test", "make unit"],
                 ["revise", "diff", str(spec), step, "make test", str(reason), "make unit"]):
        parsed = bdp.arguments(argv)
        text = bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False))
        after = text.partition(fragment)[2]
        seen.append(([behaviour.encode() in after for behaviour in [*removed, needed]],
                     [word for word in (b"QUOIN", b"TENON", b"MORTISE") if word in text]))

    assert seen == [([True, True, False], []), ([True, True, False], [])]


@pytest.mark.parametrize(("behaviours", "closed", "section"), [
    (["a spring recoils"], None, ""),
    (["a spring recoils"], ["a cam lifts"], ""),
    (None, ["a cam lifts"], "\n## Extra code this run removed\n\n- a cam lifts | nothing asks for it\n"),
], ids=["extra-code-no-section", "extra-code-all-needed", "other-step-with-section"])
def test_6715_the_diff_prompt_lists_no_removed_behaviour_and_is_the_same_as_with_no_ledger(
        bdp, tmp_path, monkeypatch, behaviours, closed, section):
    extra_code = importlib.import_module("veri.extra_code")
    step = extra_code.step(behaviours) if behaviours else PLAIN
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "12")
    argvs = (["diff", str(spec), step, "make test", "make unit"],
             ["revise", "diff", str(spec), step, "make test", str(reason), "make unit"])
    ledger = tmp_path / "issue-12.md"
    done = "- [x] %s\n" % extra_code.step(closed) if closed else ""
    ledger.write_text("# Plan for #12\n\n%s- [ ] %s\n%s" % (done, step, section))

    def prompts():
        rendered = []
        for argv in argvs:
            parsed = bdp.arguments(argv)
            rendered.append(bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False)))
        return rendered

    with_ledger = prompts()
    ledger.unlink()
    without_ledger = prompts()

    assert with_ledger == without_ledger


def test_6715_an_extra_code_prompt_with_no_removed_behaviour_has_nothing_added_after_its_fragment(
        bdp, tmp_path, monkeypatch, run_cli):
    extra_code = importlib.import_module("veri.extra_code")
    bvp = importlib.import_module("veri.build_verify_prompt")
    step = extra_code.step(["a spring recoils"])
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.chdir(tmp_path)

    def prompts():
        rendered = []
        for argv in (["diff", str(spec), step, "make test", "make unit"],
                     ["revise", "diff", str(spec), step, "make test", str(reason), "make unit"]):
            parsed = bdp.arguments(argv)
            rendered.append(bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False)))
        code, out, err = run_cli(bvp, ["--step", step, "--fast-cmd", "make unit", "--branch-base", "0123abc",
                                       "diff", str(spec), "4567def"])
        assert code == 0, err
        return rendered + [out.encode()]

    fragments = [(SCRIPTS / "prompts" / name).read_bytes().rstrip(b"\n")
                 for name in ["_develop-diff-extra-code.md"] * 2 + ["_verify-diff-extra-code.md"]]
    seen = []
    for plan in (None, "# Plan for #12\n\n- [ ] %s\n" % step):
        if plan:
            (tmp_path / "issue-12.md").write_text(plan)
        for fragment, prompt in zip(fragments, prompts(), strict=True):
            after = prompt.partition(fragment)[2].lstrip(b"\n").split(b"\n")[0]
            last = prompt.rstrip(b"\n").rsplit(b"\n", 1)[1]
            seen.append((after, last, prompt.count(b"already removed")))

    assert seen == [
        (b"### The issue's behavior spec (context only)",
         b"REPORT-FORMAT diff-possible-bug | keys POSSIBLE-BUG: | suite exempt: the strengthened case was reverted, "
         b"so nothing changed and no suite ran", 1),
        (b"### The verifier's rejection reason (address exactly this)",
         b"REPORT-FORMAT revise-diff-possible-bug | keys POSSIBLE-BUG: | suite exempt: the strengthened case was "
         b"reverted, so nothing changed and no suite ran", 1),
        (b"PASS if the diff satisfies the step's criterion. REJECT, naming where the diff falls short,",
         b"A reply without the `VERDICT:` line counts as a system failure, not as an answer, and the conductor pays "
         b"for the whole verification again.", 1),
    ] * 2


def test_6715_the_extra_code_prompts_list_a_removed_behaviour_an_earlier_step_names_last_or_alone(
        bdp, tmp_path, monkeypatch, run_cli):
    extra_code = importlib.import_module("veri.extra_code")
    bvp = importlib.import_module("veri.build_verify_prompt")
    alone, first, last = "a cam lifts", "a sluice opens", "a lever locks"
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] %s\n- [x] %s\n\n## Extra code this run removed\n\n"
        "- %s | nothing asks for it\n- %s | nothing asks for it\n"
        % (extra_code.step([alone]), extra_code.step([first, last]), alone, last))
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.chdir(tmp_path)
    step = extra_code.step(["a spring recoils"])

    prompts = []
    for argv in (["diff", str(spec), step, "make test", "make unit"],
                 ["revise", "diff", str(spec), step, "make test", str(reason), "make unit"]):
        parsed = bdp.arguments(argv)
        prompts.append(bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False)))
    code, out, err = run_cli(bvp, ["--step", step, "--fast-cmd", "make unit", "--branch-base", "0123abc",
                                   "diff", str(spec), "4567def"])
    assert code == 0, err
    prompts.append(out.encode())

    listed = [[behaviour.encode() in prompt for behaviour in (alone, last, first)] for prompt in prompts]

    assert listed == [[True, True, False]] * 3


def test_6715_the_extra_code_prompts_introduce_the_removed_behaviour_list_with_its_line(
        bdp, tmp_path, monkeypatch, run_cli):
    extra_code = importlib.import_module("veri.extra_code")
    bvp = importlib.import_module("veri.build_verify_prompt")
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] %s\n\n## Extra code this run removed\n\n- a cam lifts | nothing asks for it\n"
        % extra_code.step(["a cam lifts"]))
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.chdir(tmp_path)
    step = extra_code.step(["a spring recoils"])

    prompts = []
    for argv in (["diff", str(spec), step, "make test", "make unit"],
                 ["revise", "diff", str(spec), step, "make test", str(reason), "make unit"]):
        parsed = bdp.arguments(argv)
        prompts.append(bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False)))
    code, out, err = run_cli(bvp, ["--step", step, "--fast-cmd", "make unit", "--branch-base", "0123abc",
                                   "diff", str(spec), "4567def"])

    fragments = [(SCRIPTS / "prompts" / name).read_bytes().rstrip(b"\n")
                 for name in ["_develop-diff-extra-code.md"] * 2 + ["_verify-diff-extra-code.md"]]
    introducing = [prompt.partition(fragment)[2].lstrip(b"\n").split(b"\n")[0]
                   for fragment, prompt in zip(fragments, [*prompts, out.encode()], strict=True)]
    assert (code, introducing) == (0, [b"Behaviours this run has already removed:"] * 3), err


def test_6715_the_extra_code_prompts_list_each_removed_behaviour_as_its_own_dash_line(
        bdp, tmp_path, monkeypatch, run_cli):
    extra_code = importlib.import_module("veri.extra_code")
    bvp = importlib.import_module("veri.build_verify_prompt")
    removed = ["a cam lifts", "a sluice opens"]
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] %s\n\n## Extra code this run removed\n\n"
        "- %s | nothing asks for it\n- %s | nothing asks for it\n" % (extra_code.step(removed), *removed))
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.chdir(tmp_path)
    step = extra_code.step(["a spring recoils"])

    prompts = []
    for argv in (["diff", str(spec), step, "make test", "make unit"],
                 ["revise", "diff", str(spec), step, "make test", str(reason), "make unit"]):
        parsed = bdp.arguments(argv)
        prompts.append(bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False)))
    code, out, err = run_cli(bvp, ["--step", step, "--fast-cmd", "make unit", "--branch-base", "0123abc",
                                   "diff", str(spec), "4567def"])
    assert code == 0, err
    prompts.append(out.encode())

    listed = [[b"- " + behaviour.encode() in prompt.split(b"\n") for behaviour in removed] for prompt in prompts]

    assert listed == [[True, True]] * 3


def test_6715_the_extra_code_prompts_list_no_behaviour_a_line_outside_the_removed_section_names(
        bdp, tmp_path, monkeypatch, run_cli):
    extra_code = importlib.import_module("veri.extra_code")
    bvp = importlib.import_module("veri.build_verify_prompt")
    inside, above, below = "a cam lifts", "a sluice opens", "a lever locks"
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] %s\n\n## Notes\n\n- %s | seen in passing\n\n## Extra code this run removed\n\n"
        "- %s | nothing asks for it\n\n## Later notes\n\n- %s | seen in passing\n"
        % (extra_code.step([inside, above, below]), above, inside, below))
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.chdir(tmp_path)
    step = extra_code.step(["a spring recoils"])

    prompts = []
    for argv in (["diff", str(spec), step, "make test", "make unit"],
                 ["revise", "diff", str(spec), step, "make test", str(reason), "make unit"]):
        parsed = bdp.arguments(argv)
        prompts.append(bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, step, False)))
    code, out, err = run_cli(bvp, ["--step", step, "--fast-cmd", "make unit", "--branch-base", "0123abc",
                                   "diff", str(spec), "4567def"])
    assert code == 0, err
    prompts.append(out.encode())

    listed = [[behaviour.encode() in prompt for behaviour in (inside, above, below)] for prompt in prompts]

    assert listed == [[True, False, False]] * 3


def test_6741_the_diff_prompt_carries_the_early_code_fragment_for_an_early_code_step_only(bdp, tmp_path, monkeypatch):
    path = SCRIPTS / "prompts" / "_develop-diff-early-code.md"
    fragment = path.read_bytes().rstrip(b"\n") if path.exists() else None
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the cam still lifts\n")
    monkeypatch.setenv("VERI_ISSUE", "7")
    early = importlib.import_module("veri.early_code").step("a cam lifts ⟦criterion 2⟧") + " ⟦added⟧ ⟦criterion 2⟧"
    quoting = "drop the ⟦early-code⟧ sentence from the notes ⟦diff-checked⟧ ⟦criterion 2⟧"

    carried = [fragment is not None and fragment in render(bdp, tmp_path, argv)
               for step in (early, quoting, MARKED, PLAIN)
               for argv in (["diff", "<spec>", step, "make test", "make unit"],
                            ["revise", "diff", "<spec>", step, "make test", str(reason), "make unit"])]

    assert carried == [True, True, False, False, False, False, False, False]


def test_6704_a_plain_diff_steps_prompts_end_the_step_line_at_the_step_with_no_slot_left(bdp, tmp_path, monkeypatch):
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the helper is still there\n")
    monkeypatch.setenv("VERI_ISSUE", "7")

    texts = [render(bdp, tmp_path, argv) for argv in (
        ["diff", "<spec>", PLAIN, "make test", "make unit"],
        ["revise", "diff", "<spec>", PLAIN, "make test", str(reason), "make unit"],
    )]

    assert [(PLAIN.encode() + b"\n" in text, b"{{" in text) for text in texts] == [(True, False), (True, False)]


def test_6704_the_diff_prompts_print_a_quoted_diff_kind_slot_in_the_step_text_unchanged(bdp, tmp_path, monkeypatch):
    fragment = (SCRIPTS / "prompts" / "_develop-diff-redundant.md").read_bytes().rstrip(b"\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"the helper is still there\n")
    monkeypatch.setenv("VERI_ISSUE", "7")
    plain = "drop the {{DIFF_KIND}} note ⟦diff-checked⟧ ⟦criterion 2⟧"
    redundant = "delete the case quoting {{DIFF_KIND}} ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 2⟧"

    texts = [render(bdp, tmp_path, argv) for step in (plain, redundant)
             for argv in (["diff", "<spec>", step, "make test", "make unit"],
                          ["revise", "diff", "<spec>", step, "make test", str(reason), "make unit"])]

    kept = [plain.encode(), redundant.encode() + b"\n\n" + fragment]
    expected = [b"\n" + line + b"\n\n" for line in kept for _ in ("diff", "revise diff")]
    assert [line in text for line, text in zip(expected, texts, strict=True)] == [True, True, True, True]
