#!/usr/bin/env python3
"""Offline structure-cost analysis of omp session transcripts (stdlib only).

Usage:
    structure_cost.py <session-root>... [--json OUT] [--jobs N]

A root is an FX sessions directory (for example ~/.omp/agent/sessions/-code-the_cloud*)
or the factory-bench runs directory (~/.cache/factory-bench/runs). Shell-style globs
in a root are expanded. Every *.jsonl below each root is parsed.

Bench runs are excluded when result.json is missing or its void list is non-empty;
excluded runs are counted and reported. Prints Markdown tables for questions Q1-Q5.
--json also writes the table rows as JSON.
"""

import argparse
import collections
import concurrent.futures as cf
import datetime as dt
import glob
import json
import os
import re
import statistics
import sys

COMMIT_RE = re.compile(r'\bgit\s+commit(?![\w-])')
EDIT_TOOLS = frozenset(('edit', 'write', 'ast_edit'))
IMPL_ROLES = ('implementer', 'implementer-max')
SELF_CHECK = (
    ('mutant', re.compile(r'mutant|mutation', re.I)),
    ('env_i', re.compile(r'\benv\s+-i\b')),
    ('md5', re.compile(r'md5sum')),
    ('diff_stat', re.compile(r'git\s+diff\s+(?:--stat|--shortstat|--numstat|-U0)\b')),
    ('suite', re.compile(r'\b(?:go\s+test|pytest|cargo\s+test|npm\s+test|bun\s+test|'
                         r'make\s+(?:test|check)|just\s+test)\b')),
)
SOFT_RE = re.compile(r'\[budget notice\].*?soft budget:\s*(\d+)', re.S)
TIME_BUDGET_RE = re.compile(r'time budget|max_time|softRequestBudget|wall[- ]?clock budget', re.I)
IDLE_TEXT = 'Last turn had no tool call'
TIMEOUT_TEXT_RE = re.compile(r'timed out|timeout exceeded|killed after', re.I)
SWEEP_LINE_RE = re.compile(r'\bsweeps?\b.*\bcandidates?\b', re.I)
CAND_RE = re.compile(r'(\d+)\s+candidates?', re.I)
CONF_RE = re.compile(r'(\d+)\s+confirmed', re.I)
SWEEP_NONE_RE = re.compile(r'\bsweeps?\b\W{0,4}none', re.I)
SWEEP_NA_RE = re.compile(r'\bno sweeps?\b|\bno sweepers\b|\bsweepers? (?:all )?(?:failed|were not|was not)\b|\bsweeps? (?:failed|did not run)\b|HTTP 429|rate[- ]limit|\bI (?:spawned|used|ran) no sweep', re.I)
VERDICT_RE = re.compile(r'VERDICT:\s*(APPROVE|REJECT)')
BENCH_RE = re.compile(r'(.*/factory-bench/runs/[^/]+)/')
ARM_RE = re.compile(r'-((?:peer-)?advisor-(?:turn|end)|solo|split|gang3-cross|gang3-coop|gang3|review-solo)-r\d+-')


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for b in content:
            if isinstance(b, str):
                parts.append(b)
            elif isinstance(b, dict) and b.get('type') == 'text':
                parts.append(b.get('text', ''))
        return '\n'.join(parts)
    return ''


def parse_ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
    except ValueError:
        return None


def classify_post(name, cmd):
    if name in EDIT_TOOLS:
        return 'edit'
    if name == 'bash':
        if COMMIT_RE.search(cmd):
            return 'commit'
        for label, rx in SELF_CHECK:
            if rx.search(cmd):
                return 'selfcheck:' + label
        return 'bash:other'
    return 'other'


def scan_user_text(rec, txt, pos):
    if IDLE_TEXT in txt:
        rec['idle'] += 1
        rec['events'].append(('idle', pos, ['idle-reminder']))
    rec['budget_soft'].extend(int(m.group(1)) for m in SOFT_RE.finditer(txt))
    if TIME_BUDGET_RE.search(txt):
        rec['time_budget_text'] += 1


