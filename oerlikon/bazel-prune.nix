# Hourly cap on Bazel disk usage. Nothing in Bazel bounds output bases (one
# per workspace path, so one per agent-slice worktree, ~5-8G each) or
# --disk_cache dirs (100G in four days of agent rounds), and the apollo dev
# containers set their own --output_user_root/--disk_cache under the mounted
# worktree, so a bazelrc flag on the host cannot reach them. This prunes
# from outside, which works no matter how a container was started.
#
#   - output bases: removed when command.log is untouched for staleDays
#     (Bazel's server exits after 3h idle by default, so nothing is live)
#   - disk caches: once a cache is over capGiB, the oldest-mtime blobs are
#     deleted until it is at 80% of the cap (Bazel touches mtime on cache
#     hits, so this is LRU). A missing blob is just a cache miss.
#   - per-worktree roots and disk caches (bazel-wt-*, bazel-disk-*) in
#     apollo's .cache: also removed whole once idle for staleDays, because
#     their worktrees are deleted without them
#   - repo contents cache: copies that no output base links to and no build
#     has used for repoStaleHours. Every new worktree adds its own copies of
#     the same repos (200G in five days)
{ pkgs, ... }:

let
  staleDays = 3;
  capGiB = 100;
  repoStaleHours = 24;

  # Globs, expanded by the script. Output-base roots contain <md5>/ dirs.
  outputRoots = [
    "/data/cache/bazel"
    "/data/cache/bazel-ubuntu"
    "/data/ApolloCache/bazel"
    "/data/ApolloCache/bazel-review-b"
    "/data/code/apollo/.cache/bazel"
    "/data/code/apollo-wt/*/.cache/bazel"
  ];
  laneRoots = [
    "/data/code/apollo/.cache/bazel-wt-*"
    "/data/code/apollo/.cache/bazel-s1check-*"
  ];
  laneDiskCaches = [ "/data/code/apollo/.cache/bazel-disk-*" ];
  diskCaches = [
    "/data/cache/build"
    "/data/cache/bazel-disk-*"
    "/data/ApolloCache/build"
    "/data/code/apollo/.cache/build"
    "/data/code/apollo-wt/*/.cache/build"
    "/data/code/*/.bazel-disk-cache"
  ];

  repoContents = "/data/cache/repo-contents";
  # Trees searched for output bases, wherever --output_base put them.
  baseParents = [
    "\"$HOME/.cache\""
    "/data/cache"
    "/data/code/*/.cache"
    "/data/code/apollo-wt/*/.cache"
  ];

  prune = pkgs.writeShellApplication {
    name = "bazel-cache-prune";
    runtimeInputs = with pkgs; [ coreutils findutils gawk gnused ];
    text = ''
      shopt -s nullglob
      dry=''${DRY_RUN:-0}
      cap=$(( ${toString capGiB} * 1024 * 1024 * 1024 ))
      target=$(( cap * 8 / 10 ))

      remove() {
        [ "$dry" = 0 ] || return 0
        chmod -R u+w "$1"
        rm -rf "$1"
      }

      for root in ${toString (outputRoots ++ laneRoots)}; do
        [ -d "$root" ] || continue
        for ob in "$root"/*/; do
          ob=''${ob%/}
          [[ $(basename "$ob") =~ ^[0-9a-f]{32}$ ]] || continue
          stamp="$ob/command.log"
          [ -e "$stamp" ] || stamp="$ob"
          if [ -z "$(find "$stamp" -maxdepth 0 -mtime -${toString staleDays})" ]; then
            echo "expunge $ob ($(du -sh "$ob" | cut -f1))"
            remove "$ob"
          fi
        done
      done

      # A lane root still holds install/ after its last output base goes.
      # Creating or removing a base touches the root, so an old mtime means
      # no build is starting in it.
      for root in ${toString laneRoots}; do
        [ -d "$root/install" ] || continue
        bases=("$root"/*/DO_NOT_BUILD_HERE)
        [ "''${#bases[@]}" = 0 ] || continue
        [ -z "$(find "$root" -maxdepth 0 -mtime -${toString staleDays})" ] || continue
        echo "remove empty root $root"
        remove "$root"
      done

      for dc in ${toString laneDiskCaches}; do
        [ -d "$dc" ] || continue
        [ -z "$(find "$dc" -mtime -${toString staleDays} -print -quit)" ] || continue
        echo "remove idle disk cache $dc ($(du -sh "$dc" | cut -f1))"
        remove "$dc"
      done

      for dc in ${toString (diskCaches ++ laneDiskCaches)}; do
        [ -d "$dc" ] || continue
        used=$(du -sb "$dc" | cut -f1)
        [ "$used" -gt "$cap" ] || continue
        echo "trim $dc: $(( used >> 30 ))G > ${toString capGiB}G"
        find "$dc" -type f -printf '%T@ %s %p\n' | sort -n |
          awk -v excess=$(( used - target )) '{ if (freed >= excess) exit; freed += $2; sub(/^[^ ]+ [^ ]+ /, ""); print }' |
          if [ "$dry" = 0 ]; then xargs -r -d '\n' rm -f; else wc -l | sed 's/$/ files would be removed/'; fi
      done

      # Prints <hash>/<uuid> for every repo contents copy an output base links
      # to. Fails if a base's links cannot be read, so callers never act on a
      # partial list. Errors while searching for bases are ignored: ~/.cache
      # has container storage this user cannot enter.
      linked_copies() {
        local bases ext=() b
        bases=$(
          for parent in ${toString baseParents}; do
            [ -d "$parent" ] || continue
            find "$parent" -maxdepth 5 -ignore_readdir_race \
              \( -path ${repoContents} -o -name external -o -name execroot \) -prune \
              -o -name DO_NOT_BUILD_HERE -printf '%h\n' 2>/dev/null || true
          done
          # Running servers, in case one keeps its base somewhere else.
          cat /proc/[0-9]*/cmdline 2>/dev/null | tr '\0' '\n' | sed -n 's/^--output_base=//p' || true
        )
        while IFS= read -r b; do
          if [ -d "$b/external" ]; then ext+=("$b/external"); fi
        done < <(sort -u <<< "$bases")
        [ "''${#ext[@]}" -gt 0 ] || return 0
        find "''${ext[@]}" -maxdepth 1 -ignore_readdir_race -type l -printf '%l\n' |
          sed -nE 's#^.*/repo-contents/([0-9a-f]{64}/[^/]+).*$#\1#p' | sort -u
      }

      # Bazel looks a copy up by its .recorded_inputs file and touches that
      # file on every use. Hiding that file, waiting, and checking the links
      # again before deleting keeps a copy that a build picked up in between.
      # Records left hidden by an interrupted run go through the same check.
      rc=${repoContents}
      if [ -d "$rc" ]; then
        q=/data/cache/.repo-contents-quarantine
        work=$(mktemp -d)
        trap 'rm -rf "$work"' EXIT
        linked_copies > "$work/linked"
        find "$rc" -mindepth 2 -maxdepth 2 -ignore_readdir_race -name '*.recorded_inputs' \
          -mmin +${toString (repoStaleHours * 60)} -printf '%P\n' |
          sed 's/\.recorded_inputs$//' | sort > "$work/idle"
        comm -23 "$work/idle" "$work/linked" > "$work/stale"
        echo "repo contents: $(wc -l < "$work/stale") unused copies"
        if [ "$dry" = 0 ]; then
          while IFS= read -r k; do
            mkdir -p "$q/''${k%/*}"
            mv "$rc/$k.recorded_inputs" "$q/$k.recorded_inputs"
          done < "$work/stale"
          if [ -d "$q" ]; then
            sleep 30
            find "$q" -mindepth 2 -maxdepth 2 -name '*.recorded_inputs' -printf '%P\n' |
              sed 's/\.recorded_inputs$//' | sort > "$work/held"
            # Unreadable links: put everything back.
            linked_copies > "$work/linked" || cp "$work/held" "$work/linked"
            comm -12 "$work/held" "$work/linked" > "$work/restore"
            while IFS= read -r k; do
              echo "restore $k"
              mv "$q/$k.recorded_inputs" "$rc/$k.recorded_inputs"
            done < "$work/restore"
            comm -23 "$work/held" "$work/restore" > "$work/delete"
            while IFS= read -r k; do
              [ ! -e "$rc/$k" ] || remove "$rc/$k"
              rm -f "$q/$k.recorded_inputs"
            done < "$work/delete"
            rm -rf "$q"
          fi
        fi
      fi
    '';
  };
in
{
  home.packages = [ prune ];

  systemd.user.services.bazel-cache-prune = {
    Unit.Description = "Cap Bazel output bases, disk caches and repo contents";
    Service = {
      Type = "oneshot";
      ExecStart = "${prune}/bin/bazel-cache-prune";
      Nice = 19;
      IOSchedulingClass = "idle";
    };
  };

  systemd.user.timers.bazel-cache-prune = {
    Unit.Description = "Hourly Bazel cache cap";
    Timer = {
      OnCalendar = "hourly";
      Persistent = true;
    };
    Install.WantedBy = [ "timers.target" ];
  };
}
