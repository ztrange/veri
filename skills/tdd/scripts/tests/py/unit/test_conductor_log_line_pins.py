"""Pins: the conductor's figures `metrics.py` prints for a log holding a line it cannot count."""
import importlib
import json

import pytest
from test_metrics import ONE_STEP, table, write_log


def turn(message_id, session_id):
    usage = {"input_tokens": 100000, "output_tokens": 20000}
    return json.dumps({"type": "assistant", "session_id": session_id,
                       "message": {"id": message_id, "model": "claude-opus-5-6", "content": [], "usage": usage}})


def result(session_id, dollars):
    return json.dumps({"type": "result", "session_id": session_id, "total_cost_usd": dollars, "num_turns": 1,
                       "usage": {"output_tokens": 20000}})


@pytest.fixture
def printed(tmp_path, monkeypatch, capsys):
    """(markdown report, the `--json` conductor object, the `--json` total) for a conductor log of <lines>."""
    def run(lines):
        metrics = importlib.import_module("veri.metrics")
        write_log(tmp_path, [dict(event, issue="108") for event in ONE_STEP])
        (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(line + "\n" for line in lines))
        monkeypatch.chdir(tmp_path)
        (tmp_path / "transcripts").mkdir(exist_ok=True)
        monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(tmp_path / "transcripts"))
        outputs = []
        for argv in (["108"], ["108", "--json"]):
            code = metrics.main(argv)
            out, err = capsys.readouterr()
            assert code == 0, err
            outputs.append(out)
        figures = json.loads(outputs[1])
        return outputs[0], figures["conductor"], figures["total"]
    return run


def per_turn(markdown):
    return [(row["turn"], row["dollars"], row["context"]) for row in table(markdown, "#### Conductor per turn")]


UNCOUNTED = {"not_json": "MOVED_GAP: a | b | c", "cut_short_record": result("s9", 9.0)[:-5], "empty": "",
             "list": "[1, 2]", "number": "7", "string": json.dumps("result"), "null": "null"}


@pytest.mark.parametrize("line", UNCOUNTED.values(), ids=UNCOUNTED.keys())
def test_the_sessions_before_and_after_an_uncounted_log_line_are_all_counted(printed, line):
    markdown, conductor, total = printed([turn("a", "s1"), result("s1", 1.5), line,
                                          turn("b", "s2"), result("s2", 2.25)])

    assert "Conductor own spending: $3.75 over 2 turns, in 2 sessions." in markdown.split("\n")
    assert per_turn(markdown) == [("1", "$1.50", "100000"), ("2", "$2.25", "100000")]
    assert conductor == {"cost_usd": 3.75, "turns": 2, "sessions": 2, "starts": [], "model": None,
                         "estimated": False, "priced": True,
                         "by_phase": {"untimed": {"turns": 2, "output_tokens": 40000, "cost_usd": 3.75}},
                         "by_kind": {"other": {"turns": 2, "output_tokens": 40000, "cost_usd": 3.75}}}
    assert total["cost_usd"] == 3.75


@pytest.mark.parametrize("line", UNCOUNTED.values(), ids=UNCOUNTED.keys())
def test_an_uncounted_log_line_inside_a_session_does_not_end_it(printed, line):
    markdown, conductor, _total = printed([turn("a", "s1"), line, turn("b", "s1"), result("s1", 2.25)])

    assert "Conductor own spending: $2.25 over 2 turns, in 1 sessions." in markdown.split("\n")
    assert [row[0] for row in per_turn(markdown)] == ["1", "2"]
    assert (conductor["cost_usd"], conductor["turns"], conductor["sessions"]) == (2.25, 2, 1)


def test_a_nan_priced_result_leaves_its_turn_in_the_next_session_and_the_records_after_it_are_counted(printed):
    markdown, conductor, total = printed([turn("a", "s1"), result("s1", float("nan")),
                                          turn("b", "s2"), result("s2", 2.25)])

    assert "Conductor own spending: $nan over 3 turns, in 2 sessions." in markdown.split("\n")
    assert per_turn(markdown) == [("1", "$1.12", "100000"), ("2", "$1.13", "100000")]
    assert str(conductor["cost_usd"]) == "nan" and str(total["cost_usd"]) == "nan"
    assert (conductor["turns"], conductor["sessions"], conductor["priced"], conductor["estimated"]) == (3, 2, True, False)
    assert conductor["by_phase"] == {"untimed": {"turns": 2, "output_tokens": 20000, "cost_usd": 2.25}}


def test_a_nan_priced_result_ending_the_log_is_followed_by_an_open_session_for_the_same_turn(printed):
    markdown, conductor, _total = printed([turn("a", "s1"), result("s1", float("nan"))])

    assert "Conductor own spending: $nan over 2 turns, in 2 sessions (estimate)." in markdown.split("\n")
    assert per_turn(markdown) == [("1", "$0.40", "100000")]
    assert str(conductor["cost_usd"]) == "nan"
    assert (conductor["turns"], conductor["sessions"], conductor["estimated"]) == (2, 2, True)
    assert conductor["by_phase"] == {"untimed": {"turns": 1, "output_tokens": 20000, "cost_usd": 0.8}}