def analyze(path):
    """Parse one transcript into a compact record. Runs in a worker process."""
    rec = {'path': path, 'agent': None, 'parent': None, 'exit': None, 'sys_budget': False,
           'budget_soft': [], 'time_budget_text': 0, 'idle': 0, 'bash_results': 0,
           'bash_meta_timeouts': 0, 'bash_text_timeouts': 0, 'wall_notice': 0,
           'msgs': [], 'events': [], 'first_ts': None, 'last_ts': None,
           'task_sweepers': 0}
    flat = []
    final_text = ''
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ts = parse_ts(e.get('timestamp'))
            if ts is not None:
                if rec['first_ts'] is None:
                    rec['first_ts'] = ts
                rec['last_ts'] = ts
            kind = e.get('type')
            if kind == 'session':
                rec['parent'] = e.get('parentSession')
            elif kind == 'session_init':
                if rec['agent'] is None:
                    rec['agent'] = e.get('agent')
                if TIME_BUDGET_RE.search(text_of(e.get('systemPrompt'))):
                    rec['sys_budget'] = True
            elif kind == 'custom':
                if e.get('customType') == 'session_exit':
                    rec['exit'] = (e.get('data') or {}).get('reason')
            elif kind == 'custom_message':
                scan_user_text(rec, text_of(e.get('content')), len(rec['msgs']))
                if e.get('customType') == 'advisor':
                    rec['events'].append(('advisor', len(rec['msgs']), None))
            elif kind == 'ttsr_injection':
                rec['events'].append(('ttsr', len(rec['msgs']), list(e.get('injectedRules') or [])))
            elif kind == 'message':
                m = e.get('message') or {}
                role = m.get('role')
                if role == 'assistant':
                    content = m.get('content') or []
                    calls = []
                    if isinstance(content, list):
                        for b in content:
                            if not (isinstance(b, dict) and b.get('type') == 'toolCall'):
                                continue
                            args = b.get('arguments') if isinstance(b.get('arguments'), dict) else {}
                            name = b.get('name') or ''
                            cmd = args.get('command')
                            calls.append((name, cmd if isinstance(cmd, str) else ''))
                            if name == 'task':
                                for t in args.get('tasks') or []:
                                    if isinstance(t, dict) and t.get('agent') == 'sweeper':
                                        rec['task_sweepers'] += 1
                    usage = m.get('usage') or {}
                    cost = float(((usage.get('cost') or {}).get('total')) or 0.0)
                    txt = text_of(content)
                    if txt.strip():
                        final_text = txt
                    stop = m.get('stopReason')
                    has_yield = any(n == 'yield' for n, _ in calls)
                    has_edit = any(n in EDIT_TOOLS for n, _ in calls)
                    rec['msgs'].append((ts, int(usage.get('output') or 0), cost,
                                        stop == 'stop', has_yield, has_edit, len(calls)))
                    mi = len(rec['msgs']) - 1
                    flat.extend((mi, n, c) for n, c in calls)
                elif role == 'toolResult':
                    if m.get('toolName') == 'bash':
                        rec['bash_results'] += 1
                        d = m.get('details') or {}
                        to, wt = d.get('timeoutSeconds'), d.get('wallTimeMs')
                        if isinstance(to, (int, float)) and isinstance(wt, (int, float)) and wt >= to * 1000:
                            rec['bash_meta_timeouts'] += 1
                        txt = text_of(m.get('content'))
                        if TIMEOUT_TEXT_RE.search(txt) and 'Backgrounded as job' not in txt:
                            rec['bash_text_timeouts'] += 1
                    if (m.get('details') or {}).get('wallTimeNoticeEmitted'):
                        rec['wall_notice'] += 1
                elif role in ('user', 'developer'):
                    scan_user_text(rec, text_of(m.get('content')), len(rec['msgs']))

    # Sweep / verdict parse of the final assistant text.
    sweep_status, cands, confs = 'absent', None, None
    for ln in final_text.splitlines():
        if SWEEP_LINE_RE.search(ln):
            cm, cfm = CAND_RE.search(ln), CONF_RE.search(ln)
            if cm and cfm:
                sweep_status, cands, confs = 'line', int(cm.group(1)), int(cfm.group(1))
                break
    if sweep_status == 'absent' and SWEEP_NONE_RE.search(final_text):
        sweep_status = 'none'
    vm = VERDICT_RE.search(final_text)
    rec.update(sweep_status=sweep_status, cands=cands, confs=confs,
               blocking='BLOCKING' in final_text, verdict=vm.group(1) if vm else None,
               sweep_na=bool(SWEEP_NA_RE.search(final_text)))

    # Q1: split at the first git commit issued through bash.
    msgs = rec['msgs']
    ci = next((k for k, (_, n, c) in enumerate(flat) if n == 'bash' and COMMIT_RE.search(c)), None)
    commit = {'has': ci is not None, 'total_calls': len(flat), 'out_total': sum(m[1] for m in msgs),
              'cost_total': sum(m[2] for m in msgs),
              'wall_total': (rec['last_ts'] - rec['first_ts']) if rec['first_ts'] and rec['last_ts'] else None}
    if ci is not None:
        mi0 = flat[ci][0]
        post = flat[ci + 1:]
        classes = collections.Counter(classify_post(n, c) for _, n, c in post)
        seen_edit, fix = False, False
        for _, n, c in post:
            k = classify_post(n, c)
            if k == 'edit':
                seen_edit = True
            elif k == 'commit' and seen_edit:
                fix = True
        pm = msgs[mi0 + 1:]
        t0 = msgs[mi0][0]
        commit.update(post_calls=len(post), classes=dict(classes), post_edit=bool(classes.get('edit')),
                      fix_commit=fix, n_commits=1 + sum(1 for _, n, c in post if n == 'bash' and COMMIT_RE.search(c)),
                      post_out=sum(m[1] for m in pm), post_cost=sum(m[2] for m in pm),
                      post_wall=(rec['last_ts'] - t0) if (rec['last_ts'] and t0) else None)
    rec['commit'] = commit
    return rec


