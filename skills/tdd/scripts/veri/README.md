# veri/ — interface index

The Python half of veri's scripts: each `<name>.sh` in `skills/tdd/scripts/` is a `/bin/sh` shim that execs
`veri/<name>.py`. Modules import their siblings flat (`import git`, `from ledger import ledger_path`) because they
run as scripts, and never relatively or as `veri.x`, with no `try/except ImportError` fallback: tests name a module `veri.x`
but get the same object as flat `x` (the finder in `tests/py/conftest.py`). `tests/py/unit/test_flat_sibling_imports.py`
(a tree audit) fails otherwise. The pytest leg and its plugins are test plumbing and live outside `veri/`, in
`skills/tdd/scripts/tests/leg/` (#4051).
`entry.run(main, argv)` is the one `__main__` path: it turns an uncaught exception into exit 2. Exit codes 0/1/2/3 are
the API; they are defined in the root `CLAUDE.md`.

This file indexes `veri/` by **group**, then by module. Within a group, the entry modules (each with a `<name>.sh`
shim) and the modules nothing shares are listed in one line each; the **shared modules** (imported by two or more other
modules here) must also have a `## <module>` section naming what other modules use; any other module may have one. A
test (`tests/py/unit/test_veri_interface_index.py`, a tree audit: `make test` runs it, `make unit` does not) fails when
a module is in no group or in two, when a listed name does not exist, when a shared module lacks a section or a section
sits outside its module's group, when a group imports against the directions below, when a module reads a sibling's
underscore name, or when a module has no docstring. Related names share a line where the list would otherwise pass
about twelve lines.

# Groups

- **Foundations**: What every module stands on: the one `__main__` path and exit contract, script paths, the `VERI_*` tunables, git, starting a process detached, the bash and Python floors, the session environment, JSON/Markdown reading, the reading of a leaf report's `KEY:` lines and the reading of test and requirements sources, version tag names, and the `bypassPermissions` probe and the permission settings it reads.
- **Run state and journal**: Where a run lives on disk, its journal of events and its pin files, the redaction of secrets from text veri hands GitHub, whether it is live, stuck or ended, how it is stopped, and the reading of a project's `veri.toml`, at a run's recorded branch base.
- **Ledger and plan**: The ledger of a run: reading its steps and finding the next one to do, growing, dropping and reordering them, the replaces-case steps, and checks of the plan itself. Ticking a step is in Frozen tests and case history (`tick_ledger` imports `tests_frozen`, which this group may not).
- **Leaf launch and supervision**: How a leaf is launched through the supervisor, detached, waited for and timed, and how its stream log is read.
- **Prompts and leaf reports**: What a leaf is told (the prompt builders) and what it answers (the `KEY: value` report and the readers of each leaf's report), and the test cases a diff step deleted or a run pinned.
- **Verdicts and verification**: The verifier and adjudicator legs: run the blind verifier, parse its verdict, compare rejects, adjudicate an exit 2.
- **Budgets and cost**: The budgets (steps, time, refactor, context, affordability) and what leaves cost.
- **Veri's own test runner**: How veri's own suite runs (`make test`, `make unit`, `make profile`): what the pytest leg shares with the launches, the bytecode cache, the one-full-run lock, the fast-tier admission guard and the per-case profiler.
- **Target suites and tiers**: Choosing and running the suites of the project veri works on: finding its test commands, the suites a change affects, timed, baseline, branch and rebased-tip runs, flakes, reruns and mutation probes.
- **Frozen tests and case history**: The tests-frozen rule: recording and checking that a step's tests are not changed afterwards, ticking a ledger step (which re-records the earlier steps' cases), gating an already-holding step, routing a wrong test, and the git history of cases.
- **GitHub and issues**: gh access, issue selection (solvable, parked, blocked), claiming and releasing issues, specs captured from issues and ticking an issue's criteria.
- **Branch, PR and merge**: Worktrees, pushing a branch, readying and merging the pull request, waiting for CI.
- **Prose grading and requirements**: Graded prose: the Requirements rows of a unit, grading them with a leaf, the prose still owed grading and the skill-edit step.
- **Conductors and operator tools**: The conductor loop, parallel conductors, lanes and the operator's views (status, metrics, reports).

Directions the tree obeys (checked by the same test; every group states what it may import except Conductors and operator tools, which may import any group and which nothing imports):

- Foundations imports only: nothing
- Run state and journal imports only: Foundations
- Ledger and plan imports only: Foundations; Run state and journal
- Leaf launch and supervision imports only: Foundations; Run state and journal; Ledger and plan; Target suites and tiers; Veri's own test runner; Frozen tests and case history
- Prompts and leaf reports imports only: Foundations; Run state and journal; Ledger and plan; Leaf launch and supervision; Target suites and tiers; Frozen tests and case history
- Verdicts and verification imports only: Foundations; Run state and journal; Ledger and plan; Leaf launch and supervision; Prompts and leaf reports; Target suites and tiers; Frozen tests and case history
- Veri's own test runner imports only: Foundations; Run state and journal
- Target suites and tiers imports only: Foundations; Run state and journal; Veri's own test runner
- Budgets and cost imports only: Foundations; Run state and journal
- Frozen tests and case history imports only: Foundations; Run state and journal; Ledger and plan
- GitHub and issues imports only: Foundations; Run state and journal; Ledger and plan; Target suites and tiers; Prompts and leaf reports
- Branch, PR and merge imports only: Foundations; Run state and journal; Ledger and plan; Leaf launch and supervision; Target suites and tiers; GitHub and issues; Prose grading and requirements
- Prose grading and requirements imports only: Foundations; Run state and journal; Ledger and plan; Leaf launch and supervision; GitHub and issues
- Nothing imports Conductors and operator tools

### Refusing

A refusal is exit 2 with its words on stderr. `entry.refuse(*lines, usage=None, prefix="")` is the shared way to write one and the call for a new script: about 100 calls in 23 modules (counted 2026-11-15). It is not the only way, and no audit checks the choice: about 98 sites in 80 modules write their `USAGE` to stderr themselves (`print(USAGE, file=sys.stderr)`, `entry.write(sys.stderr, USAGE)`), and a script whose refusal bytes a test pins keeps its own spelling, since `refuse` writes through the binary buffer and flushes around each line where `print` does not. A script that takes no arguments calls `entry.no_arguments(argv, USAGE)` first; `tests/py/unit/test_zero_argument_modules_refuse_an_argument.py` fails for a module whose `USAGE` shows no argument and whose `main` neither calls it nor tests `argv` itself.

### Adding a script

An ungraded checklist; each step names the audit that fails when it is skipped (run it with `make test TESTS=…`).

1. `veri/<name>.py`: a module docstring, `USAGE`, `main(argv)`, and `entry.run(main, argv)` as the one `__main__` path; sibling imports flat. A script that takes no argument calls `entry.no_arguments(argv, USAGE)` (see "Refusing"). Audits: `tests/py/unit/test_veri_interface_index.py` (docstring), `tests/py/unit/test_flat_sibling_imports.py`, `tests/py/unit/test_shims.py` (`entry_bypass_problems`: `__main__` goes through `entry.run`), `tests/py/unit/test_zero_argument_modules_refuse_an_argument.py`; and `tests/py/unit/test_entry_start_cost.py` when the module is `entry` (no costly stdlib import at its top).
2. `<name>.sh`: the canonical `/bin/sh` shim over that module, no Python in it, executable. Audit: `tests/py/unit/test_shims.py` (`shim_problems`, and the executable bit).
3. The shim's `# Usage:` header agrees with `USAGE`, and its flags are in the SCRIPTS.md synopsis. Audits: `tests/py/unit/test_shim_usage_matches_module.py`, `tests/py/unit/test_skill_reference_usage.py`.
4. `--help` prints `USAGE` and exits 0 (`entry.run` does it). Audits: `tests/py/unit/test_every_shim_module_answers_help.py` (every shim-fronted module declares `USAGE`; `--help` exits 0, prints usage, starts no process), `tests/py/unit/test_help_flag.py`, `tests/py/unit/test_operator_scripts_help_guard.py`.
5. The catalogue: a bullet for `$S/<name>.sh` in `skills/tdd/SCRIPTS.md` and its SC row in `skills/tdd/REQUIREMENTS.md` (both graded prose).
6. This file: the script's line in its group, a `## <module>` section once two other modules import it (every name a sibling uses listed there, and every listed call with the parameters the module defines), and the group's direction still obeyed. Audits: `tests/py/unit/test_veri_interface_index.py`, `tests/py/unit/test_index_names_match_use.py`.
7. A `VERI_*` read goes through `tunables.get(name)` with no literal default, and the name's one default sits in `tunables.TUNABLES`. Audits: `tests/py/unit/test_tunable_defaults_audit.py` (every `VERI_*` name, in the table or not), `tests/py/unit/test_tunable_reads.py`.
8. Tests in `tests/py/unit/test_<name>.py`: no process, no repo listing; a case that starts a process carries `@pytest.mark.process("<boundary>")`, one that lists a repo directory `@pytest.mark.tree_audit("<sweep>")`. A tree audit reads the sources through the shared `tests_py_index` and `veri_modules_index` fixtures. Audits: `tests/py/test_fast_tier_guard.py` (placement), `tests/py/unit/test_process_mark.py` with conftest's collection check (marks), `tests/py/unit/test_tree_index_guard.py` (the fixtures).
9. The test side's map: which tier and marks, which helper module or fixture fakes a process, a repository, the dispatch world or GitHub, and which audits check a test file. See `tests/py/README.md`; its index audit is `tests/py/unit/test_tests_py_readme.py`.

#### Stated, not audited

Rules this file states that no audit enforces; they rely on review.

- Siblings are imported with no `try/except ImportError` fallback: `test_flat_sibling_imports.py` checks the import forms only (no site on 2026-11-15).
- `entry.refuse` is the call for a new refusal (see "Refusing"); no audit counts which form a script uses.
- Exit codes 1 and 2 are never collapsed: a clean negative is not a plan that failed to produce an answer.
- A module's one-line description, a section's prose and a group's description say what the code does. The audits check names, parameter lists and group membership, not sentences.
- A group's description names the concerns its modules hold; moving a module between groups needs its imports to obey the directions above, which the audit does check.

# Foundations

What every module stands on: the one `__main__` path and exit contract, script paths, the `VERI_*` tunables, git, starting a process detached, the bash and Python floors, the session environment, JSON/Markdown reading, the reading of a leaf report's `KEY:` lines and the reading of test and requirements sources. Builds on no other group; every other group may build on it.

- `covering_tests`: a `HOLDS` red report's `COVERING_TESTS:` ids.
- `refactor-touched.sh`: the files a refactor leaf touched.
- `report.sh`: read `KEY: value` lines off a leaf report.
- `requirements.sh`: the prose units and requirement rows of a file.
- `stack-branch.sh`: the stack branch a repository's `CLAUDE.md` names (`veri: stack branch: <name>`), refused when it cannot be one.

## awake_clock
- `awake_seconds()`: the awake clock's reading in whole seconds (`VERI_AWAKE_CLOCK`, else `CLOCK_UPTIME_RAW`, else `CLOCK_MONOTONIC`); `supervise` reckons `VERI_LEAF_DEADLINE` on it and `break_check` counts it down.
- `seam_or(command, reading)`: the stdout of a test seam's `command` when one is set (split on spaces, run through `/bin/sh` when it is not executable), else `reading()`.

## case_reader
- `is_test_file(name)`, `is_test_path(path)`, `is_go_test_file(name)`, `is_js_test_file(name, root="")`: whether a name or path is a Python, Go or JavaScript test file (bool). `JS_EXT`: the regex source matching a JavaScript or TypeScript file's extension.
- `cut_cases(text)`: `[(case name, source)]` of a test source, a JS case cut at its call's closing paren past its strings, comments and regex literals (a `/` after a name, a number, `)` or `]`, or with no closing `/` on its line, divides, unless the name is a keyword no expression ends in: `return`, `typeof`, `instanceof`, `in`, `of`, `new`, `delete`, `void`, `throw`, `case`, `do`, `else`, `yield`, `await`); raises `UnclosedCase` when a JS call never closes. A Go `func Test…` head inside a Go backquoted string or block comment, or a Python `def test…` head inside a string of a Python file that parses, is no case; a `def test…`, `it(` or `test(` head inside a Go backquoted string or block comment still is. A Go case ends at its own closing brace, read as the first `}` at the start of a line outside such a string or comment, unless one of those `def test…`, `it(` or `test(` heads stands before that brace: the case is then cut at the head; a case whose closing brace does not start a line (a one-line `{}`) runs on to the next such `}`, the next case or the end of the text, whichever comes first.
- `call_end(text, opening)`: the offset just past the `)` closing the JS call whose `(` is at `opening`, `None` when it never closes.
- `code_chars(text, start)`: yields `(index, character)` for each character from `start` outside a JS string, template literal, regex literal or comment (the newline ending a `//` comment is yielded); stops at a `/*` that never closes.
- `CASE_HEAD`: the compiled pattern of a case's head line (a Python `test*` def, a Go `Test*` func, a JS `it(`/`test(` call with its title), indented or not; `case_identity` ends a helper at the first one after its own lines.
- `old_cut_cases_all(text)`: the earlier cutter, which still reads records written before `cut_cases` skipped heads inside strings and comments, kept for comparing old and new records. `old_cut_cases_go_and_js(text)`: the same cuts without the Python `def test…` cases.
- `JS_TITLE`: the regex source of a JS call's quoted title, group 1 of it the quote and group 2 the title as spelled; the caller appends the backreference that closes it.
- `unescaped(title)`: a JS title's source spelling with the backslash before any character dropped, the name `cut_cases` gives the case.
- `brace_cut_go(body)`: a Go body ended at its first column-0 brace, as records before #6402 hold it.
- `class_defines(text, classes, case)`: whether the class chain `classes` (empty for a top-level def) of the Python source `text` defines `case`; False on a source that does not parse.
- `pytest_ids(text)`: the `<class>::…::<name>` of each test function and method the Python source `text` defines, in file order; `[]` on a source that does not parse.
- `Source(text, py_file, go_file)`: a test source and which language reads it. `defined_name(case, source)`: the def a case name resolves to in `source`, `None` if none. `defines_helper(name, source)`: bool.
- `live_titles(case, text)`: the titles in `text` that match a JS case, as their source spells them, ignoring comments (`//` and `/* */`) and any comment opener inside a string literal; a title also matches when undoing only its backslashes before `\`, `'`, `"` or `` ` `` gives `case` (#5425). `js_title_pattern(case)`: the pattern of the first kind of match.
- `cut_prefix(case)`: the case with its trailing `…`/`...` cut, `None` when it has none. `strip_param_suffix(name)`: the name without `[param]`.
- `file_defines(path, case, classes=(), any_title=False)`: whether the test file at `path` defines `case` (a Python or Go def, a live JS title, a `.test.sh` `name=`); with `classes`, only a Python file whose class chain defines it; with `any_title`, any live JS title `case`'s pattern matches, so a name cut at `…` resolves to the longer title (bool).

## covering_tests
- `MOST`: the most ids one `COVERING_TESTS:` line or one verify-pin launch may name (5).
- `case_kind(test_id)`: for a `<path>::<case>` id, the kind of test file `case_reader` reads at its path, `"py"`, `"go"` or `"js"`, or `None` (a bare path, or a kind it cannot read).
- `split_case(kind, case)`: the part of an id after `::` as `(describes, classes, name)`, the case `defines` looks for.
- `undefined_case(test_id, root="")`: whether `test_id` is a `<path>::<case>` whose file under `root` `case_kind` reads and does not define its case: a Python `<class>::…::<name>`, a Go `<Test>/<subtest>` or a JS `<describe> > … > <title>` (bool).
- `ids(line, tracked, root="")`: the ids of a `COVERING_TESTS:` value, split on ` | ` (space, pipe, space) into whole ids, a value holding no ` | ` being one id, spaces included; raises ValueError naming the line when it holds none, more than `MOST`, an id whose path is not in `tracked` (the `git ls-files` paths), or a `<path>::<case>` whose case its file under `root` does not define (`undefined_case`).

## detach
- `start(argv, stdin, stdout, stderr, xfsz=SIG_IGN)`: starts `argv` as leader of a new session and returns its pid without waiting.

## entry
- `exit_code(main, argv, on_broken_pipe=silence_stdout)`: the code `run` exits with, returned instead (pytest_leg's `launch` records the bytecode cache after it).
- `run(main, argv)`: `sys.exit(exit_code(main, argv))`; `--help` prints the module's `USAGE`, an uncaught exception prints one line and exits 2, a broken pipe exits quietly.
- `write(stream, text, *, before=True, after=True, end="\n")`: writes str or bytes to the stream's binary buffer, flushing before and after by default.
- `refusal(main, exc)`: the one-line `<shim>: <Type>: <reason> (at file:line)` text for an exception.
- `silence_stdout()`: points fd 1 at `/dev/null`; ignores failure.
- `refuse(*lines, usage=None, prefix="")`: writes each str/bytes line (prefixed) and then the usage to stderr; returns 2. The shared way to refuse, not the only one (see "Refusing" below).
- `no_arguments(argv, usage)`: for a script that takes none, `None` when `argv` is empty, else refuses (2) naming the first argument, then the usage.
- `to_contract(code)`: the code when it is 0, 1, 2 or 3, else 2.
- `whole_number(text, minimum=1)`: the int of `text` when it is ASCII digits only (leading zeros allowed; no sign, space or non-ASCII digit) and at least `minimum`, else `None`.

## git
- `git(*args, **kwargs)`: `subprocess.run(["git", *args], **kwargs)`; the CompletedProcess, never raises on a non-zero exit.
- `required_default_branch()`: the branch `refs/remotes/origin/HEAD` names, asking no remote; raises `GitFailed` saying the ref is not set when it names none.
- `symref_default(answer)`: the default branch named in `ls-remote --symref` output, `None` when absent.
- `out(*args, cwd=None, errors=None)`: stdout as str, trailing newlines stripped, `errors` the decoder's handler for undecodable bytes; raises `GitFailed` on a non-zero exit or a missing git.
- `tracked_files(cwd=None)`: the tracked files' names, NUL-split, a trailing empty string included when there is one; raises `GitFailed` as `out` does.
- `ok(*args, cwd=None)`: whether the command exited 0; never raises.
- `default_branch(cwd=None, remote=True)`: the default branch name, `None` when it cannot be told; `remote=False` never touches the network. A fallback is the caller's to write.
- `network(*args, cwd=None, limit_name="VERI_GIT_NETWORK_TIMEOUT")`: a git call that talks to a remote, text captured, in a session of its own; at the limit its whole process group is killed and it answers a `TimedOut` (a CompletedProcess, exit 124, stderr naming the call and the limit). A bad limit or a git that cannot start answers exit 2. Never raises. `github.bounded_group` is the same bound for a caller that may import `github`; this one is for the Foundations and Run state modules that may not.

## json_documents
- `documents(text, strict=True)`: the JSON documents in `text`, in order; raises `json.JSONDecodeError` on a malformed one.
- `items(text, strict=True)`: the elements of every document, as one list.

## js_tests
- `CALL`: regular-expression source that matches the opening of a JS `it(`/`test(` call.

## launch_floor
- `bash_refusal(prefix)`: 0 when bash is 5+, else writes the refusal to stderr and returns its exit code.
- `python_refusal(prefix)`: the same for the Python floor. `python_floor()`: the floor as `major.minor` read from `lib/venv-python.sh`.

## markdown_sections
- `fenced_lines(text)`: a list of bools, True for each line inside a code fence (fence lines included).
- `has_heading(text, heading)`: whether `## <heading>` is a line of the bytes; `prompt_template` hands it to the prompt builders and `scope_check` calls it.
- `unfenced(text)`: `[(index, line)]` for each line outside a code fence; the question-file readers (`record_answer`, `status`) find their headings with it.

## paths
- `SCRIPTS`: the scripts directory of the veri modules, defined once here.
- `PY_TESTS`: the repo-relative directory of veri's own pytest suites, `skills/tdd/scripts/tests/py`, defined once here.
- `scripts_of(file)`: the `scripts/` directory above a file of `veri/`, `..` resolved after following symlinks.
- `resolved_scripts_of(file)`: the same with the file's symlinks resolved first.
- `inside_scripts(file, where=None)`: whether `where` (default: the current directory) is that scripts directory or inside it.

## popen_command
- `command_words(args)`: the argv list a `Popen` `args` names. `command_basename(args)`: the first word's basename, `""` for none.

## renamed_case
- `renamed_to(name, old_source, new_source, taken)`: the case of `new_source` with the same text as `name` but another name, else `None`.
- `renamed_and_changed_to(name, old_source, new_source, taken)`: the case with the same def line but another name and a changed body.
- `case_texts(source)`: `{name: (lines from the def or call through the name, decorators and body)}` of the cases of `source`.

## refactor_touched
- `named_files(candidate, tracked=None)`: the files among `tracked` (by default the tracked ones) the text names, by path or by a bare name only one of them has; `refactor-candidates.sh` compares rows by them.
- `resolves_to_commit(rev)`: whether git resolves the revision to a commit.
- `touched_files(span)`: the paths `git diff --name-only <span>` prints, minus those under `.tdd/`.

## report
- `report_read(text, keys, *, optional_space=False, terminated_only=False)`: `{key: value}` for the `KEY: value` lines of a leaf report.
- `report_values(text, key, *, occurrence="every", space="required", bullet=False, splitlines=False, strip=False)`: the values of `text`'s `key:` lines (str or bytes), each reader's own rule as options: `occurrence` `first`, `last` (value or None) or `every` (list); `space` `required`, `optional` or `kept` (a bare prefix, nothing removed); `bullet` lets a `- ` or `* ` precede the key; `splitlines` splits as `str.splitlines` rather than on `\n`; `strip` strips each line first.
- `read_text(path)`: a file's text as strict UTF-8; raises OSError. `coverage_blocker` and `suite_red_resume` read reports with it.
- `red_test_id(test_path, target)`: the Red case's id, `<target>` when it holds `::`, else `<test_path>::<target>`.

## requirements
- `lists(path="REQUIREMENTS.md")`: the REQUIREMENTS.md files that exist. `tracked(name)`: git-tracked files of that name; RuntimeError when `git ls-files` fails.
- `listed_units(path)`, `claims(path, unit)`: the units a list names; a unit's rows as `<id>\t<requirement>` lines (ValueError `path:line: reason` on a malformed table).
- `read_lines(path)`, `requirements_lines(lines)`: a file's lines; `(heading, line)` pairs of its `## Requirements` section.
- `parsed_once()`: a context manager inside which each list is read and fence-parsed once (`headings` and `claims` share it); the memo ends with the block. Not reentrant.
- `split_cells(line)`, `table_cells(line)`: a table row's cells. `well_formed_row_id(row_id)`: bool. `malformed_row_id(lines)`: the first bad id, `None` when fine.
- `list_path(unit)`: the `REQUIREMENTS.md` beside a unit.

## session_env
- `strip_session_env(env)`: removes the Claude Code session variables, and values carrying a session id, from `env`.

## stack_branch
- `VERI_JOINED_FORMAT`: the `git show`/`git log` `--format=` argument that prints the values of each commit's `Veri-Joined` trailers, unfolded.
- `named(root, remote=True)`: the stack branch `<root>/CLAUDE.md` names, `None` when it names none; raises `Refused` (stack-branch.sh's exit 2, its text naming the line) for an empty name, the default branch, or a name `git check-ref-format --branch` refuses. With `remote=False` the default branch is read from `refs/remotes/origin/HEAD` alone, asking origin nothing (`queued_merge_offline`'s join).
- `run_base(root=None, remote=True)`: `(branch, stacked)`, the one answer to which branch a run is cut from, rebased onto and diffed against: the stack only when the run's cut recorded it in `<root>/.tdd/issue-<n>-base` (written by `issue-worktree.sh`) and it is still the named stack, else `git.default_branch(root, remote)` exactly as without a stack; raises `Refused` for a garbled or outdated record, naming both.
- `ahead(root=".")`: `(stack, default, commits)`, the named stack, the default branch and `origin/<default>..origin/<stack>` as `[(sha, subject)]` oldest first, read after a fetch of origin; `commits` empty when origin has no stack; `None` when no stack is named; `Refused` (exit 2 to its callers) for a name that cannot be a stack, a fetch with no answer, a default branch told two ways or not on origin, or a failed log. `stack-pr.sh`'s and `stack-green.sh`'s range.
- `recorded_base(root)`: `(path, text)` of the one `<root>/.tdd/issue-<n>-base` a stacked cut recorded, `None` when there is none; `Refused` when there are several.

## tunables
The one reader of `VERI_*` and related environment variables.
- `read(name, default="", unless_empty=None)`: the value as a string. `read_bytes(name, default=b"")`: as bytes.
- `TUNABLES`: name to `Tunable(parse, default, refusal=None)`, every tunable once. `TABLE`: the entries that state a `refusal`. `tokens(raw)`: int, ValueError otherwise. `non_negative_number(raw)`: a non-negative number as a float, ValueError otherwise.
- Two verbs over the one table. `get(name, unless_empty=False)`: the value, its default when unset (`unless_empty=True` also when set but empty); for readers that refuse in their own words (the budgets, the model knobs, `VERI_LABEL`, `VERI_DISPATCH_RETRY_SLEEP`, `VERI_GH_REFUSAL_RETRIES`, ...). `resolve(name)`: `(value, None)`, or `(None, (raw, refusal))` for a bad value; the `TABLE` entries only (KeyError otherwise). Also `default(name)`, `parses(name, raw)`, `get_bytes(name, unless_empty=False)` (`get`, as bytes). A reader of any `VERI_*` name passes no literal default: `test_tunable_defaults_audit.py` fails when one does, bar the sites its `EXEMPT` dict names, a reason each; read that dict, this file does not copy it. Its kinds: a name read at two defaults (not in `TUNABLES`) and the run-context fields the conductor exports.
- `environment()`, `with_values(**values)`, `pop(name, default="")`: a copy of the environment, with values set or removed; pop mutates it.
- `lane_of(opt_in)`: the lane of a label, `None` for a plain one. `taken_label(opt_in)`: `taken:<lane or main>`. `venv_dir(environ=None)`: `VERI_VENV` or `~/.veri-tools/venv`, read from `environ` (default the process environment). `claude_bin()`: `CLAUDE_BIN`, `claude` when unset or empty.
- `run_alive_interval()`: the `VERI_RUN_ALIVE_INTERVAL` seconds, 300 when the value is no whole number of at least 0 (one stderr line).
- `MUTATION_PROBE_TIMEOUT_KNOB`: the name of the environment variable that sets a mutation probe's time limit.

Every key of `TUNABLES`, its `default(name)` (`""` is the empty string, after which a reader may compute its own fallback, such as a path under `~`), and what a bad value is told: the entry's `refusal`, or "its readers' own words" when it states none. `tests/py/unit/test_tunables_prose_table.py` fails when this table and `TUNABLES` disagree.

| Name | Default | A bad value is told |
|---|---|---|
| `REVISE_BUDGET` | `2` | a whole number |
| `VERI_ADJUDICATE_BUDGET` | `2` | its readers' own words |
| `VERI_AUTHOR_LABEL` | `author-read` | its readers' own words |
| `VERI_BASELINE_FULL_TIER` | `reuse` | run or reuse |
| `VERI_BRANCH_REPAIRS` | `4` | a whole number |
| `VERI_BRANCH_CHECKS_TIMEOUT` | `1800` | its readers' own words |
| `VERI_BRANCH_SUITE` | `local` | local or ci |
| `VERI_BREAK_CHECK_BUDGET` | `1800` | its readers' own words |
| `VERI_CALLER_DIR` | `.` | its readers' own words |
| `VERI_CI_FLAKE_RERUNS` | `1` | a whole number |
| `VERI_TEST_QUALITY_FIXES` | `3` | a whole number |
| `VERI_CI_HEAD_WAIT` | `600` | its readers' own words |
| `VERI_CI_NO_RUN_WAIT` | `600` | its readers' own words |
| `VERI_CI_CEILING` | `600` | its readers' own words |
| `VERI_CI_QUEUE_WAIT` | `3600` | its readers' own words |
| `VERI_CI_POLL` | `60` | its readers' own words |
| `VERI_CI_RETRY_BACKOFF` | `1` | its readers' own words |
| `VERI_COMMENT_CHUNK` | `25` | a whole number >= 1 |
| `VERI_CONDUCTOR_CTX_BUDGET` | `120000` | a whole number of tokens |
| `VERI_DEVIATION_BUDGET` | `1` | its readers' own words |
| `VERI_REPLAN_BUDGET` | `4` | a whole number |
| `VERI_REPLAN_STEP_BUDGET` | `2` | a whole number |
| `VERI_TRANSIENT_RETRIES` | `3` | its readers' own words |
| `VERI_DISPATCH_OVERLAP_POLL` | `60` | its readers' own words |
| `VERI_DISPATCH_RETRY_SLEEP` | `5` | its readers' own words |
| `VERI_DISPATCH_STALL` | `3600` | its readers' own words |
| `VERI_DISPATCH_TRANSIENT_BOUND` | `300` | its readers' own words |
| `VERI_RELEASE_PARKS_INTERVAL` | `300` | its readers' own words |
| `VERI_EFFORT_VERIFIER` | "" | its readers' own words |
| `VERI_FETCH_RETRIES` | `60` | its readers' own words |
| `VERI_FETCH_RETRY_SLEEP` | `1` | its readers' own words |
| `VERI_FULL_TIER_MAX_AGE_DAYS` | `7` | a whole number of days >= 1 |
| `VERI_GH_DRIVER` | `rest` | its readers' own words |
| `VERI_GH_REFUSAL_RETRIES` | `3` | its readers' own words |
| `VERI_GH_REFUSAL_SLEEP` | `60` | its readers' own words |
| `VERI_GH_TIMEOUT` | `300` | its readers' own words |
| `VERI_GITHUB_OUTAGE_MIN` | `30` | its readers' own words |
| `VERI_GITHUB_STATUS_POLL` | `300` | its readers' own words |
| `VERI_GITHUB_STATUS_TIMEOUT` | `15` | its readers' own words |
| `VERI_GITHUB_STATUS_URL` | `https://www.githubstatus.com` | its readers' own words |
| `VERI_GIT_NETWORK_TIMEOUT` | `600` | its readers' own words |
| `VERI_RUN_RECORDS_INTERVAL` | `60` | its readers' own words |
| `VERI_RUN_ALIVE_INTERVAL` | `300` | its readers' own words |
| `VERI_HEARTBEAT` | `180` | its readers' own words |
| `VERI_ISSUE_REFACTOR_BUDGET` | `10` | its readers' own words |
| `VERI_KILL_POLL` | `0.1` | a non-negative number |
| `VERI_LABEL` | `ready-for-agent` | its readers' own words |
| `VERI_LEAF_ENV` | "" | its readers' own words |
| `VERI_LINT_TIMEOUT` | `1800` | its readers' own words |
| `VERI_MACHINE_NAME` | "" | never: any value is the machine name the pointer comment shows; empty shows `unnamed machine`, and the host name is never read |
| `VERI_MAX_ISSUES` | "" | its readers' own words |
| `VERI_MERGE_LOCK_POLL` | `30` | its readers' own words |
| `VERI_MERGE_LOCK_WAIT` | `1800` | its readers' own words |
| `VERI_MERGE_SETTLE_READS` | `10` | its readers' own words |
| `VERI_MERGE_SETTLE_SLEEP` | `3` | its readers' own words |
| `VERI_MIN_FREE_GB` | `20` | its readers' own words |
| `VERI_QUALITY_REPAIRS` | `1` | its readers' own words |
| `VERI_PLAN_TOUCHING_CASES` | `100` | its readers' own words |
| `VERI_MODEL` | "" | its readers' own words |
| `VERI_MODEL_ADJUDICATOR` | `opus` | its readers' own words |
| `VERI_MODEL_CONDUCTOR` | `opus` | its readers' own words |
| `VERI_MODEL_DEVELOPER` | `sonnet` | its readers' own words |
| `VERI_MODEL_REVISE` | `opus` | its readers' own words |
| `VERI_MODEL_REVISE_GREEN` | "" | its readers' own words |
| `VERI_MODEL_VERIFIER` | `sonnet` | its readers' own words |
| `VERI_MUTATION_ADDRESS_DOMAIN` | "" | its readers' own words |
| `VERI_MUTATION_PROBE_TIMEOUT` | `600` | its readers' own words |
| `VERI_REPLACED_CODE_TIMEOUT` | `480` | its readers' own words |
| `VERI_NEW_SKILL` | "" | its readers' own words |
| `VERI_NO_VERDICT_RETRIES` | `1` | its readers' own words |
| `VERI_OAUTH_TOKEN` | "" | its readers' own words |
| `VERI_OAUTH_TOKEN_FILE` | "" | its readers' own words |
| `VERI_PAGE_RETRIES` | `3` | its readers' own words |
| `VERI_PAGE_RETRY_SLEEP` | `2` | its readers' own words |
| `VERI_PARALLEL` | `1` | its readers' own words |
| `VERI_PRIORITY_LABEL` | `priority` | its readers' own words |
| `VERI_PROFILE_THRESHOLD` | `1` | its readers' own words |
| `VERI_PYCACHE` | "" | its readers' own words |
| `VERI_PYTEST_IDLE` | `1200` | its readers' own words |
| `VERI_PYTEST_KEEP_RUN_DIR` | `0` | 0 or 1 |
| `VERI_PYTEST_LEGS` | "" | its readers' own words |
| `VERI_PYTEST_TERM_GRACE` | `5` | its readers' own words |
| `VERI_PYTEST_WAITERS` | "" | its readers' own words |
| `VERI_QUEUE_POLLS` | `3` | its readers' own words |
| `VERI_CONDUCTOR_TEST_WORKERS` | `2` | its readers' own words |
| `VERI_TEST_BUDGET_TTL` | `3600` | its readers' own words |
| `VERI_TEST_CEILING_FILE` | "" | its readers' own words |
| `VERI_TEST_CAP_FILE` | "" | its readers' own words |
| `VERI_TEST_LOAD_FILE` | "" | its readers' own words |
| `VERI_TEST_TIMEOUTS_FILE` | "" | its readers' own words |
| `VERI_LOAD_WINDOW` | `600` | its readers' own words |
| `VERI_TEST_BUDGET_DIR` | "" | its readers' own words |
| `VERI_PYTEST_WORKERS` | "" | its readers' own words |
| `VERI_REBASED_TIP_SUITE` | `local` | local or ci |
| `VERI_RECHECK_PERMISSIONS` | `0` | its readers' own words |
| `VERI_REFACTOR_BUDGET` | `5` | its readers' own words |
| `VERI_REDACT_VARS` | `GH_TOKEN GITHUB_TOKEN ANTHROPIC_API_KEY CLAUDE_CODE_OAUTH_TOKEN VERI_OAUTH_TOKEN` | its readers' own words |
| `VERI_RESET_GROWTH_CONDUCTOR` | `120000` | a whole number of tokens >= 1 |
| `VERI_RUN_BUDGET` | `120` | its readers' own words |
| `VERI_RUN_TIMEOUT` | `14400` | its readers' own words |
| `VERI_RUN_STEP_SLICE` | `1020` | its readers' own words |
| `VERI_SELF_UPDATE` | "" | its readers' own words |
| `VERI_SESSION_TRANSCRIPTS` | "" | its readers' own words |
| `VERI_SESSION_RECORD_DAYS` | `14` | its readers' own words |
| `VERI_SKILL_EDIT_BUDGET` | `3` | its readers' own words |
| `VERI_SKIP_VERIFY` | "" | its readers' own words |
| `VERI_SLEEP_GAP` | `900` | its readers' own words |
| `VERI_SLICE_COMMITS` | `100` | its readers' own words |
| `VERI_SNAPSHOT_MAX_AGE` | `60` | its readers' own words |
| `VERI_STEP_BUDGET` | `12` | its readers' own words |
| `VERI_STOP_KILL_GRACE` | `5` | its readers' own words |
| `VERI_STUCK_RETRIES` | `1` | its readers' own words |
| `VERI_SURROUND_MUTANTS` | `5` | a whole number >= 1 |
| `VERI_TEST_LOCK` | "" | its readers' own words |
| `VERI_TIME_WARN_RATIO` | `1.5` | its readers' own words |
| `VERI_TIMEOUT` | `900` | its readers' own words |
| `VERI_TOOL_FAST_WAIT` | `900` | its readers' own words |
| `VERI_TOOL_IDLE` | `600` | its readers' own words |
| `VERI_TOOL_RETRY_SLEEP` | `15` | its readers' own words |
| `VERI_TOOL_SLOW_SLEEP` | `900` | its readers' own words |
| `VERI_TOOL_WAIT` | `3600` | its readers' own words |
| `VERI_UNIT_BUDGET` | `10` | its readers' own words |
| `VERI_WATCH_POLL` | `2` | its readers' own words |
| `VERI_WATCH_QUEUE_INTERVAL` | `60` | its readers' own words |
| `VERI_WORKQUEUE_LOCK_WAIT` | `30` | its readers' own words |

## version_tag
- `VERSION`: the pattern of a `vN.M` tag name, its groups N and M; `queued_merge` refuses a `--tag` value it does not match.
- `next_tag(tags)`: the `vN.M` after the first of `tags` that is one, `None` when none is. `version_key(tag)`: the sort key of a tag by N, then M.

# Run state and journal

Where a run lives on disk, its journal of events and its pin files, whether it is live, stuck or ended, how it is stopped, and the reading of a project's `veri.toml`, at a run's recorded branch base. Builds on Foundations only.

- `bail.sh`: bail a run in one call, `BAIL.md` sub-steps 1–7, printing sub-step 8's report.
- `classify-bail.sh`: label a bail as a process or a system failure.
- `ensure-run-state-ignored.sh`: keep the run's `.tdd/` state git-ignored.
- `event.sh`: append one event to a run's journal.
- `extract-result.sh`: pick the result record out of a leaf's stream log.
- `event_fields`: the field helpers of an event's line: byte escaping, the `structural-pass` check and the journal readers.
- `event_table`: the one table of every event veri emits, its keys, which are required and each key's format (`EVENTS`, the run context's in `CONTEXT`); `format(event, key)` and `valid(event, key, value)` read it; imports no veri module.
- `launch_evidence`: what the run's journal shows of a step's red leaf (`red_unpassed(step)`).
- `journal_files`: where the run journals live (`origin_slug`, `veri_home`, `journal_path`), their readers (`journals`, `run_name`) and writers (`append_once`, `write_whole`, `write_identity`, `write_journal`); callers import them from here.
- `journal_schema`: what JOURNAL.md's table documents per event kind (keys, and their formats with `formats`/`context_formats`), and the literal kinds and fields writer calls pass, found with `ast`.
- `journal_sample`: prints `fixtures/journal/sample.jsonl`, one invented line per event `event_table` declares, every key carried, built through `event.line`.
- `pinned-scripts.sh`: the directory of a run's pinned scripts.
- `tree_digest`: the digest of a directory tree and the first entry that differs from a recorded one.
- `run_mirror`: what a run mirrors off the machine: origin's run record (`replace_run_record`, with `branch_name` and `run_record_interval`) and the issue's state labels (`state_labels`, `add_state_label`); callers import them from here.
- `run_records`: a run's records (its journal lines, skill pin and timeout pin) carried on origin's `refs/veri/runs/<n>`, a commit on no branch.
- `run_ref`: the ref a run's records travel on, `refs/veri/runs/<n>`, and reading a file from it; imports only `git`, so `metrics` reads the carried events without importing `run_records`.
- `run_pins`: a run's per-issue pin files (skip-verify list, conductor model, launch environment, baseline full-tier mode) and the `.tdd/.gitignore` seed, written and read in one place.
- `stop-reason.sh`: why a run stopped.
- `stop-requested.sh`: whether a stop is requested.
- `stop-run.sh`: request a run's stop.
- `setting.sh`: the value a repository's `veri.toml` gives one setting.

## setting
- `FILE`: the file's name, `veri.toml`.
- `value_of(root, table, key)`: the value `<root>`'s `veri.toml` gives, or None; the one reader of that file, and what `setting.sh <table>.<key> [repo-root]` prints, except that in a run's worktree with a recorded branch base it prints what the file at that base gives, since a run reads the file there.
- `value_in(text, table, key)`: what `value_of` gives, from the bytes of a `veri.toml`; `detect-test-command.sh` reads the one a run's branch base holds with it.
- `COMMANDS`: the name of the `veri.toml` table that gives a project's commands; `detect_test_command` and `fails_at_base` read it.
- `held_at_base(root, path)`: `path`'s bytes at the recorded branch base in a run's worktree, else `None`.
- `held_at(root, commit, path)`, `names_commit(root, commit)`: the bytes a commit holds at `path`, and whether git resolves `commit` to one; `detect-test-command.sh --at` reads a commit's files with them.

## classify_bail
- `CATEGORIES`: dict from a bail cause to `"system"` or `"process"`; an absent cause is unclassified.

## event
- `record_merged(directory, issue, pr, release=Release())`: the one writer of the `merged` event for PR `pr` of run `issue`, a no-op returning 0 when the issue's journal already holds one; else returns 0, or 2 after printing the refusal on any exception.
- `Release(tag="", message="")`: the frozen release a merge cut, as `record_merged` takes it.
- `RunPlace(directory, context, journal_only_on_main=False)`: the frozen run location `append_at` and `mark_at` take.
- `append_at(place, event, fields=(), ts=None)`: appends an event to the run journal at `place`, and to its issue's journal; returns 2 for an empty event name or a bad `structural-pass`, and, under `VERI_EVENT_STRICT=1`, for an event or a value `event_table` does not allow (`strict_refusal(args, context)` says why); after a metrics-rewriting line on a `tdd/<n>-` branch it replaces the run record, as `SCRIPTS.md`'s `event.sh` entry says.
- `mark_at(place, event, fields=(), ts=None)`: `append_at` with a catch; returns 0, or 2 after printing the refusal on any exception.
- `context(environ)`: the run's context fields (issue, step, …) read from an environment.
- `stage(name, body, place=RunPlace("", None))`: runs `body()` (it returns an exit code) as stage `name`, a `stage-start` line before it and a `stage-end` line (`status`, whole `secs`) after it on every exit, a raise being status 2 and raised on, and a code outside 0 to 3 status 2 (the code returned unchanged); a line whose write exits the process (a short journal write) is dropped, never the body's code; returns the body's code whatever the writes did (a `place` context of None is `context(os.environ)`, its issue `VERI_STATE_LABEL_ISSUE` when `VERI_ISSUE` is unset); a directory with no `.tdd/` runs the body unmarked; with `place.journal_only_on_main` (the merge-time stages ci-wait, release, rebase, merge) and the directory a main working tree (its git directory holds a `config`: a plain clone, a submodule or a `--separate-git-dir` checkout), both lines go to the issue's journal alone, never to that tree's `.tdd/events.jsonl` (#4866).
- `preload_metrics()`: loads `metrics` now, so a later event runs that code even after the checkout under it changes; a failure is silent and left to that event. `queued_merge_cleanup` calls it before its fast-forward.
- `line(args, context, ts, awake)`, `awake_reading()`, `toplevel()`: the JSON line (bytes); the uptime reading (bytes, or an int exit code on a failed clock); the repo top (`""` outside one).

## run_mirror
- `replace_run_record(top, issue, ts, event=b"")`: replaces origin's run record on a `tdd/<issue>-<slug>` branch, at most once per `run_record_interval()` seconds bar a `bail` or a `done`.
- `state_labels(event, issue)`: mirrors a `bail`, `stop`, `resume` or `start` onto the issue's labels; no issue, no call.

## journal_files
- `veri_home`: veri's shared home, `$VERI_HOME` (`~/.veri` when unset or empty); `journal_files` is the only module that resolves it, so `session_cost` and `journal_path` both get it here.
- `journal_path`: issue `<issue>`'s shared journal, `$VERI_HOME/runs/<owner>-<repo>/<issue>.jsonl` from the clone's `origin` remote; `None` when the git config is unreadable, there is no `origin` or no issue.
- `origin_slug`: `(owner, repo)` of the `origin` remote of the clone at or above the one given, read from its git config without a process; `None` when the config is unreadable or names none.
- `journals`: `(path, events)` of every shared journal beside the main tree's, sorted by path; a torn line is skipped and said on stderr as `<who>: skipped torn line <path>:<n>`. `run_name`: the run a journal's path names, `#<n>`.
- `append_once(path, data)`: appends `data` to `path` in one write; a short write is one stderr line and exit 2.
- `write_whole(target, text)`: writes `text` to `target`, renamed into place from a temporary file beside it that is removed when anything fails. `write_identity` calls it for the identity file's write, `metrics.publish` for the metrics file's.
- `HOME_SETTING`: the name of the shared home's setting, `VERI_HOME`, for its readers.
- `write_journal(top, context, text)`: appends `text` to the issue's journal, after which `write_identity` leaves `identity.json` beside it, adding no clone where git's files name no main working tree; the journal's path when written, else None.

## event_log
- `path(run)`: the journal of a run directory, `<run>/.tdd/events.jsonl`.
- `events(run, *kinds, skip_unreadable=False, errors="replace")`: the events of those kinds (all when none), in order; `[]` when the run has no journal; ValueError on an unreadable line unless skipped.
- `last(run, kind, **tolerance)`: the last event of a kind, or `None`; `tolerance` is `events`' `skip_unreadable` and `errors`.
- `read_events(path, skip_unreadable=False, mark_unreadable=False, errors="replace")`: one dict per non-blank line of an `events.jsonl`; `skip_unreadable` drops lines that are not a JSON object, `mark_unreadable` keeps them as `None`.
- `usage_totals(events)`: `(dollars, tokens)` summed over the `usage` events.
- `append_bytes(path, data)`: appends bytes to a file; raises OSError.
- `run_keeping_journal(run)`: calls `run()` and puts the earlier `.tdd/events.jsonl` content back if it no longer starts with it; returns what `run()` returned.

## event_fields
- `escape(value)`: an event field's bytes escaped for the JSON line.
- `structural_pass_refusal(args)`: why a `structural-pass` event's arguments are refused.
- `done_fields(path, ts, awake)`: the run totals a `done` or `metrics-cut` line carries, from the journal at `path`.
- `launch_sums(marks)`: the wall, awake and wall-clock seconds summed over a journal's launches.
- `journal_marks(path)`: the events of the journal at `path`.
- `read_bytes(path)`: a file's bytes.

## event_table
- `EVENTS`, `CONTEXT_KEYS`: the table and the run context's string keys; `keys(event)`, `required(event)`: an event's keys in order and the required subset.
- `format(event, key)`: `(format, empty allowed)`, the format a `FORMATS` name or a tuple of values; `valid(event, key, value)`: whether a value matches it; `stated(event, key)`: the format in `JOURNAL.md`'s words.
- `declaring(event, key)`: the table line to write to declare `key` for `event` (`event` None: the `CONTEXT` line).
- `NO_VERDICT_CAUSE`: the `cause=` argument of a `relaunch` or `verdict` event that got no verdict.
- `CODEBASE_HEALTH`: the name of the event that carries a run's codebase-health figures.

## pid_file
- `number_in(file)`: the number on a pid file's first line, `None` when missing or malformed.
- `live_conductor(path)`: the pid of the live conductor recorded in `path`, else `None`; `not_live_reason(path)` says why. `recorded_alive(path)`, `recorded_started(path)`, `start_recorded(file)`, `start_matches(file, pid)`: parts of that check. `alive_in(file)`: the pid a pid file records when it answers kill 0, else `None`. `record(path, pid, atomic=False)` writes a pid file (`<pid>\n<start time>\n`, or `<pid>\n` when `ps` gives none) and returns the text it wrote, in place, or with `atomic=True` by renaming a temporary file (the workqueue holder); it is the one writer of that form, `conductor.pid` and `.tdd/workqueue.lock/holder` included.
- `conductors()`: `[(pid, issue)]` of running `run_conductor.py` processes from `ps`. `conductor_processes()`, `starting_runs(root)`, `runs_with_directory(root)`: issues of running conductors by tree.
- The one reader of the machine's process table (ps, pgrep, lsof); a caller keeps its own liveness rule and asks for the table. `listing(*, quiet=False)`: `ps -axo pid=,command=` text (`quiet` drops ps's stderr). `argument_lines()`: `ps -axo args=` text, raises `CalledProcessError` on a failing ps. `same_start(started, pid)`: whether `started` is the pid's start time as `ps -o lstart=` prints it under `LC_ALL=C` and `TZ=UTC`, or, read again only when that differs, under the caller's own environment (an older snapshot's text), the read `caller_start(pid)` makes (`None` when ps cannot read it); `started_utc(pid)`: the start time text `ps -o lstart=` prints under `LC_ALL=C TZ=UTC`, stripped, `""` for an unknown pid. `pids_matching(pattern)`: the pids `pgrep -f` prints. `commands_of(pids)`: `ps -p <pids> -o pid=,command=` text. A machine without the tool raises `FileNotFoundError` from each of these, except `ps_field` (`False`). `merge_lock` reads ps itself because it runs from queued_merge's release copy, which holds only `RELEASE_FILES`.
- `ps_field(field, pid)`: a `ps` column, `None` when the pid is gone. `ps_env()`: the environment (`LC_ALL=C`, `TZ=UTC`) every `ps` read of a start time runs under. `ancestors()`: the pids from this process up to pid 1. `cwd_of(pid)` (via `lsof`), `is_inside(cwd, root)`, `detached(pid)`, `supervising(pid, name)`: probes of a process.
- `conductor_alive(start)`: whether the conductor a `conductor-start` event names is still that process: its `pid` answers kill 0 and its `started` is the pid's start time (`same_start`).

## pinned_scripts
- `CLOUD_UID`: the uid and gid a leaf runs as in a cloud session run as root.
- `is_cloud_root(euid, environ)`: whether `euid` is root and `environ` is a cloud session's; `launch_spec` asks it of what it was passed.
- `cloud_root()`: `is_cloud_root` of this process.
- `hand_to_leaf_user(path)`: as root in a cloud session, give `path` and every entry under it to uid 1000; otherwise nothing.
- `give_to_leaf_user(path)`: `hand_to_leaf_user(path)`, then, as root in a cloud session, set `core.sharedRepository=group`, create the linked worktree's `COMMIT_EDITMSG` when `path/.git` is a file, and give the git common directory and every entry under it group 1000 with group write, each directory setgid.
- `trust(env, directories)`: adds each of `directories` to git's `safe.directory` through `env`'s `GIT_CONFIG_*` variables. `safe_directories(environ)`: the `safe.directory` values those variables hold, no other key's.
- `leaf_user_blocked_at(directory, bits)`: the first parent of `directory`, from the root down, that uid 1000 and gid 1000 cannot search, else `directory` when they lack any of `bits` on it, else `None`; by owner bits for uid 1000's own, group bits for gid 1000's, else the others bits.
- `make_snapshot(worktree)`: empties the snapshot directory the caller has made, named by `worktree` so a run's launches share one path, and returns it. `snapshot_path(worktree)`: that path. `write_snapshot_marker(snapshot, worktree)`: names its worktree. A snapshot's directory name starts `SNAPSHOT_PREFIX`.
- `open_to_leaf_user(tree)`: in a cloud-root session, makes `tree` readable and searchable by the leaf's group, and every directory above it searchable.
- `snapshot_gone(recorded)`, `snapshot_made_for(recorded, worktree)`: bool checks of a recorded path.
- `make_read_only(tree)`: takes the write bits off every file and directory of a snapshot. `remove_tree(tree)`: gives the owner read, write and search on each directory (a mode-000 one included), then removes the tree (raises on what it cannot remove, and, touching nothing, on a tree that is not a real directory). `copy_writable(source, destination)`: the recovery copy, writable. Each changes a mode through a descriptor, never through a symlink.

## tree_digest
- `snapshot_digest`: a sorted list of `(path, token)` tuples, one per entry of a snapshot, the marker included: a directory as `directory`, a file by its content and owner executable bit, a symlink by its target; raises on what it cannot read, on a FIFO, socket or device (never opened), on a file with a second hard link and on a name holding a line break or a control character. `digest_text`, `parse_digest`: its file form, one JSON list; the read raises `ValueError` on any other text. `first_change`: the first entry that differs from recorded entries, or that they name twice, joined to the snapshot, or `None`.
- `plain_entry(path)`: `os.lstat(path)`; `OSError`, never opening it, when it is neither a regular file, a directory nor a symlink. `raise_error(error)`: raises `error`.

## restart_marker
A run's `.tdd/restart-pending` marker, which says a conductor restart is in flight.
- `claim(run, pid, sha="")`: write `<pid>\n`, then `<sha>\n` when given (not atomic). `clear(run)`: remove it, `FileNotFoundError` when absent.
- `sha(run)`: the sha on the marker's second line, `""` when none or unreadable.
- `in_flight(run, *, unreadable)`: whether a live restarter holds the marker. Missing, a dead pid or an impossibly large one: `False`; a live pid: `True`. A marker that cannot say (empty, non-digit, undecodable, unopenable, probe denied) answers `unreadable`, which every caller names: dispatch passes `True`, comment and watch_runs `False`.

## run_activity
- `activity(run, closed=False)`: an Activity (frozen dataclass: `state`, `detail`, `phase`, `actor`, `leaf`, `elapsed_seconds`, `attempts`, `dollars`, `tokens`, `pr`, `bail_phase`, `classification`, `stop_mode`, `cause`) for the run directory; `state` is one of `running`, `stale`, `done`, `stopped`, `bailed`, `refused`, `closed`.
- `state(run)`: just that state word. No journal reads as `running`; a dead pid with no end mark is `stale`.

## run_dir
Where a run lives on disk; the module docstring draws the layout. Paths are str and nothing but `main_tree`, `main_tree_from_files` and `worktree_root_from_files` touches the disk.
- `main_tree(cwd=None, *, missing=)`: the repository's main working tree. A plain clone and its subdirectories answer git's first `git worktree list --porcelain` entry. Where the checkout at `cwd` has a `.git` file it answers as `main_tree_from_files` does: a submodule checkout and a `--separate-git-dir` checkout are their own answer, and a linked worktree of a plain clone, of a submodule or, below the checkout, of a `--separate-git-dir` checkout answers that checkout. It raises `NoMainTree`, or returns `missing` (any value, `""` included) if the caller gave one, when git cannot name a worktree or a linked worktree's git files name no main working tree (such as a bare repository's, or one of a `--separate-git-dir` checkout outside that checkout, its git directory not named `.git`); an `OSError` other than `FileNotFoundError` from reading git's files passes through.
- `main_tree_from_files(start=None)`: the same tree found by reading `.git` files, starting no process: walks up from `start` (default cwd) to the first `.git`; no `.git` answers `start`. A plain clone, a submodule checkout and a `--separate-git-dir` checkout answer the checkout itself. A linked worktree's `.git` file leads through its `commondir` to the common directory, and the answer is the checkout `core.worktree` names (a submodule's), else the nearest directory above whose `.git` leads there, else the parent of a common directory named `.git`. Raises `FileNotFoundError` when a gitdir without `objects` has no `commondir`, the common directory is bare, `core.worktree` names no checkout of it, or neither a directory above nor the `.git` name gives the tree (a `--separate-git-dir` worktree outside its checkout); another `OSError` from reading git's files passes through.
- `gitdir_of(directory)`: the git directory `directory`'s `.git` leads to, the one a `.git` file names, else the `.git` path itself; `merge_lock` finds the main tree's merge tokens in it.
- `worktree_root_from_files(start=None)`: the working tree holding `start` (default cwd), a linked worktree's own root included: the first directory up from it with a `.git`, starting no process; `start` itself when none. `record_answer` redacts it as `<repo>` beside the main tree.
- `STATE_DIR`: `.tdd`, the name of the state directory in the main tree and in each run.
- `main_file(main, name)`: `<main>/.tdd/<name>`. `worktrees(main)`: `<main>/.tdd/wt`. `worktree(main, issue)`: the run of an issue. `main_of_worktree(run)`: the main tree a `<main>/.tdd/wt/<n>` directory sits under, from the layout alone, `None` for any other directory. `branch_issue(name)`: the issue a run's branch `tdd/<n>-<slug>` names, `None` for any other name.
- `run_file(run, name)`: `<run>/.tdd/<name>`. `issue_file(run, issue, suffix="")`: `<run>/.tdd/issue-<n><suffix>`. `ledger(run, issue)`: the run's ledger. `refactor_owed(run, issue)`: the run's owed refactors. `spec(run, issue)`: the run's copy of the issue spec.
- `SPEC_SUFFIX`: that file's suffix, for a path built beside a ledger.
- `PREFLIGHT_SUFFIX`: the suffix of the record preflight writes per issue.
- `REBASE_LEASE`: the file name, in a run's `.tdd/`, of the pre-rebase sha a resume or `rebased-tip` leaves for `push_branch`'s leased push.

