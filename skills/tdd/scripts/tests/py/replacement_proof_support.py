"""Ledger lines and the fed-commits builder shared by the test_replacement_proof*.py files."""
import os

SEAM_DONE = ("- [x] wrap parse() in src/parse.py through bin/parse ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
             " ⟂ seam done ⟂ surround done\n")


REPLACEMENT_DONE = "- [x] the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧\n"


REPLACEMENT_OPEN = "- [ ] the new component writes a plan ⟦replacement⟧ ⟦criterion 1⟧\n"


MIGRATE = "move the callers and delete the region ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧"


MIGRATE_DONE = f"- [x] {MIGRATE} ⟂ migrate done ⟂ contract-b done\n"


MIGRATE_OPEN = f"- [ ] {MIGRATE}\n"


def make_fed_commits(fed_commits, fake_processes, tmp_path):
    """conftest's fed_commits, with `git add` and `git commit` landing in the fed log."""
    def start(branch):
        repo = fed_commits(branch=branch)

        def stage(paths, cwd):
            repo.add(*(os.path.relpath(os.path.join(cwd or tmp_path, path), tmp_path) for path in paths))

        def add(line, **kwargs):
            stage([word for word in fake.argvs[-1][2:] if not word.startswith("-")], kwargs.get("cwd"))
            return 0, "", ""

        def commit(line, **kwargs):
            argv = fake.argvs[-1]
            if "--" in argv:
                stage(argv[argv.index("--") + 1:], kwargs.get("cwd"))
            repo.commit(argv[argv.index("-m") + 1], all="-a" in argv)
            return 0, "", ""

        fake = fake_processes.answers({**repo.git_answers(), "git add": add, "git commit": commit})
        return repo
    return start
