# Proposal: process lessons from rounds otel-r1, fx-r1, fx-r2 and fx-r3

Status: suggestion, not applied. Every item names its target file under
`modules/personal/dotfiles/` and the evidence behind it. Per oracle-rounds R9, an edit needs
ledger evidence or a second occurrence; items with one occurrence are marked casebook.

Sources:
- the fx-r1 promotion list, `/tmp/fx-r1/promotion-list.md` (architect FxArch1, 2026-11-18);
- `the_cloud/.cache/lessons-otel-r1.md` (2026-11-17), which was never applied;
- arbiter rulings in `the_cloud/.cache/handoff-fx.md`.

Beads are in the_cloud's bd. PRs: #10220 (otel-r1), #10235 (fx-r1) and #10261 (fx-r2). fx-r2 sources: `/tmp/fx-r2/cp3.md` and `/tmp/fx-r2/handoff.md`.

## Edits with two occurrences (meet R9)

1. **Polish must not change code.** In fx-r1, the polish brief allowed code items, and 0b50bd78f changed Go code (C2/C5/C6). The arbiter reverted the changes and turned the nits into bead the_cloud-95e.20. In otel-r1, the compactor dropped exported doc contracts (DocTruth REJECT B5a-d at 0f3b0b87c).
   - Target: `agents/skills/oracle-rounds/procedure.md`, step 10.
   - Add: "Polish verifies that `git diff -U0 <pre-polish>..<tip> -- '*.go'` changes only comment lines. A code nit becomes a bead, never a polish edit. Every behavior sentence of an exported doc comment at the pre-polish hash survives, or is removed as false with a probe."
   - Add: "Polish and compactor passes run on `implementer`, split per file above ~1.5k comment lines." (otel-r1: `task` agents ran out of context twice.)

2. **Doc text may claim only what is true at the slice's own commit.**
   - fx-r1: S1 shipped timeline.md:552-553, which described S2's behavior; both S1 seats REJECTed it.
   - fx-r1: polish added a byte-order sort claim that the out-of-range time object breaks (DocTruth B1).
   - Target: `oracle-rounds/procedure.md`, Brief checklist.
   - Add: "Every sentence a slice adds is true at that slice's commit, and each has a probe. A sentence about a later slice lands with that slice."

3. **"Every path" invariants list paths by what is reachable, not by name.**
   - fx-r1: the S1 brief listed three Fluentd store paths and missed the exported embedded `Collector.Append` (bead the_cloud-p0p).
   - fx-r1: the premortem's D-PB1 found that the pull-site grep missed `tap.Messages()`.
   - Target: `oracle-rounds/procedure.md`, Brief checklist ("one owner" bullet).
   - Add: "For an invariant over every path, enumerate the paths with rg over everything exported that reaches the state, embedded fields included, and list each hit."

4. **Leaks into host /tmp.**
   - fx-r1: S4SeatA B1. Instrumented atoms left `/tmp/coverage*` and `/tmp/ignored*` behind, because only COVERAGE_DIR was forwarded.
   - fx-r1: S2SeatA SCOPE-A. Under `bazel test`, TMPDIR is not TEST_TMPDIR (bead the_cloud-eaa).
   - Targets: `oracle-rounds/procedure.md`, Brief checklist; `agents/skills/bug-hunt` (new family).
   - Add: "A slice that starts processes or writes files carries a leg that counts the run's new host /tmp entries before and after; the count must be 0." Bug-hunt family: "artifacts outside Bazel-managed dirs".

5. **Name the repo's lint-suppression mechanism in the brief.**
   - otel-r1 S1a: the implementer hand-wrote a parser to dodge contextcheck, then hid calls behind function values.
   - otel-r1: the arbiter first accepted the parser, then reversed.
   - fx-r1: the gate also had to name nogo as the Go lint, because `aspect lint` has no Go aspects.
   - Target: `oracle-rounds/procedure.md`, Brief checklist.
   - Add: "Name the repo's suppression mechanism (the_cloud: `tools/nogo/config.json` `exclude_files`; contextcheck's `//nolint:contextcheck` FuncDecl directive) and the analyzer that actually runs for the language. Indirection that hides calls from an analyzer is a REJECT."

6. **Gate counts and the consumer set.**
   - otel-r1 PB-8: PASS counts need `--test_arg=-test.v`.
   - fx-r1: every gate stated its exact expected PASS count (550 → 551 → 573 → 574 → 591).
   - otel-r1 and fx-r1: deriving consumers with `rdeps` found 4 targets the hand list had missed.
   - Target: `oracle-rounds/procedure.md`, the "verify the gate" bullet and step 8.
   - Add: "The gate states the exact expected top-level PASS count (base plus net new Test/Example functions, counted with `-test.v`). A mismatch is a red leg."
   - Add: "Derive the consumer set with `bazel query --keep_going 'kind(\".*_test\", rdeps(//..., <lib>))'`, never a hand list."

