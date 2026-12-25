#!/usr/bin/env bash
# desk.sh: the tools of a cloud desk. One desk folder ($CLOUD_DESK) serves one repository.
# Run "desk.sh help" for the commands. Settings: $CLOUD_DESK/desk.env, written by "init".
set -uo pipefail
die() { echo "desk: $*" >&2; exit 1; }
D=${CLOUD_DESK:-}; [ -n "$D" ] || [ "${1:-help}" = help ] || die "set CLOUD_DESK to the desk folder"
ME=$(readlink -f "$0"); SELF=$(dirname "$ME")
cmd=${1:-help}; [ $# -gt 0 ] && shift
if [ "$cmd" != init ] && [ "$cmd" != help ]; then
  [ -f "$D/desk.env" ] || die "no $D/desk.env: run 'desk.sh init <checkout>' first"
  # shellcheck disable=SC1091
  . "$D/desk.env"; G=$D/repo.git; API=repos/$SLUG
fi

fetch_cloud() { git -C "$G" fetch -q --prune origin '+refs/heads/cloud/*:refs/heads/cloud/*'; }
first_line() { git -C "$G" show "$1:cloud-report/REPORT.md" 2>/dev/null | grep -m1 . | cut -c1-200; }
session_id() { awk -F'\t' -v n="$1" '$1==n{i=$2} END{print i}' "$D/sessions.tsv"; }
new_media() { # <commit>: media paths that the commit adds or changes against its parent. Compared file by file:
  # a check of "objects new to origin" misses a file that some older branch on origin already holds.
  git -C "$G" diff --no-renames --name-only --diff-filter=AMT "$1^" "$1" | { grep -Ei "$MEDIA_RE" || true; }
}
no_report_tree() { # <tree sha>: prints the sha of the same tree without cloud-report/
  gh api "$API/git/trees" -f base_tree="$1" -f 'tree[][path]=cloud-report' -f 'tree[][mode]=040000' \
    -f 'tree[][type]=tree' -F 'tree[][sha]=null' --jq .sha
}

case $cmd in
init) # init <checkout>
  REPO=$(git -C "${1:?checkout path}" rev-parse --show-toplevel) || die "not a git checkout: $1"
  url=$(git -C "$REPO" remote get-url origin) || die "no remote 'origin'"
  SLUG=$(sed -E 's#^(git@github\.com:|ssh://git@github\.com/|https://github\.com/)##; s#\.git$##' <<<"$url")
  mkdir -p "$D"/{briefs,log,reports,keep,tmp}
  if [ ! -d "$D/repo.git" ]; then
    git init -q --bare "$D/repo.git"
    common=$(cd "$REPO" && cd "$(git rev-parse --git-common-dir)" && pwd)
    echo "$common/objects" > "$D/repo.git/objects/info/alternates"
    git -C "$D/repo.git" remote add origin "$url"
  fi
  [ -f "$D/desk.env" ] || cat > "$D/desk.env" <<ENV
REPO='$REPO'
SLUG='$SLUG'
# Paths that never go to the cloud inside a base: media, binaries, makers' documents.
MEDIA_RE='\.(glb|gltf|blend|png|jpe?g|webp|ktx2?|exr|hdr|wav|ogg|mp3|flac|pdf|step|stp|stl|obj|svg|bin|dxf|zip|gz|npy|pkl|sqlite|db)\$|/refs/|/sheets/'
# First report lines that "watch" prints as an event.
EVENT_RE='^(\*\*)?(DONE|ALARM|STOP|WAITING)|^PARTIAL.*(question|ruling|RED|STOP)'
ENV
  for t in _common.md _slice.md _verify.md _hunt.md; do [ -f "$D/briefs/$t" ] || cp "$SELF/$t" "$D/briefs/$t" || die "template $t not found beside desk.sh"; done
  touch "$D/sessions.tsv" "$D/dropped.tsv" "$D/CURRENT.md"
  echo "desk $D for $SLUG ($REPO). Fill every FILL: line in $D/briefs/_*.md before the first launch." ;;