def discover(roots):
    files, excluded, run_meta, run_arm = [], {}, {}, {}
    for root in roots:
        for r in sorted(glob.glob(os.path.expanduser(root))):
            r = os.path.realpath(r)
            if os.path.basename(r) == 'runs' and 'factory-bench' in r:
                for d in sorted(os.listdir(r)):
                    run = os.path.join(r, d)
                    if os.path.isdir(run) and not os.path.isfile(os.path.join(run, 'result.json')):
                        excluded[run] = 'missing result.json'
            for p in glob.glob(os.path.join(r, '**', '*.jsonl'), recursive=True):
                p = os.path.realpath(p)
                if BENCH_RE.match(p) and '/sessions-' not in p:
                    continue
                m = BENCH_RE.match(p)
                if m:
                    run = m.group(1)
                    if run not in run_meta and run not in excluded:
                        res_path = os.path.join(run, 'result.json')
                        if not os.path.isfile(res_path):
                            excluded[run] = 'missing result.json'
                        else:
                            with open(res_path) as fh:
                                res = json.load(fh)
                            run_arm[run] = res.get('arm') or 'unknown'
                            if res.get('void'):
                                excluded[run] = 'void'
                            else:
                                run_meta[run] = res
                    if run in excluded:
                        continue
                files.append(p)
    return sorted(set(files)), excluded, run_meta, run_arm


def arm_of_run(run, run_arm):
    if run in run_arm:
        return run_arm[run]
    m = ARM_RE.search(os.path.basename(run))
    return m.group(1) if m else 'unknown'


def pct(a, b):
    return '%.1f%%' % (100.0 * a / b) if b else 'n/a'


