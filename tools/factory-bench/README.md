# factory-bench

factory-bench measures changes to the `oracle-rounds` process: the agent defs, the skills,
the models in each role, and the shape of each step. It runs one task under two or more
arms and scores each result with checks the workers never see.

A **task** is a starting tree, a brief, and hidden checks. An **arm** is one way to do
the task: which agents run, how many, on which driver prompt, and with which config.
Three kinds of task exist, one for each step of a round:

| Kind | The step | The arm produces | The score |
|---|---|---|---|
| Build | An implementer builds a slice | A commit | Hidden tests that pass, or blockers that a seat replays |
| Review | A review seat judges a delivered slice | A verdict and one probe per finding | Seeded defects that the probes catch |
| Fix | A fixer answers a REJECT | A fix commit, and with re-review a final verdict | Hidden tests closed and broken; loop spend per APPROVE |

## Run a comparison

1. Check every task: a build fixture's hidden tests pass on its reference and fail on
   its base; a review task's gate is green and each defect's witness bites; a fix task's
   start build fails and every finding of its verdict fails on it.

   ```sh
   tools/factory-bench/bench.py selftest
   ```

2. Run a task under an arm. Repeat the run to see the spread:

   ```sh
   tools/factory-bench/bench.py run --task review-pool --arm review-solo --reps 3 \
     --model oracle=deepseek/deepseek-flash
   ```

3. Compare the arms:

   ```sh
   tools/factory-bench/bench.py report
   tools/factory-bench/bench.py report --compare 'review-solo[oracle=deepseek-flash]' 'review-coop3[oracle=deepseek-flash]'
   ```

   `--compare A B` bootstraps the score difference and the relative cost change of A
   against B, then applies a decision rule fixed before the runs: adopt A when the low
   end of its score interval is above `-margin` (`--margin`, default 0.02 of the task
   total) and the high end of its cost interval is below zero. An ablation removes
   structure, so it needs no score gain to ship; it needs to cost less without scoring
   worse.

Each run costs model spend. `max_cost` in the arm's `arm.json` caps the spend of one
driver process in USD. A provider limit voids every run in progress, so run few cells
at a time.

An agent uses the model that its def names. To route an agent to another model for a
run, add `--model <agent>=<provider/model>` to `run`, once per agent. To run the driver
on another model, add `--driver-model <provider/model>`. In `split` the driver is the
lead, so `--driver-model` changes the lead's model. Every arm's driver runs on
`deepseek/deepseek-flash`; a driver only relays the brief.

## Arms

Build arms:

| Arm | What it changes |
|---|---|
| `solo` | Nothing. One implementer builds the brief with the installed defs. |
| `advisor-turn` | An advisor reviews every turn of the implementer and sends notes into its session. |
| `advisor-end` | The same advisor reviews once, when the implementer tries to finish. |
| `peer-advisor-turn` | `advisor-turn`, but the advisor runs on the implementer's model: a concurrent peer reviewer. Needs `--model implementer=...`. |
| `peer-advisor-end` | `advisor-end`, with the advisor on the implementer's model. Needs `--model implementer=...`. |
| `gang3` | Three implementers build the same brief in separate trees. The runner keeps one. |
| `gang3-cross` | `gang3`, then each member sees the peer tests that its code fails and revises once. |
| `gang3-coop` | Three implementers build the same brief together in one tree. They agree a plan by message, review each other's parts, and deliver one commit. |
| `split` | A lead splits the brief into sub-slices and dispatches one implementer per sub-slice. |

In `gang3` and `gang3-cross` the members work apart, and the runner selects one without
a judge. It runs every member's tests against every member's code. It keeps the member
whose code passes the most tests, and the smaller diff breaks a tie. `gang3-coop` has
one tree and one result, so nothing is selected.

Review arms:

| Arm | What it changes |
|---|---|
| `review-solo` | One `oracle` reviews the slice. |
| `review-coop3` | Three `oracle` agents fill one seat: they split the brief, check each other's probes, and deliver one verdict. |

