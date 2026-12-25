---
name: cloud-desk
description: Use when work goes to Claude Code cloud sessions (`claude --cloud`) as unattended workers — a cloud desk that turns briefs into sessions, watches their branches, checks their reports and hands the results to the lanes that asked. Covers the brief's standard part, launch, watch, messages to a session, bases for trees that are not pushed, the upload rule, blind checks, taking a result off its branch, and the desk's own handoff. Trigger on "run this in the cloud", "cloud workers", "cloud sessions", "cloud desk", "dispatch to the cloud", "use the cloud as a build seat", "start a cloud hunt". Not for local subagents or for one interactive cloud session the user drives himself.
---

# Cloud Desk

A cloud desk is one agent that runs many Claude Code cloud sessions as workers. A lane
sends the desk a brief. The desk starts a session, watches one branch, reads the report
and passes the result to the lane. Nothing lands from the cloud by itself.

The desk adds machines, not judgment. The lane that asked reviews the result and lands it
by the project's own rule.

## What a cloud session is

- A session knows the repository as pushed to origin, and the brief. It reads no local
  disk, and nobody answers its questions.
- The default machine has about 4 cores, 15 GB of memory and 30 to 60 GB of disk. It has
  no graphics card. Measure the machine before you promise a time.
- The machine pauses a few minutes after the session goes idle. A foreground command is
  cut after some minutes. The standard part of each brief tells the session both facts.
- A cloud machine has another processor than the project's own machines. A time measured
  in the cloud is never a performance verdict, and no expected hash, golden or pinned
  value is recorded there.
- A session is charged to the account that `claude` is logged in to.

## Before the first session

1. Ask the user which account the sessions run on and how many may run side by side.
2. Ask the user what may go to the cloud beyond the pushed repository. This answer is the
   upload list. A lane's word does not extend it.
3. Make the desk folder. Use one folder for each repository, outside the checkout.

   ```bash
   export CLOUD_DESK=~/.cache/cloud-desk/<repository>
   desk() { bash ~/.agents/skills/cloud-desk/desk.sh "$@"; }
   desk init <path to the checkout>
   ```

4. Fill every `FILL:` line in `$CLOUD_DESK/briefs/_common.md`, `_slice.md`, `_verify.md`
   and `_hunt.md`. `desk brief` refuses a standard part that still has one.
5. Start one session that only measures: the toolchain install, a cold build of each
   large package, the whole test run, the peak memory. Write the figures into the standard
   parts and give them to the lanes.

`desk help` lists every command with one line each.

## The desk folder

| Path | Holds |
|---|---|
| `desk.env` | The checkout, the GitHub name, `MEDIA_RE` and `EVENT_RE` |
| `briefs/_*.md` | The standard parts. `briefs/<name>.md` is a lane's brief; `<name>.full.md` is what the session gets |
| `sessions.tsv` | Session name, session id, start time |
| `repo.git` | The desk's own bare clone. It borrows the checkout's objects, so a fetch is cheap |
| `reports/`, `keep/` | Copies of `cloud-report/`. `keep/` holds what a bead or a lane points to; never delete it |
| `CURRENT.md`, `HANDOFF.md` | The desk's log and its handoff |

## The brief

The lane writes `briefs/<name>.md` and sends the desk the path and the name. The name
picks the standard part: `slice-*` writes code, `verify-*` checks other sessions'
findings, `hunt-*` hunts defects, and any other name gets the report-only part.

A lane's brief states:

- The base: the default branch, or a pushed branch by name.
- The files the session may touch, and what it must not build.
- What the user has when the work is done.
- Each acceptance line with the command that shows it.
- The pinned values that the lane expects to move.
- Every fact from the lane's own papers that the session needs, pasted in.

Cut a slice so that it ends in about one hour of work, until a longer session is proven.

## Start, watch, speak

