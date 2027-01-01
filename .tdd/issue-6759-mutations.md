# #6759: every rule still holds under the shared case

Each change was planted alone in its own scratch copy of `35fc0e3f65` (`git archive`, outside the worktree), and `pytest skills/tdd/scripts/tests/py/unit/test_shared_test_file_rules.py` run there. `<scratch>` stands for the copy's directory.

Unchanged copy: exit 0, `1 passed in 10.71s`.

The unused-helper rule has no list, and `FROZEN_OUTSIDE_THE_TIER` has no stale-entry check today, so none was added (call C3 of `specs/prd-071.md`).

## 1. Inline `#!/bin/sh` stub: a file breaking the rule

Planted: new file `skills/tdd/scripts/tests/py/unit/test_planted.py`:

```python
STUB = "#!/bin/sh\nexit 0\n"
```

Red, exit 1:

```
['unit/test_planted.py'] write their own #!/bin/sh stub: use stub_script.write_stub(path, body) instead. FILES_WITH_AN_INLINE_STUB only shrinks, never add to it
```

## 2. Inline stub: a list entry no longer needed

Planted: in `skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py`, the entry `"unit/test_smells_catalogue.py": "planted",` added to `FILES_WITH_AN_INLINE_STUB` (that file does not break the rule)

Red, exit 1:

```
['unit/test_smells_catalogue.py'] no longer hold an inline #!/bin/sh stub: remove them from FILES_WITH_AN_INLINE_STUB
```

## 3. Direct `git init`: a file breaking the rule

Planted: new file `skills/tdd/scripts/tests/py/unit/test_planted.py`:

```python
ARGV = ["git", "init"]
```

Red, exit 1:

```
['unit/test_planted.py'] run git init directly: build the repository with repo_builder.new_repo instead. FILES_RUNNING_GIT_INIT only shrinks, never add to it
```

## 4. Direct `git init`: a list entry no longer needed

Planted: in `skills/tdd/scripts/tests/py/unit/test_direct_git_init.py`, the entry `"unit/test_smells_catalogue.py",` added to `FILES_RUNNING_GIT_INIT` (that file does not break the rule)

Red, exit 1:

```
['unit/test_smells_catalogue.py'] no longer run git init directly: remove them from FILES_RUNNING_GIT_INIT
```

## 5. Local process fake: a file breaking the rule

Planted: new file `skills/tdd/scripts/tests/py/unit/test_planted.py`:

```python
import subprocess


def test_fakes(monkeypatch):
    monkeypatch.setattr(subprocess, "run", None)
```

Red, exit 1:

```
['unit/test_planted.py'] install their own fake on subprocess: use fake_processes.answers instead. FILES_WITH_A_LOCAL_PROCESS_FAKE only shrinks, never add to it
```

## 6. Local process fake: a list entry no longer needed

Planted: in `skills/tdd/scripts/tests/py/unit/test_local_process_fakes.py`, the entry `"unit/test_smells_catalogue.py": "planted",` added to `FILES_WITH_A_LOCAL_PROCESS_FAKE` (that file does not break the rule)

Red, exit 1:

```
['unit/test_smells_catalogue.py'] no longer install a fake on subprocess: remove them from FILES_WITH_A_LOCAL_PROCESS_FAKE
```

## 7. Local git helper: a file breaking the rule

Planted: new file `skills/tdd/scripts/tests/py/unit/test_planted.py`:

```python
def git(*args):
    return args
```

Red, exit 1:

```
['unit/test_planted.py'] define their own module-level git or _git: use repo_builder.git instead. FILES_WITH_A_LOCAL_GIT_HELPER only shrinks, never add to it
```

## 8. Local git helper: a list entry no longer needed

Planted: in `skills/tdd/scripts/tests/py/unit/test_local_git_helpers.py`, the entry `"unit/test_smells_catalogue.py": "planted",` added to `FILES_WITH_A_LOCAL_GIT_HELPER` (that file does not break the rule)

Red, exit 1:

```
['unit/test_smells_catalogue.py'] no longer define a module-level git helper: remove them from FILES_WITH_A_LOCAL_GIT_HELPER
```

