# Hourly removal of what killed test runs leave in rootless podman: stopped
# testcontainers and the anonymous database volumes behind them (about 80G in
# four days). Containers without the testcontainers label, running containers
# and named volumes are never touched.
{ pkgs, ... }:

let
  staleHours = 24;

  prune = pkgs.writeShellApplication {
    name = "container-prune";
    runtimeInputs = with pkgs; [ coreutils findutils jq ];
    text = ''
      # The system podman, so its version matches the store's, and the setuid
      # newuidmap it needs for rootless storage.
      PATH="$PATH:/run/wrappers/bin:/run/current-system/sw/bin"
      dry=''${DRY_RUN:-0}
      cutoff=$(( $(date +%s) - ${toString staleHours} * 3600 ))

      # Neither removal uses --force: podman refuses a container that has
      # started again or a volume that has gained a container since the list.
      act() {
        if [ "$dry" = 0 ]; then
          xargs -r -n 20 podman "$@" || echo "some removals failed: podman $*"
        else
          echo "would run: podman $* on $(wc -l) items"
        fi
      }

      # ExitedAt is negative for a container that never recorded an exit.
      podman ps -a --filter label=org.testcontainers=true --format json |
        jq -r --argjson cutoff "$cutoff" '.[]?
          | select(.State == "exited" or .State == "created")
          | select((if .ExitedAt > 0 then .ExitedAt else .Created end) < $cutoff)
          | .Id' |
        act rm --volumes

      # podman ORs these two filters when given together, so intersect.
      comm -12 \
        <(podman volume ls --quiet --filter dangling=true | sort) \
        <(podman volume ls --filter until=${toString staleHours}h --format json |
          jq -r '.[]? | select(.Anonymous) | .Name' | sort) |
        act volume rm
    '';
  };
in
{
  home.packages = [ prune ];

  systemd.user.services.container-prune = {
    Unit.Description = "Remove stopped test containers and orphan volumes";
    Service = {
      Type = "oneshot";
      ExecStart = "${prune}/bin/container-prune";
      Nice = 19;
      IOSchedulingClass = "idle";
    };
  };

  systemd.user.timers.container-prune = {
    Unit.Description = "Hourly test container cleanup";
    Timer = {
      OnCalendar = "hourly";
      Persistent = true;
    };
    Install.WantedBy = [ "timers.target" ];
  };
}
