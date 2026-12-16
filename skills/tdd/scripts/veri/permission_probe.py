"""The bypassPermissions probe and the permission settings it reads."""
import json
import os
import secrets
import subprocess

import tunables
from run_leaf import cloud_oauth_token
from session_env import strip_session_env

PROBE_FILES = ("bash-probe.txt", "write-probe.txt", "shape-probe.txt")
PROBE_TIMEOUT = 300  # seconds; one haiku turn writing three files takes well under a minute
DENY_PLACES = ("/Library/Application Support/ClaudeCode/managed-settings.json, /etc/claude-code/managed-settings.json, "
               "and the user (~/.claude/settings.json) and project (.claude/settings.json) permissions.deny")

SETTINGS_FILES = ("~/.claude/settings.json", ".claude/settings.json", ".claude/settings.local.json")


def merged_permissions():
    """(defaultModes, allow rules) across the user, project and local settings files that parse."""
    modes, allowed = [], set()
    for name in SETTINGS_FILES:
        try:
            with open(os.path.expanduser(name)) as handle:
                permissions = json.load(handle).get("permissions") or {}
            modes.append(permissions.get("defaultMode"))
            allowed.update(permissions.get("allow") or [])
        except (OSError, ValueError, AttributeError):
            continue
    return modes, allowed


def leaf_env():
    """This process's environment with strip_session_env applied, as a leaf's `claude` is started."""
    env = dict(os.environ)
    strip_session_env(env)
    token = cloud_oauth_token(os.environ)
    if token:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    return env


def probe_bypass(scratch, limit):
    nonce = secrets.token_hex(8)
    prompt = (f"Permission probe, nonce {nonce}. First use the Bash tool to run "
              f"`printf %s {nonce} > {PROBE_FILES[0]}`. "
              f"Then use the Write tool to create {PROBE_FILES[1]} whose whole content is {nonce}. "
              "Then use the Bash tool to run this one command, exactly as written over two lines:\n"
              f"T=$'{nonce}'\nprintf '%s\\n' \"${{T/#/}}\" > shape-probe.txt\nDo nothing else.")
    try:
        ran = subprocess.run([tunables.claude_bin(), "-p", "--model", "haiku", "--permission-mode", "bypassPermissions",
                              "--output-format", "json", prompt], cwd=scratch, env=leaf_env(), capture_output=True,
                             text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return "bypassPermissions", f"no answer was obtained (claude -p gave none within {limit}s)"
    try:
        denials = json.loads(ran.stdout).get("permission_denials") or []
    except (ValueError, AttributeError):
        denials = []
    missing = missing_probe_files(scratch, nonce)
    if not missing and not denials:
        return "bypassPermissions", None
    return "bypassPermissions", probe_failure(denials, missing, ran.stderr)


def missing_probe_files(scratch, nonce):
    """The PROBE_FILES under <scratch> that are absent or do not hold <nonce>; the shape probe by its first line."""
    missing = []
    for name in PROBE_FILES:
        path = os.path.join(scratch, name)
        content = None
        if os.path.exists(path):
            with open(path) as probe:
                content = probe.read().strip()
            if name == PROBE_FILES[2]:
                content = content.split("\n")[0].strip()
        if content != nonce:
            missing.append(name)
    return missing


def probe_failure(denials, missing, stderr):
    """Why the probe failed: the denied tools, the <missing> nonce files, what claude printed and where to look."""
    tools = sorted({str(denial.get("tool_name")) for denial in denials if isinstance(denial, dict)})
    said = ", ".join(f"`{tool}`" for tool in tools) or "none listed"
    places = DENY_PLACES
    if PROBE_FILES[2] in missing:
        places += (", and permissions.ask and permissions.blockReadsOutsideWorkingDirectories, since Claude Code "
                   f"refused or asked on {PROBE_FILES[2]}'s command, which it could not statically analyze")
    return (f"denied tools: {said}; nonce files missing or wrong: {', '.join(missing) or 'none'}; "
            f"claude printed: {stderr.strip()}; look in {places}")
