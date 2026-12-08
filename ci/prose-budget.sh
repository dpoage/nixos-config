#!/usr/bin/env bash
# Fails when agent-facing prose (skills, agent defs, rules, AGENTS.md, CLAUDE.md)
# outgrows the byte budget in ci/prose-budget. Raising the budget is a deliberate,
# reviewed edit in the same commit; prefer a check, hook, or schema over more prose.
set -euo pipefail
cd "$(dirname "$0")/.."

budget=$(<ci/prose-budget)
total=$(git ls-files -z -- '*.md' |
  grep -zE '(^|/)(agents/skills|omp/agents|omp/rules)/|(^|/)(AGENTS|CLAUDE)\.md$' |
  xargs -0 cat | wc -c)

echo ">> agent-facing prose: $total / $budget bytes"
if [ "$total" -gt "$budget" ]; then
  echo "::error title=prose-budget::agent-facing prose is $total bytes, budget $budget." \
    "Delete or enforce rules instead of adding prose, or raise ci/prose-budget deliberately." >&2
  exit 1
fi
