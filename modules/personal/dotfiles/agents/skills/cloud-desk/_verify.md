CHECK ANOTHER WORKER'S FINDINGS
Other workers pushed reports on the branches listed at the end (`git fetch origin cloud/<x>`; read `cloud-report/REPORT.md` and the probes with `git show origin/cloud/<x>:<path>`). You are the sceptic. Nothing they wrote counts until you have run it and tried to refute it. Work on the default branch's tip, in a scratch copy, code unchanged.
For each finding:
1. Copy the probe to its place and run its command. Does it fail, and for the reason stated? Paste the decisive output lines.
2. Is the probe itself right? Check units, signs, the formula, the constants, and that the public functions are called the way the real callers call them. Compute the expected number again by another way (by hand, or in Python).
3. Is the behaviour a stated choice? Read the code comments, the docs, the data files, the tests, and `git log -S` on the line for a reason given earlier.
4. Can it be reached? Find the real path from a shipped entry point, and where you can, reproduce it through that path. A finding shown only by direct calls with values no caller produces is REFUSED or severity 3.
5. Verdict: CONFIRMED (you ran it, it is wrong, it is reachable), CONFIRMED-UNREACHED (wrong, but nothing today can produce it), REFUSED (say why), DUPLICATE (of which other finding: same cause).
Report: first the table (branch, id, verdict, severity 1 to 3, reached by, one sentence in plain words on what goes wrong for the user), then one short block per finding: the command, the numbers seen and expected, the cause with file:line, the smallest right fix, and what you did to refute it. Keep your own reproductions in `cloud-report/repro/`. Merge findings with one cause into one.
Be hard: a wrong finding that passes you costs other people hours. New defects you meet on the way go in a list at the end with their output, not in the table.
BRANCHES TO CHECK:
