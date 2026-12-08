# Offline cost of suspected harness structures: measured from existing transcripts

Status: offline analysis, no new model runs. Every figure below is produced by
`tools/factory-bench/structure_cost.py` (stdlib only). Rerun with:

    python3 tools/factory-bench/structure_cost.py ~/.omp/agent/sessions/-code-the_cloud* ~/.cache/factory-bench/runs > structure_cost.md

The tables in this document were copied from one script run at 2026-12-08T23:00Z (snapshot). The script is deterministic over a fixed input set, but the bench cache is still growing: a second run minutes later included 2 more bench runs (87 instead of 85) and shifted bench counts slightly. Reproducing the exact tables requires the same input set; rerunning on a newer cache gives the same method with updated counts. Corpus labels: `fx` = historical oracle-rounds sessions under `~/.omp/agent/sessions/-code-the_cloud*`; `bench` = factory-bench runs under `~/.cache/factory-bench/runs`, excluding void runs.

Cost figures are the sum of per-message `usage.cost.total` in the transcripts. Wall time is first-to-last message timestamps.

Sample sizes (from the script header):

```
Transcripts analysed: 819 (fx 515, bench 304). Bench runs included: 85; excluded: 103 (missing result.json=6, void=97).

Role counts: bench/advisor=34, bench/bench-root=121, bench/implementer=148, bench/oracle=1, fx/architect=13, fx/gigafast=10, fx/implementer=76, fx/implementer-max=52, fx/oracle=250, fx/prescreen=7, fx/reviewer=8, fx/scout=15, fx/seance=1, fx/security-reviewer=17, fx/sweeper=20, fx/task=19, fx/unknown=27
```

## Q1. Implementer self-check ritual after the first commit

Method: split each implementer or implementer-max transcript at its first bash call matching `git commit`. Classify each later tool call as an edit (`edit`, `write`, `ast_edit`), a commit, one of five self-check classes (mutant/mutation, `env -i`, md5sum, `git diff --stat|-U0`, suite re-run), other bash, or other tool.

| corpus | role | transcripts | with commit | post-commit tool-call share | post-commit output-token share | post-commit cost share | post-commit wall share | self-check share of post calls | edit share of post calls | transcripts with post-commit edit | transcripts with edit+re-commit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bench | implementer | 148 | 134 | 33.2% | 28.6% | 37.5% | 35.7% | 15.9% | 5.5% | 36 | 28 |
| fx | implementer | 76 | 59 | 42.2% | 35.4% | 49.5% | 80.4% | 7.6% | 4.1% | 22 | 19 |
| fx | implementer-max | 52 | 47 | 52.1% | 44.4% | 62.8% | 89.4% | 5.9% | 11.5% | 32 | 20 |

| corpus | role | mutant | env -i | md5 | diff stat | suite re-run | other bash | edit | other |
|---|---|---|---|---|---|---|---|---|---|
| bench | implementer | 170 | 17 | 22 | 167 | 3 | 1650 | 131 | 132 |
| fx | implementer | 89 | 8 | 41 | 110 | 5 | 1334 | 136 | 1512 |
| fx | implementer-max | 75 | 5 | 61 | 78 | 10 | 1769 | 448 | 1378 |

Split point: first bash call matching `git commit` (not commit-tree/commit-graph). Post-phase output and cost count assistant messages after the commit message; post calls count every tool call after the commit call. Wall share uses transcript first-to-last timestamps and commit-message-to-last timestamps.

Reading. Measured: after the first commit, implementer transcripts spend 33 to 52 percent of tool calls and 37 to 63 percent of cost. Self-check commands are a minority of post-commit calls (6 to 16 percent), and the largest post-commit classes are non-bash tools (reads, waits, searches) and other bash, neither of which is self-check. Edit followed by a further commit occurred in 21 percent (bench implementer, 28 of 134), 32 percent (fx implementer, 19 of 59) and 43 percent (fx implementer-max, 20 of 47) of transcripts with a commit. Inference: the post-commit phase is a large cost share, but the edit-then-recommit count does not establish that the self-check caused the fix, since the classifier does not link an edit to a preceding check output, and some post-commit work is ordinary continuation (a second commit for a separate change). The 80 to 89 percent fx wall share is dominated by long waits and is not evidence of ritual cost on its own.

## Q2. Oracle sweeper fan-out

