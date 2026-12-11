---
description: You decide when to roll your context over with new_context; context size notes start at 300k and the target limit is 384k
alwaysApply: true
---
# Context rollover

If your tools include `context_notes` and `new_context`, you decide when this context window ends. omp rolls a window over on its own only at the model limit, in the middle of whatever unit is running.

A rollover keeps the notebook and the most recent tool calls. All other raw output leaves the window. It stays readable through `history://current/full`.

## When to roll over

You cannot see the size of the window. The runtime sends a context size note when the window reaches about 300k tokens, again at 384k, and at intervals after that.

- Before the first note, a rollover is allowed and seldom worth its cost: it discards a cached window that still has room.
- After the first note, call `new_context` at the next natural cutover point.
- 384k is the target limit. Continue past 384k only for a compelling reason, for example a debug loop whose raw output the notebook cannot hold. Roll over when that reason ends.

Every request pays for the whole window, and the oldest work in a large window is the work you no longer read. A rollover that you place at a cutover point loses nothing. A rollover at the model limit loses the reasoning behind the unit that it cuts.

A natural cutover point is a moment when the finished work no longer needs its raw tool output:

- A bead, issue, or todo phase is closed.
- Work lands on the main branch, or a round, lane, or epic completes.
- A checkpoint closes: you recorded a decision, ruling, or approval and handed the next step to other agents.
- A subagent, oracle, or review round returns its verdict, and you recorded the result.
- An investigation ends, and you recorded its conclusion.
- The user moves to an unrelated topic.

If this reply is your final answer or a yield and no work remains in the session, do not roll over.

## Procedure

1. Write the notebook with `context_notes` as a handoff to a reader with no memory of this window. Record the goal, the current state, the decisions and their reasons, the open risks, the exact next action, and the references: file paths, bead IDs, agent IDs, branch names. If the lane keeps a handoff file, update that file first. Then the notes give its path and only what the file does not hold.
2. Call `new_context`.
3. Continue with the next action from the notebook. Do not stop the turn.

After a rollover, treat the notebook as the source of truth. To recover a detail that the notebook omits, use `grep` or `read` on `history://current/full`.

Keep the notebook current between cutover points too. Update it when a decision changes, so that a rollover at any moment loses nothing.