def fmt(x, nd=4):
    return '%.*f' % (nd, x) if isinstance(x, float) else str(x)


def table(headers, rows):
    out = ['| ' + ' | '.join(headers) + ' |', '|' + '|'.join('---' for _ in headers) + '|']
    for r in rows:
        out.append('| ' + ' | '.join(str(c) for c in r) + ' |')
    return '\n'.join(out)


def windows(r):
    """Per TTSR/idle event: cost of assistant turns from the event until the next yield or stop."""
    msgs = r['msgs']
    n = len(msgs)
    res = []
    for kind, pos, rules in r['events']:
        if kind == 'advisor':
            continue
        end = None
        for j in range(pos, n):
            if msgs[j][3] or msgs[j][4]:
                end = j
                break
        if end is None and n > pos:
            end = n - 1
        cost = sum(msgs[j][2] for j in range(pos, end + 1)) if end is not None else 0.0
        finished = pos > 0 and (msgs[pos - 1][3] or msgs[pos - 1][4])
        res.append({'rules': rules, 'cost': cost, 'finished': finished,
                    'span': (pos, end) if end is not None else None})
    return res


def q1(recs):
    groups = collections.defaultdict(list)
    for r in recs:
        if r['role'] in IMPL_ROLES:
            groups[(r['corpus'], r['role'])].append(r['commit'])
    headers = ['corpus', 'role', 'transcripts', 'with commit', 'post-commit tool-call share',
               'post-commit output-token share', 'post-commit cost share', 'post-commit wall share',
               'self-check share of post calls', 'edit share of post calls',
               'transcripts with post-commit edit', 'transcripts with edit+re-commit']
    rows, detail = [], []
    for key in sorted(groups):
        cs = groups[key]
        w = [c for c in cs if c['has']]
        tot_calls = sum(c['total_calls'] for c in w)
        post_calls = sum(c['post_calls'] for c in w)
        out_t = sum(c['out_total'] for c in w)
        post_out = sum(c['post_out'] for c in w)
        cost_t = sum(c['cost_total'] for c in w)
        post_cost = sum(c['post_cost'] for c in w)
        wt = [c for c in w if c['wall_total'] and c['post_wall'] is not None]
        wall_t = sum(c['wall_total'] for c in wt)
        post_wall = sum(c['post_wall'] for c in wt)
        sc = sum(v for c in w for k, v in c['classes'].items() if k.startswith('selfcheck'))
        ed = sum(v for c in w for k, v in c['classes'].items() if k == 'edit')
        rows.append([key[0], key[1], len(cs), len(w), pct(post_calls, tot_calls), pct(post_out, out_t),
                     pct(post_cost, cost_t), pct(post_wall, wall_t), pct(sc, post_calls), pct(ed, post_calls),
                     sum(1 for c in w if c['post_edit']), sum(1 for c in w if c['fix_commit'])])
        cls = collections.Counter()
        for c in w:
            cls.update(c['classes'])
        detail.append([key[0], key[1]] + [cls.get(k, 0) for k in
                      ('selfcheck:mutant', 'selfcheck:env_i', 'selfcheck:md5', 'selfcheck:diff_stat',
                       'selfcheck:suite', 'bash:other', 'edit', 'other')])
    t1 = table(headers, rows)
    t1b = table(['corpus', 'role', 'mutant', 'env -i', 'md5', 'diff stat', 'suite re-run',
                 'other bash', 'edit', 'other'], detail)
    return ('Q1. Post-first-commit phase of implementer transcripts', [t1, t1b],
            'Split point: first bash call matching `git commit` (not commit-tree/commit-graph). '
            'Post-phase output and cost count assistant messages after the commit message; '
            'post calls count every tool call after the commit call. Wall share uses transcript '
            'first-to-last timestamps and commit-message-to-last timestamps.')


