"""Cases for what skills/tdd/GREEN.md says to do with a SPLIT: report, a repair step's CI verdict and a replaces-case green."""
import pathlib
import re

from skill_sections import plain_lines as plain
from skill_sections import without_green

SKILL = pathlib.Path(__file__).resolve().parents[4] / "SKILL.md"
OVER_BUDGET = SKILL.with_name("OVER-BUDGET.md")
SPLIT = r'\$S/add-ledger-step\.sh (--criterion [^ ]+ )?\.tdd/.*(instead-of|before "\$\(\$S/next-unchecked\.sh)'


def core_lines():
    return without_green(SKILL.read_text()).splitlines() + SKILL.with_name("GREEN.md").read_text().splitlines()


def skill_lines():
    return core_lines() + SKILL.with_name("REVISE.md").read_text().splitlines()


def numbered(pattern):
    return [(n, line) for n, line in enumerate(skill_lines(), 1) if re.search(pattern, line)]


def in_skill_md(call):
    return (call[0] if isinstance(call, tuple) else call) <= len(core_lines())


def outside_cost_check(calls):
    lines = skill_lines()
    start = next(n for n, line in enumerate(lines, 1) if line == "#### The step's cost check")
    end = next(n for n, line in enumerate(lines, 1) if n > start and line.startswith("#### "))
    return [call for call in calls if not start < (call[0] if isinstance(call, tuple) else call) < end]


def split_calls():
    return outside_cost_check(numbered(SPLIT))


def test_1281_skill_md_s_three_split_add_ledger_step_calls_pass_no_criterion_and_say_a_split_keeps_its_anchor_s_criterion_the_uncovered_spec_call_passes_criterion_k_read_from_the_issue_s_numbered_acceptance_criteria_one_call_per_criterion_bailing_on_exit_2(tmp_path, monkeypatch, fake_processes):
    from veri import add_ledger_step

    sites = [("SKILL.md", without_green(SKILL.read_text()).splitlines()), ("GREEN.md", SKILL.with_name("GREEN.md").read_text().splitlines()), ("OVER-BUDGET.md", OVER_BUDGET.read_text().splitlines())]
    splits = [(name, n, line, lines) for name, lines in sites for n, line in enumerate(lines, 1) if re.search(SPLIT, line)]
    for name, n, line, _ in splits:
        assert "--criterion" not in line, f"{name}:{n}'s split call passes --criterion: {line.strip()}"
    positions = {re.search(r"\.md (instead-of|before) ", line).group(1): (name, n, lines) for name, n, line, lines in splits}
    assert sorted(positions) == ["before", "instead-of"], f"the split add-ledger-step.sh calls of SKILL.md and OVER-BUDGET.md: {[(w, p[0], p[1]) for w, p in positions.items()]}"
    for where, (name, n, lines) in positions.items():
        said = plain(lines[n - 1:n + 8])
        assert re.search(r"no\s+--criterion:\s+a\s+split\s+keeps\s+its\s+anchor's\s+criterion", said), f"{name}:{n}'s {where} split never says a split keeps its anchor's criterion"
    fake_processes.answers({"git log --format=%H %s": (0, "beef plan: scope #42 into 3 steps (#42)\n", ""),
                            "git show beef:./": (0, "- [ ] planned step\n" * 3, "")})
    kept = {}
    for where in positions:
        ledger = tmp_path / where / ".tdd" / "issue-42.md"
        ledger.parent.mkdir(parents=True)
        ledger.write_text("# Plan for #42\n\n- [ ] anchor ⟦criterion 7⟧\n")
        assert add_ledger_step.main([str(ledger), where, "anchor", "smaller"]) == 0
        kept[where] = re.search(r"smaller.*⟦criterion (\d+)⟧", ledger.read_text()).group(1)
    assert kept == {"instead-of": "7", "before": "7"}

    refactor_loop = SKILL.with_name("REFACTOR-LOOP.md").read_text().splitlines()
    after_calls = [(n, line) for n, line in enumerate(refactor_loop, 1)
                   if re.search(r'\$S/add-ledger-step\.sh .*after "\$\(\$S/next-pending-refactor\.sh', line)]
    assert len(after_calls) == 1, f"REFACTOR-LOOP.md's add-ledger-step.sh calls after the pending-refactor step: {after_calls}"
    at, call = after_calls[0]
    assert "$S/add-ledger-step.sh --criterion <k> .tdd/issue-<n>.md after" in call, f"REFACTOR-LOOP.md:{at}'s call after the pending-refactor step: {call.strip()}"
    ledger = tmp_path / "after" / ".tdd" / "issue-42.md"
    ledger.parent.mkdir(parents=True)
    ledger.write_text("# Plan for #42\n\n- [ ] anchor ⟦criterion 7⟧\n")
    assert add_ledger_step.main(["--criterion", "3", str(ledger), "after", "anchor", "one", "two"]) == 0
    assert add_ledger_step.main(["--criterion", "5", str(ledger), "after", "anchor", "three"]) == 0
    tags = dict(re.findall(r"- \[ \] (\w+) .*?⟦criterion (\d+)⟧", ledger.read_text()))
    assert tags == {"anchor": "7", "one": "3", "two": "3", "three": "5"}, f"--criterion <k> tags each call's steps with its own k, not the anchor's 7: {tags}"
    before = ledger.read_text()
    assert add_ledger_step.main(["--criterion", "<k>", str(ledger), "after", "anchor", "four"]) == 2
    assert ledger.read_text() == before