Method: a sweeper transcript is one whose `parentSession` names a spawner transcript. Spawner roles are taken from the spawner's own classification. Candidate and confirmed counts come only from assistant text that contains `sweep` followed by a numeric candidate count on the same line.

| corpus | spawner role | spawner transcripts | with sweeper children | sweeper child transcripts | task items with agent=sweeper | sweeper cost (USD) | spawner own cost (USD) | sweeper share of spawner+sweeper cost | sweep line parsed | sweep: none | final text says sweepers unused or failed | candidates (parsed lines) | confirmed (parsed lines) | spawners with confirmed>0 and BLOCKING |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx | architect | 13 | 1 | 16 | 16 | 0.21 | 475.12 | 0.0% | 0 | 0 | 0 | 0 | 0 | 0 |
| fx | oracle | 250 | 1 | 4 | 0 | 0.23 | 1417.40 | 0.0% | 0 | 0 | 7 | 0 | 0 | 0 |
| bench | oracle | 1 | 0 | 0 | 0 | 0 | 0.03 | 0.0% | 0 | 0 | 0 | 0 | 0 | 0 |

Sweeper children are sessions whose parentSession is the spawner transcript. Oracle-spawned sweeps leave no explicit agent field in the task items, so the child count is the reliable spawn count. Candidate and confirmed counts come only from a final-text line that names both. The BLOCKING column is a substring test on the spawner final text and is not a link from a sweep lead to a finding.

Reading. Measured: sweeper children cost 0.44 USD in total (0.21 under the architect spawner, 0.23 under one oracle spawner), against 1,892.52 USD of spawner cost, which is about 0.02 percent of the combined layer; the table shows 0.0 percent because of one-decimal rounding. A separate check over 1,197 transcripts found zero assistant lines that report a sweep with a candidate count, so no candidate or confirmed count exists to test whether any sweep lead became BLOCKING. Seven oracle final texts state that sweepers were unused or failed (some name HTTP 429 errors). Inference: the sweep layer is negligible in cost, and it produced no measurable output in these transcripts, so its value is unmeasured rather than shown to be zero. Testing its value needs a run where the sweep line is required and logged.

## Q3. TTSR and idle-reminder firings

Method: each injected rule reminder (`ttsr_injection` entries, rule names from `injectedRules`) and each idle reminder (user text beginning "Last turn had no tool call") starts a window. The window is the assistant turns from the firing to the next assistant message that yields or stops; its cost is the sum of those turns. A firing is re-woke when the assistant message immediately before it had yielded or stopped. Windows of several firings in one turn overlap; the union rows count each assistant message once.