def q2(recs, children, by_path):
    rows = []
    spawner_roles = sorted({by_path[os.path.realpath(r['parent'])]['role'] for r in recs
                            if r['role'] == 'sweeper' and r['parent'] and os.path.realpath(r['parent']) in by_path})
    for corpus in ('fx', 'bench'):
        for spawner in spawner_roles:
            ss = [r for r in recs if r['corpus'] == corpus and r['role'] == spawner]
            if not ss:
                continue
            kids = {id(o): [c for c in children.get(o['path'], []) if c['role'] == 'sweeper'] for o in ss}
            n_with = sum(1 for o in ss if kids[id(o)])
            n_kids = sum(len(v) for v in kids.values())
            spawns_task = sum(o['task_sweepers'] for o in ss)
            sw_cost = sum(c['commit']['cost_total'] for v in kids.values() for c in v)
            own_cost = sum(o['commit']['cost_total'] for o in ss)
            parsed = sum(1 for o in ss if o['sweep_status'] == 'line')
            none_ = sum(1 for o in ss if o['sweep_status'] == 'none')
            cands = sum(o['cands'] or 0 for o in ss if o['sweep_status'] == 'line')
            confs = sum(o['confs'] or 0 for o in ss if o['sweep_status'] == 'line')
            conf_block = sum(1 for o in ss if (o['confs'] or 0) > 0 and o['blocking'])
            na = sum(1 for o in ss if o['sweep_na'])
            rows.append([corpus, spawner, len(ss), n_with, n_kids, spawns_task, fmt(sw_cost, 2),
                         fmt(own_cost, 2), pct(sw_cost, sw_cost + own_cost), parsed, none_, na,
                         cands, confs, conf_block])
    headers = ['corpus', 'spawner role', 'spawner transcripts', 'with sweeper children',
               'sweeper child transcripts', 'task items with agent=sweeper', 'sweeper cost (USD)',
               'spawner own cost (USD)', 'sweeper share of spawner+sweeper cost',
               'sweep line parsed', 'sweep: none', 'final text says sweepers unused or failed',
               'candidates (parsed lines)', 'confirmed (parsed lines)', 'spawners with confirmed>0 and BLOCKING']
    return ('Q2. Sweeper fan-out by spawner', [table(headers, rows)],
            'Sweeper children are sessions whose parentSession is the spawner transcript. '
            'Oracle-spawned sweeps leave no explicit agent field in the task items, so the child count is the '
            'reliable spawn count. Candidate and confirmed counts come only from a final-text line that names '
            'both. The BLOCKING column is a substring test on the spawner final text and is not a link from a '
            'sweep lead to a finding.')



def q3(recs):
    agg = collections.defaultdict(lambda: {'fire': 0, 'tx': set(), 'cost': 0.0, 'fin': 0})
    union = collections.defaultdict(float)
    counts = collections.Counter()
    for r in recs:
        if r['role'] in (None, 'advisor'):
            continue
        ws = windows(r)
        covered = set()
        for w in ws:
            for rule in w['rules']:
                a = agg[(r['corpus'], r['role'], rule)]
                a['fire'] += 1
                a['tx'].add(r['path'])
                a['cost'] += w['cost']
                a['fin'] += int(w['finished'])
            if w['span']:
                covered.update(range(w['span'][0], w['span'][1] + 1))
        union[(r['corpus'], r['role'])] += sum(r['msgs'][j][2] for j in covered)
        counts[(r['corpus'], r['role'])] += len(r['msgs'])
    rows = []
    for key in sorted(agg):
        a = agg[key]
        rows.append([key[0], key[1], key[2], a['fire'], len(a['tx']),
                     fmt(a['cost'], 3), fmt(a['cost'] / a['fire'], 4) if a['fire'] else 'n/a',
                     a['fin'], pct(a['fin'], a['fire'])])
    rows.append(['', '', '---', '', '', '', '', '', ''])
    for key in sorted(union):
        rows.append([key[0], key[1], 'union of all window turns', '', '', fmt(union[key], 3), '', '', ''])
    headers = ['corpus', 'role', 'rule', 'firings', 'transcripts', 'window cost sum (USD)',
               'mean window cost (USD)', 're-woke after yield/stop', 're-woke share']
    return ('Q3. TTSR and idle-reminder firings', [table(headers, rows)],
            'Window = assistant turns from the firing to the next assistant message that yields or '
            'stops. Windows of several firings in one turn overlap, so the per-rule sums can double '
            'count; the union rows count each assistant message once. Idle reminders (user text '
            '"Last turn had no tool call") are a re-wake class and appear as rule idle-reminder.')


