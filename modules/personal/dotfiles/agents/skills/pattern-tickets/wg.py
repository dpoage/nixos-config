#!/usr/bin/env python3
"""Audit and set the Working Group and Status of Pattern-Labs GitHub issues on Pattern Project #44.

  wg.py audit [--author U] [--assignee U] [--workgroup WG] [--state open|closed|all]
  wg.py set REPO#N... [--workgroup WG] [--status S] [--force] [--apply]

`set` is a dry run unless --apply is given. It never replaces a different
non-empty value unless --force is given.
"""

import argparse
import json
import subprocess
import sys

ORG = "Pattern-Labs"
PROJECT = 44
WG_FIELD = "Working Group"
STATUS_FIELD = "Status"
EMPTY = {None, "No Status"}

# Workgroup -> (Working Group option on #44, tracker, repos).
WORKGROUPS = {
    "vehicle-performance": ("Vehicle Performance", "github",
                            ["apollo", "logging", "vehicle_configurations"]),
    "build-robots": ("Build Robots", "github",
                     ["robot-provisioning", "robot-provisioning-fleet", "aethon", "controller"]),
    "pulse": ("Pulse / Copilot", "openproject",
              ["the_cloud", "pattern_cli", "pattern_tools", "protobufs", "reactions"]),
}
REPO_WG = {repo: wg for wg, (_, _, repos) in WORKGROUPS.items() for repo in repos}

ITEM_FIELDS = """
  id number title state repository { name }
  projectItems(first: 20, includeArchived: true) { nodes { id isArchived project { number }
    wg: fieldValueByName(name: "%s") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
    status: fieldValueByName(name: "%s") { ... on ProjectV2ItemFieldSingleSelectValue { name } } } }
""" % (WG_FIELD, STATUS_FIELD)


