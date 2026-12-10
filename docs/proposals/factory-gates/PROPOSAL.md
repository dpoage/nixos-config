# Design record: findings end as machine checks

Status: applied 2026-12-10 to `oracle-rounds`, `arbiter-architect`, `acceptance-replay`
and the `oracle`, `implementer` and `implementer-max` defs. Not yet run in a round.
Bead: nc-c6w.

## The problem

Rounds under `oracle-rounds` ship good work and cost too much. The fx records
(`docs/proposals/factory-bench/PROPOSAL.md`) place the cost: reviews and fix rounds are
three fifths of the spend, the first build is a tenth, and the consumer gate leg is
three quarters of the gate's test time. The constraint on any change is that an escaped
defect costs more than any review: spend in development is preferred to spend in
production.

Two facts from the same records set the direction:

- A review is a sample. On replays of the real slice `fx-r4-s0`, Opus seats APPROVEd 8
  of 11 fixes that left the blocker's property broken by another route. More review
  rounds did not find it.
- That blocker was "an exit code of -1 and a signal of 0 are representable". A type
  that cannot hold the state closes it on every later hash at no review cost.

So the change is not fewer reviewers. Reviewers keep finding defects; a check that a
machine runs keeps each class out afterwards.

## What changed

| Change | Where | Expected effect | Risk to escapes |
|---|---|---|---|
| R10: the fix for an upheld blocker closes its class with a type, a lint rule, a test, or a model, in that order of preference; every slice states what it leaves behind for the next agent | `oracle-rounds/SKILL.md` R10; procedure step 7, brief checklist, ledger, report; arbiter CP2 | Fewer classes that a seat must find again; fewer false APPROVEs on fixes | Lowers it |
| A blocker is stated as a property, and a re-review attacks the property by routes the seat did not cite | `oracle.md` verdict contract; procedure step 7 | Catches the fix that closes one input | Lowers it; a re-review costs more probes |
| The consumer leg runs once per merge, on the merge commit before the feature branch advances, never on slice or fix hashes | procedure steps 6 and 8; `implementer.md` leg scope | Most of the gate's machine time | A consumer break shows at the merge, not before the seats. It still cannot reach the feature branch |
| Prose findings leave the verdict: a `PROSE:` list that gates only the doc-truth seat | `oracle.md` prose rule; procedure step 7 and the doc-truth seat; `acceptance-replay` | No REJECT, ruling, or loop-cap accounting for the 10 of 24 REJECTs that were prose-only | None: the doc-truth seat re-runs every probe before PR-ready, as before |
| `implementer-max` is written as a goal with its reasons, boundaries with theirs, and a reply interface. The seven-item self-check and the boosters are gone | `omp/agents/implementer-max.md` | Less ritual on the strong fixer; the fixer aims at the property | Unmeasured. `fix-loop-stepwise` restores the old def as a bench arm |

`implementer` keeps its step list: it runs on a weaker model, and the brief gives it the
answer to the R10 question as criteria.

## What was not changed, and why

- **The delta-only re-review gate** (`rereview-delta.diff`). The bench adopted it on the
  proxy models and did not confirm it on the real roles; it trades a gate for a tracked
  list. With escapes as the main risk it stays a proposal.
- **One seat for Standard slices.** No seat-scored evidence yet (nc-kif.3).
- **The oracle def's "lean REJECT" sentence and its step form.** `review-goal`,
  `loop-seat-goal` and `loop-seat-no-lean-reject` have not run on real roles, and a
  false APPROVE is the failure this change exists to prevent.
- **New tooling.** R10 uses the checks a repo's gate already runs. A new linter, a
  property-test library, or a model checker is a bead in that repo, not round work.

## What the bench has and has not shown

