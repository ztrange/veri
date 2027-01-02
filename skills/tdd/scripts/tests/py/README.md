# tests/py: the map of the test side

For an agent about to add or change a test. The production half has its own map, [`../../veri/README.md`](../../veri/README.md);
the test-writing contract (admission bar, case sizes, timeouts, the venv) lives in the "Testing idiom" section of the root
[`CLAUDE.md`](../../../../../CLAUDE.md), and the pytest leg's internals are stated here, in *The pytest leg*. `unit/test_tests_py_readme.py` fails when a helper
module or a conftest fixture has no bullet below, or a bullet names one that does not exist.

## Tiers and marks

| Tier | Mark | May do | Timeout | `make unit` | `make test` |
|---|---|---|---|---|---|
| small | none | no process, no repo listing, no real wait; `git` and `python3` refuse on its PATH, `gh` and `curl` always refuse | 30 s (`VERI_PYTEST_TIMEOUT`) | runs it, if its file is in `unit/` | runs it |
| medium | `@pytest.mark.process("<boundary>")` | starts a real process (git, a shim, a stub `claude`); the argument names the boundary observed | 90 s (`PROCESS_CASE_TIMEOUT`) unless it carries its own `timeout` mark | deselects it | runs it |
| tree audit | `@pytest.mark.tree_audit("<what it sweeps>")` | lists the repository's own directories | 90 s, as above | deselects it | runs it |
| serial | `@pytest.mark.serial("<reason>")`, besides any of the above | must not run beside a parallel load | as its size | by the rule above | runs in the leg's second pass, alone |

- Collection refuses an unregistered mark and a `process`, `tree_audit` or `serial` mark without its argument
  (`case_size_guards.pytest_collection_modifyitems`).
- `make unit` runs `-m "not process and not tree_audit"` over `tests/py/unit/` only, its workers drawn from T, the leg's
  budget (*The pytest leg*); `make test` runs
  everything under `tests/py/` through `tests/leg/pytest_leg.py`: the non-`serial` cases, then a second pass over the `serial` ones
  only when one was collected; veri's tree holds none (`unit/test_no_serial_case.py` fails naming the file and line of any), so it is one pytest session.