## Edits with one occurrence (proposed, below the R9 bar)

7. **Review the integration-merge hash.** fx-r1 merged S1, S4 and S2 with the feature tip that had moved, and the seats judged the merge hash.
   - Target: `oracle-rounds/procedure.md`, step 6 and Round board.
   - Add: "When the feature branch moved after a slice branched, gate and review the integration merge hash; a standing authorization names that hash."

8. **Doc-derived decoder for a wire format.**
   - fx-r1 R7: a decoder written from docs/harnesses.md alone decoded 302 lines.
   - That decoder, and S2SeatB separately, found the same undocumented `$map` key rule.
   - Target: `agents/skills/interface-contract`.
   - Add: "A wire-format doc is accepted only when a decoder written from the doc alone decodes a real run with no inferred rule."

9. **No repo-wide git admin commands.** S2SeatA ran `git worktree prune` on the shared repo; it was harmless, and the arbiter ruled it out.
   - Targets: `omp/agents/oracle.md`, `implementer.md`, `implementer-max.md`, under Conduct.
   - Add: "Never run repo-wide git admin commands (worktree prune, gc, remote, config) on a shared repository."

10. **Flake disposition.**
    - fx-r1: messaging_test was disposed of with a base reproduction (2/10 failing on base, 3/10 on the tip) plus `deps` closure ∩ diff = ∅ (bead the_cloud-cej).
    - Target: `oracle-rounds/procedure.md`, step 8 red-leg dispositions.
    - Add: "infra/flake = reproduced on base with the same flags, plus a closure check showing the diff does not intersect the target's deps."
    - fx-r2: the second occurrence, so this meets R9. messaging_test failed 2/2 on the S4 tip and passed 2/2 on base. `bazel query 'somepath(<target>, //common/go/atomtest/contract/...)'` came back empty, which decided it. fx-r2 also used a four-fact infra rule for load-induced timeouts: tip reruns pass, base passes, the timeout is in an untouched surface, and host load is recorded (tracking bead the_cloud-11p).
    - Add: "Rerun the red targets before the merge, not after." (FxArch2 merged S4 first, then reran.)

11. **A migrated assertion keeps a failing path.**
    - fx-r1 C2: S1's migration rewrote `appended <- tl.Append(...)` to `appended <- true`, which made `require.True(t, <-appended)` unable to fail.
    - Seat B rated it a nit; it surfaced in polish. Bead the_cloud-tqx (`escaped-from:fx-r1`).
    - Target: `oracle-rounds/procedure.md`, Brief checklist (preserve and migration slices).
    - Add: "Every rewritten assertion keeps a mutant that turns it red. The reply lists rewritten asserts whose operand became a constant."

12. **Premortem family T (type weakness).**
    - otel-r1: it found the five-shape window encoding and a missing seam construction path before any code was written.
    - fx-r1: it found PB-6 and PB-7 (nil Surface, exit-state variants).
    - That is two rounds, so this meets R9.
    - Target: `agents/skills/premortem`.
    - Add family T: an optional family for any plan that adds a domain type or seam.

13. **`bd update --set-labels` drops other labels.** fx-r1 lost `round:fx-r1` on the round bead and restored it. Separately, the slice beads br9.1, br9.3 and br9.4 kept `dispatch:gating` after their merge until the arbiter set them.
    - Target: `oracle-rounds/procedure.md`, Round board.
    - Add: "Round labels are written with `--add-label`. The `merged` row is written before `bd close`, and the arbiter checks it at CP3."

