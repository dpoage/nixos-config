#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
prose-budget: cap the bytes of agent-facing prose in a git repository.

Usage:
  prose-budget [check]   fail when the prose total exceeds the budget
  prose-budget report    list each counted file by size, largest first
  prose-budget init      write .prose-budget with default paths, budget = current total
  prose-budget set       set the budget to the current total (after a prune, or to grow on purpose)

.prose-budget sits at the repository root. One line `budget <bytes>`; every other
non-blank line not starting with `#` is a git glob pathspec (`**` crosses directories).
Tracked and untracked-unignored files count.
EOF
}

defaults=(
  '**/AGENTS.md' '**/CLAUDE.md' '**/GEMINI.md' '.cursorrules'
  '.cursor/**/*.md' '.cursor/**/*.mdc' '.claude/**/*.md' '.agents/**/*.md'
  '.omp/**/*.md' '.opencode/**/*.md'
  '.github/copilot-instructions.md' '.github/instructions/**/*.md'
  '**/adr/**/*.md' '**/adrs/**/*.md' '**/decisions/**/*.md' '**/decisions.md'
)

root=$(git rev-parse --show-toplevel)
cd "$root"
config=.prose-budget

load() {
  [ -f "$config" ] || { echo "prose-budget: no $config in $root; run 'prose-budget init'" >&2; exit 2; }
  budget=$(awk '$1 == "budget" { print $2 }' "$config")
  [[ "$budget" =~ ^[0-9]+$ ]] || { echo "prose-budget: $config needs a line 'budget <bytes>'" >&2; exit 2; }
  mapfile -t patterns < <(awk 'NF && $1 !~ /^#/ && $1 != "budget"' "$config")
  [ "${#patterns[@]}" -gt 0 ] || { echo "prose-budget: $config lists no paths" >&2; exit 2; }
}

# Prints "<bytes> <path>" per counted file.
sizes() {
  git --glob-pathspecs ls-files -z -c -o --exclude-standard -- "$@" |
    sort -zu |
    while IFS= read -r -d '' f; do
      if [ -f "$f" ]; then printf '%s %s\n' "$(wc -c <"$f")" "$f"; fi
    done
}

total() { sizes "$@" | awk '{ s += $1 } END { print s + 0 }'; }

case "${1:-check}" in
  check)
    load
    t=$(total "${patterns[@]}")
    echo "prose-budget: $t / $budget bytes"
    if [ "$t" -gt "$budget" ]; then
      echo "prose-budget: over by $((t - budget)) bytes. Replace prose with a check, delete superseded text," \
        "or raise the budget on purpose with 'prose-budget set'." >&2
      exit 1
    fi
    ;;
  report)
    load
    sizes "${patterns[@]}" | sort -rn
    echo "total $(total "${patterns[@]}") / budget $budget"
    ;;
  init)
    [ ! -e "$config" ] || { echo "prose-budget: $config exists" >&2; exit 2; }
    {
      echo "budget $(total "${defaults[@]}")"
      printf '%s\n' "${defaults[@]}"
    } >"$config"
    echo "prose-budget: wrote $config; edit its paths, then run 'prose-budget set'"
    ;;
  set)
    load
    t=$(total "${patterns[@]}")
    sed -i "s/^budget .*/budget $t/" "$config"
    echo "prose-budget: budget $budget -> $t"
    ;;
  -h | --help | help) usage ;;
  *) usage >&2; exit 2 ;;
esac