| corpus | role | rule | firings | transcripts | window cost sum (USD) | mean window cost (USD) | re-woke after yield/stop | re-woke share |
|---|---|---|---|---|---|---|---|---|
| bench | bench-root | context-rollover-checkpoint | 80 | 80 | 1.516 | 0.0190 | 65 | 81.2% |
| bench | bench-root | rationalized-shortcut | 3 | 3 | 0.621 | 0.2070 | 3 | 100.0% |
| bench | bench-root | unpushed-session-end | 51 | 51 | 0.639 | 0.0125 | 50 | 98.0% |
| bench | bench-root | unverified-done | 121 | 121 | 1.942 | 0.0161 | 121 | 100.0% |
| bench | implementer | git-authorship | 1 | 1 | 0.007 | 0.0073 | 0 | 0.0% |
| bench | implementer | implementer-self-verdict | 97 | 97 | 6.860 | 0.0707 | 68 | 70.1% |
| bench | implementer | narrating-comment | 23 | 22 | 11.054 | 0.4806 | 0 | 0.0% |
| bench | implementer | rationalized-shortcut | 20 | 18 | 7.392 | 0.3696 | 0 | 0.0% |
| bench | implementer | repinned-test | 4 | 4 | 0.736 | 0.1839 | 0 | 0.0% |
| bench | implementer | swallowed-error | 3 | 3 | 0.052 | 0.0172 | 0 | 0.0% |
| bench | implementer | terse-comments | 8 | 8 | 4.291 | 0.5364 | 0 | 0.0% |
| bench | implementer | unverified-done | 12 | 12 | 2.448 | 0.2040 | 1 | 8.3% |
| fx | architect | context-rollover-checkpoint | 13 | 6 | 139.153 | 10.7041 | 4 | 30.8% |
| fx | architect | go-range-int | 2 | 2 | 38.707 | 19.3535 | 0 | 0.0% |
| fx | architect | narrating-comment | 1 | 1 | 34.878 | 34.8779 | 0 | 0.0% |
| fx | architect | rationalized-shortcut | 12 | 6 | 168.697 | 14.0581 | 1 | 8.3% |
| fx | architect | swallowed-error | 2 | 2 | 36.718 | 18.3589 | 0 | 0.0% |
| fx | architect | terse-comments | 1 | 1 | 10.932 | 10.9323 | 0 | 0.0% |
| fx | implementer | git-authorship | 3 | 3 | 0.322 | 0.1072 | 0 | 0.0% |
| fx | implementer | go-rand-v2 | 4 | 4 | 15.841 | 3.9603 | 0 | 0.0% |
| fx | implementer | go-range-int | 11 | 11 | 42.372 | 3.8520 | 0 | 0.0% |
| fx | implementer | idle-reminder | 12 | 12 | 0.536 | 0.0447 | 12 | 100.0% |
| fx | implementer | implementer-self-verdict | 12 | 12 | 1.332 | 0.1110 | 12 | 100.0% |
| fx | implementer | rationalized-shortcut | 18 | 16 | 55.277 | 3.0710 | 0 | 0.0% |
| fx | implementer | swallowed-error | 2 | 2 | 10.671 | 5.3353 | 0 | 0.0% |
| fx | implementer | terse-comments | 31 | 30 | 121.104 | 3.9066 | 0 | 0.0% |
| fx | implementer | unverified-done | 2 | 2 | 0.639 | 0.3196 | 1 | 50.0% |
| fx | implementer-max | git-authorship | 2 | 2 | 13.269 | 6.6345 | 0 | 0.0% |
| fx | implementer-max | go-range-int | 2 | 2 | 11.558 | 5.7788 | 0 | 0.0% |
| fx | implementer-max | implementer-self-verdict | 1 | 1 | 0.288 | 0.2884 | 1 | 100.0% |
| fx | implementer-max | narrating-comment | 3 | 3 | 14.089 | 4.6963 | 0 | 0.0% |
| fx | implementer-max | rationalized-shortcut | 9 | 6 | 95.356 | 10.5951 | 0 | 0.0% |
| fx | implementer-max | repinned-test | 1 | 1 | 13.989 | 13.9893 | 0 | 0.0% |
| fx | implementer-max | swallowed-error | 4 | 3 | 37.317 | 9.3292 | 0 | 0.0% |
| fx | implementer-max | terse-comments | 37 | 37 | 268.272 | 7.2506 | 0 | 0.0% |
| fx | oracle | git-authorship | 7 | 7 | 40.197 | 5.7424 | 0 | 0.0% |
| fx | oracle | go-join-hostport | 1 | 1 | 4.678 | 4.6777 | 0 | 0.0% |
| fx | oracle | go-rand-v2 | 21 | 21 | 80.530 | 3.8347 | 0 | 0.0% |
| fx | oracle | go-range-int | 82 | 82 | 259.408 | 3.1635 | 0 | 0.0% |
| fx | oracle | idle-reminder | 42 | 42 | 3.839 | 0.0914 | 42 | 100.0% |
| fx | oracle | narrating-comment | 12 | 12 | 36.207 | 3.0172 | 0 | 0.0% |
| fx | oracle | oracle-probe-evidence | 12 | 12 | 5.768 | 0.4807 | 12 | 100.0% |
| fx | oracle | rationalized-shortcut | 42 | 41 | 94.126 | 2.2411 | 0 | 0.0% |
| fx | oracle | swallowed-error | 28 | 28 | 84.761 | 3.0272 | 0 | 0.0% |
| fx | oracle | terse-comments | 4 | 4 | 20.326 | 5.0816 | 0 | 0.0% |
| fx | prescreen | idle-reminder | 2 | 2 | 0.009 | 0.0044 | 2 | 100.0% |
| fx | reviewer | idle-reminder | 1 | 1 | 0.020 | 0.0197 | 1 | 100.0% |
| fx | reviewer | rationalized-shortcut | 2 | 2 | 2.637 | 1.3183 | 0 | 0.0% |
| fx | scout | idle-reminder | 1 | 1 | 0.019 | 0.0191 | 1 | 100.0% |
| fx | scout | rationalized-shortcut | 1 | 1 | 0.008 | 0.0078 | 1 | 100.0% |
| fx | sweeper | idle-reminder | 1 | 1 | 0.000 | 0.0000 | 0 | 0.0% |
| fx | task | terse-comments | 4 | 4 | 0.060 | 0.0151 | 0 | 0.0% |
| fx | unknown | context-rollover-checkpoint | 14 | 7 | 7.443 | 0.5316 | 12 | 85.7% |
| fx | unknown | needless-question | 4 | 3 | 3.799 | 0.9498 | 2 | 50.0% |
| fx | unknown | punted-work | 3 | 3 | 3.300 | 1.1000 | 3 | 100.0% |
| fx | unknown | rationalized-shortcut | 9 | 5 | 29.325 | 3.2583 | 4 | 44.4% |
| fx | unknown | terse-comments | 1 | 1 | 4.266 | 4.2658 | 0 | 0.0% |
| fx | unknown | unpushed-session-end | 4 | 1 | 0.239 | 0.0597 | 4 | 100.0% |
| fx | unknown | unverified-done | 4 | 2 | 1.226 | 0.3065 | 3 | 75.0% |
|  |  | --- |  |  |  |  |  |  |
| bench | bench-root | union of all window turns |  |  | 3.311 |  |  |  |
| bench | implementer | union of all window turns |  |  | 25.330 |  |  |  |
| bench | oracle | union of all window turns |  |  | 0.000 |  |  |  |
| fx | architect | union of all window turns |  |  | 181.308 |  |  |  |
| fx | gigafast | union of all window turns |  |  | 0.000 |  |  |  |
| fx | implementer | union of all window turns |  |  | 153.122 |  |  |  |
| fx | implementer-max | union of all window turns |  |  | 312.018 |  |  |  |
| fx | oracle | union of all window turns |  |  | 449.613 |  |  |  |
| fx | prescreen | union of all window turns |  |  | 0.009 |  |  |  |
| fx | reviewer | union of all window turns |  |  | 2.656 |  |  |  |
| fx | scout | union of all window turns |  |  | 0.027 |  |  |  |
| fx | seance | union of all window turns |  |  | 0.000 |  |  |  |
| fx | security-reviewer | union of all window turns |  |  | 0.000 |  |  |  |
| fx | sweeper | union of all window turns |  |  | 0.000 |  |  |  |
| fx | task | union of all window turns |  |  | 0.060 |  |  |  |
| fx | unknown | union of all window turns |  |  | 37.650 |  |  |  |

