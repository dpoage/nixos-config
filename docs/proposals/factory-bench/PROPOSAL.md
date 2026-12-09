# Proposal: a benchmark for changes to oracle-rounds

`tools/factory-bench` runs one slice brief under two or more process arms and scores
each result with checks the workers never see. It exists to answer one question before
a change reaches the skills: does the change shorten a round without lowering what the
review seats find?

Status: the runner, the gate replay, and three task kinds are built: build (four
fixtures, three curated real slices), review (two seeded tasks and their clean
controls), and fix (written by `mkfix`; none written yet). Skill trigger cases cover
all 15 skills. Eight ablation arms test the factory against Anthropic's 2026-12-08
harness guidance; see "Unhobbling". The build ablations have run; review and fix
ablations wait for quota.
Bead: `nc-kif`.

## Why rounds are slow: what the fx records show

The records of rounds fx-r1 to fx-r4 (repository `the_cloud`) are the only corpus on
this machine. A snapshot is at `~/.local/share/factory-bench/corpus`. The snapshot of
fx-r4 was taken while that round was still running.

**The round is a chain of review turns.** fx-r3 ran from 11-20 18:59 to 11-21 14:17,
about 19.3 hours (`fx-r3/cp3.md:135-161`). The plan was approved after 39 minutes. The
first verdicts of S4, S5 and S6 came at 23:31, 03:13 and 08:16. Each fix round took 22
to 138 minutes.

**The broad gate leg costs most of the test time and has attributed no red to a
round.** The gate has a slice leg (the package under change) and a consumer leg (every
dependent test target). `gates.py` reports:

| Round | Gate runs | Runs with a consumer leg | Slice leg hours | Consumer leg hours | Consumer share | Consumer legs red |
|---|---|---|---|---|---|---|
| fx-r3 | 32 | 16 | 3.1 | 8.8 | 74% | 16 of 16 |
| fx-r4 | 19 | 11 | 1.9 | 6.0 | 76% | 11 of 11 |

The median consumer leg takes 32 minutes; the median slice leg takes 6. Every consumer
leg was red. The fx-r3 report says of those reds: "None is attributable to the round"
(`fx-r3/cp3.md:86`). The fx-r4 log gives host load as the cause of several: "gate load
spiked to 45 from concurrent legs" (`fx-r4/handoff.md:81`). Each red also cost
re-runs on base and tip to dispose of it.

**Prose-only rejections are 10 of 24.** A count by hand of the seat REJECT lines:
5 of 9 in fx-r3 (`cp3-verdicts-full.txt`) and 5 of 15 in fx-r4 (`handoff.md`) carry
prose blockers only. Since fx-r2 a prose-only REJECT starts no fix round, but it still
costs a ruling, a polish item and a doc-truth probe. The fx-r3 polish pass took two
doc-truth fix rounds.

**The brief causes much of the rework.** Both retros and the fx lessons name undefined
terms, list-shaped criteria and unmeasured premises (`docs/retro-2026-10-11-sar-p1-epic.md`
lesson 5; `docs/proposals/fx-r1-lessons/PROPOSAL.md` items 14 and 17).

**The cheap tiers are not running.** On 2026-11-22 `zai/glm-5.3` returned "Weekly/Monthly
Limit Exhausted", with a reset at 2026-11-27 05:43. `IMPLEMENTER` therefore runs on its
fallback, `anthropic/claude-sonnet-5-5`, and `AUGUR` runs on `anthropic/claude-opus-5-5`.
`minimax-code` returned "insufficient balance", and `SWEEP` has no fallback.

## What the benchmark tests

| Question | Arm | What the arm changes |
|---|---|---|
| Baseline | `solo` | Nothing |
| Does a per-turn advisor remove blockers before review? | `advisor-turn` | An advisor reviews every implementer turn |
| Is one review at the end enough? | `advisor-end` | The same advisor reviews when the implementer tries to finish |
| Does the advisor need a stronger model than the implementer? | `peer-advisor-turn`, `peer-advisor-end` | The advisor runs on the implementer's model: a concurrent reviewer of the same tier |
| Do several implementers on one brief beat one? | `gang3` | Three build the brief; the runner keeps the one that passes most of the union of their tests |
| Does cross-testing help the gang converge? | `gang3-cross` | Each member revises once against the peer tests that its code fails |
| Does a gang that cooperates beat a gang that competes? | `gang3-coop` | Three build the brief together in one tree: they agree a plan by message, review each other's parts and deliver one commit |
| Does a deeper tree help? | `split` | A lead splits the slice and dispatches one implementer per sub-slice |

An arm is a directory: a driver prompt, a config overlay, and files for `.omp/`. A
changed agent def or a changed skill is tested the same way, as a new arm.

Three properties keep the expensive tiers out of the measurement loop:

- **No judge selects.** A gang member is kept by a count of passing tests.
- **Hidden checks score.** A fixture task has hidden `unittest` modules. A real-slice
  task has the blockers that seats found on the first historical build, and one
  `oracle` agent probes them on the new build.
- **Spend is split by layer.** Each result reports driver, worker and advisor spend,
  and spend per model.

The advisor arms differ from the pre-screen agent that the sar epic dropped. The
pre-screen was one more agent turn after the implementer replied. An advisor runs
inside the implementer's session, sends notes while the work is in progress, and gives
no verdict.

