"""The commands a leaf prompt gives for running suites, read from the repository at <root>
(PRD 031.4's LG28, LG29; #4263).

Each command is taken from `[commands]` of veri.toml, then the CLAUDE.md line, then inference where there is one.
A run reads both files at its recorded branch base: <branch_base> when handed in, else the record of the run's
worktree.

Interface:
  own_tree(root=".")      whether <root> is veri's own tree: PYTEST_DIR is a directory there.
  own_tree_at(commit, root=".")
                          whether <commit> (a commit git resolves in <root>) is veri's own tree: it holds
                          PYTEST_DIR as a directory. What a script a verifier runs decides by, so a
                          working tree that adds the directory gains nothing.
  quiet_prefix(root=".")
                          the argv prefix `["sh", "-c", <script>, "sh"]` running the command <root>'s veri.toml
                          gives as `quiet`, else its CLAUDE.md declares as `veri: quiet test files: <quiet>`,
                          over the paths appended to it (the command
                          says no runner owns a path by exiting 2 and printing the line `no runner owns <path>`; a run
                          exiting 2 is repeated over the paths not refused so, until none is newly refused; the last run
                          gives the exit code, so any other refusal is still red, and the last line names those skipped;
                          when every path is skipped so, it exits 2 and the last line says there is no result), or
                          None when it declares none (never the inferred default) or <root> is veri's own tree. <root>
                          is a path or a detect_test_command.Project: with its claude_md (bytes, a branch base's
                          CLAUDE.md) that text is read in place of the file, and with its veri_toml (bytes, the same
                          commit's veri.toml) that one in place of the file's.
  lint_command(root=".", branch_base="")
                          the lint command as bytes, or None when the repo declares none: at <branch_base>, the `lint`
                          command of that commit's veri.toml, else its CLAUDE.md `veri: lint:` line; with nothing read
                          there (no <branch_base>, or <root> is no git tree), as detect-test-command.sh resolves it.
                          Raises BaseUnresolved as run_lines does.
  full_line(root=".", branch_base="")
                          the full test command a verifier runs, as bytes: the repo's all-tier command, read as
                          run_lines reads its lines (at <branch_base>, declared lines only, BaseUnresolved likewise),
                          or `the test command` when it declares none. In veri's own tree with no <branch_base> it is
                          the `all` command of veri.toml, else `make test`, no CLAUDE.md line read.
                          With <branch_base> the `all` command of that commit's veri.toml comes ahead of the line, as in
                          run_lines.
  run_lines(root=".", branch_base="")
                          (changed, one) as bytes: the command running the test files affected-suites.sh printed,
                          and the
                          one invocation for a single suite. In veri's own tree today's `make test TESTS="…"` text;
                          elsewhere the repo's one-test-file command (`one_file`, else the `veri: one test file:` line)
                          run once per path through `sh -c`, `"$1"`
                          being that path, or, when the repo declares none, its fast command once for both, so a
                          leaf never times a broader tier; only a repo declaring neither gets its all-tier command.
                          A declared quiet command (quiet_prefix) replaces the changed one, run over all paths at once.
                          Either declared command says no runner owns a path by exiting 2 and printing the line
                          `no runner owns <path>`; the `changed` run then reports the path as skipped and takes its exit
                          code from the files that ran, exiting 2 when none had a runner, any other refusal still red,
                          and a quiet run is run again over the paths not refused.
                          With <branch_base> (a hex commit name), the `veri: one test file:`, `veri: fast tests:`,
                          `veri: all tests:` and `veri: quiet test files:` lines are read from CLAUDE.md as it stood at
                          that commit, never from the working tree's, and only a line it declares counts: no tier is
                          inferred from other files. The one-test-file, fast, all and quiet commands of the
                          veri.toml that commit holds come ahead of their lines, the working tree's veri.toml never read
                          for them.
                          Whether <root> is veri's own tree is then read at <branch_base> too (the directory is in
                          that commit), so a branch that adds it gains nothing. Raises BaseUnresolved when <root> is a
                          git tree in which <branch_base> names no commit; a commit holding no CLAUDE.md reads as one
                          declaring nothing.
  argv(line)              the argv running the command line <line> (str): `["sh", "-c", <line>]` when its split words
                          hold a bare shell operator (control or redirection), else its split words.

Blindness: the only inputs are <root>'s files, as detect-test-command.sh reads them (veri.toml, then its CLAUDE.md
lines, first), and the veri.toml and CLAUDE.md git holds at <branch_base>, a commit name build-verify-prompt.sh
already takes and hex-checks. No other argument, option or environment variable reaches the result, so a builder
that fills it gains no input.
"""
import os
import re
import shlex

import detect_test_command
import git
import paths
import setting

PYTEST_DIR = paths.PY_TESTS
THOSE_PATHS = "<those paths>"
OWN = (os.fsencode('make test TESTS="%s"' % THOSE_PATHS), b'make test TESTS="<pytest file or node id>"')
UNDECLARED = b"the test command"
NO_RUNNER = "no runner owns"
NO_RESULT = "no result: no path had a runner"


