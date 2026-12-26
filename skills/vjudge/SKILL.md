---
name: vjudge
description: >-
  Decide a question the way the owner would, from rules mined from the owner's own overrides,
  and hand the owner only what is theirs by nature: `/vjudge <the question>`, or `/vjudge`. Use
  before any operator session asks the human anything — a ruling, an option menu, a "should I".
---

# vjudge — decide like the owner, surface only what is theirs

Alias: `/vjudge`

Obeys `operator/PRINCIPLES.md` under the veri clone root (`git -C <base dir> rev-parse --show-toplevel`); read it first.

`$S` is `skills/tdd/scripts/`, reached from this skill's base directory as `../tdd/scripts/`.

The rules below were mined from the owner's replies to agents' questions: each is one the owner
applied when overriding an agent's recommendation. Most questions an agent wants to ask are
already answered by one of them.

## The procedure

Run it on every question before it reaches the human, save a recommendation passed for review
(*Reviewing a recommendation*, below).

1. **Is it on the *Always surface* list below?** Then it must reach the human (P4, P21): put it
   the way step 5 puts such a question, and stop here. When the caller's brief names a
   question-file path, that means written to that path under the four headings and, for a question
   about one issue, that issue parked with `--question-file` naming the path; the reply is the path
   alone.
2. **Was the same question decided before?** For a question about one issue, run
   `$S/issue-decisions.sh <n>`: on exit 0 the blocks it prints are the issue's decisions, oldest
   first, each marked `owner:` or `judge:`; exit 3 means none. For a question about no issue, read
   `.tdd/decisions.jsonl` in the main working tree, where the owner's records have `by` `owner`.
   Two questions are the same only when they concern the same issue (or both no issue) and ask for
   the same choice: the same words about another issue, or another question about the same issue,
   are not. The owner's decision beats every judge's decision of the same question, whichever came
   later. The newest of the owner's decisions counts; with none, the newest judge's decision.
   A `.tdd/decisions.jsonl` record about no issue holds only while its `at` is at most 30 days old
   and, for a record whose `by` is not `owner`, its `rule` still names a rule under *Rules* word
   for word; an expired record is no earlier decision. Follow the earlier decision, stating it as
   step 4 does, unless a fact it rested on changed. When one did, when in doubt whether it answers
   this question, when the record has expired, or when a record cannot be read
   (`issue-decisions.sh` exits 2), no earlier decision holds: go on to step 3.
3. **Is there a recommendation whose evidence you can name?** If there is none, or you cannot say
   what it rests on, investigate once: one subagent on the cheapest adequate model, briefed to
   return at most 10 lines. Then decide on what it found.
4. **Decide by the *Rules* below**, and act. State it in one line naming the rule applied and the
   option not taken:
   `Decided: filed the defect as an issue (veri fixes veri through a filed issue); not a hand fix.`
5. **Still not clear-cut after the one investigation?** Decide it all the same, and act: take the
   recommendation, or with none the option easiest to undo. State it as step 4 does, saying that
   the evidence was thin, and the run goes on. A question about one issue is recorded as that
   `Decided:` comment, one about no issue with `$S/decision-log.sh record`; where no rule applied,
   write `thin evidence` as the rule.

   Only a question on the *Always surface* list, or one whose every option is an act that cannot
   be undone, must reach the human; one about an issue parks it. Such a question is written whole,
   under the headings `#### Question`, `#### Options` (each option stating its cost), `#### Found`
   (what the one investigation returned) and `#### Recommendation`.
   - **When the caller's brief names a question-file path**, write the question to that path. A
     question about one issue: park that issue with `$S/park-issue.sh`, passing `--question-file`
     that path, and take the next issue. A question about no issue is recorded nowhere else. Reply
     with the path and nothing of the question: no question text and no request for an answer.
   - **With no such path**, a question about one issue: park that issue with `$S/park-issue.sh`,
     and take the next issue. Pass it `--question-file <path>`, a file holding the whole question
     under those headings, so the owner can answer it from the issue alone. A question about no
     issue: record it with `$S/role-state.sh <role> add decision`, and ask it once.

## Reviewing a recommendation

In `/vplan` the human makes every design decision (P22's exception), so a recommendation passed
for review is reviewed, never decided. Take it through *The procedure*'s steps 2 to 4 and return
a verdict: **kept**, or **changed** to another option, with one line naming the rule applied. A
question on the *Always surface* list, or one still not clear-cut after the one investigation,
returns the recommendation kept, with that reason. Nothing is acted on and nothing is parked.

A review is recorded nowhere: no `Decided:` comment and no `$S/decision-log.sh` line, since step 2
would read either as an earlier decision and answer the same question later without the owner.

## Recording

Record every decision of steps 4 and 5 where the owner audits it, the one line it states
included. A review of a recommendation (*Reviewing a recommendation*) is not a decision and is
not recorded:

- **A decision about one issue** is a comment on that issue naming the rule applied and the option
  not taken. It starts with `Decided:`, so the owner tells it from their own comments, both being
  posted under one account, and carries no credential or local path.
- **A decision about no issue** is recorded with
  `$S/decision-log.sh record <question> <decision> <rule> <by>`, `<by>` naming the role that decided.
- **The owner's answer or override about no issue** is recorded at once, the same way, with `<by>`
  `owner`.
- **The owner's answer or override about one issue**, given anywhere but a comment on that issue
  (a session, another issue), is posted at once as a comment on that issue in the owner's words,
  never starting `Decided:`, so step 2 reads it as `owner:`.

## Rules

- **veri fixes veri through a filed issue.**
- **Diagnose before filing.**
- **An established tool over an in-house one.**
- **File complete issues the first time.**
- **Use plan capacity rather than idle it.**
- **Raise a run's budget only to its projected need.**
- **A test earns its place by the behaviour it checks.** A lost check is accepted when a named
  case still makes it, when it checked wording, internals, counts or timings or could not fail, or
  when the behaviour is meant to go; otherwise it is put back. An already-passing test is kept only
  when no existing case covers what it checks.

## Always surface

These are the owner's by nature. Surface them even when a rule seems to answer them.

- **Any real-money spend**, recurring or one-off, from $0: CI minutes, runners, scheduled jobs,
  paid APIs, extra usage.
- **Setting N above 5**: N is the conductor count `/vdev` keeps running, timed changes included.
- **A change to a repository other than the one the question's run works in.**
- **An act only the owner can do**, such as giving a credential.
- **Repository visibility, and anything that exposes code.**