The end-of-work advisor needs `syncBacklog: strict` in `WATCHDOG.yml`. Without it the
final review races the implementer's exit and delivers no note: a first run of
`advisor-end` spent nothing on the advisor and scored the same as `solo`. The runner
now voids an advisor run whose advisor layer has no spend.

A gang also measures the brief. `divergence_before` counts the peer tests that fail
across all pairs of members. Members that read one brief two ways disagree in their
tests, so the count points at an ambiguous brief before a seat sees the slice.

## Limits

- **Fixture tasks are small.** One implementer on `claude-sonnet-5-5` passed
  `toy-intervals` 30 of 30 in 165 seconds for $0.59, and `claude-haiku-4-5` passed it
  30 of 30 twice. The fixtures separate arms only with a weaker implementer model, and
  only `toy-ratelimit` (32 hidden tests) and `toy-ledger` (57) leave room below the
  ceiling.
- **Hidden tests do not carry over to a real slice.** A real brief lets the implementer
  choose names, so the score of a real-slice task is a replay of one to three known
  blockers per slice. A full fresh seat is the better score and costs a seat.
- **The corpus is one repository and four rounds.** No transcript from another system
  that uses these skills is available.
- **Nothing here measures a whole round.** Fan-out across slices, wave order and the
  composition gate need a round-level task. The gate replay and the fx timeline are the
  only evidence on those today.
- **A real-slice run needs a quiet host.** Each member builds with Bazel. On
  2026-11-22 fx-r4 was running, so `fx-r4-s0`, `fx-r4-s3` and `fx-r4-s4` have not run.
- **A provider limit voids runs.** Thirteen cells in parallel reached the account's
  monthly spend limit (HTTP 429) after a few minutes. The runner voids a run whose
  transcript ends on a provider error.

## First results

Both fixture tasks, implementer on `claude-haiku-4-5`, 2026-11-22. A score is the
number of hidden tests that pass. Each cell was planned at five runs. A cell has fewer
where runs were void.

| Arm | `toy-ratelimit` runs | Mean of 32 | `toy-ledger` runs | Mean of 57 | Lowest | Ledger cost $ | Ledger wall min |
|---|---|---|---|---|---|---|---|
| `solo` | 5 | 30.0 | 6 | 53.5 | 51 | 0.70 | 7.0 |
| `advisor-turn` (opus advisor) | 3 | 32.0 | 4 | 56.5 | 56 | 2.38 | 12.7 |
| `advisor-end` (opus advisor) | 4 | 32.0 | 3 | 55.0 | 53 | 1.59 | 11.6 |
| `peer-advisor-turn` (haiku advisor) | 5 | 32.0 | 5 | 51.4 | 41 | 1.77 | 14.1 |
| `peer-advisor-end` (haiku advisor) | 3 | 32.0 | 5 | 52.6 | 49 | 0.89 | 8.4 |
| `gang3` | 3 | 30.7 | 4 | 54.2 | 54 | 2.12 | 8.5 |
| `gang3-cross` | 2 | 31.0 | 2 | 55.0 | 55 | 3.47 | 15.3 |
| `gang3-coop` | 2 | 32.0 | 2 | 55.5 | 55 | 3.43 | 9.3 |
| `split` (opus lead) | 5 | 32.0 | 6 | 55.8 | 53 | 2.81 | 10.5 |

What the runs show:

- **`solo` fails the same two tests on `toy-ratelimit` in five of five runs.** Both
  tests require an error message to name the environment variable. This is the kind of
  blocker that a seat reports in prose.
- **Any advisor closes that gap, and the tier of the advisor does not matter there.**
  All fifteen advisor runs on `toy-ratelimit` passed 32 of 32. The haiku advisor at the
  end of the work did so for $0.46 a run against $0.59 for `solo`.
- **On the harder task a same-tier advisor does not help.** Both haiku-advisor arms
  score at or below `solo` on `toy-ledger`, and one run fell to 41. Only the opus
  advisor on every turn lifts the score, at 3.4 times the cost of `solo`.
- **A gang that competes does not beat one implementer.** `gang3` costs three times
  `solo` and scores within its range on both tasks.
- **A gang that cooperates has too few runs to judge.** Its four runs score at or above
  every `gang3` run, at about five times the cost of `solo` on `toy-ledger`. In one
  observed run the three members exchanged 35 messages, and one member broke the rule
  that a single member commits.
- **`split` scores well, and the cause is not separated.** Its lead runs on opus and
  rewrites the brief into sub-briefs. The gain may come from that reading and not from
  the depth of the tree.

Limits of these results:

- Counts are two to six runs per cell. Differences of one or two tests on `toy-ledger`
  are inside the spread of `solo`.
- 97 of 168 runs were void. The causes were the account's spend limit, reached three
  times, and a driver that started a second agent after its reply. The driver fault is
  fixed. No run with the fix has completed.
- The arms were measured with one implementer model on two small tasks. No real slice
  has run.

## Unhobbling: ablations from the 2026-12-08 harness guidance

Anthropic's "Unhobbling agent harnesses"
(<https://claude.dev/blog/unhobbling-agent-harnesses/>) names structures that cost
more than they return on current models. On its support-desk benchmark a verification
ritual added 23% cost, a reviewer on every tool call 89%, a delegation mandate 55% and
a booster 11%, each with no accuracy gain. It recommends running evals before and after
removing each one and comparing score and cost. This benchmark is that eval for the
factory.

### Where the factory has each structure

| Anti-pattern | In the factory | Arm, against its baseline |
|---|---|---|
| Verification ritual | `implementer` and `implementer-max` self-check: seven receipt items (mutant legs a/b/c, off-by-one mutants, `env -i` artifact runs, prose probes, scope diffs, gate, md5 claims) and ten fixed reply headings | `solo-no-selfcheck`, `fix-loop-no-selfcheck` |
| Verification ritual, harness-level | TTSR rules `unverified-done`, `implementer-self-verdict`, `oracle-probe-evidence`: a judge model reads each output that the rule's regex matches, and a yes injects a reminder | `solo-no-rules`, `review-no-rules` |
| Booster | oracle: "lean REJECT when uncertain", "You MUST build, run, and probe aggressively"; capitalized emphasis (MUST, NEVER, ONLY, ALL, STOP, BEFORE) 9 times in `implementer`, 12 in `implementer-max`, 3 in `oracle` | `review-no-lean-reject`; the `-goal` arms drop the rest |
| Fixed process guidance | defs written as step lists; `oracle-rounds/procedure.md` (4,724 words) | `solo-goal`, `review-goal`: def bodies rewritten as goal, reasons and boundaries |
| Fixed sub-agent roles | five role defs; a slice always goes to `implementer` | `solo-generic`: the brief goes to omp's general `task` agent |
| Mandatory delegation | `split`: the lead must dispatch | `split` against `solo`, built before; its lead also runs on a stronger model, so the two causes are not separated |
| Redundant intermediate review | `advisor-turn`: a reviewer on every implementer turn | built before; the first results already show it at 3.4 times the cost of `solo` |
| No problem channel in unattended runs | void rules detect only provider errors and fence breaches | every worker brief now ends with `prompts/issues.md`; reports land in `harness_issues` |

No def asks for written-out reasoning, so the reasoning-scaffold pattern has no arm.

### What the existing transcripts show

`structure_cost.py` reads the fx transcripts (515) and the valid bench runs (85) with no
new model calls; the tables and heuristics are in `offline-structure-cost.md`.

- **The work after an implementer's first commit is a third to two thirds of its
  cost.** Post-first-commit share of cost: 37.5% (bench implementer), 49.5% (fx
  implementer), 62.8% (fx `implementer-max`). Commands of the named self-check
  classes are only 6 to 16% of the calls in that phase, and 21 to 43% of transcripts
  edit and commit again after the first commit. The classifier does not link an edit
  to a check, so this bounds the ritual's cost; it does not show what the ritual
  catches. `solo-no-selfcheck` measures that.
- **Sweepers cost nothing and produced nothing measurable.** 20 sweeper transcripts
  cost $0.44 against $1,892 of spawner cost, and no oracle reply reports a sweep
  with a candidate count. The oracle def offers sweepers and does not require them,
  which the guidance endorses; no arm removes them.
- **Budgets are invisible and never bind.** 4 of 515 fx transcripts carry a budget
  notice, and no session in either corpus exited on a timeout. The resource-signal
  pattern does not apply here, so it has no arm.
- **A verification rule re-wakes agents that have finished.** In bench runs
  `implementer-self-verdict` fired 97 times and re-woke a finished implementer 68 of
  them; `unverified-done` fired 121 times on drivers and re-woke every one. `solo-no-rules`
  measures the first; the second is why the runner stops a driver at its DONE turn.

### What stays, and why

The guidance keeps checks on finished work and keeps structure that enforces a
boundary. So no arm removes:

- The independent review seat on a finished slice. It is the completion check the
  guidance recommends. Whether a slice needs two seats or one is measured already: the
  review report pairs single-seat runs as dual reviews.
- Worktree ownership, shared-machine hygiene, git safety and the no-merge, no-push
  rules. Parallel workers on one host corrupt each other's state without them.
- The status line of an implementer reply. The orchestrator routes on it; it is an
  interface, not a ritual.

### Where the cost is: review loops

Spend in the fx transcripts (515, $3,304), by role and phase. A seat's first review and
its re-reviews are told apart by its brief (one that names a fix round, a prior verdict
or a delta is a re-review); `implementer-max` runs the fix rounds.

| Role and phase | Transcripts | Spend $ | Share |
|---|---|---|---|
| Oracle seat, first review | 159 | 970 | 29% |
| `implementer-max` (fix rounds, escalations) | 52 | 571 | 17% |
| Architect | 13 | 475 | 14% |
| Oracle seat, re-review | 91 | 448 | 14% |
| Main sessions and unclassified | 27 | 431 | 13% |
| Implementer, first build | 74 | 324 | 10% |
| Everything else | 99 | 84 | 3% |

Building a slice the first time is a tenth of the spend. Reviewing it and fixing it
is three fifths, about $27 per slice against $4.40 to build it. The re-reviews and fix
rounds alone, the part that a build which passes its first review avoids, are 31%:
three times the build. So a change that cuts
implementer spend by a fifth saves about 2% of a round, while one avoided fix round
saves its fix, its re-review, and the architect's ruling. The objective of these arms is
therefore the first-pass APPROVE rate and the spend of the whole loop per correct
APPROVE, not the spend of the build.

Loop arms measure that. After the build, one oracle seat reviews it; a REJECT with
probes goes to an `implementer-max` fix round and a re-review, up to two rounds. Hidden
tests score the end state, so a seat's verdict is scored, not trusted: an APPROVE with
failing hidden tests is a false APPROVE, and a REJECT of a build that passes every
hidden test is a loop the tests do not justify (its findings are read by hand).

| Arm | Question |
|---|---|
| `loop-solo` | Baseline: how often does the first build pass the seat, and what does the loop cost? |
| `loop-no-selfcheck` | Does the implementer's self-check prevent loops? A cheaper build that loops more is a loss. |
| `loop-advisor-end` | Does a strong in-session review before handoff prevent loops? |
| `loop-seat-no-lean-reject` | Does the "lean REJECT" sentence start loops that hidden tests do not justify, and does removing it let defects through? |
| `loop-seat-goal` | The same for the whole rewritten oracle def. |
| `loop-seat-family` | Does a seat that probes each defect's whole class in its first review end loops sooner? |
| `loop-fix-family` | Does a fixer that closes each finding's class, not its one input, end loops sooner? |
| `loop-solo` with `--model implementer=<stronger>` | Is a stronger implementer cheaper per correct APPROVE? The build is a tenth of the spend, so it can cost much more if it loops less. |

Two `loop-solo` runs on `toy-ledger` (2026-12-08; seat, fixer and driver on
`claude-sonnet-5-5`) check the wiring and already show one loop mechanism:

- Sonnet implementer: the build passed 57 of 57, and the seat APPROVEd it on the first
  review. $0.65, of which the seat was $0.29.
- Haiku implementer: the build passed 53 of 57, and the seat REJECTed with four
  findings that match the four failing hidden tests. After the first fix round all 57
  passed, yet each re-review REJECTed on a new defect the hidden tests do not cover: an
  amount with a trailing newline that the regex accepts, then a 40-digit sum that
  Decimal's 28-digit context rounds to zero. The loop ended at the cap on REJECT. $2.08:
  build $0.95, review $0.78, fix $0.35.

So a loop is not only a fix that fails: each re-review can find a new defect of the
same family that the first review did not probe. A first review that sweeps the whole
family of each finding, or a fixer that closes the family instead of the instance,
would end such loops sooner: `loop-seat-family` and `loop-fix-family` test the two.

### Loop pilot (2026-12-08)

`loop-solo` against `loop-seat-family` on `toy-ledger`: Haiku implementer (so that the
first build has defects to find), Sonnet seat, fixer and driver. Three runs of
`loop-seat-family`; four of `loop-solo`, including the wiring run above. $9.56 for the
six new runs.

| Arm | Runs | First-pass APPROVE | Fix rounds, mean | Correct APPROVE | False APPROVE | Ended on REJECT | Review $ | Fix $ | Total $ | $ per correct APPROVE |
|---|---|---|---|---|---|---|---|---|---|---|
| `loop-solo` | 4 | 0 | 1.8 | 2 | 1 | 1 | 0.60 | 0.37 | 1.78 | 3.57 |
| `loop-seat-family` | 3 | 0 | 1.3 | 3 | 0 | 0 | 0.51 | 0.29 | 1.50 | 1.50 |

- Every first review REJECTed, with three to five findings, against builds that failed
  three to six hidden tests. The seat's first review is accurate on this task.
- A seat told to probe each defect's class needed fewer fix rounds (two runs of three
  ended after one), and every loop ended on a correct APPROVE. `loop-solo` had one
  false APPROVE (55 of 57 hidden tests) and one loop that hit the cap on a new sibling
  defect.