brief) # brief <name>: briefs/<name>.md + the standard parts -> briefs/<name>.full.md
  n=${1:?name}; src=$D/briefs/$n.md; [ -s "$src" ] || die "no brief $src"
  case $n in slice-*) parts=_slice.md ;; verify-*) parts="_common.md _verify.md" ;;
    hunt-*) parts="_common.md _hunt.md" ;; *) parts=_common.md ;; esac
  for p in $parts; do grep -q 'FILL:' "$D/briefs/$p" && die "$D/briefs/$p still has a FILL: line"; done
  { for p in $parts; do sed "s/@NAME@/$n/g" "$D/briefs/$p"; echo; done; cat "$src"; } > "$D/briefs/$n.full.md"
  echo "$n: $(wc -c < "$D/briefs/$n.full.md") bytes ($parts)" ;;

launch) # launch <name>...: one cloud session per name; claude refuses a pipe, so `script` gives it a terminal
  for n; do
    bash "$ME" brief "$n" || exit 1
    L=$D/log/$n.start
    ( cd "$REPO" && B=$D/briefs/$n.full.md script -qefc \
        'env -u DISPLAY -u WAYLAND_DISPLAY BROWSER=/bin/false timeout --foreground 90 claude --cloud "$(cat "$B")"' \
        "$L" </dev/null >/dev/null )
    id=$(grep -aoE 'session_[A-Za-z0-9]+' "$L" | head -1)
    printf '%s\t%s\t%s\n' "$n" "${id:-FAILED}" "$(date -u +%FT%TZ)" | tee -a "$D/sessions.tsv"
    [ -n "$id" ] || { tail -c 600 "$L"; exit 1; }
  done ;;

say) # say <session name> "<text>": a message to a running session
  id=$(session_id "${1:?session name}"); [ -n "$id" ] || die "NOT SENT: no session named $1 in sessions.tsv"
  cd "$REPO" && timeout --foreground 60 claude --cloud "$id" -p "${2:?text}" </dev/null | head -1 ;;

poll) # poll: one line per cloud/* branch: name, tip, commit time (UTC), first report line
  fetch_cloud || die "fetch failed"
  git -C "$G" for-each-ref --format='%(refname:short) %(objectname) %(committerdate:unix)' refs/heads/cloud |
    while read -r b s t; do echo "$b ${s:0:9} $(date -u -d "@$t" +%FT%TZ) $(first_line "$s")"; done ;;

watch) # watch [seconds, default 100]: runs for ever; prints "EVENT <branch> <line>" for each new first report line that matches EVENT_RE
  cd "$D" || exit 1; touch seen.txt; first=1; [ -s seen.txt ] && first=0
  while :; do
    if bash "$ME" poll > now.tmp 2>/dev/null; then
      mv now.tmp now.txt
      grep -v '^cloud/base-' now.txt | while read -r b _ _ line; do
        grep -Eq "$EVENT_RE" <<<"$line" || continue
        k="$b ${line:0:90}"; grep -qxF -- "$k" seen.txt && continue
        echo "$k" >> seen.txt; [ $first = 1 ] || echo "EVENT ${b#cloud/} $line"
      done
      first=0
    fi
    sleep "${1:-100}"
  done ;;

stale) # stale [minutes, default 60]: non-base branches silent for that long, up to 8 h: age, name, first report line
  fetch_cloud || die "fetch failed"; m=${1:-60}; now=$(date +%s)
  git -C "$G" for-each-ref --format='%(refname:short) %(committerdate:unix)' refs/heads/cloud | grep -v '^cloud/base-' |
    while read -r b t; do a=$(( (now - t) / 60 ))
      [ "$a" -ge "$m" ] && [ "$a" -le 480 ] && echo "$a ${b#cloud/} | $(first_line "$b" | cut -c1-110)"; done | sort -n ;;

