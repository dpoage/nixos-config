---
name: pattern-tickets
description: Use when filing, triaging, or fixing Pattern-Labs tickets — choosing the repo and tracker, or setting and auditing the Working Group on Pattern Project #44. Trigger on "file a ticket", "label with the workgroup", "fix my tickets", "which workgroup owns". Not for ticket text (`github-voice`).
---

# Pattern-Labs tickets

On GitHub, the workgroup is the **Working Group** field on Pattern Project #44, not a
label. The routing table lives in `skill://pattern-tickets/wg.py` (`WORKGROUPS`): the
repo gives the default workgroup. Ask the user when the subject does not match the
repo default, for example a robot network fault filed in apollo.

Pulse tracks work in OpenProject (`https://patternlabs.openproject.com`, project
`pulse-und-copilot`), with HTTP Basic `apikey:$(cat ~/.tokens/opapi)`.

## wg.py

`wg.py` needs `gh` with the `project` scope. `set` is a dry run without `--apply`. It
skips a field that has a different value unless you pass `--force`. It unarchives an
archived #44 item, updates it, and archives it again.

```bash
WG=~/.agents/skills/pattern-tickets/wg.py
$WG audit --author dpoage --workgroup vehicle-performance --state all
$WG set apollo#4194 logging#434 --apply
$WG set apollo#4320 --workgroup build-robots --status Done --apply
```

## Choosing a Status

Closed issues get `✅ Done`. For open issues, read the repo's beads (`bd list --all
--json`) and match a bead to the issue by title or `gh-<n>` external ref. An open or
deferred bead means `Backlog`. An `in_progress` bead means `In Progress` only if it
changed in the last month; otherwise ask the user. No bead means `Backlog`.

## Sweeping beads into issues

Beads are finer than issues. Map every non-closed bead to one top-level issue: an
existing issue on the same work, else a new issue per theme. Write the map as JSON
(`{"apollo#4618": ["apollo-d52.9", ...]}`), then run
`beads_sweep.py MAP.json --apply` from the repo that holds `.beads`. The tool
assigns you, keeps one comment per issue that lists its beads, and sets each bead's
`external_ref` to `gh-<n>`. Beads with a `gh-` ref are already swept.

## Filing a GitHub ticket

1. Search the repo for a duplicate.
2. Run `gh issue create -R Pattern-Labs/<repo>`. For a bug, add the repo's bug label
   (`Bug`, `Bug 🐛`, or `bug`) and a `Sev 1`–`Sev 5` label.
3. Run `wg.py set <repo>#<n> --apply`. A workflow adds new issues to #44, but it does
   not set the Working Group.
4. Leave `Vehicle Performance Milestone` unset unless the user names it.

Write to GitHub or OpenProject only when the user asks for that change.
