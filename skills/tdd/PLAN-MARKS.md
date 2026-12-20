# Plan marks

Read this file when a criterion needs `⟦replaces-case⟧`, `⟦guard-subject: <path>⟧`, a `⟦phases: …⟧` shape, `⟦fixture-repair⟧` or `⟦passes-at-base⟧`; not before.

## ⟦fixture-repair⟧

A defect in a test's own fixture, stub or harness whose script under test is correct is planned as:

`- [ ] <criterion>: repairs the fixture '<fixture or stub name>' in <fixture file>, reproduced by a case in <test file> ⟦fixture-repair⟧ ⟦criterion k⟧`

Name the fixture by a function, stub or helper, never a line range. `<fixture file>` must be a test file by the rule of transform-touches-tests. The mark is used for nothing else: a defect in the script under test is an ordinary step (#1021). Such a step is an ordinary Red/Green step whose criterion is that the reproducing case passes against the unchanged script under test; Green may edit only the named fixture.

## ⟦replaces-case⟧

A criterion replacing an implementation case under ADR 0027 with a pytest case asserting the same behaviour is planned as one step marked `⟦replaces-case⟧`, naming the suite path and that suite's cases, each by its exact name, grouped about a dozen at most; one case is a valid group of one:

`- [ ] <criterion>: replaces '<case name>', '<case name>' in <suite path> ⟦replaces-case⟧ ⟦criterion k⟧`

That step's Red is the pytest cases failing against the code before the change, and its Green deletes the named bash cases and nothing else (#671, #1260).

A replacement that drives unchanged code passes against it by design. When its Red reports `AGAINST_UNMODIFIED: PASSES`, the conductor `Read`s `<base directory>/PIN.md` and the step takes the pin path there: verify-pin, then a green leaf that deletes exactly the named cases. Refactor and the ` ⟂ refactor pending` mark follow that deletion green as they follow any Green (#1397).

## ⟦guard-subject: <path>⟧

A criterion about behaviour that lives in a guard suite (such as `skills/tdd/scripts/tests/py/test_no_tracked_artifacts.py`) or a test helper a suite uses (such as `skills/tdd/scripts/tests/py/conftest.py`), so that only editing that file can meet it, is marked `⟦guard-subject: <path>⟧`, naming that file: the test freeze then lets Green edit it. A `⟦guard-subject: <path>⟧` path is the full repo-relative path, matched exactly: a directory or a glob exempts nothing. The case pinning the behaviour stays frozen, and any other unrecorded test file is still flagged.

A guard-subject that is also its step's Red test file is never exempted, because `tests-frozen` records the Red's test file whole. The plan therefore puts that step's Red case in a different file, and verify-plan rejects a plan whose step names one file as both (#2111).

## ⟦phases: …⟧

An interface change, a production interface replaced by a new one with its callers moved across and the old one removed (ADR 0030), is planned as one step listing the phases it needs in the order they run:

`- [ ] <criterion> ⟦phases: expand, cover-new, migrate, contract-a, contract-b⟧ ⟦criterion k⟧`

`cover-new` is listed for every interface change that adds a new interface, and a phase with nothing to do is left out. When the step's criterion needs the old interface's name gone from test files, the step lists `contract-a` after `migrate`: `migrate` moves product callers only and leaves test files frozen, and `contract-a` removes the tests' routing to the old interface. Without `contract-a`, a `migrate` cannot meet a criterion that a frozen test contradicts, and the run bails `revise-impossible` with nothing wrong in the code (#5931). When the criterion also asks for a test case (one refusing a sibling script's start at the process boundary, say), that case is planned as a separate Red/Green step tagged with the same `⟦criterion k⟧`, never only inside the phased step.

Beside the interface-change shape: a change that supersedes existing frozen cases, and whose proxy over the new interface would itself change pinned behaviour, is planned as one step listing:

`- [ ] <criterion> ⟦phases: beside, cover-new, dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion k⟧`

This shape applies in place of `expand`, and is distinct from `⟦replaces-case⟧`, which swaps a bash case for a pytest case asserting the same behaviour and supersedes no frozen pytest case.

## ⟦passes-at-base⟧

A Red/Green step whose new case passes at the branch base by design (a predicate step's counter-case whose outcome the code already gives, or a regression guard on behaviour the issue says must stay) is planned as:

`- [ ] <criterion> ⟦passes-at-base⟧ ⟦criterion k⟧`

Its Red reports `AGAINST_UNMODIFIED: PASSES`, and the step takes the pin path (`PIN.md`) with no bail when `fails-at-base.sh` finds the case passing at the base. The mark never goes on a step whose criterion the run is to build or change.
