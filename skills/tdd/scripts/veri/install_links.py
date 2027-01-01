"""install-links.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import subprocess
import sys

import run_dir

LINKED = ("vdev", "vfile", "vgroom", "vhandoff", "vplan", "vpm")
RETIRED = ("vcoord", "vready", "vreport", "vstatus", "vstop")


def _veri_skills():
    skills = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
    return os.path.join(run_dir.main_tree(skills), "skills")


def _is_veri_link(link, veri_skills):
    return os.path.islink(link) and os.readlink(link).startswith(veri_skills + os.sep)


def _remove_retired(target, veri_skills):
    removed = []
    for name in RETIRED:
        link = os.path.join(target, name)
        if _is_veri_link(link, veri_skills):
            os.unlink(link)
            removed.append("/.claude/skills/" + name)
            print("removed " + name)
    return removed


def _create_links(target, veri_skills):
    for name in LINKED:
        link = os.path.join(target, name)
        if os.path.islink(link) and not os.path.exists(link):
            os.unlink(link)
        if not os.path.islink(link):
            os.symlink(os.path.join(veri_skills, name), link)
            print(name)


def _list_in_exclude(common, removed):
    exclude = os.path.join(common, "info", "exclude")
    os.makedirs(os.path.dirname(exclude), exist_ok=True)
    with open(exclude, "a+") as out:
        out.seek(0)
        listed = out.read().splitlines()
        if any(line in removed for line in listed):
            listed = [line for line in listed if line not in removed]
            out.seek(0)
            out.truncate()
            out.write("".join(line + "\n" for line in listed))
        for name in LINKED:
            entry_line = "/.claude/skills/" + name
            if entry_line not in listed:
                out.write(entry_line + "\n")


USAGE = "usage: install-links.sh [repo-root]"


def main(argv):
    root = argv[0] if argv else os.getcwd()
    done = subprocess.run(["git", "-C", root, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                          capture_output=True, text=True)
    if done.returncode != 0:
        print("install-links: not a git repository: " + root, file=sys.stderr)
        return 2
    target = os.path.join(run_dir.main_tree(root), ".claude", "skills")
    veri_skills = _veri_skills()
    os.makedirs(os.path.dirname(target), exist_ok=True)
    os.makedirs(target, exist_ok=True)
    for name in LINKED:
        link = os.path.join(target, name)
        if os.path.lexists(link) and not _is_veri_link(link, veri_skills):
            print("install-links.sh: not a veri link, left untouched: " + link, file=sys.stderr)
            return 2
    removed = _remove_retired(target, veri_skills)
    _create_links(target, veri_skills)
    _list_in_exclude(done.stdout.strip(), removed)
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