14. **Measure a brief's premises before dispatch.** This meets R9: fx-r2 had three occurrences, and the arbiter added two more.
    - S0 K3, S3 V4 ("red on base", which wasn't red) and S4 ("the observer's existing gRPC call records", when grpccalls.go kept only violation errors). Each premise was false and was found only by the implementer mid-slice.
    - Arbiter: I required a schedule-manager manifest row in the shared contract test without checking. Three untagged unit tests already loaded that manifest, and I reversed the ruling a round-trip later. I also first kept S4's temp+rename write on an unprobed "bazel collects outputs on TIMEOUT"; the probe confirmed it.
    - Targets: `oracle-rounds/procedure.md`, Brief checklist; `arbiter-architect`, ruling step.
    - Add: "Every factual premise in a brief or a ruling (red on base, an existing API or record, who already pins a behavior, what a tool does on failure) carries the command that measured it. An unmeasured premise is a probe, not a fact."

15. **The persistent-shell `set -e`**, promoted from the casebook. It happened in fx-r1 (skipped bookkeeping) and again in fx-r2 (a gate started late).
    - Target: `omp/agents/architect.md`, under Conduct.
    - Add: "Never `set -e` in the persistent shell. Run strict scripts as `bash -e script.sh`, or in a subshell."

16. **Route prose findings to polish, never to a fix round.** fx-r2: the arbiter sent S1's prose-only B1 into a fix round, which cost a full gate and re-seat for a doc line. A standing CP2 authorization then made the rule explicit.
    - Target: `arbiter-architect`, ruling step.
    - Add: "A REJECT whose blockers are all prose goes to polish. A fix round needs a code finding."

## fx-r3 additions

Sources: `/tmp/fx-r3/cp3.md` (promotion items 1-14, premise ledger a-e), and `/tmp/fx-r3/handoff.md`. PR #10266.

17. **Item 14 (measure premises) recurred: two arbiter rulings and two plan texts.**
    - D9 condition P7: I required behavior on a path with no consumers and later withdrew it.
    - S6 B2: I ruled "reply-only" without checking. Seat B then showed the union was fx-r2's shipped semantics, pinned by three pre-round tests, and I reversed.
    - Seam H's text silently changed shipped semantics.
    - S4's P2 ("topic exists at the check") allowed a lossy pre-check.
    - Add to `oracle-rounds/procedure.md` step 3: "A seam rule that restates base behavior cites the base probe." Add to the brief checklist: "State a recording property by the store's own outcome, not by a precondition."
18. **A red in the round's own new test is not presumed a load flake.** Reproduce it 20x at base and at tip, then classify (95e.36: an injected delay reproduced it; it was a real wait bug). Target: `oracle-rounds/procedure.md` step 8.
19. **Red definitions for consumer targets.** "Flake = base repro + empty somepath" can never hold for an atomtest consumer. For a consumer target, the rule is a base repro at the round base with the same signature, and somepath is recorded, not required. Target: step 8.
20. **Thrash fix briefs take property form.** S6 round 2 closed on a table of requester x reply outcome with one mutant per early return; round 1 had fixed only the cited example. Target: step 7, Thrash. This meets R9 with fx-r2's D1 loop.
21. **A "host failure" disposition needs a root cause.** fx-r3: the Postgres "load" reds were a testcontainers leak with Ryuk disabled. 197 containers exhausted the uid's 200 kernel keys (bead the_cloud-14p). An age-only reap (>60m) plus a split PG leg at jobs=2 cleared them. fx-r2: the lint and format "host failures" each had a fixable cause (casebook entry below). Target: step 8.
22. **Record wall time and load per gate for any target near its size limit.** harness_test reached 48.4s of 60s, and the cost of its tests was trimmed while every mutant stayed red. Per-gate recording then showed 27.8s max without extra runs. Target: gate guidance.


## Casebook only (one-off, host-specific)

- **Disk-aware scheduling.** /data hit 100% mid-round (fx-r1 S1). Each output base takes 5-8G. The arbiter removed 13 output bases of dead worktrees, freeing 54G. Expunge a worktree's output base when the worktree is torn down, and budget output bases before dispatching parallel seats.
- **gate.sh owners path.** gate.sh cd's into the worktree, so a relative owners path makes grep fail. The ownership leg then printed a false "scope ok" (fx-r2 feat gate). Resolve paths before `cd`, and treat a grep error as red.
- **Kill by pattern.** FxS3 used `pkill` with a name pattern (fx-r2, recorded on the_cloud-jqf.6). The lane rule already forbids it, so no edit is proposed.
- **Stacked polish base.** When the previous round isn't on main, the polish diff base is the previous round's tip, not main's merge-base (fx-r2 ran it as 645c2b3bb...).
- **Architect budget stop.** FxArch2 stopped on its request budget after S4 merged. A successor architect finished the round from the tail of the round handoff file with no loss. The handoff file's "next steps" block was enough.
- **CI-exact lint and format on NixOS.** fx-r2's CP3 accepted `aspect lint` and the default `aspect format` as "host failures". The arbiter took that shortcut and later undid it. Both run clean here with two host shims (fx-r2 tip 428dbae47: lint passed with no findings, and format, buildifier and lint all exited 0):
  - ty's `run_shell` sets no PATH, and NixOS bash defaults PATH to `/no-such-path`. Fix: put `build --shell_executable=/tmp/fx-r1/bin/bash-withpath` (exports PATH=/usr/bin:/bin) in the worktree's gitignored `.bazelrc.user`.
  - The hermetic OTP build needs OpenSSL in standard locations. Fix: `/tmp/fx-r1/bin/aspectw-ssl` runs bwrap with `--tmpfs /usr` and binds the Nix openssl include and lib dirs at /usr/local. Run `bazelisk shutdown` first, because a server started outside the namespace never sees /usr/local.
  - Promotion candidate: a CP3 "host failure" disposition needs a root cause. Without one, it's a red.
- **Two architect budget stops in one round (fx-r3).** The second stop dropped a loop-cap escalation and left a final gate unfinished on an unpushed merge. The arbiter ruled from the final report, and a successor finished the round. A gate that died is not evidence: re-run it on the final tip.
- **Crossed IRC messages.** The architect applied an arbiter ruling that the arbiter's next message had already reversed (S6 B2). When a reversal crosses an action, the reversal names the revert check: pre-round asserts must be byte-identical, checked with `git diff`.