Window = assistant turns from the firing to the next assistant message that yields or stops. Windows of several firings in one turn overlap, so the per-rule sums can double count; the union rows count each assistant message once. Idle reminders (user text "Last turn had no tool call") are a re-wake class and appear as rule idle-reminder.

Reading. Measured: the largest window costs are for go-range-int in fx oracle (82 firings, 259 USD) and fx implementer-max terse-comments (37 firings, 268 USD); neither re-woke an agent. The re-woke firings are the idle reminders (100 percent by construction), the oracle-probe-evidence reminder (12 of 12), and the implementer-self-verdict reminder (bench: 68 of 97, 70 percent; fx: 12 of 12). The bench-root unverified-done rule fired 120 times and re-woke each time. Checked: the root wrapper files do not duplicate child injections (root and child rule-count dictionaries never matched across the 322 root files; root total 422 entries, child total 293), so these are the wrapper's own firings. Inference: window cost is an upper bound on what a reminder caused, because each window contains all the work the agent would have done anyway; a reminder that fires mid-turn adds only its own tokens. The re-wake share is the more direct signal of a reminder forcing extra work.

## Q4. Request and time budget visibility; forced stops

Method: budget notices are developer messages beginning `[budget notice]`, with the soft budget value extracted. Time-budget text is any user or developer message matching `time budget`, `max_time`, `softRequestBudget` or a wall-clock budget phrase. Exit reasons come from the `session_exit` entry. Bash timeouts are counted two ways: metadata (`wallTimeMs >= timeoutSeconds*1000`) and text (output containing `timed out` or `killed after`).

