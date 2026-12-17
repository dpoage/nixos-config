# Hill climb: user interface

No benchmark measures visual quality, so a vision-model judge compares screenshots in
the user's place. The judge is used only after it agrees with the user's own choices
often enough.

## Build the scorer (setup)

1. **Capture command.** One command that renders a commit and writes one screenshot
   per screen. Fix the screens, the states, and the viewport sizes. Use fixed data
   and turn off animation, so that two captures of one commit are the same.
2. **Required content.** The elements and functions that every variant must keep,
   and the command that checks them. The existing test suite is part of this check.
3. **Criteria.** Named criteria, each written as a question about two screens: "On
   which screen is the primary action easier to find?" Prefer criteria that a person
   can check, such as visual hierarchy, alignment, consistent spacing, and legible
   contrast. Add a criterion of feel only when the user asks for it.
4. **Calibration.** Do the procedure below before the freeze.

Put the capture command in the public directory.

Launch values for this case:

- **Margin**: by how many comparisons one commit must lead to beat another. Propose
  a margin that grows with the number of screens and criteria. The minimum is 1.
- **Calibration pairs** and **agreement rate**: propose at least 20 pairs and at
  least 80%.

## Judge two commits

A judge is a separate vision-capable agent. It gets two screenshots as images and one
criterion. It does not know which screenshot is the current best or what changed.

For each screen and each criterion:

1. Ask a judge with screenshot X first and screenshot Y second. Tell the judge to
   write its analysis first and its choice last.
2. Ask a new judge the same question with the order reversed.
3. If the two answers name the same screenshot, that screenshot wins the comparison.
   If they do not, the comparison is a tie.

Commit X beats commit Y when the wins of X exceed the wins of Y by the margin. One
pass is this whole procedure with new judges.

## Calibration

Fix the two calibration values before the user sees a pair.

1. Start climbers to make variants of the target screens: clear improvements, clear
   degradations, and alternatives of similar quality.
2. Show the user the pairs, one pair at a time, in random order. The user picks the
   better screen of each pair.
3. Judge the same pairs.
4. The judge agrees on a pair when its result names the screen that the user picked.
   A tie is not an agreement.
5. If the agreement rate fails, change the criteria or the judge prompt with the
   user. Then calibrate again on new pairs.

If the judge does not pass, do not start the climb. Tell the user that this judge
cannot stand in for them on this target.

## Score a step

1. Reject a variant if the capture command fails or the required content check fails.
   This is also the seed check for a restart.
2. The current best is the champion. Judge each remaining variant against the
   champion. A variant that beats the champion twice, in two separate passes, becomes
   the champion.
3. If the champion at the end is a variant, keep it.

## Compare peaks and the target

The new peak wins only when it beats the best peak in two separate passes.

State the target as a result against the baseline screens, for example "wins every
criterion on every screen". After each kept step, judge the new best against the
baseline to decide the target.

## Gallery

Write the gallery to `gallery/` in the run directory as the climb proceeds:

- The screenshots of the baseline, of each kept step of each climb, and of the best
  peak.
- `index.html`, which shows them side by side for each screen, in that order.

## Why the judge works this way

- A judge that gets a short A/B question picks by position: the second position in
  70–100% of comparisons in one study
  (<https://aclanthology.org/2026.groundlm-1.61/>). Hence both orders.
- Untrained judges agree with designers near chance. Designers agree with each other
  more on criteria that can be checked (<https://contralabs.com/research/design-crit>).
  Hence calibration and checkable criteria.
- Models score a screen better than they diagnose its defect
  (<https://arxiv.org/abs/2609.34854>). Do not use the judge's analysis to choose the
  next change.