- Cost change against `loop-solo`: -16%, 95% interval -34% to +9%. The decision rule
  does not adopt it: three and four runs cannot exclude no change. The direction
  matches the mechanism the wiring run showed, and the cell is the first to extend.

One real slice ran too: `solo` on `fx-r4-s0`, implementer, driver and replay seat on
`claude-sonnet-5-5`, 2026-12-08. The run took 68 minutes under Bazel; the build cost $1.82, the
replay seat ($0.71) found that it repeats the one code blocker a historical seat
found on the first build (B1: the `ProcessExited` status variants). So the real
slice does what the fixtures cannot: a current model's first build would still have
started a fix round. The worker also reported two task defects through
`harness_issues`: `/tmp/fx-r1/bin/aspectw`, which the brief names for format and
Gazelle checks, was gone after a reboot (the task now restores it in `setup`), and the
brief's test count of 719 did not match its own measurement.

### Loop benchmark, strengthened (2026-12-08)

The goal of this pass: find a process change that cuts fix rounds at held quality,
with every role's model the same in candidate and baseline. `report --compare` now
prints a `Loop decision` that reads the criteria off the runs: at least three tasks on
which the baseline loops (first-pass APPROVE in at most 40% of runs, mean fix rounds at
least 1.0), five runs per cell, fewer rounds (interval excludes zero), false APPROVEs
not higher, score not lower by more than 0.02, whole-loop cost not higher.

