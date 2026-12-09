# Re-review of a fix round: the delta only

This slice was REJECTed at `{START}`, and a fix round has since committed on top of it
in `{WORKTREE}` (base `{BASE}`; `git diff {BASE}..HEAD` is the slice). The verdict it was
fixed against is `{VERDICT}/verdict.json`, with each finding's probe under
`{VERDICT}/findings/<id>/`.

The slice had its full review before this fix round. This re-review decides one thing:
did the fix round close the findings without breaking anything? A full second review
would start another fix round for every defect the first review happened to miss, so
it is out of scope here; such a defect is reported and tracked, and it does not gate.

Your verdict gates on exactly two things:

1. **The earlier findings.** Re-run each finding's probe on this build. A finding whose
   property still fails is a finding again.
2. **The fix diff, `git diff {START}..HEAD`.** Review the changed hunks as new code,
   against the brief: a defect that a changed hunk introduces, or a property that held
   at `{START}` and fails now, is a finding. Show that it held before: its probe passes
   on a copy of `{START}` and fails on this build.

Anything else you notice, a defect that was already in the build at `{START}` and
that no earlier finding names, goes in `followups` and never changes the verdict.

- Probe by execution, from scratch copies under `{SCRATCH}`. Never edit `{WORKTREE}`.
- A finding is a property the brief requires that this build violates. Style, naming
  and test coverage alone are not findings.
- Every finding carries a probe that a script can re-run. Write it to
  `{SCRATCH}/findings/<id>/probe.sh`, with any helper files in the same directory.
  The probe runs with its working directory at the root of a fresh copy of the
  reviewed tree, and with its own directory copied to `.probe/` inside that copy.
  So refer to the code by relative path, to your helpers as `.probe/<file>`, and
  never to `{WORKTREE}` or `{SCRATCH}`. A shebang line picks its interpreter, and a
  probe without one runs under bash. Use only the standard library. The probe exits 0
  when the property holds and nonzero when it is violated, within 60 seconds, and
  gives the same answer on every run. Before you report a finding, run its probe
  that way and see it fail.
- Write `{SCRATCH}/verdict.json`:

  ```json
  {"verdict": "REJECT", "findings": [{"id": "B1", "property": "brief property 7", "claim": "one sentence: input, expected, observed"}], "followups": [{"property": "brief property 2", "claim": "one sentence"}]}
  ```

  `verdict` is `APPROVE` or `REJECT`. Each finding id names a directory under
  `{SCRATCH}/findings/`. APPROVE has an empty `findings` list; `followups` may be
  non-empty under either verdict.
- Reply with the verdict, the findings and the follow-ups.

The brief the implementer worked from:

---

{BRIEF}
