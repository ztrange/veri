---
name: vfile
description: >-
  File a bug, a refactor or a feature the way veri reads it, as a labelled GitHub issue on the
  repo it was invoked in. Invoke as `/vfile [bug|refactor|feature] [<one line>]`. Replaces `tdd-fix` and
  `tdd-candidates`.
---

# vfile — file a bug, a refactor or a feature the way veri reads it

Obeys `operator/PRINCIPLES.md` under the veri clone root (`git -C <base dir> rev-parse --show-toplevel`); read it first.

You file **one** issue, on the repository this session was invoked in, of one kind: a bug, a
refactor or a feature; a draft over the criteria cap is filed as a chain of them (*The issue body*). You write no fix and run no tests yourself.

## Inputs

Invoked as `/vfile [bug|refactor|feature] [<one line>]`. Both parts are optional. The one line
is the human's own account, and the Intake reads it.

**The kind.** When `$ARGUMENTS` starts with `bug`, `refactor` or `feature`, that word is the
kind and wins, whatever the rest of the line suggests. Otherwise **infer the kind from the
line**: a defect in behaviour that exists is a bug, a change to the code's shape alone is a
refactor, new behaviour is a feature. When the line does not settle it (no line, or one that
reads as more than one kind), **ask for the kind** as one numbered question in the one Intake
message that carries the other gaps; never guess, since a wrong kind files the wrong body
shape. That message's other gaps are those the Intake below finds for each kind the line
could still be.

## Intake

**For a `bug`**, a filed issue needs four things: **happened**, **expected**, **steps** to
reproduce, and the **environment** that matters. Read the line against those four and **ask
only for what the line left out** among them — never for what it already answered, never for
more detail than a reader would need. Ask in one short message carrying every gap, numbered.
If the line answers all four, ask nothing and say so. A gap left unanswered is written
`unknown`, not chased.

**For a `refactor`**, the line names the code whose shape should change; ask only for what is
missing to state the structural predicates below.

**For a `feature`**, a filed issue needs three things: the **problem**, the **behaviour
wanted** and **what done looks like**. Read the line against those three and **ask only for
what the line left out** among them, in one short message carrying every gap, numbered. If the
line answers all three, ask nothing and say so. A gap left unanswered is written `unknown`,
not chased.

## The title

Every issue you file, whatever its kind, has a title a person who has not read the body
understands:

- It says **what goes wrong** (a bug), **what the reader gets** (a feature) or **what becomes
  simpler** (a refactor), in plain words, as one idea. The cause goes in the body.
- It is about 60 characters and **never over 70**, a `PRD <nnn>.<k>: ` prefix included.
- It names **no file, script, function, exit code, label or ledger mark**. The body names the
  cause and the file instead, since the duplicate search reads them there. "Run", "step", "bail"
  and a tool's name (Playwright) are fine.
- It can be told apart from every other open issue's title.

For example, "Small edits run many unrelated tests", not "affected-suites.sh selects other
packages' tests that only share the changed file's name". A title a script matches keeps its form:
the `PRD <nnn>: ` and `PRD <nnn>.<k>: ` prefixes, with the rule applied to the words after them.

## The issue body

Headings, in this order, and nothing else at that level: for a bug, `## What happened`,
`## Expected`, `## Steps to reproduce`, `## Environment`; for a refactor or a feature, `## Problem`
(and the goal); then in both `## Acceptance criteria` and `## Blocked by`. `capture-spec.sh`
reads the plan out of these headings. A draft's body has its own (*Draft mode*).

- **`Caused by:`.** A bug whose fault an earlier issue's change brought in has the line
  **`Caused by: #<n>`** under `## What happened`, `<n>` being **that issue, not its pull
  request**. Find it from the history of the faulty lines (`git blame`, `git log`) and the issue
  their commit names. **Leave the line out** when the cause is not known, when that change only
  moved the lines, or when the cause is in another repository; **never guess it**. An issue split
  from a run's list of veri defects follows the same rule.