nudge) # nudge [minutes, default 20]: messages every session older than that whose name has no branch yet
  m=${1:-20}; fetch_cloud || die "fetch failed"
  while IFS=$'\t' read -r n id t; do
    [ "$id" = FAILED ] && continue
    git -C "$G" show-ref -q --verify "refs/heads/cloud/$n" && continue
    cut -f1 "$D/dropped.tsv" | grep -qxF "$n" && continue
    [ $(( $(date +%s) - $(date -d "$t" +%s) )) -gt $(( m * 60 )) ] || continue
    echo -n "$n: "; bash "$ME" say "$n" "From the desk: there is no branch cloud/$n on origin yet. If you have not begun, begin now with the brief above and carry it through to the end without waiting for anyone. If you are at work, push now what you have (an early cloud-report/REPORT.md whose first line starts with PARTIAL:), then go on; push after each stage."
  done < "$D/sessions.tsv" ;;

report) # report <branch without cloud/> [bytes, default 6000]: the head of its REPORT.md, fresh from origin
  n=${1:?branch}; git -C "$G" fetch -q origin "+refs/heads/cloud/$n:refs/heads/cloud/$n" || die "no cloud/$n on origin"
  echo "######## $n $(git -C "$G" log -1 --format='%h %cd' "cloud/$n")"
  git -C "$G" show "cloud/$n:cloud-report/REPORT.md" | head -c "${2:-6000}"; echo ;;

get) # get <branch>...: copies the branch's whole cloud-report/ into reports/<branch>/
  for n; do rm -rf "$D/reports/$n"; mkdir -p "$D/reports/$n"
    git -C "$G" fetch -q origin "+refs/heads/cloud/$n:refs/heads/cloud/$n" &&
      git -C "$G" archive "cloud/$n" cloud-report | tar x -C "$D/reports/$n" --strip-components=1
    echo "$n: $(find "$D/reports/$n" -type f | wc -l) files"; done ;;

base) # base <hash> <pushed parent, e.g. origin/main> <name>: ONE commit with <hash>'s tree on the parent, new media put back or left out. Pushes NOTHING.
  T=${1:?hash}; P=${2:?pushed parent ref}; N=${3:?name}; W=$D/tmp
  git -C "$G" fetch -q --prune origin '+refs/heads/*:refs/remotes/origin/*' || die "fetch failed"
  [ -z "$(git -C "$G" rev-list -n1 "$P" --not --remotes=origin)" ] || die "the parent $P is not on origin"
  ( set -e; cd "$G"; export TMPDIR=$W GIT_INDEX_FILE=$W/ix.$N; rm -f "$GIT_INDEX_FILE"
    git read-tree "$T"
    git diff --no-renames --name-only --diff-filter=AMT "$P" "$T" | { grep -Ei "$MEDIA_RE" || true; } > "$W/bad.$N"
    while read -r f; do o=$(git ls-tree "$P" -- "$f")
      if [ -n "$o" ]; then echo "back: $f"; printf '%s\n' "$o" | git update-index --index-info
      else echo "OUT: $f"; printf '0 0000000000000000000000000000000000000000\t%s\n' "$f" | git update-index --index-info; fi
    done < "$W/bad.$N"
    t=$(git write-tree)
    c=$(git commit-tree "$t" -p "$P" -m "Cloud base: the tree of $T; new media left out or put back to the pushed version")
    echo "$c" > "$W/base.$N"
    echo "differs from $T:"; git diff --name-only "$c" "$T"
    echo "base-$N $c" ) || die "base failed"
  echo "MEDIA THAT DIFFERS FROM THE PARENT:"; m=$(new_media "$(cat "$W/base.$N")"); echo "${m:-none}" ;;

