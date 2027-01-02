"""The git history queries tests_frozen's record policy asks; it decides, this module only looks.

Interface:
  toplevel()                    the working tree's root, or None outside a repository.
  has_rev(rev)                  True when git can verify `rev`.
  current_branch()              the abbreviated HEAD ("HEAD" when detached, "" when git cannot say).
  text_at(rev, path, quiet=False)
                                the file's text at `rev`, "" when git cannot show it. quiet=True
                                swallows git's stderr; otherwise it reaches the caller's.
  kept_answers                  None, or a dict text_at, cases_at, paths_at, revisions, commit_of and
                                step_commits keep answers in; tests_frozen.main, replacement_proof.main and
                                verify_prompt_frozen_changes.section set and clear it.
  cases_at(rev, path)           {case name: body} of the file at `rev`; {} when the file is absent from a
                                readable `rev`; OSError ("git show <rev>:<path> failed: ...") when git
                                cannot read `rev` at all. Twin names keep the last body.
  revisions(path, since=None)   the shas of the commits that touched `path`, newest first; with `since`,
                                only those in since..HEAD. [] when git cannot log.
  revisions_of(tip, path)       revisions' answer over the history of the commit `tip` instead of HEAD's.
  paths_at(rev, directory)      the repo-relative paths of the files directly in `directory` at `rev` (git
                                ls-tree, not recursive; "" is the root); [] when git cannot list.
  paths_holding(rev, needle)    the repo-relative paths of the files at `rev` containing the literal `needle`
                                (git grep -F, from the current directory down); [] when none does or git
                                cannot search.
  paths_holding_escaped(rev, needle)
                                paths_holding's answer plus the files spelling `needle` with a backslash before
                                any of its characters (git grep -E).
  paths_changed(rev)            the repo-relative paths that differ between `rev`'s first parent and `rev`, a
                                rename as both of its paths; OSError when git cannot compare them.
  subject(rev)                  `rev`'s commit subject plus its newline; "" when git cannot log.
  changed_test_files()          test files that differ from HEAD (changed, then untracked), repo-relative, in
                                git's order; OSError ("git <diff|ls-files> failed: ...") when a listing fails,
                                since an empty answer would read as "no test files".
  changed_files()               every file that differs from HEAD, listed and failing as changed_test_files does.
  step_commits(step, issue)     the shas of the commits that are `step`'s own, from the committed ledger of
                                `issue`: after the latest commit that ticked any line before the one that
                                ticked `step`'s (HEAD for a step committed but not ticked). LookupError when
                                no committed ledger line of the step is found (no issue included); OSError
                                when a ledger log, show or rev-list fails.
  commit_of(rev)                the sha of the commit `rev` names; OSError when it names none.
  same_outside_tdd(tree, rev)   True when `rev` differs from `tree` in no file outside .tdd/; False when it does
                                or git cannot compare them.
  first_revision_with(needle, path)
                                the oldest commit whose change to `path` adds or removes an occurrence of
                                `needle` (git log -S); "" when none does or git cannot log.

Error modes: toplevel, has_rev, current_branch, revisions, paths_at, paths_holding,
paths_holding_escaped, subject, same_outside_tdd and first_revision_with turn a git failure into None / False /
[] / "" and raise only OSError when git cannot start. Every query runs in the current directory and runs git
through git.git, the runner veri shares, untouched: the caller owns the working directory.
"""
import codecs
import os
import subprocess

import git
import ledger
import run_dir
from case_reader import cut_cases, is_js_test_file, is_test_path

kept_answers = None
_DECODING = ("utf-8", "replace")