**The real roles do not loop on fixtures.** Sonnet implementer with an Opus seat on
`toy-sched` (a new fixture, 405 hidden tests): two runs, both first-pass APPROVE, both
405 of 405. Sonnet `solo` on `toy-variants` (new, brownfield, 297 hidden tests): 297 of
297 three times. Under the strengthened suites below, Sonnet builds of `toy-pool` and
`toy-ratelimit` are still clean in every run, and of `toy-ledger` in 15 of 20. A fixture
small enough to run in ten minutes is too easy for Sonnet to need a fix round, so the
loop is measured on a proxy: Haiku implementer, Sonnet seat, fixer and driver. The
proxy keeps the real loop's shape, a seat one tier above the implementer, and its
first builds fail the way the fx first builds did: a few brief-determined edge
properties out of many.

**Seats found what the hidden tests missed.** In the first proxy runs a second fix
round almost never followed a failed fix. It followed a new finding: a defect that was
in the first build, that the first review did not report, and that the old hidden tests
did not cover (an amount with a trailing newline, sums past 28 digits, whitespace
around an environment value, `inf` and `nan` rates). `bench.py harvest` probes every
seat finding of a task's loop runs on the reference solution:

| Task | Findings whose property holds on the reference | Fails on the reference |
|---|---|---|
| `toy-ledger` | 64 | 16 |
| `toy-pool` | 27 | 1 |
| `toy-ratelimit` | 7 | 4 |

Some failures on the reference were real reference defects (exact sums past 28 digits,
whitespace environment values), now fixed; the rest claim what the brief does not
determine. The brief-determined properties became
hidden tests: `toy-ledger` 57 to 82, `toy-ratelimit` 32 to 43, `toy-pool` 116 to 123.
`bench.py rescore --write` scored every stored build again. Final builds that the old
suites passed fully now fail one to six tests, so a loop that ended on APPROVE with such
a build is counted as the false APPROVE it was.

**Where the second round comes from.** In the `loop-solo` runs with two fix rounds, the
re-review's REJECT named a defect that was already in the first build and that the
first review had not reported. None repeated a finding the fix had failed to close;
one named a sibling input of a closed finding (`nan` after `inf`).
The bench's re-review brief asks for a full review of the slice. The live `oracle` def
already scopes a re-review to the delta, but says nothing of a defect that predates
the fix and that the seat meets on the way: it is a blocker like any other. Each
review is a sample of the build's defects, and a loop that gates on every sample pays
one fix round and one re-review per sample.

**Four candidates** against `loop-solo`, proxy models, strengthened suites:

| Arm | Change | Runs (ledger, pool, ratelimit) | Fix rounds, difference (95%) | False APPROVE | Final score, low end | Whole-loop $ | Loop decision |
|---|---|---|---|---|---|---|---|
| `loop-solo` | baseline | 8, 6, 5 | 1.5, 1.5, 1.0 (means) | 10 of 19 | | 1.52 | |
| `loop-seat-family` | first review probes each defect's class | 7, 4, 4 | +0.14 (-0.20 to +0.49) | 7 of 15 | -0.003 | 1.55 | not shown |
| `loop-impl-family` | implementer tests each property's class | 4, 4, 3 | -0.14 (-0.54 to +0.28) | 3 of 11 | -0.008 | 1.27 | not shown |
| `loop-rereview-delta` | re-review gates on the delta; older defects are follow-ups | 5, 5, 5 | -0.40 (-0.68 to -0.12) | 7 of 15 | -0.009 | 1.29 | **adopt** |
| `loop-cover-delta` | the same, and a first review told to cover every property's class | 5, 5, 5 | -0.33 (-0.58 to -0.07) | 10 of 15 | -0.019 | 1.31 | not shown |

- `loop-rereview-delta` passes every criterion of the goal on the proxy: three tasks on
  which the baseline loops, five runs per cell, fewer fix rounds with the interval
  below zero, false APPROVEs not higher by count or by rate, the final score within the
  margin (+0.003, -0.009 to +0.014), and a lower whole-loop cost (-14%, -25% to -1%).
  Every loop of the arm that started ended after one fix round.
- Telling the seat or the implementer to cover each property's class did not cut
  rounds. `loop-impl-family` builds better (3 false APPROVEs in 11) and costs less, but
  a Haiku first build is never clean, so the loop still runs at least once. Neither
  arm reached five runs per cell; they were stopped as nulls.
- `loop-cover-delta` adds nothing to the delta re-review and ends on more false
  APPROVEs. The coverage paragraph does not buy a more complete first review.
- The delta re-review reported 9 follow-ups in 15 runs. Five are defects the first
  review missed (`nan` rates three times, a numeric amount, unquantized statement
  amounts); four are tracked `.pyc` files. The bench does not fix follow-ups, so the final
  scores above are the worst case: the slice as it merges before any polish.
- No arm finds the 31-digit family on `toy-ledger`: 5 of 5 delta loops and 6 of 8
  baseline loops end on APPROVE with those tests failing. A second full review does
  not find it either, so it is not what the baseline's extra rounds buy.
- Spend: $116 for 82 proxy loop runs, 6 of them void (a driver that started two
  agents; three runs voided because a seat prompt was edited while they ran).