| corpus | transcripts | with budget notice | soft budgets seen | time-budget text (user/dev) | budget text in system prompt | exit dispose | exit sighup | exit manual | exit timeout | bash results | bash timeouts (metadata) | bash timeouts (text) | wall-time notices |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx | 515 | 4 | 100,600 | 1 | 0 | 478 | 28 | 3 | 0 | 30606 | 0 | 397 | 2440 |
| bench | 270 | 0 | none | 0 | 0 | 220 | 0 | 0 | 0 | 5560 | 0 | 0 | 74 |

Budget notices are the "[budget notice]" developer messages. "budget text in system prompt" matches budget/time-limit words in the agent definition and is not an injected number. Bash timeouts: metadata = wallTimeMs >= timeoutSeconds*1000; text = output says "timed out"/"killed after" (background-job announcements excluded). Exit reasons come from the session_exit custom entry. A `sighup` exit is a signal, not a budget stop.

Reading. Measured: budget notices appear in 4 of 515 fx transcripts (soft budgets 100 and 600) and in no bench transcript. One fx transcript carries time-budget text. Forced stops are absent: no session exited on timeout in either corpus, and bash metadata timeouts are zero in both. The 397 text-matched bash results in fx are not timeouts; the text regex also matches test and tool output that mentions timeouts, so the text column is a false-positive count and should not be read as forced stops. The 28 `sighup` exits in fx are signal terminations, not budget stops. Inference: the request and time budget are not visible to agents in most sessions, so the structure's cost cannot be from the budget itself; any cost must come from the other notices in the same corpus.

## Q5. Advisor arms in bench runs

Method: an advisor note is an `advisor` custom entry in an implementer transcript. A note counts as followed by an edit when an edit, write or ast_edit call occurs after the note and before the next note (or the transcript end). Advisor cost is the cost of the advisor transcript linked from the implementer. Hidden pass fraction is `hidden.passed/hidden.total` averaged over included runs. A census of all tool names in every transcript found no `advise` tool; advisors reach the implementer as injected messages, so the earlier advise-call count was dropped as meaningless.

| arm | runs (included) | implementer files | excluded runs | files with notes | advisor notes | notes per file | notes followed by edit | edit share of notes | implementer cost (USD) | advisor cost (USD) | mean hidden pass fraction |
|---|---|---|---|---|---|---|---|---|---|---|---|
| advisor-end | 7 | 7 | void=17 | 7 | 7 | 1.00 | 3 | 42.9% | 6.17 | 2.59 | 0.985 |
| advisor-turn | 7 | 7 | void=16 | 7 | 22 | 3.14 | 9 | 40.9% | 6.16 | 9.35 | 0.995 |
| gang3 | 8 | 24 | void=19 | 0 | 0 | 0.00 | 0 | n/a | 11.79 | 0.00 | 0.960 |
| gang3-coop | 5 | 15 | void=6 | 0 | 0 | 0.00 | 0 | n/a | 11.65 | 0.00 | 0.989 |
| gang3-cross | 5 | 25 | missing result.json=3 / void=15 | 0 | 0 | 0.00 | 0 | n/a | 9.24 | 0.00 | 0.973 |
| peer-advisor-end | 9 | 9 | void=4 | 1 | 1 | 0.11 | 0 | 0.0% | 4.34 | 0.81 | 0.957 |
| peer-advisor-turn | 11 | 11 | none | 11 | 36 | 3.27 | 16 | 44.4% | 6.75 | 6.13 | 0.955 |
| review-solo | 1 | 0 | none | 0 | 0 | n/a | 0 | n/a | 0.00 | 0.00 | 0.500 |
| solo | 19 | 19 | void=11 | 0 | 0 | 0.00 | 0 | n/a | 7.23 | 0.00 | 0.964 |
| solo-no-selfcheck | 1 | 1 | none | 0 | 0 | 0.00 | 0 | n/a | 0.17 | 0.00 | 1.000 |
| split | 12 | 30 | void=9 | 0 | 0 | 0.00 | 0 | n/a | 17.21 | 0.00 | 0.990 |
| unknown | 0 | 0 | missing result.json=3 | 0 | 0 | n/a | 0 | n/a | 0.00 | 0.00 | n/a |

A note is followed by an edit when an edit/write/ast_edit call occurs after the note and before the next note (or the end of the transcript). The advisor cost is the cost of the __advisor transcript linked by path to its implementer transcript. Hidden pass fraction is hidden.passed/hidden.total averaged over included runs.

