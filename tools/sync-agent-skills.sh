#!/usr/bin/env bash
# Copy agent skills/config from the nixos-config repo onto this non-Nix machine.
# Mirrors the agent section of modules/personal/home/dotfiles.nix.
# Usage: ~/sync-agent-skills.sh [--pull] [repo-path]
set -euo pipefail

pull=0
if [[ ${1:-} == --pull ]]; then pull=1; shift; fi
repo=${1:-$HOME/code/personal/nixos-config}
src=$repo/modules/personal/dotfiles

[[ -d $src ]] || { echo "not found: $src" >&2; exit 1; }
if (( pull )); then git -C "$repo" pull --ff-only; fi

changed=0
sync() { # sync <source> <dest>
  if [[ -f $2 ]] && cmp -s "$1" "$2"; then return; fi
  install -Dm644 "$1" "$2"
  echo "updated ${2/#$HOME/\~}"
  changed=$((changed + 1))
}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

while IFS= read -r -d '' f; do
  sync "$f" "$HOME/.agents/skills/${f#"$src"/agents/skills/}"
done < <(find "$src/agents/skills" -type f -print0)

for f in "$src"/omp/agents/*.md; do
  sync "$f" "$HOME/.omp/agent/agents/$(basename "$f")"
done
# Seat B: the oracle def on the ORACLE_B role, as dotfiles.nix generates it.
sed -e 's/^name: oracle$/name: oracle-b/' -e 's/ORACLE model role/ORACLE_B model role/' \
  -e 's/"@ORACLE"/"@ORACLE_B"/' "$src/omp/agents/oracle.md" >"$tmp/oracle-b.md"
sync "$tmp/oracle-b.md" "$HOME/.omp/agent/agents/oracle-b.md"
sync "$src/omp/roles-overlay.yml" "$HOME/.omp/agent/roles-overlay.yml"
for f in "$src"/omp/extensions/*.ts; do
  sync "$f" "$HOME/.omp/agent/extensions/$(basename "$f")"
done

# Rules; git-authorship.md is a template filled from the git identity,
# as dotfiles.nix does from programs.git.
git_name=$(git config --global user.name) || { echo "git user.name unset" >&2; exit 1; }
git_email=$(git config --global user.email) || { echo "git user.email unset" >&2; exit 1; }
for f in "$src"/omp/rules/*.md; do
  name=$(basename "$f")
  if [[ $name == git-authorship.md ]]; then
    t=$(<"$f"); t=${t//@GIT_NAME@/$git_name}; t=${t//@GIT_EMAIL@/$git_email}
    printf '%s\n' "$t" >"$tmp/$name"
    f=$tmp/$name
  fi
  sync "$f" "$HOME/.omp/agent/rules/$name"
done
for f in "$HOME"/.omp/agent/rules/*.md; do
  [[ -e $f ]] || continue
  name=$(basename "$f")
  if [[ ! -f "$src/omp/rules/$name" ]]; then
    rm -f "$f"
    echo "removed ~/.omp/agent/rules/$name"
    changed=$((changed + 1))
  fi
done

sync "$src/CLAUDE.md" "$HOME/.claude/CLAUDE.md"
sync "$src/agents/skills/github-voice/SKILL.md" "$HOME/.claude/github-voice.md"

echo "$changed file(s) updated"
if [[ -z ${PI_CONFIG_FILES:-} ]]; then
  echo "note: PI_CONFIG_FILES unset; omp ignores roles-overlay.yml until you export" \
       "PI_CONFIG_FILES=\$HOME/.omp/agent/roles-overlay.yml"
fi
