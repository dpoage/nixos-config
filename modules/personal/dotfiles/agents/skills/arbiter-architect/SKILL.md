---
name: arbiter-architect
description: Use when a session will drive an epic of many oracle-gated development rounds. Each round goes to an architect subagent that holds all its detail (briefs, oracle transcripts, fix loops, diffs), so the session keeps only scope, rulings, and checkpoint summaries and lasts across the whole epic. The session acts as arbiter — approving scope, authorizing merges at checkpoints, and independently auditing each PR-ready result. No PR is opened without explicit user instruction. Trigger when the user asks to work through an epic, drive all of these issues, run a round through an architect, arbitrate rather than orchestrate, or run multiple concurrent rounds; also when a direct session heads into another round with its context already heavy.
---

# Arbiter / Architect Rounds

An architect subagent runs each whole round under `skill://oracle-rounds`. You are the
arbiter. You approve the plan at CP1, authorize merges at CP2, and audit the PR-ready
result at CP3. You are responsible for the architect's actions. Neither of you opens the
PR or touches main. The PR is opened only on the user's explicit instruction.

The `oracle-rounds` rules (R1–R10 in its `SKILL.md`) bind the architect and you. This
file adds only what the arbiter does.

## Why the architect exists

One round leaves hundreds of thousands of tokens of detail: map drafts, briefs, oracle
transcripts, fix lists, diffs. One round fits in a session; five rounds do not. The
architect holds a round's detail and drops it when the round ends. You keep only what
must last across rounds: the user's intent, scope, rulings, and the outcome ledger.

## When to use which topology

| Round character | Topology | Reason |
|---|---|---|
| An epic of several rounds in lanes with a proven process: bug clusters, release plumbing, performance, robustness | Arbiter + architect | Each round's detail stays with its architect, so the session survives the epic |
| A single round, or work that needs design judgment and taste: product semantics, defaults, surfaces users learn, audit interpretation | Direct `oracle-rounds` | A second orchestration layer adds nothing to one round. Taste comes from reading raw oracle evidence and redirecting mid-flight |

Every layer is a handoff that loses context. Your review of oracle evidence is a third
look by the same model family at the same probes. You earn your place by ruling on
scope, necessity, product questions, and tiers, not by re-deriving what the oracles ran.

If a direct session heads into another round with its context already heavy, hand the
remaining rounds to an architect. Put the rulings and scope that carry over in the first
spawn brief.

Run several architects at once only on fully disjoint lanes: different subsystems,
different beads, no shared files, and no shared unlanded base. A lane that builds on
another lane's unmerged work is coupled to it whatever files each touches: it inherits
the other lane's late fixes as a merge, a re-measure, and seat deltas. Either sequence
the lanes, or have the dependent lane's CP1 name and price that reintegration slice.

Write the lane rules every concurrent architect shares (machine, locks, remote pool,
process rulings) in one lane file, and list it in the epic's handoff. Each rule in it is
a candidate for promotion at CP3.

## Spawning the architect

Spawn with `agent: "architect"`. The managed def (`~/.omp/agent/agents/architect.md`)
carries the charter, the checkpoint contents, and the escalation rules, and it autoloads
`oracle-rounds`. If the def is missing, restore it from nixos-config. NEVER substitute a
generic `task` worker.

The spawn brief adds only the round:

1. Bead IDs and scope; lane boundaries if other architects run concurrently.
2. Round-specific constraints and design directions.
3. The checkpoint protocol: report over hub and BLOCK for your reply at CP1, CP2, and
   CP3.

The def's escalation list is what you answer between checkpoints: destructive
operations, rule conflicts, a loop-cap triage (you rule the remedy before re-dispatch),
every `SCOPE:` item, product decisions, and mid-round scope changes. The def also limits
the architect to merge-conflict resolution and small integration glue. Audit against
exactly the def; it is what the architect was told.
An escalation ends with a Recommendation. Reply with a ruling: accept it, or rule
otherwise and say why.

Model strength per role is in the `oracle-rounds` procedure (Capability allocation). No
gate sits above you, so read raw evidence rather than trusting summaries.

## Checkpoints

The architect def lists what the architect sends at each checkpoint. This section lists
what you audit. Proceeding past a checkpoint without your reply is a violation.

### CP1: plan approval, before any branch or dispatch

- **Premortem.** It ran at the size the round's highest tier names. Open its matrix: rows
  are executed probes with the isolation stated, not family names. Every PLAN-BLOCKING
  item has a ruling: the plan was revised, or a probe shows the item does not hold.
- **Tiers.** Each slice's tier matches its file-ownership map by path and state. Bounce a
  slice filed below Heavy whose paths hit the Heavy trigger, owned by the `oracle-rounds`
  procedure tier table: "Persistent state, auth or money, activation ordering, rollout or
  migration, irreversible steps, cross-repo". Bounce a Docs slice that owns any
  non-prose file.
- **Slicing (R3).** Slices follow the module map, not the bead list. Disjointness holds
  by file and pipeline stage, and a disjointness failure was fixed in the map. Shared
  substrate is wave 0. Every seam has one owning slice and a contract record. No slice
  depends on another slice's unfinished output within a wave. For each slice, name the
  change kind of each property and check the procedure's step 3 split and caps.
- **Necessity (R2).** For every mechanism the plan adds, the architect can say what
  breaks without it. Bounce a plan that hardens a path with no shipped consumer, or
  that accommodates B when nobody priced a change to A. Discovered work is a new bead,
  never a bigger slice.
