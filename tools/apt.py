"""Airport layouts for the plane map: runways, taxiways, aprons, terminals, hangars, parking stands, gates and control towers.
Run by GitHub once a week, no keys. Source: OpenStreetMap contributors (ODbL). An airport that does not answer keeps its last good copy.
Usage: apt.py OUT OLD"""
import json, os, re, sys, time, urllib.parse, urllib.request
OUT, OLD = sys.argv[1], sys.argv[2]
UA = {'User-Agent': 'JedTemPad hobby project (github.com/N30nova/jed-tempad)'}
BIG = '''WSSS WSSL WSAP WMKK WMKJ WMKP WMSA WBGG WBKK WIII WADD WIDD WIMM WARR VTBS VTBD VTSP VVTS VVNB RPLL RPVM VDPP VYYY VLVT VHHH VMMC ZGGG ZGSZ ZBAA ZBAD ZSPD ZSSS ZUUU RCTP RCSS RKSI RKSS RKPC RJTT RJAA RJBB RJOO ROAH RJCC VIDP VABB VOBL VOMM VCBI VGHS VRMM OPKC OMDB OMAA OTHH OEJN OERK LTFM LLBG HECA FACT FAOR HKJK HAAB EGLL EGKK EGSS EGCC EIDW EHAM EBBR LFPG LFPO EDDF EDDM EDDB LSZH LOWW LEMD LEBL LPPT LIRF LIMC LGAV EKCH ENGM ESSA EFHK EPWA UUEE KATL KJFK KEWR KLGA KBOS KIAD KDFW KORD KDEN KLAX KSFO KSEA KLAS KMIA KMCO KPHX KIAH CYYZ CYVR MMMX SBGR SAEZ SCEL YSSY YMML YBBN YPPH YPDN NZAA NZCH PHNL PGUM'''.split()
def get(u, d=None, t=120):
    with urllib.request.urlopen(urllib.request.Request(u, data=d, headers=UA), timeout=t) as r: return r.read(60_000_000)
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
def osm(q, n=6):
    # The server that answered last is asked first, so that a sleeping one costs time only once
    for i in range(n):
        h = H[0]
        try:
            j = json.loads(get(h, urllib.parse.urlencode({'data': q}).encode(), 70))
            if j.get('remark') and not j['elements']: raise RuntimeError(j['remark'][:80])
            return j['elements']
        except Exception as e: print('  ', h[8:30], repr(e)[:80], flush=True); H.append(H.pop(0)); time.sleep(3 + 2 * i)
    raise RuntimeError('no map server')
def keep(n):
    try: return json.load(open(os.path.join(OLD, n)))
    except Exception: return None
def save(n, o): json.dump(o, open(os.path.join(OUT, n), 'w'), ensure_ascii=False, separators=(',', ':'))
def line(g, a, o):
    """Points as whole numbers, each one as the step from the last, in 1/100000 of a degree from the middle of the airport"""
    r = []; x = y = 0
    for p in g:
        if not p: continue
        X, Y = round((p['lon'] - o) * 1e5), round((p['lat'] - a) * 1e5)
        if r and X == x and Y == y: continue
        r += [X - x, Y - y]; x, y = X, Y
    return r
def mid(e):
    if 'lat' in e: return e['lat'], e['lon']
    b = e.get('bounds') or {}
    return ((b['minlat'] + b['maxlat']) / 2, (b['minlon'] + b['maxlon']) / 2) if b else (e['center']['lat'], e['center']['lon'])
def num(v):
    m = re.match(r'\s*([\d.]+)', str(v or '')); return round(float(m[1]), 1) if m else 0
