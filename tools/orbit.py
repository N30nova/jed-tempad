#!/usr/bin/env python3
"""Shared copies of three lists whose servers allow only a few downloads for each internet address. python3 orbit.py OUT OLD
sats.json   : orbits of all active satellites (CelesTrak). Asked at most every 5 hours
launch.json : coming rocket launches (The Space Devs). At most every 2 hours
war.json    : Wikipedia's list of ongoing armed conflicts, as its interface sends it (CC BY-SA 4.0). At most every 5 hours
Runs on GitHub without anybody. When a source refuses, the last good copy stays, with its own time."""
import json, os, re, sys, time, urllib.request as U
OUT, OLD = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
def get(u):
    return U.urlopen(U.Request(u, headers={'User-Agent': 'JedTemPad/1.0 (hobby project; https://github.com/N30nova/jed-tempad)'}), timeout=90).read().decode('utf-8')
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
def war():
    j = json.loads(get('https://en.wikipedia.org/w/api.php?action=parse&page=List_of_ongoing_armed_conflicts&prop=text&format=json&formatversion=2'))
    if len(j['parse']['text']) < 50000: raise ValueError('short')
    return {'src': 'Wikipedia, CC BY-SA 4.0', 'parse': {'text': j['parse']['text']}}
new = 0
for f, fn, h in (('sats', sats, 5), ('launch', launch, 2), ('war', war, 5)):
    try: o = json.load(open(f'{OLD}/{f}.json', encoding='utf-8'))
    except Exception: o = None
    if not o or time.time() - o['at'] > h * 3600:
        try: o = {'at': int(time.time()), **fn()}; new += 1; print(f, 'new')
        except Exception as e: print(f, 'FAILED', repr(e)[:200])
    if o: json.dump(o, open(f'{OUT}/{f}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('new', new)
if new: open(f'{OUT}/.new', 'w').close()
