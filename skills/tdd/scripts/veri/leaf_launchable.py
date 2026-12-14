"""leaf-launchable.sh's launch probe and sign-in check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
# hazard: runs on the python3 it may refuse, so nothing here may need more than Python 3.9.
import json
import os
import subprocess
import sys
import tempfile

import entry
import launch_floor
import run_leaf
import tunables

USAGE = "usage: leaf-launchable.sh"
AUTH_STATUS_TIMEOUT = 60  # seconds; `claude auth status` answers in well under one


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    if launch_floor.bash_refusal("leaf-launchable") or launch_floor.python_refusal("leaf-launchable"):
        return 2
    leaf_bin = tunables.claude_bin()
    with tempfile.TemporaryFile() as probe_err:
        try:
            status = subprocess.call([leaf_bin, "--version"], stdout=subprocess.DEVNULL, stderr=probe_err)
        except OSError as error:
            said = os.fsencode("%s\n" % error)
        else:
            if status == 0:
                return signed_in(leaf_bin)
            probe_err.seek(0)
            said = probe_err.read()
    sys.stderr.flush()
    sys.stderr.buffer.write(diagnostic(leaf_bin, said))
    sys.stderr.buffer.flush()
    return 2


def signed_in(leaf_bin):
    """0 when `<leaf_bin> auth status`, run with this environment plus the `CLAUDE_CODE_OAUTH_TOKEN` a leaf would be
    given (`run_leaf.cloud_oauth_token`), exits 0 and its JSON reports `loggedIn` true within AUTH_STATUS_TIMEOUT
    seconds, else 2 saying so on stderr."""
    env = dict(os.environ)
    token = run_leaf.cloud_oauth_token(os.environ)
    if token is not None:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    try:
        done = subprocess.run([leaf_bin, "auth", "status"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                              timeout=AUTH_STATUS_TIMEOUT)
    except subprocess.TimeoutExpired:
        sys.stderr.write("leaf-launchable: `%s auth status` gave no answer within %d s, so whether a leaf of this run"
                         " would start signed in is unknown.\n" % (leaf_bin, AUTH_STATUS_TIMEOUT))
        return 2
    try:
        logged_in = json.loads(done.stdout).get("loggedIn") is True
    except (ValueError, AttributeError):
        logged_in = False
    if done.returncode == 0 and logged_in:
        return 0
    said = (done.stdout + done.stderr).decode("utf-8", "replace")
    sys.stderr.write("leaf-launchable: `%s auth status` (exit %d) does not report \"loggedIn\": true, so every leaf of"
                     " this run would start signed out. It said:\n%s" % (leaf_bin, done.returncode, said))
    cloud = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
    if cloud and not (os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY")
                      or tunables.get("VERI_OAUTH_TOKEN")):
        sys.stderr.write("This is a cloud session, whose host strips CLAUDE_CODE_OAUTH_TOKEN from every tool shell, and"
                         " none of VERI_OAUTH_TOKEN, CLAUDE_CODE_OAUTH_TOKEN and ANTHROPIC_API_KEY is set. Make a"
                         " token with `claude setup-token` on a signed-in machine and store it in this environment"
                         " as VERI_OAUTH_TOKEN.\n")
    return 2


def diagnostic(leaf_bin, said):
    lines = said.split(b"\n")
    block = b"".join(b"    " + line + b"\n" for line in lines[:-1])
    if lines[-1]:
        block += b"    " + lines[-1]
    return (b"leaf-launchable: the leaf binary (" + os.fsencode(leaf_bin)
            + b") could not be launched, so every leaf of this run would die at launch. It said:\n"
            + block
            + ("Run the conductor from a plain shell instead — the supported invocation is:\n"
               "    claude -p \"/tdd <issue-number>\"\n"
               "veri does not work around this itself: a guard of this kind names a risk the binary is refusing to"
               " take, and taking it silently on the operator's behalf would put that risk on them without their"
               " knowledge.\n").encode("utf-8"))


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