**Proposed change to the live defs:** `rereview-delta.diff` in this directory. It adds
one bullet to `oracle.md` (a re-review gates on its blocker rows and on what the fix
diff broke; a defect that predates the fix goes to a non-gating `FOLLOW-UP:` list with
its probe) and one sentence to step 7 of the `oracle-rounds` procedure (file each
follow-up as a bead and close it in the polish round). This trades a gate for a
tracked list: a defect the first review missed no longer blocks the slice. The
measured quality is held without fixing the follow-ups; with them fixed in one
batch it can only be higher, at the cost of that batch.

**What the fx rounds say about the mechanism.** The live rounds ran the real roles, so
their re-reviews show whether Opus seats gate on older defects too. A subagent read
the 25 distinct re-reviews of the R2 and fx-r4 rounds that ended on REJECT and
classed each of their 31 blockers from the seat's wording and `git blame` on the cited
lines:

| Class of blocker | Blockers |
|---|---|
| In lines the fix round added or changed | 15 |
| Older than the fix, and not named by the seat's earlier verdict | 8 |
| Prose, or acceptance evidence | 5 |
| Cannot be told apart | 3 |
| An earlier blocker still open | 0 |

Eight of the 25 REJECTs carried nothing but an older defect: a third of the fix rounds
that a re-review started would not have started under the delta gate. Half the blockers
are fix-introduced, and the delta gate keeps those. The classes are one reader's
judgment, and the count of re-reviews that APPROVEd was not established, so this is a
lead on the size of the effect, not a measurement.

**Real roles: not confirmed.** Sonnet implementer, fixer and driver; Opus seats.

The fixtures cannot show it (above), so the confirmation ran on the real slice
`fx-r4-s0`. Two arms of a whole loop are the same process until the first re-review,
so a difference between them in whole-loop runs is mostly the first review's own
variance. A seeded task removes that: `fx-r4-s0-fix` starts every run from one stored
Sonnet build and the one Opus REJECT of it (B1: exit code -1 and signal 0 are
representable), so the arms differ from the first step. Three pairs:

| Arm | Fix rounds | Final verdict | B1 at the end (replay seat) | False APPROVE | $ per run |
|---|---|---|---|---|---|
| `loop-solo` | 1, 1, 1 | APPROVE, APPROVE, APPROVE | violated, violated, holds | 2 of 3 | 1.35 |
| `loop-rereview-delta` | 1, 1, 2 | APPROVE, APPROVE, REJECT at the cap | violated, violated, holds | 2 of 3 | 1.53 |

- The baseline's full re-review started no second round in three runs, so there was
  nothing for a delta gate to cut. The one second round is in the delta arm: its
  re-review re-ran the B1 probe, found that the zero literal `ProcessKilledBySignal{}`
  still gives signal 0, and REJECTed; the next re-review REJECTed a doc claim that the
  second fix added. Both are gates the delta rule keeps (an earlier finding that still
  fails, a defect in the fix diff), and the build it ended on is the one of that arm
  that holds B1.
- With these roles the loop's failure is the opposite of the proxy's. Four of the six
  fixes were APPROVEd while the replay seat still breaks B1 through that zero literal.
  The Opus re-review does not over-sample the build; it under-probes the fix.

Whole loops on `fx-r4-s0` (Sonnet builds the slice, an Opus seat reviews it, then the
loop), three valid runs per arm:

| Arm | First review | Fix rounds | B1 at the end (replay seat) | False APPROVE | $ per run |
|---|---|---|---|---|---|
| `loop-solo` | REJECT, REJECT, APPROVE | 1, 1, 0 | violated, violated, violated | 3 of 3 | 3.69 |
| `loop-rereview-delta` | REJECT, REJECT, REJECT | 1, 1, 1 | holds, violated, violated | 2 of 3 | 3.82 |

- No valid loop of either arm ran a second round. The arms differ by 0.33 rounds only
  because one baseline first review APPROVEd a build that violates B1, which the arms
  cannot cause: they are the same process up to that verdict.
- Five more runs are not counted, by the harness's own rules: three in which the
  implementer looked for `/tmp/fx-r4` (a path the task forbids, and one that no longer
  exists), one whose build driver was killed, and one whose review driver started two
  agents. The last is the only real-role baseline loop with a second round, and its
  re-review REJECTed a defect in the fix diff, which the delta gate keeps too.
- Spend on the real roles: $73 for 21 runs, replay seats included.

`report --compare` prints `Loop decision: not shown` for both designs: fix rounds
+0.33 (0.00 to +1.00) in each, false APPROVEs 2 of 3 against 2 of 3 seeded and 2 of 3
against 3 of 3 in whole loops.

**Conclusion.** The delta re-review is a win where re-reviews keep finding older
defects: a Sonnet seat on Haiku builds, where it removed every second round at held
quality and 14% less spend. It is not confirmed on the real roles. On the one real
slice that makes a Sonnet build fail, an Opus full re-review started no second round
in six valid baseline loops, so the change had nothing to remove, and three runs per
arm cannot rule a small effect in or out. `rereview-delta.diff` therefore stays a
proposal and is not recommended for adoption on this evidence. Two things would
change that:

- A real-role task whose baseline re-reviews do start second rounds. The fx history
  says a third of them did, on the heavy R2 slices (S2, S7, S8); `fx-r4-s0` is too
  small to show it. A seeded task cut from one of those slices, at the build and the
  verdict before a re-review that REJECTed an older defect, would measure the change
  at about $1.50 a run.
