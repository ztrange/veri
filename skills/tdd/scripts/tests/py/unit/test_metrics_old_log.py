"""In-process cases for veri/metrics.py: an existing log's report reads the same."""
import importlib
import re

import pytest
from metrics_support import (
    no_records_on_origin,  # noqa: F401
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def old_log_events():
    def usage(api_ms, turns, cost):
        return {"duration_ms": "0", "duration_api_ms": api_ms, "num_turns": turns, "total_cost_usd": cost,
                "input_tokens": "100", "output_tokens": "200", "cache_read_input_tokens": "300",
                "cache_creation_input_tokens": "400"}

    full, pin = "a full step", "a pinned step"
    rows = [
        (full, 1000, "conductor", "", "step-start", "", {}),
        (full, 1010, "developer", "red", "launch", 1, {"name": "develop-red"}),
        (full, 1100, "developer", "red", "exit", 1, {"status": "0", "secs": "90"}),
        (full, 1100, "developer", "red", "usage", 1, usage("70000", "5", "0.40")),
        (full, 1110, "verifier", "red", "launch", 1, {"name": "verify-red"}),
        (full, 1130, "verifier", "red", "exit", 1, {"status": "0", "secs": "20"}),
        (full, 1130, "verifier", "red", "usage", 1, usage("15000", "2", "0.10")),
        (full, 1130, "verifier", "red", "verdict", 1, {"verdict": "REJECT", "reason": "wrong reason"}),
        (full, 1140, "developer", "red", "launch", 2, {"name": "revise-red"}),
        (full, 1200, "developer", "red", "exit", 2, {"status": "0", "secs": "60"}),
        (full, 1200, "developer", "red", "usage", 2, usage("50000", "4", "0.30")),
        (full, 1210, "verifier", "red", "launch", 2, {"name": "verify-red"}),
        (full, 1230, "verifier", "red", "exit", 2, {"status": "0", "secs": "20"}),
        (full, 1230, "verifier", "red", "usage", 2, usage("15000", "2", "0.10")),
        (full, 1230, "verifier", "red", "verdict", 2, {"verdict": "PASS", "reason": "fails as written"}),
        (full, 1300, "developer", "green", "launch", 1, {"name": "develop-green"}),
        (full, 1400, "developer", "green", "exit", 1, {"status": "0", "secs": "100"}),
        (full, 1400, "developer", "green", "usage", 1, usage("80000", "9", "0.70")),
        (full, 1410, "verifier", "green", "launch", 1, {"name": "verify-green"}),
        (full, 1430, "verifier", "green", "exit", 1, {"status": "0", "secs": "20"}),
        (full, 1430, "verifier", "green", "usage", 1, usage("10000", "3", "0.20")),
        (full, 1430, "verifier", "green", "verdict", 1, {"verdict": "PASS", "reason": "pinned"}),
        (full, 1500, "conductor", "", "step-done", "", {}),
        (pin, 2000, "conductor", "", "step-start", "", {}),
        (pin, 2010, "developer", "red", "launch", 1, {"name": "develop-red"}),
        (pin, 2100, "developer", "red", "exit", 1, {"status": "0", "secs": "90"}),
        (pin, 2100, "developer", "red", "usage", 1, usage("60000", "6", "0.50")),
        (pin, 2110, "verifier", "pin", "launch", 1, {"name": "verdict-pin"}),
        (pin, 2130, "verifier", "pin", "exit", 1, {"status": "0", "secs": "20"}),
        (pin, 2130, "verifier", "pin", "usage", 1, usage("12000", "2", "0.15")),
        (pin, 2130, "verifier", "pin", "verdict", 1, {"verdict": "PASS", "reason": "already satisfied"}),
        (pin, 2140, "conductor", "pin", "pin", "", {}),
    ]
    return [{"ts": ts, "issue": "108", "actor": actor, "phase": phase, "step": step, "event": event,
             "attempt": str(attempt), "skill_commit": "c0ffee1", **extra}
            for step, ts, actor, phase, event, attempt, extra in rows]


def test_issue_454_every_by_step_column_that_existed_before_and_every_other_section_reads_the_same_for_an_existing_log(tmp_path, run_cli, metrics):
    write_log(tmp_path, old_log_events())

    code, out, err = run_cli(metrics, ["108"], cwd=tmp_path)

    assert (code, err) == (0, "")
    lines = [line for line in out.split("\n") if not line.startswith(("GitHub calls:", "Rework: "))]
    at = lines.index("#### By step") + 2
    drop = [cell.strip() for cell in lines[at].strip("|").split("|")].index("kind")
    end = at
    while lines[end].startswith("|"):
        cells = lines[end][1:-1].split("|")
        lines[end] = "|" + "|".join(cells[:drop] + cells[drop + 1:]) + "|"
        end += 1
    if lines[end + 1] and not lines[end + 1].startswith("#"):
        del lines[end + 1:end + 3]
    lines = [line for line in lines if not line.startswith("Lane: ")]
    lines = [re.sub(r"^(Wall time for the issue: \S+ s).*", r"\1", line) for line in lines]
    assert "\n".join(lines) == OLD_REPORT + "\n"


OLD_REPORT = """### 📊 Metrics — issue 108

Wall time for the issue: unknown s
Every figure in this report is wall-clock: the log carries no awake-clock reading, so time the machine spent asleep is counted in them.
Steps done: 2 of unknown planned.
Outcome: unknown — the log carries no mark ending the run.
Cost is every leaf of the run, and the conductor own spending is not in it: this log carries no usage record of the conductor own.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 5 | 1 | 1 | 0 | 280 | 210 | 19 | 500 | 1000 | 1500 | 2000 | 1.40 |
| green | 2 | 1 | 0 | 0 | 120 | 90 | 12 | 200 | 400 | 600 | 800 | 0.90 |
| pin | 1 | 1 | 0 | 0 | 20 | 12 | 2 | 100 | 200 | 300 | 400 | 0.15 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 1 | 0 | 0 | 0 | 0 | 0 | 1 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| red | 110 | 0.50 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |
| a full step | 6 | 2 | 1 | 0 | 0 | 0 | 240 | 25 | 600 | 1200 | 1800 | 2400 | 1.80 | 500 | unknown | unknown | unknown |  |  |
| a pinned step | 2 | 1 | 0 | 0 | 0 | 0 | 72 | 8 | 200 | 400 | 600 | 800 | 0.65 | unknown | unknown | unknown | unknown |  |  |

#### Test-command seconds, by tier

| tier |
| --- |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 33 | 800 | 1600 | 2400 | 3200 | 2.45 |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none"""
