# Hill climb: performance

A variant is kept only when it passes four gates in order. A faster benchmark alone
proves nothing: a climber wins it by dropping an edge case, by fitting the benchmark
input, or by luck in a noisy measurement.

## Build the scorer (setup)

1. **Metric.** State what the benchmark measures, the unit, and the direction: for
   example wall time in milliseconds, lower is better.
2. **Public workload.** Inputs that represent the use the user cares about. Put the
   public workload, the benchmark command, and the test command in the public
   directory.
3. **Held-out workload.** Different inputs from the same use, kept in `scorer/`. If
   a generator makes the workload, draw a new held-out seed for each comparison.
4. **Frozen reference.** Build the baseline commit once and keep the build in
   `scorer/`. The frozen reference defines the correct output.
5. **Differential check.** A generator that makes randomized inputs from a seed, and
   a harness that compares the output of a variant with the output of the frozen
   reference. Define with the user what "the same output" means when the output has
   floating-point values or an unspecified order.

Launch values for this case:

- **Runs per comparison**: how many times each of the two commits runs.
- **A/A repeats**: how many A/A tests measure a noise floor.
- **Differential inputs**: how many randomized inputs one check uses.

## Compare two commits

1. Use one machine for the whole run. Do not measure while a climber is running.
2. Alternate the runs of the two commits: first, second, first, second.
3. Compare the medians. A difference, and so a noise floor, is a fraction of the
   better median.

## Noise floor

An A/A test compares a commit with itself by the procedure above. The noise floor of
a commit is the largest difference in any of its A/A tests. Measure one noise floor
on the public workload and one on the held-out workload. Measure both for the
baseline at setup, for the current best after every kept step, and for a seed when
it is accepted.

## The four gates

Apply the gates in this order. Stop at the first gate that a variant fails.

1. **Tests.** The existing test suite passes.
2. **Differential check.** Every output matches the frozen reference. Use new seeds
   in each step.
3. **Public benchmark.** The variant is better than the current best by more than
   the public noise floor of the current best.
4. **Held-out benchmark.** The same rule on the held-out workload and its noise
   floor.

If more than one variant passes all four gates, keep the variant with the best
held-out median.

The seed check for a restart is gates 1 and 2.

## What a climber learns

A brief may contain the public numbers of the current best. For a rejected variant,
a brief contains only the name of the gate that failed. A brief never contains a
held-out number or a held-out input.

## Compare peaks

Compare the new peak with the best peak on the held-out workload. The new peak wins
only when it is better by more than the held-out noise floor of the best peak.

## Target

State the target as a value of the metric on the held-out workload.
