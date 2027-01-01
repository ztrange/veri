"""What a leaf's environment holds: the allow-list, the cloud OAuth token and the environment built from them."""
import redaction
import tunables
from session_env import strip_session_env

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
SET_NAMES = frozenset(("GIT_CONFIG_GLOBAL", "PYTHONDONTWRITEBYTECODE", "FORCE_PROMPT_CACHING_5M",
                       "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", "SHELL", "CLAUDE_CODE_SHELL",
                       "BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS"))
WITHHELD_NAMES = frozenset(("VERI_OAUTH_TOKEN", redaction.OAUTH_TOKEN_FILE))


def leaf_passes(name, added=()):
    """Whether the allow-list, the names `added` (VERI_LEAF_ENV's) or launch_spec's own names let `name` into a
    leaf's environment; never a name in WITHHELD_NAMES."""
    if name in WITHHELD_NAMES:
        return False
    return name in LEAF_ENV_NAMES or name in SET_NAMES or name in added or name.startswith(LEAF_ENV_PREFIXES)


def cloud_oauth_token(environ):
    """The `CLAUDE_CODE_OAUTH_TOKEN` a launch from `environ` must be given, else None: `VERI_OAUTH_TOKEN`'s value,
    or when that is unset or empty the content of the file `VERI_OAUTH_TOKEN_FILE` names, since Claude Code strips
    `CLAUDE_CODE_OAUTH_TOKEN` from every tool shell but passes `VERI_*` names, when `environ` holds no non-empty
    `CLAUDE_CODE_OAUTH_TOKEN`, in a cloud session or not."""
    if environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return None
    token = environ.get("VERI_OAUTH_TOKEN") or redaction.oauth_token_in_file(environ)
    return token or None


def leaf_environment(environ):
    """The names of `environ` the allow-list or its `VERI_LEAF_ENV` passes, stripped of the conductor's session
    variables, with the cloud OAuth token set."""
    added = environ.get("VERI_LEAF_ENV", tunables.default("VERI_LEAF_ENV")).split()
    env = dict(environ)
    strip_session_env(env)
    env = {name: value for name, value in env.items() if leaf_passes(name, added)}
    token = cloud_oauth_token(environ)
    if token:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    return env