def q4(recs):
    rows = []
    for corpus in ('fx', 'bench'):
        rs = [r for r in recs if r['corpus'] == corpus and r['role'] not in ('advisor',)]
        if not rs:
            continue
        exits = collections.Counter(r['exit'] or 'none' for r in rs)
        softs = sorted({v for r in rs for v in r['budget_soft']})
        bud = [r for r in rs if r['budget_soft']]
        rows.append([corpus, len(rs), len(bud), ','.join(map(str, softs)) or 'none',
                     sum(1 for r in rs if r['time_budget_text']), sum(1 for r in rs if r['sys_budget']),
                     exits.get('dispose', 0), exits.get('sighup', 0), exits.get('manual', 0),
                     exits.get('timeout', 0), sum(r['bash_results'] for r in rs),
                     sum(r['bash_meta_timeouts'] for r in rs), sum(r['bash_text_timeouts'] for r in rs),
                     sum(r['wall_notice'] for r in rs)])
    headers = ['corpus', 'transcripts', 'with budget notice', 'soft budgets seen',
               'time-budget text (user/dev)', 'budget text in system prompt', 'exit dispose',
               'exit sighup', 'exit manual', 'exit timeout', 'bash results',
               'bash timeouts (metadata)', 'bash timeouts (text)', 'wall-time notices']
    return ('Q4. Request and time budget visibility; forced stops', [table(headers, rows)],
            'Budget notices are the "[budget notice]" developer messages. "budget text in system '
            'prompt" matches budget/time-limit words in the agent definition and is not an injected '
            'number. Bash timeouts: metadata = wallTimeMs >= timeoutSeconds*1000; text = output says '
            '"timed out"/"killed after" (background-job announcements excluded). Exit reasons come from '
            'the session_exit custom entry. A `sighup` exit is a signal, not a budget stop.')