def own_tree(root="."):
    return os.path.isdir(os.path.join(root, PYTEST_DIR))


def quiet_prefix(root="."):
    project = detect_test_command.project_of(root)
    if project.claude_md is None:
        if own_tree(project.root):
            return None
        project = project._replace(claude_md=detect_test_command.claude_md_of(project.root) or b"")
    command = detect_test_command.declared_command(detect_test_command.QUIET_TIER, project)
    if command is None:
        return None
    loop = ('while :; do o=$(exec 2>&1; %s "$@"); r=$?; printf "%%s\\n" "$o"; [ $r = 2 ] || break; n=$#; '
            'for f; do if printf "%%s\\n" "$o" | grep -qxF "%s $f"; then skipped="$skipped $f"; '
            'else set -- "$@" "$f"; fi; done; shift $n; [ $# -gt 0 ] && [ $# -lt $n ] || break; done; '
            '[ -z "$skipped" ] || { echo "skipped, %s:$skipped"; '
            '[ $# -gt 0 ] || echo "%s"; }; exit $r') % (os.fsdecode(command),
                                                       NO_RUNNER, NO_RUNNER, NO_RESULT)
    return ["sh", "-c", loop, "sh"]


class BaseUnresolved(Exception):
    """<branch_base> names no commit git can resolve in <root>."""


def _at_base(branch_base, root):
    """(a call giving the Project of <root> with CLAUDE.md and veri.toml, each b"" when the commit holds none; whether
    PYTEST_DIR is a directory) at <branch_base>; (one giving Project(root), own_tree(root)) when nothing is read
    there: no <branch_base>, or <root> is no git tree."""
    if not branch_base or not os.path.exists(os.path.join(root, ".git")):
        return lambda: detect_test_command.Project(root), own_tree(root)
    if not git.ok("rev-parse", "--verify", "--quiet", f"{branch_base}^{{commit}}", cwd=root):
        raise BaseUnresolved(branch_base)

    def held(name):
        return setting.held_at(root, branch_base, name) or b""

    def claude_md():
        name = "./" + detect_test_command.CLAUDE_MD
        if git.git("ls-tree", branch_base, name, cwd=root, capture_output=True).stdout.startswith(b"120000 "):
            return held(name)
        shown = git.git("show", f"{branch_base}:{name}", cwd=root, capture_output=True)
        return shown.stdout if shown.returncode == 0 else b""

    def project():
        return detect_test_command.Project(root, claude_md(), held(setting.FILE))

    return project, own_tree_at(branch_base, root)


def own_tree_at(commit, root="."):
    kind = git.git("cat-file", "-t", f"{commit}:{PYTEST_DIR}", cwd=root, capture_output=True)
    return kind.stdout.strip() == b"tree"


def lint_command(root=".", branch_base=""):
    project, _ = _at_base(branch_base, root)
    return detect_test_command.resolved("lint", "", project())


def full_line(root=".", branch_base=""):
    project, own = _at_base(branch_base, root)
    if own and not branch_base:
        declared = detect_test_command.toml_command(root, detect_test_command.ALL_TIER)
        own_full = b"make test"
        return own_full if declared is None else os.fsencode(declared)
    return detect_test_command.resolved(detect_test_command.ALL_TIER, None, project()) or UNDECLARED


def run_lines(root=".", branch_base=""):
    project, own = _at_base(branch_base, root)
    if own:
        return OWN
    project = project()
    one = detect_test_command.declared_command(detect_test_command.ONE_FILE_TIER, project)
    if one is None:
        changed = single = (detect_test_command.resolved("fast", None, project)
                            or detect_test_command.resolved(detect_test_command.ALL_TIER, None, project)
                            or UNDECLARED)
    else:
        command = os.fsdecode(one)
        loop = ('for f; do set -- "$f"; o=$(exec 2>&1; %s); r=$?; printf "%%s\\n" "$o"; '
                '[ $r = 0 ] && ran=1 || if [ $r = 2 ] && printf "%%s\\n" "$o" | grep -qxF "%s $f"; '
                'then skipped="$skipped $f"; else s=$r; ran=1; fi; '
                'done; [ -z "$skipped" ] || { echo "skipped, %s:$skipped"; '
                '[ -n "$ran" ] || { echo "%s"; exit 2; }; }; '
                'exit ${s:-0}') % (command, NO_RUNNER, NO_RUNNER, NO_RESULT)
        changed = os.fsencode("sh -c %s sh %s" % (shlex.quote(loop), THOSE_PATHS))
        single = os.fsencode('sh -c %s sh "<test file>"' % shlex.quote(command))
    quiet = quiet_prefix(project)
    if quiet:
        changed = os.fsencode("%s %s" % (shlex.join(quiet), THOSE_PATHS))
    return changed, single


def argv(line):
    shell_operators = frozenset({";", "|", "&", ">", "<"})
    tokens = shlex.shlex(line, posix=True)
    tokens.commenters = ""
    return ["sh", "-c", line] if shell_operators.intersection(tokens) else shlex.split(line)


def wrap_fast(command):
    if re.search(r"&&|[;|\n]", command):
        return f"sh -c {shlex.quote(command)}"
    return command
