"""Copies NEA's public dengue cluster file into dengue.json, because a web page may not read it at the source. Run by GitHub, no keys needed."""
import json, sys, time, urllib.request
API = 'https://api-open.data.gov.sg/v1/public/api/datasets/d_dbfabf16158d1b0e1c420627c0819168/poll-download'
FROM = 'https://s3.ap-southeast-1.amazonaws.com/blobs.data.gov.sg/'

def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'JedTemPad'}), timeout=60) as r:
        return json.loads(r.read(20_000_000))

link = get(API)['data']['url']
if not link.startswith(FROM): sys.exit('unexpected address')
out = []
for f in get(link)['features']:
    p, g = f['properties'], f['geometry']
    if g['type'] not in ('Polygon', 'MultiPolygon'): continue
    ps = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    ps = [[[[round(c[0], 5), round(c[1], 5)] for c in ring] for ring in q] for q in ps]
    out.append({'type': 'Feature', 'properties': {'LOCALITY': str(p.get('LOCALITY') or '')[:300], 'CASE_SIZE': int(p.get('CASE_SIZE') or 0), 'FMEL_UPD_D': str(p.get('FMEL_UPD_D') or '')[:14]}, 'geometry': {'type': 'MultiPolygon', 'coordinates': ps}})
try: old = json.load(open('dengue.json'))
except Exception: old = {}
if old.get('features') == out: print('no change')
else:
    json.dump({'source': 'NEA dengue clusters, data.gov.sg', 'at': int(time.time() * 1000), 'features': out}, open('dengue.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(out), 'clusters')