Reading. Measured: advisor arms produced 22 (advisor-turn), 7 (advisor-end), 36 (peer-advisor-turn) and 1 (peer-advisor-end) notes, and 40 to 44 percent of notes in the turn and end arms were followed by an edit. Hidden pass fractions were 0.995 (advisor-turn, 7 runs), 0.985 (advisor-end, 7 runs), 0.955 (peer-advisor-turn, 11 runs), 0.962 (solo, 18 runs) and 0.990 (split, 12 runs). Inference: the edit-after-note rate has no control rate (the share of arbitrary messages followed by an edit was not computed), and the run counts are too small for the pass-fraction differences to mean anything. The advisor arm costs 9.35 USD (turn) and 2.59 USD (end) for the advisor transcripts, against 6.16 and 6.17 USD of implementer cost.

## Method and heuristics

Corpus and discovery:
- Historical rounds: every `.jsonl` under `~/.omp/agent/sessions/-code-the_cloud*`. Role is taken from the filename and the first message; transcripts that match no rule are `unknown` (27 fx transcripts).
- Bench runs: `result.json` required. Runs with a non-empty `void` list are excluded (97), and runs with no `result.json` are excluded (6). `driver-*.jsonl` files are skipped because they duplicate the session transcripts. Bench root wrappers (sessions-*/<ts>.jsonl with no `session_init`) are labelled `bench-root`; their rule firings were checked against children and are not duplicates.
- Advisor transcripts (`__advisor`) are excluded from role counts and attached to their implementer through the linked path.

Rules and known failure modes:
- Q1 split: first bash call whose command matches `\bgit\s+commit(?![\w-])`. Failure: a `git commit` string inside a heredoc, echo or quoted message counts as a commit. Commits are split by call index, not time.
- Q1 self-check classes (first match wins, in this order): `mutant|mutation` (case-insensitive), `\benv\s+-i\b`, `md5sum`, `git diff --stat|--shortstat|--numstat|-U0`, and test-runner invocations (go test, pytest, cargo test, npm test, bun test, make test/check, just test). Failure: the mutant regex matches any command that mentions the word, including edits and greps of files with that name; the suite regex counts routine test runs that are part of the work, not self-check. The `other bash` class is everything else, so self-check shares are lower bounds only if the classes are right.
- Q1 edit-then-recommit: an edit class call after the first commit followed by another commit call. Failure: does not require the edit to address a check; a later commit may be a separate change.
- Q2 spawn count: sweeper children by `parentSession`. Failure: oracle-spawned sweeps have no `agent` field in task items, so the child count is the reliable number; the task-item count for oracle spawners is zero in the transcripts, so the child count is used instead.
- Q2 sweep line: regex `sweeps?.*candidates?` (case-insensitive) on assistant text, with `(\d+) candidates?` and `(\d+) confirmed` extracted. Failure: a line that names the format without a count matches the first regex only and is excluded. The BLOCKING column is a substring test on the spawner's final text, not a link from sweep lead to finding.
- Q3 windows: from the firing position to the next message that yields or stops; end-of-transcript closes an open window. Failure: overlapping windows double count in per-rule sums; a window's cost includes work the agent would have done without the reminder; the re-wake test looks only at the message immediately before the firing.
- Q3 idle reminder: user text starting "Last turn had no tool call". Failure: the reminder is itself the re-wake event, so its 100 percent re-wake rate is by construction.
- Q4 budgets: `[budget notice]` developer messages with `soft budget: N`. Failure: text-only budget mentions in system prompts are not counted as injected numbers (the system-prompt column is a separate match).
- Q4 bash timeouts: metadata counts `wallTimeMs >= timeoutSeconds*1000`; text counts `timed out|killed after` in output and has false positives from tool output that discusses timeouts. Treat the text column as a noise bound, not a count.
- Q4 wall-time notices: count of messages whose `details.wallTimeNoticeEmitted` flag is set. The flag is measured; its effect on the agent is not.
- Q5 notes: `advisor` custom entries. Failure: a note followed by an edit does not show that the edit used the note; there is no control rate.
- Cost: sum of `usage.cost.total` per assistant message; messages without usage contribute zero.
- Wall: first-to-last timestamp per transcript. Failure: long waits inflate wall shares.

Reproduction: run the command at the top of this document; the script prints all five tables and the sample-size header to stdout and exits 0 on success.