def gql(query, **variables):
    cmd = ["gh", "api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        cmd += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"gh api graphql failed: {r.stderr.strip() or r.stdout.strip()}")
    return json.loads(r.stdout)["data"]


def project_meta():
    """Return the project ID and {field name: (field ID, {option name: option ID})}."""
    sel = "... on ProjectV2SingleSelectField { id options { id name } }"
    d = gql("""query($org: String!, $n: Int!) { organization(login: $org) { projectV2(number: $n) { id
        wg: field(name: "%s") { %s } status: field(name: "%s") { %s } } } }"""
            % (WG_FIELD, sel, STATUS_FIELD, sel), org=ORG, n=PROJECT)["organization"]["projectV2"]
    return d["id"], {name: (d[key]["id"], {o["name"]: o["id"] for o in d[key]["options"]})
                     for key, name in (("wg", WG_FIELD), ("status", STATUS_FIELD))}


def p44_item(issue):
    """Return (item ID, {field name: value}) for the issue's #44 item, or (None, {})."""
    for it in issue["projectItems"]["nodes"]:
        if it["project"]["number"] == PROJECT:
            return it["id"], {WG_FIELD: (it["wg"] or {}).get("name"),
                              STATUS_FIELD: (it["status"] or {}).get("name"),
                              "archived": it["isArchived"]}
    return None, {}


def ref(issue):
    return f"{issue['repository']['name']}#{issue['number']}"


def resolve_wg(name):
    if name not in WORKGROUPS:
        sys.exit(f"unknown workgroup {name!r}; choose from {', '.join(WORKGROUPS)}")
    return name


def resolve_option(field, options, name):
    """Match an option exactly, else by suffix, so 'Done' finds '✅ Done'."""
    if name in options:
        return name
    hits = [o for o in options if o.endswith(name)]
    if len(hits) != 1:
        sys.exit(f"#{PROJECT} {field} has no single option matching {name!r}; options: {sorted(options)}")
    return hits[0]


def audit(a):
    wgs = [resolve_wg(a.workgroup)] if a.workgroup else list(WORKGROUPS)
    who = (f" author:{a.author}" if a.author else "") + (f" assignee:{a.assignee}" if a.assignee else "")
    state = "" if a.state == "all" else f" is:{a.state}"
    for wg in wgs:
        option, tracker, repos = WORKGROUPS[wg]
        if tracker != "github":
            print(f"# {wg}: tracked in OpenProject, skipped")
            continue
        q = f"is:issue{state}{who} " + " ".join(f"repo:{ORG}/{r}" for r in repos)
        cursor = None
        while True:
            d = gql("""query($q: String!, $after: String) {
              search(type: ISSUE, query: $q, first: 100, after: $after) {
                pageInfo { hasNextPage endCursor }
                nodes { ... on Issue { %s } } } }""" % ITEM_FIELDS,
                    q=q, **({"after": cursor} if cursor else {}))["search"]
            for issue in d["nodes"]:
                item, cur = p44_item(issue)
                wg_cur, status = cur.get(WG_FIELD), cur.get(STATUS_FIELD)
                if wg_cur == option and status not in EMPTY:
                    continue
                why = ("not on #44" if not item else
                       "no Working Group" if not wg_cur else
                       f"Working Group={wg_cur}" if wg_cur != option else "no Status")
                print(f"{ref(issue)}\t{issue['state']}\t{why}\tStatus={status}\t{issue['title']}")
            if not d["pageInfo"]["hasNextPage"]:
                break
            cursor = d["pageInfo"]["endCursor"]


def set_fields(a):
    project_id, fields = project_meta()
    status = resolve_option(STATUS_FIELD, fields[STATUS_FIELD][1], a.status) if a.status else None
    for r in a.refs:
        repo, _, num = r.partition("#")
        if not num.isdigit():
            sys.exit(f"bad issue ref {r!r}; expected REPO#N")
        wg = a.workgroup or REPO_WG.get(repo)
        if not wg:
            sys.exit(f"{r}: repo has no default workgroup; pass --workgroup")
        # A routed workgroup key, or any #44 option ("Test and Deploy").
        option = WORKGROUPS[wg][0] if wg in WORKGROUPS else wg
        want = {WG_FIELD: resolve_option(WG_FIELD, fields[WG_FIELD][1], option)}
        if status:
            want[STATUS_FIELD] = status
        issue = gql("""query($o: String!, $r: String!, $n: Int!) {
          repository(owner: $o, name: $r) { issue(number: $n) { %s } } }""" % ITEM_FIELDS,
                    o=ORG, r=repo, n=int(num))["repository"]["issue"]
        item, cur = p44_item(issue)
        changes = []
        for field, value in want.items():
            old = cur.get(field)
            if old == value:
                continue
            if old not in EMPTY and not a.force:
                print(f"{r}\tskip\t{field}={old}; pass --force to replace with {value}")
                continue
            changes.append((field, old, value))
        if not changes:
            print(f"{r}\tok\t" + ", ".join(f"{f}={cur.get(f)}" for f in want))
            continue
        archived = cur.get("archived")
        plan = ("add to #44; " if not item else "(archived) " if archived else "") + "; ".join(
            f"{f}: {old or '(none)'} -> {new}" for f, old, new in changes)
        if not a.apply:
            print(f"{r}\twould\t{plan}")
            continue
        if not item:
            item = gql("""mutation($p: ID!, $c: ID!) {
              addProjectV2ItemById(input: {projectId: $p, contentId: $c}) { item { id } } }""",
                       p=project_id, c=issue["id"])["addProjectV2ItemById"]["item"]["id"]
        # GitHub rejects field updates on archived items: unarchive, update, archive again.
        if archived:
            gql("""mutation($p: ID!, $i: ID!) { unarchiveProjectV2Item(input: {projectId: $p, itemId: $i}) {
              item { id } } }""", p=project_id, i=item)
        for field, _, value in changes:
            field_id, options = fields[field]
            gql("""mutation($p: ID!, $i: ID!, $f: ID!, $o: String!) {
              updateProjectV2ItemFieldValue(input: {projectId: $p, itemId: $i, fieldId: $f,
                value: {singleSelectOptionId: $o}}) { projectV2Item { id } } }""",
                p=project_id, i=item, f=field_id, o=options[value])
        if archived:
            gql("""mutation($p: ID!, $i: ID!) { archiveProjectV2Item(input: {projectId: $p, itemId: $i}) {
              item { id } } }""", p=project_id, i=item)
        print(f"{r}\tset\t{plan}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    au = sub.add_parser("audit", help="list issues whose Working Group or Status is missing or different")
    au.add_argument("--author")
    au.add_argument("--assignee")
    au.add_argument("--workgroup", help=", ".join(WORKGROUPS))
    au.add_argument("--state", choices=["open", "closed", "all"], default="open")
    au.set_defaults(fn=audit)
    st = sub.add_parser("set", help="add issues to #44 and set their Working Group and Status")
    st.add_argument("refs", nargs="+", metavar="REPO#N")
    st.add_argument("--workgroup", help="override the repo default: " + ", ".join(WORKGROUPS)
                    + ", or any #44 Working Group option")
    st.add_argument("--status", help="#44 Status option; a unique suffix works ('Done')")
    st.add_argument("--force", action="store_true", help="replace a different non-empty value")
    st.add_argument("--apply", action="store_true", help="write; without it, print the plan")
    st.set_defaults(fn=set_fields)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
