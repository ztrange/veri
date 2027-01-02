---
name: vgroom
description: >-
  Grooms the issue queue: triages issues, labels them, closes the gone and duplicate ones, and consolidates refactor-owed items. `/vgroom`. Use when the user asks to triage, groom or clean up issues.
---

# vgroom — triage the issue queue

Obeys `operator/PRINCIPLES.md` under the veri clone root (`git -C <base dir> rev-parse --show-toplevel`); read it first.

`$S` is `skills/tdd/scripts/`, reached from this skill's base directory as `../tdd/scripts/`.
Every read and write runs against the target repository. Its CLAUDE.md names the triage label
set (the opt-in label, the labels for issues taken ahead of the rest, for bugs, and for bugs
that wait their number's turn, and any others); read each name from it each time the labels are
needed, and name none from memory.

## Invocation

`/vgroom [--unattended] [<issue>...|<range>...]`

`/vgroom --follow-up <issue>`

With no argument the groom is the sweep over every open issue; each argument form narrows it.

- No argument — **the sweep** (below): every open issue, whatever its labels — issues without
  the opt-in label (bare or scoped), issues already carrying it, `parked` and `bailed` issues,
  refactor-owed items and PRD trackers (titled `PRD <nnn>: …`) — save one kind: the sweep leaves
  out every issue carrying a `taken:` label (any lane) and neither `parked` nor `bailed`, which a
  live run holds in place of the opt-in label, and reports each one as skipped, naming why:
  grooming under a live run would race it. A `parked` or `bailed` one holds no live run, so it is
  in the sweep, its `taken:` label notwithstanding.
- `<issue>...` and `<range>...` — narrow the groom to exactly those issues, whatever their
  labels. Read them flexibly: one or more issue ids written `4261` or `#4261`, separated by spaces
  or commas (`4261 4262`, `4261,4262`), and inclusive ranges written `4260-4270` or
  `4260..4270`. A number in a range that is closed or does not exist is skipped, and all such
  numbers are reported together in one line.
- `--follow-up <issue>` — run only the refactor-owed step, on the one candidates issue `<issue>`,
  as `### A follow-up` says.

`/vgroom` typed with no argument, and so without `--unattended`, is the human's "go" for the run, and
their say-so to add the opt-in label to every issue the sweep ends ready, an issue carrying the
`draft` label excepted: it is only reported (*The sweep*).

`--unattended` marks a groom no human started (vdev's), and it is not the human's "go"; it
narrows nothing, so with no id or range it still runs the sweep. In
*The sweep* step 4, and for each `needs-split` child, the opt-in label goes only on a bug with a
proven cause (*The sweep*) that triages `ready`. Every other issue that triages `ready` (a
refactor, a feature, any other non-bug, or a bug without a proven cause) keeps its labels and is
listed in the report's own section, `Ready, waiting on the owner:`, one line each with its number,
title and why it is ready. Every other outcome is applied as without the flag.

## The sweep

The sweep's scope is every open issue but the `taken:` ones carrying neither `parked` nor
`bailed` (*Invocation*): issues without the opt-in label (bare or scoped), issues already opted
in, `parked` and `bailed` issues, a `taken:` one included, which go through `### Parked and
bailed issues`, the refactor-owed items, which go through the refactor-owed step,
`## Refactor-owed items`, and PRD trackers, which go through `### Missing PRD parents` and
`### PRD trackers`. Every issue in scope gets one report line, and every one but a `draft` ends
the run with exactly one outcome; none is skipped or left unlabelled without its reason.

The sweep is stateless: it keeps, writes and reads no marker of when an issue was last groomed, and
re-reads every open issue in its scope on every run. So an issue whose blocker closed, whose park
cause landed or whose draft condition lapsed is groomed on the next sweep.

**Every open issue the sweep leaves without the opt-in label carries exactly one reason**, the
`taken:` and `draft` ones included, from this closed list:

- taken by a live run (a `taken:` label on an issue carrying neither `parked` nor `bailed`);
- blocked by an open issue it names (`#N`);
- draft waiting on the condition its `## Not ready` names;
- needs a human decision on a question stated in full, a park on a question to the human included;
- parked or bailed, with the cause its label's comment names unresolved;
- folded into an issue it names (`#N`);
- not planned now: a draft whose `## Not ready` condition no longer holds, not yet planned;
- ready, waiting on the owner's opt-in: an `--unattended` sweep's ready issue that is not a bug
  with a proven cause, or a follow-up filed without the opt-in label (`### A follow-up`).

No other reason is allowed: an issue that fits none is groomed until it is ready or fits one.

**A `draft` issue is only reported.** The sweep never adds the opt-in label to, rewrites, splits
or closes an issue carrying the `draft` label, and none of the outcomes in the steps below is
applied to it. A draft is changed only by a `/vplan` the human said yes to under
`### The plan offer`; the sweep's "go" is not that yes. Triage reads the reason under its
`## Not ready`, and its report line names it as a draft; when that reason no longer holds (a
blocker it names closed, a PR it names merged), its reason becomes not planned now and
`### The plan offer` offers it a `/vplan`.

**A bug's cause is proven** when its `## Steps to reproduce` states the actual result the filer
saw and that result is the failure the issue describes. It is not proven when the body calls its
cause likely, unconfirmed or inferred, or says the steps did not reproduce it. The triage judges
this from the body alone and runs nothing.

1. **Triage** each issue (below).
2. **`needs-rewrite`**: a subagent rewrites the body into the issue body `../vfile/SKILL.md`
   defines under `## The issue body`, keeping the issue's intent, every `#N` under
   `## Blocked by` and every requirement row as written, and gives it a new title when its own
   breaks `../vfile/SKILL.md`'s `## The title`, then triages it once more. A second
   `needs-rewrite` becomes `needs-human`.
3. **`needs-split`**: file each deliverable as its own issue in that same body, titled as
   `../vfile/SKILL.md`'s `## The title` says, label each as in step 4, and close the original with a pointer to them.
4. **`ready`**: run the checks under `## Before labelling ready`; once they pass, add the opt-in
   label and, in the same step, remove the `candidate` label; add the kind label for a bug and the
   label `## Labelling bugs` proposes. Under `--unattended`, do this labelling only for a bug with
   a proven cause; any other ready issue keeps its labels (*Invocation*).
5. **`gone`** and **`duplicate`**: close with the reason.
6. **`needs-human`**: leave without the opt-in label; show the question in full.

The sweep's report ends with one table of every open issue left without the opt-in label, one row
each, then the tally: labelled ready, rewritten, split, closed, left for the human. The table's
columns are the issue's number, its title and its reason from the closed list above; a `parked`
or `bailed` row's reason cell also carries the cause and the proposed next step *Not released*
names.

**An issue already opted in is groomed too.** Triage re-checks it like any other: `gone`,
`duplicate`, stale rows (`$S/stale-rows.sh <issue>`, read by its exits as `## Before labelling
ready` says), its requirement rows against the held ones (once `stale-rows.sh` exits 0 or 3, an
issue with a `## Requirements` section has its body run through `$S/requirements-preflight.sh
<body-file>`, read by its exits as *The requirements preflight* says, so an exit 2 parks it, unless the groom settles it by a reword an approved decision states; one that touches graded prose, a unit a `GRADED` file lists or a file under
`skills/tdd/scripts/prompts/`, and has no `## Requirements` section is reported `needs-rewrite`,
naming the missing section, as `## Before labelling ready` says, not skipped past the preflight) and
whether its body still meets `../vfile/SKILL.md`'s `## The issue body`. The groom
removes its opt-in label only with the reason stated in that issue's report line, and never
otherwise; a `ready` one keeps the label it has.

### Parked and bailed issues

A `parked` or `bailed` issue's cause is its newest `### ⏸ Parked` or `### ⛔ Bailed` comment
written by the repository's `OWNER` or a `COLLABORATOR` (the comment's `author_association`);
no other author's comment is read as its cause.

- **Parked on a question.** When that comment is a `### ⏸ Parked` one holding a `#### Question`
  heading (a `park-issue.sh --question-file` park), the sweep never releases the issue, whatever
  it names; its reason is needs-human.
- **Fix landed.** Otherwise the fix it waited on has landed only when that comment is a
  `### ⏸ Parked` one whose `Blocked by:` line names at least one issue or PR (`#N`), every issue
  that line names is closed and every PR it names is merged. Only the `Blocked by:` line is read:
  a `#N` anywhere else in the comment (its cause, its run's PR, the issue itself) is not. A
  `### ⏸ Parked` comment with no `Blocked by:` line, or one naming no `#N`, has not landed, and a
  `### ⛔ Bailed` comment never reads as landed, whatever it names. A landed one is released with `$S/release-issue.sh <issue>`, never
  by taking a label off by hand: it adds the opt-in label and removes `parked`, `bailed` and this
  lane's `taken:` claim together. On exit 0, remove its `candidate` label in the same step
  (`release-issue.sh` leaves it on), then groom the issue as one already opted in (above). Every
  already opted-in issue the sweep keeps opted in has `candidate` removed too.
  Exit 2 (another lane's claim, or no answer from gh) is reported in the issue's report line and
  leaves the issue as it was, its reason parked or bailed.
- **Not released.** Every other `parked` or `bailed` issue is only reported: the sweep never adds
  the opt-in label to, rewrites, splits, re-parks or closes it. Its report line and its table row's
  reason cell name the cause its comment states and one proposed next step, the first of these that
  applies:
  - the remedy that comment states (a knob to raise, a re-plan);
  - an open issue that blocks the cause (`#<m>`), with the
    `$S/park-issue.sh <issue> <cause> <unblock> --blocked-by <m>` re-park that would let a later
    sweep release it once `#<m>` closes;
  - `none found`.

  The step is only proposed: it is applied only on the human's yes, never by the sweep's "go".

### The plan offer

After the report's table and tally, ask the human one question that names, by number and title,
every `draft` issue whose `## Not ready` condition no longer holds (a blocker it names closed, a
PR it names merged), and offers each a `/vplan <issue>`. A sweep with no such draft asks nothing.

- **Yes** — plan each draft the human says yes to with `/vplan <issue>`, in this same session,
  after the sweep's report, one draft at a time.
- **No, or no answer about it** — do not plan that draft. Its row in the report's table keeps the
  reason not planned now, and the next sweep offers it again.

## Triage

The raw reads go to **one read-only subagent** (P6), on the cheapest model that can do the
read. It reads each issue (body, comments, `## Blocked by`) and checks it against the current
default branch. It returns **one line per issue**: `#<n> <outcome> <proposed labels> — <reason>`,
where outcome is one of:

- `ready` — the body already meets `../vfile/SKILL.md`'s `## The issue body` and the issue can
  be taken as it stands;
- `needs-rewrite` — one deliverable, but the body falls short of that format (criteria missing,
  vague or untestable, no `## Blocked by`, no `Test command:` last line, no `## Requirements`
  for graded prose); the line names what is missing;
- `needs-split` — it holds more than one deliverable;
- `gone` — the default branch already does what it asks, or it no longer applies;
- `duplicate` — another issue says the same (the line names it);
- `needs-human` — a judgement the subagent cannot make.

### Missing PRD parents

During triage, also find every issue titled `PRD <nnn>.<k>: …` that has no GitHub
parent, and set its parent to the issue titled `PRD <nnn>: …` through the GitHub sub-issues
API (`gh api`). Report each one set, in one line.

- An issue whose parent is a different issue is **reported and left** as it is.
- A PRD number with no issue titled `PRD <nnn>: …` is **reported**, and nothing is set.

### PRD trackers

The sweep grooms every PRD tracker (`PRD <nnn>: …`): its missing-parent check as above, then its
slices, the `PRD <nnn>.<k>: …` issues it plans.

- **Every planned slice filed and closed, and no slice waiting on a decision or data** — close
  the tracker with that reason.
- **A planned slice not filed yet** — report the tracker with each unfiled slice named, and leave
  it open.

A slice filed as a `draft` counts as filed and not done, so its tracker stays open.

The sweep's report has one line headed `Closed PRDs:`, naming each tracker this sweep closed, by
number and title, or `none`.

### A long file nobody changes

The sweep runs `$S/file-length.sh --idle 7` at the repository's root. It prints the long source
files that no commit of the default branch has changed in 7 days, one `<path> <length> <limit>`
line each.

- **exit 0** — file nothing.
- **exit 1** — file one issue to split the first file printed that no open issue already splits.
- **exit 2** — no answer could be obtained: report it and file nothing.

The sweep files none while an issue it filed this way is still open. It tells such an issue by its
body saying `Filed by the sweep for a long file nobody changes.`, so write that sentence under the
new issue's `## Problem`.

- **Body and title.** As `../vfile/SKILL.md`'s `## The issue body` and `## The title` say.
- **Criteria.** The file is under its limit; every file the split adds is under the new-file
  limit; and the test cases (for a test file) or the behaviour (for code) are unchanged.
- **Labels and filing.** File it without asking, whatever files it names, and label it `refactor`.
  The opt-in label goes on as in step 4 of `## The sweep`. So under `--unattended` it is filed
  without the opt-in label and listed under `Ready, waiting on the owner:`; otherwise it is opted
  in.

## Before labelling ready

Before labelling an issue ready, run `$S/stale-rows.sh <issue>` against it:

- **exit 1** — a requirement row no longer holds. Park the issue with
  `$S/park-issue.sh <issue> <cause> <unblock>`, the cause naming the row, the unit and the
  failing line `stale-rows.sh` printed. The issue is **not** labelled ready.
- **exit 0** and **exit 3** — go on to the requirements preflight (below).
- **exit 2** — no answer could be obtained: report it and leave the issue as it was, neither
  labelled ready nor parked.

The groom never rewrites a requirement row, save that it adds a held row's `<reword>` that an
approved decision states (below).

**Graded prose.** Once `stale-rows.sh` exits 0 or 3, the groom decides whether the issue touches
graded prose: a criterion names a unit a `GRADED` file lists, or a file under
`skills/tdd/scripts/prompts/`. One that does and has no `## Requirements` section is
`needs-rewrite`, its report line naming the missing section, and is **not** labelled ready; the
preflight below runs on the section once it is present. The same rule holds for an issue already
opted in.

**The requirements preflight.** Once `stale-rows.sh` exits 0 or 3, an issue with a
`## Requirements` section has its body written to a file and passed to
`$S/requirements-preflight.sh <body-file>`; an issue that touches no graded prose and has no such
section goes straight to the input check.

- **exit 0** — go on to the input check (below).
- **exit 2** — unless every refusal is a contradiction an approved decision settles (*Settling a
  contradiction by a reword*, below), park the issue with `$S/park-issue.sh <issue> <cause>
  <unblock>`, the cause naming each line `requirements-preflight.sh` printed on stderr. The issue
  is **not** labelled ready.

**Settling a contradiction by a reword.** When `requirements-preflight.sh` exits 2 and every
refusal line is a contradiction with a held row, the groom looks for an approved decision that
states the new rule: a `D<k>` row of the PRD the issue's title names, or the human's words quoted
in the issue body. When one does, the groom adds the held row's `<ID><reword>` row, with the full
text the decision implies, under that unit's `###` heading, writes the body back, and runs the
preflight again; exit 0 goes on to the input check, and a second exit 2 parks the issue as above.
A contradiction no approved decision settles, or a refusal of any other kind, parks the issue as
above, and its report line asks the human the question the contradiction raises.

**The input check.** Once `stale-rows.sh` exits 0 or 3 and any requirements preflight exits 0,
a read-only subagent runs `../vfile/SKILL.md`'s *Before filing* check 2 (*Check the inputs*) on
the issue's acceptance criteria: every input a criterion names exists, and its literal rule meets
its goal.

A sweep criterion (one that searches the tree for a pattern) is checked by running: the
subagent runs the criterion's search pattern against the default branch, runs its own
independent, broader search for the smell the issue names, and compares the two. A spelling of
the smell the broader search finds and the criterion's pattern misses fails the criterion, so the
issue is `needs-rewrite`.

- **Every criterion passes** — the issue may be labelled ready.
- **A criterion fails** — the issue is `needs-rewrite` (`## The sweep` step 2), its report line
  naming the criterion and what failed. The issue is **not** labelled ready.
- **The subagent returns no answer** — report it and leave the issue as it was, neither labelled
  ready nor rewritten.

## Labelling bugs

For a bug, propose the label by what it costs each time it occurs. Each label is named by the
target repo's CLAUDE.md, and its name is read from there, not written here: the label for bugs,
the label for issues taken ahead of the rest, and the label for bugs that wait their number's turn.

- **A repeat cost** — the bug charges money, time or tokens every time it occurs (a wasted
  leaf, a retry, a slow suite, a re-run): propose the label CLAUDE.md names for issues taken
  ahead of the rest.
- **No repeat cost, and the harm is small**: propose the label CLAUDE.md names for bugs that
  wait their number's turn.
- **Any other bug**: propose **neither**.

A bug that charges a repeat cost never gets the label for bugs that wait their number's turn,
however small each occurrence looks.

Every subagent brief this skill writes says, in these words:

- return **at most 10 lines** (P6), more only as a pointer to a file it wrote;
- **all writes stay in the project repo**; a fix that belongs in another repository is
  **reported — repository, file, the change it would make — and not made** (P11).

For a batch larger than the 10-line return allows, split the issues across several such
subagents; never lift the limit.

## Applying outcomes

In the sweep, nothing in this section opts in, rewrites, splits, closes or otherwise changes a
`draft` issue (*The sweep*).

**Mechanical outcomes are applied at once, without asking** (P14), and reported in one line:

- adding or removing a label from the target repo's triage label set;
- closing an issue with a reason (`gone`, or `duplicate` naming the survivor);
- adding or removing a `Blocked by` line in an issue's `## Blocked by` section;
- adding a held row's `<reword>` row that an approved decision (a PRD `D<k>` row, or the human's
  quoted words) states (PRD 059 D1), as `## Before labelling ready` says;
- filing a consolidated refactor issue (the refactor-owed step, `## Refactor-owed items`) and
  closing its sources, unless it is **big-impact**: it changes a script's entry-point contract
  (arguments, exit codes, output lines or events), edits graded prose, or touches files in more
  than one module. A big-impact one is shown to the human first and filed only on their yes;
- filing a follow-up's issue (`/vgroom --follow-up`) and settling its candidates issue. The
  big-impact rule does not apply to it: by `### A follow-up`, it is always filed without asking,
  without the opt-in label when it changes a script's entry-point contract or edits graded prose,
  and naming files in more than one module does not hold it;
- filing the one split issue of `### A long file nobody changes` (PRD 072 D4), whatever files it
  names. The big-impact rule does not apply to it.

**Nothing else is mechanical.** Any other outcome is shown to the human first, in full: what
is proposed, the options in words, what each costs (P4).

- **Filing any other new issue** (a split one included) is never mechanical: it is applied only
  on the human's yes (for a split or a criteria rewrite, a "go" for this run is that yes).
- A **split** (new issues carved from one) and a **criteria rewrite** are shown to the human
  first, unless the human has said "go" for this run — then they are applied and reported. The
  sweep (no argument) without `--unattended` is a "go". With `--unattended` it is not a "go", yet
  its splits and criteria rewrites are still applied and reported, as without the flag.
- `needs-human` lines are shown as they are.

## Refactor-owed items

This is the groom's refactor-owed step, run on every refactor-owed item in the groom's scope:
the sweep's, or the issues its ids and ranges name. A follow-up runs it on one candidates issue,
by `### A follow-up`, which overrides steps 1–3 and the filing rules below where they differ.

Refactor-owed items are the issues veri's own runs file for refactoring a step left undone or
declined: the open issues the target repo's CLAUDE.md identifies as refactor-owed (by label or
title convention). Read that, then list the ones in the groom's scope with `gh`.

A subagent classifies each item against the default branch (`main` or whatever the repo
calls it):

- **GONE** — the code it describes no longer exists or the smell is already fixed;
- **FOLDS-INTO-OTHER** — another open item or issue already covers it;
- **LIVE** — the smell is still present.

Then, in the project repo:

1. Group the LIVE items by module.
2. Write **one consolidated issue per module** listing every source item, each with its
   location and the refactor owed. A module whose items hold more than one deliverable gets one
   issue per deliverable, whatever the extra runs cost (P16).
   - **Body.** Write it in the issue body `../vfile/SKILL.md` states (`## The issue body`): a
     refactor's criteria are structural predicates, each with a runnable check where one exists.
   - **Title.** Write it as `../vfile/SKILL.md`'s `## The title` says.
   - **Sites.** The sites listed under `## Problem` are found by **searching the default branch
     for the smell the source items describe**, across the whole module or tree the issue's goal
     names, never copied from the source items' locations alone: two items naming one file may
     sit beside copies in ten others. The same rule holds for a criterion's search pattern: it
     is written from that search for the smell, matching every spelling the search found, never
     copied from a source item's wording or location.
   - **Check before filing.** Check each criterion as `../vfile/SKILL.md`'s *Before filing*
     check 2 states: every input it names exists, and its **literal rule meets its goal**, so a
     check that counts or searches reads every file holding a listed site, not one of them.
     A criterion that fails the check is rewritten before the issue is filed.

   File each at once, unless it is big-impact (`## Applying outcomes`): show a big-impact one to
   the human in full and file it only on their yes.
3. Close every source — GONE and FOLDS-INTO-OTHER with their reason at once, LIVE with a
   pointer to the consolidated issue once that issue is filed.

Closing is mechanical, and so is filing a consolidated issue that is not big-impact; a
consolidation that would also rewrite a source's criteria is shown to the human first, as a
criteria rewrite.

### A follow-up

`/vgroom --follow-up <issue>` runs the refactor-owed step on that one candidates issue and on
nothing else. It leaves out the issue's `step-failed` rows and classifies each other row as above.

- **One issue.** File one issue for the LIVE rows, of at most four criteria, whatever modules they
  name and however many deliverables they hold. Its body, title, sites and check before filing
  are as step 2 says.
- **Labels and filing.** Label it `refactor`, `priority` and with the opt-in label, and file it
  with no yes from the owner.
- **Waiting on the owner.** A follow-up that would change a script's entry-point contract or edit
  graded prose is filed without the opt-in label and reported as waiting on the owner. Naming
  files in more than one module does not hold a follow-up.
- **The candidates issue.** Take out of its body the rows the filed issue covers, with a pointer
  to that issue, and the GONE and FOLDS-INTO-OTHER rows, with their reason. The LIVE rows that do
  not fit in four criteria, and the `step-failed` ones, stay in it for a normal groom. Close it
  when no row is left.
- **No LIVE row** — file nothing.
