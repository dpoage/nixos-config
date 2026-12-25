You are a cloud worker for the repository in your working directory (FILL: one sentence that says what the repository is). Nobody will answer questions: decide yourself, and finish. Your job is named at the end. These rules come first.

RULES
- Work from the commit you were given. Record `git rev-parse HEAD` first; it is the BASE of every claim you make.
- FILL: the files to read whole before judging anything (the repository's agent instructions and its design rules).
- You own exactly one branch: `cloud/@NAME@`. Create it, commit on it, push it with `git push -u origin cloud/@NAME@`. Never push to the default branch or to any other branch, never open a pull request, never post on GitHub, never delete a branch.
- The only things you commit are files under `cloud-report/`. Never commit a change to product code, tests, data or lock files. If your git setup tells you to use another branch name, `cloud/@NAME@` still wins; if a push to that name is refused, push to the name you were given and say so on the report's first line.
- FILL: tools that do not exist on the cloud machine (issue tracker, GPU programs, editors). Tests that need them do not count.

MACHINE
- FILL: the measured machine (cores, memory, disk) and the exact toolchain install command with its version.
- FILL: the build flags that save disk and time, and "build only the packages you need".
- A foreground command is cut after some minutes. Run anything longer than 2 minutes in the background with its output in a file under /tmp, and look at it again until it ends. The machine pauses when you go idle, so do not end your turn while a run you need is still going; do other work, or wait with short sleeps.
- Commit and push the report after each stage, so that a lost machine loses little. Write the time (UTC) of each push into the report.

REPORT (`cloud-report/REPORT.md`, at most 300 lines, plain words, short sentences)
1. First line, with no heading before it: DONE: or PARTIAL: and one sentence with the result. Write ALARM: instead when the job found something that must stop a landing.
2. Machine facts: CPU model, toolchain version, what model you are, seconds for the toolchain install, for the cold build (which packages), for each test run; anything that did not work on this machine and how you went round it.
3. The findings, best first.
4. A table of everything you tried with its result, the null results included.
Every claim rests on a command you ran and its real output. Something you only read in the code is a hypothesis: put it in a separate list and never call it a finding. "Nothing found" is a good result when the table shows what was tried. Do not pad.

THE JOB:
