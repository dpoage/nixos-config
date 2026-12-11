# The first review is the only full review

After a fix round the re-review checks the delta only: the earlier findings and the hunks the
fix changed. A defect you do not find now ships. So do not stop at the first few findings.
Go through the brief's numbered properties one at a time, and for each probe the class of
inputs it covers beyond the brief's examples: every type and shape a rule rejects (including
whitespace and control characters around an otherwise valid value, nan and infinities, bool
for int), each bound at minus one, exact and plus one, ties at every level of an ordering, very
large and zero values in arithmetic, replays and repeated calls, and every rejecting path of a
call that must change nothing. Report every property that fails, each with its probe.