- **Criteria (R4).** Apply the falsifier to each criterion. A criterion shaped like a list
  of sites approves the fix rounds that follow it. Check that every domain term is
  defined, that each measurement criterion names its full path, workload, and machine,
  and that each user-facing artifact has a criterion read off the artifact.
- **Wired paths (R7).** Every slice whose consumer lands later has a named wired-path
  probe.
- **Accumulation.** If this subsystem has gained rules round over round and the last
  rounds' fix loops lived in their interactions, ask for a priced simpler alternative
  before approving another rule.

### CP2: merge authorization, per slice when its seats have returned

CP2 is a ledger check, not a re-review. Re-reading oracle transcripts adds a correlated
look, not evidence.

- Every slice to merge holds an APPROVE from each seat its tier names, bound to its merge
  hash, with a `Coverage:` line, a matrix file, and the seat's resolved model.
- Every REJECT ends in an APPROVE from the same seat.
- Every `SCOPE:` item has a recorded ruling. Every slice with two consecutive REJECTs
  from one seat has a recorded triage class and ruling.
- Every upheld code blocker names the check that closed its class (R10), the bead
  that will add it, or the sentence R10 allows and why no check holds the class.
  Every `PROSE:` item is on the polish list with its probe.
- Every contract revision was re-issued to both sides.
- Every reported deviation has your explicit ruling: accepted with a rationale, or
  bounced.
- **Sample one slice per round, chosen at random.** Open its matrices and its raw
  transcript. Rows are executed probes with observed results. The motivating scenario
  fails on base. Each new test's legs carry receipts as the `implementer` def defines
  them: "A receipt is the command and the last three lines of its output, verbatim; a
  return code alone is not a receipt." A fix-round commit carries the pair its
  `implementer-max` reply shows under `## Blockers`: the check red without the fix and
  green with it. A failed sample bounces that slice for a
  re-probe and opens a second sample.

Authorization covers merging slices into the feature branch, integration glue, and the
composition oracle with any integration fix round it triggers. It covers nothing else.

**Standing authorization.** Once the first CP2 audit passes, you MAY grant a standing
authorization for the rest of the round: a slice merges when every seat its tier names
APPROVEs, the scripted gate is green on the merge hash, and the consumer leg has no
red that belongs to the merge. The architect reports each merge in one line. Loop
caps, `SCOPE:` items, deviations, and product decisions still escalate at once. The random sample still runs
once per round. A blocking reply per merge costs a turn of arbiter latency on every
slice and buys nothing once the ledger checks pass.

### CP3: PR-ready report

Verify independently. Never accept the report alone:

```bash
git -C <repo> log --oneline <branch> -10   # slice merges present at the claimed tip
git -C <repo> diff -U0 <pre-polish>..<tip>  # every hunk is comment or prose only
git -C <repo> status --short               # user's main checkout untouched
git -C <repo> worktree list                # slice worktrees removed
bd show <bead>                             # design and findings recorded; scope beads open until on main
```

- A code hunk in the polish diff bounces CP3. The architect reverts it and, if the change
  is needed, routes it through the slice's rejecting oracle as a fix round.
- A missing composition verdict bounces CP3. "Each slice was reviewed" is not evidence
  about the composition, and nobody has reviewed the architect's glue.

The round is complete when your audit reconciles with the report point for point. Hand
the user the PR-ready branch and the draft PR text.

**Promotion.** Review the report's step 12 list against your own rulings and the lane
file. Apply the skill and def edits that meet R9's bar, or hand them to the user. A
ruling you leave in project notes is lost when the epic ends.

## Round board

The user watches each round on the round board, which the `oracle-rounds` procedure
owns: "One round bead, an epic, stands for the round. One slice bead, a child of the
round bead, stands for each slice." "Its status says whether the work moves.
`in_progress` moves. `blocked` waits for a ruling. `open` is not yet dispatched.
`closed` is merged." "The label `needs-human` says that the ruling must come from the
user." The architect writes the board. You do two things:

- When a ruling must come from the user, add the label before you ask:
  `bd update <bead> --add-label needs-human`. When the user answers, remove the label:
  `bd update <bead> --remove-label needs-human`.
- At each checkpoint, list the board:
  `bd list --parent <round bead> --all --flat --long`. Send the architect every bead
  that is `blocked` on a ruling you already sent, and every slice bead that the ledger
  shows merged and that is not `closed`.

## Arbiter conduct

- Act at rulings, gates, and escalations. If you dispatch implementers or re-run probes
  an oracle already ran, you have reverted to direct mode. Decide that explicitly.
- While the architect runs, do not read worktrees, diffs, or transcripts. Per round, read
  the three checkpoint summaries, one CP2 sample, the CP3 command output, and the board
  list at each checkpoint. If a ruling needs more, ask the architect over the hub.
- Record every deviation and its ruling in the round summary. Normally accept a
  self-reported deviation that survives oracle re-review.
- Keep the epic's handoff file (`skill://handoff`). List each running architect and the
  path of its round's handoff file under Agents. After an interruption, run the resume
  protocol before you message any architect.
- Your rulings are claims (R5). "The other gate already covers that class" is a
  hypothesis: probe it, or state it as unprobed.
- Status reports are claims too. Before you answer "how is it going", measure: branch
  hashes, ledger verdicts, running agents. Never report from the last message an
  architect sent.
- Estimate in review rounds, not in implementation time. Code is the short part; each
  fix round costs a fixer turn plus a seat re-probe. Give a range, state the last
  estimate's error, and name the round that could add another loop.
- Watch three failure modes. Curated summaries hide process softness; the CP2 sample
  counters that. Failures surface late; the checkpoints and the outcome ledger counter
  that. Contracts drift one level down; standing deviation reports counter that.
