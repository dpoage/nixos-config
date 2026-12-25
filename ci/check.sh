#!/usr/bin/env bash
# Evaluate every host plus the Pattern-layer example, and build the flake-input
# packages cache.nixos.org lacks. pattern-cli is a private git+ssh input; an
# empty stub stands in so this runs without credentials. Evaluation warnings
# are echoed as GitHub annotations rather than failing the check.
#
# --inputs-only skips the prose budget, which no input bump can change; the
# daily update uses it so an over-budget main does not hold back updates.
set -euo pipefail
cd "$(dirname "$0")/.."

stub=(--override-input pattern-cli path:./ci/pattern-cli-stub)
case "${1:-}" in
  "") nix run "${stub[@]}" .#prose-budget ;;
  --inputs-only) ;;
  *) echo "usage: ci/check.sh [--inputs-only]" >&2; exit 2 ;;
esac
log=$(mktemp)
trap 'rm -f "$log"' EXIT

eval_drv() {
  local name=$1 attr=$2 status=0
  echo ">> evaluating $name"
  nix eval --raw --option allow-import-from-derivation false "${stub[@]}" \
    ".#$attr.drvPath" 2>"$log" || status=$?
  cat "$log" >&2
  grep -h 'evaluation warning:' "$log" | sed "s/^/::warning title=$name::/" || true
  [ "$status" -eq 0 ] || exit "$status"
  echo
}

hosts=$(nix eval --raw "${stub[@]}" .#nixosConfigurations \
  --apply 'cs: builtins.concatStringsSep " " (builtins.attrNames cs)')
for host in $hosts; do
  eval_drv "$host" "nixosConfigurations.$host.config.system.build.toplevel"
done

# Fails if a shared layer depends on the personal layer or on dpoage.
eval_drv patternlabs-example checks.x86_64-linux.patternlabs-example

echo ">> building beads, omp and blood"
nix build --no-link --print-build-logs "${stub[@]}" \
  .#nixosConfigurations.tunguska.pkgs.beads \
  .#nixosConfigurations.tunguska.pkgs.omp \
  .#nixosConfigurations.tunguska.config.home-manager.users.dustin.programs.blood.package