## 9. Local repository builder: a file breaking the rule

Planted: new file `skills/tdd/scripts/tests/py/unit/test_planted.py`:

```python
def make_repo(path):
    return path
```

Red, exit 1:

```
['unit/test_planted.py'] define their own new_repo, make_repo, fixture_repo, commit_all: build repositories with repo_builder's new_repo and commit_all instead. FILES_WITH_A_LOCAL_REPO_BUILDER only shrinks, never add to it
```

## 10. Local repository builder: a list entry no longer needed

Planted: in `skills/tdd/scripts/tests/py/unit/test_local_repo_builders.py`, the entry `"unit/test_smells_catalogue.py": "planted",` added to `FILES_WITH_A_LOCAL_REPO_BUILDER` (that file does not break the rule)

Red, exit 1:

```
['unit/test_smells_catalogue.py'] no longer define a local repo builder: remove them from FILES_WITH_A_LOCAL_REPO_BUILDER
```

## 11. Fast-tier guard: a file under `unit/` starting a process

Planted: new file `skills/tdd/scripts/tests/py/unit/test_planted.py`:

```python
import subprocess


def test_runs():
    subprocess.run(["true"])
```

Red, exit 1:

```
<scratch>/skills/tdd/scripts/tests/py/unit/test_planted.py:5: starts a process through subprocess
unit/test_planted.py: named by the guard, inside the tier
```

## 12. Fast-tier guard: a guard-clean file outside the tier (placement)

Planted: new file `skills/tdd/scripts/tests/py/test_planted.py`:

```python
def test_adds():
    assert 1 + 1 == 2
```

Red, exit 1:

```
test_planted.py: guard-clean, outside the tier
```

## 13. Fast-tier guard: an `EXEMPTIONS` entry matching no file

Planted: in `skills/tdd/scripts/tests/py/fast_tier_guard.py`, `EXEMPTIONS = {}` made `EXEMPTIONS = {"unit/test_gone.py:4": "planted"}`

Red, exit 1:

```
exemption unit/test_gone.py:4 matches no file under <scratch>/skills/tdd/scripts/tests/py/unit
```

## 14. Unused helper: a public helper of `skill_sections.py` that nothing uses

Planted: appended to `skills/tdd/scripts/tests/py/skill_sections.py`:

```python

def planted_unused_helper():
    return None
```

Red, exit 1:

```
skill_sections.py has unused public helpers: ['planted_unused_helper']
```

## Two rules broken at once

These two copies are of `48739910ed`, each with both changes planted together; the shared case fails once and its message holds both.

## 15. Two files, each breaking a different rule

Planted: new file `skills/tdd/scripts/tests/py/unit/test_planted_stub.py`:

```python
STUB = "#!/bin/sh\nexit 0\n"
```

and new file `skills/tdd/scripts/tests/py/unit/test_planted_git.py`:

```python
ARGV = ["git", "init"]
```

Red, exit 1:

```
['unit/test_planted_stub.py'] write their own #!/bin/sh stub: use stub_script.write_stub(path, body) instead. FILES_WITH_AN_INLINE_STUB only shrinks, never add to it
['unit/test_planted_git.py'] run git init directly: build the repository with repo_builder.new_repo instead. FILES_RUNNING_GIT_INIT only shrinks, never add to it
```

Summary line: `1 failed in 10.50s`

## 16. A stale `EXEMPTIONS` entry beside a broken list rule

Planted: in `skills/tdd/scripts/tests/py/fast_tier_guard.py`, `EXEMPTIONS = {}` made `EXEMPTIONS = {"unit/test_gone.py:4": "planted"}`, and new file `skills/tdd/scripts/tests/py/unit/test_planted_git.py`:

```python
ARGV = ["git", "init"]
```

Red, exit 1:

```
['unit/test_planted_git.py'] run git init directly: build the repository with repo_builder.new_repo instead. FILES_RUNNING_GIT_INIT only shrinks, never add to it
exemption unit/test_gone.py:4 matches no file under <scratch>/skills/tdd/scripts/tests/py/unit
```

Summary line: `1 failed in 10.07s`