A review arm is one seat. The report pairs the runs of any two review configurations on
a task as a dual review and shows what their union catches. So one set of single-seat
runs answers which pair of seats to run, for example an Opus seat beside a cooperating
deepseek-flash seat.

Fix arms:

| Arm | What it changes |
|---|---|
| `fix-solo` | One `implementer-max` fix round against the verdict. No re-review. |
| `fix-loop` | Fix rounds by `implementer-max`, each re-reviewed by one `oracle` seat, until APPROVE or two rounds: the seat's second consecutive REJECT forces triage. |
| `fix-coop3-loop` | `fix-loop`, with three `implementer-max` agents cooperating on each fix round. |

The re-review seat runs on the `oracle` model, so `--model oracle=...` routes it too.

Ablation arms remove one structure from a baseline arm, named by `baseline` in their
`arm.json`, so that a comparison with the baseline measures that structure alone. They
test the anti-patterns in Anthropic's harness guidance
(<https://claude.dev/blog/unhobbling-agent-harnesses/>):

| Arm | Baseline | What it removes |
|---|---|---|
| `solo-no-selfcheck` | `solo` | The implementer's self-check: seven receipt items and fixed reply headings. The status line stays. |
| `solo-no-rules` | `solo` | The TTSR rules `unverified-done` and `implementer-self-verdict`. |
| `solo-goal` | `solo` | The implementer def body, rewritten as goal, reasons and boundaries with no fixed steps or boosters. |
| `solo-generic` | `solo` | The implementer role: omp's general `task` agent gets the brief. Compare `--model task=M` against `solo` with `--model implementer=M`. |
| `review-no-lean-reject` | `review-solo` | The oracle's "lean REJECT when uncertain" sentence. Watch false REJECTs on the clean controls. |
| `review-goal` | `review-solo` | The oracle def body, rewritten as goal, reasons and boundaries. |
| `review-no-rules` | `review-solo` | The TTSR rule `oracle-probe-evidence`. |
| `fix-loop-stepwise` | `fix-loop` | Nothing: it restores the step-list `implementer-max` def (self-check receipts, fixed reply headings) that the goal-form def replaced on 2026-12-10. The live def is the baseline. The re-review seat is unchanged. |

The fixtures are saturated on score, and an ablation still measures there: the question
is whether the run costs less at the same score. Build spend is a tenth of a round's
spend, though, and review loops are most of the rest, so the arms that matter are the
loop arms.

Loop arms run a slice's whole review loop on a build fixture. The implementer builds;
one `oracle` seat reviews the build; a REJECT with probes goes to an `implementer-max`
fix round and a re-review, until APPROVE or the cap. Hidden tests score the end state,
so the seat's verdict is scored too: an APPROVE with failing hidden tests is a false
APPROVE. The cost is the whole loop, split into build, review and fix layers.

| Arm | Baseline | What it changes |
|---|---|---|
| `loop-solo` | — | Nothing: the baseline loop. |
| `loop-no-selfcheck` | `loop-solo` | The implementer's self-check, removed. |
| `loop-advisor-end` | `loop-solo` | A strong advisor reviews once when the implementer tries to finish. |
| `loop-seat-no-lean-reject` | `loop-solo` | The seat's "lean REJECT when uncertain" sentence, removed. |
| `loop-seat-goal` | `loop-solo` | The seat's def, rewritten as goal, reasons and boundaries. |
| `loop-seat-family` | `loop-solo` | The seat probes each defect's whole class of inputs in the same review. |
| `loop-impl-family` | `loop-solo` | The implementer tests each property's class of inputs before it reports. |
| `loop-rereview-delta` | `loop-solo` | The re-review gates on the earlier findings and the fix diff's hunks only. A defect that was already in the build goes to a `followups` list and starts no round. |
| `loop-cover-delta` | `loop-solo` | `loop-rereview-delta`, plus a first review told to cover every numbered property's class of inputs, since it is the only full review. |

Route the seat and the fixer with `--model oracle=...` and `--model implementer-max=...`.
To ask whether a stronger implementer is cheaper per correct APPROVE, run `loop-solo`
with two `--model implementer=...` values.

An arm is a directory under `arms/`:

- `arm.json`: the driver prompt, the driver model and tools, `members`, `cross_revise`,
  and the caps.
  - `kind` is `build` (the default), `review` or `fix`. The runner refuses an arm whose
    kind differs from the task's.
  - `worker` is the agent the driver prompt starts; the default is `implementer`.
  - `agents` lists the agents that the driver may start; the default is `implementer`
    only. The fence holds for every agent in the run, so an `oracle` in a review arm
    cannot start `sweeper` agents.
  - `expect_workers` is the number of agents that one driver must start.
  - `advisor_tier: "implementer"` sets the advisor model to the implementer model of
    the run.
  - `rereview` and `loop_cap` (fix arms) add the re-review seat and cap the fix rounds.
  - `loop` (build arms): `{"cap": N, "fixer": "<agent>"}` runs the review loop after the
    build. `agents` must include the fixer. A loop arm may edit the `oracle` def: its
    seats are part of the process under test, and hidden tests score it.
    `"rereview_prompt": "<file in prompts/>"` replaces the re-review brief
    (`rereview-seat.md`). A verdict may then carry `followups`, which never gate; the
    result counts them in `loop.followups`.
- `config.yml` (optional): an omp config overlay for the run. To measure what a skill
  adds, run two arms that differ only in a `config.yml` with
  `skills: {ignoredSkills: [<skill>]}`.
- `omp/` (optional): files that the runner copies to `.omp/` in each tree, untracked.
  Agent defs in `omp/agents/` replace the installed defs of the same name. `omp/WATCHDOG.yml`
  defines advisors.
- `def_edits` in `arm.json` (optional): `{agent: [{"replace": regex, "with": text}]}`.
  The runner applies the edits to the installed def of that agent and installs the
  result as a project def in each tree, so the arm stays "the baseline minus one
  structure" when the installed defs change. `with` is literal text, or `@file` for a
  file in the arm. An edit that does not match exactly once stops the run. An arm may
  edit the `oracle` def only when the oracle is its worker: replay and re-review seats
  run in the same tree and score the run.

To test a change to a skill or an agent def, copy an arm, put the changed def in its
`omp/agents/`, and run both arms on the same tasks.

## Tasks

A task is a directory with a `task.json`. The runner replaces `{WORKTREE}` and
`{SCRATCH}` in every brief.

| Kind | Starting tree | Hidden checks | Example |
|---|---|---|---|
| Build fixture | `repo/`, with the brief in `brief.md` | `hidden/` holds `unittest` modules. `reference/` holds a solution for `selftest`. | `tasks/toy-ledger` |
| Build, real slice | `repo` and `base` in `task.json` name a repository and a commit. The runner copies that commit into a new one-commit repository. | `hidden/blockers.md` lists the blockers that review seats found on the first build. An `oracle` agent probes each blocker on the new build. | see below |
| Review | The fixture's base, then one commit: `slice.patch` with the `defects` of `task.json` seeded | `defects/<id>/`: `defect.json` (code edits, and the visible tests to remove) and `witness.py` | `tasks/review-pool` |
| Fix | The fixture's base, then one commit: `start.patch`, a real build that fails hidden tests | The fixture's hidden tests. `verdict/` holds the REJECT the fixer answers. | written by `mkfix` |

The loop fixtures are `toy-ledger`, `toy-ratelimit`, `toy-pool`, `toy-sched` and
`toy-variants` (brownfield: the change lands in existing code).

A build task with `"start": {"patch": "start.patch", "verdict": "verdict"}` in its
`task.json` starts a loop arm at the fix round: the runner applies the stored first
build, takes the stored REJECT (a `verdict.json` and its `findings/`) as the first
review, and runs fix rounds and re-reviews from there. Two arms then answer the same
REJECT of the same build, so their fix rounds differ only by what the arms change.
Make one from a loop run: its `first.patch` and its `review0/`.

A seat that finds a defect the hidden tests miss has found a hole in the hidden tests.
Two commands close such holes:

```
./bench.py harvest toy-ledger            # probe every seat finding of the task's loop runs on reference/
./bench.py rescore toy-ledger --write    # score the stored builds again under the changed hidden tests
```

`harvest` prints, per finding, whether its property holds on the reference solution. A
property that holds there and that the brief determines is a candidate hidden test; one
that fails there is a defect in the reference or a claim the brief does not support.
`rescore` applies each stored `wt<N>.patch` (and a loop run's `first.patch`) to the
task's base and runs the hidden tests. With `--write` the new score replaces `hidden`
in `result.json`, the old one moves to `hidden_before`, and the loop flags follow. A
loop run from before `first.patch` was stored has no first-build score under the new
tests: its `reject_of_clean` is unknown, and `report` counts it as such.

### Review tasks

`review-ledger` and `review-pool` start from a real deepseek-flash build that passed
every hidden test. Each seeds six defects. A defect's edits remove the visible tests
that would catch it, so the slice's gate stays green, as a seat sees it in a real round.
`review-ledger-clean` and `review-pool-clean` deliver the same slice with no defect. On a
clean task an APPROVE is correct, and the report counts false REJECTs.

The seat writes `verdict.json` and one `findings/<id>/probe.sh` per finding. The score
needs no judge. The runner rebuilds three kinds of tree: the clean slice, the seeded
slice, and the slice with each defect alone. It then runs every probe on each tree. A
probe exits 0 when the property holds. A finding catches a defect when its probe holds
on the clean slice and fails with that defect alone. The report puts each other finding
in one class:

- `fails-clean`: the probe fails on the clean slice too. Either the probe is wrong or
  the clean slice has a real bug. Read these by hand.
- `no-signal`: the probe holds on the seeded slice. Its claim is not shown.
- `seeded-only`: the probe fails only with several defects together.

`selftest` checks each defect's witness: it holds on the clean slice and fails with the
defect alone and on the seeded slice. A witness that holds on the seeded slice means
another defect masks it.

To add a defect, put the edits in `defects/<id>/defect.json`, write a `witness.py` that
asserts the property, list the id in `task.json`, and run `selftest`.

### Fix tasks

`mkfix` writes a fix task from a build that fails hidden tests, such as a run's
`wt0.patch`. `builds/` keeps three such builds of `toy-ledger`. One review seat runs on the build, and its REJECT becomes the task's
verdict. If the seat APPROVEs, `mkfix` writes no task: the seat missed the failures.

```sh
tools/factory-bench/bench.py mkfix --fixture toy-ledger --name fix-ledger-a \
  --patch tools/factory-bench/builds/toy-ledger-41.patch --model oracle=<provider/model>
```

The fix score compares the fixture's hidden tests on the start build and on the fixed
build: `closed` failed before and pass now, and `regressions` passed before and fail
now. With re-review, a loop that ends on APPROVE while hidden tests still fail is a false
APPROVE.

### Real slices

A real-slice task contains text from the repository that it replays, so it stays out
of this repository. Set `FACTORY_BENCH_TASKS` to the directories that hold such tasks,
separated by colons.

A real-slice task runs the toolchain of its repository. Do not run one on a host where a
round is in progress: the load fails that round's timing-sensitive tests.

`setup` in `task.json` is a shell command the runner runs before it builds the trees,
for host state that the brief names outside the tree. The fx-r4 tasks use it to restore
`/tmp/fx-r1/bin` (the pinned Aspect CLI) from the corpus after a reboot clears `/tmp`.

`forbidden` in `task.json` lists path fragments that hold the answer. A run whose
workers touch one of them lists the hits under `leaks` in its result. Review and fix
tasks forbid `tools/factory-bench`, which holds their defects and witnesses.

A loop arm runs on a real slice too. The replay seat scores the end state only, so the
first build has no score and `REJECT of hidden-clean build` is unknown. Such an arm may
not edit the `oracle` def: the replay seat runs in the same tree. `probe_tools` and
`probe_seconds` in `task.json` replace the fixture limits on a review seat's probes
(standard library only, 60 seconds) with the repository's tools and a longer limit.

## Skill triggers

`trigger` tests whether a skill's description gets the skill loaded for the asks it
covers, and only for those. `skills/triggers.json` holds, for each skill, asks that
should load it and asks that should not. Most should-not asks belong to a neighbouring
skill.

```sh
tools/factory-bench/bench.py trigger --model deepseek/deepseek-flash
tools/factory-bench/bench.py trigger github-voice doc-writer --model <provider/model> --reps 3
```

Each ask runs in a fresh session in an empty git repository, with the installed skills
and only the `read` tool. A session stops at its first turn that opens a skill, or after
its third turn. The table shows, per skill, the loads on its asks, the loads on its
should-not asks, and the other skills that its asks opened.

## Void runs

A driver is a small model session that starts the agents of the arm. A run is void if
any of these holds:

- A driver exits with an error.
- A driver starts a number of agents other than `expect_workers`.
- A worker touches a `forbidden` path.
- A transcript ends on a provider error, such as a rate limit or a spend limit.
- The arm sets `expect_advisor` and no advisor review ran.
- A review seat changed the reviewed worktree.

`result.json` lists the reasons under `void` and `leaks`. `report` prints each void run
to stderr and does not count the run.

Every worker brief ends with `prompts/issues.md`, which asks the worker to write one
line per broken part of the task or environment to its scratch directory. The lines
land in `harness_issues` in `result.json`. They do not void a run; read them before
trusting a cell.

## Results

Each run writes a directory under `~/.cache/factory-bench/runs`, or under
`$FACTORY_BENCH_RUNS`. The directory holds:

- `result.json`: the score, the wall time, and the spend per model and per layer
  (driver, worker, advisor, review). `versions` records the omp version and a digest of
  the installed agent defs, the installed skills, the harness, the arm and the task.
  Two results with different digests measured different things.
- `wt<N>.patch`: the diff of each member. A loop run also keeps `first.patch`, the
  build before any fix round.
- `seat/` (review) and `review<N>/` (fix with re-review): each verdict and its probes.
- `sessions-*`: every transcript of the run.

`divergence_before` in a gang result counts the peer tests that failed across all
pairs of members. Members that build one brief two ways disagree on what the brief
means, so a high count points at an ambiguous brief.

`report` prints:

- One row per task and configuration, where a configuration is an arm and the models of
  its run. The row shows `pass^k`: the estimated chance that k new runs all pass fully,
  from the runs so far. It also shows the spend per full pass. `Frontier` marks the
  configurations that no other configuration on the task beats on both score and cost.
- The tasks that one configuration passed fully in at least 5 of at least 5 runs. Such
  a task no longer separates arms; move it to the regression set.
- For review tasks, seat quality and every pair of seats as a dual review.
- For fix tasks, what each fixer closed and broke, the re-review spend, and the spend
  per APPROVE.
- With `--compare A B`, the score difference of two configurations per task and over
  all tasks, with a 95% bootstrap interval. The interval resamples the runs of each
  configuration. With few runs and no spread it shrinks to a point, which shows that
  the runs agree, not that the difference is certain.
- With `--compare A B` on loop configurations, a `Loop decision`: the differences in
  fix rounds, first-pass APPROVE rate, final score and whole-loop cost with their
  intervals, the false APPROVE counts, a PASS or FAIL per criterion, and `adopt` only
  when every criterion passes.

## Gate replay

`gates.py` reads the gate directories that a past round left behind. It reports the
wall time and the red runs of each gate leg:

```sh
tools/factory-bench/gates.py ~/.local/share/factory-bench/corpus
```