- `loop-seat-family` and `loop-impl-family` (tell the seat, or the implementer, to
  cover each property's class) did not cut fix rounds on the proxy models. R10 differs
  in kind: it asks for a check in the gate, not for wider probing. It is aimed at false
  APPROVEs, which those arms did not lower either. It is not measured.
- The route-attack re-review is the arm the bench conclusion asks for ("a quality
  change, not a loop-count change, and needs its own arm"). That arm is not built.
- `loop-fix-family` was removed: the live `implementer-max` def now says what its
  overlay added.

## Dry runs from the skill review (2026-12-10)

A `skill-reviewer` pass ran five scratch scenarios, one run each, and returned APPROVE
with fourteen should-fix items, all applied. Transcripts: `history://FactoryGatesReview`.

- A fix list in the new form (property, named check) for the fx blocker, given to
  `implementer-max` under the old def and under the new one: both closed every route
  with a type whose zero value is valid, and the reviewer's 23-input probe found no
  invalid route in either. The new def did it in fewer tokens.
- A re-review of a fix that closed one input, under the old `oracle` def and the new
  one, with the blocker in property form: both REJECTed and both attacked the other
  routes.
- A code slice with one false doc sentence under a criterion and one outside it: the
  seat REJECTed under the criterion and put the other in `PROSE:`.

So the fix list's form carried the behavior in both pairs, and the def wording added
little. The lever is procedure step 7 (a blocker travels as a property with a named
check), which the orchestrator writes. One run per cell shows a direction, nothing
more.

## Research: what factories that publish their practice do

Read 2026-12-10. These are practitioner accounts, not controlled comparisons.

- **Every failure becomes a rule a machine enforces.** One operator reports 3,332
  agent-built pull requests across nine repositories, with every costly failure at a
  join between stages: a check that reported green without looking, and a rule that
  stayed a sentence. Their loop: finding, ledger entry, lint rule or test or required
  status check, "prove it by breaking it", then an alarm on the class.
  ([The AI Software Factory: Verification Is the Factory](https://www.maxresearchcollective.com/articles/the-ai-software-factory.html))
  This is R10 plus the outcome ledger.
- **A gate has three answers.** Pass, fail, and "could not look", which stops the line
  like a fail. The same source's most damaging class was a check that could not run
  and said yes. `oracle-rounds` covers part of this (an APPROVE with no matrix is not a
  verdict; the brief checklist verifies the gate before any brief requires tests).
- **Deterministic gates are strongest on a contract that predates the implementation.**
  A test written after the change can encode the misunderstanding the code has. Agent
  review is probabilistic, several reviewers can share one wrong assumption, and a
  review loop needs a stopping point.
  ([Verification in a Software Factory](https://www.hackersandwizards.dev/blog/2026/factory-verification/))
  R4 (criteria with mutants, fixed before dispatch) and the loop cap are this.
- **Gate by reversibility.** The same source puts human attention on schemas, public
  APIs, permissions, and migrations. The Heavy tier trigger is this.
- **Scenarios held outside the codebase replace code review** in StrongDM's factory,
  which reports no human review at all
  ([Software Factories and the Agentic Moment](https://factory.strongdm.ai/)). Read from
  the summary only. `oracle-rounds` has no equivalent of a holdout scenario set; the
  bench's hidden tests are the nearest thing.
- **Remove structure a capable model no longer needs**, and measure before and after:
  verification rituals, boosters, fixed steps, mandatory delegation
  ([Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/)).
  It keeps checks on finished work and structure that enforces a boundary. The
  `implementer-max` rewrite follows it.

## How to tell whether it worked

The report template now carries the numbers:

- Consumer-leg tally: runs, red runs, and reds that belonged to a merge. If a round
  shows merge-attributed reds that broke the feature branch's dependents late, move the
  leg earlier for slices that change a caller-visible surface.
- Per upheld blocker: the check that closed its class and its place in R10's order. A
  round where most blockers end as "test" and none as "type" or "lint" says the order
  is not being used.
- Outcome ledger: each escape names the check that now holds its class. Escapes are the
  measure; fix-round counts and spend come second.
- Bench: `fix-loop` against `fix-loop-stepwise` for the def rewrite, once fix tasks
  exist (nc-kif.2).