def first_line(needle):
    return next((n for n, line in enumerate(skill_lines(), 1) if needle in line), None)


def run_lines(pattern):
    return [n for n, _ in numbered(pattern)]


def test_1558_skill_md_runs_every_replaces_case_survivors_sh_occurrence_before_the_verify_green_launch_it_gates_on_the_green_path_and_the_pin_path_alike():
    green_launch = first_line("detach-leaf.sh $S/supervise.sh verdict-green")
    occurrences = [n for n, line in enumerate(skill_lines(), 1) if 'replaces-case-survivors.sh "' in line]
    assert green_launch and occurrences, f"SKILL.md lacks a survivors run or a launch marker (green launch={green_launch})"
    assert occurrences[0] < green_launch, f"SKILL.md:{occurrences[0]} runs replaces-case-survivors.sh after the verify-green launch at line {green_launch}"


def test_1546_skill_md_never_runs_replaces_case_survivors_sh_at_any_place_it_names_it_as_a_run_before_the_last_place_it_runs_unreplaced_cases_sh():
    core = SKILL.read_text().splitlines()
    green = core.index("#### Green by hand")
    red, by_hand, pin, revise = (SKILL.with_name(name).read_text().splitlines() for name in ("RED.md", "GREEN.md", "PIN.md", "REVISE.md"))
    lines = core[:green] + red + core[green:] + by_hand + pin + revise
    survivors = [n for n, line in enumerate(lines) if re.search(r"\$S/replaces-case-survivors\.sh|[Rr]uns? [^.]*replaces-case-survivors\.sh", line)]
    unreplaced = [n for n, line in enumerate(lines) if re.search(r"\$S/unreplaced-cases\.sh", line)]
    assert survivors and unreplaced, f"the skill lacks a survivors run or an unreplaced-cases.sh run: {survivors}, {unreplaced}"
    early = [lines[n].strip() for n in survivors if n < unreplaced[-1]]
    assert early == [], f"replaces-case-survivors.sh runs before the last unreplaced-cases.sh run: {early}"


def test_1379_skill_md_s_every_add_ledger_step_sh_call_site_says_its_exit_2_bails_with_cause_step_add_refused():
    calls = [call for call in outside_cost_check(run_lines(r"\$S/add-ledger-step\.sh [^ ]*\.tdd/issue-<n>\.md|\$S/add-ledger-step\.sh --criterion <k> \.tdd/issue-<n>\.md"))
             if in_skill_md(call) and "<SPLIT: value>" not in skill_lines()[call - 1]
             and not re.search("⟦(suite|ci)-repair⟧", skill_lines()[call - 1])]
    assert calls, "SKILL.md has no add-ledger-step.sh call site"
    lines = skill_lines()
    for call in calls:
        near = plain(lines[call - 1:call + 30])
        assert "step-add-refused" in near, f"SKILL.md:{call} calls add-ledger-step.sh with no step-add-refused cause within 30 lines"