## redaction
- `listed_names()`: the names `VERI_REDACT_VARS` lists, its default when it names none; `run-leaf.sh` warns, naming each, when `VERI_LEAF_ENV` passes one to a leaf.
- `redact(text)`: `text` with `[redacted]` for every match of `gh[pousr]_[A-Za-z0-9]{36,}`, `github_pat_[A-Za-z0-9_]{22,}`, `sk-ant-[A-Za-z0-9_-]{20,}` and `AKIA[0-9A-Z]{16}`, and every occurrence of the value (8 characters or more) of a variable `VERI_REDACT_VARS` names, as is and as a JSON string escapes it (default `GH_TOKEN GITHUB_TOKEN ANTHROPIC_API_KEY CLAUDE_CODE_OAUTH_TOKEN VERI_OAUTH_TOKEN`; set but empty or blank, the default too: value redaction cannot be turned off). Every shape and value is matched on the text joined across its split points: a line break or its JSON escape (`\n`, `\r`), with the blanks and one backslash before it and the next line's indent and markdown prefixes (`> `, `- `, `* `, `+ `, `# `, nested) and a gh CI log's `<job>\t<step>\t<ISO timestamp>Z ` or a bare ISO timestamp, or a zero-width character (U+200B, U+200C, U+200D, U+FEFF, U+00AD); the text from a match's first character to its last is replaced, the split points inside it included, so a secret split anywhere is replaced whole. A token that ends a line takes nothing of the next line with it when it has its documented length (`gh[pousr]_` 36, `github_pat_` 82, `AKIA` 16 characters after the prefix, a listed value exactly), while an `sk-ant-` key, whose length varies, may take up to 101 minus its own length of the next line's first characters. A token glued to the next is two; a base64 or base64url run that decodes to one is replaced whole, and adjacent ones read as one `[redacted]`. One pass over the text: a 1 MB body takes well under a second. Text with nothing to redact comes back unchanged. `bounded` passes every argument of a `gh` command line, and the `input` it hands `gh` on stdin (str or bytes), through it, and a file the command line hands `gh` (`--input <file>`, `--body-file <file>`, their `=` forms, `-F`/`--field <field>=@<file>` and the glued `-F<field>=@<file>`, `--field=<field>=@<file>`) whose contents hold something to redact is handed as a redacted copy in a private directory (`mkdtemp`, mode 0700) removed after the call, the file itself unchanged. `run_records` passes every string it carries through it too. So every comment, issue title and body, and PR body veri hands `gh` is redacted; `test_github_redaction.py`'s ratchet fails on a `gh` command line named anywhere else.
- `OAUTH_TOKEN_FILE`: the name of the variable that holds the token file's path, `VERI_OAUTH_TOKEN_FILE`.
- `oauth_token_in_file(environ)`: the content of the file `VERI_OAUTH_TOKEN_FILE` names in `environ`, `""` when it names none that can be read; `redact` and `redact_listed` read it as a listed value. The token travels in that owner-only file: `conductor_launch` writes and deletes it, this reads it (for `leaf_launch_env.cloud_oauth_token` too), and a leaf gets neither `VERI_OAUTH_TOKEN` nor `VERI_OAUTH_TOKEN_FILE`.
- `redact_listed(raw)`: the bytes `raw` with `[redacted]` for every listed value alone, as is or JSON-escaped; no token shapes, split points or base64, every other byte kept. `run-leaf.sh` and `conductor_relay` write their streams through it, so there the values of the variables `VERI_REDACT_VARS` names, and no other token-shaped string, are written `[redacted]`.
- `settled_length(raw)`: how many bytes at the start of `raw` come before any listed value the end of `raw` leaves unfinished, cutting through no complete one; `run-leaf.sh` redacts and writes those and holds the rest back until its next read, or the leaf's end.
- `redact_local(text, run, also=())`: `text` with the same two layers applied line by line for the run at `run`, each path in `also` written `<repo>` too (a line still leaking after the first is `<redacted>` whole, the other lines kept); `run_records` re-exports it; `pr_body` passes every PR body it writes through it, and `github.published` every comment body veri posts.
- `PATH_START`, `PATH_END`: regular-expression sources for the boundary before and after a local path, so `/tmpfile` is no `/tmp`; `published_comment` builds its pattern on them.
- `redactions_for(run, also=())`: the two layers `redact_local` applies for the run at `run`. `redact_text(text, redactions)`: `text` through the token redaction and those layers. `redact_value(value, redactions)`: the same through every string of a JSON value, keys included.

## redaction_names
The names `redaction` replaces with `<host>` and `<user>`, learnt with no process.
- `host_forms(preferences)`: the names this machine goes by: `socket.gethostname()`, `platform.node()` and the `LocalHostName` and `ComputerName` of the plist at `preferences`, each with its first DNS label, with `.local`, and with `-` and space written either way; an IP-looking name is kept whole, and a form that is all digits or under 3 characters is left out.
- `account_names()`: the home directory's last component and `getpass.getuser()`; a name under 3 characters, or veri's own, is left out.

