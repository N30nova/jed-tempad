#!/usr/bin/env python3
"""Abandoned places and schools for the Earth. python3 places.py OUT OLD
lost.json : places of lost.txt (read up one by one) plus ghost towns of Wikidata, whose access is not known
uni.json  : universities, colleges, technical and vocational schools of Wikidata. sec.json : secondary and other schools that have a website
sgs.json  : schools of Singapore, Ministry of Education list on data.gov.sg, with places of OpenStreetMap. No names of staff
Once a week on GitHub. When a source refuses, the last good copy stays."""
import json, os, re, subprocess, sys, time, urllib.parse as P, urllib.request as U
OUT, OLD = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'JedTemPad/1.0 (hobby project; https://github.com/N30nova/jed-tempad)'
def get(u, data=None, n=6):
    for i in range(n):
        try: return U.urlopen(U.Request(u, data=data and P.urlencode(data).encode(), headers={'User-Agent': UA, 'Accept': 'application/json'}), timeout=120).read().decode()
        except Exception as e:
            err = e; time.sleep(8 + 8 * i)
    raise err
def sparql(q): return [{k: v['value'] for k, v in r.items()} for r in json.loads(get('https://query.wikidata.org/sparql?format=json', {'query': q}))['results']['bindings']]
def point(s): m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', s or ''); return (round(float(m[2]), 5), round(float(m[1]), 5)) if m else None
qid = lambda u: u.rsplit('/', 1)[1]
def year(s): m = re.match(r'(-?)0*(\d+)-', s or ''); return (m[2] + (' BC' if m[1] else '')) if m else ''
def pic(s): return P.unquote(s.rsplit('/', 1)[1]) if s else ''
def site(s): return s if re.match(r'https?://[^\s"<>]+$', s or '') and len(s) < 160 else ''
LB = 'SERVICE wikibase:label{bd:serviceParam wikibase:language "en,mul,de,fr,es,it,pt,nl,ru,ja,zh".}'
def lost():
    R = [l.rstrip('\n').split('|') for l in open(HERE + '/lost.txt', encoding='utf-8') if l.strip() and l[0] != '#']; W = {}
    for i in range(0, len(R), 40):
        j = json.loads(get('https://en.wikipedia.org/w/api.php', dict(action='query', format='json', formatversion=2, redirects=1, prop='pageprops|coordinates', ppprop='wikibase_item', colimit='max', titles='|'.join(r[0] for r in R[i:i + 40]))))['query']
        go = {a['from']: a['to'] for k in ('normalized', 'redirects') for a in j.get(k, [])}; pg = {p['title']: p for p in j['pages']}
        for r in R[i:i + 40]:
            t = r[0]
            for _ in range(3): t = go.get(t, t)
            p = pg.get(t, {}); W[r[0]] = (t, p.get('pageprops', {}).get('wikibase_item'), (p.get('coordinates') or [{}])[0])
        time.sleep(3)
    ids = ' '.join('wd:' + w[1] for w in W.values() if w[1]); D = {}
    for r in sparql('SELECT ?x ?c ?i ?w ?nLabel WHERE{VALUES ?x{%s} OPTIONAL{?x wdt:P625 ?c} OPTIONAL{?x wdt:P18 ?i} OPTIONAL{?x wdt:P856 ?w} OPTIONAL{?x wdt:P17 ?n} %s}' % (ids, LB)): D.setdefault(qid(r['x']), r)
    L, seen = [], set()
    for r in R:
        t, q, c = W[r[0]]; d = D.get(q, {}); p = (len(r) > 7 and tuple(map(float, r[7].split(',')))) or point(d.get('c')) or (c.get('lat') is not None and (round(c['lat'], 5), round(c['lon'], 5)))
        if not p: print('no place for', r[0]); continue
        seen.add(q); L.append([r[0].replace(' (South Shetland Islands)', '').replace(' (Florida)', '').replace(' (IRT Lexington Avenue Line)', ''), p[0], p[1], r[1], d.get('nLabel', ''), pic(d.get('i')), r[3], r[4], r[2], r[5], r[6], t, site(d.get('w'))])
    n = len(L); G = {}
    for r in sparql('SELECT ?x ?xLabel ?c ?i ?w ?nLabel ?a ?z ?art WHERE{?x wdt:P31/wdt:P279* wd:Q74047; wdt:P625 ?c. OPTIONAL{?x wdt:P18 ?i} OPTIONAL{?x wdt:P856 ?w} OPTIONAL{?x wdt:P17 ?n} OPTIONAL{?x wdt:P571 ?a} OPTIONAL{?x wdt:P576 ?z} OPTIONAL{?art schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>} %s}' % LB): G.setdefault(qid(r['x']), r)
    for q, r in G.items():
        p = point(r['c'])
        if q in seen or not p or re.match(r'Q\d+$', r['xLabel']): continue
        L.append([r['xLabel'][:90], p[0], p[1], '', r.get('nLabel', ''), pic(r.get('i')), year(r.get('a')), year(r.get('z')), '', '', '', P.unquote(r['art'].rsplit('/', 1)[1]).replace('_', ' ') if r.get('art') else '', site(r.get('w'))])
    if n < 70 or len(L) < 1500: raise ValueError((n, len(L)))
    return {'src': 'Wikipedia (CC BY-SA 4.0), Wikidata (CC0)', 'n': n, 'l': L}
KIND = (('p', 'Q1542938 Q1371037 Q1664720'), ('v', 'Q322563 Q1322402 Q15936437'), ('c', 'Q189004 Q1336920 Q5341295'), ('h', 'Q159334 Q9826 Q3914'), ('u', 'Q3918 Q875538 Q902104 Q23002039 Q15936437 Q62078547 Q265662 Q1767829 Q38723'))
def uni():
    A = {}
    for k, cl in KIND:
        for c in cl.split():
            # Secondary schools only with a website, because there are far too many
            web = '?x wdt:P856 ?w.' if k == 'h' else 'OPTIONAL{?x wdt:P856 ?w}'
            try: rows = sparql('SELECT ?x ?c ?w ?a ?n ?t WHERE{?x wdt:P31 wd:%s; wdt:P625 ?c. %s OPTIONAL{?x wdt:P571 ?a} OPTIONAL{?x wdt:P17 ?n} OPTIONAL{?x wdt:P131 ?t} FILTER NOT EXISTS{?x wdt:P576 []} FILTER NOT EXISTS{?x wdt:P3999 []}}' % (c, web))
            except Exception as e: print(k, c, 'FAILED', repr(e)[:90]); continue
            for r in rows:
                q = qid(r['x']); p = point(r['c'])
                if p and q not in A or k == 'u' and p: A[q] = [k, p, site(r.get('w')), year(r.get('a')), qid(r['n']) if r.get('n') else '', qid(r['t']) if r.get('t') else '']
            print(k, c, len(rows), flush=True); time.sleep(2)
    N = {}; ids = sorted(set(A) | {a[4] for a in A.values() if a[4]} | {a[5] for a in A.values() if a[5]})
    for i in range(0, len(ids), 600):
        for r in sparql('SELECT ?x ?xLabel WHERE{VALUES ?x{%s} %s}' % (' '.join('wd:' + q for q in ids[i:i + 600]), LB)): N[qid(r['x'])] = r['xLabel']
    C, L = [], []
    def ix(v):
        if v not in C: C.append(v)
        return C.index(v)
    for q, a in A.items():
        n = N.get(q, '')
        if not n or re.match(r'Q\d+$', n): continue
        t = N.get(a[5], ''); L.append([n[:110], a[1][0], a[1][1], a[0], ix(N.get(a[4], '')), '' if re.match(r'Q\d+$', t) else t[:50], a[2], a[3]])
    S = [x for x in L if x[3] == 'h']; L = [x for x in L if x[3] != 'h']
    if len(L) < 15000 or len(S) < 15000: raise ValueError((len(L), len(S)))
    json.dump({'at': int(time.time()), 'src': 'Wikidata (CC0)', 'c': C, 'l': S}, open(f'{OUT}/sec.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return {'src': 'Wikidata (CC0)', 'c': C, 'l': L}
def sgs():
    R = json.loads(get('https://data.gov.sg/api/action/datastore_search?resource_id=d_688b934f82c1059ed0a6993d2a829089&limit=1000'))['result']['records']; O = []
    for h in ('https://overpass-api.de/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.private.coffee/api/interpreter'):
        try: O = json.loads(get(h, {'data': '[out:json][timeout:60];nwr[amenity~"^(school|college|university)$"][name](1.15,103.59,1.48,104.1);out tags center;'}, 2))['elements']
        except Exception as e: print('osm', repr(e)[:80]); continue
        if len(O) > 200: break
    key = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r"\b(the|school)\b", '', re.sub(r"[’'`]s?\b", '', s.lower()).replace('saint', 'st').replace('junior college', 'jc')))
    M = {}
    for e in O:
        t = e['tags']; c = e.get('center') or e
        for n in (t['name'], t.get('name:en'), t.get('alt_name'), t.get('official_name')):
            if n: M.setdefault(key(n), (round(c['lat'], 5), round(c['lon'], 5)))
        if t.get('addr:postcode'): M.setdefault('#' + t['addr:postcode'], (round(c['lat'], 5), round(c['lon'], 5)))
    K = {'PRIMARY': 'e', 'JUNIOR COLLEGE': 'j', 'CENTRALISED INSTITUTE': 'j'}; L, miss = [], []
    small = lambda s: re.sub(r"[A-Za-z][A-Za-z']*", lambda m: m[0][0].upper() + m[0][1:].lower(), s).replace('(Secondary)', '(Secondary)')
    for r in R:
        p = M.get(key(r['school_name'])) or M.get('#' + r['postal_code'])
        if not p: miss.append(r['school_name']); continue
        lv = r['mainlevel_code']; L.append([small(r['school_name']), p[0], p[1], K.get(lv) or 'h', small(r['address'].strip()) + ', Singapore ' + r['postal_code'], site(r['url_address']), lv, r['type_code'], r['nature_code'], r['mrt_desc'] if len(r['mrt_desc']) < 90 else ''])
    print('Singapore', len(L), 'without a place', miss)
    if len(L) < 250: raise ValueError(len(L))
    return {'src': 'Ministry of Education, data.gov.sg; places OpenStreetMap (ODbL)', 'l': L}
new = 0
for f, fn in (('lost', lost), ('sgs', sgs), ('uni', uni)):
    try: o = json.load(open(f'{OLD}/{f}.json', encoding='utf-8'))
    except Exception: o = None
    if f == 'uni' and o and os.path.exists(f'{OLD}/sec.json'): __import__('shutil').copy(f'{OLD}/sec.json', f'{OUT}/sec.json')
    if not o or time.time() - o['at'] > 6 * 86400 or f == 'uni' and not os.path.exists(f'{OLD}/sec.json'):
        try: o = {'at': int(time.time()), **fn()}; new += 1; print(f, 'new', len(o['l']), flush=True)
        except Exception as e: print(f, 'FAILED', repr(e)[:300], flush=True)
    if o: json.dump(o, open(f'{OUT}/{f}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
if new: open(f'{OUT}/.new', 'w').close()
