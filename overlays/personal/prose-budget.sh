#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
prose-budget: cap the bytes of agent-facing prose in a git repository.

Usage:
  prose-budget [check]   fail when shared prose exceeds the budget or a skill exceeds the skill limit
  prose-budget report    list each skill, then each shared file, by size, largest first
  prose-budget init      write .prose-budget with default paths, budget = current shared total
  prose-budget set       set the budget to the current shared total (after a prune, or to grow on purpose)

.prose-budget sits at the repository root. One line `budget <bytes>` and one line
`skill-limit <bytes>`; every other non-blank line not starting with `#` is a git glob
pathspec (`**` crosses directories). Tracked and untracked-unignored files count.

A directory with a counted SKILL.md is a skill. An agent loads a skill on demand, so
its files count against the skill limit, one skill at a time, and not the budget.
EOF
}

defaults=(
  '**/AGENTS.md' '**/CLAUDE.md' '**/GEMINI.md' '.cursorrules'
  '.cursor/**/*.md' '.cursor/**/*.mdc' '.claude/**/*.md' '.agents/**/*.md'
  '.omp/**/*.md' '.opencode/**/*.md'
  '.github/copilot-instructions.md' '.github/instructions/**/*.md'
  '**/adr/**/*.md' '**/adrs/**/*.md' '**/decisions/**/*.md' '**/decisions.md'
)

default_skill_limit=65536

root=$(git rev-parse --show-toplevel)
cd "$root"
config=.prose-budget

load() {
  [ -f "$config" ] || { echo "prose-budget: no $config in $root; run 'prose-budget init'" >&2; exit 2; }
  budget=$(awk '$1 == "budget" { print $2 }' "$config")
  [[ "$budget" =~ ^[0-9]+$ ]] || { echo "prose-budget: $config needs a line 'budget <bytes>'" >&2; exit 2; }
  skill_limit=$(awk '$1 == "skill-limit" { print $2 }' "$config")
  [[ "$skill_limit" =~ ^[0-9]+$ ]] || { echo "prose-budget: $config needs a line 'skill-limit <bytes>'" >&2; exit 2; }
  mapfile -t patterns < <(awk 'NF && $1 !~ /^#/ && $1 != "budget" && $1 != "skill-limit"' "$config")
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

# Prints "skill <bytes> <dir>" per skill and "shared <bytes> <path>" per other file.
# A file belongs to the nearest directory above it that holds a counted SKILL.md.
grouped() {
  sizes "$@" | awk '
    function parent(p) { return sub("/[^/]*$", "", p) ? p : "" }
    {
      bytes[NR] = $1
      path[NR] = substr($0, length($1) + 2)
      if (path[NR] ~ "/SKILL[.]md$") skill[parent(path[NR])] = 0
    }
    END {
      for (i = 1; i <= NR; i++) {
        for (d = parent(path[i]); d != "" && !(d in skill); d = parent(d)) { }
        if (d != "") skill[d] += bytes[i]
        else print "shared", bytes[i], path[i]
      }
      for (d in skill) print "skill", skill[d], d
    }'
}

total() { grouped "$@" | awk '$1 == "shared" { s += $2 } END { print s + 0 }'; }

case "${1:-check}" in
  check)
    load
    status=0
    t=$(total "${patterns[@]}")
    echo "prose-budget: shared $t / $budget bytes"
    if [ "$t" -gt "$budget" ]; then
      echo "prose-budget: shared prose over by $((t - budget)) bytes. Replace prose with a check, delete" \
        "superseded text, move it into a skill, or raise the budget on purpose with 'prose-budget set'." >&2
      status=1
    fi
    while read -r kind bytes dir; do
      if [ "$kind" = skill ] && [ "$bytes" -gt "$skill_limit" ]; then
        echo "prose-budget: skill $dir is $bytes / $skill_limit bytes, over by $((bytes - skill_limit))." \
          "Prune it or split it." >&2
        status=1
      fi
    done < <(grouped "${patterns[@]}")
    exit "$status"
    ;;
  report)
    load
    grouped "${patterns[@]}" | sort -k1,1r -k2,2rn
    echo "shared total $(total "${patterns[@]}") / budget $budget; limit per skill $skill_limit"
    ;;
  init)
    [ ! -e "$config" ] || { echo "prose-budget: $config exists" >&2; exit 2; }
    {
      echo "budget $(total "${defaults[@]}")"
      echo "skill-limit $default_skill_limit"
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
