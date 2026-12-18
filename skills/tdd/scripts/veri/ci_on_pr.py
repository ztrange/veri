"""Whether CI runs on pull requests here: the one reader of VERI_CI_ON_PR, of CLAUDE.md's `veri: ci on pr:` line,
and of the workflows in the current directory."""
import json
import os
import re

import detect_test_command
import tunables

SETTINGS = os.path.join(".claude", "settings.json")
WORKFLOWS = ".github/workflows"
WORKFLOW_SUFFIXES = (".yml", ".yaml")
ON_KEYS = ("on:", '"on":', "'on':")
WORKFLOW_LOOKUP_REFUSAL = "cannot find the pull_request workflow"


def trigger_lines(text):
    indent = None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        depth = len(line) - len(line.lstrip(" "))
        if indent is not None and depth > indent:
            yield line.split("#", 1)[0]
            continue
        indent = depth if line.lstrip(" ").startswith(ON_KEYS) else None
        if indent is not None:
            yield line.split("#", 1)[0]


def workflow_files(root):
    """The workflow files of <root>'s `.github/workflows`: `.yml` and `.yaml` only, [] when it is absent."""
    directory = os.path.join(root, WORKFLOWS)
    return [f for f in os.listdir(directory) if f.endswith(WORKFLOW_SUFFIXES)] if os.path.isdir(directory) else []


def workflow_reference(text, file):
    """What `gh run list --workflow` is given for a workflow: its `name:` without surrounding quotes, else its file
    name, which is how GitHub names a workflow that declares none."""
    named = re.search(r"^name:\s*(\S.*?)\s*$", text, re.MULTILINE)
    if not named:
        return file
    return re.sub(r"""^(["'])(.*)\1$""", r"\2", named.group(1))


def pull_request_trigger(text):
    """True when a workflow's text holds a pull_request trigger, False when it was read in full and holds none (a JSON
    mapping, or a block YAML whose `on:` block was found), None when it was not read: no `on` key found, so a caller
    fails closed."""
    try:
        document = json.loads(text)
    except ValueError:
        document = None
    if isinstance(document, dict):
        return "pull_request" in json.dumps(document["on"]) if "on" in document else None
    lines = list(trigger_lines(text))
    return any("pull_request" in line.split("#", 1)[0] for line in lines) if lines else None


def line_answer(root="."):
    try:
        detect_test_command.answer_from_file(os.path.join(root, "CLAUDE.md"), b"veri: ci on pr:")
    except FileNotFoundError:
        return ""
    except detect_test_command.Answer as found:
        return found.command.decode()
    return ""


def settings_answer(root="."):
    try:
        with open(os.path.join(root, SETTINGS)) as settings:
            env = json.load(settings).get("env", {})
        return str(env["VERI_CI_ON_PR"]) if "VERI_CI_ON_PR" in env else ""
    except FileNotFoundError:
        return ""
    except ValueError:
        raise ValueError(SETTINGS + " is not valid JSON") from None


def zero_or_one(raw, refusal):
    if raw not in ("", "0", "1"):
        raise ValueError(refusal % raw)
    return raw


def declared(root="."):
    """VERI_CI_ON_PR as set, else the `veri: ci on pr:` line of root's CLAUDE.md, else the VERI_CI_ON_PR of root's
    `.claude/settings.json` env: `0`, `1`, or the empty string when none says; a ValueError carrying the one-line
    refusal on anything else."""
    raw = zero_or_one(tunables.read("VERI_CI_ON_PR"), "VERI_CI_ON_PR '%s' is not 0 or 1")
    if raw:
        return raw
    raw = zero_or_one(line_answer(root), "'veri: ci on pr: %s' in CLAUDE.md is not 0 or 1")
    if raw:
        return raw
    return zero_or_one(settings_answer(root), "VERI_CI_ON_PR '%s' in " + SETTINGS + " is not 0 or 1")


def triggers_on_pull_request():
    if not os.path.isdir(WORKFLOWS):
        return False
    for name in os.listdir(WORKFLOWS):
        if not name.endswith(WORKFLOW_SUFFIXES):
            continue
        with open(os.path.join(WORKFLOWS, name)) as workflow:
            if pull_request_trigger(workflow.read()) is not False:
                return True
    return False


def runs_on_pull_requests():
    """True when declared() says 1 or, empty, a workflow of the current directory triggers on pull_request.
    ValueError as declared()."""
    raw = declared()
    return raw == "1" or not raw and triggers_on_pull_request()
