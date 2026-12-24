"""The private git config and CA bundle a leaf is given, and the complaint of an OSError met making or launching it."""
import os
import shutil
import sys
import tempfile

import pinned_scripts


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