## run_pins
The pin files a launch records under `.tdd/` as `issue-<n>-<name>`; each pin's writer and reader sit together, except the hard-timeout pin, which `leaf_timeout` writes.
- `settled_timeout(root, issue)`: the run's pinned hard timeout (`<root>/.tdd/issue-<issue>-timeout`) as the digits written, `None` when unpinned; raises `MalformedTimeout` (`path`, `text`, `not_a_number`) for a pin that is not a whole number of seconds >= 1.
- `timeout_pin_path(root, issue)`: that pin's path. `valid_timeout_pin(text)`: whether a pin's text is one `settled_timeout` accepts, the check `conductor_launch` applies to a carried pin before restoring it.
- `write_skip_verify(root, issue, listed)`, `skip_verify(issue, *roots, unreadable_raises=False)`: the VERI_SKIP_VERIFY list; an unreadable pin answers `None`, or raises its `OSError` with `unreadable_raises`; the read answers the stripped text of the first root holding the pin, `None` when none does.
- `write_conductor_model(root, issue, model)`, `conductor_model(issue, *roots)`: the conductor's model, read the same way.
- `write_launch_env(root, issue, environment)`, `launch_env(issue, root)`: records only the `VERI_*` names veri reads that a restart relaunches with (VERI_NEW_SKILL left out, and no credential-shaped name), at mode 0600; the read is `{name: value}`, `None` when the run recorded none.
- `LEAF_TOOLS_SETTING`: the name of the leaf-tools setting, `VERI_LEAF_TOOLS`, for its readers.
- `credential_shaped(name)`: whether `name` contains `TOKEN`, `KEY`, `SECRET` or `PASSWORD`.
- `write_baseline_full_tier(root, issue, mode)`, `baseline_full_tier(issue, root)`: the baseline full-tier mode, `None` when unpinned.
- `write_snapshot_digest(root, issue, digest)`, `snapshot_digest(issue, root)`, at the suffix `SNAPSHOT_DIGEST`: the digest of the launch's skill snapshot, as written; `None` when none was recorded, other `OSError`s raised.
- `write_branch_base(root, issue, sha)`, `branch_base(issue, root)`, at the suffix `BRANCH_BASE`: the run's branch base, `<sha>\n`, written by `preflight` in the main working tree when a fresh run's branch is cut (its `.tdd/` made when missing) and read back, stripped, on a resume (restored from origin's `refs/veri/runs/<n>` when the main tree has none and the carried sha is hex and an ancestor of HEAD); `OSError` (`FileNotFoundError` when none was recorded) raised.
- `gitignore_seed()`: the bytes a run's `.tdd/.gitignore` is seeded with, derived from the pin suffixes the module names.

## run_records
A run's records on origin's `refs/veri/runs/<n>`: a commit with no parent holding `.tdd/events.jsonl` (the issue's lines and those naming no issue), `.tdd/issue-<n>-skill-commit`, `.tdd/issue-<n>-timeout` and `.tdd/issue-<n>-branch-base`, each read from the run, else from the main tree it sits under, every string first passed through `redaction`'s redaction of token shapes and listed values (`[redacted]`), then redacted in two layers (the named spellings of the paths, the account name and the host names readably; then any string whose decoded, case-folded copy still holds one, whole, as `<redacted>`): only what a reader restores travels. git errors raise `git.GitFailed`.
- `IDENTITY`: the `GIT_AUTHOR_*` and `GIT_COMMITTER_*` name and email veri commits these records as; `session_cost` commits its session record with it too.
- `parentless_commit(out, files, directory, message, **commit_options)`: the commit with no parent holding `files`, `{name: bytes}`, under `<directory>/`; `out(*args, data=None)` runs git and returns its stripped stdout, and takes `commit_options` on the `commit-tree` call. `session_cost` builds its session commit with it.
- `ref(issue)`: the ref's name, `refs/veri/runs/<issue>`.
- `move(issue, cwd)`: pushes the branch `veri-runs/<issue>` to origin's `refs/veri/runs/<issue>` and deletes the branch on origin. `move_closed(issue, cwd)`: the same, but with no `refs/veri/runs/<issue>` on origin it only deletes the branch.
- `delete_branch(issue, cwd, runner=None)`: deletes the branch `refs/heads/veri-runs/<issue>`; given a `runner(worktree, *args)`, as the one `push origin --delete` call on it.
- `delete_ref(issue, cwd)`: deletes origin's `refs/veri/runs/<issue>`, bounded by `VERI_GIT_NETWORK_TIMEOUT`; `None` when deleted, absent or with no origin, else the reason in one line. Never raises.
- `delete(issue, cwd)`: `delete_ref`, then `delete_branch`; the `delete_ref` answer.
- `push(run, issue)`: replaces origin's ref with the run's records; `run_mirror.replace_run_record` calls it.
- `after_push()`: pushes the records of the issue the current branch `tdd/<n>-<slug>` names, replacing the ref; nothing on another branch; a failure is one stderr line, never raised. Its check for an unanswered `veri-owed: move` keeps the issue's comments answers, with their tags, in `.tdd/issue-<n>-comments-read`, so the next push sends them.
- `redact_local(text, run, also=())`: `redaction.redact_local`, re-exported: `text` with the same two layers applied line by line for the run at `run`, each path in `also` written `<repo>` too (a line still leaking after the first is `<redacted>` whole, the other lines kept); `pr_body` passes every PR body it writes through it, and `github.published` every comment body veri posts.
- `read(issue, name, cwd, fetch=True)`: the text of `.tdd/<name>` in origin's ref, fetched into the clone at `cwd` under the same ref; `None` when origin, the ref or the file is missing. With `fetch` false the clone's ref is read as it stands, unfetched.

## run_ref
- `ref(issue)`: the ref's name, `refs/veri/runs/<issue>`; `run_records` re-exports it.
- `read(issue, name, cwd, fetch=True)`: the text of `.tdd/<name>` in origin's ref, fetched into the clone at `cwd` under the same ref (and origin's branch `veri-runs/<issue>`, the later commit of the two read); `None` when origin, the ref or the file is missing, or the fetch ended at `VERI_GIT_NETWORK_TIMEOUT` (said in one stderr line). With `fetch` false the clone's ref is read as it stands, unfetched. `run_records.read` and `metrics` call it.

## run_end
- `run_end(run_dir)`: `(ended, cause, standing mark)` for a run, from its events. With no standing mark and no live conductor, a re-posted Done still ends the run as `done`, its mark the latest `done` event: a `comment kind=done` after the last `resume` (no later `resume` or `step-added`), followed by a `ci-wait` stage whose last `stage-end` has status 0; with no `ci-wait` after it, or one pending or red, the run is not done (#4792). `standing_mark(events, ends=MARKS)`: the mark that ended the run, the last of `ends` no `resume` or `step-added` followed, `{}` when none stands; `MARKS`: the ending events, each to its cause.
- `latest_result(path)`: `(launched, latest result record or None)` of a conductor log. `conductor_log(run_dir, issue)`: its path.
- `handback_may_stand(state, events)`: whether a pr-ready `vish-handback` can finish a run: its state is `bailed`, or `stale` with a `bail` in its journal. `run-finished.sh` and `comment.sh done` both ask it.

## stop_modes
- `STOP_MODES`: `("at-ledger", "at-leaf", "now")`. `stop_mode_known(mode)`: bool. `modes_named()`: the modes as a phrase.

## extract_result
- `extract(data)`: the text of the last report-bearing `result` record of a stream-json log, newline-terminated; `data` unchanged when it has no result.

## leaf_log
- `result_records(lines)`: every `{"type":"result", …}` record among a leaf log's lines, in order.
- `result_text(line)`: the result string of the result record on one line (str or bytes), else `None`. `last_result_text(lines)`: the final one, else `None`.
- `cost(lines)`: dollars, `total_cost_usd` (missing or null counts 0) summed over the result records that carry a `result` field.
- `plain(number)`: the number as Python prints it, or as a plain decimal when that is exponent form (`1e-05` → `0.00001`), the text a journal's dollar figures are written in.

# Ledger and plan

The ledger of a run: reading its steps and finding the next one to do, growing, dropping and reordering them, the replaces-case steps, and checks of the plan itself. Ticking a step is in Frozen tests and case history (`tick_ledger` imports `tests_frozen`, which this group may not). Builds on Run state and journal and Foundations.

- `add-ledger-step.sh`: append a planned (`⟦added⟧`) step to the ledger; an `⟦early-code⟧ ⟦diff-checked⟧` step needs no criterion tag, since the step it goes before may carry none.
- `add_ledger_refusals`: the refusal checks `add_ledger_step` runs before it writes a ledger.
- `clear-refactor-pending.sh`: remove a step's `⟂ refactor pending` mark.
- `criterion-finished.sh`: whether every step of an issue criterion is ticked.
- `drop-ledger-step.sh`: remove a step from the ledger.
- `early_code`: `step(open_step)`, the text of the `⟦early-code⟧ ⟦diff-checked⟧` step that deletes the code written ahead of the open step's test; `discard-passing.sh` inserts it before that step, at most once per step, when `fails-at-base.sh` exited 0.
- `extra_code`: `step(behaviours)`, the text of the one `⟦diff-checked⟧ ⟦branch-repair⟧` step that deletes the code of every behaviour a branch REJECT left unpinned. Its leaf answers each with one `NEEDED: <behaviour> | <why>` or `NOT_NEEDED: <behaviour> | <why>` line, and adds a `NEEDED:` line for a behaviour of the branch base the step does not name where taking a named one out would need added code to put it back; each `NEEDED:` behaviour, that one included, then becomes a red/green `⟦branch-repair⟧` step whose Red may not pass before its code is written, and each `NOT_NEEDED:` one is listed in the pull request under `## Extra code this run removed`.
- `ledger-growth.sh`: check every step the verified plan did not hold is recorded and marked `⟦added⟧`; nothing bounds how many there are (ADR-0042).
- `ledger-steps.sh`: list the ledger's steps.
- `ledger_unit`: the unit a skill-edit step names; `ledger` re-exports it.
- `ledger_writers`: tick, phase-mark and clear a step in a ledger text, over `ledger`'s grammar.
- `next-pending-refactor.sh`: the next step whose refactor is pending.
- `next-unchecked.sh`: the next unchecked step.
- `plan-reverify.sh`: check the plan is still the one verified.
- `preserve-attempt.sh`: save a leaf's uncommitted attempt aside.
- `replan.sh`: whether a re-plan is left under both `VERI_REPLAN_STEP_BUDGET` (the current step's) and `VERI_REPLAN_BUDGET` (the run's).
- `reorder-ledger-steps.sh`: move a ledger step.
- `replaces-case-survivors.sh`: replaced cases that still exist.
- `resume-clean.sh`: discard a resumed run's uncommitted changes.
- `unreplaced-cases.sh`: bash cases a replaces-case step names with no pytest replacement.

## add_ledger_step
- `add(request, options=Options())`, with a `Request(path, where, anchor, texts)` and an `Options(criterion=None, planned=False, regrade=False, commit=True)`: what `main` does once parsed, for an in-process caller: inserts `texts` after, before or instead of the one step holding `anchor`; `regrade` skips the skill-edit unit checks, for the regrade steps `diff_step` appends on prose a repair left owing (#4918); `commit=False` leaves the amendment to the caller's commit. Same exit codes (0 inserted, 1 a clean negative, 2 refused) and same stderr as the script.

## early_code
- `MARK`: the early-code step's mark name, which `add_ledger_step`, `build_develop_prompt` and `build_verify_prompt` test a step for.
- `step(open_step)`: the early-code step's text, quoting `open_step` without its trailing marks, its first space a no-break space so that no other ledger line holds the open step's text. A ledger item starting with it is how `discard_passing` knows that step has had its early-code step.

## extra_code
- `step(behaviours)`: the extra-code step's text for those behaviours.
- `recognises(step)`: whether a ledger step is an extra-code step.
- `named(body)`: the behaviours an extra-code step's body names.
- `key(behaviour)`: the form two spellings of one behaviour compare equal in.
- `unjudged(step, lines)`: the behaviours an extra-code step names without exactly one reasoned line among `lines`.
- `judged(step, lines)`: an extra-code step's text with `lines` before its trailing markers.
- `removed_listing(spec)`: the list that follows the extra-code fragment in both leaves' prompts: the behaviours that the extra-code steps of the ledger `issue-<n>.md` beside `issue-<n>-spec.md` name and its `## Extra code this run removed` section gives a reason for, without the reasons.
- `repairs(step, needed)`: one red/green `⟦branch-repair⟧` step per behaviour an extra-code step names that a line of `needed` gives a reason for, and one per line with a reason that names none of them; `needed` is the leaf's `NEEDED:` lines, its `NOT_NEEDED:` ones going to the pull request's `## Extra code this run removed`, and such a step's Red may not pass before its code is written.
- `REJECTED`: the phrase that precedes the behaviour in the text of a `⟦branch-repair⟧` step.
- `REMOVED_HEADING`: the line that opens a ledger's section of removed extra code, its newlines included.

## issue_body
The one reading of a GitHub issue's markdown body: its `## <heading>` sections, acceptance criteria and blockers. Built on `markdown_sections.fenced_lines`; indexes count lines of `body.split("\n")`. It sits here because it reads the checkbox lines with `ledger.STEP_RE` and the GitHub modules may build on Ledger and plan.
- `CRITERIA`: the heading `## Acceptance criteria`, to hand `spans` (or `section`) for the criteria.
- `spans(body, heading, *, prefix=False)`: `[(start, end)]`, the content lines under each matching heading (start the line after it, end exclusive).
- `section(body, heading, *, prefix=False, occurrence="last")`: the text, `None` when the heading is absent. `occurrence` is `first`, `last` or `all`.
- `criteria(body, *, prefix=False, occurrence="last")`: `[(index, line)]`, the unfenced checkbox lines (`ledger.STEP_RE`) under `## Acceptance criteria`; the k-th criterion is `[k - 1]`.
- `blockers(body, repo)`: the issue numbers under the first `## Blocked by`, as `#<n>` or `https://github.com/<repo>/issues/<n>`; an empty `repo` reads any github.com issue URL as local.
- `add_blocker(body, new)`: `body` with `- #<new>` listed under `## Blocked by` (pinned by `test_coverage_blocker`: every section starting with it, every `None` line).

A heading matches when it equals the heading once stripped (CRLF and trailing whitespace tolerated; `prefix=True` also accepts a suffix); a heading inside a fenced block is none; a section ends at the next unfenced `# ` or `## `; the last occurrence wins unless `first` or `all` is asked. Callers: `blocked_by`, `report_cache`, `tick_issue_criterion`, `ledger_steps`, `add_ledger_step`, `refresh_spec`.

## next_pending_refactor
- `refactor_pending(record)`: the ledger record `next-pending-refactor.sh` prints, a checked step still carrying ` ⟂ refactor pending`.

## ledger
The ledger is a checkbox list; steps carry `⟦…⟧` markers and `⟂` phase marks.
- Reading: `read_ledger(path)`, `read_ledger_stdin()` (the ledger text on stdin; None, stdin unread, for a socket or terminal; OSError), `answer_from_stdin(answer)` (`answer(text)` over that text; 2 when it is None), `print_first_step(selects)` (prints the text of stdin's first step `selects` accepts; 0, 3 when none does, 2 for a refused stdin), `decode_ledger(data)`, `ledger_items(text)`, `ledger_steps(text)` (one `Step` per step line, a named tuple `(number, state, kind, pending, added, criterion, text)`: `number` the 1-based position as a string, `state` `open` or `done`, `kind` the trailing ⟦full-suite⟧ / ⟦human-owed⟧ / ⟦diff-checked⟧ mark, else `human-owed` or `step`, `pending` `"1"` or `"0"`), `items_at(rev, path)` (OSError when git cannot show it).
- Writing: `replace_ledger(path, data)` (OSError), `rewrite_ledger(path, text)` (None on success). The step writers are in `ledger_writers`.
- A step: `listed_phases`, `next_phase`, `unphased`, `trailing_markers`, `unit_of` (str/list/None), `carries_mark(text, name)`, `body(step)` (the text before its first ` ⟂ `), `is_added`, `is_human_owed`, `has_kind(step, mark)` (a kind mark in the trailing marker run or a leading ⟦skill-edit⟧; a mark quoted elsewhere is none), `is_skill_edit`, `is_go_red`, `go_red_probe(step)` (`(file, old, new, case)` of a ⟦go-red⟧ step's probe, `None` without one), `is_retired(text)`, `handed_out(record)`: predicates and parts of its text. `same_step(one, other)`: two step texts name one step, equal once each drops its `⟦…⟧` marks and its trailing ` ⟂ ` suffix (PRD 038.1 SC3); the one comparison a fused stage makes of its record's step.
- Resolving a reference: `step_at(steps, reference, *, text_matches=same_text, by_index=False)` is the `Step` a step number or a step's text names, `None` for "no such step". By default digits are a 1-based position (`"01"` is step 1, never looked up as text); `by_index=True` takes only a step's own `number` string and then falls back to text; `text_matches(reference, text)` is the text rule (equal, the first match wins). `supervise` (equal text, and prefix text for `⟦ci-repair⟧`) and `preserve_attempt` (`by_index`, text or text without its criterion tag) call it.
- Building and checking: `mark(phase, state)` (the ` ⟂ <phase> <state>` a phase appends to its step), `new_step(text, criterion)`, `open_step_line(text)`, `retire_mark(reason)`, `multi_tag_refusal(steps)` (`""` if fine), `untagged_refusal(steps)` (`""` if fine), `oversize_region(steps)` (the text of the first seam,surround step with more than four ⟦replacement⟧ steps before the next one, `None` without one), `ledger_path(run_dir, issue)` (a delegate of `run_dir.ledger`; only `later_owner` calls it, deleted once PR #3792 lands), `added_file(path)` (the sibling `-added.md` path of a ledger file).
- Constants: `STEP_RE`, `ITEM_RE`, `KIND_RE`, `CRITERION_RE`, `CRITERION_TAG`, `ADDED_MARK`, `PENDING_MARK`, `OPEN_STEP`, `TICKED_STEP`, `OWED_REFACTOR_MARK` (the ⟦owed-refactor⟧ step kind: diff_step and pr_checks read it), `DIFF_CHECKED_MARK` (the ⟦diff-checked⟧ step kind: add_ledger_step, diff_step, red_half, resume_rebase, run_step, scope_check and step_tick read it), `GO_RED_MARK`, `GO_RED_PROBE_RE` (a ⟦go-red⟧ step's probe: go_red_step and tick_ledger read it), `MIGRATE_PHASE` (the `migrate` phase: caller_breaks and ledger read it), `INTERFACE_PHASES` (the phases of an interface change: `migrate`, `contract-a`, `contract-b`). The constant `STATE_OPEN` is the `state` of an unfinished step, used inside `ledger` only.
- `LEDGER_NAME`: the pattern a ledger file's name `issue-<n>.md` matches, its group the issue number; add_ledger_step, ledger_growth and scope_check read it.
- `REPLACEMENT_MARK`: `⟦replacement⟧`, the mark of a step whose case must fail before its code exists; red-half's, `revise.sh`'s and `scope-check.sh`'s.
- `BRANCH_REPAIR_MARK`: `⟦branch-repair⟧`, the mark of a step a `verify-branch` REJECT adds.
- `REGION_RE`: the pattern of one legacy region a step names; `regions(text)`: the regions step <text> names, else the step's text without the ledger's marks; `replaced_code`'s and `tick_ledger`'s.
- `SEAM_PHASES`: `["seam", "surround"]`, the listed phases of a step that names a legacy region; `build-verify-prompt.sh`'s, `replaced-code.sh`'s and `scope-check.sh`'s.
- `RETIRE_PINS_MARK`: `⟦retire-pins⟧`, the mark of the step that deletes a run's pins; `case_deletions`', `diff_step`'s, `revise.sh`'s and `scope-check.sh`'s.
- `FILE_LENGTH_MARK`: `⟦file-length⟧`, the mark of a step that splits a file that is too long; `diff_step`'s.
- `unmarked(text)`: `text` with each `⟦…⟧` as `[…]` and no `⟂`, so a step built from it carries no mark of its own; `flat(text)`: that on one line.

## ledger_writers
The writers of a step, over `ledger`'s grammar; each takes a ledger text and writes no file.
- `ledger_tick(text, matcher, pending=False)`, `ledger_mark_phase(text, matcher, phase, owed=False)` (ValueError when the step lacks the phase), `ledger_mark_surround_short(text, matcher)` (`(None, text)` once the step carries ` ⟂ surround short`; ValueError when `surround` is not its next phase), `ledger_clear_pending(text, matcher)`: each returns `(changed, text)`.
- `tick_line(match)`: a `STEP_RE` match with its box ticked.

## ledger_steps
- `current_record(records)`: the current step of `ledger.ledger_steps` records (the first done step whose refactor is pending, else the first open step), `None` when there is none.
- `current_or_last_done_record(records)`: the step `ledger-steps.sh current-or-last-done` prints, the current step else the last done one, `None` when neither; `coverage_blocker` names it as the region of the issue it files after a Cover report.

## preserve_attempt
- `preserve(repo, issue, step, phase, attempt, mark="", env=None)`: saves the work tree as a commit under `refs/veri/attempts/…` without touching the branch; returns 0, 1 (stderr message) when the ref or leaf files cannot be written, or a failed git step's code.

## replaces_case
- `parse(step)`: `(case names, suite)` of the clause, `None` when unreadable.
- `is_replaces_case_step(step)`: bool. `quote_of(step)`: the quote character of its names. `refusal(step)`: the reason a step's clause is malformed, `None` when fine.

# Leaf launch and supervision

How a leaf is launched through the supervisor, detached, waited for and timed, and how its stream log is read. Builds on Run state and journal, Ledger and plan, Target suites and tiers, Veri's own test runner, Frozen tests and case history and Foundations.

- `detach-command.sh`: start a command detached and wait for it; `wait --alone <cmd>` reruns a red one's targets alone, detached: exit 3 at the wait's limit while they go on, a later `wait` carries on without running a target again, `start` with the same name stops and drops them, a rerun that died with no answer is exit 2, and a `now` stop ends the wait, `stop-run.sh --mode now` stopping the rerun's whole process group.
- `detach-leaf.sh`: launch a leaf detached.
- `fused`: what a fused script shares: an inner call from this skill's scripts directory, printed with its exit code, a `Stop` at the first call that is not clean, its `stopped at` line, and the settled `key=value` file.
- `diff-leaf-deviation.sh`: check a leaf's diff stayed within what its phase may change.
- `harvest-usage.sh`: turn a leaf log's usage into a `usage` event.
- `leaf_launch_env`: what a leaf's environment holds: the allow-list, the cloud OAuth token and the environment built from them.
- `leaf_launch_files`: the private git config and CA bundle a leaf is given, and the complaint of an OSError met making or launching it.
- `launch_inputs`: whether a leaf's launch inputs are usable; `unusable(argv, step)` answers None for usable ones.
- `launch_proof`: which proof a leaf lacks before it may launch; `missing(name, step, text_of_step, repairs_ci)` answers None for a leaf that lacks none.
- `launch_gates`: whether a leaf may launch. `launch_plan(argv)` answers a `Launch`, or the first gate's `Refusal` (`perform()` writes it and returns 2), its docstring the table of the twenty gates; `launch_refused(role, env, name, reason)`; the gates' groups `argument_refusal(argv)`, `settled_timeout(issue)`, `kill_poll_setting()`, `whole_number_settings()`, `owner_refusal(name, ownerfile, exitfile)`, `snapshot_refusal(issue, name, role, leaf_env)` and `leaf_setup(name)`; `ledger_step(issue, step, **rule)`, `starts_with(reference, text)`, `ci_repair_step(issue, step)`, `step_text(issue, step)`, `whole_number_refusal(var, value)`; and what a refusal is written with, `write_line(path, value)`, `tolerated(name, action, path, op, *args)` and `mark(role, env, *fields)`.
- `snapshot_drift`: whether the skill snapshot a run's leaves launch from has changed; `drift(issue, scripts)` answers None for a run that needs no refusal.
- `leaf_alive`: whether the leaf an owner file names is alive, and the bounded wait for it to end.
- `leaf_watch`: when a running leaf is stuck. `watch_leaf(holder, launch, clocks, alive_every)` watches it until it ends or is killed, `(status, reason, rc)`; `Watch` holds a launch's kill settings and `Clocks(log, waitfile, watch, start)` one attempt's kill windows, `start` a `Start(wall, awake)`; `kill_stuck(launch, leaf, reason)`, `pause(poll)`, `now()`, `mtime_of(path)`; and the stream-log readers `log_growth(log, offset)`, `heartbeat_line(line)`, `command_head(command)` (cut at `TOOL_COMMAND_LIMIT`) and `log_in_flight_tool(log)`.
- `leaf_signs`: the signs that tell whether a running leaf is stuck: `poll_interval()`, `open_tool_call(text, head_of)`, `lock_waited(marker)`, `tool_idleness(seen, reading, lines, window)` (`reading` is a `Reading(at, cpu)`) and `leaf_end(leaf, rcfile)`, and the stream log's record key `TYPE_KEY`.
- `leaf-launchable.sh`: probe whether a leaf can launch here.
- `permission_probe`: probe whether `claude` may run under `bypassPermissions` here (one haiku turn writing probe files), and read the permission settings that decide it.
- `leaf-model.sh`: resolve the model a leaf runs on.
- `leaf-role.sh`: map a leaf's name to its role.
- `leaf-timeout.sh`: derive a leaf's hard timeout.
- `run-leaf.sh`: run one leaf.
- `supervise.sh`: the watchdog every leaf runs under. It gives each attempt's leaf `VERI_LEAF_DEADLINE`, the second on its awake clock at which that attempt's hard timeout ends it as reckoned at its start (a wait for the full-run lock moves the kill later, never the time given), or the earlier time it was itself started with.
- `wait-leaf.sh`: wait for a detached leaf's completion file.
- `leaf_tree_guard`: snapshot the repository before a verifier leaf or a supervised verdict, report what it changed and put it back.
- `production_snapshot`: `ProductionSnapshot()` holds the modified tracked non-test files a red leaf must not change; `restore()` puts them back, yielding each path written.

## context_limits
- `context_limits(excludes=(), settings=None)`: the list of `claude` options that limit what a veri session loads; `excludes` adds `claudeMdExcludes` paths after the global `CLAUDE.md`, `settings` further keys of its one `--settings` object (`run_leaf` passes a caller's `--settings <json object>` there, as `verify` gives its write-ban hook).

## leaf_tree_guard
- `snapshot()`: a `Guard` over the repository as it is now, or `Unreadable` / `ConfigUnreadable` when that cannot be read.
- `Guard`: `changes()` is the first finding (`Unreadable`, `Changed`, `ConfigUnreadable`, `ConfigChanged` or `None`); `restore(changed)` puts the tree and `HEAD` back; `restore_unreadable()` restores after an `Unreadable`.
- `start(args, **kwargs)`: a `subprocess.run` answering a 127 CompletedProcess when the program cannot start. `git(*args, env=None)`: its stdout captured, stderr dropped. `in_temp_index(*args)`: `git <args>` over a temporary index holding the work tree.

## fused
What a fused script after preflight shares (PRD 027 FC1-FC4, FC10, FC14).
- `script(name)`: `name` in this skill's own scripts directory.
- `run_script(name, *args, cwd=None, env=None, stdin=None, out=None, err=None, run=None)`: one process's `(code, stdout, stderr)`, printing nothing; `call` prints around it.
- `label(name, *args)`: the call as one line, a newline inside an argument written `\n`.
- `call(name, *args, **kw)`: one process (`stdin`, `out` and `err` redirections, a `run` such as `github.bounded`), printing a line naming the call and its exit code, then its stdout, and passing its stderr through. `checked(where, name, *args, ok=(0,), **kw)`: `call`, raising `Stop` on an exit outside `ok`; its stdout otherwise. `shown(name, *args, out=None, err=None, stdin=None, **_)`: the line naming a call, with its redirections. `run_script(name, *args, cwd=None, env=None, stdin=None, out=None, err=None, run=None)`: `(code, stdout, stderr)` of one process, printing nothing.
- `quiet()`: a context within which `call` prints only the line naming each call, never its stdout (`revise.sh`, PRD 038.9 RVS14).
- `Stop(where, what, code)`: the first outcome that is not clean. `stopped(stop)`: prints its `stopped at <where> <what>` line; the exit code, the inner code when neither 0 nor 3, else 1.
- `record_green(where, n, wt, fast, full)`: records the green baseline for `HEAD`'s tree through `baseline-full-tier.sh --record-green`, a `Stop` at `<where>` on a failure.
- `conductor(wt)`: `{"pid", "started"}` as `<wt>/.tdd/conductor.pid` names them, `None` without one: the conductor a wait record is written for (FC7).
- `settle(wt, n, name, lines)`: writes `.tdd/issue-<n>-<name>` and prints its lines; 0. `read_settled(path)`: its `{key: value}`; OSError when unreadable. `read_lines(lines)`: the `{key: value}` of a settled file's lines. `settled_file(wt, n, name)`: that file's path.
- The fused halves of a step (PRD 027.4-027.6): `entry(argv, name, run)`, their main (usage and 2, the `stopped at` line on a `Stop`, `waiting on <name>` and 3 on a `Waiting(name)`, a wait whose slice ran out); `step_env(n, step, **more)` and `mark(where, wt, n, step, *fields, **more)`, the run context and a conductor mark.
- `check_stop(where, wt)`: a leaf launch's stop check; `Stop` at `where` unless `stop-requested.sh` exits 3, or 0 saying `at-ledger`. `launch(where, wt, name, command, *args, env, out, err, clear=())`: a leaf under *Launching a leaf* (FC8), stopped with exit 2 by `refused_by(where, wt)` before it removes or opens any file while `.tdd/leaf.owner` names a live leaf (`leaf_alive.live_leaf`, supervise.sh's own test of a live owner; no wait here, its own name included), so a refused launch leaves every leaf output as it was (#5044). `wait_over(code, at, record)`: what follows a wait, `Waiting(at)` on 3, else the record removed. `wait(wt, n, owner, name, rejected_step=None)`: `wait-leaf.sh`, raising on 3, else the leaf's code with the wait record removed, or, with `rejected_step`, moved to owner `<owner>-rejected` naming that step on a `verdict-<phase>` exit 1, for `revise.sh` to hand back (PRD 038.9). `save_wait`/`load_wait(wt, n, owner, …)`: the wait record `.tdd/issue-<n>-<owner>-wait` (`wait_record(wt, n, owner)` its path), discarded under another conductor (FC5-FC7).
- `TEST_CHANGE_LEAF`: the name of the leaf that gives the `test-change` verdict.
- `NEEDS_VALUE`: the key of the leaf-report line that asks for a value, read by `red_half`, `green_half`, `diff_step`, `reroute` and `run_step`.
- `TEST_CHANGE_REASON`: the file name, under `.tdd/`, of the `test-change` verdict's reason.
- `start_test_change(where, wt, n, base, cases, env)`: that verdict's launch at `where`, as `TEST_CHANGE_LEAF`, under `env`; `preflight_test_change`, `resume_rebase` and `step_close` start it through this. Its command and output files are what `test_change_launch(n, base, cases)` returns.
- `bail_test_change(wt, n, cause, run)`: `bail.sh <cause> test-change` with that reason file as the note, run through `run`; the one such call. `stop_on_no_test_change_verdict(where, wt, n, call, stop, bail)`: what follows a verdict with no answer, for `preflight_test_change` and `resume_rebase`: `stop` with exit 2 when `stop-requested.sh`, run through `call`, says `now` (`fused.stop_if_now`), else the `no-verdict` bail through `bail`, then `stop`.
- `test_change_reason(wt)`: the text of the run's verify-test-change reason file.
- `approve_test_change(where, wt, n, cases, run=checked)`: the `cases` re-recorded with that reason as the approval, then the `test-change` comment, each call made as `run(where, …)`, which raises on a failure at `<where>`. `preflight_test_change` passes `preflight_support.checked`, for its own `Stop`.
- `report(where, wt, path, *keys, every=False)`: a leaf's report lines through `extract-result.sh`, printing none of it (FC2). `changed_paths(where, wt)`: each changed or untracked file, one by one (`git status --porcelain --untracked-files=all`), a rename by its new path.

## harvest_usage
- `harvest(name, env)`: appends the `usage` event for leaf `name` from its log's closing result record.
- `usage_pairs(record)`: the `key=value` event fields of one closing result record that carries `usage`.

## leaf
- `launch(name, prompt, *args, env=None)`: runs the leaf through `supervise.sh`; the CompletedProcess with stdout captured.

## leaf_launch_env
- The allow-list is the module's own: the names and prefixes it lets into a leaf's environment, and the names it never does.
- `cloud_oauth_token(environ)`: the `CLAUDE_CODE_OAUTH_TOKEN` a launch from `environ` must be given, else None: a non-empty `VERI_OAUTH_TOKEN`'s value, else the content of the file `VERI_OAUTH_TOKEN_FILE` names, when `environ` holds no non-empty `CLAUDE_CODE_OAUTH_TOKEN`, in a cloud session or not; `conductor_launch` gives it the conductor, `leaf_launchable` its `claude auth status`. The token travels in that owner-only file: `conductor_launch` writes it and deletes it when it exits, `run_leaf` (through `leaf_environment`) and `leaf_launchable` read it here (`redaction` reads it too), and a leaf gets neither `VERI_OAUTH_TOKEN` nor `VERI_OAUTH_TOKEN_FILE`.
- `leaf_environment(environ)`: the environment a leaf's `claude` is started with: the names of `environ` the leaf allow-list passes, session variables stripped, `CLAUDE_CODE_OAUTH_TOKEN` set by `cloud_oauth_token`; `run_leaf.launch_spec` builds on it, `preflight` gives it the baseline's tiers and `permission_probe` hands it to its probe.

## leaf_timeout
- `settled(root, issue)`: the run's pinned hard timeout (`<root>/.tdd/issue-<issue>-timeout`) as the digits written, `None` when unpinned; raises `Malformed` (`path`, `text`, `not_a_number`) for a pin that is not a whole number of seconds >= 1.

## leaf_model
- `resolve(name)`: the model for a leaf, `None` when the name is invalid or the model has whitespace (message on stderr).
- `leaf_model(name)`: the same as a string; `""` where `resolve` gives `None`.
- `env_value(key)`: the tunable's value, `""` when unset or only whitespace.

## leaf_role
- `leaf_role(name)`: dict of `VERI_ACTOR`, `VERI_PHASE`, `VERI_ATTEMPT`; `None` after a stderr message for a bad name.
- `is_revise(name)`: True for `revise-*` and `develop-exhausted`.

## process_tree
- The leaf's process tree. `kill_tree(leaf, kill_poll)` and `end_seen(seen, kill_poll)` end it, `descendant_starts(pid)` and `tree_cpu_seconds(pid)` read it.
- `captured(*args)`: the CompletedProcess of one command, stdout captured and stderr dropped; `answered(*args)`: its stdout without trailing newlines, `None` when it fails.

## leaf_watch
- `watch_leaf(holder, launch, clocks, alive_every)`: watches the leaf until it ends or is killed, `(status, reason, rc)`.
- `Watch`: a launch's kill settings. `Clocks(log, waitfile, watch, start)`: one attempt's kill windows, `start` a `Start(wall, awake)`.
- `now()`: the wall clock an attempt's start is read from.
- `log_in_flight_tool(log)`: the tool call in flight at the end of a leaf's stream log, which a retry's prompt names.

## leaf_signs
- `TYPE_KEY`: the key that names a stream-log record's or content block's type.
- `Reading(at, cpu)`: one turn's reading, the awake second and the CPU seconds.
- `poll_interval()`: `VERI_POLL`, else `1`.
- `open_tool_call(text, head_of)`: the last `tool_use` in a stream log with no `tool_result` after it, as `<name>: <head_of(command)> (<secs>s)`, else `None`.
- `lock_waited(marker)`: whether the lock-wait marker says a pytest leg is waiting for the full-run lock.
- `tool_idleness(seen, reading, lines, window)`: the next `seen`, and why the leaf's tool is idle or `""`.
- `leaf_end(leaf, rcfile)`: `(status, reason, rc)` of a leaf that has ended, else `None`.

## leaf_alive
- `live_leaf(ownerfile, root="")`: `(pid, name)`, both text, of the leaf `ownerfile` (`.tdd/leaf.owner`) names while it is alive, from its line 1: the pid as written, leading zeros kept, and the name the rest of the line, outer spaces stripped. It is the rule by which `supervise.sh` tells a live owner: it refuses a launch under another name at once, and one under the owner's own name only when the pid outlives the `ends_in_time` wait. `None` when `ownerfile` cannot be opened, once `<root>/.tdd/<name>.exit` exists, when the pid is not a positive decimal number or answers no `kill 0`, or when its start time differs from line 2. `fused.launch` refuses on it and `run_step` waits on it (#5044).
- `ends_in_time(alive)`: whether `alive()` turns false within `OWNER_EXIT_WAIT` seconds, asked at once and then every 0.1 s; the one wait a same-name launch makes for its owner's process to end, in `launch_plan` and in `fused.await_finished_owner`. In `launch_plan` a launch under the live owner's own name goes on once the pid ends within the bound, and is refused with no `.exit` only when the pid outlives it; a launch under another name is refused at once, with no wait.

# Prompts and leaf reports

What a leaf is told (the prompt builders) and what it answers (the `KEY: value` report and the readers of each leaf's report), and the test cases a diff step deleted or a run pinned. Builds on Ledger and plan, Run state and journal, Leaf launch and supervision, Target suites and tiers (the run lines a prompt gives, `run_line`), Frozen tests and case history (the refused test edit an adjudicator's prompt shows, `diff`, and which commits are a step's own) and Foundations.

- `build-adjudicate-prompt.sh`: render the adjudicator leaf's prompt.
- `build-develop-prompt.sh`: render a developer leaf's prompt (red, green, refactor, revise); a ⟦retire-pins⟧ step's `diff` and `revise diff` prompts alone carry `_develop-diff-retire-pins.md` (delete every pin, since a pin is a test written after its code; a use nobody notices is run once more against the test files naming the caller not run yet, and each one still unnoticed is built again by two added steps), an `⟦early-code⟧` step's alone `_develop-diff-early-code.md` (delete the code of the named behaviour that no existing test needs, adding no test), and an extra-code step's alone `_develop-diff-extra-code.md` (a `NEEDED:` or `NOT_NEEDED:` line per named behaviour, plus a `NEEDED:` line for a behaviour of the branch base the step does not name where a named one could not go without added code), followed by the behaviours the run has already removed, without their reasons, when there are any.
- `develop_arguments`: `build-develop-prompt.sh`'s argument checks.
- `build-verify-prompt.sh`: render the blind verifier's prompt; a ⟦retire-pins⟧ step's `diff` prompt is a plain ⟦diff-checked⟧ step's and lists no pin, since every pin is deleted (a pin is a test written after its code; a break nobody notices is run once more and then built again by two added steps, `caller_breaks`); an `⟦early-code⟧` step's alone carries `_verify-diff-early-code.md`; an extra-code step's alone carries `_verify-diff-extra-code.md` (which judges the `NEEDED:` line for a behaviour the step does not name too), followed by the behaviours the run has already removed, without their reasons, when there are any; a `⟦lint-repair⟧` step's names the lint command, taken from `[commands]` of `veri.toml`, then the `CLAUDE.md` `veri: lint:` line, nothing inferred, both files read at the run's recorded branch base, handed in as `--branch-base`.
- `case_deletions`: the diff step's search for test cases it deleted, or renamed and changed, and for the pins the Surround steps added, which verify.sh lets a ⟦retire-pins⟧ step delete and `retire_pins` holds it to deleting.
- `cover-outcome.sh`: read a cover leaf's report on stdin.
- `legacy-functions.sh`: record the functions of the `develop-legacy` leaf's report whose breaks all stay green.
- `near-duplicates.sh`: list the blocks a commit added that repeat code in the files it touched.
- `pin-target.sh`: read a pin leaf's target from its report.
- `quality_findings`: test-quality.sh: list the test files a run's range touched, and check and record the develop-test-quality leaf's `FINDING:` lines.
- `red-divergence.sh`: read a red leaf's report on stdin.
- `red-setup.sh`: record a verified Red's `SETUP:` count.
- `refactor-owed.sh`: append, render and list refactor-owed items.
- `rejection_reason`: what a revise or exhausted prompt makes of the rejection reason.
- `refactor-triage.sh`: read a refactor leaf's candidates.
- `seam-outcome.sh`: read a develop-seam leaf's report on stdin.
- `report_formats`: the terminal report formats a develop prompt declares, parsed from its text.
- `structural-predicate.sh`: read a predicate leaf's report on stdin.
- `suite-reported.sh`: read a suite's reported result.
- `tidy-first.sh`: read a green leaf's `TIDY_FIRST:` answer into the step it asks for.
- `verify_flags`: the flags run-verdict.sh, verify.sh and build-verify-prompt.sh share that take a value.
- `verify_prompt_frozen_changes`: build-verify-prompt.sh: the section carrying the diff of each earlier frozen case the step changed, and the `.tdd/verify-<phase>-frozen-shown` record of the cases shown.
- `verify_prompt_pins`: build-verify-prompt.sh and verify.sh: the commit-name pattern and the `pin` phase's test ids, split off the arguments and checked.
- `verify_prompt_slots`: build-verify-prompt.sh: the values its template's slots take from the request, the step, the spec and the ledger.
- `verify_prompt_touching`: build-verify-prompt.sh: the `plan` phase's section naming the test cases touching the files the plan names.

## candidates
- `KEY`: the `CANDIDATES:` marker. `line(text)`: what follows it and any ASCII whitespace on one line (str or bytes), found through `report`; `None` for another line.
- `CLASSES`: the four classes a candidate may name (`structural`, `cosmetic`, `test-only`, `out-of-scope`).
- `candidate(text, cls)`: the text after the bar of a `CANDIDATES: <cls> | <text>` line, whitespace allowed around class and bar; `None` otherwise.

## prompt_template
- `read(path)`: the file's bytes without trailing newlines; raises OSError. `spec_text_of(path)`: the same, `b""` when unreadable.
- `has_heading`: `markdown_sections.has_heading`, handed on to the prompt builders.
- `break_timeout(spec)`: the BREAK_TIMEOUT value, bytes: VERI_MUTATION_PROBE_TIMEOUT when set, else from the `-preflight` record beside `spec`.
- `expand_includes(text, prompts, chain=())`: `text` with every `{{INCLUDE:x}}` partial inlined; raises `IncludeRefused` for a missing or self-including partial.
- `fill(text, pairs)`: `text` with each `{{NAME}}` replaced in order from `(name, value)` pairs; a callable value runs only while its placeholder is still in the text.

## tidy_first
The one reader of SMELLS.md's smell table.
- `catalogue(path=None)`: `[(smell, [refactoring, ...])]` in table order.
- `catalogue_names(path=None)`: the develop-green prompt's list of the smells and their refactorings.

## verify_flags
- `VALUE_FLAGS`: the flags that take a value (`--step`, `--fast-cmd`, `--supersede-base`, `--branch-base`, `--step-green`, `--frozen-edit`).
- `takes_a_value(word)`: whether `word` is one of `VALUE_FLAGS`.
- `usage(script, flags)`: `script`'s usage text, its one-test form taking `flags` before the phase, then its `pin` and `branch` forms.

## verify_prompt_pins
- `HEX_SHA`: the compiled pattern of a commit name, 7-40 lowercase hex characters (use `fullmatch`).
- `TEST_CHANGE`: the name of the `test-change` phase.
- `pin_ids(words)`: `(positionals, test ids)`: for `pin`, the first four words and every word after the spec file; any other phase, `words` and `()`.
- `pin_ids_refusal(test_ids)`: why the `pin` phase's test ids cannot be judged, or `""` when they can.

## refactor_owed
- `NOT_DONE_MARK`: what a `not-done` row of the owed file starts with.
- `owed_lines(file)`: the owed file's lines, none when `file` is a directory.
- `applied_records(lines)`: a dict of each `applied` row's candidate to its sha and subject, in file order.
- `not_done_records(lines)`: a `(reason, separator, candidate)` triple per `not-done` row, in file order.
- `repeats(candidate, earlier, cwd=None)`: whether `candidate` is the same idea as one of the `earlier` candidates, the tracked files read in `cwd`.

## case_deletions

- `diff_gate(words, options, usage)`: the diff phase's exit code: 1 when the step deleted, or renamed and changed, a case an earlier step added (a `⟦retire-pins⟧` step may delete only the cases the Surround steps after the last ticked `⟦retire-pins⟧` step added, each earlier region's pins being deleted by its own step), 2 when the test files of a commit cannot be read (each with its line written), else `None`.
- `surround_added()`: the `(path, case)` pairs the own commits of the Surround steps after the last ticked `⟦retire-pins⟧` step added.
- `surround_added_test_files()`: the test files the own commits of those same Surround steps added that are still at `HEAD`.
- `cases_at_commit(sha)`: the set of `(path, case)` pairs at a commit, `None` when it cannot be read.
- `CASE_ID`: the `path::case` format a `(path, case)` pair is printed in; `retire_pins`'s.
- `same_body_renames(cases, new_paths, before, step_base)`: the `(path, new name)` pairs of `cases` that a file of `new_paths` holds at `HEAD` under a name that file did not have in `before`, the `(path, case)` pairs at `step_base`, body unchanged.
- `not_moved(cases, arrivals, step_base)`: the sorted `(path, case)` pairs of `cases` left without one of `arrivals` of their own, of the same name and text at `HEAD` as theirs at `step_base`.

`deleted_cases(branch_base, step_base, tip="HEAD")` gives the sorted `(path, case)` pairs added between the two bases whose case is gone at `tip`, a pure rename left out; `None` when a commit or a blob cannot be read. `texts_across(path, search)` gives the path's texts at `search.step_base` and `search.tip`. `changed_rename(case, search)` gives the name a deleted case was renamed and changed to, else `None`; `search` is a `RenameSearch` holding `step_base`, `taken` and `tip` for it. `listed_test_files(sha)` gives `{path: blob id}` of its test files from one `git ls-tree`, `None` when it cannot be listed. `read_blobs(ids)` gives `{blob id: text}` from one `git cat-file --batch`, `None` when one cannot be read. `cases_in(blobs, texts)` gives the `(path, case)` pairs those two hold. `case_pattern(name)` gives the regex source matching a case's head line in a test file of that name, `None` when it is not a test file.

# Verdicts and verification

The verifier and adjudicator legs: run the blind verifier, parse its verdict, compare rejects, adjudicate an exit 2. Builds on Prompts and leaf reports, Leaf launch and supervision, Ledger and plan, Run state and journal, Target suites and tiers (whether the tree is veri's own, `run_line`), Frozen tests and case history (which commits are a step's own) and Foundations.

- `replacement-proof.sh`: prove that a replacement group's own cases notice its breaks.
- `adjudicate.sh`: budget and record commands of the exit-2 adjudication.
- `exhausted-outcome.sh`: transform a develop-exhausted leaf's outcome.
- `parse-adjudication.sh`: read the adjudicator's answer.
- `parse-verdict.sh`: read the verifier's `VERDICT:` line; in the `branch` phase, its `MOVED_GAP:`, `UNCHECKED:` and `UNPINNED:` lines too.
- `run-verdict.sh`: run a verifier and print its verdict.
- `same-reject.sh`: compare two rejects.
- `verify.sh`: run a verify leg and decide its verdict; a `branch` PASS with an `UNPINNED:` line, or REJECT with only `MOVED_GAP:` and `UNCHECKED:` lines, is no verdict, relaunched under `VERI_NO_VERDICT_RETRIES`.
- `verify_gates`: the rebase and red phases' gates, which `verify.sh` asks before the verifier runs.
- `verifier_write_ban`: the PreToolUse hook command a verifier leaf's settings carry; blocks a `Write`, `Edit`, `MultiEdit` or `NotebookEdit` call (exit 2), lets any other through.
- `leaf_search_ban`: the PreToolUse hook command that refuses a Bash `find` or `fd` from a filesystem-wide root, or `locate` or `mdfind` (exit 2, one line telling the leaf to bail), or a `grep` or `egrep` whose pattern has a repeat count over 100 unless it runs with `-P` or `-F` (exit 2, one line telling the leaf to use `-P` or a repeat count of 100 or less, not to bail), lets any other call through.
- `shell_line`: `commands` returns the commands of a shell line as word lists.
- `command_prefix`: `without` returns the words of a command from the name of the command it runs, past any leading run of prefixes such as `sudo` or `env`.
- `discarded-exit.sh`: name each added `.py` line of `git diff HEAD` that discards an exit code; verify-green's omission check.

## parse_verdict
parse-verdict.sh's transform, run in-process.
- `BRANCH_RES`: the compiled, lenient patterns of a `MOVED_GAP:` or `UNCHECKED:` line and of an `UNPINNED:` line, in that order.
- `only_non_findings(reason)`: true when `reason` has a non-blank line and every one is a `MOVED_GAP:` or `UNCHECKED:` line.
- `verdict(text)`: `(code, reason, err)` of a verifier's output: 0 PASS, 1 REJECT, 2 no answer.
- `branch_verdict(text)`: `verdict` for the `branch` phase, keeping its `MOVED_GAP:`, `UNCHECKED:` and `UNPINNED:` lines in the reason.

## replacement_proof
- `CHECKOUT`: `"."`, the checkout a script works in when it is given none; `replaced_code`'s too.
- `ready_group(n, wt)`: `(migrate step, replacement step texts, surround step texts)` of the group at its migrate phase in the checkout `wt`, else `(None, [], [])`.
- `cases_added(group, n, at="HEAD")`: the sorted `<file>::<case>` ids (a whole file for a non-pytest one) of the test cases the own commits of the steps `group` added that are still at the commit `at`.
- `files_added(group, n)`: the sorted non-test files the own commits of the steps `group` added that are still at `HEAD`.

# Budgets and cost

The budgets (steps, time, refactor, context, affordability) and what leaves cost. Builds on Run state and journal and Foundations only.

- `context_budget`: the conductor context-budget rule parallel-conductors.sh stops a conductor by.
- `over-budget.sh`: whether a time budget is exceeded.
- `prices`: the price table and the helpers that read it.
- `refactor-budget.sh`: compare transforms applied with `VERI_REFACTOR_BUDGET`.
- `run-affordable.sh`: project whether the run's remaining steps are affordable.
- `step-budget.sh`: the step budgets.
- `step-cost.sh`: what a step spent on leaves, from `usage` events.
- `time-budget.sh`: the time budgets.

## prices
- `PRICES`: dollars per million tokens, by model family and rate (`input`, `cache_read`, `cache_write_5m`, `cache_write_1h`, `output`).
- `family(model)`: the `PRICES` key a model name falls under, `None` when none. `cache_write_tokens(usage)`: a usage's cache-write tokens by rate.

## growth
- `growth(records, baseline=None)`: tokens of context a session grew since its first usage record (or `baseline`), `None` when it has none.

# Veri's own test runner

How veri's own suite runs (`make test`, `make unit`, `make profile`): what the pytest leg shares with the launches, the bytecode cache, the one-full-run lock, the fast-tier admission guard and the per-case profiler. The leg's launcher and its plugins live in `skills/tdd/scripts/tests/leg/`. Builds on Foundations and Run state and journal only.

- `content_mtimes`: run by CI before `make test`: sets each tracked file's mtime from its blob id, so a restored `.pyc` of unchanged content stays valid.
- `failed_cases`: the pytest leg's record plugin: keeps, in this process, the cases each session collected and how each one reported.
- `full_run_lock`: the one-full-run lock: at most one full `make test` runs per machine, and a waiter names the holder.
- `leg_tmpdir`: `PINNED_TMPDIR`, the TMPDIR the pytest leg pins before it starts; run-conductor's free-space check reads it too, so a run never imports the leg.
- `ceiling`: test-ceiling.sh's ramp: the highest test-worker count `make test` runs at with no case timeout, recorded in `~/.veri-test-ceiling`; `record_path()` names that file, and the pytest leg reads its line 1 as T, its worker budget. `cap_path()` names `~/.veri-test-cap` (`VERI_TEST_CAP_FILE`) and `read_cap()` returns its line 1 as `(cap, complaint)`: the cap the human set, which lowers T and the ramp's top, or no cap and a one-line complaint for a file it cannot use (PRD 036.11).
- `profile.sh`: per-case timing of suites.
- `pycache_prefix`: sets where this run reads and writes bytecode; a veri module's first line runs it before any veri import.
- `budget_entries`: the lane budget's entries under `~/.veri-test-budget` (PRD 036.5), each lane's need and expiry, which every leg reads to narrow T.
- `leg_registry`: the legs registry, one entry per live pytest leg named by its pid, holding its worker count, start time and, for a leaf's leg, line 3 `leaf`; the leg, test-ceiling.sh's ramp and dispatch read and write it here, so none imports the leg.
- `leg_budget`: T, the pytest leg's worker budget, out of C0, the cap, the load file and the lane entries; the leg, dispatch and role_state_cli read it here, so none imports the leg.

## full_run_lock
- `acquire()`: take the lock (waiting for a holder, saying who holds it and marking the wait at `PYTEST_LEG_LOCK_WAIT_MARKER` with a file naming the waiter, its pid and start time in `pid_file.record`'s form; a supervisor ignores a marker whose waiter is no longer alive under that start time, while an empty one, an older leg's, still freezes its timers), record this pid and tree in the lock file and mark this process the holder in `PYTEST_LEG_FULL_LOCK_HOLDER`; returns a `Lock` whose `release()` empties the file and restores the variable.
- `held_by_ancestor()`: True when `PYTEST_LEG_FULL_LOCK_HOLDER` names the live pid the lock file records, so a nested run skips the lock. `enabled()`: False when `VERI_TEST_LOCK` is 0.
- `wait_marker(key)`: the path a waiting run marks its wait at. `legs_dir()`: the registry directory the lock file sits beside. `waiters_dir()`: where a leg waiting for T registers its wait.

## leg_tmpdir
- `PINNED_TMPDIR`: the TMPDIR the pytest leg pins before it starts, and a directory run-conductor's free-space check reads.

## ceiling
- `load_timeouts_module()`: the leg's `load_timeouts` module, `tests/leg/` (the pytest leg's directory) put on sys.path first.
- `record_path()`: the ceiling record, `~/.veri-test-ceiling` (`VERI_TEST_CEILING_FILE`); the pytest leg reads its line 1 as T.
- `cap_path()`: the cap file, `~/.veri-test-cap` (`VERI_TEST_CAP_FILE`). `read_cap()`: `(cap, complaint)`, the cap the human set on its line 1, or no cap and a one-line complaint for a file it cannot use; the pytest leg lowers T to it.
- `read_idle(tier)`: the seconds of the record's `idle <tier> <seconds>` line, the tier's idle duration, or None when there is no such line or the record cannot be read; `timed-test-run.sh` journals a `test-stretch` event past twice it (PRD 036.10).

## budget_entries
- `write(main_tree, lane, need)`: replaces the lane's entry for that main working tree whole (a temporary file renamed into place): `need` on line 1, now plus `VERI_TEST_BUDGET_TTL` seconds on line 2. `entry_name(main_tree, lane)`: `<lane>@<16 hex of the sha256 of the tree's real path>`.
- `unexpired_entries()`: `[(entry name, need)]` of the entries whose expiry is ahead; an unreadable or malformed one adds nothing, an expired one is removed. `unexpired()`: the same as `[(lane, need)]`, which the pytest leg sums into T.

## leg_registry
- `registered_legs(legs)`: the `(pid, workers)` of each registered leg in the directory `legs` proven alive under the start time its entry records; a leg proven gone or reused is removed, one that cannot be shown either way stays. `registered_workers(legs)`: their summed workers. `other_workers(legs)`: W_other (PRD 036.6), the summed workers of those whose entry lacks line 3 `leaf`, a 2-line entry included.
- `registration(count)`: a registry entry's text: `count` on line 1 and this process's start time on line 2, plus line 3 `leaf` when `PYTEST_LEG_LOCK_WAIT_MARKER` is set and non-empty, or the count alone when ps cannot read it. `unregister(entry)`: removes an entry, a missing one ignored.

## leg_budget
- `budget(say=True)`: `(T, its source)`: `capacity` narrowed to the unexpired lane entries' summed needs, never below 2. `capacity(say=True)`: `(C, its source)`: C0 lowered to the cap file's line 1 and the load file's T, where C0 is the ceiling record's line 1, else the physical cores on macOS and the affinity count elsewhere, never below 2.

# Target suites and tiers

Choosing and running the suites of the project veri works on: finding its test commands, the suites a change affects, timed, baseline, branch and rebased-tip runs, flakes, reruns and mutation probes. Builds on Run state and journal and Foundations, and on Veri's own test runner for `ceiling`'s idle durations, which a timed run compares itself against (PRD 036.10).

- `affected-suites.sh`: the test suites a change touches.
- `baseline-full-tier.sh`: run and record the baseline full tier, and record or answer a green baseline preflight may skip.
- `branch-suite.sh`: print `ci` or `local`: where the branch's full suite runs.
- `detect-test-command.sh`: find the project's test commands.
- `foreign_suites`: the suites `affected-suites.sh` selects outside veri's own tree, by file names and imports.
- `full-tier-time.sh`: how long the full tier takes, from recorded runs.
- `green_record`: `timed-test-run.sh`'s record of green runs, one JSON file per worktree under the main working tree's `.tdd/test-records/`, keyed on the worktree's tree, the tier, the command and the venv lock's hash (#4860).
- `break-check.sh`: answer each row of a file of breaks (`name`, `file`, `old`, `new`, optional `case`) as `caught`, `unpinned`, `no-answer` or `unchecked`, one line per row and nothing else on stdout, each printed as soon as its answer is known, so not in the order of the rows. A `case` runs alone through the `quiet test files` command, else the `one test file` command, and is `caught` when red with the break and green without it; it runs with no break at most once a call. The rows still unanswered are put into groups in which no two rows change the same text, and `<command…>` runs once for each: green, all `unpinned`; a single red row, `caught`. The rows of the groups not green are tried against the test files other rows' `case` values name, then those given before `--` (green with no break, quickest first), in such groups too: a group together, then, only when it is not green there, one row at a time, a row red alone being `caught`. The pass is skipped when there is no such file or no command to run one; a file red or over the bound with no break is not tried. What is left of each group is halved under `<command…>` down to single rows, a set known red not run whole again, and a second half not run whole when the first half is all `unpinned`. `no-answer`: `old` not exactly once in `file`, `old` equal to `new`, no such file, a `case` run (with the break or without) that outlives the time bound, a `case` red with the break and green without it whose tests did not load, or a row's own run under `<command…>` that outlives the bound or whose tests do not load. The bound is `mutation-probe.sh`'s; each run after the first has its own bytecode cache; files are restored. A budget of whole seconds bounds one call. `supervise.sh` gives each leaf `VERI_LEAF_DEADLINE`, the second on its awake clock at which the attempt's hard timeout ends it. With it a whole number, the derived budget is half the seconds left until it, rounded down, at least 1 and never above 1800. With it unset or not a whole number, the budget is derived from the whole limit: a usable limit is the time limit of the leaf the script runs in (`VERI_TIMEOUT`, else the pin of the run `VERI_ISSUE` names) when it is a whole number of at least 1, and the derived budget is half of it, rounded down, at least 1 and never above 1800. A derived budget is the budget when `VERI_BREAK_CHECK_BUDGET` is unset; a set value at or below it is used as it is; a set value higher than it is replaced by the derived one, and one stderr line names both numbers. With neither such a time nor a usable limit a set `VERI_BREAK_CHECK_BUDGET` is used whatever its size, else the budget is 1800. Once spent, the run under way is stopped, no other starts, and every row with no answer is `unchecked`. Exit 0 all `caught`; 1 an `unpinned` row and no `no-answer` or `unchecked`; 2 a `no-answer` or `unchecked` row, bad arguments or breaks file, a bad bound, a budget that is not a whole number of at least 1 (before any run), or `<command…>` red or over the bound with no break.
- `mutation-parity.sh`: check the pairs of recorded mutations.
- `mutation-probe.sh`: apply a mutation, run a command, restore.
- `rebased-tip-suite.sh`: print `ci` or `local`: where the rebased tip's suite runs.
- `rerun-alone.sh`: rerun each target of a red run alone.
- `stem_walk`: the whole-word stem walk outside veri's own tree: the files git does not ignore, and which of them name a path's stem.
- `ts_imports`: TypeScript import resolution: the paths an import specifier can name, a `tsconfig.json` `paths` alias included.
- `suite-flakes.sh`: flaky targets across runs.
- `surround-mutants.sh`: run a legacy step's mutant table through `mutation-probe.sh`.
- `timed-test-run.sh`: run a test command, a `changed` one only when its suites name every path `affected-suites.sh` lists against `HEAD`, save its whole output under `.tdd/test-runs/`, print in its place a declared quiet command's own output (its exit 2 named a broken run), a foreign tree's `changed` run's exit code and last 20 lines, or else a bounded report, and journal one `test-run` event.

## foreign_suites
- `foreign(files)`: prints the test files covering `files` in a tree outside veri's own, one per line: 0, or 3 when none does.
- `is_test_file(path)`: whether the file is itself a Python, Go or JavaScript test file by its name; `caller_breaks` picks with it the files that may name a caller.

## affected_suites
- `listing(revisions)`: the suites `affected-suites.sh` prints for `revisions`, as `(exit code, paths)`.
- `TREE_AUDITS`: the tree-wide audit files `affected-suites.sh` adds because a `.py` changed; `mutation-probe.sh` drops them from its control and mutated runs' `TESTS=`.
- `unquoted(path)`: a path git printed quoted, with C escapes, as the name itself; any other path unchanged.

## module_tests
- `pytest_files_of(name)`: the test files of module `name`, which `affected-suites.sh` selects when it changes.
- `suites(pattern)`, `existing(path)`, `basename(path, suffix="")`: the sorted glob matches; `[path]` when it is a file, else `[]`; the file name, less `suffix`.
- `SCRIPTS`, `VERI_MODULES`, `PYTEST_DIRS`: veri's scripts directory, the pattern of its modules and its two pytest directories.
- `TREES`: the per-directory index of names and imports, which `affected_suites.main` clears on each run.

## ci_on_pr
- `runs_on_pull_requests()`: True when `declared` gives `"1"` or, `""`, a workflow of the current directory triggers on `pull_request` or was not read (`pull_request_trigger` gives None); ValueError carrying the refusal on a bad value.
- `declared(root=".")`: `VERI_CI_ON_PR` as `"0"` or `"1"`; when it is unset or empty, the `veri: ci on pr:` line of `root`'s `CLAUDE.md` as `"0"` or `"1"`, else `""`; ValueError naming the variable or the line on any other value. `queued_merge` passes its worktree; the other callers read the directory they run in.
- `trigger_lines(text)`: generator of the lines of a workflow's `on:` block (an `on:`, `"on":` or `'on':` key), blank lines and full-line `#` comments skipped, so neither ends the block; every yielded line, the `on:` line included, is cut at its first `#`.
- `pull_request_trigger(text)`: True when a workflow's text holds a `pull_request` trigger, False when it was read in full and holds none (a JSON mapping, or a block YAML whose `on:` block was found), None when it was not read (no `on` key found: a flow-mapping root, empty contents); `wait_ci` and `runs_on_pull_requests` fail closed on None.
- `triggers_on_pull_request()`: True when a workflow under the current directory's `.github/workflows` has a `pull_request` trigger or was not read; False when none does or the directory is absent; `ci_wait_bound.ci_bound` reads it.
- `workflow_files(root)`: the `.yml`/`.yaml` files of `root`'s `.github/workflows`, `[]` when absent; `ci_wait_bound.pull_request_workflow_name` and `preflight_baseline.push_workflow_name` list them.
- `workflow_reference(text, file)`: what `gh run list --workflow` is given for a workflow: its `name:` without surrounding quotes, else `file`, which is how GitHub names a nameless workflow.
- `WORKFLOWS`: the directory (`.github/workflows`) the local reader lists; `ci_wait_bound.ci_bound` reads it for the name of the `pull_request` workflow.
- `WORKFLOW_SUFFIXES`: the file-name endings (`.yml`, `.yaml`) of the entries of `.github/workflows/` GitHub reads as workflows; the local and the remote readers skip other names.
- `WORKFLOW_LOOKUP_REFUSAL`: the text (`cannot find the pull_request workflow`) `ci_wait_bound` opens its workflow-lookup refusal with; `queued_merge` keeps the merge lock on a `wait-ci.sh` exit 2 whose stderr holds it.

## detect_test_command
A tier's command is taken from `[commands]` of `veri.toml`, then the `CLAUDE.md` line, then inference where there is one; a run reads both files at its recorded branch base.

- `resolved(tier, issue, root)`: the test command for a tier, `None` when none is found; `root` is a path or a `Project`, whose `claude_md`, when given, is the CLAUDE.md text read instead of the one `claude_md_of` gives, and only a line it declares, or `veri.toml` gives, answers (no tier is inferred from `root`'s other files); its `veri_toml`, when given, is the veri.toml text read instead of the one `toml_command` reads.
- `declared_command(tier, root)`: the command `veri.toml` gives a tier, else the one its CLAUDE.md line declares, `None` when neither does (never inferred); `root` is a path or a `Project`, whose `claude_md` and `veri_toml`, when given, are the bytes read instead of the root's (at a run's recorded branch base, else its working tree's). `run_line.run_lines` reads the one-test-file command through it.
- `Project(root, claude_md=None, veri_toml=None)`, `project_of(root)`: a root and the bytes of its two files handed in as one value, which `run_line` builds from a branch base, and the `Project` a path or a `Project` stands for.
- `issue_line(root)`: an issue body's `Test command:` line, with its blank line before it, for `root`'s all-tests command; empty when none is found.
- `Answer(command)`: the exception that carries a found command out of the search; `answer_from_file(path, marker)` raises it from a file's lines.
- `declared_in(path, marker)`: the command the first line of `path` declares after `marker`, `None` when none does.
- `declares(path, pattern)`: True when `path` is a file with a line matching `pattern` (bytes, multiline), False when it is not; `file_length` reads it to refuse a `veri: file length:` line with no value.
- `unwrapped(text)`, `SPACE`: the command a marker's rest names (a leading backtick span unwrapped), and the whitespace stripped before it; `answer_from(line, marker)`: raises `Answer` with the command one line declares after `marker`. `record_test_commands` reads a CLAUDE.md line as the detector does.
- `CLAUDE_MD`: the name of the file a repository declares its `veri:` lines in.
- `toml_command(root, key, text=None)`: the command `veri.toml` gives `key` under `[commands]`, read at the recorded branch base in a run's worktree, or from `text` when given; `declared_in_text(text, marker)`: `declared_in` over bytes already read. `worktree_setup` reads the setup command through `toml_command` and `declared_in_text`.
- `claude_md_of(root, path=None)`: the CLAUDE.md bytes `root`'s lines are read from (`setting.held_at_base`'s, else the working tree's, opened as `path` when given), `None` when there are none; `run_line.quiet_prefix` reads the quiet line through it, and `worktree_setup` the setup line.
- `ALL_TIER`: the name of the all-tests tier; `run_line.full_line` and `run_line.run_lines` pass it to `resolved`.
- `QUIET_TIER`: the name of the quiet test files tier; `run_line.quiet_prefix` passes it to `declared_command`.
- `ONE_FILE_TIER`: the name of the one test file tier; `run_line.run_lines` passes it to `declared_command`.

## green_record
- `lock(top)`: the sha256 of the main checkout's `requirements-dev.txt`, `None` when it has none.
- `tree(top)`: the worktree's tree, uncommitted and untracked, not-ignored files included, through a temporary copy of its index (its own left unchanged); `None` when any git call fails.
- `RunKey(tier, command, digest)`: a run's key, the tier, the command and the venv lock's hash, passed to `find` and `write`.
- `find(top, key, sha)`: the text recorded green for that key's tier, command and lock hash on tree `sha`, or `None`.
- `held_green(top, command, digest)`: whether some tier's record holds `command` green on the worktree's current tree and that lock hash, `False` on any doubt; where `mutation-probe.sh` decides to skip its control run (#5039).
- `only_adds(top, before, after)`: whether the tree `after` differs from `before`, and only by files added.
- `write(top, key, sha, text, before=None)`: records a green run begun on the tree `before` and ended on `sha`, keeping both trees' records and dropping every other tree's. In a cloud-root run it gives the records folder and file to uid 1000 and gid 1000. A record that cannot be written raises `OSError`, which `timed_test_run` turns into one stderr line, never a changed exit status.
- `drop(top)`: deletes the worktree's record file, `<main>/.tdd/test-records/<worktree directory name>.json`; its path when one existed, else `None`. `supervise` calls it when a leaf not named `verify-*` exits.

## mutation_probe
- `time_bound()`: the seconds one run of a probe may take.
- `latest_green_seconds(tier)`: the seconds of the journal's latest green, unreused `test-run` event of that tier, 0 when there is none.
- `run_with(contents, command, **kwargs)`: the completed run of `command` with `contents` (paths to bytes) written, the files restored after.
- `load_failure(ran)`: why a red run is no answer because its tests never loaded, `None` otherwise.

## run_line
Each command is taken from `[commands]` of `veri.toml`, then the `CLAUDE.md` line, then inference where there is one; a run reads both files at its recorded branch base, `branch_base` when handed in.

- `OWN`: the `(changed, one)` lines `run_lines` gives in veri's own tree; `UNDECLARED`: the line it gives when the repo declares no test command. `green_half` reads both to build verify-green's `changed` pre-run.
- `NO_RUNNER`: the words that open the line `no runner owns <path>`, which `rerun_alone` looks for in a red target's output.
- `NO_RESULT`: the line a `changed` run over several paths prints when no path had a runner.
- `own_tree(root=".")`: whether `root` is veri's own tree (`skills/tdd/scripts/tests/py` is a directory there).
- `own_tree_at(commit, root=".")`: whether `commit` is veri's own tree (it holds `skills/tdd/scripts/tests/py` as a directory); what `affected-suites.sh` decides by, at its range's base, and `run_lines` at its `branch_base` (#4263).
- `lint_command(root=".", branch_base="")`: the lint command as bytes, `None` when none is declared: at `branch_base`, the `lint` command of that commit's `veri.toml`, else its `veri: lint:` line, and with no `branch_base` as `detect-test-command.sh` resolves it; what `build-verify-prompt.sh` gives a lint-repair step (#4263).
- `full_line(root=".", branch_base="")`: the full test command a verifier is given (`{{FULL_CMD}}`): the repo's all-tier command, read as `run_lines` reads its lines, or `the test command` when it declares none (#4263); in veri's own tree with no `branch_base`, `make test`, no file read.
- `run_lines(root=".", branch_base="")`: `(changed, one)` as bytes, the commands a leaf prompt gives for the test files `affected-suites.sh` printed and for a single test file: today's `make test TESTS="…"` text in veri's own tree, elsewhere the repo's one-test-file command (`one_file`, else the `veri: one test file:` line) once per path through `sh -c`, or its fast command when it declares none, its all-tier command only when it declares neither; a declared quiet command (`quiet`, else the `veri: quiet test files:` line) replaces the changed one, run over all paths at once. Either declared command says no runner owns a path by exiting 2 and printing the line `no runner owns <path>`; the `changed` run then reports the path as skipped and takes its exit code from the files that ran, exiting 2 when none had a runner, any other refusal still red, and a quiet run is run again over the paths not refused. With `branch_base` (a hex commit name) and a `.git` in `root`, the CLAUDE.md lines, the quiet one included, are read as that commit holds them, never from the working tree, and only declared commands count, the one-test-file, fast, all and quiet commands of the `veri.toml` that commit holds coming ahead of their lines, and whether `root` is veri's own tree is decided at that commit too (#4263); `BaseUnresolved` when git resolves no such commit.
- `wrap_fast(command)`: the fast command as a prompt gives it: `sh -c '<command>'` (shlex-quoted) when it contains `&&`, `;`, `|` or a newline, so `timed-test-run.sh` records every part; any other command unchanged.
- `quiet_prefix(root=".")`: the argv prefix `["sh", "-c", <script>, "sh"]` running the command the tree's `veri.toml` gives as `quiet`, else its `CLAUDE.md` declares as `veri: quiet test files: <quiet>`, over the paths appended to it (the command says no runner owns a path by exiting 2 and printing the line `no runner owns <path>`; a run exiting 2 is repeated over the paths not refused so, until none is newly refused; the last run gives the exit code, so any other refusal is still red, and the last line names those skipped; when every path is skipped so, it exits 2 and the last line says there is no result); `None` when it declares none (never the inferred default) or in veri's own tree. Given a `Project` as `root` with `claude_md` (a branch base's `CLAUDE.md` bytes, as `run_lines` reads it at `branch_base`), that text is read in place of the file (#4263), and with `veri_toml` (the same commit's `veri.toml` bytes), that one in place of the file's.
- `argv(line)`: the argv running the command line `line` (a str): `["sh", "-c", line]` when its split words hold a bare shell control operator such as `&&`, else `shlex.split(line)`. `green_half.run_ahead` hands verify-green's fast pre-run to `timed-test-run.sh` through it, `green_half.changed_command` builds verify-green's changed pre-run's argv with it, and `diff_step.fast_tier_clean` runs the preflight's fast command through it (#5083).

## rerun_alone
- `named_targets(text)`: the test targets a red run's output names, in order, each once.
- `rerun(alone_cmd, red_file)`: rerun each named target alone; 0 after a `suite-flake` event when all pass, 1 when none is named or one stays red, 2 when a red one's output says "no runner owns".

## suite_mode
- `run(script, variable)`: prints `ci` or `local` and returns 0; 2 with a message on a bad knob, a bad `VERI_CI_ON_PR` or a bad `veri: ci on pr:` line.

## stem_walk
- `underscored(text)`: `text`, str or bytes, with `-` read as `_`, as the same type.
- `stem(path)`: the path's basename without its last extension, `-` read as `_`.
- `tree_files()`: every file git does not ignore that exists, outside `.git`, `.tdd`, `.venv` and `node_modules`; raises `git.GitFailed` when the listing fails.
- `read(path)`: the file's bytes, or None when it cannot be read.
- `naming(stem_, paths)`: the paths among `paths` whose text holds `stem_` as a whole word, `-` and `_` alike; an unreadable file names nothing.
- `texts(paths)`: each readable path with its text, `-` read as `_`, so a caller matching many stems reads each file once.
- `naming_in(stems, texts_)`: the paths among `texts_` whose text holds any of `stems` as a whole word.

## surround_mutants
- `rows(text)`: the `MUTANT:` rows of a report's text.
- `as_in_file(row)`: the row with each `\|` of `<old>` and `<new>` read as `|`, unless `<file>` holds `<old>` as written and a `\|`.
- `verdicts(table, command)`: each row's verdict, in order, each printed as it is reached.
- `exit_code(results, owed)`: 2 no answer, 1 a row survived or fewer than `owed` applied, else 0.
- Constants: `SURVIVED`: the verdict of a row `command` stayed green on.

# Frozen tests and case history

The tests-frozen rule: recording and checking that a step's tests are not changed afterwards, ticking a ledger step (which re-records the earlier steps' cases), gating an already-holding step, routing a wrong test, and the git history of cases. Builds on Ledger and plan, Run state and journal and Foundations.

- `case_identity`: when a case in the tree is the same case as a recorded one (moves, renames, refactors) and the digest of the helpers it calls; tests_frozen decides, this module only identifies.
- `moved_helper`: the helper a frozen case calls, looked for in the files it may have moved to; `tests_frozen_check_earlier` calls it.
- `moved_case`: the one other test file holding a recorded case that has moved, and the record line naming it; `tests_frozen_rerecord` and `verify_prompt_frozen_changes` call it.
- `tests_frozen_shared`: what `tests-frozen.sh`'s command modules share.
- `tests_frozen_record`: its `record` command.
- `tests_frozen_rewritten`: the judgement of a frozen record line after a refactor or a rebase rewrote the history under it; `tests_frozen_rerecord` calls it and writes the records.
- `tests_frozen_check`: its `check`, `diff`, `snapshot` and `restore` commands.
- `tests_frozen_check_earlier`: its `check-earlier` command and the judgement of a frozen case.
- `case_history`: the git history queries tests_frozen's record policy asks; it decides, this module only looks.
- `holds-step.sh`: an already-holding step's gate: refuse a worktree that differs from the step's start, then run each named covering case.
- `production-frozen.sh`: whether production code changed in a range.
- `restore-production.sh`: restore production files changed against the frozen record.
- `tick-ledger.sh`: tick a ledger step, re-recording the earlier steps' frozen cases.
- `tests-frozen.sh`: record and check that a step's tests stay frozen.
- `transform-touches-tests.sh`: whether a transform touched tests.
- `wrong-test-route.sh`: route a wrong test to its repair.
- `later_owner`: which later open step of the ledger owns a behaviour, by criterion text or identifier.
- `reroute_events`: the events-log readers `wrong-test-route.sh` routes on: a step's reroutes and green revises since the last resume.
- `wrong_test_claims`: the claim lines of a report `wrong-test-route.sh` routes on, and its walk over the test files.

## tick_ledger
`tick-ledger.sh`'s tick, run in-process.
- `run_case(case)`: run one test case through the repository's one-test-file command.
- `retire(ledger_path, matcher, reason_file, reason=None)`: tick the step `matcher` names ` ⟂ retired already holds` on `reason`, else on the reason file's first line, no case run.

## case_history
Every query runs in the current directory through `git.git`; a git failure becomes None, False or "" and only an unstartable git raises OSError.
- `toplevel()`: the working tree's root, `None` outside a repository. `has_rev(rev)`: bool. `current_branch()`: the abbreviated HEAD. `default_branch()`: origin's default branch as `refs/remotes/origin/HEAD` names it, asking no remote; raises `git.GitFailed` when it names none.
- `text_at(rev, path, quiet=False)`: the file's text at `rev`, `""` when git cannot show it. `cases_at(rev, path)`: `{case name: body}`; raises OSError when git cannot read `rev`.
- `kept_answers`: `None`, or a dict in which `text_at`, `cases_at`, `paths_at`, `revisions`, `commit_of` and `step_commits` keep answers; `tests_frozen.main` and `verify_prompt_frozen_changes.section` set and clear it.
- `revisions(path, since=None)`: shas of the commits that touched `path`, newest first. `revisions_of(tip, path)`: the same over `tip`'s history. `subject(rev)`: its subject plus a newline.
- `paths_at(rev, directory)`: the files directly in `directory` at `rev`, `""` meaning the root; [] when git cannot list.
- `paths_holding(rev, needle)`: the files at `rev` containing the literal `needle`; [] when none does or git cannot search.
- `paths_holding_escaped(rev, needle)`: the same, plus the files spelling `needle` with a backslash before any character.
- `paths_changed(rev)`: the paths that differ between `rev`'s first parent and `rev`; raises OSError when git cannot compare them.
- `changed_test_files()`: test files that differ from HEAD; raises OSError when a listing fails. `changed_files()`: every file that differs from HEAD, the same way. `step_commits(step, issue)`, `commit_of(rev)`, `same_outside_tdd(tree, rev)`, `first_revision_with(needle, path)`: a step's own commits, a rev's sha, whether `rev` differs from `tree` only under `.tdd/`, the oldest commit touching `needle`.
- `unquoted(line)`: a path as git listed it, in bytes, C-quoted or not, as `str`.

## case_identity
When a case in the tree is the same case as a recorded one; `tests_frozen`, `tests_frozen_rerecord` and `moved_case` decide, this module only identifies.
- `squeezed(text)`: the text without whitespace. `assertion_lines(body)`, `checked_lines(body)`: a body's assertion lines, squeezed, and its checked lines. `assertion_statements(body)`: each assertion line with its continuation lines. `bodies_of(text, case)`: the bodies of every case of that name in `text`. `tree_text(path)`: a tree file's text, `""` when it cannot be read.
- `helpers_in(text, body)`: the helper text a body calls. `helper_digest(text, body)`: the digest of its assertion lines. `walk(texts, body)`, `first_named(texts, body)`: those definitions looked up across several texts, as a list and joined. `continuation_lines(text)`: how many lines after its first a JS or Go statement runs on. `called_helpers(rev, name, body)`: the same read at `rev`, Go sibling files included. `helper_digest_beside(case_text)`: the digest over the helpers beside `name`, where `case_text` is a `CaseText` namedtuple of `(name, text, body)`. `helper_digest_imported(case_text)`: the digest over `text` and the modules beside `name` it imports from.
- `as_recorded(body, digests)`: the variant of `body` one of `digests` matches, else `body`. `moved_path(name, case, digests)`: where a moved case now lives. `renamed_to(recorded, text, consumed)`: the case a rename left, where `recorded` is a `Recorded` namedtuple of `(name, case, digest)`. `changed_by_refactor(name, case)`: whether a refactor changed the case.

## moved_helper
The helper a frozen case calls, looked for in the files it may have moved to; `tests_frozen_check_earlier` calls it.
- `helper_digests_moved(name, text, body)`: the digests over `text` and the helpers an earlier revision of `name` held that a file of the tree still holds.
- `helper_unheld(frozen, case_text)`: True when a helper called by the case of the `CaseText` `case_text` left `name` since the case was frozen (revisions read back to the oldest one whose helpers give `recorded`, all of them when none does), and no file of the tree holds it as `name` last had it, a file of the case's language holds another definition of that name, or it is not defined with `function`, `func` or `def`; no import line is read. `frozen` is a `FrozenHelper`: `name`, and the helpers digest `recorded` of the case frozen at the revision `frozen_at`.

## moved_case
The one other test file holding a recorded case that has moved; `tests_frozen_rerecord` and `verify_prompt_frozen_changes` call it.
- `sole_holder(name, case)`: `(path, bodies)` of the one other test file holding `case` at HEAD, when HEAD no longer holds `name`; else `None`. `holders(name, case)`: `(path, bodies)` of every test file holding `case` at HEAD.
- `moved_to(name, case, recorded)`: for a case `name` no longer holds, `(path, body)` of the one test file holding it, once, at HEAD, when that body keeps `recorded`'s assertion lines, else `None`. `moved_line(found, case)`: the record line naming it, with its `helpers:` line when the body calls a helper.
- `HEAD`: the revision string `"HEAD"`.

## frozen_record
The record of a step's frozen tests (`.tdd/tests-frozen-<key>.record`) and its pass marker.
- `record_path(step)`: the step's record file under `.tdd/`. The marker's path and the step's 16-hex key are this module's own; only tests read the marker's path, at this module.
- `recorded_cases(step)`: the case names recorded, an empty set when the record is unreadable. `recorded_paths(step)`: the test paths the record holds a digest for, normalised, an empty set when unreadable. `is_marked(records)`: True for a `format: 2` record.
- `body_digest(body)`, `body_line(name, case, body)`, `helpers_line(name, case, digest)`, `case_lines(name, case, body)`, `format_line()`: build record lines.
- `body_record(line)`, `digest_entry(line)`, `helper_records(records)`: parse them (`None` for a line of another kind).
- `write_record(path, out, opener=open)`: True, or False after a stderr message on OSError. `rewrite_records(earlier, rewrite, opener=open, unhelped=())`: rewrites earlier steps' records through `rewrite`; a rewritten record in `unhelped` loses its old `helpers:` lines.
- `work_tree_hash()`: git tree hash of the work tree outside `.tdd/`, `""` when git fails.
- `write_pass_marker(step, tree)`, `remove_pass_marker(step)`, `pass_marker_current(text)`: write, drop (never raises), and check (bool) the marker against HEAD and the tree.
- `git_env(env, *args, stdin=None)`, `stage(env, name, content)`, `read_bytes(name)`, `commit(env, parent, message)`: the scratch-index git calls `snapshot` builds its commits with; `git_env` raises `git.GitFailed` on a non-zero exit.

## tests_frozen
Dispatches `tests-frozen.sh`'s subcommands and journals a refused one; the commands live in the `tests_frozen_*` modules and are importable from here.
- `differing_tests`: test files changed against HEAD; raises OSError when git cannot list.
- `record`, `check`: the `record` and `check` subcommands with explicit arguments; each returns the exit code (0, 1 or 2) and speaks as the CLI does. `step=None` records or checks the files given; with a step it also covers the test files that differ from HEAD.
- `record_path`: `frozen_record.record_path`, imported. `diff`: the `diff --step` subcommand with an explicit record: for each file `check` would name, prints the unified diff to its current content from its kept content, from nothing for a recorded deletion or an untracked file, and from its HEAD content for an unrecorded tracked test file; returns 0, or 2 where `check` gives no answer or a kept content cannot be read. The `snapshot --step` subcommand writes, through a scratch index beside the record, a base commit of the working tree with each file `check` would name returned to the content `diff` diffs it from, then a tip commit on it holding those files at their content on disk, and prints the tip, the real index never written, exit 0, or exits 2 where `diff` does or on a failing git call.
- `rerecord_earlier`, `rerecord_committed`: imported from `tests_frozen_rerecord`, where the `rerecord-*` commands are defined; `tick_ledger` calls them here.

## tests_frozen_shared
What `tests-frozen.sh`'s command modules share: what they say, the repository they enter and the record's kept files.
- `NoAnswer`: raised when no answer can be obtained. `refusing`: a decorator that returns `no_answer(error)` where a command raises it. `no_answer(error)`: says the reason and returns 2.
- `write(stream, text)`: `entry.write`, keeping the text in `said`. `said`: what was written, the last of it journalled as a refusal's reason.
- `toplevel()`, `has_head()`: the repository root or `None`, and whether HEAD exists. `enter_root(record, files)`: enters the root, the record path made absolute and the files relative. `require_repository()`: raises `NoAnswer` outside one.
- `differing_or_no_answer()`: `differing_tests()`, raising `NoAnswer` when git cannot list. `head_cases_all(name)`: every case of the file at HEAD.
- `differing_tests()`: test files changed against HEAD; raises OSError when git cannot list.
- `file_digest(path)`: the file's sha256. `kept_path(record_file, name)`: where the record keeps a file's content.
- `fixture_file(step)`, `guard_subjects(step)`, `parse_replaces(step)`: what the step's markers let it change.

## tests_frozen_check_earlier
The `check-earlier` subcommand and the judgement of a frozen case that `check` shares.
- `check_earlier(ledger, step, exempt=(), sanctioned=())`: the subcommand; returns the exit code.
- `FrozenCase(name, case, digests, text, helpers)`: a case as frozen. `keeps_assertions(frozen, before, after)`: True when `after` keeps the frozen body's assertions and helpers.
- `verify_green_skipped(number)`: True when the run of issue `number` skips verify-green.
- `put_back_keys(lines)`: the (file, case) keys the unticked steps of `lines` name in a trailing `⟦puts-back: <file>::<case>⟧` mark.

## tests_frozen_rerecord
The re-record commands of `tests_frozen`, dispatched by `tests_frozen`'s `rerecord-*` subcommands, and the readers both modules share; it never imports `tests_frozen`.
- `is_diff_checked(line)`: bool for a `⟦diff-checked⟧` step. `rerecord_earlier(ledger, step)`, `rerecord_committed(step, root)`: re-record earlier steps' frozen cases; `rerecord_earlier` returns 3 for a step that is not diff-checked, 2 on an unreadable ledger or outside a repo.
- `rerecord_refactored(ledger, green, check_earlier)`, `rerecord_approved(ledger, approval, cases)`, `rerecord_rebased(ledger, pre)`: re-record after a refactor, on a decision to re-record (the judge's `Decided:` line, the owner's answer or a verify-test-change PASS's reason) after a `rerecord-refactored` skip or a `rerecord-rebased` refusal, and after a rebase; `rerecord_refactored` closes with `check_earlier(ledger, "", sanctioned=…)`, which `tests_frozen`'s `rerecord-refactored` passes in.
- `earlier_records(lines, step, strict=False)`: yields each ticked step's (step, record path, record lines) but `step`'s; `strict` raises an unreadable record's OSError. `issue()`: `VERI_ISSUE`, else the `tdd/<n>-` branch's number, else `""`. `USAGE`: `tests-frozen.sh`'s usage line. `assertions_kept(frozen, new)`: True when every assertion statement of `frozen` is in `new`.

# GitHub and issues

gh access, issue selection (solvable, parked, blocked), claiming and releasing issues, specs captured from issues and ticking an issue's criteria. Builds on Ledger and plan, Run state and journal, Target suites and tiers, Prompts and leaf reports (the smell catalogue a filed refactor row is matched by, `tidy_first`) and Foundations.

- `capture-spec.sh`: capture an issue as a spec file.
- `count-criteria.sh`: count the acceptance criteria of an issue body, the checkbox lines `issue_body.criteria` reads.
- `coverage-blocker.sh`: file `Replace the untested code #<n> changes` (`## Problem` with a `COVERED: no` report's `MUTATION:` lines, `## Region`, one criterion: the region is replaced by a component built with TDD and deleted, and its pins are gone) and block the refactor issue #<n> on it; labelled `filed-by:<lane>`, plus the opt-in label when a break is listed, never `legacy`; an oversize region's is filed with no Cover report, lists no break and is opted in; exit 0 filed or reused and #<n> blocked, 2 bad arguments, an unreadable report or ledger, no step to name, no answer from `gh`, or not blocked.
- `author_trust`: whose comments and issues veri trusts: the authenticated gh login, read once per run, and the author-association rules; it imports `github`.
- `bounded_child`: a child process run under a time limit (`bounded`, `bounded_group` for one with children of its own, `TimedOut`) and `wait_seconds`, which reads a limit; `github` imports it and re-exports all four, and `replaced_code` imports it directly.
- `gh_argv_redaction`: a `gh` command line redacted, the files it hands `gh` included, for `github.bounded`.
- `gh-calls.sh`: the operator's view of the GitHub calls `github.bounded` notes under `$VERI_HOME/gh-calls/`: `[--minutes <n>]` (default 60) prints the number of calls, a count per kind and per script, and the account's `gh api rate_limit` figure; exit 0 printed, 2 a bad argument, 3 no call noted in that time.
- `published_comment`: the headings veri's comments open with (`PARKED_HEADING`, `VERI_COMMENT_PREFIXES`) and the redaction of a comment's body (`published`); `github` imports it and re-exports all three.
- `github_adapters`: one adapter class per route an operation takes through gh (GraphQL, REST, REST only, GraphQL only, fallback, fixture) and `select`, which picks one, handed the helpers that reach gh as `GhCalls`; `github` imports it.
- `github_issues`: listing issues, by state and label or by a search (`gh_issue_list`); it imports `github`.
- `github_pulls`: pull request reads and writes (the open and merged listings, one pull request, its changed paths, its body, opening one); it imports `github`.
- `github_ready`: marking a draft pull request ready for review (`gh_pr_ready`, `gh_pr_reready`); it imports `github`.
- `github_stack`: the stack commands' calls, each answer checked for its shape: the tracking pull request, a commit's check runs, a branch's workflow runs, a run's failed log; it imports `github`.
- `github_pull`: the pull request record a GitHub answer is read into (`Pull`, its `cross_repository` rule), the query a listing takes (`PullQuery`) and the issues a body closes; `github` imports it and re-exports `Pull`, `PullQuery`, `pulls_in` and `closed_issues`.
- `github-status.sh`: whether GitHub's status page has an incident, open long enough, on the components veri needs; `wait` blocks, polling, until none counts (exit 3: call again).
- `github-outage.sh`: the dev session's local mode during a GitHub outage: the outage file of held PRs, the merging list and the one detached status wait per main working tree, each verb under one lock; the status read runs in-process through `github_status`.
- `github-queue.sh`: the issue writes queued while GitHub is down, `.tdd/github-queue` in the main working tree under one lock: `comment.sh` appends comments and step-close ticks, `replay` lands them in file order and stops at the first with no answer; `close-landed <tip-sha>` queues and replays a `### ✅ Landed` comment per issue an offline join landed, each run credited only the commits its own join added, from its `Veri-Joined-Onto` trailer.
- `issue_thread`: what the conductor reads of an issue's thread and its run's journal after the run: `closed(issue)`, whether the run has a standing end mark; `verdict_posted(issue)`, whether a trusted `### ✅ Done` or `### ⏸ Parked` comment was posted since `last_resume(issue)`, the `ts` of the run's latest `resume` event, each comment dated by `posted_at(comment)`; `run_worktree(issue)`, the run's directory.
- `held_comments`: the texts `comment.sh` holds back for the next comment the run posts, in `.tdd/held-comments.jsonl`, and their cut into comments GitHub takes.
- `close_landed`: the `### ✅ Landed` comments `github-queue.sh close-landed` posts, one per issue an offline join landed; `github_queue` imports it.
- `comment_reports`: the Red, Green and Refactor texts `comment.sh` renders from the step's leaf reports and holds back; `comment` imports it.
- `invisible-work.sh`: sweep for work not visible on its issue. A local branch not on origin is skipped only when its tip equals the head sha of a MERGED or CLOSED PR that used its name; otherwise it is reported under invariant 1, a reused name included.
- `issue-decisions.sh`: the decisions on an issue, oldest first, each marked `owner:` or `judge:`; a stranger's comment and veri's own are never one.
- `owed-ops.sh`: replay, from a machine with full push rights, the operations a cloud session recorded owed on their issues (`drain`); only trusted comments count.
- `park-decision.sh`: the owner's answer to a park: the trusted comments after an issue's newest parked comment.
- `park-issue.sh`: park an issue with its cause and unblock.
- `parked-issues.sh`: list the parked issues, each with its blockers' state and whether its park's question is still unanswered.
- `pointer-comment.sh`: the issue's one `### 📍 Run state` comment, posted when it has none and edited in place otherwise.
- `record-answer.sh`: post the owner's answer to a question tied to an issue on that issue, once, local paths, host and account names redacted.
- `refactor-candidates.sh`: file the run's one candidates issue; its `queued_on_rate_limit` also queues `verify-branch.sh`'s `Replace the untested code #<n> moved` issue.
- `refresh-spec.sh`: re-capture an issue's spec.
- `release-issue.sh`: release a parked, bailed or refused issue.
- `release-covered.sh`: release the bailed refactor issue a coverage issue's title names (`Replace the untested code #<m> changes`, amending nothing, or the old `Cover the behaviour #<m> refactors`); for the old title only, first appending ` && { test ! -f <file> || sh -c '<one-file command>' _ <file>; }` (a run that passes once <file> is deleted) to the parent's last `Test command:` line for each test file the coverage PR added, or added cases to, that it does not name and printing `amended #<m> test command: <files>`, and appending to the parent's `## Acceptance criteria` one unchecked criterion to delete the added files, and one per other test file the PR added cases to, to delete those cases, unless already there; exits 2 naming the files when no `veri: one test file:` command is declared.
- `report-cache.sh`: refresh the cached report data.
- `solvable-issues.sh`: list the issues a conductor may take, in band order.
- `tick-issue-criterion.sh`: tick a criterion on the issue.
- `unlabel-issue.sh`: remove the opt-in label from an issue.
- `workqueue.sh`: the work queue's subcommands. Taking the lock (`.tdd/workqueue.lock`) writes the taker's pid and start time to `.tdd/workqueue.lock/holder` (`pid_file.record`'s form), and release removes it with the directory; a take that gives up exits 2 with `could not take the lock <path>; holder <pid> alive`, `holder <pid> dead` (no such pid, or one started at another time than recorded) or `holder unrecorded`, and never takes the lock over. A holder write that fails releases the lock.

## blocked_by
- `blockers(body, repo)`: the issue numbers under `## Blocked by`, as `#<n>` or `repo`'s issue URL.
- `add(body, new)`: `body` with `- #<new>` listed under that heading.

## issue_thread
- `run_worktree(issue)`: the run's directory.
- `closed(issue)`: whether the run has a standing end mark; `verdict_posted(issue)`: whether a trusted Done or Parked comment was posted since the last resume, `None` when GitHub gave no answer.

## held_comments
- `held_file()`: the path of the run's held texts; `held_sections(path)`: their `(kind, body)` pairs, none without the file.
- `hold(kind, body)`: keep `body` for the next comment the run posts, and journal it; `keep_held(path, sections=())`: leave only `sections` held, removing the file when there are none.
- `joined(sections)`: their bodies as one text; `pieces(kind, body)`: one section as consecutive sections of its kind, each a comment GitHub takes; `comments_of(sections)`: the sections as comments GitHub takes, in posting order, the first one leading the last comment.

## gh_call_log
The file of the `gh` calls veri made, `$VERI_HOME/gh-calls/<UTC date>.jsonl`; `github` writes it, as does `queued_merge` for the merge call, and `gh_calls` and `metrics_fold` read it.
One JSON line per call, with the keys `ts`, `issue`, `script`, `method`, `path` and `exit`. In `path` the repository, numbers, shas and query values are the placeholders `{owner}/{repo}`, `{n}`, `{sha}` and `{v}`; no field's value or body is written. A line that cannot be written changes nothing about the call.
- `note(argv, code)`: append one line for the call `argv`, its method and path read from a `gh api` command line, else the `gh` subcommand as the path; a line that cannot be written is dropped.
- `counts_since(start, issue=None)`: the calls noted at or after `start`, in epoch seconds, counted by kind and by script; with `issue`, only that issue's calls.

## author_trust
Whose comments and issues veri trusts. A login `gh` cannot give raises `github.NoAnswer`.
- `login_once_per_run()`: the login `gh` is authenticated as, read quietly and kept in `.tdd/issue-<n>-gh-login` of the run's worktree, so one run asks once (outside a run's worktree every call reads it); `NoAnswer`, with nothing kept, when it cannot be read.
- `trusted_comment(comment)`: whether a REST comment record may speak for a run (PRD 022.3): its `author_association` is `OWNER` or `COLLABORATOR`, or its `user.login` is the authenticated `gh` user's. That login, once read, is kept for the process; called inside a run's worktree, `trusted_comment` and the run state comment's write (`pointer_comment.write`) also keep it in that run's `.tdd/issue-<n>-gh-login` for every later caller in the run, and outside one it is kept in the process only (the run state comment's write then keeps none and reads it on every call). A read that gets no answer is not kept, so the association alone answers that call and the next one reads again. Decided from the fields GitHub sets, never the body; a record whose author cannot be read is not trusted. Every reader of comments goes through it (`unit/test_comment_readers_trust.py`).
- `author_association(record)`, `trusted_author(record, associations=TRUSTED_ASSOCIATIONS)`: a REST record's `author_association`, `unknown` when it cannot be read, and whether it is one of <associations>: the one author rule `trusted_comment` and selection share. `ISSUE_AUTHOR_ASSOCIATIONS` (`OWNER`, `MEMBER`, `COLLABORATOR`) is who may author a takeable issue (PRD 022.4); every lister of issues goes through it (`unit/test_issue_author_readers_trust.py`).

## bounded_child
A child process run under a time limit; `github` imports it and re-exports its names.
- `bounded(argv, run=None, **kwargs)`: `(run or subprocess.run)(argv, **kwargs)` killed after `VERI_GH_TIMEOUT` seconds and then answered as a `TimedOut`; a `gh` command line is redacted first and noted by `gh_call_log`.
- `bounded_group(argv, limit_name="VERI_GH_TIMEOUT", limit=None, **kwargs)`: that group-killing bound for a caller's own child, the limit read from `limit_name` (queued_merge passes `VERI_GIT_NETWORK_TIMEOUT` for its git network calls), or `limit` seconds when given (replaced_code passes what is left of its allowance), and named in the line; a call killed at the bound is answered as a `TimedOut`, a `CompletedProcess` with exit 124, so a caller tells it from a child that exited 124 itself.
- `wait_seconds(name, least)`: the whole number of seconds the tunable `name` holds, at least `least`, anything else answering 2.

## github
Every GitHub call goes through `gh`; `VERI_GH_DRIVER` picks the route. A failed call raises `NoAnswer`.
- `gh_issue_view(number, field)`, `gh_rest_list(path, empty, reader)` (`reader` reads each page, `gh_api` when none is given), `gh_json(fixture, path, *args)`, `gh_json_page(...)`: reads; return text, or parsed pages for the `*_list`/`_json` forms. `gh_rest_list` reads 100 to a page (unless `path` sets `per_page`) and ends the list at a page shorter than asked for, or at the answer's `total_count`; it makes one more call only when the last page is exactly full and the answer carries no `total_count`. A `gh_json_page(...)` call with no gh arguments is a REST read of `path` (`gh api <path>`) under every driver.
- `gh_issue_create(title, body, *labels)`, `gh_issue_edit(number, body_file)`, `gh_issue_comment(number, body)`: writes.
- `published`: the `text` it is given, as a comment publishes it: `run_records.redact_local` for the run at the working directory (`<repo>`, `<tmp>`, `~`, `<host>`, `<user>`), then any other absolute local path (`/Users`, `/home`, `/tmp`, `/var/folders`, `/private`) replaced by `<path>`; every comment veri posts passes its body through it at the call, which `tests/py/unit/test_comment_choke_audit.py` enforces over every module under `veri/`.
- `VERI_COMMENT_PREFIXES`: how every comment veri posts on an issue begins (its emoji headings and the needs-user note), so a reader of a human's answer skips veri's own; `unit/test_veri_comment_prefixes.py` fails on a posted heading it lacks.
- `Pull.cross_repository`: whether a PR's head is in another repository (PRD 022.14), from `isCrossRepository` or REST `head.repo.full_name` against `base.repo.full_name`; a null head repository or a record saying neither reads as another. Every PR claim reader decides by it (`unit/test_pr_claim_readers_same_repository.py`).
- `rest_items(path)`, `issue_comments(number)`: every page of a REST list, or of an issue's comments, as records, gh's stderr captured and not echoed; `gh_comment_post(number, body)`, `gh_comment_edit(comment_id, body)`: a comment posted or replaced, likewise silent. Each failure is a `NoAnswer` whose `detail` is gh's stderr. A push (`run_records.after_push`) calls `issue_comments` within `conditional_reads`, keeping the comments' answers and their tags in `.tdd/issue-<n>-comments-read`; every other caller of `issue_comments` keeps nothing on disk.
- `gh_issue_add_label(number, label)`, `gh_issue_remove_label(number, label)` (a 404 is fine), `gh_label_exists(label)` (False on a 404, `NoAnswer` on any other failure), `gh_label_ensure(label)` (already existing is fine), `gh_label_create(name)`, `gh_api_add_label(path, name)`: label operations.
- `gh_api_tagged(path, stderr=None)`: the read that is free when nothing changed: `gh api -i <path>`, answered as `gh_api` answers, the body alone on stdout. It sends the `ETag` of this process's last answer to `path` as `If-None-Match`. On a 304 (`HTTP 304` on gh's stderr) it answers that kept answer, exit 0, with nothing on stderr. On a 200 it answers the new body and keeps it with its tag. An answer with no `ETag` drops what was kept, so the next read is plain. Any other failure keeps gh's exit code and stderr (written to ours when the caller captures none), so `refusal_kind` reads it as for `gh_api`, and nothing is served from memory. Answers live in the process's memory, per path, never on disk, except within `conditional_reads(record)`: there `rest_items` reads through `gh_api_tagged`, and the answers and tags are kept in the file `record`, so the next process sends them. Only a push does that, for the issue's comments, in `.tdd/issue-<n>-comments-read`; every other caller of `gh_api_tagged` keeps nothing on disk. Used by the CI wait (`wait-ci.sh`'s pull request, check runs and commit status) and by the dispatcher: its queue read (the open issues and open pull requests), its list of run pull requests, its list of parked issues and its release of ready parks. The listings reach it under the `rest` driver.
- `gh_api(path, stderr=None)`, `gh_api_delete(path)`, `gh_run_rerun_failed(run_id)` (`gh run rerun <run_id> --failed`, stderr captured), `gh_probe(*args)`, `run_gh(*args, stderr=None)`: raw `CompletedProcess` results; `run_gh` waits and retries while `gh` is not installed. Every process `github` starts (`run_gh`, `gh_probe`, `rate_limit_reset`, `ls_remote_branch`, `push_dry_run`) is killed after `VERI_GH_TIMEOUT` seconds (default 300) and answered as that call failing: exit 124, with `<command>: no answer after <n>s (VERI_GH_TIMEOUT)` on the stream the caller captures, else on our stderr (`rate_limit_reset` then answers `None`). The `git ls-remote` is started in a session of its own and its whole process group is killed at the bound, so no `ssh` it started outlives it; a `gh` call is killed alone. A `VERI_GH_TIMEOUT` that is not a whole number of at least 1 is a `NoAnswer` with one stderr line naming it. Every argument of a `gh` command line `bounded` starts is first passed through `redaction.redact`, which `github` also exports as `redact`.
- `push_dry_run(refspec, env)`: `git push --dry-run --no-verify origin <refspec>` under `env`, in a process group of its own killed at `VERI_GH_TIMEOUT`, like `ls_remote_branch`; `ready-check.sh`'s `push dry-run` row.
- `ls_remote_branch(branch)`: `git ls-remote origin refs/heads/<branch>`, stderr dropped, in a process group of its own killed at `VERI_GH_TIMEOUT`; `github_ready.gh_pr_ready`'s read of the remote branch.
- `bounded`, `bounded_group`, `wait_seconds`, `TimedOut`: re-exported from `bounded_child`.
- `closed_issues`: the issue numbers (strings) a PR body closes with `Closes #n`, in order; `loose` reads `[Cc]loses #n` anywhere, as `status --recover` does.
- `rate_limit_reset(run=None)`: the epoch second the core rate limit resets, `None` when unreadable. `rate_limit_core()`: the account's core allowance as `gh api rate_limit` gives it (`used`, `limit`, `reset`), `None` when the call fails. `refusal_retries()`: how many rate-limit refusals a read waits out (`VERI_GH_REFUSAL_RETRIES`); NoAnswer when invalid. `PARKED_HEADING`: the `### ⏸ Parked` heading.
- `refusal_kind` and `NoAnswer.kind` (of its `detail`, else its `answer`): what kind of refusal gh's words describe, `RATE_LIMIT`, the string `"rate-limit"` (`rate limit`, a `Retry-After` or exhausted `X-RateLimit-Remaining` header), `"transient"` (`HTTP 5…`, `error connecting to api.github.com`, `connection reset by peer`, `i/o timeout`, `TLS handshake timeout`, `unexpected EOF`, `": EOF`) or `"refused"`; a rate limit outranks a transient marker. The one marker set: callers ask it and keep their own waiting policy, never matching stderr words themselves. `VERI_GH_REFUSAL_RETRIES` is spent inside `github`'s own reads (60 s sleeps) and again by `dispatch` (waits for the reset), each layer counting on its own.
- `retry_refused(call, stream)`: `call()` again while its `stream` (`"stdout"` or `"stderr"`) says rate limit, at most `refusal_retries()` times, `VERI_GH_REFUSAL_SLEEP` seconds apart. `quiet_write(*args)`: `gh api <args>` with gh's stderr captured and not echoed, answering its stdout, or a `NoAnswer` whose `detail` is that stderr. `rest_only(operation)`, `graphql_only(operation)`: whether `operation` (`"json"`, `"list"`, ...) takes the REST-only or the GraphQL-only route under the driver set. `pages(path, reader=None)`: yields each page of the REST list `path` as a `CompletedProcess`, gh's stderr captured and written to ours, for as long as the caller asks; `reader` reads a page, `gh_api` when none is given. `PULLS`: the REST path of this repository's pull requests; `PER_PAGE`, `TOTAL_COUNT`, `ISSUES`, `issue_path` and `ends_list`, re-exported from `github_adapters`: the query asking for 100 to a page, the key of a counted answer, the REST path of this repository's issues and of one issue, and whether a page ends its list. What `github_issues`, `github_pulls`, `github_ready` and `github_stack` reach gh through.
- `Pull`, `PullQuery`, `pulls_in`: re-exported from `github_pull`, as `closed_issues` is: the pull request record, the query `github_pulls.open_pulls` takes and the parse of a listing.

## github_issues
Listing issues through `github`, which it imports and which never imports it. A failed call raises `github.NoAnswer`.
- `gh_issue_list(*args, reader=None)`: the issues `gh issue list`'s arguments ask for (`--state`, `--label`, `--search`, `--limit`, `--json`), as that command's JSON text; over REST unless the driver is `graphql`, a `--search` through GitHub's search API. `gh_issue_list(..., reader=github.gh_api_tagged)` reads the `rest` pages of a listing without `--search` through `gh_api_tagged`.

## github_pulls
Pull request reads and writes through `github`, which it imports and which never imports it. A failed call raises `github.NoAnswer`.
- `open_pulls(query, reader=None)`, <query> a `PullQuery` (its `fields`, `state="open"`, `head=None`, `limit=10000`, `repo=None`): the pull requests as Pull records (`number`, `url`, `html_url`, `draft`, `head_ref`, `head_sha`, `body`, `state`, `labels`), the same whichever route or fixture (`prs.json`) answered. `draft` is `None` when the answer carried no flag (a record with both spellings reads `isDraft`); each caller spells its own default, `pr.draft is True`, `is not True` or `is False`. `fields` are the GraphQL `--json` fields, `limit=None` leaves gh's default. `reader=gh_api_tagged` reads the `rest` driver's pages through `gh_api_tagged`. `open_pulls_text(query, reader=None)` is the same read as text and `pulls_in` the parse, for a caller deciding over a partial answer (`NoAnswer.answer`) or a list that is not JSON.
- `head_pulls_path(branch, query="")`: the REST path of the pull requests whose head is `branch` in this repository, `query` (ending `&`) before the head filter. `FIRST_PULL_URL`: the jq filter answering the first listed pull request's URL, empty when none.
- `pull(url_or_number, repo=None)`: one pull request as a Pull record (adds `mergeable`), read over REST under every driver; `NoAnswer` with gh's stderr as `detail` (not echoed) when the read fails, `ValueError` on a non-JSON answer.
- `gh_pr_diff_names(number)`: the paths a PR changes, every page.
- `joined_issues(base, repo=None)`: the issue numbers (ints) a `Closes #n` line names in the body of a pull request merged into `base` (a run that joined the stack branch); `NoAnswer` when GitHub gave none.
- `merged_pulls(base, repo=None)`: the pull requests merged into `base` as Pull records, a fork's kept with `cross_repository` True for the caller to decide; `joined_issues`' read. `pr_body_edit(number, body)`: replace a pull request's body over REST; `NoAnswer` when refused.
- `gh_pr_create(head, base, title, body)`: open a pull request from branch `head` against `base` (REST), answering its URL; a `NoAnswer` whose `detail` is gh's stderr on failure.

## github_ready
Marking a draft pull request ready for review on the routes `VERI_GH_DRIVER` opens; it imports `github`, which never imports it.
- `gh_pr_ready(number, head_sha="")`: mark a draft PR ready. `gh_pr_reready(number)`: turn a ready PR back to draft over the GraphQL API (`convertPullRequestToDraft`), then `gh_pr_ready` it, so GitHub sends a fresh `ready_for_review` event; `wait_ci`'s bounded re-ready (#4992). A failed draft call leaves the PR ready, a ready with no answer is named on stderr; neither raises.

## github_stack
The calls of the stack commands, each answer checked for its shape before it is trusted; it imports `github`, which never imports it. A failed call raises `github.NoAnswer`.
- `stack_pulls(head, base)`: the open pull requests from `head` to `base` as Pull records, at most `PULL_PAGES` REST pages, kept only when the answer itself names both refs and the head lives in the base repository (`head.repo.full_name` the base's and `head.label` `<owner>:<head>`; a fork's or a deleted fork's never); `NoAnswer` for a failed read, a page that is not a list of objects, or one past the bound. `pr_open(head, base, title, body)`: opens a ready (never draft) pull request from `head` to `base` and returns its html url; `NoAnswer` when the call fails or the answer names no pull request url. `stack-pr.sh`'s calls.
- `check_runs(sha)`: the check runs of a commit, read by sha, as `[(status, conclusion)]`, GitHub's `filter=latest` (a re-run counts by its latest attempt), every page until the answer's `total_count`, at most `CHECK_RUN_PAGES` pages; `ValueError` for a sha that is not hex, before any read; `NoAnswer` for a failed read, a garbled or short answer, or a total past the bound. `stack-green.sh`'s read.
- `workflow_runs(branch)`: the newest 100 workflow runs GitHub lists for a branch, one read, as `[(head_sha, html_url, status, conclusion, created_at, run_attempt, workflow_id)]`, kept only when the run's head repository is the repository it ran in (a fork's branch of the same name lists too); `NoAnswer` for a failed read or an answer not of the workflow-runs shape. `stack-red.sh`'s read.
- `run_attempt(run_id, attempt)`: `(status, conclusion)` of one attempt of a workflow run; `NoAnswer` for a bad run id or attempt (before any call), a failed read, or an answer not that attempt's record. `stack-red.sh`'s read of a re-run's previous attempt.
- `run_failed_log(run_id, attempt=None)`: the failed-job log of a workflow run (`gh run view <id> --log-failed`, `--attempt <n>` when given) as gh prints it; `NoAnswer` for a run id that is not a whole number, before any call, or a call that fails. `stack-culprit.sh`'s read.

## github_refusal
What gh's words say of a failed call; `github` and `github_adapters` import it, and `github` re-exports its names.
- `NoAnswer`: the exception a failed call raises.
- `refusal_kind(text)`, `RATE_LIMIT`: what kind of refusal gh's words describe, and the value saying it is the rate limit.

## github_status
The read of GitHub's status page behind `github-status.sh`; `github_outage` and `github_queue` share it.
- `default_read()`: one read over the components `github-status.sh` asks about with none named, with the `VERI_GITHUB_OUTAGE_MIN` threshold and `VERI_GITHUB_STATUS_TIMEOUT`, as `(code, lines)`: 1 with a line per counting incident, else 0.
- `NoAnswer`: the status page gave no answer, or a knob is not a positive integer or `VERI_GITHUB_STATUS_URL` is not http(s); its message names the cause.

## github_outage
The outage file `.tdd/github-outage` of the main working tree, behind `github-outage.sh`; `run_conductor`, `issue_worktree` and `preflight` ask whether it names a Git Operations outage, `preflight_baseline` whether it names Actions, and `plan_publish` and `pr_finish` whether it names Pull Requests.
- `components_named(root)`: the components the file's status lines name, each once, in first-seen order; None when there is no file.
- `git_operations_down(root)`: whether the file names Git Operations and neither Issues nor API Requests, so git cannot reach origin while GitHub's API still could.
- `pull_requests_down(wt)`: whether the file in the main working tree above worktree <wt> names Pull Requests, so no draft PR can be opened (ON8).

## comment_post
The posting of one comment on a run's issue, for `comment` and `row_rewording`.
- `Comment(issue, kind, body)`: a comment to post.
- `held_off(top)`: whether the queue hold in <top> stands, so a comment is queued with no GitHub call; False when <top> is None.
- `send_parts(comment, target=None)`: post it, to <target> when given, else with the run's held texts, or queue it while GitHub is down or refusing; either way it is journaled. 0, or 2 when the saved entries cannot be replayed; `github.NoAnswer` when GitHub gives no answer and it cannot be queued.
- `queue(top, comment, taken=...)`: queue a `QueuedComment` GitHub did not take, print `queued <key>` and journal it.

## github_queue
The issue writes a run queues while GitHub is down or refuses them, in `.tdd/github-queue` of the main working tree, behind `github-queue.sh replay` and `github-queue.sh close-landed <tip-sha>`.
- `root(start=None)`: the main working tree the queue lives in, found from <start>; None when a linked worktree's gitdir cannot be read, so nothing is queued.
- `incident()`, `down(top)`: whether `github-status.sh`'s default read reports an incident (no answer is none), and whether GitHub is down: `.tdd/github-outage` exists under <top>, else that read reports an incident.
- `pending(top)`: whether the queue holds an entry.
- `blocked(top)`: whether the queue's first entry is unreadable, so no replay can get past it; `comment.sh` then posts and queues nothing (exit 2).
- `QueuedComment`: a comment to queue, holding its issue, kind, body, key (default None: a random one) and head (default None), a branch name: the replay posts to the open pull request with that head instead of the issue, and drops the entry, naming its key and the branch on stderr, when there is none.
- `queue_comment(top, comment)`, `queue_tick(top, issue, criterion)`: append one entry under `.tdd/github-queue.lock` and answer its key; a comment's body gains the hidden `<!-- veri-queued <key> -->` marker, and its entry holds the comment's `head`.
- `queue_issue(top, title, body, labels)`: add one `issue` entry, an issue to file, holding its title, body, labels and a key, as the last line, dropping any queued one of the same title, under `.tdd/github-queue.lock`; `refactor-candidates.sh` and `verify-branch.sh` call it on a secondary rate limit.
- `drop_issue(top, title)`: remove the queued `issue` entry of `title`, under `.tdd/github-queue.lock`; `refactor-candidates.sh` and `verify-branch.sh` call it after they create that issue or replace its body.
- `open_titled(title)`: the open issues titled exactly `title`, each with `number`, `title`, `url` and `body`; `NoAnswer` when GitHub gives none.
- `replace_body(number, body)`: replace issue <number>'s body with `body`; `NoAnswer` when GitHub gives none.
- `hold_queue(top)`: write `.tdd/github-queue-hold` under <top>, the end of a rate limit's hold, a random 2 to 10 minutes from now, in whole epoch seconds; `comment.sh` calls it when a rate limit refuses its comment.
- `on_hold(top)`: whether the hold in <top> ends in the future, a missing file holding nothing; `comment.sh` then queues its comment with no GitHub call.
- `replay(top, out=None, refusals=None, limit=None)`: post the entries in file order, at most `limit` of the oldest, each landed one removed, an `issue` entry replacing the body of the open issue of its exact title and adding its labels, or filing it when none is open; 0 once empty, 1 when `limit` leaves some, 3 with no queue, 2 at the first entry with no answer, that entry and the rest kept and its refusal kind appended to `refusals`, a rate limit's also writing the hold; it sleeps a random 2 to 6 seconds between two entries that it lands. It reads an issue's trusted comments once, however many entries that issue has, and skips a `comment` entry whose key one of them carries.

## owed_ops
- `REMOTE`: the remote owed operations are run against, `origin`; `queued_merge_cleanup` fetches from it and pushes its tag to it.
- `LABEL`: the label an issue holding an undrained owed operation carries, `veri-owed`; `stack_tag` reads the issues it labels.
- `OWED_TAG`: the pattern of a `veri-owed: tag <name> <sha>` line, its groups the name and the sha; `stack_tag` names its next tag past them.
- `record(issue, operation, message="")`: records `operation` (`tag <name> <sha>` or a `delete <ref>`) on `issue` as the `veri-owed` label, added before the comment is posted and again after it, and a `veri-owed:` comment holding `message`, keeps each owed tag it records in the main working tree's `.tdd/owed-tags`, exit 0, or 2 on a malformed operation; `queued_merge_common` and `stack_tag` record the refusals through it.
- `kept_tags(start)`: the names of the tags `record` kept owed in `.tdd/owed-tags` of the main working tree above `start` that no `veri-owed-done:` comment on their issue answers, none without the file; `queued_merge_cleanup` names its next tag past them.

## pointer_comment
- `mirror(issue, pushed_at=None)`: post or edit issue `issue`'s one `### 📍 Run state` comment from the current directory's branch, ledger and journal; `pushed_at` is the push just made, else the comment keeps its last one. Never changes its caller's exit code.
- `after_push()`: `mirror` for the issue the current branch `tdd/<n>-<slug>` names, stamped with the time now; nothing on another branch.
- `name_session(issue)`: rewrite the `session:` line of the held comment to name this session, every other line unchanged; nothing when the environment names no session. `conductor_launch.launch` calls it before the conductor starts; a `gh` that gives no answer is one stderr line naming the issue and stops nothing.
- `remote_session_id(env)`: the cloud session id `env` holds, or `None`.
- The session a comment names is `CLAUDE_CODE_REMOTE_SESSION_ID` of the cloud session, inside a conductor the same id, which the launch hands on as `VERI_DEV_SESSION`, else `CLAUDE_CODE_SESSION_ID`; with none of them the comment has no `session:` line.
- `SESSION`: the prefix that opens the comment's `session:` line; `release_issue` reads the line by it.

## solvable_issues
- `solvable(label, priority="priority", repo=None)`: `(exit code, issue numbers)` in selection order; code 2 when the listing is unreadable.
- `solvable_in_scope()`: the same for the configured scope. `priority_label()`: the label, `None` when set but empty.
- `listed(repo=None, not_running=False)`: `(exit code, issue numbers)` as `solvable-issues.sh` prints and exits with them, running and starting issues left out under `not_running`; `watch_runs` calls it in-process.

## park_decision
- `own_words(body)`: a comment body without its quoted lines (`>`) and code fences, stripped; `""` when nothing else is left. The one reading of a human's own words in a comment: `issue_decisions` prints them as a decision, `parked_issues` counts them as the answer to a park's question.

## release_issue
- `released(number, session=None)`: releases issue `<number>` as `release-issue.sh [--session <session>] <number>` does, under stage `release` carrying the issue, and answers its exit code: `release_covered` releases a covered refactor issue with it, `dispatch_live` every park whose blockers have all closed.

# Branch, PR and merge

Worktrees, pushing a branch, readying and merging the pull request, waiting for CI. Builds on GitHub and issues, Ledger and plan, Leaf launch and supervision (`ready-check.sh`'s `bypassPermissions` probe, `permission_probe`), Run state and journal, Target suites and tiers and Foundations.

- `ci-flake.sh`: rerun alone the test targets a red CI run's failed log names, and re-run its failed jobs once when all pass.
- `ci_checks`: what a head's checks say, as `wait-ci.sh` reads them.
- `ci_decision`: what a polled CI state means for `wait-ci.sh`, as a pure `decide()` (values in, a decision out).
- `ci_marks`: the `.tdd/ci-*` marks `wait-ci.sh` keeps for a head, with their file names and contents.
- `ci_rate_limit`: how `wait-ci.sh` waits out a rate-limit refusal.
- `ci_wait_bound`: how long `wait-ci.sh` waits.
- `coupling.sh`: the pairs of same-extension code files, one changed in a range, that import or invoke each other, for the pull request body.
- `issue-worktree.sh`: create or reuse the worktree of an issue's run.
- `issue_claims`: `issue-worktree.sh`'s asking of origin and GitHub who holds an issue, and its refusals of a claimed one.
- `stack_cuts`: `issue-worktree.sh`'s cut from the stack branch, origin's or during an outage the local one, and the record of the run's base.
- `worktree_git`: the git reads and `git worktree add` of `issue_worktree` and `stack_cuts` (refs, origin's URL, the default branch), and what `issue_claims` shares with them: the refusal prefix, `refs/heads/` and a branch's issue number.
- `lint-repair.sh`: compose the redacted repair step a red lint gets. The lint command it names is taken from `[commands]` of `veri.toml`, then the `CLAUDE.md` `veri: lint:` line, nothing inferred; a run reads both files at its recorded branch base.
- `merge-lock.sh`: take, release and gate on the merge lock.
- `merge_common`: the merge call, the settle-window read (`VERI_MERGE_SETTLE_READS`, `VERI_MERGE_SETTLE_SLEEP`) and the CI wait a landing makes, each taking the call it makes so the caller keeps its own process seam; the merge call's optional `driver` is used instead of `VERI_GH_DRIVER`, so a caller can demand `gh pr merge <pr> --rebase --match-head-commit <head>`.
- `stack_live`: what keeps the stack live, for `stack_land`: the open pull requests onto it, else the living conductors.
- `pr-body.sh`: write a pull request's body, ending the run's part with `## Untested code this run only moved` when `.tdd/issue-<n>-moved-gaps.md` lies beside the body file, and with `## Extra code this run removed` when the ledger beside it holds that heading, one bullet per `NOT_NEEDED:` behaviour.
- `pr-ready.sh`: mark a pull request ready.
- `push-branch.sh`: push the run's branch.
- `queued_merge_cleanup`: `queued_merge`'s tag cut and cleanup after the online merge.
- `queued_merge_green`: `queued_merge`'s `--skip-suite` argument and its `--local-green` run, which lifts the local freeze.
- `queued_merge_join`: `queued_merge`'s online join, onto the stack branch on origin, and the reading of whether a pull request joins.
- `queued_merge_offline`: `queued_merge`'s offline join, onto the local stack during an outage, and its full-suite gate.
- `queued-merge.sh`: merge a pull request in turn and clean up; during an outage join offline (`--skip-suite` skips its gate), and `--local-green` lifts the local freeze.
- `delete-run-records.sh`: delete origin's `refs/veri/runs/<n>` and `refs/heads/veri-runs/<n>` for a merged run's branch, a delete a cloud session's origin refuses recorded owed (exit 3: the branch is no run's).
- `record-test-commands.sh`: commit a project's test commands to its CLAUDE.md on the branch `veri-install` and open its pull request.
- `ready-check.sh`: the checks before a pull request is readied.
- `tier_run`: `ready-check.sh`'s tier runs, each in a detached worktree of the default branch's tip.
- `rebase-onto-default.sh`: rebase the branch onto the default branch; on a run's branch, re-record its branch base as the onto sha, already up to date included.
- `stack-carry.sh`: carry the stack onto the new default branch after a slice landed, by `rebase --onto` in a worktree of its own, pushed under a pinned lease only when a merge-tree check agrees with the new tip.
- `stack-culprit.sh`: name the issue whose end turned the stack red, and the cases it broke, by running them alone at each issue end in a worktree of its own.
- `stack-fix.sh`: push a fix worktree's reviewed hand fix on top of a red stack, once per culprit, after checking its bounds and running the named cases, the fast tier and `prose-owed.sh` at its HEAD.
- `stack-green.sh`: print the newest stack commit that ends an issue and that CI passed, where a slice may be cut.
- `stack-land.sh`: land the stack's tested cut on the default branch; any argument other than `--now` is exit 2 with its usage line.
- `stack-pr.sh`: print the one open pull request tracking the stack branch, opening it when none is.
- `stack-recover.sh`: after a GitHub outage, push each offline join's branch (its `Veri-Joined:` trailer) and then the stack under leases, confirm each joined pull request reads merged, delete the joined runs' remote branches and run records, and print the pushed tip and the tracking pull request.
- `stack-red.sh`: print CI's latest answer on the stack branch when it is red, which freezes joins; during an outage, `.tdd/stack-local-red` instead.
- `stack-revert.sh`: revert an issue's commits on the stack, its hand fix included, as one commit on the tip in a worktree of its own, and lift its join claim from the merged pull requests' bodies.
- `stack-tag.sh`: cut the tags of a landed slice, one annotated `vN.M` per issue whose commits in it include a `feat` or `fix`, on that issue's last commit on the default branch.
- `unwired.sh`: the non-test files a range adds that no other non-test file names, the gate before a pull request is readied.
- `wait-ci.sh`: wait for a pull request's CI.
- `worktree-setup.sh`: set up a worktree. The setup command is taken from `[commands]` of `veri.toml`, then the `CLAUDE.md` `veri: setup:` line, nothing inferred; a run reads both files at its recorded branch base.
- `fails-at-base.sh`: whether a case fails with the production files at the run's recorded branch base. The setup and one-test-file commands are taken from `[commands]` of `veri.toml`, then the `CLAUDE.md` `veri: setup:` and `veri: one test file:` lines, nothing inferred; a run reads both files at its recorded branch base.

## ci_checks
- `pr_head(repo, pr, on_limit=None)`: `(mergeable, head, draft)` of the pull request. `sha_state(repo, sha, on_limit=None, collected=None)`: the state of a head's checks, its non-passing check names and whether all are queued. The state is `unstarted` when the only failures are jobs GitHub never started (`cancelled` checks may sit beside them), every check run completed and every commit status is `success`; GitHub's message for each never-started job looked at goes to `collected.messages` (a `Collected`, whose `cancelled` takes the check runs of a `cancelled` head), which a state other than `unstarted` can fill too. Both hand a refused read's stderr to `on_limit`.
- `RUN`: the run directory `wait-ci.sh` keeps its marks under, `""`, the current one.

## ci_decision
- `decide(reading, loop)`: the `Decision` on one poll's `Observation`; its outcome is an `Exit`, a `Sleep`, a `Need` or a `Crash`, and its effects are `Record` or `Remove` of a mark. An `unstarted` head is an `Exit` 2 naming the checks and GitHub's message, with the deadline and queued marks removed; a head other than the expected one is judged as pending.
- `Reading(obs, marks, now, opts)`: what one poll judges. `Loop`: what one wait carries between polls. `Options`: the wait's arguments and tunables.
- `CANCELLED`: the state of a head whose only non-passing outcome is `cancelled`; `ci_checks` answers it.
- `PENDING`: the state of a head whose checks have not all finished; `ci_checks` answers it.
- `UNREAD_LIMIT`: the unanswered reads in a row after which a spent deadline ends the wait.
- `decimal(text)`: the number a whole-number argument spells, `None` for any other. `retry_sleep(poll, unread, backoff)`: the sleep before the next read.

## ci_marks
- `load(run, key, head)`: the `Marks` a poll of `head` reads. `seconds(run, kind, key)`: a mark's number, None when absent or not one; `exists(run, kind, key)`.
- `record(run, kind, key, value)`, `remove(run, kind, key)`: write or drop one mark. `fresh_window(run, key)`: drop the deadline, queued, none, head, awaited and limited marks of `key`, so the next wait records a fresh deadline.
- Kinds: deadline, queued, none, head, reready (the re-readies of the head so far, at most `wait_ci.REREADY_BOUND`), skipped (the first all-skipped sighting of the head) and refused (gh refused the re-run of its cancelled checks).
- `REFUSED_READ_KINDS`: the kinds kept about refused reads of a head, `awaited` and `limited`, dropped by an answered read and by `fresh_window`.

## ci_wait_bound
- `capped(value, cap, scope)`, `arith(text, scope)`: a whole-number argument held to a cap, and its value. `wait_total(repo, total, ceiling, span)`: the wait's total seconds, `None` when the `pull_request` workflow cannot be looked up.
- `SLICE_CAP`, `CEILING`: the default longest slice and whole wait.
- `warn(message)`: `message` on stderr under `wait-ci.sh:`. `print_crash()`: the current traceback.

## ci_flake
- `ANSI`: the pattern of the terminal colour codes a runner's text carries, stripped before a line is read. `runner_text(log)`: the runner's own text of a `gh run view --log-failed` log, gh's job and step prefixes and timestamps removed.
- `RERUN_EVENT`: the name of the event a re-run writes, `ci-rerun`.
- `rerun_budget()`: `VERI_CI_FLAKE_RERUNS` and `None`, or `None` and the refusal of its value.
- `no_rerun_left(n, head, budget)`: whether issue `n` spent its `budget` of re-runs since its last conductor-start, or ever re-ran `head`.
- `rerun_failed(n, head, run_id, files)`: re-runs the run's failed or cancelled jobs and writes issue `n`'s `ci-rerun` event; returns gh's result and `mark_at`'s answer.

## queued_merge_checks
The content and tip checks both of `queued_merge`'s joins share.
- `refuse(message, code=2)`: says `message` and raises `Stop` to end a join, its `code` the join's exit code. `passed(code)`: raises it on a check's exit code other than 0.
- `under_lock(run, joining)`: runs `joining` under the merge lock taken for `run`, released on every exit path: `(its code or a Stop's, what the release answered)`; a lock not taken answers `(its code, 0)`, `joining` never run.
- `tip(worktree, undone)`: the sha of HEAD there; refuses, naming what was `undone`, when it does not resolve.
- `unchecked_steps(worktree, branch)`: 0 when the run's committed ledger has no unticked line but its `⟦full-suite⟧` ones, 1 naming the first other one, 2 when the ledger cannot be read.
- `base_sha(worktree, branch)`: the sha the run's cut recorded, `None` when there is no record; a record that is not one commit sha ends the join through `refuse`.
- `content_differs(worktree, before, onto, base=None)`: `None` when the rebased HEAD's tree is the merge of `before` with `onto`, else the refusal. `put_back(worktree, before, message)`: refuses with `message`, the branch put back to `before`; exit 2.
- `tip_checks(worktree, stack)`: the fast tier and `prose-owed.sh` on the rebased tip: 0 green, 1 red or a unit owing a grade, 2 no answer.
- `changed(worktree, checked)`: `None` when HEAD is still `checked` and nothing is uncommitted, else what changed.
- `stack_red(worktree)`: `(exit code, stdout)` of `stack-red.sh` run there.

## queued_merge_cleanup
`queued_merge`'s tag cut and cleanup after the online merge.
- `cleanup(pid, merged)`, `merged` a `MergedPull(pull, pr, message, assigned, worktree, branch)`: tags, deletes the branch and run records, removes the worktree, releases the lock; 0, or 2 naming each step that failed. `RELEASE_FILES`: the scripts copied aside to release the lock once the worktree is gone.
- `remove_run(failed, worktree, clone, branch, network)`: `delete_branch` and `delete_run_records` through `network`, removes `worktree`, then deletes `branch` in `clone`, each failure appended to `failed`; a `None` `clone` records `local branch delete` failed. `queued_merge_join` calls it after a join.

## queued_merge_common
The git and process helpers `queued_merge`'s jobs share; each takes the worktree, or the merge lock holder's `pid`, it acts on.
- `start(call, *args)`, `call` a `Script(name, scripts=SCRIPTS, cwd=None, capture=False)`: runs the sibling script `name`, the `CompletedProcess`, exit 2 when it cannot be started; `script(name, *args, scripts=SCRIPTS, cwd=None)`: its exit code. `SCRIPTS`: the scripts directory this module runs from.
- `gate(pid, *cmd, keep=False, cwd=None)`: the exit code of `cmd` under `merge-lock.sh gate`. `network_gate(pid, *cmd, keep=False, limit=NETWORK)`: that gate for a network call, bounded, answering the `CompletedProcess`.
- `bounded(argv, limit, **kwargs)`: `argv` under `github.bounded_group`, a call that timed out or could not start answering 2. `NETWORK`: `VERI_GIT_NETWORK_TIMEOUT`'s name.
- `lock_said(code, doing)`: a `merge-lock.sh` call's exit `code`, a failure said as `doing` the lock; returns `code`.
- `take_lock(pid, pr, worktree)`: takes the merge lock for `pr`'s merge from `worktree`, a failure said; its exit code.
- `release(pid, scripts=SCRIPTS, cwd=None)`: releases the merge lock, a failure said; its exit code.
- `git(worktree, *args)`: git there, captured. `network_git(worktree, *args)`: the same, bounded by `NETWORK`.
- `rebase(pid, worktree, git_args)`: a gated rebase, a phantom "would be overwritten" stop refreshed and continued; its exit code. `rebasing(worktree)`: True when a rebase is stopped mid-way.
- `rev(worktree, ref)`: the sha `ref` resolves to, `""` when it does not. `synced(worktree, lease)`: True when HEAD holds `lease`, a clean worktree behind it fast-forwarded to it.
- `step(failed, call, *args)`, `call` a `Step(what, cwd, label=None, runner=git)`: one cleanup call, a failure said and appended to `failed`. `delete_branch(failed, worktree, branch, runner)`: deletes origin's `branch` under a lease pinned to HEAD. `delete_run_records(failed, worktree, branch, runner)`: deletes origin's `refs/veri/runs/<n>` for the branch's run.
- `repo(pr)`, `number(pr)`: the `<owner>/<repo>` and the number of a pull request URL. `pull(repo, pr)`: GitHub's pull record, `None` when it cannot be read.
- `say(message)`: one stderr line prefixed `queued-merge:`.
- `main_clone(worktree)`: the main working tree `worktree` belongs to, as `run_dir.main_tree_from_files` gives it (resolved when `worktree`'s `.git` is not a directory), read with no process; `None` when `worktree` has no `.git`, or git's files name no main working tree or cannot be read.

## merge_common
- `merge(gate, pr, repo, number, head, driver=None, method="rebase")`: the exit code of merging `pr` at `head` by `method`, each command run as `gate(*argv)`: `gh pr merge <pr> --<method> --match-head-commit <head>` under the `graphql` driver, the REST PUT under `rest`, the REST PUT after a failed `gh pr merge` under `auto`; `driver` overrides `VERI_GH_DRIVER`.
- `settle_window()`: `((reads, sleep), None)` from `VERI_MERGE_SETTLE_READS` and `VERI_MERGE_SETTLE_SLEEP`, or `(None, refusal)` when either is unusable. `settle(read, window, wait_first=False)`: the answers of `read()` over the window, ending at the first that `merged(pull)` (its `merged` is `True`).
- `ci_wait(wait)`: `wait()`'s exit code once it answers other than 3, calling it again on a 3.

## pr_body
- `draft_body(n, k)`, `draft_args(base, branch, title, body)`: step 2.3's draft PR body for issue `<n>` with `<k>` steps planned, and the `gh` arguments opening `<branch>`'s draft PR onto `<base>` with it, printing its url.
- The run body's record sections, used by this module alone: `record_section(body_file, text, suffix, heading)` makes the section headed `<heading>` with one bullet per line of the `issue-<n><suffix>` beside `<body_file>` that `<text>` closes, empty without that file, and `length_section(body_file, text)` is that for `-file-length` under `### File length`.

## stack_culprit
- `verdict(code, output, case)`: what an alone run of a case says: `True` red (non-zero, with a failure line naming the case), `False` not red (exit 0), `ABSENT` (not found or not collected, its output matching `ABSENT_OUTPUT`), `None` no answer; the exit code alone never decides.
- `owners(subjects)`: per subject, oldest first, the issues its commit belongs to by KT5's subject rule (those it names, else the nearest earlier subject's).

## stack_fix
- `script(name, *args, limit=None, cwd=None)`: runs the sibling script `name`, in `cwd` when given: `(exit code, stdout)`, its stderr passed through; with `limit` (a tunable's name, such as `NETWORK`, which is `VERI_GIT_NETWORK_TIMEOUT`) its process group is killed at that bound and the call answers 2.
- `NoAnswer`: no answer from git, GitHub or a script (exit 2). `Refused`: a bound not held (exit 1). Each one's message says why.
- `log(rev_range)`: the commits of a range, oldest first, as `[(sha, subject, [Stack-fix trailer values])]`. `tier_and_prose(top, say)`: the fast tier and `prose-owed.sh` at HEAD in `top`, `say` ending each message. `pushed(head, stack, onto)`: pushes `head` to `stack`, leased to `onto` and a fast-forward of it, read back after a push that did not answer 0. `comment(stack, default, issue, body, name)`: adds `body` once to the stack's tracking pull request and to the issue, a failure said on stderr prefixed `name`.

## stack_green
- `named(subject)`: the issue numbers a commit subject names in the parenthesised group or groups it ends with. `issue_ends(subjects)`: per subject, whether its commit is an issue end. `tested(runs)`: whether check runs `[(status, conclusion)]` call a commit tested. `ENDS_READ`: the newest issue ends read.

## issue_claims
- `remote_issue_branch(issue)`: the first branch on origin matching `<issue>-*`, `""` when there is none, `None` when origin gave no answer.
- `held_refusal(branch)`, `outage_held_refusal(held)`, `branch_claim_refusal(issue)`, `pr_claim_refusal(issue, url)`, `join_refusal(branch, url, stack)`: `None` when the run may go on, else the refusal's exit code, the reason on stderr.

## worktree_git
- `PREFIX`: the `issue-worktree: ` that leads a refusal. `HEADS`, `ORIGIN_REFS`: the ref prefixes of local branches and of origin's tracked ones.
- `ref_exists(ref)`: whether `ref` exists. `origin_url()`: origin's URL, `None` when there is no origin.
- `origin_default_branch()`, `local_default_branch()`: the default branch of a clone with an origin and with none; each raises `UnknownDefaultBranch` when it cannot be told.
- `worktree_add(*args)`: `git worktree add -q`, its output on stderr; its exit code. `issue_of(branch)`: the issue number of a `tdd/<n>-<slug>` branch.

# Prose grading and requirements

Graded prose: the Requirements rows of a unit, grading them with a leaf, the prose still owed grading and the skill-edit step. Builds on Leaf launch and supervision, Ledger and plan, GitHub and issues, Run state and journal and Foundations.

- `grade-prose.sh`: grade a unit's requirements rows with a leaf.
- `graded_file`: the `GRADED` file's line grammar and its reads and writes.
- `grader_leaf`: the grader leaf's prompt, environment and reply reading.
- `grade_prose_verdict`: one grading's grader launches and the verdict their replies come to.
- `graded-changed.sh`: whether graded prose changed in a range.
- `prose-owed.sh`: the graded prose still owed grading.
- `requirements-preflight.sh`: check an issue's requirements rows.
- `scope-check.sh`: checks of a plan's scope, among them the refusal of a step listing a removed phase, and at most four `⟦replacement⟧` steps per region unless the spec has a `## Region` or a `## Legacy` heading. It sits here, not in Ledger and plan, because its row-move check reads `GRADED` through `grade_prose`.
- `skill-drift.sh`: block when the skill drifted from the pinned snapshot.
- `skill-edit-guard.sh`: what a skill-edit author may change (`main(argv)`: 2 on a bad base or a missing unit).
- `attempt_verdict`: the verdict on one author attempt of a skill-edit step.
- `skill_edit_attempts`: the bounded author attempts of a skill-edit step.
- `skill_edit_files`: the file snapshots of a skill-edit step.
- `skill_edit_scope`: whether a skill-edit attempt stayed in the step's scope.
- `skill-edit-step.sh`: run a skill-edit step's author.
- `skill_edit_reword`: the correction of an issue row the trace called untrue, by a `develop-row` leaf and a blind `verify-row` leaf.
- `row_rewording`: the record of a passed correction of an issue row.
- `claim_line`: one claim line of a trace answer.
- `skill_edit_trace`: the changed sentences of a unit and the reading of the verify-trace-rows answer.
- `skill_edit_tracing`: the verify-trace-rows leaf of a skill-edit step, its prompt, launch and the settling of its answers.
- `stale-rows.sh`: requirements rows gone stale.

## grade_prose
- `grade_unit(path, unit, read=None)`: grades a prose unit, its file's text answered by its `read` argument (None: the working tree; `stale_rows` passes the default branch's), for `stale_rows` and `skill_edit_attempts`. Returns a `Grading` named tuple whose `code` is 0 PASS, 1 REJECT, 2 no answer; `verdict`, `failing` row ids, `lines`, `cost`, `grading_id`; its property `out` is what `grade-prose.sh` prints; on PASS it also signs `GRADED` and journals a `grading` event. The script itself takes `--owed`, `--convert` and `--signed <base>` as modes and exits 2 on bad arguments; `--signed` prints each unit the branch signed since `<base>` whose `GRADED` signature is not current (stale, or its file unreadable), decoded, beside its `REQUIREMENTS.md`, a line present at `<base>` or a current signature left out, for the `DRAFT-PR.md` regrade block and `pr-prepare.sh`.
- The `GRADED` file's line grammar (fields split on a single space: unit, signature, date, grading id, grader-template prefix; the unit field with each `%` as `%25` and each space as `%20`, so a `file#heading` unit is one field) is read and written in `graded_file` alone, by graded_fields and graded_line (inverses), graded_lines and record_graded; `graded_changed` and `scope_check` read `GRADED` through `graded_file.graded_lines(graded)` (`scope_check` finding the file with `graded_path`), which yields each line's decoded fields; `skill_edit_step` decodes a line's unit field with `graded_fields`, splitting the line itself on any whitespace.
- `signature(path, unit, text=None, units=None)`: the sha256 that stamps a graded unit, over `text` when given (the text a grade was made on) and the working tree's otherwise (a split whole-file unit's view of it; `units`, the listed units when the caller has read them), its rows and the grader model, plus the effort level when `grader.conf` has an `effort=` line; the model is the `model=` line's value wherever it sits in `grader.conf`. `unit_text(unit, reader=None)`: the unit's text (read through `reader`, the working tree when `None`). A `file#heading` unit's text is its own text, up to the next unfenced heading line of any level; a heading matching no unfenced heading line, or several, raises ValueError naming the unit and the count. `claimed_headings(file, units=None)`: the headings of the listed `file#heading` units. `signed_text(unit, text, units=None)`: what a unit signs and the grader is shown, a split whole-file unit's view (its heading lines, then the text above the first heading and every unclaimed section's own text) or else `text`.
- `owed_listed(path="REQUIREMENTS.md")`: `(owed, orphans)`, with `owed` the `(list, unit)` pairs whose graded signature is stale; `prose_owed` imports it (`suite_red_resume` reads it as `prose_owed.owed_listed`). It lives here so `prose_owed` builds on `grade_prose` and not the reverse: `signer()` runs the tree's own `grade_prose.py` for the formula, so the stamp's functions stay in that one file. That load appends the tree's `veri/` to the import path for its duration, and this module imports `graded_file` and `grader_leaf` only inside the functions that use them, so a snapshot older than either can still load it.
- `listed_pairs(path)`: `(pairs, units)`, every `(list, unit)` pair the tracked lists name, `path` first, and the units alone; `prose_owed` reads the units to name each prompt file no list names (`(no rows)`).
- `grader_conf()`, `grader_model()`: `grader.conf`'s settings and its grader model.
- `own_texts(text)`, `heading_text(line)`: `text` cut at its unfenced heading lines, `(heading line, own text)` pairs the first `(None, text above the first heading)`; the heading a line of hashes names, None for a non-heading; `suite_red_resume` reads them to find the heading unit holding a `<file>:<line>`.

## graded_file
The `GRADED` file of `grade_prose`: its line grammar and its reads and writes; it imports `grader_leaf` for `GRADER_INSTRUCTIONS` and no `grade_prose`.
- `graded_path(unit)`, `graded_fields(line)`: a unit's `GRADED` file path and a line's decoded fields; graded_line is graded_fields's inverse.
- `graded_lines(graded)`, `graded_signature(unit)`, `orphans(units)`: the decoded lines of a `GRADED` file, a unit's recorded signature and the recorded units no list names; read_graded reads a file's lines.
- `signed_units(base, head)`, `graded_at(rev)`: the units a branch signed, from the `GRADED` files of two revisions.
- `requirements_beside(unit)`: the `REQUIREMENTS.md` beside the file `unit` names before its `#`; `green_half` grades a `⟦graded-twin: <unit>⟧` step's unit against it before the tick.
- `record_graded(unit, sig, grading_id)`, `resign(unit, own, tree)`: write a unit's line, with the grader-template prefix hashed from `GRADER_INSTRUCTIONS`, and rewrite a signature.

## grader_leaf
The grader leaf of `grade_prose`: its prompt, its environment and the reading of its reply; it imports no `grade_prose`.
- `GRADER_INSTRUCTIONS`, `prompt(unit, text, claims)`: the grader's instructions (`grade_prose` hashes them for the `GRADED` grader-template prefix) and the prompt that carries them.
- `modern_python_dir()`: the PATH directory holding a Python 3.12+ `python3` plus a trailing separator, `""` when none; `skill_edit_attempts` puts it first on its author's PATH.
- `grader_env(model)`: the environment a grader leaf is launched with (that 3.12+ `python3` first on PATH, `VERI_MODEL` set to `model`, no tools, no project CLAUDE.md); `requirements_preflight` launches its contradiction grader with it.
- `Grading`: one grading's answer (`code`, `verdict`, `failing`, `lines`, `cost`, `grading_id`, and the property `out`). `graded_ids(text)`, `drop_off_list(lines, allowed)`, `no_verdict(detail)`, `keeps_protocol(reply, wanted)`, `read_block(reply, wanted)`: the reading of a GRADES reply.

## grade_prose_verdict
The launches of `grade_prose.grade_unit` and the reading of their replies up to a verdict; it imports `grader_leaf` and no `grade_prose`.
- `GraderLaunches(unit, shown, claims, model, effort)`: one grading's grader launches, `launch(path, retry="")` and `launch_rows(ids)`, each one's stream kept under `.tdd`; None from a launch that exited non-zero with no safeguard stop in its stream.
- `first_reply(launches, prompt, wanted, retries)`: the full-list launch, relaunched on a reply that breaks the protocol. `confirmed_verdict(launches, raw, reply, wanted, retries)`: what that reply comes to, its missing rows asked for once and its failed rows re-graded twice.

## skill_edit_files
The file snapshots of a skill-edit step, for `skill_edit_step`, `skill_edit_attempts`, `attempt_verdict` and `skill_edit_scope`.
- `read_existing(names)`: `{name: bytes}` of the names that exist. `restore(snapshot, *names)`: writes each name back as the snapshot holds it, deleting one it does not hold.
- `tree()`: `(contents, present)` of the working tree outside `.git` and `TDD_DIR`, the directory name `.tdd`.
- `unit_text_in(snapshot, unit)`: the unit's text as the snapshot holds its file; empty when the file or heading is missing.

## skill_edit_tracing
The verify-trace-rows leaf of a skill-edit step, for `skill_edit_step` and `skill_edit_attempts`.
- `TraceRequest(unit, rows, sentences)`: the claims one trace is asked about.
- `IssueRows(rows, issue)`: the `(id, text)` rows of a step as a list, with the issue-body file they came from as `issue`, for the correction of an `UNTRACED` row.
- `traced(request)`: `(None, the UNTRACED sentence lines)` when the trace lets the step go on, else `(the exit code that ends it, [])`.

## skill_edit_trace
The trace-answer reading of a skill-edit step, for `skill_edit_attempts` and `skill_edit_tracing`.
- `changed_sentences(before, after)`: the sentences of `after` that `before` does not hold.
- `trace_lines(text)`: the claim-word lines of a trace answer, each verb-first.
- `trace_misses(rows, sentences, text)`: the claim ids given two verdicts, and those no well-formed line answers.
- `wanted_claims(rows, sentences)`, `well_formed(words)`: the claim ids asked, and whether a line's words fit the grammar.
- `UNTRACED`: the claim word for a claim with no code.

## skill_edit_rows
The `REQUIREMENTS.md` row tables a skill-edit step edits, for `skill_edit_step`, `skill_edit_attempts`, `attempt_verdict`, `row_rewording` and `requirements_preflight`.
- `REWORD`, `NEW_SUFFIX`, `NO_HEADING`, `DROPPED`: the row-ID mark of a reworded row, the heading suffix of a new unit, the refusal's words for a unit `## Requirements` has no heading for, and the Requirement cell `(dropped)` of a withdrawn row.
- `row_id(row)`, `row_text(row)`: a row's ID and Requirement cells. `unit_file(unit)`: the file a unit lives in. `names_unit(heading, unit)`: whether an issue heading names the unit.
- `issue_requirements_lines(issue)`, `unit_rows(issue, unit)`: the `(heading, line)` pairs of the issue's `## Requirements`, and the unit's rows under it, header left out.
- `refusal(issue, unit)`, `malformed_row(rows)`: the words refusing the issue's table for the unit, and its first row of other than three cells; each `None` when sound.
- `claimed(path, unit)`, `listed_texts(path, unit)`, `listed_ids(path, unit)`: what the list holds for the unit.
- `with_requirement(line, new)`, `reword(path, unit, own, new)`: a table row with `new` as its Requirement cell, and that written to the unit's row `own` in the list.
- `filled_sections(path)`: the names of the list's sections holding a row.
- `IncomingRows(rows, path, unit)`: an issue's rows for a unit and the list they are checked against or written to.
- `clashes(incoming)`, `duplicated_rewords(incoming)`, `foreign_rows(incoming)`: the rows the list refuses. A plain `<old> | (dropped)` row is a drop, not a clash. A row whose ID another section holds is refused when that section holds it with different text, and is a move when its ID, Requirement and Why are held there.
- `apply(issue, unit)`: writes the issue's rows for the unit into its list; true when it moved the unit's own table there or created the unit. A row whose ID, Requirement and Why another section of the list holds is moved to the named unit with its ID; `skill_edit_step` drops the `GRADED` line of a section so emptied.

# Conductors and operator tools

The conductor loop, parallel conductors, lanes and the operator's views (status, metrics, reports). The top of the tree: no group builds on it.

- `conductor_journal`: the conductor's journal writing: `journal_turn`, `start_writer`, `write_after` and `record_conductor_usage`; `conductor_launch` imports it.
- `codebase-health.sh`: measure the state of a repository.
- `file-length.sh`: the source files added or changed since a base that are over their length limit; `--unrecorded` leaves out the existing files a run recorded as left long; `--idle <days>` prints the default branch's long source files unchanged for that many days.
- `python_coverage`: what `codebase-health.sh` has coverage.py record in the fast run, and which functions that record shows entered; `codebase_health` imports it.
- `go_fast_run`: what `codebase-health.sh` measures of a Go repository by its fast run; `codebase_health` imports it.
- `health_figures`: the figure names the measurements of `codebase-health.sh` share, and how a figure that could not be had is recorded.
- `conductor_launch`: the conductor's launch through its exit: `launch`, `conduct`, `past_preflight`, `restore_carried_timeout`, `pinned_tmpdir`, the `Collectors` type and the steps between them; `run_conductor` imports it.
- `replaced-code.sh`: print the pull request's `## Replaced code` section.
- `conductor_pin`: the fetch, pin and snapshot stages of a launch: `fetch_stage`, `fetch_origin`, `pin_stage`, `snapshot_run_stage`, `extract`, `verifies`, `refuse_unpinned` and `refuse_stale`; `run_conductor` imports it.
- `conductor_common`: the helpers `run-conductor.sh`'s stages share: `pid_file_path`, `record_path`, `released_path`, `is_registered_worktree`, `git` and `git_argv`; `run_conductor` imports it.
- `conductor_relay`: the conductor's stream relay: `relay(stream, terminal, collectors)` copies the child's stdout to the terminal and feeds `collectors.results`, `records` and `unread`, and hands each assistant record carrying usage to `collectors.take_turn`; `conductor_launch` imports it. In the stream it writes to the terminal, the values of the variables `VERI_REDACT_VARS` names, and no other token-shaped string, are written `[redacted]`.
- `comment.sh`: post the run's Done or Bail comment on the issue.
- `deny-ask-user.sh`: the `PreToolUse` hook that denies `AskUserQuestion`, naming P21.
- `decision-log.sh`: record a judge's decision about no issue in `.tdd/decisions.jsonl` of the main working tree.
- `dispatch.sh`: the dev session's dispatch target and exits watch.
- `dispatch_advice`: dispatch.sh's advice rules: the `stretched`, `t-lowered` and `queueing` lines and the N lowering (`advise`).
- `dispatch_exits`: dispatch.sh's exit rules: which seen runs left and what is printed for each (`logged_runs`, `reported`, `exits`).
- `dispatch_launch`: dispatch.sh's launch validation: the target its arguments ask for and the tunables it refuses at launch (`validated_target`).
- `dispatch_live`: dispatch.sh's real `World` and the helpers only it uses, which look up each name a test patches on dispatch through `dispatch_reads.via`.
- `dispatch_parks`: dispatch.sh's release of ready parks: when a poll asks for it and what it keeps of the answer (`release_due_parks`, `release_parks_interval`).
- `dispatch_reads`: dispatch.sh's GitHub, queued-merge and overlap reads, its argument parsing, output and queue order, which look up each name a test patches on dispatch in the namespace dispatch.py hands them (`bind`, `via`).
- `link_exclude`: the git common directory `install-links.sh` lists its links in.
- `install-links.sh`: link veri's skills into a project.
- `cloud-install.sh`: add the `SessionStart` hook that runs `cloud-setup.sh` in a Claude Code cloud session to a project's `.claude/settings.json`.
- `cloud-setup.sh`: in a Claude Code cloud session, build veri's venv once per lock and put it on the session's PATH.
- `metrics.sh`: a run's metrics report.
- `metrics_fold`: a run's journal read into the figures of its metrics report: `Fold`, `fold`, `session_spend` and `Journal(issue, path, ledger, run=BESIDE)`, which says what `fold(journal, cut=False)` reads (`run` `None`: the journal alone); `metrics` imports it.
- `skill_pin`: which skill snapshot a run executes, decided from files, env and git, with no side effect; `pin_mode`, `skill_snapshot`, `carried_pin`, `carried_record`, `adopt_carried_pin`, `snapshot_change` and `keep_pinned_scripts` (and the `FIRST` and `RESUME` mode names and the `NEW_SKILL` setting name), which `run_conductor` and `conductor_pin` import.
- `conductor_records`: `each_record(lines, take)`, which hands `take` the object each line holds as JSON, in the order of the lines.
- `metrics_call_kinds`: the sorting of a conductor's tool calls into kinds; `metrics_sessions` imports it.
- `metrics_refactor`: the refactor and structural pass figures of a metrics report; `metrics_fold` imports it.
- `metrics_attempts`: the attempts a run's event log spent and which were lost; `metrics_tally` imports it.
- `metrics_verdicts`: the verdict and refactor-pass bookkeeping of the tally; `metrics_tally` imports it.
- `metrics_verdict_figures`: the green REJECT rows of the tally (`GreenRejects`) and its first-try figures.
- `metrics_tally`: `metrics.sh`'s per-run `Tally` of the event log, which `metrics_fold.fold` reads off.
- `metrics_print_conductor`: the conductor's spending in a metrics report; `metrics_print` imports it.
- `metrics_table`: the markdown table rows and headings of a metrics report; `metrics_print` and `metrics_print_conductor` import it.
- `session-cost.sh`: the `Stop` hook that appends a session's turns and cost to its record under `VERI_HOME`.
- `reject-breakdown.sh`: the verifier REJECTs of dated metrics reports per week, per phase and per reason class.
- `no-product-caller.sh`: scan for callers of a product name.
- `copied-code.sh`: print the runs of a replaced region's lines a `⟦replacement⟧` step's uncommitted change copied.
- `parallel-conductors.sh`: launch conductors in parallel up to the cap.
- `prd_report`: report.sh's renderer, run in-process.
- `preflight-refused.sh`: record that preflight refused an issue.
- `preflight.sh`: the checks before a run starts.
- `preflight_baseline`: preflight's baseline suite tiers and the settled lines it prints once they pass.
- `preflight_readiness`: preflight's environment and readiness checks, with the permissions record.
- `preflight_support`: the process helpers, pending wait and carried state `preflight`'s modules share.
- `preflight_test_change`: the test-change verdict over the locked cases a rebase changed, and what it settles; `preflight` and `resume_rebase` import it.
- `plan-publish.sh`: SKILL.md step 2's fixed tail once the plan is written, in one call.
- `run-start.sh`: SKILL.md step 1's fixed calls after preflight, in one call.
- `resume-start.sh`: RESUME.md sub-steps 1-4's fixed calls and the owed verify-plan launch, in one call.
- `resume_rebase`: `carried_rebase(resume, preflight, text)`, which settles the rebase conflict preflight carried (develop-rebase, then a blind verify-rebase; the tip published, or reset and a bail), with `SPEC`, `SUBSTEP_4` and `NEXT_PENDING`; `resume_start` imports it.
- `fused_step`: the step helpers the fused halves share above `fused`.
- `verify_branch`: `verify-branch.sh`'s computation, the Draft PR step's whole-branch verifier stage; `VERI_BRANCH_REPAIRS` defaults to 4 repair rounds, and a REJECT naming a behaviour that a closed `⟦branch-repair⟧` step already repaired (marks and spacing aside; the whole reason when it holds no `UNPINNED:` line) bails `branch-rejected` at once, with that behaviour in the bail's note; any other REJECT with rounds left appends one step, in a run with a `⟦replacement⟧` step as in one without, for `UNPINNED:` lines the `extra_code` one; on a PASS with `MOVED_GAP:` lines it writes `.tdd/issue-<n>-moved-gaps.md` and files or updates the `legacy` candidate issue `Replace the untested code #<n> moved` (exit 2 with no answer from GitHub, the issue queued on a secondary rate limit).
- `branch_review`: the branch verifier's review of a run's branch; `start_reviewer(run, leaf, reason)` stops stage `1` with exit 2 when the main working tree holds no branch-base record of issue `run.n`.
- `seam_contract`: per record-writing stage, the keys the next stage reads that no committed fact holds.
- `red-half.sh`: a step's Red half on the FAILS path, in one call; on a plain step's `PASSES` it goes on to verify-pin and `discard-passing.sh`, and stops with exit 1 on `verify-pin PASS, early-code step inserted: <target-test-id>` when that inserted the `⟦early-code⟧` step (its wait record removed, so the open step's next call runs its Red again), on its `verify-pin PASS:` line when that retired the open step.
- `discard-passing.sh`: a plain step's test that passes at once (`PASSES`) is discarded once verify-pin has judged it, never committed; `red-half.sh` calls it, and it puts each changed test file back as `HEAD` holds it, then inserts the `⟦early-code⟧` step before the open step (`fails-at-base.sh` exit 0, once per step) or ticks the open step retired.
- `green-half.sh`: a step's Green half on the PASS path, in one call.
- `refactor-half.sh`: a step's first refactor pass, in one call.
- `step-close.sh`: a step's close-out after a passing verify-refactor, in one call.
- `seam-settle.sh`: after a stage done by hand, the record its script would have written.
- `run-step.sh`: a cycle step's four fused stages in one call, stopping at the first seam; `red-half.sh`'s stop on an inserted `⟦early-code⟧` step is the seam `next=PIN.md`, as its `verify-pin PASS:` stop is, and starts no revise.
- `step_answers`: what `run-step.sh` answers a REJECT or a Green route with, and the seam record and stage call its series loop shares with that.
- `revise.sh`: REVISE.md's revise loop for one phase a verifier rejected, sliced like a fused half.
- `revise_checks`: `revise.sh`'s checks on what a revise leaf left, before the re-verify (REVISE.md sub-step 4); the `diff` phase's holds a ⟦retire-pins⟧ step to `retire_pins.start_checks` on the `revise-diff-<k>` report, a REJECT left in `.tdd/verify-diff.reason` (a pin left at `HEAD` is one, every pin being deleted since a pin is a test written after its code), and waits on the caller breaks once started; a break no test notices spends no attempt: it is run once more against the test files naming the caller not run yet, and each one still unnoticed adds two steps once `diff-step.sh` finishes the step.
- `revise_verdict`: `revise.sh`'s re-verify launch and the recording a revised verdict's PASS makes (REVISE.md sub-step 5).
- `diff-step.sh`: a ⟦diff-checked⟧ step's clean path in one sliced call, ending on `step-tick.sh`; a ⟦retire-pins⟧ step passes `retire_pins.start_checks` before any verifier (every pin deleted, a pin being a test written after its code), a REJECT exiting 1, and waits on its caller breaks (`waiting on caller-breaks`, exit 3; a row with no answer, exit 2), a break nobody notices run once more against the test files naming the caller not run yet; once the step passes, each one still unnoticed adds two steps.
- `caller_breaks`: the breaks of a moved caller on a ⟦retire-pins⟧ step, run against the tests left, for `diff_step` and `revise_checks`; a break nobody notices is run once more against the test files naming the caller not run yet, and each one still unnoticed adds two steps that build it again test first, since a pin kept for it would be a test written after its code.
- `quality_step`: a ⟦test-quality⟧ step's `POSSIBLE-BUG:` route and flip for `diff_step`.
- `assertion_change`: `diff_step`'s checks that an ⟦owed-refactor⟧ step changed no assertion and no case, and a ⟦file-length⟧ step no case.
- `removal_proof`: `diff_step`'s proof of a removal step, keeping the proven deletions and restoring the rest.
- `go-red-step.sh`: a ⟦go-red⟧ step's one stage, a mutation probe on its named case, ending on `step-tick.sh`.
- `step-tick.sh`: the close of a step no cycle closes, in one call.
- `skill-edit-half.sh`: a ⟦skill-edit⟧ step's clean path in one call.
- `reroute.sh`: `wrong-test-route.sh`'s answer for the open step through the rerouted red, verify-red and the frozen-test re-record, sliced like a fused half.
- `branch-gate.sh`: the Draft PR step's branch suite, in one call.
- `pr-prepare.sh`: the Draft PR step's sub-step 1 up to the structural pass's skip, in one call.
- `pr-checks.sh`: the Draft PR step's sub-step 1 checks after `pr-prepare.sh`, in one call.
- `pr-ready-wait.sh`: closing and pushing the run's record, then readying its PR and its first CI wait, in one call.
- `run-pr.sh`: the Draft PR step's stages in one call, stopping at the title seam (`veri/run_pr.py`).
- `measure-health.sh`: the Draft PR step's codebase-health stage, one detached `codebase-health.sh` recorded as a `codebase-health` event (`veri/measure_health.py`).
- `pr-finish.sh`: the refactor-owed render after a green first CI wait, in one call.
- `run-done.sh`: the run's done comment, in one call.
- `stop-settle.sh`: a stop, STOPPING.md steps 1–6, settled in one call.
- `reset-cost.sh`: what each recorded restart of a run's conductor cost, and the growth knob it calls for.
- `restart-conductor.sh`: stop and watch a conductor restart.
- `role-state.sh`: the dev session's recorded state.
- `role_state_cli`: role-state.sh's entry point: role_state's verbs, a written `set n` also writing the lane's test budget entry and printing the T it leaves (`set n auto`: C as the need, and the target dispatch's `auto_target` takes now); apart from role_state so that status never imports watch_runs.
- `run-conductor.sh`: launch one conductor on an issue.
- `run-finished.sh`: whether an issue's run finished.
- `script-help.sh`: look up a script's help.
- `status.sh`: the runs and scope totals view.
- `status_recover`: the `recover` readers behind `status.sh --recover`; `status` imports `recover`.
- `status_stack`: the stack and Waiting readers behind `status.sh --report`; `status` imports them.
- `status_snapshot`: the snapshot and refresh readers `status` renders from (the report cache, the last-status file); the stack readers import it too.
- `suite-red-resume.sh`: resume after a red suite.
- `timed_n_format`: the `<n> until <ISO-8601>` text of a timed-n line; role_state's reader and writer both parse it.
- `unreachable.sh`: walk reachability of the modules.
- `update-veri.sh`: update veri itself.
- `watch-runs.sh`: watch the runs of a queue.

## health_figures
The figure names the measurements of `codebase-health.sh` share, and how a figure that could not be had is recorded; `codebase_health` and `go_fast_run` read it.
- `GO_MOD`: the name of a Go module file.
- `FUNCTIONS_TESTED`, `UNIT_TESTS`, `UNIT_SECONDS`: the names of the figures a fast run gives. `RUN_KEYS`: the three of them.
- `reading(source, reasons, *keys)`: a context in which an `OSError` or `ValueError` records, for each of `keys`, why `source` could not be read.
- `failed_run(returncode, reasons)`: records every one of `RUN_KEYS` as lost to the fast command's exit code; returns `{}`.

## codebase_health
What counts as a source file and a test file, and a file's length; `file_length` reads it.
- `SOURCE_SUFFIXES`: the name endings of a source file.
- `is_test_file(name)`: whether a source file's name or path is a test file's (bool).
- `line_count(name)`: the number of lines of the file at `name`.

## file_length
- `listed(base)`: `(old path, path)` of each file the range since `<base>` added (old path `None`), modified or renamed.

## pr_checks
- `drop_record(branch)`: removes a committed `.tdd/issue-<n>-file-length` in a commit of its own.
- `record_left_long(branch, existing, unstepped)`: writes that record from the existing files' `file-length.sh` lines and commits it when it changed.

## fused_step
- `StepRun(n, wt, step, values)`: one stage call's run context, which `red-half.sh`'s, `green-half.sh`'s and `revise.sh`'s stage functions take whole.
- `inputs(name, n, *files)`: the settled preflight values and worktree once every input exists, else `None`, each missing one on stderr (FC15). `first_step(wt, n, chosen)`: the first ledger step a predicate takes. `open_step(wt, n)`: the step a run works on now, the one rule `run-step.sh` and `revise.sh` share: the refactor-pending step, else the first unchecked one (#4734).
- `cost_check(wt, step)`: *The step's cost check*, stopping at `cost-check`. `verify_switched_off(wt, n, phase)`: the run's pinned `VERI_SKIP_VERIFY` names the phase. `skip_verdict(where, ctx, phase, reason="switched-off")`: an unlaunched verdict-`phase`'s skip marked with `reason` and `skipped` written to its exit file, a failed mark stopping at `where`.
- `summary(step)`: the step's ledger text without its trailing markers, as a commit subject reads it (the #431/#437 rule).
- `branch_base(where, wt, n)`: the run's branch base as the conductor recorded it in the main working tree above `wt` (`run_pins`), each verdict launch's `--branch-base`; a record missing or unreadable is a `Stop` with exit 2 naming it (#4375).
- `green_tick(where, wt, n, rev)`: the newest ledger commit reachable from `rev` that changes a ledger line, or `None`: the step's green tick, which `refactor-half.sh`'s touched files (#4510) and verify-refactor's `--step-green`, the bounds of its check 8 (#4544), read.
- `StageRun(stage, wt, n, step="")`: the stage, worktree and issue `refresh`, `gain`, `record` and `append_repair` take as `here`, and the step `gain`'s events carry (empty for the others).
- `refresh(here, record, facts)`: `.tdd/issue-<n>-<record>` rewritten so each key of `facts` holds its committed source's value, one `record-refreshed` event of `here.stage` per rewritten key.
- `gain(here, record, key, values)`: one `<key>=<value>` line added to `.tdd/issue-<n>-<record>` per value it lacks, for a key a record may hold more than once (step-close's `uncovered_spec`, #4029), one `record-refreshed` event each.
- `read_by(stage, wt, n, step)`: the first stage of `seam_contract.READS[stage]` whose record names `step` by `ledger.same_step`, or `None`.
- `rejected(wt, n, stage, step)`: `(at, values)` of the stage's `<stage>-rejected` wait record when it names `step` by `ledger.same_step`, else `None`, a record naming another step or none removed (S1).
- `record(here, step, facts=())`: the record `read_by` names, its step and each `(key, value)` of `facts` refreshed from their committed sources, one `record-refreshed` event per rewritten key (PRD 038.1 SC1-SC4, SC8); `None`, the `seam=<stage> code=1 reason=record next=seam-settle.sh …` line printed for the first stage it reads, when no record it reads names the step. A missing record is the seam; one that cannot be read raises `OSError` (exit 2).
- `append_repair(here, texts, subject)`: `texts` appended as steps after the ledger's last one through `add-ledger-step.sh`, the ledger and its added-steps record committed as one plan: commit, `subject`; stopping at `here.stage`; returns `add-ledger-step.sh`'s exit code, nothing committed unless 0 (`verify_branch`'s `⟦branch-repair⟧`, `quality_step`'s `⟦quality-repair⟧`, #4760).
- `last_step(wt, n)`: the ledger's last step line.
- `insert_at_tick(step_run, anchor, texts, subject)`: `append_repair` ahead of the tick with the texts put after the step `anchor` names, nothing with no texts, a refusal a `Stop` with exit 2 (`caller_breaks`' rebuild steps, `diff_step`'s needed steps).
- `plan_commit_commands(path, subject)`: the `git add` and `git commit` argument tuples that commit the ledger at `path` and its added-steps record alone as `subject`, run in order by the caller under its own `checked` (`append_repair`, `insert_at_tick`, `preflight`, `diff_step`).
- `kind(line)`: a `FLAGS:` or `CANDIDATES:` value's class, its first word. `detail(line, last=False)`: what it names after its class, the text after the first `|` (the last with `last`).
- `leave_reject(wt, phase, reason)`: a REJECT left as verify-`phase`'s, `.tdd/verdict-<phase>.exit` holding 1 and `reason` in `.tdd/verify-<phase>.reason`.
- `copied_code(where, wt, n)`: `(code, stdout)` of `copied-code.sh` (`COPIED_CODE`), its exit 2 a `Stop` at `where`. `reject_copied(run, phase, where, copied)`: `copied` left as verify-`phase`'s REJECT with the half's rejected record, then a `Stop` at `where` with exit 1. The green and refactor halves share both.
- `verdict(wt)`: `(hash, flags)` from one read of `.tdd/verify-refactor.log`: its sha256 (`none` without one), the verdict a refactor-half file was settled after, and its `uncovered-spec` flags as `uncovered_spec=` values; every record naming `verdict_log=` takes both from it (#4029).

## green_half
- `run(n)`: green-half.sh's stage, which `seam-settle.sh green-half` runs through `fused.entry` to finish Green 3 from the wait record a revise.sh PASS re-saved with `revised` (#4551).
- `launch_verdict(where, ctx, settled)`: verdict-green's launch, the one set of `run-verdict.sh` arguments green-half.sh and `revise.sh`'s re-verify share (PRD 038.9 RVS13).
  Before the launch it calls `run_ahead` with the step's `StepRun`, the settled values and the branch base, which makes verify-green's fast run and, when `affected-suites.sh HEAD` prints test files, its changed run through `timed-test-run.sh` outside any leaf (#4860), their output in `.tdd/green-pre-run-fast.out`, `.tdd/green-pre-run-affected.out` and `.tdd/green-pre-run-changed.out`, so a green run is on record for the verifier's matching runs to reuse; no exit of theirs stops it. `changed_command` builds the changed run's argv from the line `run_line.run_lines` gives for the branch base, `<those paths>` replaced by the paths (space-joined in veri's own tree, shell-quoted elsewhere), and gives `None`, no changed run, when the base does not resolve or the repository declares no one-file command.
- `rerouted_cases(wt, step)`: the cases the step's reroute events name, once each, in journal order, each event's `case` split into its cases, for `revise.sh`'s tests-frozen exemptions.

## discard_passing
- `DISCARDED`: `.tdd/issue-%s-discarded`, the record of the test last discarded, its step's text first; `red-half.sh` reads it to finish the step after a resume, and `comment.sh retire` to name the test. An inserted `⟦early-code⟧` step leaves none, since the open step is not retired.

## red_half
- `refused(step)`: the step kinds of `REFUSED` a step is, whose Red is not red-half's (RH1), ⟦go-red⟧ by `ledger.is_go_red`, each stopping `run-step.sh` before any stage on `seam=none`.
- `launch_verdict(where, ctx, settled)`: verdict-red's launch, the one set of `run-verdict.sh` arguments red-half.sh, `revise.sh`'s re-verify and `reroute.sh`'s verify-red share (PRD 038.9 RVS13, PRD 038.10 RRT10).
- `launch_pin(where, ctx, settled, ids=None)`: verdict-pin's launch over `ids`, else the step's own Red case; red-half's plain `PASSES` and `revise.sh`'s re-verify share it.
- `plain(step)`: whether a step carries none of `⟦replaces-case⟧`, `⟦ci-repair⟧` and `⟦replacement⟧`; red-half's and `revise.sh`'s re-verify share it, only such a step's `PASSES` running `fails-at-base.sh`.
- `red_green_repair(step)`: whether a step is a `⟦branch-repair⟧` one; red-half's and `revise.sh`'s revised red share it, such a step's `PASSES` being a rejected Red.
- `green_follows(step, rejected)`: whether a revised red goes on to Green past verify-pin's PASS with the step's own test, never to the pin: a `⟦ci-repair⟧` step's, or one whose rejected record's values say `rerouted`; red-half's and `revise.sh`'s re-verify share it.
- `RED_REASON`: `.tdd/verify-red.reason`, a rejected Red's reason file; red-half's and `revise.sh`'s.
- `carry_pin_reason(wt)`: a red verify-pin REJECT's reason copied to `RED_REASON`; red-half's and `revise.sh`'s re-verify share it.
- `VERDICT_RED`: `verdict-red`, the verify-red leaf's name; red-half's and `reroute.sh`'s.
- `PASSES`, `HOLDS`: the `AGAINST_UNMODIFIED` values of an already-passing Red; red-half's, `revise.sh`'s and `reroute.sh`'s.
- `VERDICT_PIN`: `verdict-pin`, the wait on a verify-pin re-verify or stage verdict.
- `PIN_SKIPPED`: `skipped-pin`, the wait `revise.sh` saves for red-half past a switched-off pin re-verify, which red-half treats as verify-pin's PASS.
- `unadded_by_replacements(wt, n, ids)`: the `ids` naming a case that no commit of an earlier, done `⟦replacement⟧` step added; red-half's HOLDS report and `revise.sh`'s revised HOLDS share it.
- `STEP_START`: `.tdd/issue-%s-step-start`, the step and the HEAD develop-red launched on, written once the launch went out, so a refused one leaves it as it was (#5044). `step_start(wt, n, step)`: its sha when it names `step`, else empty: `revise.sh`'s holds-step.sh `<step-start-sha>` (PRD 044 D9).
- `covering(where, wt, line)`: the ids a `COVERING_TESTS:` line names, by `covering_tests.ids` over the paths `git ls-files` lists, a refused line a stop of stage `where` with exit 2; red-half's HOLDS report and `revise.sh`'s revised HOLDS share it (PRD 044.2).

## seam_contract
- `CONTRACTS`: per record-writing stage (`red-half`, `green-half`, `refactor-half`), the keys of its record the next stage reads that no committed fact holds (PRD 038.1 SC5). `READS`: per reading stage (`green-half`, `revise`, `reroute`, `refactor-half`, `step-close`), the stages whose records it reads, in order (`refactor-half`: `green-half`, then `red-half` for a Green `green-half.sh` did not finish).
- `table()`: the contracts as `script-help.sh seam-settle.sh` prints them.

## refactor_half
- `first_budget(wt)`: `refactor-budget.sh 0`'s exit, 0 or 3, and the budget it printed; any other exit is a `fused.Stop`.
- `launch_verdict(where, ctx, settled)`: launches verdict-refactor with the arguments `refactor-half.sh` and `revise.sh`'s re-verify share, stopping at `where`.

## reroute
- `NAME`: the owner of `reroute.sh`'s wait record, which `run_step` reads to tell a call that resumes it.
- `answered(wt, n)`: a verify-green REJECT a reroute answered: `.tdd/verdict-green.exit` and green-half's rejected record removed.
- `pending(wt, n, step)`: the reroute's wait record when it names `step`, else `None`, a record another step left removed.

## diff_step

- `launch_verdict(where, ctx, settled)`: verdict-diff's launch, stopping at `where`: the one set of `run-verdict.sh` arguments `diff-step.sh` and `revise_verdict`'s re-verify share.
- `reject_unjudged(step_run, reject)`: the check of an extra-code step on its leaf's report, which `diff_step` and `revise_checks` share, each passing its own `reject` callable, which is called as `reject(step_run, "verify", reason)` when a behaviour the step names does not have exactly one `NEEDED:` or `NOT_NEEDED:` line with a reason.
- `judged_text(step_run)`: the verifier's step text, an extra-code step's with its leaf's `NEEDED:` and `NOT_NEEDED:` lines; `revise_checks` hands a revised extra-code step's to the re-verify.

## assertion_change
- `diff_names(wt, base, *flags)`: the paths `git diff --name-only` names for the commits since `base`, one per line, one git quoted unquoted.
- `committed_since(n, wt, base)`: the paths a commit since `base` changed, the run's own records aside; `diff_step` and `removal_proof` share it.
- `changed_assertions(wt, base)`: whether the commits since `base` changed an assertion statement or a case in the test files they touch.
- `changed_cases(wt, base)`: whether the test files the commits since `base` touch, taken together, hold other cases, by name and body.

## caller_breaks
- `start(step_run, reject)`: starts `break-check.sh` through `detach-command.sh start caller-breaks` over the `CALLER_BREAK: <file> | <old> | <new>` rows of a ⟦retire-pins⟧ step's develop-diff report, with the test files `affected-suites.sh` prints for the migrate step's own commits and, after `--`, the command: `green_half.changed_command`'s run over those files, then the preflight's fast command, in one `sh -c` line that goes on to the fast command also when that run's output holds the line `run_line.NO_RESULT`, no path having had a runner (the fast command alone when there is no such argv naming one of them, as with no command for one test file declared), a `\|` of `<old>` and `<new>` read as `surround_mutants.as_in_file` reads it; False, starting nothing, with no row. Before that it calls `reject(step_run, "verify", reason)`, the reason listing the rows, when a row cannot be applied (it lacks one of the three fields, or `break_check.applies` refuses it), and, the reason listing the files, when a file that owes a row has neither a break nor a `CALLER_BREAK: <file> | none` line: a file owes one when the migrate step's own commits changed it, it is at the branch base and at `HEAD`, and it is neither a test file nor under `.tdd/`; a Markdown file (`*.md`) the migrate step changed owes no `CALLER_BREAK:` line.
- `await_answers(step_run, record)`: waits on the run through `detach-command.sh wait`, then, when every row is answered and some are `unpinned`, on one second run of those rows over the test files of the tree that name a row's caller as a whole word (`stem_walk`) and were not among the first run's (none with no such file), raising `fused.Waiting` with the wait `record` kept while either answers 3; prints each row answered `unchecked` and raises `fused.Stop` with exit 2 unless every row was answered; `diff_step` and `revise_checks` share it.
- `append_rebuilds(step_run)`: once the step's verdict has passed, adds after it, per row of its last leaf's report answered `unpinned`, or `unchecked` by a second check, a `⟦diff-checked⟧` step that applies the break (saying the behaviour is missing until the next step restores it) and a `⟦replacement⟧` step that builds the old behaviour again, in one plan: commit, so every pin is deleted and no use nobody notices goes untested; nothing with no such row.
- Constants: `LOOK`, `caller-breaks`: the detached run's name and the wait record's `at`. `DIFF_REASON`, `.tdd/verify-diff.reason`: a ⟦diff-checked⟧ step's REJECT reason file (`diff_step`, `revise` and `revise_checks` use it).

## retire_pins
- `start_checks(step_run, reject)`: the checks of a ⟦retire-pins⟧ step on its leaf's report, which `diff_step` and `revise_checks` share, each passing its own `reject`: calls `reject(step_run, "verify", reason)` when the step's commits since its step base left a case or test file the Surround steps after the last ticked `⟦retire-pins⟧` step added, or removed any other case: every pin is deleted, since a pin is a test written after its code; then returns `caller_breaks.start`'s answer (a break nobody notices is run once more against the test files naming the caller not run yet, and each one still unnoticed adds two steps).

## revise
- `NAME`: the owner of `revise.sh`'s wait record, which `run_step` reads to tell a call that resumes it.
- `spent(wt, step, phase)`: the revise attempts already spent on `phase` in the open step.

## revise_verdict
- `NAME`: the owner of `revise.sh`'s wait record. `SPEC`: the run's spec path, `%s` for the issue. `SKIPPED`: the answer of a re-verify the run switched off. `STAGES`: the stage script of each phase.
- `read(wt, path)`: a file under the worktree, as text.
- `verify(ctx, settled, as_phase=None, ids=None)`: the re-verify launched, or `SKIPPED`; `as_phase` `pin` verifies `ids` as a pin.
- `recorded(ctx, at)`: a revised red's PASS recorded, with no `tests-frozen.sh record` past a `verdict-pin`, or its recorded skip, that no Green follows; `False` when `tests-frozen.sh record` refuses it, `True` for every other phase.
- `wrote_no_test(values)`: the step's own Red reported HOLDS, so it names no test path.
- `rerouted_red(wt, n, step)`: red-half's rejected record when `reroute.sh` left it for a rerouted case, else `None`.
- `finish(ctx, at)`: a PASS's comment, and the phase stage's wait record re-saved at `at`.

## pr_finish
- `close(wt, n, url)`: the run's record closed for PR `url` before it is readied: the `⟦full-suite⟧` ticks (under `ci`, or under `local` after a green last full run), the `metrics-cut` mark (never `done`, which `pr-finish.sh` writes once CI's first wait is green), the metrics commit, the tree check and the push; `metrics.sh`'s exit code. `LEDGER`, `METRICS`: the ledger and metrics paths, `%s` for the issue.
- `pr_url(wt)`: the PR url read as `DRAFT-PR.md` sub-step 2 reads it, an empty answer a stop with exit 2. `stacked(name, wt, n)`: the run is stacked (`.tdd/issue-<n>-base`), named on stderr.
- `answered(where, ...)`: a git call whose failure is a stop with exit 2 (no answer). `gh_answered(where, ..., wt)`: a gh call whose failure is a stop with exit 2. `dirty(where, wt, left=())`: the changed paths but `left`, a failing `git status` exit 2.

## metrics
- `publish(target, journal)`: writes the `metrics.sh --json` object of `journal`, a `metrics_fold.Journal`, to `target`, renamed into place from a temporary file beside it. `event` calls it with a `Journal` for the published metrics file.
- `Journal`: re-exported from `metrics_fold`, which `event` builds for `publish`.
- `rendered(issue)`: `(code, report, stderr)` of the markdown report of the working directory's run.
- `priced_turns`: re-exported from `metrics_pricing`, which `session_cost` imports from here.

## metrics_pricing
- `usage_dollars(usage, prices)`: the dollars one turn's `usage` costs at `prices`; `metrics_sessions` prices each turn with it.
- `priced_turns(rows, since=None, until=None)`: `(turns, cache_read, dollars)` of a transcript's rows that carry usage, each message `id` counted once, a stamped row outside `since`..`until` left out; what `metrics_fold.session_spend` and `session_cost` price with.

## metrics_print
- `layout(f)`, `outcome(f)`: a `Fold` laid out as the markdown report's lines, and the run's outcome line; `metrics` re-exports them.
- `rework_figures(f)`: the figures of the `Rework:` line by key, in its order; `metrics` gives them as the JSON `rework`.
- `COUNTS`, `STEP_COUNTS`, `TIMES`, `WALL`, `API`, `COSTS`, `COST_COLUMNS`, `PHASE_COLUMNS`, `LAUNCH_COLUMNS`, `LOST_COLUMNS`, `FIRST_TURN`, `MARK_COLUMNS`: the report's columns, as `(heading, key)` pairs or keys; `metrics`, `metrics_tally` and `metrics_attempts` tally under them.
- `REWORK_COST`, `REWORK_WALL`, `WASTE_COST`, `WASTE_WALL`, `MONEY`, `KIND`, `LEAVES`, `UNKNOWN`, `NOT_APPLICABLE`: the rework and waste keys, the dollar columns and the table's words; `metrics`, `metrics_tally` and `metrics_attempts` read them.
- `BUDGETS`, `UNBUDGETED_PHASES`, `CROSSED`, `SPLIT`, `CELL_MARKS`, `STAGE_HEADINGS`: the budget table's rows, its phases without a budget, its cell marks and the stage table's headings; `metrics` re-exports them.

## metrics_table
- `row(cells)`, `heading_block(heading)`, `table_head(heading, key_column, columns, aligns)`: a markdown table's row, heading and head; `metrics_print` and `metrics_print_conductor` print with them.
- `UNKNOWN`, `RIGHT`: the word for a figure not known, and a right-aligned column's rule; `metrics_print` and `metrics_print_conductor` import them.

## metrics_runs
- `RUN_ENDINGS`, `CUT`, `cut_as_done(marks)`: the journal's run endings, the `metrics-cut` event and the journal with a standing cut read as `done`; `metrics` re-exports them.
- `runs_of(marks)`, `stages_of(marks)`, `STAGE_ENDS`, `STAGE_KEYS`: the journal split into runs and into stages; `metrics_fold.fold` and `metrics_print` read them.
- `reworded(marks)`: the journal with `step-reworded` lines applied, and the former texts.
- `reject_outcome(reject, later)`, `reject_outcomes(marks)`, `REJECT_OUTCOMES`, `rejects_json(outcomes, wanted)`: what each REJECT verdict led to, and its counts.
- `span(start, end)`, `whole(text)`: seconds between two readings and a whole-number mark value, both None when unknown; `metrics_fold` uses `span` and `metrics` uses `whole`.
- `codebase_health(marks)`: the figures of the last `codebase-health` event, or None with no such event; `metrics` and `metrics_print` use it.

## metrics_tally
- `Tally(models, clocked)`, `reading(mark, clock, clocked)`: the running tally that takes each mark of the journal, and a mark's `clock` reading or None; `metrics_fold` uses them.
- `UNNAMED`, `ROLES`, `STEP_COLUMNS`, `FIRST_TRY_KEYS`, `SWITCHED_OFF_EVENTS`: the key of a leaf with no name, and the tally's roles, columns, first-try keys and switched-off events; `metrics` re-exports them.

## metrics_call_kinds
- `NEXT`, `OTHER`: two of the three kinds of call, which `metrics_fold` sorts the turns with; the constant `READ` holds the third, which only this module uses.
- `call_kind(block)`: the kind, `next`, `read` or `other`, of a turn making only calls like this `tool_use` block.
- `printed_status(command, output)`: None when `command` echoes no `$?`; else the code ending `output` when the echo ends `command`, or "".
- `INPUT_KEY`, `COMMAND_KEY`: a `tool_use` block's input key and its command key; `metrics_sessions` reads calls with them.

## metrics_verdicts
- `Verdicts`, `RefactorPasses`: the tally's verdict and refactor-pass bookkeeping; `metrics_tally` holds one of each.
- `FIRST_TRY_KEYS`: the keys of a phase's first-try figures; `metrics_tally` and `metrics_verdict_figures` import it.

## metrics_sessions
- `conductor_sessions(issue, path)`: `(sessions, turn_rows)` read off the conductor's stream log beside `path`.
- `read_conductor(issue, beside, roots, tally)`: the conductor's `Fold` fields; `metrics_fold.fold` calls it.
- `ConductorLog`: the sessions and turns of a conductor's stream; `conductor_launch` prices a relayed turn with it.
- `COST_KEY`, `DOLLARS`, `COMMENT_FAMILIES`: the cost key, the dollars column and the comment families `metrics` and `comment` read.
- `DOLLAR_FIGURE`, `UNPRICED`: the format of a dollar figure and the word shown in place of one; `metrics_print` and `metrics_print_conductor` print with them.

## role_state
- `state_path(tree, role, lane=None)`: `.tdd/role-<role>[-<lane>].state` under `tree`.
- `read_lines(role, lane=None)`: the role's state lines in the main tree, `None` when missing.
- `State(lines)`: the grammar of the state file. `fields()` (every `key=value` line as a dict), `field(name)` (last `name=` value, `None`), `values(name)` (every `name=` value, in file order), `items(*kinds)` (raw item lines), `last_n()`, `timed_ns()` (`(value, expiry)` pairs), `override_numbers()`. A bad line raises `Malformed(kind, line)` (`kind` one of `n-missing`, `n`, `timed-n`, `override`); each caller words it.
- `run_verbs(argv, after_set_n=None)`, `USAGE`: role-state.sh's verbs and its usage line; after a written `set n`, it prints the line `after_set_n(path, n)` returns (role_state_cli's lane budget line).
- `STAMP`: the strftime format of the state file's stamps; reset_cost writes a restart's time in it.
- `AUTO_N`: the `n` value `auto`; `last_n()` returns it as is, and dispatch and role_state_cli branch on it.
- `item_line(lines, kind, text, stamp)`: the `<kind> <id> <stamp> <text>` line the next item of `lines` takes, its id one above every item's; dispatch's N lowering adds its `veri (load)` message with it.
- `replace(path, text)`: writes `path` whole with `text`; dispatch_live's `write_role_state` rewrites the lane's state file through it.

## watch_runs
- `live_conductors()`: the issues whose conductor is live, running per status, starting or pid-filed; dispatch's slot count and role_state_cli's lane need read it.
- `solvable_issues()`: the solvable issues not running, as `solvable-issues.sh --not-running` lists them, selected in this process; a failed read raises `QueueUnreadable`, whose `kind` is `github.refusal_kind` of its stderr.
- `wait()`: one poll interval's sleep.

## plan_publish
- `gh(where, *args, wt)`: one bounded, redacted `gh` call printed as an inner call, raising `Stop` at `where` on any exit but 0; its stdout otherwise.

## preflight_baseline
- `Launch`: what one preflight hands its baseline. `Settled`: what a passed baseline settles for preflight's printed lines.
- `baseline_suite(launch, saved, got)`: the fast tier then the full tier; 0 with `got` filled once both passed, else the exit code preflight stops with (3: still waiting). `finish(n, wt, settled)`: writes and prints preflight's settled lines.
- `push_workflow_name(wt)`: the one workflow triggered on `push`, as `gh run list --workflow` names it; None when none or more than one is.

## preflight_support
- `SCRIPTS`: the scripts directory. `script(name)`: the path of `<name>` in it. `run_script(name, *args, cwd, env)`: one process, `(code, stdout, stderr)`. `label(name, *args)`: the call as printed. `call(name, *args, cwd, env)`: `run_script` printed as an inner call with its exit code. `checked(step, name, *args, ok, **kw)`: `call`'s stdout, raising `Stop(step, what, code)` on an exit not in `ok`.
- `detached(name, cmd, job, started)`, `wait_on(name, wt, env, alone)`: a command started through `detach-command.sh` and waited on; the wait's exit code. `job` is a `Job(wt, env, alone)`. `detached` calls `started()` between the two.
- `issue_body(n, wt)`: a temporary file holding the issue's body.
- `CARRIED`: what one run of `preflight` settles for the rest of it. `save_pending(wt, n, *fields)`, `load_pending(wt, n)`: the wait record preflight exits 3 on, written once a suite is started and before the wait on it, so a call killed while waiting is picked up by the next one; `drop_pending(wt, n)` removes it when a waited test-change verdict is settled, or the baseline ends or stops. `carried_lines()`: its `stray=` and `rebased_from=` lines. `stopped(step, what, code)`: prints them and `stopped at <step> <what>`, returning `code`.
- `leased_push(wt, pre)`: publish a resume rebase that moved the branch, from a clean tree.

## preflight_test_change
- `RefusedRerecord(n, wt, what, code, cases)`: a refused `rerecord-rebased`. `refused_cases(wt, ledger, refused)`, `without_put_back(wt, ledger, cases)`: the cases to judge. `launch_test_change(refused)`, `settle_test_change(refused)`: the verdict's launch and settlement.
- `follow_reject(n, wt, cases, where, stop, run, judge)`: what follows a REJECT, for `settle_test_change` and `resume_rebase`: it takes the cases the reason names (`named_cases(reason, cases)` in this module), bails through `bail_if_put_back_before(refused)` on a second REJECT, commits the put-back step through `add_puts_back(n, wt, cases, run)` and its git calls through `run`, then calls `judge(unnamed)` over any case not named. A stop is raised as `stop` at `where`.
- `recorded_base(n, wt, main)`, `ledger_path(n)`, `SET_UP_STEP`, `REBASED_FROM`: what `preflight` shares with the judgement.

## run_start
- `preflight_file(n)`: the settled file `preflight.sh` wrote for issue `<n>`, under its worktree when called from the main tree, else under this directory's `.tdd/`.

## conductor_common
- `pid_file_path(issue)`, `record_path(issue)`, `released_path(issue)`: the run's pid file, skill-commit record and release mark.
- `is_registered_worktree(issue)`: whether the run's directory is a git worktree of its own.
- `git(base, *args, **kwargs)`, `git_argv(base, *args)`: git run in `<base>`, and its argument list.

## conductor_launch
- `launch(base, issue, commit, handover=NO_HANDOVER)`: the conductor's launch from `<base>` and what follows its exit.
- `Handover(claim, exports)`: the launch's claim on the issue and the settings it exports to the conductor; `conductor_pin` and `run_conductor` build one.
- `pinned_tmpdir()`, `restore_carried_timeout(issue)`: the pinned temporary directory, and the restoring of the carried timeout pin.
- `BASELINE_TMPDIR`: the name of the setting holding the baseline's temporary directory; `preflight` reads it.

## skill_pin
- `pin_mode(record, released)`, `skill_snapshot(base, head_rev, record, mode)`: which skill commit the launch pins, answered as a `Snapshot` tuple. Over a readable record only `VERI_NEW_SKILL=0` answers `resume`, keeping the recorded commit; anything else re-pins. `run_conductor` also keeps a recorded commit the clone holds while git cannot reach origin, with one stderr line, and `restart_conductor` relaunches with `VERI_NEW_SKILL=0`.
- `carried_pin(issue)`, `carried_record(issue, name)`, `adopt_carried_pin(issue, target, carried, restore_timeout)`: the pin and records origin carries for a run, and their adoption: an accepted carried pin is held only under `VERI_NEW_SKILL=0` or while git cannot reach origin, else the launch takes the newest skill, the carried timeout restored either way.
- `snapshot_change(snapshot, issue, extracted)`, `keep_pinned_scripts(snapshot, worktree, registered)`: the path changed in a run's snapshot, and the keeping of its pinned scripts.
- `NEW_SKILL`: the name of the setting that says whether a launch takes the newest skill; `run_conductor` reads it.
- `FIRST`: the pin mode of a launch with no record; `run_conductor` reads it.
- `RESUME`: the pin mode that keeps the recorded commit; `run_conductor` reads it.
- `PinTarget(base, head_rev, record, git_down)`: the clone, the revision and the record `adopt_carried_pin` judges a carried pin against, and whether git cannot reach origin.

## decision_log
- `read(main)`: the records of `<main>`'s decision log, oldest first, `[]` when the file is missing; raises `Malformed` for a line that is not a decision record and `Unreadable` for a log that cannot be read.
- `epoch(record)`: a record's `at` as epoch seconds.
- `Malformed`, `Unreadable`: the two refusals `read` raises.

## status_stack
The stack and Waiting readers behind `status.sh --report`.
- `ISO_UTC`: the `strptime` format of a UTC stamp ending in `Z`.
- `stack_figures`, `stack_lines`, `stack_span`, `waiting_lines`: the report's stack and Waiting readers.

## status_snapshot
- `snapshot_line()`: the report cache's status line.
- `status_last_path()`, `status_last_time()`: the last-status file's path and time.
- `opted_in_issues()`: `(label, issues, opted in)` from the snapshot: `VERI_LABEL`, every issue, and the open ones carrying the label; `OSError` when there is no snapshot. `queue_counts()`: the report's lines under the snapshot line: the opted-in count, its change since the last report, the ETA, and each open blocker; empty with no snapshot.
- `printed_field(text)`: `text` as a log line prints it, bounded.
- `unjournaled_notes()`, `refresh_if_stale()`, `zone_line()`: the unjournaled-notes, refresh and time-zone readers `status` renders.

## status
- `json_document(scope=None, read_states=True)`: `(exit code, --json document)`.

## dispatch_reads
- `bind(namespace)`: hands the module dispatch.py's module namespace, the first binder winning, so a copy of dispatch.py a test loads from its file never takes the lookups. `via(name)`: `<name>` as that namespace holds it now, a test's patch included; dispatch_live's `World` looks every helper up through it.
- `comment_bodies(issue)`, `last_comment(issue)`, `exit_line(issue)`: an issue's trusted comment bodies, the last one, and the `done`/`bail`/`silent-exit` line its closing comment makes. `RateLimitPersists`: a read still rate-limited after `VERI_GH_REFUSAL_RETRIES` waits.
- `target_repo()`, `owner_repo(pr_url)`, `PR_URL`, `queued_merges()`, `pr_state(pr_url)`, `issue_states(issues)`: the queued merges of this clone for the target repo and the states of PRs and issues.
- `answered(what, read, *args, **kwargs)`, `transient(detail)`, `TRANSIENT_RETRY_BOUND`: a gh read whose no-answer is an unreadable queue naming `what`, a transient refusal retried at most the bound.
- `overlap_poll()`, `issue_paths(issue)`, `parked_issues()`, `head_issue(head_ref)`, `run_prs()`, `run_pr_paths()`, `overlap(issue, changed)`, `launchable(issue, changed, reported, world=None)`: the overlap between an issue's named paths and the open run draft PRs' diffs.
- `say(text)`, `parse_args(argv)`, `prioritize(free, lines)`: a line written to stdout and flushed, the `--target <n>` argument (None when it or a tunable is malformed), and the free issues with the role state's named overrides moved first.
