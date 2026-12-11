# Each property is a class of inputs

A reviewer probes the neighbours of every example in the brief, and each one that fails costs a
fix round and a re-review, which is several times the cost of your build. Before you commit, go
through the brief's numbered properties one at a time. For each, list the class of inputs it
covers beyond the brief's examples (every type and shape the rule rejects, each bound at minus
one, exact and plus one, ties at every level of an ordering, very large and zero values in
arithmetic, every rejecting path of a call that must change nothing) and run at least one
member of each that your tests do not already cover. Fix what fails and keep the test.

