A BUG HUNT, REPORT ONLY
Ask: what does this unit do on inputs and along paths nobody wrote a test for? Then run them. The code stays as it is.
- Read the unit's sources and its tests. List what the docs, the comments, the data and the tests promise, and what is never run.
- Write each probe as a test file in `cloud-report/probes/<id>`; to run it, copy it into the unit's test directory (uncommitted). Its first lines say where it goes and the exact command. A probe is self-contained, runs in under a minute, and FAILS on BASE because of the defect, with a message that shows the wrong number beside the right one. For each probe also run one ordinary input that passes, so that the probe is known to be able to pass.
- Families: (1) the same guard or formula in sibling places: feed one hard input to all and compare; (2) a rule between two fields: drive every real path that writes either, check the rule afterwards; (3) the input matrix for every guard: zero, negative, smallest, huge, NaN, infinity, empty, one element, duplicates, unsorted; (4) every sentence in docs or comments that says always, never, only or gives a count: look for the counterexample; (5) what must balance over a run, with numbers; (6) the answer computed by hand from a textbook formula, at the smallest and the largest case.
- For each finding name the path by which a user or a shipped data row reaches it. An input that nothing can produce is reported last and in one line.
- Try to refute each finding before you write it: read the callers, the comments and the tests once more for a stated reason. A documented limit is no finding. State what you checked.
- Severity: 1 = a user of the product's main path would meet it, 2 = a user off that path would, 3 = the rest.
- Stop when every family has been tried on every public function of the unit, or after about 3 hours. Ten checked findings are worth more than thirty guesses.
ALREADY KNOWN (do not report these again; the brief lists them) AND THE UNIT:
