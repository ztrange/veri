"""In-process cases for veri/grade_prose.py: every grader launch leaves its cost readable."""
import importlib
import json
import subprocess

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_two_grading_calls_for_two_units_in_one_tree_each_leave_their_own_cost_readable_afterwards_2609(
        tmp_path, monkeypatch, run_cli, grade_prose):
    leaf = importlib.import_module("veri.leaf")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    table = "\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n\n"
    (tmp_path / "one.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "two.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## one.md" + table + "## two.md" + table)
    (tmp_path / ".tdd").mkdir()
    costs = iter(["0.01", "0.02"])

    def fake_launch(name, *a, **k):
        (tmp_path / ".tdd" / f"{name}.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"total_cost_usd":%s,"result":'
            '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n' % next(costs))
        return subprocess.CompletedProcess([name], 0)

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.setattr(leaf, "launch", fake_launch)

    codes = [run_cli(grade_prose, ["REQUIREMENTS.md", unit], cwd=tmp_path)[0] for unit in ("one.md", "two.md")]

    left = sorted({float(json.loads(line)["total_cost_usd"])
                  for log in (tmp_path / ".tdd").glob("*.log") for line in log.read_text().splitlines()})
    assert (codes, left) == ([0, 0], [0.01, 0.02]), (codes, left)


@pytest.mark.parametrize("cost, written", [("0.00001", "0.00001"), ("0.0425", "0.0425"),
                                           ("0.032333100000000004", "0.032333100000000004")])
def test_the_grading_event_writes_its_cost_as_a_plain_decimal_with_no_exponent_and_a_typical_cost_as_python_prints_it(
        tmp_path, monkeypatch, run_cli, grade_prose, cost, written):
    leaf = importlib.import_module("veri.leaf")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "one.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## one.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n\n")
    (tmp_path / ".tdd").mkdir()

    def fake_launch(name, *a, **k):
        (tmp_path / ".tdd" / f"{name}.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"total_cost_usd":%s,"result":'
            '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n' % cost)
        return subprocess.CompletedProcess([name], 0)

    monkeypatch.delenv("VERI_EVENT_STRICT")  # the bytes a real run writes, which never runs strict
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.setattr(leaf, "launch", fake_launch)

    code = run_cli(grade_prose, ["REQUIREMENTS.md", "one.md"], cwd=tmp_path)[0]

    gradings = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()
                if json.loads(line).get("event") == "grading"]
    assert (code, [g["cost_usd"] for g in gradings]) == (0, [written])


def test_a_row_retry_within_one_grading_call_leaves_the_first_attempts_cost_readable_too_2609(
        tmp_path, monkeypatch, run_cli, grade_prose):
    leaf = importlib.import_module("veri.leaf")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter([("0.01", "A1: PASS - ok\\n"), ("0.02", "A2: PASS - ok\\n")])

    def fake_launch(name, *a, **k):
        cost, grades = next(replies)
        (tmp_path / ".tdd" / f"{name}.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"total_cost_usd":%s,"result":'
            '"BEGIN GRADES\\n%sVERDICT: PASS\\nEND GRADES"}\n' % (cost, grades))
        return subprocess.CompletedProcess([name], 0)

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.setattr(leaf, "launch", fake_launch)

    code = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)[0]

    left = sorted({float(json.loads(line)["total_cost_usd"])
                  for log in (tmp_path / ".tdd").glob("*.log") for line in log.read_text().splitlines()})
    assert (code, left) == (0, [0.01, 0.02]), (code, left)


def _costs_left(tmp_path):
    return sorted({float(json.loads(line)["total_cost_usd"])
                   for log in (tmp_path / ".tdd").glob("*.log") for line in log.read_text().splitlines()})


def test_a_no_verdict_first_attempt_and_its_retry_both_leave_their_cost_readable_afterwards_2609(
        tmp_path, monkeypatch, run_cli, grade_prose):
    leaf = importlib.import_module("veri.leaf")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter([("0.01", "no grades here"),
                    ("0.02", "BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES")])

    def fake_launch(name, *a, **k):
        cost, reply = next(replies)
        (tmp_path / ".tdd" / f"{name}.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"total_cost_usd":%s,"result":"%s"}\n'
            % (cost, reply))
        return subprocess.CompletedProcess([name], 0)

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.setattr(leaf, "launch", fake_launch)

    code = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)[0]

    left = _costs_left(tmp_path)
    assert (code, left) == (0, [0.01, 0.02]), (code, left)


def test_two_successive_failed_row_retries_in_one_call_both_leave_their_cost_readable_afterwards_2609(
        tmp_path, monkeypatch, run_cli, grade_prose):
    leaf = importlib.import_module("veri.leaf")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    costs = iter(["0.01", "0.02", "0.03"])

    def fake_launch(name, *a, **k):
        (tmp_path / ".tdd" / f"{name}.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"total_cost_usd":%s,"result":'
            '"BEGIN GRADES\\nA1: FAIL - not blue\\nVERDICT: REJECT\\nEND GRADES"}\n' % next(costs))
        return subprocess.CompletedProcess([name], 0)

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.setattr(leaf, "launch", fake_launch)

    run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    left = _costs_left(tmp_path)
    assert left == [0.01, 0.02, 0.03], left
