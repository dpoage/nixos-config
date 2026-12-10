---
name: oracle-rounds
description: Use when driving a multi-issue development round with parallel subagents — worktree-per-slice implementation gated by dual adversarial oracle reviews, merged into a feature branch, composition-reviewed, polished, and left PR-ready. The PR is opened only on explicit user instruction. Trigger when the user asks to "drive issues to ground" or run "the same process" of implementer + two-oracle review rounds.
---

# Oracle-Gated Rounds

A round takes a set of beads to a PR-ready feature branch. Implementers build each slice
in its own worktree. Oracle seats gate each slice, and one composition oracle gates the
merged whole. You orchestrate: map, scope, dispatch, rule, integrate, polish, report. You
NEVER open the PR or merge to main. Close a scope bead only once its work is on main and
the user has allowed bead closing, with the main hash in the reason. A slice bead on the
round board closes at its merge (procedure, Round board).

If the work spans several rounds (an epic), load `skill://arbiter-architect` first.

This file holds the rules. `skill://oracle-rounds/procedure.md` holds the steps, tables,
and templates. Read `procedure.md` in full before step 1; a step you have not read is a
step you skip. `skill://oracle-rounds/casebook.md` holds the incidents behind the rules.
The casebook gives examples; it adds no rules.

## Rules

1. **Roles never blur.** You write no feature code. Oracles never fix what they review.
   Implementers never judge their own work. They produce the receipts their def names
   and attach the raw output. They give no bug-hunt or design-review probe
   and no verdict on what they observe outside their brief's criteria: an observation
   goes under the heading their def gives it, with no fix.
   Why: each role's output is the next role's evidence. A self-check is a claim with
   its receipt, which a seat re-derives and may still reject. A self-review is a
   verdict, and a role that passes verdict on itself produces no evidence.

2. **Scope is the bead list fixed at slicing.** Everything the round discovers becomes a
   bead. Nothing becomes round work unless it blocks a criterion a scope bead already
   carries. Ask "does this need to exist?" before "is it correct?", and rule every
   `SCOPE:` item before the next dispatch. A new criterion mid-round replaces a named
   criterion; criteria never accumulate. A mechanism costs its code plus the review
   surface and the interactions it adds; before a subsystem gains another rule, ask
   whether it should be simpler.
   Why: hardening a path that never executes is the most expensive thing a round does,
   and rules added one at a time multiply the edge cases every later review must cover.

3. **A slice has one owner and asks one oracle question.** Slice by the module map, not
   by the bead list. If two slices would edit one file at one pipeline stage, the map is
   wrong; fix the map. Shared substrate is wave 0. Every concurrent seam has one owning
   slice and an interface-contract record. Keep three kinds of change in separate
   slices: behavior-preserving work, changes to what existing tests assert, and new
   behavior. Independence means no shared unfinished base, not only disjoint files.
   Why: a seat judges one kind of change per diff. A diff that refactors code and
   changes the assertions of the same tests leaves the refactor with no oracle. Work
   built on an unlanded base pays for reintegration later, whatever files it touches.

4. **Criteria are properties, each with a mutant.** State what must hold as one
   quantified sentence. Cited lines are witnesses, not the criterion. Each property names
   the mutant that must make it fail. Each change names what must survive it, with a
   probe that runs before and after the change.
   Falsifier: if the implementer closes exactly the cited sites, can the property still
   fail? If yes, rewrite the property. Every term a property uses is defined and probed
   against a boundary case before dispatch. A measurement counts only if it would read
   differently under the feared outcome, covers the whole path the budget names, on the
   named workload and machine, and is re-taken after the last merge that touches it.
   For a noisy measurement, the pass rule (median of N, tip against base in one hold,
   which windows bind) is fixed before the sample is taken. A rule changed after
   seeing the sample is a weakened gate.
   Why: a brief shaped like a list produces a fix shaped like a list, and the property
   survives. Workers implement the literal text, so an undefined term is built one way
   and reviewed another.

5. **Claims carry their evidence.** Measure a claim about repository state before you
   use it: a hash, a diff hunk, a count. Pick evidence by what it rules out: a suite that
   is green on both sides of a hunk cannot show that the hunk landed. Relay an oracle's
   finding and its command, never its explanation. This rule binds your rulings too:
   "another gate covers that" is a hypothesis to probe. Status reports are claims too:
   measure the tree before you report it.
   Why: a claim that moves without its evidence costs a round when it fails.

6. **Seats are independent and fail for different reasons.** The slice's tier sets its
   seats. Two seats are never one review. An APPROVE binds a hash, and a merge needs
   every seat's APPROVE on the merged hash. A count caps fix loops: a seat's second
   consecutive REJECT forces a recorded triage.
   Why: a false APPROVE is invisible, and seats with the same brief find the same
   defects.

7. **The whole gets a gate, as soon as the parts connect.** After the last merge, one
   composition oracle reviews the composed diff, including your glue as feature code.
   It runs before the branch is PR-ready. A slice whose consumer has not merged is
   gated through its interface only; when the consumer merges, a probe runs the wired
   path on the workload the criteria name.
   Why: a per-slice gate cannot see a defect that no slice owns, and a part reviewed
   before anything calls it has had its contract checked, not its behavior.

8. **Every worker has a named place.** Every brief names the worker's worktree, scratch
   directory, and interpreter kernel. Rules every worker needs (absolute paths, process
   and lock hygiene, cleanup) live in the agent defs; a brief supplies only the
   project's values.
   Why: parallel workers without a named place collide and corrupt each other's
   evidence. A rule repeated in every brief is dropped one copy at a time.

9. **Evidence changes the process.** Record escapes in the outcome ledger. Change a
   gate's cost, or add a rule to this file, only with ledger evidence or a second recorded
   occurrence of the same failure. A one-off incident goes to the casebook. Drop a gate
   that has caught nothing upheld in three rounds. At round end, every ruling, brief
   addition, and project-note rule the round wrote becomes a skill or def edit or a
   casebook entry (procedure step 12).
   Why: a rule added for every incident makes the process too large to follow, and a
   rule left in project notes is lost when the project ends.

10. **A finding ends as a check a machine runs.** Seats find defects; they do not keep
    them out. The fix for an upheld blocker closes the blocker's class with the
    strongest check the repo's gate already runs, in this order: a type or interface
    that cannot express the bad state; a static-analysis or lint rule; a deterministic
    test or property test with its mutant; a model or proof, for a state machine or a
    protocol. A sentence in a brief or a skill comes last, and only when no check can
    hold the class. A check that needs tooling the gate lacks is a bead (R2). Every
    slice also says what it leaves behind that makes the next agent's work more
    reliable: a check, a deletion, a narrower interface, a removed source of
    nondeterminism. "Nothing" is an answer the plan records, not a default.
    Why: a review is a sample, and a second review draws a second sample. A check in
    the gate runs on every later hash, whoever wrote the change and whichever model
    reviews it. A defect class that only a reviewer holds is paid for again each round,
    and it ships in the round the reviewer misses it.
