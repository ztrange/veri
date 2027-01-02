"""Shared history helpers and names of the in-process rerecord-rebased cases (PRD 017.10)."""


# Names, not literals, in calls: a literal suite path reads as a nested run.
SUITE = "tests/test_suite.py"


GO_SUITE = "tests/suite_test.go"


LEDGER = ".tdd/ledger.md"


CASE = "def test_config_2552():\n    assert f() == %d\n"


EARLIER, CURRENT = "step one pins the config", "step two adds another"


def _write(root, files):
    for path, text in files.items():
        (root / path).write_text(text)


def _origin(root, fed_commits, files):
    """root holding tests/ and .tdd/, `files` committed as "base", which origin/main (default main) names."""
    (root / "tests").mkdir(parents=True)
    (root / ".tdd").mkdir()
    _write(root, files)
    repo = fed_commits(root=root, default="main")
    repo.add("tests")
    base = repo.commit("base")
    repo.ref("origin/main")
    return repo, base


def _commit(root, repo, subject, files):
    """As writing `files`, git add of each, and git commit -m <subject>."""
    _write(root, files)
    repo.add(*files)
    return repo.commit(subject)


def _rebase(root, repo, base, upstream, rebased):
    """As git checkout main, the `upstream` commits, git push origin main, git checkout work and git rebase
    origin/main, the branch's commits left as `rebased` states them; returns the pre-rebase head. A ledger on disk is
    the branch's last commit, before the rebase and after it."""
    if (root / LEDGER).exists():
        ledger = ("ledger", {LEDGER: (root / LEDGER).read_text()})
        _commit(root, repo, *ledger)
        rebased = [*rebased, ledger]
    before = repo.head
    repo.checkout(base)
    for subject, files in upstream:
        _commit(root, repo, subject, files)
    repo.ref("origin/main")
    for subject, files in rebased:
        _commit(root, repo, subject, files)
    return before


def _upstream_only(root, run_cli, tests_frozen, fed_commits, steps=(EARLIER, CURRENT), lib=True):
    """Step one pins CASE % 2 and, when `lib`, step two adds lib.py; upstream sets the case to 2, then 3, so the rebase
    drops step one (upstream holds its patch) and the case at HEAD is upstream's."""
    repo, base = _origin(root, fed_commits, {SUITE: CASE % 1})
    (root / SUITE).write_text(CASE % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=root)
    _commit(root, repo, "step one", {SUITE: CASE % 2})
    if lib:
        _commit(root, repo, "step two", {"lib.py": "one\n"})
    (root / LEDGER).write_text("".join("- [x] %s\n" % step for step in steps[:-1]) + "- [ ] %s\n" % steps[-1])
    before = _rebase(root, repo, base, [("upstream 2", {SUITE: CASE % 2}), ("upstream 3", {SUITE: CASE % 3})],
                     [("step two", {"lib.py": "one\n"})] if lib else [])
    return repo, before


OTHER_5365 = "def test_other_5365():\n    assert f() == 0\n"


def _kept(repo, run_cli, tests_frozen, record, before):
    old = record.read_bytes()
    ledger = repo / LEDGER
    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]
    return code, record.read_bytes() == old, after
