"""Checks the train map against LTA's own newest system map, and collects airport places and radio stations with a position.
Run by GitHub once a day, no keys. Each part may fail by itself: its last good copy is then kept.
Sources: Land Transport Authority (map version, station codes and names), OpenStreetMap contributors (positions, airport, ODbL), radio-browser.info (public domain)."""
import html, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

OUT, OLD = sys.argv[1], sys.argv[2]
NOW = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
UA = {'User-Agent': 'JedTemPad hobby project (github.com/N30nova/jed-tempad)'}
LTA = 'https://www.lta.gov.sg'

def get(u, d=None, t=90):
    with urllib.request.urlopen(urllib.request.Request(u, data=d, headers=UA), timeout=t) as r: return r.read(30_000_000)
def osm(q):
    for n, h in enumerate(('https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter') * 3):
        try: return json.loads(get(h, urllib.parse.urlencode({'data': q}).encode(), 120))['elements']
        except Exception as e: print('osm', h, repr(e)[:90]); time.sleep(10 + 5 * n)
    raise RuntimeError('no map server')
def old(n):
    try: return json.load(open(os.path.join(OLD, n)))
    except Exception: return None
def save(n, o): json.dump(o, open(os.path.join(OUT, n), 'w'), ensure_ascii=False, separators=(',', ':'))

def base():
    """The stations inside the app"""
    s = open('index.html', encoding='utf-8').read(); m = re.search(r"var MST='([^']*)'", s)[1]
    return {c: x.split('|')[0] for x in m.split(';') for c in x.split('|')[1].split()}