def tower(t): return t.get('service') == 'aircraft_control' or t.get('aeroway') in ('control_tower', 'tower') or t.get('tower:type') in ('airport_control', 'aircraft_control') or t.get('building') == 'control_tower'
def airport(c, a, o):
    q = f'[out:json][timeout:90];(nwr["aeroway"](around:5200,{a},{o});nwr["service"="aircraft_control"](around:6000,{a},{o});nwr["tower:type"~"airport_control|aircraft_control"](around:6000,{a},{o});nwr["building"~"control_tower|hangar"](around:4500,{a},{o});nwr["amenity"="fire_station"](around:3500,{a},{o}););out geom tags;'
    D = {'c': c, 'o': [a, o], 'r': [], 't': [], 'a': [], 'b': [], 'h': [], 's': [], 'g': [], 'w': [], 'f': [], 'p': []}
    for e in osm(q):
        t = e.get('tags', {}); k = t.get('aeroway', ''); ref = (t.get('ref') or '')[:12]; name = (t.get('name:en') or t.get('name') or '')[:60]; la, lo = mid(e); pt = [round((lo - o) * 1e5), round((la - a) * 1e5)]
        G = [e['geometry']] if e.get('geometry') else [m['geometry'] for m in e.get('members', []) if m.get('role') != 'inner' and m.get('geometry')]
        L = [line(g, a, o) for g in G]; L = [l for l in L if len(l) > 3]
        if tower(t): D['w'].append(pt + [name or ref, num(t.get('height')), L[0] if L else 0]); continue
        if k == 'runway' and t.get('area') != 'yes':
            for l in L: D['r'].append([ref, num(t.get('width')) or 45, l, (t.get('surface') or '')[:12]])
        elif k in ('taxiway', 'taxilane') and t.get('area') != 'yes':
            for l in L: D['t'].append([ref, l, 1 if k == 'taxilane' else 0])
        elif k == 'apron': D['a'] += [[ref or name[:20], l] for l in L]
        elif k == 'terminal': D['b'] += [[name or ref, l] for l in L]
        elif k == 'hangar' or t.get('building') == 'hangar': D['h'] += [[name, l] for l in L]
        elif k in ('parking_position', 'stand'):
            if G and len(L) and e['type'] == 'way': g = G[0]; pt = [round((g[-1]['lon'] - o) * 1e5), round((g[-1]['lat'] - a) * 1e5)]
            D['s'].append(pt + [ref])
        elif k == 'gate': D['g'].append(pt + [ref])
        elif k == 'helipad': D['p'].append(pt + [ref or 'H'])
        elif t.get('amenity') == 'fire_station': D['f'].append(pt + [name])
    if not D['r']: raise RuntimeError('no runway')
    return D
def towers():
    L = []
    for f in ('nwr["service"="aircraft_control"]', 'nwr["aeroway"="control_tower"]', 'nwr["tower:type"~"^(airport_control|aircraft_control)$"]', 'nwr["building"="control_tower"]'):
        try: L += osm(f'[out:json][timeout:170];{f};out center tags;', 6)
        except Exception as e: print('towers', f, e)
    S = {}
    for e in L:
        a, o = mid(e) if 'lat' in e or 'center' in e else (0, 0); t = e['tags']; k = (round(a, 3), round(o, 3))
        if k not in S or (t.get('height') and not S[k][3]): S[k] = [round(a, 5), round(o, 5), (t.get('name:en') or t.get('name') or '')[:60], num(t.get('height'))]
    if len(S) < 300: raise RuntimeError('only %d towers' % len(S))
    return sorted(S.values())
os.makedirs(OUT, exist_ok=True)
A = {x[4]: x for x in json.loads(get('https://raw.githubusercontent.com/N30nova/jed-tempad/atlas/airports.json'))['l']}; done = {}; bad = []; T0 = time.time()
try: save('towers.json', {'at': int(time.time()), 'src': 'OpenStreetMap contributors (ODbL)', 'l': towers()})
except Exception as e:
    print('towers', e); o = keep('towers.json')
    if o: save('towers.json', o)
# The first list entries come first, then the oldest copies. After 65 minutes the rest keeps its last copy until the next run
def age(c): return (keep(c + '.json') or {}).get('at', 0)
AGE = {c: age(c) for c in BIG}
for c in sorted(BIG, key=lambda c: AGE[c]):
    x = A.get(c); n = c + '.json'
    if not x: bad.append(c); continue
    if time.time() - T0 > 3900 or time.time() - AGE[c] < 4 * 86400:
        o = keep(n)
        if o: save(n, o); done[c] = AGE[c]
        else: bad.append(c)
        continue
    try:
        D = airport(c, x[1], x[2]); D['at'] = int(time.time()); D['n'] = x[0]; save(n, D); done[c] = D['at']; print(c, x[0], {k: len(v) for k, v in D.items() if isinstance(v, list)}, os.path.getsize(os.path.join(OUT, n)), flush=True)
    except Exception as e:
        print(c, 'kept the old one:', repr(e)[:90], flush=True); bad.append(c); o = keep(n)
        if o: save(n, o); done[c] = o.get('at', 0)
    time.sleep(3)
if len(done) < 5: sys.exit('too few airports: %d' % len(done))
save('index.json', {'at': int(time.time()), 'src': 'OpenStreetMap contributors (ODbL)', 'l': done, 'bad': bad}); print(len(done), 'airports', 'missing', bad)