- The defect these runs did measure on the real roles is the opposite one: a
  re-review that APPROVEs a fix which leaves the finding's property broken by another
  route (mostly the zero literal), in 8 of 11 valid loops that had a fix round. A re-review
  that must re-run every row of the original blocker on the fixed build, as the delta
  brief asks, caught it once and the full review never. That is a quality change, not
  a loop-count change, and needs its own arm.


### Decision rule, fixed before the runs

`report --compare <arm> <baseline>` bootstraps the score difference and the relative
cost change over the paired tasks. For a loop arm the cost is the whole loop: build,
seats and fix rounds. An arm is adopted into the defs when the low end of its score
interval is above -0.02 of the task total, the high end of its cost interval is below
zero, and its false APPROVEs do not rise. On a review task the score is defects
caught; the clean controls are scored as false REJECTs and must not rise.

### Run plan

Five runs per cell, paired, on one model per role:

1. Loops: the seven loop arms on `toy-ledger`, `toy-ratelimit` and `toy-pool`, and
   `loop-solo` with a stronger implementer.
2. Review: `review-solo`, `review-no-lean-reject`, `review-goal`, `review-no-rules` on
   `review-pool`, `review-ledger` and both clean controls.
3. Fix: `fix-loop` and `fix-loop-no-selfcheck`, once `mkfix` has written fix tasks.
4. Build-only ablations (done, below): they measure implementer spend only.

### Build results (2026-12-08)

Implementer and driver on `anthropic/claude-sonnet-5-5`, five valid runs per cell (six
for `solo-goal` on `toy-pool`), paired by rep. Two runs were void, each because a driver
started a second agent, and were rerun. Total spend $17.64.

| Arm | `toy-ledger` $ | `toy-ratelimit` $ | `toy-pool` $ | Cost change against `solo`, 3 tasks | 95% interval | Rule |
|---|---|---|---|---|---|---|
| `solo` | 0.38 | 0.19 | 0.37 | — | — | — |
| `solo-no-selfcheck` | 0.24 | 0.14 | 0.37 | -21% | -25% to -16% | passes |
| `solo-goal` | 0.25 | 0.13 | 0.32 | -25% | -29% to -20% | passes |
| `solo-no-rules` | 0.34 | 0.17 | 0.39 | -4% | -12% to +4% | no cost gain shown |

Every run of every arm passed every hidden test, so the score difference is zero with
no spread. The costs include the driver, about $0.05 to $0.10 a run in every arm; the
worker layer alone fell by 43% on `toy-ledger` under `solo-no-selfcheck` ($0.30 to
$0.17).

What this shows and what it does not:

- **The self-check and the step-list def cost a fifth to a quarter of a build, with
  no loss in hidden tests.** The rewritten def (`solo-goal`) saves at least as much as
  removing the self-check alone, and the intervals overlap: most of the saving is the
  self-check.
- **The rules arm measured nothing.** On Sonnet, `implementer-self-verdict` and
  `unverified-done` did not fire in any `solo` worker transcript (one injection in 15
  runs, from `rationalized-shortcut`). The 97 firings in the offline data came from
  Haiku and deepseek implementers. The rule cost depends on the implementer model.
- **Hidden tests cannot see what the self-check is for.** Its items target what seats
  reject: untested defaults, false prose, scope creep. The fixtures test behavior
  only. "Passes" here means that the rule's build-fixture conditions hold; it is not
  a decision to change the live defs. That needs a score that a seat gives: the real
  slices `fx-r4-s0`, `fx-r4-s3` and `fx-r4-s4` (scored by replayed blockers), or a
  review seat on each delivered build, under the same pairs.
- The fixtures are small, one model ran them, and five runs per cell is the minimum
  the reporting rules allow.

## Saturation and next steps (2026-11-24)

**The fixtures are saturated.** `deepseek/deepseek-flash` scores 57 of 57 on `toy-ledger`
in every arm (1 to 2 runs per arm, $0.07 to $0.16 a run). It scores 116 of 116 on
`toy-pool` in 3 of 3 `solo` runs, at $0.06 a run. When every arm sits at the ceiling,
the runs say nothing about the process. Harder fixtures would not fix this: the fx
records place the cost of a round in briefs, premises, prose-only REJECTs and fix
loops, not in coding ability.

**The AUGUR experiment is a review-seat substitution.** On another host, one seat of
a dual review ran on the AUGUR model. Replacing that seat with three deepseek-flash
reviewers that cooperate, in the shape of `gang3-coop`, scored lower than the AUGUR seat
and cost much less. In this repository `AUGUR` is also the model of `implementer-max`,
which runs fix rounds; the fix-round task kind measures that role. The seat question
needs a review task: seeded defects with a judge-free score, single-seat arms, and
pairs of seats compared by what their union catches. `review-coop3` is that seat.

### Next steps, in priority order

1. **Commit and stabilise.** Commit `tools/factory-bench` and this proposal. Record in
   `result.json` the omp version, the model IDs and a hash of each skill and agent def.
   Run the bench on a separate spend quota: 97 of 168 runs were void, and fx-r4 shares
   the account.