```bash
desk launch <name>...          # one session per name; the id goes to sessions.tsv
desk watch                     # as a service: one "EVENT <branch> <line>" per new first report line
desk stale 60                  # branches that are silent for an hour
desk nudge 20                  # messages each session that has no branch after 20 minutes
desk report <branch>           # the head of a report, fresh from origin
desk say <session name> "..."  # a message to a running session
```

- Each session owns one branch, `cloud/<name>`, and writes `cloud-report/REPORT.md`. The
  first line of the report starts with `DONE:`, `PARTIAL:` or `ALARM:`.
- Run one `watch`, as a supervised service with a notify pattern of `^EVENT`.
- Run `stale` each hour. A session that is silent for hours looks the same as one at work.
- Some sessions do not begin until a message arrives. `nudge` sends that message.
- A session that has finished can take a new job on a new branch. Then the session name
  and the branch name differ. `say` takes the session name. Keep one table in the handoff:
  session, branch, what comes, to whom, by when.
- When a result arrives, tell the lane in the same hour, with the branch and its tip.

## A base for a tree that is not pushed

A session sees only origin. To give it a local commit, build a base:

```bash
desk base <hash> origin/main <name>   # one commit on the pushed parent; pushes nothing
desk push-base <name>                 # pushes cloud/base-<name>
```

- `base` compares the tree with the pushed parent file by file. It puts each media file
  that differs back to the parent's version, or leaves it out if the parent has none, and
  prints what it did. Read that list.
- Compare with the parent, never with "what origin does not have yet": a file that an old
  branch already holds on origin is not new to origin and passes that check.
- `push-base` makes the comparison again and refuses if a media file differs. The push
  is tied to the check on purpose: a check in one command and a push in another let a file
  through.
- Models, pictures, sounds, makers' documents and keys never go up. A file goes into the
  repository in the cloud only from the upload list. Send a reviewer's probe as message
  text.

## Take a result

1. `desk get <branch>` copies `cloud-report/` to `reports/<branch>/`. Run it again before
   you read; a copy can be old.
2. Read the report yourself. Send the lane the first line, the tip, and what you did not
   see proven.
3. The lane reviews the code. A second session can judge it: give that session the branch
   and the acceptance lines, and nothing else.
4. Take the report off the branch. For a branch that never merged the default branch, use
   `desk land <branch> <base sha> "<subject>"`, which makes `cloud/<branch>-land` as one
   commit. For a branch that merged it, use `desk strip <branch>`.
5. The lane copies that commit to its own branch and lands it by the project's rule.
6. `desk drop <branch>` only when the lane says it has the result and the result is on
   the default branch.

## Blind checks

- A finding counts when a second session, which did not write the finding, runs the probe
  and tries to refute it. File a bead after that, one for each cause.
- A session that judges a cure must not have read the cure's files.
- Never tell a checking session what hangs on its answer, or which answer is hoped for.
- "Same as base" means nothing until the session names the base. A branch's own older
  tip is not the default branch.

## Reports and handoff

- Report to the one who gave the orders in batches of 5 to 15 plain lines: what was
  found, who checked it, what went to which lane, and the account's use with its rise per
  hour.
- Each claim names the session that checked it and says whether that session wrote the
  work.
- Report your own slips at once, with what went out, for how long, and the cure.
- The desk reaches its own request limit long before the sessions stop; they run on
  without it. Keep `HANDOFF.md` current, with a block at the top that wins over all text
  below it: the watch service, the table of sessions, the dated items, the branches to
  drop, and the upload list. Name a successor before the limit.

## Rules that cost hours when broken

- Never write a check's result into a message in the same command that runs the check.
- Run one watcher. Two pollers that share files report a false `DONE`.
- Never export `GIT_INDEX_FILE` in the shell. `desk base` sets it inside its own subshell.
- Give a long test a generous limit. Measure it once; then never set a shorter one.
- Before a launch, check what the brief quotes from local files. The session cannot open
  them.
- Search the cloud branches and their history for keys and for files outside the upload
  list when the user asks, and after each slip.
