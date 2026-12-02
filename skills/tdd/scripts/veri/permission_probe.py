"""The bypassPermissions probe and the permission settings it reads."""
import json
import os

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