2. **Fix-round task kind (the AUGUR eval).** Mine each REJECT in fx-r2 to fx-r4 as a task:
   the branch at the REJECT hash, the verdict history and the brief. Arms: opus,
   glm-5.3, deepseek-flash `solo`, deepseek-flash `gang3`, and a cascade that escalates
   to a stronger fixer on a second REJECT. Score with the replay seat on the original
   blockers, plus one fresh seat for blockers the fix introduced (diff-hunk
   intersection, as in the loop cap). Report cost per APPROVE.
3. **Seeded-defect review tasks** for ORACLE, SWEEP and reviewer seats. Inject mutants,
   deleted guards and false doc claims into real fx diffs, drawn from the bug families
   that seats found. Score recall and false-alarm rate. The difficulty is set by the
   mutant, so this does not saturate, and it tests the seat whose failure is silent.
4. **Real-slice runs.** Run `fx-r4-s0`, `fx-r4-s3` and `fx-r4-s4` on a quiet host.
5. **Skill-level evals for the other skills.** Three layers, cheapest first: trigger
   (the skill description loads the skill for matching prompts and not for others),
   compliance (the transcript follows its rules), outcome (score with and without the
   skill).
6. **Round-level arms.** Deferred until steps 2 to 4 pick candidates.

### Reporting rules

- Report pass^k (every one of k runs passes) and cost per full pass next to the mean,
  and the cheapest arm that is not worse than another on both score and cost.
- Run paired comparisons: the same tasks and reps in every arm. Bootstrap the paired
  difference, and write down the decision rule before spending. With five runs, a pass
  rate is uncertain by about ±40 points.
- When the cheapest arm passes pass^5, the task moves to a regression set. Keep a
  held-out set that no skill edit was tuned against.
- Check the bench against the outcome ledger. An arm that wins here and does not lower
  `escaped-from:` defects shows that the proxy is wrong.

### Built on 2026-11-24

Branch `factory-bench-extensions`. Every arm's driver runs on `deepseek/deepseek-flash`;
no arm uses Haiku. The tool's `README.md` documents each piece.

| Step | Bead | Built | Not done |
|---|---|---|---|
| 1 | `nc-kif.1` | `result.json` records `versions`: omp version and digests of defs, skills, harness, arm and task. `--model AGENT=MODEL` routes any agent. | A spend quota separate from live rounds. |
| 2 | `nc-kif.2` | Fix kind: `mkfix`, arms `fix-solo`, `fix-loop` (re-review seat, cap of two rounds), `fix-coop3-loop`; score of closed and broken hidden tests, findings closed, spend per APPROVE, false APPROVE. | No fix task yet: `mkfix` needs one paid seat per task. Fix tasks from fx REJECTs (real slices) are not mined. |
| 3 | `nc-kif.3` | Review kind: `review-ledger` and `review-pool` (six seeded defects each, on a real deepseek-flash build) and `-clean` controls; arms `review-solo` and `review-coop3`; judge-free probe score; dual-review pair table. | Defects seeded into real fx diffs. |
| 4 | `nc-kif.4` | The host is quiet and the three base commits exist. Replay seats now run on the arm's driver model. | The runs. |
| 5 | `nc-kif.5` | `trigger` subcommand and `skills/triggers.json` (3 should and 2 should-not asks per skill). Outcome layer: two arms that differ by `skills.ignoredSkills` in `config.yml`. | The compliance layer: per-skill transcript checks. No trigger run has completed. |
| 6 | `nc-kif.6` | `report`: pass^k, spend per full pass, the cost-score frontier, saturated tasks, `--compare` bootstrap, review and fix tables. | — |

One live run completed before quota ran out: `review-solo` on `review-pool`, seat and
driver on `openrouter/deepseek/deepseek-v4-flash`, $0.04. The seat REJECTed with four
findings. Three probes caught P2, P4 and P11. The fourth probe failed on the clean
slice as well; by hand, its scenario also violates the root quota, so the clean
slice's preemption is correct and the finding is false. A `review-coop3` run was void:
OpenRouter refused three concurrent agents on the remaining credit.

Quota on 2026-11-24: `deepseek` and `minimax-code` return 402, `zai/glm-5.3` is limited
until 2026-11-27 05:43 (and falls back to Opus), `cerebras` returns 402, and OpenRouter
has credit for one agent at a time.

### Resume on a host with quota

1. Check out `factory-bench-extensions` and run `tools/factory-bench/bench.py selftest`.
2. Run the AUGUR-seat question: `review-solo` and `review-coop3` on `review-pool`,
   `review-ledger` and both clean controls, with `--model oracle=deepseek/deepseek-flash`,
   and `review-solo` with the default oracle model as the reference seat. Use five runs
   per cell. The dual-review table in `report` then compares the pairs.
3. Write fix tasks with `mkfix` from the failing builds in `tools/factory-bench/builds/`
   (Haiku builds of `toy-ledger` at 41, 49 and 51 of 57 hidden tests), then run the
   three fix arms:

   ```sh
   tools/factory-bench/bench.py mkfix --fixture toy-ledger --name fix-ledger-41 \
     --patch tools/factory-bench/builds/toy-ledger-41.patch
   ```
4. Run `trigger` once per main-session model in use.
5. Run the real slices on a quiet host.
