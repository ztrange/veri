"""run-leaf.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import dataclasses
import json
import os
import pwd
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile

import entry
import leaf_timeout
import paths
import pinned_scripts
import redaction
import run_pins
import tunables
from context_limits import context_limits
from extract_result import extract
from pinned_scripts import CLOUD_UID
from session_env import strip_session_env

GUARD = os.path.join(paths.scripts_of(__file__), "leaf-guard")
DEFAULT_TOOLS = "Bash,Read,Edit,Write,Grep,Glob"
USAGE = "usage: run-leaf.sh <prompt-file|-> [claude args...]"
# The one allow-list of a leaf's environment (PRD 022.5): a name neither here, nor under a prefix here, nor set by
# launch_spec itself is dropped, so a credential no list names (GH_TOKEN, a cloud key) never reaches a leaf.
LEAF_ENV_NAMES = frozenset((
    "PATH", "HOME", "TMPDIR", "PWD", "USER", "LOGNAME", "LANG",
    "CLAUDE_BIN", "REVISE_BUDGET", "VERIFY_LEAF_ARGS", "PYTHONCOERCECLOCALE",
    "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CONFIG_DIR",
    "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "NODE_EXTRA_CA_CERTS",
    # supervise.sh sets it for the leaf, so a full suite the leaf runs marks its wait on the full-run lock (#2380).
    "PYTEST_LEG_LOCK_WAIT_MARKER",
    # The reconcile leaf pushes (prompts/develop-reconcile.md); over an ssh remote its key is held by an agent. It
    # names a socket, not a secret, and a leaf can already reach gh's stored login under HOME, so it widens nothing.
    # GH_TOKEN, GITHUB_TOKEN and GIT_SSH_COMMAND stay out: a push that needs one names it in VERI_LEAF_ENV.
    "SSH_AUTH_SOCK",
    "IS_SANDBOX",
))
LEAF_ENV_PREFIXES = ("VERI_", "LC_")
VARIABLE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SET_NAMES = frozenset(("GIT_CONFIG_GLOBAL", "PYTHONDONTWRITEBYTECODE", "FORCE_PROMPT_CACHING_5M",
                       "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", "SHELL", "CLAUDE_CODE_SHELL",
                       "BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS"))
WITHHELD_NAMES = frozenset(("VERI_OAUTH_TOKEN", "VERI_OAUTH_TOKEN_FILE"))


def leaf_passes(name, added=()):
    """Whether the allow-list, the names `added` (VERI_LEAF_ENV's) or launch_spec's own names let `name` into a
    leaf's environment; never a name in WITHHELD_NAMES."""
    if name in WITHHELD_NAMES:
        return False
    return name in LEAF_ENV_NAMES or name in SET_NAMES or name in added or name.startswith(LEAF_ENV_PREFIXES)


def claude_mds(directory):
    """The project memory files Claude Code reads in `directory`: `CLAUDE.md`, `CLAUDE.local.md` and
    `.claude/CLAUDE.md`."""
    return [os.path.join(directory, "CLAUDE.md"), os.path.join(directory, "CLAUDE.local.md"),
            os.path.join(directory, ".claude", "CLAUDE.md")]


def above_top_level(toplevel):
    """The project memory files (`claude_mds`) of every directory above `toplevel` up to the root; none for None."""
    if toplevel is None:
        return []
    above = []
    directory = toplevel
    while os.path.dirname(directory) != directory:
        directory = os.path.dirname(directory)
        above += claude_mds(directory)
    return above


def top_level(directory):
    """The top level of the working tree holding `directory`, as `git rev-parse --show-toplevel` names it for a main
    tree or a linked worktree: the nearest directory at or above it holding a `.git` entry. None outside one. Read
    from the file system, so no process is started per leaf."""
    while True:
        if os.path.lexists(os.path.join(directory, ".git")):
            return directory
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        directory = parent


class UnmergeableSettings(Exception):
    """A caller's `--settings` value that is not a JSON object (a file path, say): `value`."""

    def __init__(self, value):
        super().__init__(value)
        self.value = value


def callers_settings(extra):
    """`(settings, rest)`: every JSON object the caller's arguments pass as `--settings <json>`, merged in order
    (a later key wins), since the CLI keeps only one `--settings` and the leaf already passes its own; and the
    arguments without those pairs. Raises UnmergeableSettings for a `--settings` value that is not a JSON object."""
    settings, rest, words = {}, [], list(extra)
    while words:
        word = words.pop(0)
        if word != "--settings" or not words:
            rest.append(word)
            continue
        value = words.pop(0)
        try:
            given = json.loads(value)
        except ValueError:
            given = None
        if not isinstance(given, dict):
            raise UnmergeableSettings(value)
        settings.update(given)
    return settings, rest


def with_search_ban(settings):
    """`settings` with the Bash search ban's PreToolUse entry added after the caller's own."""
    command = shlex.join([sys.executable, os.path.join(paths.scripts_of(__file__), "veri", "leaf_search_ban.py")])
    ban = {"matcher": "Bash", "hooks": [{"type": "command", "command": command}]}
    hooks = settings.get("hooks", {})
    return {**settings, "hooks": {**hooks, "PreToolUse": [*hooks.get("PreToolUse", []), ban]}}


def leaf_argv(binary, model, extra, excludes=()):
    settings, extra = callers_settings(extra)
    settings = with_search_ban(settings)
    argv = [binary, "-p",
            "--output-format", "stream-json", "--verbose"] + context_limits(excludes, settings)
    tools = tunables.read(run_pins.LEAF_TOOLS_SETTING, DEFAULT_TOOLS)
    if tools is not None and "--tools" not in extra:
        argv += ["--tools", tools]
    if model and "--model" not in extra:
        argv += ["--model", model]
    return argv + extra


def cloud_oauth_token(environ):
    """The `CLAUDE_CODE_OAUTH_TOKEN` a launch from `environ` must be given, else None: `VERI_OAUTH_TOKEN`'s value,
    or when that is unset or empty the content of the file `VERI_OAUTH_TOKEN_FILE` names, since Claude Code strips
    `CLAUDE_CODE_OAUTH_TOKEN` from every tool shell but passes `VERI_*` names, when `environ` holds no non-empty
    `CLAUDE_CODE_OAUTH_TOKEN`, in a cloud session or not."""
    if environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return None
    token = environ.get("VERI_OAUTH_TOKEN")
    if not token and environ.get("VERI_OAUTH_TOKEN_FILE"):
        try:
            with open(environ["VERI_OAUTH_TOKEN_FILE"]) as token_file:
                token = token_file.read()
        except OSError:
            return None
    return token or None


def leaf_environment(environ):
    """The names of `environ` the allow-list or its `VERI_LEAF_ENV` passes, stripped of the conductor's session
    variables, with the cloud OAuth token set."""
    added = environ.get("VERI_LEAF_ENV", tunables.default("VERI_LEAF_ENV")).split()
    env = {name: value for name, value in environ.items() if leaf_passes(name, added)}
    strip_session_env(env)
    token = cloud_oauth_token(environ)
    if token:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    return env


def as_cloud_uid(argv, env, environ):
    """`argv` run as CLOUD_UID, with `env` changed in place to suit that user."""
    pinned_scripts.trust(env, pinned_scripts.safe_directories(environ))
    command = ["setpriv", f"--reuid={CLOUD_UID}", f"--regid={CLOUD_UID}", "--clear-groups"] + argv
    with contextlib.suppress(KeyError):
        env["HOME"] = pwd.getpwnam("veri").pw_dir
    venv = env["VERI_VENV"] = tunables.venv_dir(environ)
    env["PATH"] = os.pathsep.join([GUARD, os.path.join(venv, "bin"), env["PATH"][len(GUARD) + 1:]])
    bundle = environ.get("NODE_EXTRA_CA_CERTS")
    if bundle:
        for name in ("SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "GIT_SSL_CAINFO", "CURL_CA_BUNDLE",
                     "REQUESTS_CA_BUNDLE"):
            env[name] = bundle
    return command


@dataclasses.dataclass(frozen=True)
class LeafCommand:
    """What the leaf's argv is made of."""

    binary: str
    model: str = ""
    extra: tuple = ()
    toplevel: str = None
    own_dir: str = None


@dataclasses.dataclass(frozen=True)
class LeafHost:
    """What the leaf's environment and user are made of."""

    git_path: str
    shell: str
    seconds: str
    coerce_marker: str = ""
    euid: int = None


def launch_spec(environ, command, host):
    """What a leaf is launched with, decided and not started: `(argv, env)`, a pure function of its inputs.

    `env` holds only the names of `environ` the allow-list or its `VERI_LEAF_ENV` passes (`leaf_passes`), stripped
    of the conductor's session variables, with the leaf's private git config, bytecode, caching, background-task,
    shell and Bash-tool timeout settings and the guard first on PATH; the shim's locale marker, when
    `host.coerce_marker` (its value, read by the caller) is "1", is removed together with PYTHONCOERCECLOCALE.
    `command.toplevel` is the leaf's working tree's top level (None: outside one), above which no `CLAUDE.md` is
    loaded; `command.own_dir`, when given, is a directory whose project memory files are not loaded either (the
    grader's). `host.seconds` is the hard cap as text: raises ValueError when it is not a whole number;
    UnmergeableSettings for a caller's `--settings` that is not a JSON object (`callers_settings`)."""
    env = leaf_environment(environ)
    env["GIT_CONFIG_GLOBAL"] = host.git_path
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["FORCE_PROMPT_CACHING_5M"] = "1"
    env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
    env["SHELL"] = env["CLAUDE_CODE_SHELL"] = host.shell
    cap_ms = str(int(host.seconds) * 1000)
    env.setdefault("BASH_DEFAULT_TIMEOUT_MS", cap_ms)
    env.setdefault("BASH_MAX_TIMEOUT_MS", cap_ms)
    env["PATH"] = GUARD + os.pathsep + env.get("PATH", "")
    if host.coerce_marker == "1":
        env.pop("VERI_SHIM_SET_COERCE", None)
        env.pop("PYTHONCOERCECLOCALE", None)
    own = [] if command.own_dir is None else claude_mds(command.own_dir)
    argv = leaf_argv(command.binary, command.model, command.extra, own + above_top_level(command.toplevel))
    if pinned_scripts.is_cloud_root(host.euid, environ):
        argv = as_cloud_uid(argv, env, environ)
    return argv, env


SIGNING_OPTIONS = {("gpg", "format"), ("gpg.ssh", "program"), ("user", "signingkey"), ("commit", "gpgsign")}


def without_signing(text):
    """`text`, a git config, with signing off for any user: its signing options dropped, `commit.gpgsign=false` last."""
    kept = []
    section = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            head = stripped[1:stripped.find("]")].split(None, 1)
            section = head[0].lower() + ("." + head[1].strip('"').lower() if len(head) > 1 else "")
        elif (section, stripped.split("=")[0].strip().lower()) in SIGNING_OPTIONS:
            continue
        kept.append(line)
    return "\n".join(kept) + "\n[commit]\n\tgpgsign = false\n"


def write_private_git_config(gitconfig, git_path, tree):
    """Writes the leaf's git config at `git_path` from `gitconfig`, when that is a file; for a cloud root's leaf,
    with signing off, `tree` (unless None) trusted and the file readable by any user."""
    if os.path.isfile(gitconfig):
        shutil.copyfile(gitconfig, git_path)
    if pinned_scripts.cloud_root():
        with open(git_path) as handle:
            text = handle.read()
        with open(git_path, "w") as handle:
            handle.write(without_signing(text))
            if tree:
                handle.write(f"[safe]\n\tdirectory = {tree}\n")
        os.chmod(git_path, 0o644)


def with_readable_ca_bundle(environ, tmpdir, temporaries):
    """`environ`, for a cloud root's leaf naming a copy of its CA bundle readable by any user, made in `tmpdir` and
    added to `temporaries`; None, after complaining, when the bundle cannot be copied."""
    bundle = environ.get("NODE_EXTRA_CA_CERTS")
    if not bundle or not pinned_scripts.cloud_root():
        return environ
    ca_fd, ca_path = tempfile.mkstemp(dir=tmpdir)
    os.close(ca_fd)
    temporaries.append(ca_path)
    if done_or_complained(bundle, shutil.copyfile, bundle, ca_path) is None:
        return None
    os.chmod(ca_path, 0o644)
    return {**environ, "NODE_EXTRA_CA_CERTS": ca_path}


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def read_prompt(path):
    data = sys.stdin.buffer.read() if path == "-" else read_bytes(path)
    return os.fsdecode(data.replace(b"\0", b"").rstrip(b"\n"))


def effective_timeout():
    """The hard cap in seconds as text: VERI_TIMEOUT, else the run's timeout pin (relative to the
    current directory), else the tunable's default. Raises leaf_timeout.Malformed for a bad pin."""
    seconds = tunables.read("VERI_TIMEOUT")
    issue = tunables.read("VERI_ISSUE")
    if not seconds and issue:
        with contextlib.suppress(OSError):
            seconds = leaf_timeout.settled("", issue)
    return seconds or tunables.default("VERI_TIMEOUT")


def complain(name, error):
    print(f"run-leaf.sh: {name}: {error.strerror}", file=sys.stderr)
    return 2


def done_or_complained(name, action, *args):
    """What `action(*args)` returns; None, after complaining of `name`, when it raises an OSError."""
    try:
        return action(*args)
    except OSError as error:
        complain(name, error)
        return None


def relay_redacted(source, stream_fd):
    """Writes `source` to stdout and `stream_fd` with every listed value redacted, one split across reads included."""
    held = b""
    while True:
        chunk = os.read(source, 65536)
        data = held + chunk
        cut = redaction.settled_length(data) if chunk else len(data)
        ready, held = redaction.redact_listed(data[:cut]), data[cut:]
        os.write(1, ready)
        os.write(stream_fd, ready)
        if not chunk:
            return


def launch_and_relay(command, env, prompt, stream_fd):
    """Launches the leaf, feeds it `prompt` and relays its stream to stdout and `stream_fd`: its exit status, or 2
    when it cannot be launched."""
    try:
        leaf = subprocess.Popen(command, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, env=env,
                                restore_signals=False)
    except OSError as error:
        return complain(command[0], error)
    with leaf:
        feed = getattr(leaf, "stdin", None)
        if feed is not None:
            previous = signal.signal(signal.SIGPIPE, signal.SIG_IGN)
            try:
                with contextlib.suppress(BrokenPipeError):
                    feed.write(os.fsencode(prompt))
                    feed.close()
            finally:
                signal.signal(signal.SIGPIPE, previous)
        relay_redacted(leaf.stdout.fileno(), stream_fd)
    return leaf.returncode


def prompt_from(path):
    """The prompt `path` holds; None, after complaining, when it cannot be read or is empty."""
    prompt = done_or_complained(path, read_prompt, path)
    if prompt == "":
        print(f"run-leaf.sh: {path}: the prompt is empty", file=sys.stderr)
        return None
    return prompt


def prepared_environment(git_path, tree, tmpdir, temporaries):
    """The environment the launch is decided from, once the leaf's git config and CA bundle are written; None,
    after complaining, when they cannot be."""
    gitconfig = os.path.join(os.environ["HOME"], ".gitconfig")
    environ = tunables.environment()

    def prepare():
        write_private_git_config(gitconfig, git_path, tree)
        return with_readable_ca_bundle(environ, tmpdir, temporaries)

    return done_or_complained(git_path, prepare)


def decided_launch(environ, extra, git_path, tree):
    """`launch_spec`'s `(argv, env)` for this process; None, after complaining, when it cannot be decided."""
    binary = tunables.claude_bin()
    model = tunables.read("VERI_LEAF_MODEL")
    shell = shutil.which("bash")
    coerce_marker = tunables.read("VERI_SHIM_SET_COERCE")
    own_dir = os.getcwd() if tunables.read("VERI_LEAF_SKIP_PROJECT_CLAUDE_MD") == "1" else None
    try:
        seconds = effective_timeout()
    except leaf_timeout.Malformed as bad:
        print(f"run-leaf.sh: {bad.path} must hold a whole number of seconds >= 1: '{bad.text}'",
              file=sys.stderr)
        return None
    try:
        return launch_spec(environ, LeafCommand(binary, model, extra, tree, own_dir),
                           LeafHost(git_path, shell, seconds, coerce_marker, os.geteuid()))
    except UnmergeableSettings as bad:
        print(f"run-leaf.sh: --settings {bad.value!r} is not a JSON object, so it cannot be merged into the"
              " leaf's one --settings", file=sys.stderr)
    except ValueError:
        print(f"run-leaf.sh: VERI_TIMEOUT is not a whole number: {seconds!r}",
              file=sys.stderr)
    return None


def warn_leaf_env():
    """Warns on stderr of the VERI_LEAF_ENV items that add nothing or pass a listed credential."""
    malformed = [item for item in tunables.get("VERI_LEAF_ENV").split() if not VARIABLE_NAME.fullmatch(item)]
    if malformed:
        print("run-leaf.sh: VERI_LEAF_ENV items that are not variable names, so they add nothing: "
              + " ".join(malformed), file=sys.stderr)
    for name in sorted(set(tunables.get("VERI_LEAF_ENV").split()) & set(redaction.listed_names())):
        print(f"run-leaf.sh: VERI_LEAF_ENV passes {name}, which VERI_REDACT_VARS names as a credential, to the"
              " leaf", file=sys.stderr)


def relayed_stream(launch, prompt, stream_fd, stream_path):
    """Runs the leaf `launch`, an `(argv, env)`: `(status, stream)`, the stream as read back from `stream_path`;
    None, after complaining, when it cannot be read."""
    status = launch_and_relay(*launch, prompt, stream_fd)
    os.write(1, b"\n")
    stream = done_or_complained(stream_path, read_bytes, stream_path)
    return None if stream is None else (status, stream)


def report_result(status, stream):
    """Writes the text extracted from `stream` to stdout: the exit code for the leaf's `status`."""
    text = stream.decode(sys.__stdin__.encoding, sys.__stdin__.errors)
    os.write(1, extract(text).encode(sys.__stdout__.encoding, sys.__stdout__.errors))
    if status and not stream:
        return 2
    return entry.to_contract(status)


def run_prompted(extra, prompt):
    """Launches a leaf on `prompt` with the caller's `extra` arguments, inside temporary files removed
    afterwards: the exit code."""
    tmpdir = os.environ.get("TMPDIR") or "/tmp"
    stream_fd, stream_path = tempfile.mkstemp(dir=tmpdir)
    git_fd, git_path = tempfile.mkstemp(dir=tmpdir)
    os.close(git_fd)
    tree = top_level(os.getcwd())
    temporaries = [stream_path, git_path]
    try:
        environ = prepared_environment(git_path, tree, tmpdir, temporaries)
        if environ is None:
            return 2
        launch = decided_launch(environ, extra, git_path, tree)
        if launch is None:
            return 2
        warn_leaf_env()
        relayed = relayed_stream(launch, prompt, stream_fd, stream_path)
        if relayed is None:
            return 2
    finally:
        os.close(stream_fd)
        for path in temporaries:
            with contextlib.suppress(OSError):
                os.remove(path)
    return report_result(*relayed)


def main(argv):
    if not argv or not argv[0]:
        print(USAGE, file=sys.stderr)
        return 2
    for name in tunables.pop("VERI_SHIM_DEFAULT_SIGNALS").split():
        signal.signal(getattr(signal, "SIG" + name), signal.SIG_DFL)
    prompt = prompt_from(argv[0])
    if prompt is None:
        return 2
    with contextlib.suppress(ValueError):
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(2))
    return run_prompted(argv[1:], prompt)

if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
