#!/usr/bin/env python3
"""Link beads to GitHub issues: one managed comment per issue, an assignee, and each bead's external_ref.

  beads_sweep.py MAPPING.json [--beads-dir DIR] [--assignee LOGIN] [--apply]

MAPPING.json maps "repo#N" (Pattern-Labs) or "owner/repo#N" to a list of bead IDs.
Each issue gets one comment, marked with MARKER, that lists its beads as a task list
(closed beads checked). Re-running edits that comment in place. Without --apply,
the tool prints the plan and writes nothing.
"""

import argparse
import json
import subprocess
import sys

ORG = "Pattern-Labs"
MARKER = "<!-- beads-sweep -->"


def run(cmd, cwd=None, stdin=None):
    r = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{' '.join(cmd[:4])} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def gh_api(path, method="GET", body=None):
    cmd = ["gh", "api", "-X", method, path]
    if body is not None:
        cmd += ["--input", "-"]
    out = run(cmd, stdin=json.dumps(body) if body is not None else None)
    return json.loads(out) if out.strip() else None


def parse_ref(ref):
    repo, _, num = ref.rpartition("#")
    if not num.isdigit() or not repo:
        sys.exit(f"bad issue ref {ref!r}; expected repo#N or owner/repo#N")
    return (repo if "/" in repo else f"{ORG}/{repo}"), int(num)


def external_ref(full_repo, num, beads_repo):
    return f"gh-{num}" if full_repo.split("/")[1] == beads_repo else f"{full_repo}#{num}"


def comment_body(ids, beads):
    lines = [MARKER, "Beads:"]
    for i in ids:
        b = beads[i]
        mark = "x" if b["status"] == "closed" else " "
        lines.append(f"- [{mark}] `{i}` {b['title']}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mapping")
    ap.add_argument("--beads-dir", default=".", help="repo whose .beads holds the beads (default: cwd)")
    ap.add_argument("--assignee", help="GitHub login to assign (default: the gh user)")
    ap.add_argument("--apply", action="store_true", help="write; without it, print the plan")
    a = ap.parse_args()

    mapping = json.load(open(a.mapping))
    beads = {b["id"]: b for b in json.loads(run(["bd", "list", "--all", "--json", "--limit", "0"], cwd=a.beads_dir))}
    missing = sorted({i for ids in mapping.values() for i in ids} - beads.keys())
    if missing:
        sys.exit(f"unknown beads: {' '.join(missing)}")
    beads_repo = run(["git", "rev-parse", "--show-toplevel"], cwd=a.beads_dir).strip().rsplit("/", 1)[1]
    me = a.assignee or gh_api("user")["login"]

    for ref, ids in mapping.items():
        full_repo, num = parse_ref(ref)
        base = f"repos/{full_repo}/issues/{num}"
        issue = gh_api(base)
        actions = []
        if me not in {u["login"] for u in issue["assignees"]}:
            actions.append(f"assign {me}")
        body = comment_body(ids, beads)
        mine = [c for c in gh_api(f"{base}/comments?per_page=100")
                if c["user"]["login"] == me and c["body"].startswith(MARKER)]
        if not mine:
            actions.append(f"comment ({len(ids)} beads)")
        elif mine[0]["body"] != body:
            actions.append(f"edit comment ({len(ids)} beads)")
        xref = external_ref(full_repo, num, beads_repo)
        relink = [i for i in ids if beads[i].get("external_ref") != xref]
        if relink:
            actions.append(f"external_ref {xref} on {len(relink)} beads")
        print(f"{ref}\t{'; '.join(actions) or 'ok'}")
        if not a.apply or not actions:
            continue
        if f"assign {me}" in actions:
            gh_api(f"{base}/assignees", "POST", {"assignees": [me]})
        if not mine:
            gh_api(f"{base}/comments", "POST", {"body": body})
        elif mine[0]["body"] != body:
            gh_api(f"repos/{full_repo}/issues/comments/{mine[0]['id']}", "PATCH", {"body": body})
        if relink:
            run(["bd", "update", *relink, "--external-ref", xref], cwd=a.beads_dir)


if __name__ == "__main__":
    main()