def q5(recs, excluded, run_meta, run_arm):
    impl = [r for r in recs if r['corpus'] == 'bench' and r['role'] == 'implementer']
    advisors = {r['impl_of']: r for r in recs if r['role'] == 'advisor' and r.get('impl_of')}
    arms = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in impl:
        run = r['run']
        a = arms[arm_of_run(run, run_arm)]
        a['files'] += 1
        a['impl_cost'] += r['commit']['cost_total']
        evs = [e for e in r['events'] if e[0] == 'advisor']
        a['notes'] += len(evs)
        a['files_with_notes'] += int(bool(evs))
        n = len(r['msgs'])
        for k, (kind, pos, _) in enumerate(evs):
            nxt = evs[k + 1][1] if k + 1 < len(evs) else n
            if any(r['msgs'][j][5] for j in range(pos, min(nxt, n))):
                a['followed_by_edit'] += 1
        adv = advisors.get(r['path'])
        if adv:
            a['advisor_cost'] += sum(m[2] for m in adv['msgs'])
    for run, meta in run_meta.items():
        a = arms[arm_of_run(run, run_arm)]
        a['runs'] += 1
        h = meta.get('hidden') or {}
        if h.get('total'):
            a['pass_frac'] += h.get('passed', 0) / h['total']
            a['pass_n'] += 1
    ex = collections.Counter()
    for run, why in excluded.items():
        ex[(arm_of_run(run, run_arm), why)] += 1
    arm_names = sorted(set(arms) | {k[0] for k in ex})
    rows = []
    for arm in arm_names:
        a = arms.get(arm, {})
        notes = int(a.get('notes', 0))
        rows.append([arm, int(a.get('runs', 0)), int(a.get('files', 0)),
                     ' / '.join('%s=%d' % (k[1], v) for k, v in ex.items() if k[0] == arm) or 'none',
                     int(a.get('files_with_notes', 0)), notes,
                     fmt(notes / a['files'], 2) if a.get('files') else 'n/a',
                     int(a.get('followed_by_edit', 0)), pct(a.get('followed_by_edit', 0), notes),
                     fmt(a.get('impl_cost', 0.0), 2), fmt(a.get('advisor_cost', 0.0), 2),
                     fmt(a['pass_frac'] / a['pass_n'], 3) if a.get('pass_n') else 'n/a'])
    headers = ['arm', 'runs (included)', 'implementer files', 'excluded runs', 'files with notes',
               'advisor notes', 'notes per file', 'notes followed by edit', 'edit share of notes',
               'implementer cost (USD)', 'advisor cost (USD)',
               'mean hidden pass fraction']
    return ('Q5. Advisor arms in bench runs', [table(headers, rows)],
            'A note is followed by an edit when an edit/write/ast_edit call occurs after the note and '
            'before the next note (or the end of the transcript). The advisor cost is the cost of the '
            '__advisor transcript linked by path to its implementer transcript. Hidden pass fraction '
            'is hidden.passed/hidden.total averaged over included runs.')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('roots', nargs='+')
    ap.add_argument('--json', dest='json_out')
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    args = ap.parse_args()

    files, excluded, run_meta, run_arm = discover(args.roots)
    if not files:
        print('no transcripts found under: ' + ' '.join(args.roots), file=sys.stderr)
        return 1
    with cf.ProcessPoolExecutor(max_workers=args.jobs) as ex:
        recs = list(ex.map(analyze, files, chunksize=4))

    by_path = {r['path']: r for r in recs}
    for r in recs:
        r['role'] = 'advisor' if os.path.basename(r['path']).startswith('__advisor') else (
            r['agent'] or ('bench-root' if BENCH_RE.match(r['path']) else 'unknown'))
        m = BENCH_RE.match(r['path'])
        r['run'] = m.group(1) if m else None
        r['corpus'] = 'bench' if m else 'fx'
        r['impl_of'] = (os.path.dirname(r['path']) + '.jsonl') if r['role'] == 'advisor' else None
    children = collections.defaultdict(list)
    for r in recs:
        if r['parent']:
            children[os.path.realpath(r['parent'])].append(r)


    sections = [q1(recs), q2(recs, children, by_path), q3(recs), q4(recs),
                q5(recs, excluded, run_meta, run_arm)]

    print('# structure_cost output\n')
    corpus_counts = collections.Counter((r['corpus'], r['role']) for r in recs)
    print('Transcripts analysed: %d (fx %d, bench %d). Bench runs included: %d; excluded: %d (%s).\n' % (
        len(recs), sum(1 for r in recs if r['corpus'] == 'fx'),
        sum(1 for r in recs if r['corpus'] == 'bench'), len(run_meta), len(excluded),
        ', '.join('%s=%d' % (w, sum(1 for v in excluded.values() if v == w))
                  for w in sorted(set(excluded.values())))))
    print('Role counts: ' + ', '.join('%s/%s=%d' % (c, role, n) for (c, role), n in sorted(corpus_counts.items())) + '\n')
    out_json = {}
    for title, tables, note in sections:
        print('## ' + title + '\n')
        for t in tables:
            print(t + '\n')
        print(note + '\n')
        out_json[title] = tables
    if args.json_out:
        with open(args.json_out, 'w') as fh:
            json.dump(out_json, fh, indent=2)
    return 0


if __name__ == '__main__':
    sys.exit(main())
