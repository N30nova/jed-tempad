#!/usr/bin/env python3
"""Road speed and incidents from LTA DataMall, for the travel map. Needs the repository secret LTA_KEY (free, from LTA). Without it nothing is made.
Files: road.json (time, one digit of speed band for each road link, incidents) and roadmap.json (the shapes, which rarely change).
Contains information from LTA DataMall, under the Singapore Open Data Licence."""
import concurrent.futures as cf, hashlib, json, os, sys, time, urllib.request

BASE = 'https://datamall2.mytransport.sg/ltaodataservice/'
KEEP = {'1', '2', '3'}  # expressways, major arterial roads, arterial roads


def get(path, skip, key):
    q = urllib.request.Request(BASE + path + '?$skip=%d' % skip, headers={'AccountKey': key, 'accept': 'application/json', 'User-Agent': 'jed-tempad'})
    for n in range(3):
        try:
            with urllib.request.urlopen(q, timeout=40) as r: return json.load(r)['value']
        except Exception as e:
            err = type(e).__name__
            time.sleep(2 + 3 * n)
    raise SystemExit('LTA did not answer for %s (%s)' % (path, err))  # the key is never printed


def pages(path, key, most):
    out, skip = [], 0
    with cf.ThreadPoolExecutor(5) as ex:
        while skip < most:
            part = list(ex.map(lambda k: get(path, skip + k * 500, key), range(10)))
            for p in part: out += p
            if any(len(p) < 500 for p in part): break
            skip += 5000
    return out


def num(v, lo, hi):
    try: v = float(v)
    except (TypeError, ValueError): return None
    return v if lo < v < hi else None


def build(bands, inc, now):
    links = {}
    for b in bands:
        c = str(b.get('RoadCategory', ''))
        if c not in KEEP: continue
        p = [num(b.get('StartLon'), 103.5, 104.2), num(b.get('StartLat'), 1.1, 1.5), num(b.get('EndLon'), 103.5, 104.2), num(b.get('EndLat'), 1.1, 1.5)]
        if None in p: continue
        s = str(b.get('SpeedBand', '0'))
        links[str(b.get('LinkID'))] = (c, s if s in '12345678' and len(s) == 1 else '0', [round(x * 1e5) for x in p])
    ids = sorted(links)
    g, x, y = [], 0, 0
    for i in ids:
        a, b, c, d = links[i][2]
        g += [a - x, b - y, c - a, d - b]
        x, y = c, d
    cats = ''.join(links[i][0] for i in ids)
    shape = {'c': cats, 'g': ','.join(map(str, g))}
    shape['v'] = hashlib.sha256((shape['c'] + shape['g']).encode()).hexdigest()[:12]
    clean = [{'Type': str(q.get('Type', ''))[:40], 'Latitude': q.get('Latitude'), 'Longitude': q.get('Longitude'), 'Message': str(q.get('Message', ''))[:400]}
             for q in inc if num(q.get('Latitude'), 1.1, 1.5) and num(q.get('Longitude'), 103.5, 104.2)]
    return {'at': int(now * 1000), 'src': 'LTA DataMall', 'v': shape['v'], 's': ''.join(links[i][1] for i in ids), 'inc': clean}, shape


def main(out):
    key = os.environ.get('LTA_KEY', '').strip()
    if not key: print('No LTA_KEY yet, so nothing to do'); return
    now = time.time()
    inc = pages('TrafficIncidents', key, 5000)
    road, shape = build(pages('v4/TrafficSpeedBands', key, 200000), inc, now)
    os.makedirs(out, exist_ok=True)
    json.dump(road, open(out + '/road.json', 'w'), separators=(',', ':'))
    json.dump(shape, open(out + '/roadmap.json', 'w'), separators=(',', ':'))
    print(len(road['s']), 'road links,', len(road['inc']), 'incidents')


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'out')