def words(pdf):
    open('/tmp/m.pdf', 'wb').write(pdf); subprocess.run(['pdftotext', '-bbox', '/tmp/m.pdf', '/tmp/m.html'], check=True)
    return [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', open('/tmp/m.html', encoding='utf-8').read())]

def rail():
    p = get(LTA + '/content/ltagov/en/getting_around/public_transport/rail_network.html').decode('utf-8', 'replace')
    F = '/content/dam/ltagov/getting_around/public_transport/rail_network/'
    pdf = re.findall(re.escape(F) + r'pdf/SM_EN_[^"\'<>]+?\.pdf', p); svg = re.findall(re.escape(F) + r'image/SM_EN_[^"\'<>]+?\.svg', p)
    if not pdf: raise RuntimeError('no map on the page of LTA')
    pdf = pdf[0]; v = re.search(r'\(Ver(\d{2})(\d{2})(\d{2})\)', pdf); ver = 'Ver' + ''.join(v.groups()) if v else os.path.basename(pdf)[:60]
    W = words(get(LTA + urllib.parse.quote(pdf, safe='/()_-.%'))); C = {}
    for i, w in enumerate(W):
        n = W[i + 1] if i + 1 < len(W) else None
        if re.fullmatch(r'[A-Z]{2}', w[4]) and n and re.fullmatch(r'\d{1,2}', n[4]) and abs(n[1] - w[1]) < 3 and 0 <= n[0] - w[2] < 6: C[w[4] + n[4]] = (w[0], w[1], n[2], n[3])
        elif re.fullmatch(r'[A-Z]{2}\d{1,2}|STC|PTC', w[4]): C[w[4]] = w[:4]
    B = base(); text = ' '.join(w[4] for w in W)
    if len(C) < 200: raise RuntimeError('the map of LTA could not be read: %d codes' % len(C))
    new = sorted(c for c in C if c not in B); gone = sorted(c for c in B if c not in C and c != 'CG')
    renamed = sorted({n for n in B.values() if not all(q in text for q in n.split())})
    add = []; unsure = []
    if new:
        E = osm('[out:json][timeout:60];nwr["railway"="station"](1.2,103.6,1.48,104.05);out center tags;'); S = {}
        for e in E:
            n = (e['tags'].get('name:en') or e['tags'].get('name') or '').strip(); a = e.get('lat') or e.get('center', {}).get('lat'); o = e.get('lon') or e.get('center', {}).get('lon')
            if n and a: S.setdefault(n, (round(o, 4), round(a, 4)))
        for c in new:
            # The name of a station stands right beside its code on LTA's map, and OpenStreetMap must know a station with that name
            x0, y0, x1, y1 = C[c]; near = ' '.join(w[4] for w in W if x0 - 45 < w[2] and w[0] < x1 + 45 and abs((w[1] + w[3]) / 2 - (y0 + y1) / 2) < 9)
            hit = sorted((n for n in S if re.search(r'(?<![\w-])' + re.escape(n) + r'(?![\w-])', near)), key=len, reverse=True)
            if hit: add.append([hit[0], c, S[hit[0]][0], S[hit[0]][1]])
            else: unsure.append(c)
    was = old('rail.json') or {}
    o = {'ver': ver, 'date': '20%s-%s-%s' % (v[3], v[2], v[1]) if v else '', 'pdf': LTA + pdf, 'svg': LTA + svg[0] if svg else '', 'at': NOW, 'seen': was.get('seen') if was.get('ver') == ver else NOW, 'n': len(C),
         'ok': not new and not gone and not renamed, 'add': add, 'unsure': unsure, 'gone': gone, 'renamed': renamed,
         'past': ([{'ver': was['ver'], 'pdf': was['pdf']}] if was.get('ver') and was['ver'] != ver else []) + (was.get('past') or [])}
    o['past'] = o['past'][:6]; print('rail', {k: o[k] for k in ('ver', 'n', 'ok', 'add', 'unsure', 'gone', 'renamed')}); return o

KIND = [('toilets', 'wc'), ('atm|bank', 'atm'), ('bureau_de_change', 'fx'), ('restaurant|food_court', 'food'), ('cafe|ice_cream', 'cafe'), ('fast_food', 'food'), ('bar|pub', 'cafe'), ('drinking_water', 'water'), ('pharmacy|clinic|doctors', 'med'), ('place_of_worship|prayer_room', 'pray'), ('charging_station', ''), ('smoking_area', 'smoke'), ('taxi', 'taxi'), ('car_rental', 'taxi'), ('cinema', 'fun')]
def lev(s):
    r = []
    for q in re.split('[;,]', str(s or '')):
        m = re.fullmatch(r'(-?\d+)-(-?\d+)', q.strip())
        if m: a, b = int(m[1]), int(m[2]); r += list(range(min(a, b), max(a, b) + 1))
        else:
            try: r.append(int(float(q)))
            except ValueError: pass
    return sorted(set(r))
def airport():
    q = '[out:json][timeout:110];(%s);out center tags;(way["aeroway"="terminal"](1.33,103.975,1.372,104.01);way["aeroway"="terminal"](1.405,103.855,1.43,103.88);way["name"="Jewel Changi Airport"](1.33,103.975,1.372,104.01);way["indoor"~"room|corridor|area"](1.345,103.978,1.37,104.0););out geom tags;'
    b = '(1.333,103.975,1.372,104.01)'; z = '(1.413,103.862,1.424,103.873)'
    E = osm(q % ''.join('nwr[%s]%s;' % (k, x) for x in (b, z) for k in ('"amenity"', '"shop"', '"aeroway"="gate"', '"tourism"~"attraction|information|hotel"', '"railway"="station"', '"highway"="elevator"', '"indoor"]["name"', '"railway"="subway_entrance"')))
    P, G, seen = [], [], set()
    for e in E:
        t = e['tags']; n = (t.get('name:en') or t.get('name') or '').strip()[:60]
        if 'geometry' in e:
            g = [[round(p['lon'], 6), round(p['lat'], 6)] for p in e['geometry']]
            if len(g) > 3: G.append({'n': n, 'k': 't' if t.get('aeroway') == 'terminal' or n.startswith('Jewel') else t.get('indoor', 'room')[0], 'l': lev(t.get('level')), 'g': g})
            continue
        a = e.get('lat') or e.get('center', {}).get('lat'); o = e.get('lon') or e.get('center', {}).get('lon')
        if not a: continue
        k = ''
        if t.get('aeroway') == 'gate': k = 'gate'; n = t.get('ref', '')
        elif 'amenity' in t:
            for r, v in KIND:
                if re.fullmatch(r, t['amenity']): k = v
        elif 'shop' in t: k = 'shop'
        elif t.get('railway') == 'station': k = 'train'
        elif t.get('railway') == 'subway_entrance': k = 'train'; n = n or 'MRT entrance ' + t.get('ref', '')
        elif t.get('highway') == 'elevator': k = 'lift'
        elif t.get('tourism') in ('attraction', 'hotel'): k = 'fun' if t['tourism'] == 'attraction' else 'hotel'
        elif t.get('tourism') == 'information': k = 'info'
        if n and re.search(r'lounge', n, re.I): k = 'lounge'
        if n and re.search(r'immigration|baggage|check-?in|customs|security|arrival hall|departure hall', n, re.I): k = 'desk'
        if not k or k in ('shop', 'food', 'cafe', 'gate', 'fun', 'desk') and not n: continue
        d = (k, n, round(a, 4), round(o, 4), t.get('level'))
        if d in seen: continue
        seen.add(d); r = [k, n, round(o, 6), round(a, 6), lev(t.get('level'))]
        if t.get('opening_hours'): r.append(t['opening_hours'][:80])
        P.append(r)
    if len(P) < 250 or sum(g['k'] == 't' for g in G) < 4 or sum(p[0] == 'gate' for p in P) < 80: raise RuntimeError('too little: %d places, %d shapes' % (len(P), len(G)))
    was = old('airport.json') or {}
    A = {(p[0], p[1]) for p in P if p[1]}; Bf = {(p[0], p[1]) for p in was.get('p', []) if p[1]}
    if was.get('p') and len(P) < .8 * len(was['p']): raise RuntimeError('much less than last time, so the last copy stays')
    o = {'at': NOW, 'p': P, 'g': G, 'new': sorted(n for k, n in A - Bf)[:40] if Bf else [], 'gone': sorted(n for k, n in Bf - A)[:40] if Bf else []}
    o['ch'] = NOW if o['new'] or o['gone'] or not was.get('ch') else was['ch']
    if not (o['new'] or o['gone']): o['new'], o['gone'] = was.get('new', []), was.get('gone', [])
    print('airport', len(P), 'places', len(G), 'shapes'); return o

def radio():
    was = old('radio.json')
    if was and time.time() - was.get('t', 0) < 6 * 86400: return was
    for h in ('de1', 'fi1', 'de2', 'nl1', 'at1'):
        try: L = json.loads(get('https://%s.api.radio-browser.info/json/stations/search?has_geo_info=true&hidebroken=true&is_https=true&order=clickcount&reverse=true&limit=6000' % h)); break
        except Exception as e: print('radio', h, repr(e)[:80])
    o, seen = [], set()
    for s in L:
        u = s.get('url_resolved') or s.get('url') or ''; a, b = s.get('geo_lat'), s.get('geo_long'); n = re.sub(r'\s+', ' ', s.get('name') or '').strip()[:60]
        if s.get('hls') or not u.startswith('https://') or len(u) > 220 or not n or a is None or b is None or abs(a) > 85 or abs(b) > 180 or abs(a) + abs(b) < .5: continue
        k = (n.lower(), round(a), round(b))
        if k in seen: continue
        seen.add(k); w = s.get('homepage') or ''
        o.append([s['stationuuid'], n, round(a, 2), round(b, 2), s.get('countrycode') or '', (s.get('state') or '')[:40], u, (s.get('language') or '')[:40], w if re.fullmatch(r'https?://[^\s"<>]{4,120}', w) else ''])
        if len(o) >= 2600: break
    if len(o) < 800: raise RuntimeError('too few stations')
    print('radio', len(o)); return {'at': NOW, 't': int(time.time()), 's': o}

os.makedirs(OUT, exist_ok=True); bad = 0
for n, f in (('rail.json', rail), ('airport.json', airport), ('radio.json', radio)):
    try: save(n, f())
    except Exception as e:
        bad += 1; print('FAILED', n, repr(e)[:300]); o = old(n)
        if o is not None: save(n, o)
sys.exit(bad == 3)