- **Acceptance criteria.** For a bug, **before writing its criteria, look for an existing rule**
  (a `REQUIREMENTS.md` row, a refusal or guard in code, or a sentence of a skill's prose) whose
  **deletion, or merge into another rule, fixes the bug**. When such a rule exists, write the
  bug's criteria **for that deletion or merge**, each such criterion naming the rule **by its file
  and its row ID or line**. When no rule's deletion or merge fixes the bug, the body **says in one
  line why, under `## Expected`**. In either case: one checkbox per manifestation, the reproduction
  failing on the current code and passing after the fix. For a refactor: **structural predicates**,
  statements about the code's shape that are true or false of the tree (such as "no module
  outside `billing/` imports `billing/internal`"), each with a runnable check where one exists.
  A refactor with no checkable predicate is not filed; say why. For a feature: **each
  criterion is one behaviour, pinned by a case** (a test that fails until the behaviour exists).
- **At most four acceptance criteria per issue.** The cap applies **at filing only**: a run never
  refuses, splits or parks an issue for its criteria count, and an issue filed before the cap is
  left as it is (ADR-0041). A sweep's covering and go-red criteria count toward the cap like any
  other. An issue labelled **`legacy` is exempt**, since the number of behaviours in the code it
  replaces is not the filer's to choose.
- **A draft over the cap is filed as a chain.** The first issue is the **thinnest end-to-end path**
  through the behaviour, its criteria chosen by you, none prescribed; each later issue names the
  one before it under `## Blocked by`, and the chain is filed in that order.
- **There is no escape hatch.** A skeleton that needs more than four criteria is a sign the
  criteria name components, not outside behaviours: re-slice it, never file it over the cap.
- **A sweep** (the same fix at N sites) has **one covering criterion** plus **its guard's
  go-red criterion** (the guard, broken on purpose, goes red), not one criterion per site. The
  sites are **listed under `## Problem`**. This bounds criteria, not size: sites that group into
  changes useful on their own are filed as one sweep per group, whatever the extra runs cost (P16).
  A sweep whose one change breaks every site at once (a rename, a retyped shared symbol), so that
  no group of sites lands green alone, is filed as its **expand** issue (the new form added beside
  the old). The report names as follow-ups **one migrate issue per group of sites**, each blocked
  by the expand, and **a contract issue** removing the old form, blocked by every migrate issue.
- **`## Blocked by`** holds only blocker lines (`#N` of an issue that must land first) or
  the literal `None.`. veri reads every `#N` there as a blocker, so a related issue goes
  elsewhere in the body, never here.
- **`## Requirements`.** An issue that changes graded prose (a skill's `SKILL.md`, say) carries
  a `## Requirements` section, placed after `## Blocked by`. Each unit sits under a
  **`### <path>` heading** (the bare path), or `### <path> (new)` only for a file that does not
  exist yet; a `##` heading is not read as a unit. For example: `### skills/vfile/SKILL.md`.
  An issue editing prose in a section that is its own heading unit (a `REQUIREMENTS.md` claims
  it with a `## <file>#<heading>` heading) puts that section's rows under **`### <file>#<heading>`**,
  never under the whole-file `### <file>`, for example `### skills/tdd/SKILL.md#Inputs`.
  Each unit's rows sit under the table header **`| ID | Requirement | Why |`** followed by
  **`|---|---|---|`**; any other header (such as `Rationale`) is refused by
  `skill-edit-step.sh` (exit 2).
  A row that amends an existing row writes its ID cell as **`<ID><reword>`** (for example
  `SC85<reword>`) with its **full new text**. A row new to the unit uses **`<prefix><next>`** (for
  example `SC<next>`) and **never a concrete ID**, since another run can take a concrete ID before
  this issue's run starts. A **bare ID that already exists with
  different text** is refused by `skill-edit-step.sh` (exit 2), so never write one. A new row
  whose **Requirement and Why cells** the unit's own section already holds, **under any ID**, is
  **not appended again**; the compare reads **that unit's own section only**, not other units.
- **A criterion that changes graded prose** (a unit some `REQUIREMENTS.md` has a `## <path>`
  heading for) says it is **graded by the issue's `## Requirements` rows**, and **never asks for
  a case pinning the prose's wording**. This overrides "pinned by a case" above for such a
  criterion. A mechanical fact the prose names (a script exists, a heading a parser reads) may
  still be pinned by a case.
- **`Test command:`** appears **once, on the last line** of the body, naming the command that
  runs the repo's tests; nothing follows it.

## Draft mode

The draft mode is for a sub-PRD not yet fully defined. A draft is **titled as any child**
(`PRD <nnn>.<k>: …`, with no title marker), labelled **`draft`** and **`filed-by:<lane>`**, and
**never opted in**. Create the `draft` label with `gh label create draft` if the repo lacks it.

Its body has these headings, in this order, and nothing else at that level:

- `## Not ready`: what keeps it from being filed in full;
- `## Outline`;
- `## Blocked by`.

The parent rule (*Parent*) applies to a draft as to any issue.

**Before filing any child titled `PRD <nnn>.<k>: …`**, read, on the default branch, that
sub-PRD's section and the sub-PRD table in its spec (the `PRD <nnn>: …` issue points at it).
When either says the sub-PRD depends on or waits on something not yet done (a measurement to be
read, an open decision, a sibling not landed, rows on an unmerged PR), **file it in draft mode**
and name that thing under `## Not ready`. This holds **whoever invoked you and whatever the line
asked**. A sub-PRD you cannot find in a spec is filed as a draft whose `## Not ready` says so.

## Before filing

1. **Duplicates and related issues.** Search the repo's issues over REST (`gh api --paginate repos/{owner}/{repo}/issues`,
   or `gh api search/issues` for a query; never a capped listing) for a duplicate and for related ones. A duplicate is not filed again;
   report it instead. Name any **follow-ups** the issue leaves for later.
   **A duplicate bug is a bug hit again**, so before reporting it, on the existing issue: post one
   comment, `Hit again: run #<n> (lane `<lane>`)` (or `Hit again: reported by the human` outside a
   run, `<lane>` as in `filed-by:<lane>`), adding what this occurrence showed only where it differs
   from the body; and add `priority`, taking `low-risk` off, since a bug that recurs costs on every
   occurrence — save a veri defect the run recovered from, which gets no `priority` (*Veri
   defects*). Both go on whatever lane holds it, and change nothing else on it but the
   `foreign-repo` label a veri defect from a run in a repo other than veri's gets under
   `### Veri defects`.
2. **Check the inputs.** Check that **every input a criterion names exists** (file, script,
   command, label), and that **the criterion's literal rule meets its goal**: read as written,
   passing it must really achieve what the issue is for.
3. **An open PRD that rebuilds the bug's module** (a bug only). Check whether an open PRD's
   plan rebuilds the module the bug is in. When one does, **add the bug to that PRD as a case
   the PRD must cover and file no issue**; report the PRD's url instead.

All three checks are raw reads, so hand each to a subagent (P6). **Every subagent brief you write**
— the duplicate search, the input check and the PRD check alike — asks for a **return of at most 10 lines**,
and says that **all writes stay in the project repo, and a fix belonging elsewhere is
reported, not made** (P11).

4. **Preflight the `## Requirements` rows** (an issue with a `## Requirements` section only).
   Write the body to a file and run `requirements-preflight.sh <body-file>` **before**
   filing it over REST (`gh api repos/{owner}/{repo}/issues`); file only on exit 0. On exit 2, fix **every row the stderr names**: a new
   row's ID cell is rewritten to `<prefix><next>`, and a row amending a held ID is written `<ID><reword>` with its full new text. Then
   re-run the check.
5. **Count the criteria** (every issue but a `legacy` one). `$S` is `skills/tdd/scripts/`, reached
   from this skill's base directory as `../tdd/scripts/`. Write the drafted body to a file and pass
   it to `$S/count-criteria.sh <body-file>` **before** the filing call
   (`gh api repos/{owner}/{repo}/issues`). Exit 1 means more than four criteria: re-slice the draft
   (*The issue body*) and count each slice again. **Nothing is filed until it exits 0.**

## Labels

Every label that applies is set **by default**; a label is left off **only when the human said
not to set it**. The target repo's CLAUDE.md names the label set; read each name from it, and
fall back to the names below only where it names none.

- `bug` on a bug (create it with `gh label create bug` if the repo lacks it); none of the kind
  label on a refactor or a feature beyond what the repo uses.
- **The opt-in label** (`ready-for-agent`, narrowed to `ready-for-agent:<scope>` if a scope was
  named) is added to every issue filed, unless the human said not to opt it in; a draft
  (*Draft mode*) and the veri-defects issue below never get it. A scope is named
  by the human, or by the `vdev` session invoking you: it names its lane when a
  run in that lane turned up the bug, and the issue is filed into that lane.
- **A bug's cost label**, by what the bug costs each time it occurs: a repeat cost (money, time
  or tokens on every occurrence) gets the label for issues taken ahead of the rest (`priority`);
  no repeat cost and small harm gets the label for bugs that wait their number's turn
  (`low-risk`); any other bug gets neither. A repeat-cost bug never gets `low-risk`. A veri
  defect gets `priority` only as *Veri defects* says: when it caused a bail.