def toplevel():
    done = git.git("rev-parse", "--show-toplevel", stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return os.fsdecode(done.stdout).rstrip("\n") if done.returncode == 0 else None


def has_rev(rev):
    return git.git("rev-parse", "--verify", "-q", rev, stdout=subprocess.DEVNULL).returncode == 0


def default_branch():
    """origin's default branch as refs/remotes/origin/HEAD names it, asking no remote; GitFailed when it names none."""
    return git.required_default_branch()


def current_branch():
    done = git.git("rev-parse", "--abbrev-ref", "HEAD", stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                   stdin=subprocess.DEVNULL)
    return done.stdout.decode().strip()


def text_at(rev, path, quiet=False):
    texts = {} if kept_answers is None else kept_answers
    text = _kept(texts, rev, path)
    if text is None:
        shown = git.git("show", "%s:%s" % (rev, path), stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL if quiet else None)
        text = shown.stdout.decode(*_DECODING)
        if shown.returncode == 0 or _is_absent(rev, path):
            texts[rev, path] = text
    return text


def _is_absent(rev, path):
    listed = git.git("ls-tree", "--name-only", rev, "--", path, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return listed.returncode == 0 and not listed.stdout.strip()


def _kept(texts, rev, path):
    """The text `texts` holds for `path` at the commit `rev` names, under any spelling; else None."""
    if (rev, path) in texts:
        return texts[rev, path]
    others = [key[0] for key in texts if key[1] == path]
    same = (other for other in others if _commit_or_spelling(other) == _commit_or_spelling(rev))
    return next((texts[other, path] for other in same), None)


def _commit_or_spelling(rev):
    try:
        return commit_of(rev)
    except OSError:
        return rev


def cases_at(rev, path):
    kept = _kept(kept_answers or {}, rev, path)
    if kept is not None:
        return dict(cut_cases(kept))
    shown = git.git("show", "%s:%s" % (rev, path), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if shown.returncode != 0:
        # A file absent from a readable revision has no cases there; any other failure is no answer.
        if _is_absent(rev, path):
            shown.stdout = b""
        else:
            raise OSError("git show %s:%s failed: %s" % (rev, path, " ".join(os.fsdecode(shown.stderr).split())))
    text = shown.stdout.decode(*_DECODING)
    if kept_answers is not None:
        kept_answers[rev, path] = text
    return dict(cut_cases(text))


def revisions(path, since=None):
    return _once(("revisions", since, path), lambda: _log_shas(path, ["%s..HEAD" % since] if since else []))


def revisions_of(tip, path):
    return _log_shas(path, [tip])


def _log_shas(path, span):
    listed = git.git("log", "--format=%H", *span, "--", path,
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return os.fsdecode(listed.stdout).split()


def paths_at(rev, directory):
    return _once(("paths", _commit_or_spelling(rev), directory), lambda: _list_paths(rev, directory))


def _list_paths(rev, directory):
    listed = git.git("ls-tree", "--name-only", rev, "--", os.path.join(directory, "") or ".", stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL)
    return [unquoted(line) for line in listed.stdout.splitlines()] if listed.returncode == 0 else []


def unquoted(line):
    return os.fsdecode(codecs.escape_decode(line[1:-1])[0] if line.startswith(b'"') else line)


def _escaped_spellings(needle):
    return "".join(r"\\?" + ("\\" + char if char in r"\.[{()*+?^$|" else char) for char in needle)


def paths_holding(rev, needle):
    return _grep_paths(rev, "-F", needle)


def paths_holding_escaped(rev, needle):
    return _grep_paths(rev, "-E", _escaped_spellings(needle))


def _grep_paths(rev, kind, pattern):
    listed = git.git("grep", "-l", "-z", kind, "-e", pattern, rev, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return [name.removeprefix(rev + ":") for name in os.fsdecode(listed.stdout).split("\0") if name]


def paths_changed(rev):
    return _out("diff-tree", "-r", "-z", "--name-only", rev + "~1", rev).split("\0")


def subject(rev):
    shown = git.git("log", "-1", "--format=%s", rev, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return os.fsdecode(shown.stdout)


def first_revision_with(needle, path):
    listed = git.git("log", "--reverse", "--format=%H", "-S" + needle, "--", path,
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return next(iter(listed.stdout.decode().split()), "")


def changed_test_files():
    return [name for name in _changed_names()
            if is_test_path(os.fsencode(name)) or is_js_test_file(os.path.basename(name), os.path.dirname(name))]


def changed_files():
    return _changed_names()


def _changed_names():
    names = []
    for command in (("diff", "--name-only", "--no-renames", "-z", "HEAD"),
                    ("ls-files", "--others", "--exclude-standard", "--full-name", "-z", ":/")):
        done = git.git(*command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if done.returncode != 0:
            # A failed listing is no answer: an empty one would read as "no test files".
            raise OSError("git %s failed: %s" % (command[0], " ".join(os.fsdecode(done.stderr).split())))
        for raw in done.stdout.split(b"\0"):
            if raw:
                names.append(os.fsdecode(raw))
    return names


def _out(*argv):
    done = git.git(*argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode != 0:
        raise OSError("git %s failed: %s" % (" ".join(argv), " ".join(os.fsdecode(done.stderr).split())))
    return os.fsdecode(done.stdout)


def _once(key, read):
    kept = {} if kept_answers is None else kept_answers
    if key not in kept:
        kept[key] = read()
    return kept[key]


def commit_of(rev):
    return _once((rev, None), lambda: _out("rev-parse", "--verify", "--quiet", rev + "^{commit}").strip())


def same_outside_tdd(tree, rev):
    return git.git("diff", "--quiet", tree, rev, "--", ":(exclude).tdd").returncode == 0


def _phases_done(text):
    return bool(ledger.listed_phases(text)) and ledger.next_phase(text) is None


def _ledger_items_at(rev, path):
    return _once(("ledger", rev, path), lambda: ledger.items_at(rev, path))


def _own_range(step, path):
    revs = _once(("ledger log", None, path), lambda: _out("log", "--reverse", "--format=%H", "--", path).split())
    previous, last_tick, tick = set(), revs[:1], None
    for rev in revs:
        matched = _ledger_items_at(rev, path)
        texts = {ledger.unphased(m.group(2)): m.group(1) != " " or _phases_done(m.group(2)) for m in matched}
        ticked = {text for text, done in texts.items() if done}
        if step in ticked:
            pending = any(ledger.unphased(m.group(2)) == step and m.group(2).endswith(ledger.PENDING_MARK)
                          for m in matched)
            passed = (later for later in (revs[revs.index(rev) + 1:] if pending else ())
                      if any(ledger.unphased(m.group(2)) == step and not m.group(2).endswith(ledger.PENDING_MARK)
                             for m in _ledger_items_at(later, path)))
            return last_tick[0], next(passed, rev)
        if step in texts:
            tick = "HEAD"
        if ticked != previous:
            last_tick = [rev]
        previous = ticked
    return (last_tick[0], tick) if tick else None


def step_commits(step, issue):
    """The commits that are `step`'s own: after the latest commit that ticked any ledger line before the one
    that ticked `step`'s line, up to and including that one (HEAD for a step not ticked yet). The committed
    ledger of the step's own issue is the only record of which commit belongs to which step; a ticked line
    carries ledger.PENDING_MARK until its refactor passes, so lines are compared without it."""
    step = ledger.unphased(step)
    own = _own_range(step, run_dir.ledger(".", issue)) if issue else None
    if own:
        return set(_out("rev-list", "%s..%s" % own).split())
    raise LookupError("step %s: no committed ledger line of it was found, so which commits are its own is unknown"
                      % step)
