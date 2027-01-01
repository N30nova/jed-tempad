#!/usr/bin/env python3
"""Shared copies of lists whose servers allow only a few downloads for each internet address. python3 orbit.py OUT OLD
sats.json   : orbits of all active satellites (CelesTrak). Asked at most every 5 hours
launch.json : coming rocket launches (The Space Devs). At most every 2 hours
junk.json   : rocket stages and debris (CelesTrak). Once a day
why.json    : what each of those satellites is for and who runs it, from GCAT (J. McDowell, planet4589.org/space/gcat, CC BY 4.0). Once a day
Runs on GitHub without anybody. When a source refuses, the last good copy stays, with its own time."""
import json, os, re, sys, time, urllib.request as U
OUT, OLD = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
def get(u):
    return U.urlopen(U.Request(u, headers={'User-Agent': 'JedTemPad/1.0 (hobby project; https://github.com/N30nova/jed-tempad)'}), timeout=180).read().decode('utf-8')
def sats():
    d = re.sub(r'[ \r]+\n', '\n', get('https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle'))
    n = len(re.findall(r'\n1 \d', d))
    if n < 5000: raise ValueError(d[:120])
    return {'src': 'CelesTrak', 'n': n, 'tle': d}
def launch():
    j = json.loads(get('https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=20&hide_recent_previous=true')); L = []
    for x in j['results']:
        p = x.get('pad') or {}; L.append([x['id'], x['name'], x['net'], (x.get('status') or {}).get('name'), (x.get('launch_service_provider') or {}).get('name') or '',
            float(p.get('latitude') or 'nan'), float(p.get('longitude') or 'nan'), (p.get('name') or '') + ', ' + ((p.get('location') or {}).get('name') or '')])
    L = [x for x in L if x[5] == x[5] and x[6] == x[6]]
    if len(L) < 5: raise ValueError(len(L))
    return {'src': 'The Space Devs', 'l': L}
def num(q):
    """The five places of a catalogue number. Above 99999 the first place is a letter, without I and O"""
    return int(q) if q.strip().isdigit() else 'ABCDEFGHJKLMNPQRSTUVWXYZ'.index(q[0]) * 10000 + 100000 + int(q[1:])
def table(f):
    b = get('https://planet4589.org/space/gcat/tsv/' + f).split('\n'); h = b[0].lstrip('#').split('\t')
    for l in b[1:]:
        if l and l[0] != '#': yield dict(zip(h, [x.strip() for x in l.split('\t')]))
def why():
    T = json.load(open(f'{OUT}/sats.json', encoding='utf-8'))['tle'].split('\n'); A = {}
    for i in range(0, len(T) - 2, 3): A[num(T[i + 2][2:7])] = T[i].strip()
    S = {int(r['Satcat']): (r['JCAT'], r['Owner'], r['LDate'], r['State'], r['Manufacturer']) for r in table('cat/satcat.tsv') if r.get('Satcat', '').isdigit() and int(r['Satcat']) in A}
    P = {r['JCAT']: r for r in table('cat/psatcat.tsv')}; G = {}
    for r in table('tables/orgs.tsv'): G.setdefault(r['Code'], next((r[k] for k in ('EName', 'Name', 'ShortName') if r.get(k, '-') not in ('-', '')), ''))
    O, R, C, L, fam = [], [], [], {}, {}
    def ix(l, v):
        if v not in l: l.append(v)
        return l.index(v)
    stem = lambda n: re.split(r'[-\s]?\d', n)[0].strip()
    for n, name in A.items():
        p = P.get(S.get(n, ('',))[0])
        if not p or p['Category'] in ('', '-'): continue
        own = ', '.join(x for x in (G.get(c.rstrip('?'), '') for c in S[n][1].split('/')) if x); pr = p['Program'] if p['Program'] != '-' else ''
        c = p['Comment'] if p['Comment'] != '-' and 3 < len(p['Comment']) < 90 else ''
        d = lambda t: (lambda m: m and m[1] + ('-%02d' % ('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(m[2]) + 1) if m[2] else '') + ('-%02d' % int(m[3]) if m[3] else '') or '')(re.match(r'(\d{4})(?: ([A-Z][a-z]{2}))?(?: +(\d{1,2}))?', t or ''))
        v = [p['Category'], p['Class'][:1], ix(O, own), ix(R, pr)]; L[n] = v + [c, d(S[n][2]), ix(C, G.get(S[n][3].rstrip('?'), S[n][3])), d(p.get('TDate')), ix(O, ', '.join(x for x in (G.get(m.rstrip('?'), '') for m in S[n][4].split('/')) if x))]
        if len(stem(name)) > 3: fam.setdefault(stem(name), []).append(v)
    # The newest satellites are not in the catalogue yet. When all their many sisters do the same, so do they, and the app says so
    for n, name in A.items():
        f = fam.get(stem(name), [])
        if n not in L and len(f) >= 5 and len({x[0] for x in f}) == 1: L[n] = ['~' + f[-1][0], f[-1][1], f[-1][2], f[-1][3]]
    if len(L) < 9000: raise ValueError(len(L))
    print('why', len(L), 'of', len(A)); return {'src': 'Data from GCAT, J. McDowell, planet4589.org/space/gcat (CC BY 4.0)', 'o': O, 'g': R, 'c': C, 'l': L}
def junk():
    """Rocket stages that are bright, and the pieces of three satellites that were hit or blown up"""
    L = []
    for g in ('visual', 'fengyun-1c-debris', 'cosmos-2251-debris', 'iridium-33-debris'):
        T = re.sub(r'[ \r]+\n', '\n', get('https://celestrak.org/NORAD/elements/gp.php?GROUP=' + g + '&FORMAT=tle')).split('\n')
        for i in range(0, len(T) - 2, 3):
            if re.search(r' (R/B|DEB)', T[i]) and T[i + 1][:2] == '1 ': L.append('\n'.join(T[i:i + 3]))
        time.sleep(2)
    if len(L) < 1000: raise ValueError(len(L))
    return {'src': 'CelesTrak', 'n': len(L), 'tle': '\n'.join(L) + '\n'}
new = 0
for f, fn, h in (('sats', sats, 5), ('launch', launch, 2), ('why', why, 23), ('junk', junk, 23)):
    try: o = json.load(open(f'{OLD}/{f}.json', encoding='utf-8'))
    except Exception: o = None
    if not o or time.time() - o['at'] > h * 3600 or f == 'why' and 'c' not in o:
        try: o = {'at': int(time.time()), **fn()}; new += 1; print(f, 'new')
        except Exception as e: print(f, 'FAILED', repr(e)[:200])
    if o: json.dump(o, open(f'{OUT}/{f}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('new', new)
if new: open(f'{OUT}/.new', 'w').close()
