#!/usr/bin/env python3
"""Snapshots for the Earth page of Jed TemPad. Runs on GitHub without anybody. python3 world.py OUT OLD live|atlas
live  : planes that broadcast their place (adsb.lol, ODbL), heat spots (NASA FIRMS), weather stations (NOAA)
atlas : cameras of road authorities, airports, ports, power stations, sea cables, railways, main roads
Nothing is made up. When a source fails, its last good copy stays with its own time."""
import csv, datetime as D, gzip, io, json, math, os, re, sys, time, urllib.request as U, xml.etree.ElementTree as ET
OUT, OLD, WHAT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'JedTemPad/1.0 (hobby project; https://github.com/N30nova/jed-tempad)', 'Accept-Encoding': 'gzip'}
T = int(time.time())
def get(u, t=60, h={}):
    r = U.urlopen(U.Request(u, headers={**UA, **h}), timeout=t); b = r.read(); return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
def old(f):
    try: return json.load(open(f'{OLD}/{f}.json', encoding='utf-8'))
    except Exception: return None
def put(f, o): json.dump(o, open(f'{OUT}/{f}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
def do(f, fn, least):
    """Writes the new copy, or keeps the last one and says why."""
    try:
        o = fn(); n = len(o['l'])
        if n < least: raise ValueError(f'only {n}')
        o['at'] = int(time.time()); put(f, o); print(f, n)
    except Exception as e:
        print(f, 'FAILED', repr(e)[:200]); p = old(f)
        if p: p['bad'] = T; put(f, p)
R = lambda x, n=2: round(float(x), n)
# 250 nautical miles around each of these
HUBS = [(1.35, 103.8), (13.7, 100.7), (-6.2, 106.8), (22.3, 114.2), (25, 121.4), (35.5, 139.7), (34.6, 135.4), (37.5, 126.8), (31.2, 121.5), (39.9, 116.4), (28.6, 77.2), (19.1, 72.9), (25.2, 55.3), (24.7, 46.7), (32, 34.9), (41, 28.9), (37.9, 23.9), (41.9, 12.4), (48.8, 2.4), (51.4, -.4), (50.6, 8.5), (52.2, 16.5), (59.4, 17.9), (55.9, -3.6), (40.4, -3.6), (30, 31.3), (-1.2, 36.8), (-26, 28.2), (6.5, 3.3), (40.7, -73.9), (33.7, -84.4), (41.9, -87.8), (32.8, -96.9), (39.7, -104.8), (34, -118.2), (37.5, -122.1), (47.5, -122.2), (25.8, -80.3), (19.4, -99.1), (4.7, -74.1), (-23.5, -46.6), (-34.7, -58.5), (-33.4, -70.7), (-33.9, 151.2), (-37.7, 144.8), (-31.9, 115.9), (-37, 174.8), (21.3, -157.9), (61.2, -149.9), (14.5, 121), (10.8, 106.7), (45.5, -73.7)]
def plane(a, t):
    la, lo = a.get('lat'), a.get('lon')
    if la is None: return None
    al = a.get('alt_baro', a.get('alt_geom')); al = 0 if al == 'ground' else al
    return [a['hex'].lstrip('~'), (a.get('flight') or '').strip(), a.get('r', ''), a.get('t', ''), R(la, 3), R(lo, 3), al if isinstance(al, (int, float)) else None, round(a['gs']) if a.get('gs') is not None else None, round(a['track']) if a.get('track') is not None else None, 1 if a.get('dbFlags', 0) & 1 else 0, int(t - a.get('seen_pos', 0)), a.get('baro_rate', a.get('geom_rate')), a.get('category', ''), a.get('squawk', '')]
G = {}
def ground(a, t):
    # Planes and vehicles that stand or drive at an airport, with their exact place
    if a.get('alt_baro') != 'ground' and not str(a.get('category', '')).startswith('C'): return
    if a.get('lat') is None or a.get('seen_pos', 0) > 900: return
    h = a.get('true_heading', a.get('track', a.get('mag_heading'))); G[a['hex']] = [a['hex'].lstrip('~'), (a.get('flight') or '').strip(), a.get('r', ''), a.get('t', ''), R(a['lat'], 5), R(a['lon'], 5), round(a.get('gs') or 0), round(h) if h is not None else None, a.get('category', ''), int(t - a.get('seen_pos', 0)), 1 if a.get('dbFlags', 0) & 1 else 0]
def planes():
    P = {}; bad = 0
    for u in ['https://api.adsb.lol/v2/mil'] + [f'https://api.adsb.lol/v2/point/{a}/{o}/250' for a, o in HUBS]:
        for k in range(3):
            try:
                j = json.loads(get(u, 40)); t = j.get('now', T * 1000) / 1000; n = 0
                for a in j.get('ac', []):
                    p = plane(a, t); ground(a, t)
                    if p: P[p[0]] = p; n += 1
                break
            except Exception as e:
                if k == 2: bad += 1; print(u[-24:], repr(e)[:80])
                time.sleep(9 * (k + 1))
        time.sleep(1.8)
    h = {k: [q for q in v if q[0] > T - 90000] for k, v in ((old('planes') or {}).get('h') or {}).items()}
    for p in P.values():
        if p[9]: h.setdefault(p[0], []).append([p[10], p[4], p[5], p[6]])
    h = {k: v for k, v in h.items() if v}
    return {'l': sorted(P.values(), key=lambda p: -p[9])[:9000], 'h': dict(sorted(h.items(), key=lambda x: -x[1][-1][0])[:2500]), 'miss': bad, 'src': 'adsb.lol (ODbL)'}
def km(a, b, c, d):
    k = math.pi / 180; x = math.sin((c - a) * k / 2) ** 2 + math.cos(a * k) * math.cos(c * k) * math.sin((d - b) * k / 2) ** 2; return 12742 * math.asin(min(1, math.sqrt(x)))
def tracks(P):
    """Where every plane was at the last looks: only real reports, at most 9 in 3 hours."""
    h = (old('tracks') or {}).get('l') or {}; o = {}
    for p in P:
        if p[6] is None and p[7] is None: continue
        v = [q for q in h.get(p[0], []) if p[10] - 10800 < q[0] < p[10] - 60]
        # A gap of more than 50 minutes, or a speed that no plane has, starts a new line
        if v and (p[10] - v[-1][0] > 3000 or km(v[-1][1], v[-1][2], p[4], p[5]) > (p[10] - v[-1][0]) / 3600 * 1400 + 15): v = []
        o[p[0]] = (v + [[p[10], p[4], p[5], p[6]]])[-9:]
    return {'l': o, 'src': 'adsb.lol (ODbL)'}
VRS = 'https://vrs-standing-data.adsb.lol/'
def keep(f):
    """The lists of routes and airports change slowly, so they are fetched once a day (kept by the cache of GitHub)."""
    os.makedirs('.vrs', exist_ok=True); q = '.vrs/' + f
    if not os.path.exists(q): b = get(VRS + f + '.gz', 120); open(q, 'wb').write(b)
    return csv.DictReader(io.StringIO(open(q, encoding='utf-8-sig').read()))
def routes(P):
    """Which airports a flight number joins. A route that does not fit the place of the plane is left out."""
    want = {p[1]: p for p in P if re.match(r'^[A-Z]{3}\d', p[1] or '')}
    A = {a['Code']: [a['IATA'] or a['Code'], a['Location'] or a['Name'], a['Name'], a['CountryISO2'], R(a['Latitude'], 3), R(a['Longitude'], 3)] for a in keep('airports.csv') if a['Latitude']}
    use, ix, out = [], {}, {}
    def n(c):
        if c not in ix: ix[c] = len(use); use.append(A[c])
        return ix[c]
    for q in keep('routes.csv'):
        p = want.get(q['Callsign'])
        if not p: continue
        c = [x for x in q['AirportCodes'].split('-') if x in A]; best = None
        for a, b in zip(c, c[1:]):
            if a == b: continue
            o, d = A[a], A[b]; x, y = km(o[4], o[5], p[4], p[5]), km(p[4], p[5], d[4], d[5]); L = km(o[4], o[5], d[4], d[5])
            if x + y > L * 1.22 + 160: continue
            if p[8] is not None and y > 120 and x > 120:
                k = math.pi / 180; z = math.atan2(math.sin((d[5] - p[5]) * k) * math.cos(d[4] * k), math.cos(p[4] * k) * math.sin(d[4] * k) - math.sin(p[4] * k) * math.cos(d[4] * k) * math.cos((d[5] - p[5]) * k)) / k
                if abs((z - p[8] + 540) % 360 - 180) > 100: continue
            if best is None or x + y - L < best[0]: best = (x + y - L, a, b)
        if best: out[q['Callsign']] = [n(best[1]), n(best[2])]
    return {'a': use, 'l': out, 'src': 'VRS standing data by adsb.lol'}
def fires():
    g = {}
    for r in csv.DictReader(io.StringIO(get('https://firms.modaps.eosdis.nasa.gov/data/active_fire/modis-c6.1/csv/MODIS_C6_1_Global_24h.csv').decode())):
        if int(r['confidence'] or 0) < 50: continue
        k = (round(float(r['latitude']) * 5), round(float(r['longitude']) * 5)); f = float(r['frp'] or 0); a = g.get(k); t = r['acq_date'] + ' ' + r['acq_time'].zfill(4)
        if not a: g[k] = [R(r['latitude'], 3), R(r['longitude'], 3), round(f), 1, t]
        else:
            a[3] += 1; a[4] = max(a[4], t)
            if f > a[2]: a[0], a[1], a[2] = R(r['latitude'], 3), R(r['longitude'], 3), round(f)
    return {'l': sorted(g.values(), key=lambda x: -x[2])[:5000], 'all': len(g), 'src': 'NASA FIRMS, MODIS'}
def metar():
    b = get('https://aviationweather.gov/data/cache/metars.cache.csv.gz').decode('utf-8', 'replace'); i = b.index('raw_text,'); L = []; f = lambda x: float(x) if re.fullmatch(r'-?\d+(\.\d+)?', x or '') else None
    for r in csv.DictReader(io.StringIO(b[i:])):
        if f(r.get('latitude')) is None or f(r.get('longitude')) is None: continue
        L.append([r['station_id'], R(r['latitude'], 3), R(r['longitude'], 3), f(r.get('temp_c')), f(r.get('dewpoint_c')), f(r.get('wind_dir_degrees')), f(r.get('wind_speed_kt')), f((r.get('visibility_statute_mi') or '').strip('+')), r.get('flight_category', ''), r.get('wx_string', ''), (r.get('observation_time') or '')[:16]])
    return {'l': L[:6500], 'src': 'NOAA Aviation Weather Center'}
def cams():
    L = []; bad = []
    def add(n, f):
        k = len(L)
        try: f(); print(' cams', n, len(L) - k)
        except Exception as e: bad.append(n); print(' cams', n, repr(e)[:100]); L.extend(x for x in (old('cams') or {}).get('l', []) if x[5] == n)
    def uk():
        for c in json.loads(get('https://api.tfl.gov.uk/Place/Type/JamCam', 90)):
            p = {q['key']: q['value'] for q in c['additionalProperties']}
            if p.get('available') == 'true': L.append([c['commonName'], R(c['lat'], 5), R(c['lon'], 5), p['imageUrl'], p.get('videoUrl', ''), 'Transport for London', 'GB'])
    def fi():
        for c in json.loads(get('https://tie.digitraffic.fi/api/weathercam/v1/stations', 90))['features']:
            q = [x['id'] for x in c['properties']['presets'] if x['inCollection']]; g = c['geometry']['coordinates']
            if q: L.append([re.sub(r'^\w+?_', '', c['properties']['name']).replace('_', ' '), R(g[1], 5), R(g[0], 5), f'https://weathercam.digitraffic.fi/{q[0]}.jpg', '', 'Fintraffic / digitraffic.fi', 'FI'])
    def hk():
        for c in ET.fromstring(get('https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_En.xml')).iter('image'):
            f = lambda k: c.findtext(k) or ''; L.append([re.sub(r' \[\w+\]$', '', f('description')), R(f('latitude'), 5), R(f('longitude'), 5), f('url'), '', 'Hong Kong Transport Department', 'HK'])
    def nz():
        for c in json.loads(get('https://trafficnz.info/service/traffic/rest/4/cameras/all', 60, {'Accept': 'application/json'}))['response']['camera']:
            if not c.get('offline') and not c.get('underMaintenance'): L.append([c['name'].strip() + (', ' + c['direction'] if c.get('direction') else ''), R(c['latitude'], 5), R(c['longitude'], 5), 'https://trafficnz.info' + c['imageUrl'], '', 'NZ Transport Agency', 'NZ'])
    def iS():
        for c in json.loads(get('https://gagnaveita.vegagerdin.is/api/vefmyndavelar2014_1')):
            if c.get('Breidd') and c.get('Slod', '').startswith('https'): L.append([c['Myndavel'] + ', ' + (c.get('Skyring') or ''), R(c['Breidd'], 5), R(c['Lengd'], 5), c['Slod'], '', 'Icelandic Road Administration', 'IS'])
    def ca():
        for d in range(1, 13):
            try: j = json.loads(get(f'https://cwwp2.dot.ca.gov/data/d{d}/cctv/cctvStatusD{d:02d}.json', 60))
            except Exception as e: print('  ca', d, repr(e)[:60]); continue
            for x in j['data']:
                c = x['cctv']; l = c['location']; im = c['imageData']; s = (im.get('static') or {}).get('currentImageURL', '')
                if c.get('inService') == 'true' and s.startswith('https'): L.append([l['locationName'], R(l['latitude'], 5), R(l['longitude'], 5), s, im.get('streamingVideoURL', ''), 'Caltrans', 'US'])
    for n, f in (('Transport for London', uk), ('Fintraffic / digitraffic.fi', fi), ('Hong Kong Transport Department', hk), ('NZ Transport Agency', nz), ('Icelandic Road Administration', iS), ('Caltrans', ca)): add(n, f)
    return {'l': [x for x in L if x[1] and x[2]], 'miss': bad}
def airports():
    L = []
    for r in csv.DictReader(io.StringIO(get('https://davidmegginson.github.io/ourairports-data/airports.csv', 120).decode('utf-8'))):
        b = r['type'] == 'large_airport'
        if b or r['type'] == 'medium_airport' and (r['scheduled_service'] == 'yes' or re.search(r'air base|air force|naval air|military|\bAFB\b|\bRAF\b', r['name'], re.I)): L.append([r['name'], R(r['latitude_deg'], 4), R(r['longitude_deg'], 4), r['iata_code'], r['icao_code'] or r['ident'], r['iso_country'], r['municipality'], 1 if b else 0, r['elevation_ft']])
    return {'l': L, 'src': 'OurAirports (public domain)'}
NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/'
def ports(): return {'l': [[f['properties']['name'], R(f['geometry']['coordinates'][1], 3), R(f['geometry']['coordinates'][0], 3), f['properties'].get('scalerank', 9), (f['properties'].get('website') or '')[:120]] for f in json.loads(get(NE + 'ne_10m_ports.geojson'))['features'] if f['geometry']], 'src': 'Natural Earth (public domain)'}
def power():
    L = [[r['name'], R(r['latitude'], 3), R(r['longitude'], 3), r['primary_fuel'], round(float(r['capacity_mw'])), r['country_long'], r['commissioning_year'][:4]] for r in csv.DictReader(io.StringIO(get('https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv', 120).decode('utf-8'))) if float(r['capacity_mw']) >= 500 or r['country'] == 'SGP']
    return {'l': L, 'src': 'WRI Global Power Plant Database (CC BY 4.0). Last edition 2021'}
def thin(c, e):
    """Fewer points for a line, with the same shape."""
    if len(c) < 3: return c
    a, b = c[0], c[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; q = math.hypot(dx, dy) or 1e-9; m, k = max((abs(dy * (p[0] - a[0]) - dx * (p[1] - a[1])) / q, i) for i, p in enumerate(c[1:-1], 1))
    return thin(c[:k + 1], e)[:-1] + thin(c[k:], e) if m > e else [a, b]
def lines(g, e):
    for c in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]):
        c = [[p[0], p[1]] for p in c]
        if len(c) > 900: c = [c[0]] + c[1:-1:max(1, len(c) // 900)] + [c[-1]]
        c = thin(c, e)
        if len(c) > 1: yield [R(v, 2) for p in c for v in p]
def cables():
    L = []
    for f in json.loads(get('https://www.submarinecablemap.com/api/v3/cable/cable-geo.json', 90))['features']: L.append([f['properties']['name'], f['properties'].get('color', '#3aa'), f['properties']['id'], list(lines(f['geometry'], .03))])
    p = [[f['properties']['name'], R(f['geometry']['coordinates'][1], 2), R(f['geometry']['coordinates'][0], 2)] for f in json.loads(get('https://www.submarinecablemap.com/api/v3/landing-point/landing-point-geo.json', 90))['features']]
    return {'l': L, 'p': p, 'src': 'TeleGeography, submarinecablemap.com (CC BY-NC-SA 3.0)'}
def rail(): return {'l': [s for f in json.loads(get(NE + 'ne_10m_railroads.geojson', 240))['features'] if f['geometry'] and f['properties'].get('scalerank', 9) <= 8 for s in lines(f['geometry'], .03)], 'src': 'Natural Earth (public domain)'}
def roads(): return {'l': [s for f in json.loads(get(NE + 'ne_10m_roads.geojson', 240))['features'] if f['geometry'] and f['properties'].get('scalerank', 9) <= 5 and f['properties'].get('type') != 'Ferry Route' for s in lines(f['geometry'], .03)], 'src': 'Natural Earth (public domain)'}
if WHAT == 'live':
    do('planes', planes, 300)
    try: PL = json.load(open(OUT + '/planes.json'))['l']
    except Exception: PL = []
    do('tracks', lambda: tracks(PL), 300); do('routes', lambda: routes(PL), 100); do('fires', fires, 50); do('metar', metar, 1000)
    if G: put('ground', {'at': int(time.time()), 'src': 'adsb.lol (ODbL)', 'l': sorted(G.values())[:9000]}); print('ground', len(G))
else:
    for n, f, k in (('cams', cams, 500), ('airports', airports, 900), ('ports', ports, 500), ('power', power, 500), ('cables', cables, 200), ('rail', rail, 500), ('roads', roads, 500)): do(n, f, k)
