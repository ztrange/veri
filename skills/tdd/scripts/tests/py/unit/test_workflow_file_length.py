"""The `gates` job of .github/workflows/ci.yml as the file-length check needs it, read as text."""
import re

from conftest import ROOT

CI_YML = ROOT / ".github/workflows/ci.yml"


def gates_steps():
    """The lines of each step of the `gates` job, comments and blank lines dropped."""
    steps, job = [], None
    for line in CI_YML.read_text(encoding="utf-8").split("\n"):
        text = line.split("#", 1)[0].rstrip()
        if not text:
            continue
        found = re.match(r"  ([^\s:]+):$", text)
        if found:
            job = found.group(1)
        elif job == "gates" and text.startswith("      - "):
            steps.append([text.replace("- ", "  ", 1)])
        elif job == "gates" and steps and text.startswith("        "):
            steps[-1].append(text)
    return steps


def step_inputs(step):
    """The entries of <step>'s `with:` block."""
    inputs, inside = [], False
    for line in step:
        if inside and line.startswith("          "):
            inputs.append(line.strip())
        else:
            inside = line == "        with:"
    return inputs


def test_ci_yml_gates_checkout_fetches_the_whole_history():
    checkouts = [
        step_inputs(step)
        for step in gates_steps()
        if any(re.match(r"        uses: actions/checkout@", line) for line in step)
    ]

    assert checkouts == [["fetch-depth: 0"]]


def test_ci_yml_gates_file_length_step_runs_only_on_a_pull_request():
    conditions = [
        [line.strip() for line in step if line.startswith("        if:")]
        for step in gates_steps()
        if any("file-length.sh" in line for line in step)
    ]

    assert conditions == [["if: github.event_name == 'pull_request'"]]