push-base) # push-base <name>: pushes the commit that "base <..> <name>" made to cloud/base-<name>; refuses if a media file differs from the pushed parent
  N=${1:?name}; c=$(cat "$D/tmp/base.$N" 2>/dev/null) || die "no base named $N: run 'base' first"
  git -C "$G" fetch -q --prune origin '+refs/heads/*:refs/remotes/origin/*' || die "fetch failed"
  [ -z "$(git -C "$G" rev-list -n1 "$c^" --not --remotes=origin)" ] || die "REFUSED, the base's parent is not on origin"
  m=$(new_media "$c"); [ -z "$m" ] || die "REFUSED, media that differs from the pushed parent:
$m"
  git -C "$G" push origin "$c:refs/heads/cloud/base-$N" ;;

land) # land <branch> <base sha> "<subject>": cloud/<branch>-land = ONE commit on <base> with the branch's tree without cloud-report/. Only for a branch that never merged main.
  n=${1:?branch}; h=$(gh api "$API/git/ref/heads/cloud/$n" --jq .object.sha) || die "no cloud/$n"
  base=$(gh api "$API/commits/${2:?base sha}" --jq .sha) || die "no commit $2"
  t=$(no_report_tree "$(gh api "$API/git/commits/$h" --jq .tree.sha)") || die "tree failed"
  c=$(gh api "$API/git/commits" -f message="${3:?subject}" -f tree="$t" -f "parents[]=$base" --jq .sha) || die "commit failed"
  gh api "$API/git/refs" -f ref="refs/heads/cloud/$n-land" -f sha="$c" --jq .object.sha 2>/dev/null ||
    gh api -X PATCH "$API/git/refs/heads/cloud/$n-land" -f sha="$c" -F force=true --jq .object.sha
  gh api "$API/compare/$base...$c" --jq '.files[]|.filename+" +"+(.additions|tostring)+" -"+(.deletions|tostring)' ;;

strip) # strip <branch>: one more commit on cloud/<branch> that only deletes cloud-report/ (copy kept in keep/). For a branch that merged main.
  n=${1:?branch}; bash "$ME" get "$n" && mkdir -p "$D/keep/$n" && cp -rf "$D/reports/$n/." "$D/keep/$n/"
  [ -s "$D/keep/$n/REPORT.md" ] || die "no copy of the report: not stripped"
  h=$(gh api "$API/git/ref/heads/cloud/$n" --jq .object.sha) || die "no cloud/$n"
  t=$(no_report_tree "$(gh api "$API/git/commits/$h" --jq .tree.sha)") || die "tree failed"
  c=$(gh api "$API/git/commits" -f message="Take the cloud session's report off the branch" -f tree="$t" -f "parents[]=$h" --jq .sha) || die "commit failed"
  gh api -X PATCH "$API/git/refs/heads/cloud/$n" -f sha="$c" --jq .object.sha
  gh api "$API/compare/$h...$c" --jq '.files[]|.filename+" "+.status' ;;

drop) # drop <branch>...: deletes cloud/<branch> on origin after a copy of its report is in reports/; logs to dropped.tsv
  for n; do
    bash "$ME" get "$n" >/dev/null && [ -s "$D/reports/$n/REPORT.md" ] || { echo "no copy of the report: $n NOT dropped"; continue; }
    s=$(gh api "$API/git/ref/heads/cloud/$n" --jq .object.sha) &&
      gh api -X DELETE "$API/git/refs/heads/cloud/$n" &&
      printf '%s\t%s\t%s\n' "$n" "$s" "$(date -u +%FT%TZ)" | tee -a "$D/dropped.tsv"
  done ;;

log) # log "<text>": one line with the true UTC time into CURRENT.md
  echo "$(date -u +%m-%dT%H:%MZ): ${1:?text}" >> "$D/CURRENT.md" ;;

help | *) grep -E '^[a-z|-]+\) #' "$0" | sed -E 's/^([a-z|-]+)\) # /  /' ;;
esac