- The leg and the plugins it loads by name (`network_guard`, `small_case_guard`, `private_tmp_path`, `serial_seen`) live in
  `skills/tdd/scripts/tests/leg/`, beside `tests/py/` and outside its rootdir, never in the product package `veri/` (#4051);
  the TMPDIR it pins is `veri/leg_tmpdir.py`'s `PINNED_TMPDIR`, which run-conductor's free-space check reads too.
  `make test TESTS="<file or node id> ..."` runs only those, in the same invocation. The leg's internals: *The pytest leg* below; the test-writing contract: root `CLAUDE.md`, "Testing idiom".
- **A file lives in `unit/` only if `tests/py/fast_tier_guard.py` names none of its calls** (a process start, a real wait),
  enforced both ways by `unit/test_shared_test_file_rules.py`. So `make unit` runs `tests/py/unit/` only, and placement is judged per FILE:
  one case that calls `subprocess` (or sleeps) keeps every small case beside it out of `make unit`, and they run only in
  `make test` and in a leaf's `changed` run. So a file with a process case is split: its small cases move to `unit/test_<name>.py`,
  its process cases to `test_<name>_process.py`. Measured 2026-11-15 with `-m "not process and not tree_audit"`: the 22 files
  directly under `tests/py/` that are not `*_process.py` hold 121 small cases that `make unit` does not run. Left unsplit on
  purpose: `test_profile.py` (audits its own location), `test_detach_leaf.py` (its small cases all install a fake `Popen`),
  `test_event.py` (the journal's owners'), `test_conftest.py` (tests the fixtures; its ids are pinned), `test_parallel_conductors.py`,
  two files with one or two small cases, and files that hold only tree audits or only process cases. What the split taught: an
  unmarked case that goes through a local fake in front of a real process is not small; it lives with the process half until
  its fake is replaced by `fake_processes`.
- A `unit/` file may still hold marked cases (they are deselected by `make unit`): the guard sees calls, not marks.
- A new test file that starts no process and lists no repo directory goes in `unit/`; otherwise beside this file, a
  process-starting suite as `test_<name>_process.py` (the established route, 137 such files).

## Helper modules

Directly under `tests/py/`, beside `conftest.py`; import them flat (`from repo_builder import new_repo`).

- `caller_breaks_process_support.py`: The replacement-group repository and the plan and file texts the caller-breaks process cases share.
- `case_size_guards.py`: the admission guards (autouse fixtures that fail a small case which starts git or a test runner, lists a repo directory, forces a failure through permission bits ...), their exemption tables, `register_markers` and the collection hook; conftest imports every name, so `conftest.<name>` works.
- `diff_step_redundant_process_support.py`: the constants and `removal_repo` the `test_diff_step_redundant_*_process.py` files share.
- `diff_step_support.py`: the `Fake` script stand-in, `make_diff` (the body of the `diff` fixture) and the constants the `unit/test_diff_step*.py` files share.
- `dispatch_world.py`: `FakeWorld(*ticks, role_state=(), unreadable=False)`, a scripted in-memory adapter for `dispatch.World`; the keys a tick may carry are in its docstring.
- `event_roster.py`: `emitted_events()` (every event name emitted under `skills/`, found by scanning for the shell and in-process emit calls) and `documented_events(text)`; behind `unit/test_journal_event_roster.py`.
- `fast_tier_guard.py`: the fast tier's admission guard, `offences(root, exemptions, indexed)` names the lines of test files that start a process or wait; behind `test_fast_tier_guard.py`.
- `fed_history.py`: `FedHistory` and `feeder`, behind the `fed_history` fixture, and `FedCommits`, behind `fed_commits`: case_history's git queries answered from a table of named revisions (`ANSWERED`: `toplevel`, `has_rev`, `current_branch`, `text_at`, `cases_at`, `revisions`, `first_revision_with`, `changed_test_files`, `commit_of`, `step_commits`, `subject`, `changed_files`), every query it does not answer failing the case by name.
- `gh_login.py`: `answer_user(monkeypatch, login="veri-bot", returncode=0, stderr="")` says who is logged in: `github.gh_api` answers the path `user` with `login`, or, with a non-zero `returncode`, fails with it and `stderr`; every other path goes to the `gh_api` that was in place; returns the list that grows by one each time `user` is asked.
- `grade_prose_process_support.py`: What the grade-prose.sh process cases share: the stub claude, a requirements list and a unit's prose.
- `issue_worktree_process_support.py`: Scratch git repositories and the scratch-tree fixture the `test_issue_worktree_*_process.py` files share.
- `leaf_waits.py`: `leaf_started(read_pid, sleep, clock)` and `leaf_left(pid, alive, sleep, clock)`, waits on a real leaf bounded far above load delay; `sleep` and `clock` are injected so a small case drives them.
- `mutation_parity_process_support.py`: The veri module path the mutation_parity process cases mutate.
- `parallel_conductors_support.py`: The fake supervise.sh, the faked git, clock and kill, and the fixture builders that the `test_parallel_conductors*.py` files share.
- `pass_marker.py`: `write_pass_marker(root, step, head, tree="tree")` writes a check-earlier pass marker.
- `preflight_main_tree.py`: the autouse fixture `main_tree_from_the_listing`, which makes `run_dir.main_tree` answer the first worktree of a preflight case's `run_script` fake; a case file gets it by importing the name.
- `process_fake_detection.py`: `installs_a_subprocess_fake(source)` (text or parsed nodes), which test source installs its own fake on `subprocess`; behind `unit/test_local_process_fakes.py`.
- `process_fakes.py`: the `fake_processes` implementation (`installer`, `FakePopen`, `FakeProcesses`); its module docstring is the interface of the fake.
- `merge_queue_process_support.py`: The fake gh and git and the planting helper that the queued-merge.sh process files share.
- `rebase_onto_default_process_support.py`: the helper `_4922_table` the `test_rebase_onto_default_*_process.py` files share.
- `replacement_proof_support.py`: The ledger lines and the fed-commits builder the test_replacement_proof*.py files share.
- `repo_builder.py`: `new_repo(path, branch="main")`, `new_bare_repo(path, branch="main")` and `commit_all(repo, message, **files)`, throwaway real git repositories; the case carries `process("git ...")`. `new_repo` runs `git init` once per branch per worker and copies that template after (#3931): never `git init` in a case.
- `run_leaf_process_support.py`: Helpers shared by the `test_run_leaf_*_process.py` files: the workspace, the fake leaf and the stub claude.
- `run_conductor_process_clone_support.py`: what the `test_run_conductor_*_process.py` files share: the real skill clone, the caller repository and a claude that records its launch.
- `run_conductor_process_support.py`: what the `test_run_conductor_*_process.py` files share: the faked launch, pin, snapshot and process boundary.
- `resume_start_process_support.py`: The ledger path, plan text and git identity the resume-start.sh process cases share.
- `shim_audit.py`: `shim_problems`, `entry_bypass_problems`, `shim_source_problems` over `skills/tdd/scripts`; behind `test_shims.py`.
- `skill_edit_step_process_support.py`: The stub claude scripts, requirement lists and run helper the skill-edit-step.sh process cases share.
- `skill_leaf_env_support.py`: the `Probe`, the stage of linked scripts (`stage_recorder`) and the recorders the `test_skill_leaf_env*.py` files share.
- `skill_sections.py`: `section(skill, heading)`, `heading_window`, `plain`, `has` ... read a heading's slice of SKILL.md-like prose with markup stripped.
- `step_script.py`: `run_script(script, cwd, env)` runs the text of a workflow step's `run` with `bash -e`, as Actions does, and returns the finished process; the case carries `process("...")`.
- `stub_script.py`: `write_stub(path, body)` writes `#!/bin/sh\n` then `body`, sets mode 0755 and returns `path`: the one writer of a stub script a case puts in place of a real executable.
- `supervise_process_support.py`: Helpers the supervise.sh process cases share: the clean environment, the fakes and the stub leaves.
- `tree_index.py`: `TestFile`, `VeriModules(directory)` (every `*.py` of one directory by stem: `names`, `path`, `text`, `tree`), `tests_py_index_of(root)`.
- `verify_process_support.py`: The helpers, constants and autouse fixture the files split from test_verify_process.py share.

## conftest fixtures

- `tests_py_index`: session; every `test_*.py` under `tests/py` as a `TestFile`, read and parsed once. An audit that sweeps test files reads this, never `rglob` (`unit/test_tree_index_guard.py`).
- `veri_modules_index`: session; `VeriModules` over `veri/`, the same rule for audits of the production package.
- `repo_templates_under_basetemp`: session, autouse; points `repo_builder.TEMPLATE_ROOT` at the worker's `--basetemp`, where `new_repo` keeps the template it copies.
- `process_case_shim_has_a_floor_interpreter`: autouse; a `process` case that launches a `.sh` shim fails unless a python3 at the 3.12 floor is reachable.
- `shell_veri_home_runs_gains_no_entry`: session, autouse; lists `runs/` of the real veri home (`$VERI_HOME` as the shell had it, else `~/.veri`) at session start and fails the session at its end naming each entry that appeared.
- `hermetic_environment`: autouse; clears ambient `VERI_*`, `CLAUDE_*`, `GH_*`, `GIT_*` and locale, sets `LC_ALL=C`, `VERI_HOME`, `VERI_VENV` and a per-case `TMPDIR`, and refuses a test that writes to the inherited `TMPDIR` (when the checkout sits under it, the checkout's own files are excepted); at teardown it fails a case that left a new slug directory under `~/.veri/runs` of the session's starting `HOME`, naming the case and the path (new files in slug directories that existed at session start, such as another live run's journal, are not flagged).
- `wrong_test_route_reads_its_events_under_tmp_path`: autouse for `test_wrong_test_route*` files; a read of `.tdd/events.jsonl` from a working directory outside the case's `tmp_path` reads a log under `tmp_path` instead, so no run's own event log changes a route.
- `run_cli`: `run_cli(module, argv, stdin="", env=None, cwd=None) -> (code, stdout, stderr)`; drives a ported module's `main` in-process.
- `frozen_heap`: freezes the garbage collector's heap for the case (`gc.freeze()`), so a pytest session it starts in-process does not walk everything the run has loaded in the five full collections pytest ends a session with.
- `fake_processes`: `fake_processes.answers({prefix: answer})`; fakes every way `subprocess` starts a process (see `process_fakes.py`).
- `fed_history`: `fed_history((name, subject, {path: text}), ..., root=tmp_path, branch="main")`; feeds case_history from those revisions, oldest first, HEAD the last, the work tree being the real `root` (see `fed_history.py`).
- `fed_commits`: `repo = fed_commits(root=tmp_path, branch="main")`; a git index and commit log over the work tree (`repo.add(*paths)`, `repo.commit(subject, all=False)` naming revisions c1, c2, ..., `repo.mv(source, target)`, `repo.head`), each commit fed to case_history through `fed_history`, and the check-earlier pass marker's git calls answered by `fake_processes` (work-tree hash `fed-tree`, HEAD `repo.head`).
- `events`: `events.records(directory)` reads `.tdd/events.jsonl` without `ts` and `awake`; `events.unappendable`, `events.refuse_event_sh()`.
- `listing`: `listing(answers)` puts a stub `gh` on PATH that answers the open-issue and PR listings (`conftest.serve_through_gh`).

Also importable from conftest as plain names (not fixtures): `SCRIPTS`, `ROOT`, `INTERPRETER_VENV`, `script(path, body)`,
`fixture_root(root)`, `live_conductor(monkeypatch, run_tdd, issue)`, `serve_listing`, `issues_listing`, `listed`,
`started_for_real`, `supervised` / `run_supervised`, `REAL_RUN`, `REAL_POPEN`, and the `case_size_guards` names.

## How do I fake ...

| ... | Use |
|---|---|
| a process (git, gh, any command) | `fake_processes.answers({"git rev-parse": (0, "sha\n", "")})`; see `process_fakes.py`. Never `monkeypatch.setattr(subprocess, ...)`: `unit/test_local_process_fakes.py` lists the few files still allowed one and only shrinks |
| a real git repository | `repo_builder.new_repo` / `new_bare_repo` / `commit_all` in a `process("git ...")` case; a remote or a worktree stays in the test file |
| the clock, a sleep, a poll | inject `sleep` and `clock` as `leaf_waits` does; shrink the supervisor's windows with `VERI_HEARTBEAT`, `VERI_TOOL_IDLE`, `VERI_TIMEOUT`, `VERI_STUCK_RETRIES`; a real wait in a small case is refused |
| a `claude` leaf | `CLAUDE_BIN` pointing at a stub script written with `conftest.script` |
| dispatch's world | `dispatch_world.FakeWorld(tick, ...)` handed to `dispatch.step` / `dispatch.main` |
| GitHub answers | in-process: `fake_processes.answers({"gh ": ...})`, or the production `github` module's intent functions faked at the module; with a real shim: the `listing` fixture, or `conftest.serve_listing` (`VERI_GH_JSON`) |
| the event journal | the `events` fixture; `events.refuse_event_sh()` for a journal that cannot be written |
| a live conductor, a pid file | `conftest.live_conductor(monkeypatch, run_tdd, issue)` |
| the environment | `monkeypatch.setenv`, or `run_cli(..., env={...})`; `hermetic_environment` already cleared the ambient `VERI_*` |
| a check-earlier pass marker | `pass_marker.write_pass_marker` |
| SKILL.md prose | read through `skill_sections` |

## Audits that check a new test file

Run with `make test TESTS="skills/tdd/scripts/tests/py/<file> ..."`.

| Audit | Enforces |
|---|---|
| `unit/test_shared_test_file_rules.py` (rules: `test_fast_tier_guard.py`, with `fast_tier_guard.py`) | placement: a file the guard names stays out of `unit/`, a clean one lives in it; no offence in `unit/` past `EXEMPTIONS`, and no exemption matching no file |
| `unit/test_process_mark.py`, `unit/test_conftest_guards.py`, `case_size_guards` | marks carry their argument; an unmarked case starts no process, lists no repo directory, reads no process listing; exemption tables carry reasons |
| `unit/test_shared_test_file_rules.py` (list: `unit/test_local_process_fakes.py`) | no new file installs its own fake on `subprocess` |
| `unit/test_shared_test_file_rules.py` (list: `unit/test_local_git_helpers.py`) | no new test file defines a module-level `git`/`_git`; new cases use `repo_builder.git` |
| `unit/test_shared_test_file_rules.py` (list: `unit/test_direct_git_init.py`) | no new file runs `git init` directly: a scratch repository is built with `repo_builder.new_repo` |
| `unit/test_git_callers.py` | no new `veri/` module starts git other than through `veri/git.py`; `MODULES_RUNNING_GIT_DIRECTLY` only shrinks |
| `unit/test_shared_test_file_rules.py` (list: `unit/test_local_stub_scripts.py`) | no new file holds a `#!/bin/sh` string literal: a stub is written with `stub_script.write_stub` |
| `unit/test_tree_index_guard.py` | a `tree_audit` case reads test files and `veri/` through `tests_py_index` / `veri_modules_index`, never `rglob` or its own `ast.walk` |
| `unit/test_module_importers.py` | every helper module here has an importer besides its own suite |
| `unit/test_tests_py_readme.py` | every helper module and conftest fixture has a bullet above, and no bullet names a missing one |
| `unit/test_shims.py` | shell shims are the canonical `exec python3` form (for a new script, see "Adding a script" in the production README) |

## Testing idiom details

Moved from the root `CLAUDE.md`, which keeps the headline rules.

- **Hermetic cases.** The autouse `hermetic_environment` fixture in `tests/py/conftest.py` makes a case hermetic from ambient `VERI_*`.
  It also sets `VERI_EVENT_STRICT=1`, so a case that writes an event `veri/event_table.py` does not allow (an undeclared name or key,
  a missing required key, a value that breaks its key's declared format, or an empty value where none is allowed) gets exit 2 from
  `event.sh`/`event.mark_at`; a run's conductor never carries it. pytest's own exit code is trusted: 0 only when every collected test
  passed, 5 when none were collected. Nothing under `tests/` ends in `.test.sh`.
- **The leg.** `make unit` and `make test` each run one `pytest` invocation over `tests/py/` (`make unit`: `tests/py/unit/` only),
  launched by `skills/tdd/scripts/tests/leg/pytest_leg.py` on `$VERI_VENV/bin/python3` (default `~/.veri-tools/venv`, from
  `make install-dev`; else PATH's `python3`). The leg and its plugins under `tests/leg/`, and the `veri/` modules, are production,
  not test files, for every check that splits a change into the two (`case_reader.is_test_path`: the production freeze, the red-leaf
  restore, the transform freeze), in veri's own tree only. Admission rule: no process but the interpreter.
- **Timeouts.** Each case times out at 30 s (`VERI_PYTEST_TIMEOUT`, `@pytest.mark.timeout(n)`); a `process` case, or a `tree_audit`
  case, with no `timeout` mark of its own, at 90 s (`PROCESS_CASE_TIMEOUT` in `tests/py/conftest.py`), since load stretches a real
  process and a tree audit's cost scales with the whole tree. An explicit mark wins. A wait inside a case bounds itself below
  `VERI_PYTEST_TIMEOUT`, or its failure path is unreachable because pytest-timeout fires first.
- **Case sizes** (#1259, #1513). An unmarked case is small: `git` and `python3` refuse on its PATH (save `python3` on a `veri/`
  module). A case that starts a real process carries `@pytest.mark.process("<boundary>")`; one that lists a repo directory outside
  its `tmp_path` carries `@pytest.mark.tree_audit("<what it sweeps>")`. Collection refuses either without an argument, and any
  unregistered mark. `make unit` deselects both; `make test` runs all. `gh` and `curl` always refuse. Drive a ported script's CLI
  in-process with `run_cli(module, argv, stdin="", env=None, cwd=None)`, which returns `(code, stdout, stderr)`.
- **A script ported to Python follows one convention; `status.sh` is the worked example** (#634). Its logic is a module of
  `skills/tdd/scripts/veri/`, and its `.sh` entry point a `/bin/sh` shim that `exec`s `python3` on it: `$VERI_VENV/bin/python3`
  (default `~/.veri-tools/venv/bin/python3`) when it meets the 3.12 floor (`VENV_FLOOR`), else the `python3` on PATH when that does,
  else exit 2 naming each interpreter tried, its source and its version. The shim holds no Python source (no heredoc, no
  `python3 -c`). Its tests live in `tests/py/unit/test_<module>.py` (`tests/py/test_<module>.py` when the guard names it), faking
  only process boundaries; its entry-point contract cases sit in `tests/py/test_<module>_process.py`.
- **Per step, which files run.** The red and refactor leaves run the test files covering the files the step changed, as
  `affected-suites.sh` prints them, with the `veri: one test file:` command (`make test TESTS="<those paths>"` here): the `changed`
  tier. `develop-green`, verify-green, verify-refactor, the transform verifier and the diff phase's leaf and verifier run the fast
  tier plus that `changed` run; a revise leaf runs the tiers of the phase it redoes. No leaf or verifier runs more than the fast tier
  plus the `changed` run (the `affected` tier is gone), save the rebased-tip leaves (`develop-rebase`, `develop-reconcile`,
  `verify-rebase`) and the suite-repair verifier, which run the full suite. `affected-suites.sh` never widens: a changed file no rule
  places adds nothing and is named on stderr, left to the full suite. A changed `veri/<m>.py` (or `tests/leg/<m>.py`, or its
  `<m>.sh` shim, `-` read as `_`) lists `tests/py/test_<m>.py`, `unit/test_<m>.py` and `tests/py/test_<m>_process.py` where they
  exist, and every `tests/py/test_*_process.py` that imports or runs it by name (`veri.<m>`, `<m>.py`, `<m>.sh`, or the name of any
  shim whose `exec` line names `veri/<m>.py`, as a whole word), so a process file needs no name map; when no process file names it,
  it lists those naming a module that imports it directly, one hop and no further (#4425). In veri's own tree a range changing any
  `.py` file, a test file included, also lists `tests/py/test_ruff_tree_audit_process.py`, the ruff gate. A changed `veri/*.py` or
  `veri/README.md` lists `unit/test_index_names_match_use.py`; a changed `tests/py/test_*.py` or `unit/test_*.py`,
  `unit/test_local_stub_scripts.py`.
- **How a run is reported.** Each run goes through `timed-test-run.sh`, which saves the whole output under the worktree's
  `.tdd/test-runs/` and never hands a leaf the runner's raw stream. A project that declares `veri: quiet test files:` gets that
  command, over the paths, as the `changed` run's command, its output reaching the leaf unchanged (its exit 2 reported as a broken
  run, never a test failure); without the line the leaf gets the exit code, at most the last 20 lines and the saved file's path.
  veri's own tree keeps `make test TESTS="<those paths>"`, since its leg needs make's offline environment, and a bounded report: the
  counts, at most 10 failing cases each with its first failure line, how many it cut, and the saved file's path; its own quiet line
  is what `detect-test-command.sh` and `/vinstall` read. A green run is reused, not rerun, on the same tree, command and venv lock
  (#4860; `SCRIPTS.md`, `affected-suites.sh`).
- **The full suite.** `make test` runs once per PR before the PR is readied, again per repair step a red result appends (#539), and
  on the rebased tip if the Draft PR step rebased (#1026), unless `rebased-tip-suite.sh` prints `ci`, the default where a workflow
  triggers on pull requests, which leaves that tip's run to CI. Where `branch-suite.sh` prints `ci`, by the same default, the run
  before readying is not made either: CI's run on the readied PR is the PR's full suite, and a red one gets the one `⟦ci-repair⟧`
  step.
- **Injection.** Tests inject rather than wait on a real model or clock: `CLAUDE_BIN` swaps in a stub,
  `VERI_HEARTBEAT` / `VERI_TOOL_IDLE` / `VERI_TIMEOUT` / `VERI_STUCK_RETRIES` shrink the supervisor's windows,
  `VERI_FETCH_RETRY_SLEEP` the ref-lock retry; hence every tunable is read as `${VAR:-default}`.
- **Behaviour only.** A suite asserts outputs, exit codes, files and events, never process counts, fork counts or timings (observe
  those with `make profile`, report them in the PR body). When a call count is the behaviour, the code calls one wrapper and the test
  swaps in an in-process spy, never a PATH shim counting processes.

## The pytest leg

`skills/tdd/scripts/tests/leg/pytest_leg.py` launches every `make unit` and `make test`. What a test author needs (case
sizes, timeouts, the admission bar) is in the root `CLAUDE.md`'s "Testing idiom"; what follows is the leg's own machinery.
Its two passes, and why `make test` on veri is one session, are in *Tiers and marks* above.

**Two passes.** When both passes run, the leg's output ends with one line totalling them,
`<named> named, <run> run, <passed> passed, <failed> failed across both passes`, not the second pass's `N deselected` line.
A `--subset` run handed a `-m` exits 1, printing `<n> unselected: named cases that neither pass ran (<targets>)`, when a named
target (file, directory or node id) holds cases its `-k` keeps of which neither pass ran one; a case its own `-m` or `-k`
deselects from a target that did run never counts (#3554). The serial pass is handed only the test files that hold a `serial`
case, as pass 1 recorded them (rootdir and ini file kept, so case ids read the same), and the totals line and every refusal
read as if it had collected everything; a target naming a case (`::`), or no record, leaves it collecting the whole selection.

**The idle window.** A per-case timeout cannot fire once no case runs, so a leg in which no case starts or reports for
`VERI_PYTEST_IDLE` seconds (default 1200, above the longest timeout mark, 900) ends itself (#4254): it writes its own threads'
stacks and, through SIGUSR1, each worker's to stderr, ends its workers (TERM, then KILL by pid after `VERI_PYTEST_TERM_GRACE`
seconds, default 5), prints one stderr line naming the idle time and the last case it saw, and exits 2; a leg sent TERM or
HUP ends its workers the same way and exits 128 + the signal's number without waiting on xdist's worker teardown. Either way it removes its `~/.veri-pytest-legs`
entry and releases the full-run lock first. A case may run silently for as long as its timeout, so a `VERI_PYTEST_TIMEOUT`
(or a timeout mark) above `VERI_PYTEST_IDLE` lets the idle window end a leg whose slow case is still running; keep the window
above every timeout.

**The run directory.** Each leg runs its cases under one `veri-pytest-*` run directory and removes it, the case
directories under it included, when it ends. `VERI_PYTEST_KEEP_RUN_DIR=1` (default `0`; any other value cleans up) leaves
that directory in place, its bytecode mirror still removed. CI's `make test` step sets it (#4855): a runner is discarded
after the job, and removing thousands of case directories after the last case was 8-13 s of the job's wall time. A leg
started inside a case still cleans up, since `hermetic_environment` clears ambient `VERI_*`.

**The bytecode cache** (`PYTHONPYCACHEPREFIX`, at `VERI_PYCACHE`, default `${TMPDIR:-/tmp}/veri-pycache-<uid>`, which the
Makefile sets when unset) persists between runs. `make test` and `make unit` create it with mode `0700` and refuse, exit 2
before any suite, one that is not a directory owned by the current user and writable by neither group nor others, a symlink
included, or whose parent group or others can write without the sticky bit, naming the path and the fix: remove it, or set
`VERI_PYCACHE`. A manifest of source hashes keeps a changed module, a same-second mutation included, from being served a
stale `.pyc`: before importing, the leg drops every `.pyc` the manifest does not vouch for by the hash of its source, and
`.opt-N` files always; a pytest-rewritten `.pyc` is vouched for like any other, recorded only when its header carries its
source's mtime and size and the source did not change after the run began (#1127, #2054). Sources a case creates under the
run's `veri-pytest-*` scratch directory leave their `.pyc` under that path mirrored in the prefix, so after a run the leg
removes the mirror of its own run directory, and the sweep of a dead run (pid no longer answering `kill 0`) removes that
run's mirror with its directory; a tree that does not resolve to exactly such a mirror inside the prefix, or whose run it
cannot prove dead, is left alone. A shim run has no manifest, so `shim-python.sh` clears the prefix and sets `PYTHONDONTWRITEBYTECODE=1`, and
`veri/pycache_prefix.py`, which a module's first line runs before any veri import, compiles veri's modules from source: the
run neither reads nor poisons a cache (#2406, #2439), while the standard library keeps its own `.pyc` files, since a prefix
would recompile them on every start. A veri module run directly as `python3 <module>` with bytecode writing on takes the
shared prefix from the same file, but only when it is a directory, not a symlink, owned by the current user and writable by
neither group nor others, in a parent group and others cannot write unless it has the sticky bit (as `/tmp` does), created
with mode `0700` when absent; otherwise it sets no prefix, compiles veri's modules from source and says why on stderr
(#3965). A `PYTHONPYCACHEPREFIX` the caller exported is honoured by the interpreter for the standard library before that
check can run, so the check covers veri's own modules and `make`'s guard covers a `make` run.

**The workers budget, T.** Every `make` leg on the machine, whoever ran it (a conductor's leaf, a lane, a review, a hand
`make`), counts its xdist workers against one budget, T: the ceiling `make ceiling` records on line 1 of
`~/.veri-test-ceiling` (`VERI_TEST_CEILING_FILE`) when that is a whole number of at least 2; with no such record (CI, a new
machine, a malformed or unreadable file) the physical cores on macOS, the CPU-affinity count elsewhere, never below 2, and
the leg says so in one stderr line naming the file and `make ceiling` (PRD 036.4).

- **The cap.** When a cap is set, T is min(that value, the cap on line 1 of `~/.veri-test-cap` (`VERI_TEST_CAP_FILE`)), a
  file the human writes and nothing in veri changes; one the leg cannot use (unreadable, or line 1 not a whole number of at
  least 2) is one stderr line and no cap, and a wait against the cap names the cap file (PRD 036.11).
- **A load timeout**, cases of two test files timing out within `VERI_LOAD_WINDOW` seconds (default 600) across the
  machine's legs, as each leg that claimed its workers appends them to `~/.veri-test-timeouts` (`VERI_TEST_TIMEOUTS_FILE`),
  lowers T by 2, never below 2, at most once per window, through `~/.veri-test-load` (`VERI_TEST_LOAD_FILE`): while it holds
  a whole number of at least 2, every leg's T is the lesser of that and its T without it, and nothing in veri raises it back
  but `make ceiling`'s exit 0 or `skills/tdd/scripts/test-ceiling.sh --forget`, each removing the file, or the human
  removing it (PRD 036.7, #5387).
- **The lanes' needs.** While any lane's budget entry is unexpired, T is min(the ceiling or core fallback, lowered by the
  cap and a load timeout, the sum of the live lanes' needs), never below 2, each need max(N, live conductors) ×
  `VERI_CONDUCTOR_TEST_WORKERS` (default 2), written by `dispatch.sh` at each poll and by `role-state.sh dev set n`, and kept
  under `~/.veri-test-budget` (`VERI_TEST_BUDGET_DIR`) for `VERI_TEST_BUDGET_TTL` seconds (default 3600) after the last
  write; an expired, malformed or unreadable entry adds nothing, and a wait below the ceiling names each lane and its need
  (PRD 036.5). An `auto` lane's need (`n=auto`, PRD 036.6) is C, the capacity before this narrowing, so it never narrows T.
- A narrower T never ends or shrinks a running leg: it binds the next leg to start.

**The core wait.** Cases run across pytest-xdist workers out of T: `make unit` and a `make test TESTS=…` subset min(4, the
workers of T other running legs leave free) (each worker pays its own start-up; `make unit` hands the leg `--cap=4`, a
subset's `--subset` caps it at 4), a full `make test` every free worker (#2100), and a leg of any kind that finds fewer than
2 free waits instead of starting (PRD 036.1, 036.3, 036.4): it says so once on stderr, naming T and its source (the ceiling
record, the core fallback, or the cap file beside them), the workers in use and the pids holding them, writes the same wait
marker a full-run lock waiter writes (below), so a supervised leaf's hard timeout and silence window are frozen while it
waits (a marker it cannot write is one stderr line and the wait goes on unmarked; one already gone when the wait ends is no
error; TERM or HUP mid-wait removes it), and records the wait as a `core-wait` event with its seconds; a full run takes the
lock before it waits for cores.

**Leg registration.** Each leg registers its pid, count and start time under `~/.veri-pytest-legs` (`VERI_PYTEST_LEGS`), and
an entry holds a share only while its pid runs under that start time: a dead or reused pid, an entry with no start time (an
older leg's), a malformed one and one whose start time ps cannot read hold none, and only one whose pid is gone or proven
reused is removed. An entry carries line 3 `leaf` when the leg was claimed with `PYTEST_LEG_LOCK_WAIT_MARKER` set, a
supervised leaf's leg; W_other, the workers of the live entries without it, includes every 2-line entry (an older leg's
too, which errs low on an `auto` lane's N, the safe side), and is what `dispatch.sh` subtracts from T under `auto`.
`VERI_PYTEST_WORKERS=<n>` exported by the caller overrides both, used as given, never waiting,
registering or reading the record or the cap; `1` runs serially (#2053). A waiting leg also registers its wait, until it
starts, under `~/.veri-pytest-legs.waiting` (`VERI_PYTEST_WAITERS`): its pid's start time and the workers it waits for,
holding no share of T, read by the same start-time rule, and removed when it registers, exits or is ended by TERM or HUP.
`dispatch.sh` counts those entries at every poll and turns a queue growing across `VERI_QUEUE_POLLS` polls (default 3) into
one `queueing` notice (PRD 036.9).

**Refusals and escaping errors.** Three refusals, exit 2 before any suite: pytest or pytest_timeout not importable (stderr
names `make install-dev`), or Python older than the 3.12 floor. Any other error escaping the leg (registering it, taking the
full-run lock, checking or recording the bytecode cache) is one stderr line naming it, never a traceback, and exit 2, except
that a failing run keeps its exit 1.

**The full-run lock.** At most one full `make test` runs per machine (#2195): a second waits, naming the holder's pid and
working tree on stderr, before its suites start, so the wait counts toward no per-case timeout. The lock is an `flock` held
for the whole run, so a dead holder's lock is taken over; a run nested under the holder (`PYTEST_LEG_FULL_LOCK_HOLDER`) skips
it, and neither `make unit` nor a `make test TESTS=…` subset (`--subset`) ever waits on it. Release empties the lock file, so
it names a pid only while held. By that rule a live holder that never releases blocks the waiter without bound: the wait
counts toward no timeout that could bail it, a supervised leaf's hard timeout and silence window included (#2380). A waiting
leg marks its wait with a file naming its pid and start time; a supervisor ignores a marker whose waiter is no longer alive
under that start time, so its hard timeout and silence window run, while an empty marker (an older leg's) still freezes them
(#3989). `VERI_TEST_LOCK=0` turns the lock off. A verifier's full run takes the lock like any other, and a verifier that
breaks the lock code still cannot hang on it.
