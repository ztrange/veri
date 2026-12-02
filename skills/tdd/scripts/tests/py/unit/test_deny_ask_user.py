"""In-process cases for veri/deny_ask_user.py, the module deny-ask-user.sh is a shim over."""
import importlib
import json

import pytest


@pytest.fixture
def deny_ask_user():
    return importlib.import_module("veri.deny_ask_user")


def test_an_ask_user_question_payload_is_denied_naming_p21_and_the_plain_text_route(run_cli, deny_ask_user):
    payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion", "tool_input": {}})

    code, out, err = run_cli(deny_ask_user, [], stdin=payload)

    assert (code, out) == (2, "")
    assert "P21" in err
    assert "plain text" in err
    assert "start_session" in err


def test_only_ask_user_question_is_denied_and_any_other_tool_passes_silently(run_cli, deny_ask_user):
    def drive(tool_name):
        payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool_name, "tool_input": {}})
        return run_cli(deny_ask_user, [], stdin=payload)

    denied_code, _, denied_err = drive("AskUserQuestion")
    assert denied_code == 2 and denied_err

    assert drive("Bash") == (0, "", "")