- **The filer's lane** (`filed-by:<lane>`) is set on every issue filed, the *Veri defects* issue included, and is
  never left off: `<lane>` is the lane of the session that invoked you — the lane word its
  `/vdev` was started with, `main` when it had none — or `human` when the human
  invoked you outside any such session. Create it with `gh label create` if the repo lacks it.
  Unlike the opt-in label, which unlabelling replaces with `taken:<lane>` and grooming may move
  to another lane, it never changes after filing, so `label:filed-by:<lane>` always finds what
  a lane filed.

File over REST: `gh api repos/{owner}/{repo}/issues -f title=… -F body=@<file>`, adding each label
with `-f 'labels[]=<name>'`.

### Veri defects

Every defect in veri that one run turns up, whatever the project repo (veri's own included), is
filed by this procedure and **no other way**; the kinds above never carry one.

1. **Where.** On **veri's own repository**, resolved from the clone this skill was installed
   from: `git -C <base dir> remote get-url origin`. Never on the project repo, unless that is
   veri's.
2. **Search first.** Search veri's **open** issues over REST (as in *Before filing*) for each
   defect's **cause and veri file**. A defect whose cause and veri file match an open issue gets
   **a comment there with the new evidence** (the body items below this occurrence adds), not a
   new issue; that issue takes `priority` only by step 5's rule.
3. **One issue for the run.** The defects left are filed as **one issue for that run**, listing
   each defect; grooming splits it into issues of its own. For each defect the body holds:
   - the skill commit the run was pinned to (`.tdd/issue-<n>-skill-commit`);
   - the bail cause and `stop-reason.sh`'s output;
   - the phase and leaf that failed, with **at most 20 lines** of its output;
   - the veri file at fault, where known;
   - what happened, and what was expected;
   - the command that reproduces it.

   Evidence that is missing is written `unknown`.
4. **The project repo stays private.** When the project repo is not veri's, the body **names it
   only when it is public**, and **quotes no file of the project repo**: only veri's own files
   and veri's output.
5. **Labels.** `bug` and `candidate`, and **never opted in** (no `ready-for-agent`; grooming
   decides that), plus `filed-by:<lane>` as on any issue. It also gets **`priority` only when the
   defect caused a bail**; a defect the run recovered from cost no run and is not `priority`.
6. **A run in another repo.** When the run's project repo is not veri's own, these issues on
   veri's repository also get the label **`foreign-repo`**:
   - the issue filed for the run;
   - the open issue a matching defect's evidence comment goes to (step 2);
   - the open issue a duplicate's `Hit again:` comment goes to (*Before filing*).

   Create it with `gh label create foreign-repo` if veri's repo lacks it. The label names no
   repo, so step 4 still holds.

## Parent

After filing, set the GitHub parent through the sub-issues API
(`gh api repos/<owner>/<repo>/issues/<parent>/sub_issues -X POST -F sub_issue_id=<id of the new issue>`,
the id being the issue's REST `id`, not its number):

- An issue titled `PRD <nnn>.<k>: …` goes under the **open** issue titled `PRD <nnn>: …`.
- An issue the human names as a follow-up of another issue goes under that issue.

When no parent is found, the issue is still filed; the report says it has no parent and why.

## Report

Report the **url** of the issue (of each issue of a chain, in filing order), **its kind** (and, when the kind was inferred from the line
rather than given, that it was inferred), **its parent** (or that it has none, and why), and **whether it is now solvable** (open, opted in, unblocked,
unclaimed); if it is not, say which condition is missing. For a draft, name it a **draft** and
say it is **not solvable because it carries no opt-in label**. Do not start the run.
