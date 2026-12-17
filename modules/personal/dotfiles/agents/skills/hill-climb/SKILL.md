---
name: hill-climb
description: Use when the user wants one target improved as far as it will go by an agent that runs unattended for hours — an algorithm or implementation climbed on measured performance, or a user interface climbed on visual quality. Covers the attended setup that builds and freezes a scorer, the unattended loop (several variants per step, keep the best, restart on a plateau, stop on a stated target or time limit), and the two scorers. Trigger on "hill climb this", "climb this", "make this as fast as it can get", "make this UI as good as it can get", "leave it running and keep improving it". Not for a single fix, a known optimization, or a design review.
---

# Hill climb

A hill climb improves one target by repeated steps. Each step makes several variants
of the current best, scores them, and keeps a variant only when it scores better.
The agent that makes variants never controls the score.

A run has two phases. The setup is attended: the user approves the scorer. The climb
is unattended: it asks the user nothing.

Read the case file for the target before the setup:

| Target | File |
|---|---|
| Algorithm or implementation, climbed on performance | `skill://hill-climb/performance.md` |
| User interface, climbed on visual quality | `skill://hill-climb/ui.md` |

## Roles

- **Driver.** The session that loads this skill. The driver does the setup, holds
  the scorer, scores every variant, and decides what is kept. The driver writes no
  variant, in the setup or in the climb.
- **Climber.** A subagent that the driver starts for one variant. The climber edits
  the target in its own worktree and commits. Its own measurements decide nothing.

## Directories

Use three directories outside the target repository. None is inside another.

| Directory | Contents | Who reads it |
|---|---|---|
| Run | `scorer/`, `scorer.sha256`, `state.md`, `gallery/` | Driver, and the user at the end |
| Public | What the case file lets a climber use | Driver and climbers |
| Work | One git worktree per climb and per variant | Driver and climbers |

A brief names the public directory and one worktree. A brief never names the run
directory.

## Setup (attended)

1. Build the scorer in the run directory as the case file describes.
2. Fix the launch values below and the values that the case file lists. Propose each
   value and its reason. The user decides. Never choose a value alone.
   - **Target**: a result the scorer can decide, for example "under 2 ms".
   - **Time limit**: the wall-clock duration after which the run stops.
   - **Variants per step**: how many variants each step requests.
   - **Plateau length**: how many steps in a row without a kept variant end a climb.
   - **Editable paths**: the only paths a climber may change.
3. Score the baseline commit. If the scorer cannot score it, repair the scorer.
4. Show the user the scorer, the values, and the baseline score. Get approval.
5. Freeze the scorer:

   ```bash
   cd <run> && find scorer -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum > scorer.sha256
   ```

6. Write the values, the baseline commit, and the start time to `state.md`. The
   start time is the moment of approval.

Do not start the climb without a target, a time limit, and the user's approval.

## Climb (unattended)

Never commit to a branch that the user has checked out. Climb `n` is the branch
`climb/<name>/<n>`. Variant `i` of a step is the branch `variant/<name>/<n>-<i>`.
Climb 1 starts at the baseline commit. Repeat this step:

1. Stop the run if the current best meets the target or the time limit has passed.
   A step that has started finishes first.
2. Verify the scorer. If the command prints a difference, stop the run.

   ```bash
   cd <run> && find scorer -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | diff - scorer.sha256
   ```

3. Start one climber per variant, all from the current best of this climb. Give each
   climber a different idea. The brief contains the idea, the worktree, the editable
   paths, the public directory, and the tried ideas from `state.md`.
4. Wait for every climber to finish. A climber that commits nothing made a rejected
   variant.
5. Reject a variant that changes a path outside the editable paths:

   ```bash
   git diff --name-only <current-best> <variant>
   ```

6. Score the other variants as the case file describes. Write each result to
   `state.md` as soon as it exists.
7. If a variant beats the current best, squash the best variant onto the climb
   branch as one commit and set the plateau count to 0. If no variant does, add 1 to
   the plateau count. A tie is not a win.
8. Remove the worktrees and the branches of the variants.

## Restart on a plateau

A climb ends when the plateau count reaches the plateau length. Its last kept commit
is its peak. A plateau ends a climb, never the run.

1. Start climb `n+1` from the baseline commit, not from the peak.
2. Request a seed: a design that differs in kind from the design of every earlier
   climb. For performance that is a different algorithm or data structure. For a UI
   that is a different layout concept.
3. Accept the seed if it passes the seed check in the case file. A seed is allowed
   to score below the baseline.
4. Climb from the seed with the same step.
5. When the climb ends, compare its peak with the best peak as the case file
   describes. Point `climb/<name>/best` at the winner.

When the run stops during a climb, the last kept commit of that climb is its peak.
Do item 5 for that peak.

## State

The driver runs for hours and loses raw context. `state.md` is the record that
survives. It holds the launch values, the start time, the baseline commit and score,
the current climb with its best commit and plateau count, each finished climb with
its design and peak, the current noise floors, and one line per tried idea with its
result.

If the driver's context is new, read `state.md` and continue from the current step.

## End of a run

Tell the user where these results are:

- `climb/<name>/best`: the best peak, with one commit per kept step.
- `climb/<name>/<n>`: every climb.
- The baseline score and the best score from the same scorer.
- For a UI, the gallery.
