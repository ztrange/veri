"""The names this machine and its account go by, learnt with no process; redaction replaces them in carried text."""
import getpass
import os
import platform
import plistlib
import re
import socket


def _plist_names(preferences):
    """The Bonjour LocalHostName and the ComputerName from the system preferences file <preferences>, read with plistlib
    (no process); none when the file or a key is absent or unreadable."""
    try:
        with open(preferences, "rb") as f:
            prefs = plistlib.load(f)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return set()
    found = set()
    for keys in (("System", "Network", "HostNames", "LocalHostName"), ("System", "System", "ComputerName")):
        value = prefs
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        if isinstance(value, str) and value:
            found.add(value)
    return found


def host_forms(preferences):
    """The names this machine goes by, learnt with no process: socket.gethostname(), platform.node() and the plist's
    LocalHostName and ComputerName; each with its first DNS label, each also with `.local` and with `-` and space
    written either way. An IP-looking name is kept whole, never split; a form that is all digits or under 3
    characters is left out."""
    forms = set()
    for name in ({socket.gethostname(), platform.node()} | _plist_names(preferences)) - {""}:
        if re.fullmatch(r"[0-9.]+|[0-9A-Fa-f:]*:[0-9A-Fa-f:.]*", name):
            forms.add(name)
            continue
        names = {name, name.split(".")[0]}
        for each in names:
            forms |= {each, each + ".local", each.replace("-", " "), each.replace(" ", "-"),
                      each.replace("-", " ") + ".local", each.replace(" ", "-") + ".local"}
    return {form for form in forms if len(form) >= 3 and not form.replace(".", "").isdigit()
            or re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", form)}


def account_names():
    """The account's name: the home directory's last component, and getpass.getuser() when it differs; a name under
    3 characters, or veri's own, is left out."""
    names = {os.path.basename(os.path.expanduser("~").rstrip("/"))}
    try:
        names.add(getpass.getuser())
    except (KeyError, OSError):
        pass
    return {name for name in names if len(name) >= 3 and name != "veri"}
