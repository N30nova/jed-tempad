"""Collects films and space news for Jed TemPad. Run by GitHub every few hours. No key is needed.
Films, dates, genres, studios, people and trailers: Wikidata (CC0). Descriptions: English Wikipedia (CC BY-SA 4.0). Cinemas: OpenStreetMap (ODbL).
With a free key from themoviedb.org in the repository secret TMDB_KEY, posters, Singapore dates and more trailers are added.
News and deals are headlines with links only. A source that fails keeps its last good part."""
import json, os, re, sys, time, html, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
NOW = datetime.now(timezone.utc); T = int(NOW.timestamp() * 1000); SG = NOW + timedelta(hours=8); DAY = lambda n: (SG + timedelta(days=n)).strftime('%Y-%m-%d')
ME = {'User-Agent': 'JedTemPad/1.0 (https://github.com/N30nova/jed-tempad)'}; KEY = os.environ.get('TMDB_KEY', '').strip()
def old(f):
    try: return json.load(open('old/' + f))
    except Exception: return {}
MO, SO = old('movies.json'), old('space.json')
def get(u, data=None, t=70, h=None):
    with urllib.request.urlopen(urllib.request.Request(u, data=data, headers={**ME, **(h or {})}), timeout=t) as r: return r.read(12_000_000).decode('utf-8', 'replace')
def clean(s, n): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', html.unescape(str(s or ''))))).strip()[:n]
def when(d):
    try: return int(d if isinstance(d, (int, float)) else datetime.fromisoformat(str(d).replace('Z', '+00:00')).timestamp() * 1000)
    except Exception: return T
def web(u): return u if isinstance(u, str) and re.fullmatch(r'https://[A-Za-z0-9.-]+(/[^\s"<>]*)?', u) and len(u) < 500 else ''
def part(name, f, last, least=1):
    try:
        x = f()
        if len(x) < least: raise RuntimeError('only %d' % len(x))
        print(name, len(x)); return x
    except Exception as e: print(name, 'FAILED', repr(e)[:160]); return last or []

def sparql(q):
    for i in range(3):
        try: return json.loads(get('https://query.wikidata.org/sparql?format=json', urllib.parse.urlencode({'query': q}).encode()))['results']['bindings']
        except Exception as e:
            if i == 2: raise
            print('again', repr(e)[:70]); time.sleep(12)
BIG = re.compile(r'(?i)disney|warner|universal|paramount|sony|20th century|lionsgate|a24|netflix|toho|toei|shochiku|cj ent|apple|amazon|focus features|searchlight|neon|studiocanal|encore films|golden village|shaw|mm2|clover')
TYPES = 'wd:Q11424 wd:Q24856 wd:Q202866 wd:Q29168811 wd:Q24869 wd:Q18011172 wd:Q17517379 wd:Q506240 wd:Q229390 wd:Q31235'
def films():
    L = sparql('SELECT DISTINCT ?f ?l WHERE{?f wdt:P577 ?d. FILTER(?d>="%sT00:00:00Z"^^xsd:dateTime && ?d<"%sT00:00:00Z"^^xsd:dateTime) ?f wdt:P31 ?t. VALUES ?t {%s} ?f wikibase:sitelinks ?l. FILTER(?l>=2)} ORDER BY DESC(?l) LIMIT 330' % (DAY(-75), DAY(500), TYPES))
    ids = [x['f']['value'].split('/')[-1] for x in L]; pop = {x['f']['value'].split('/')[-1]: int(x['l']['value']) for x in L}; M = {}
    for a in range(0, len(ids), 110):
        V = 'VALUES ?f {%s} ' % ' '.join('wd:' + i for i in ids[a:a + 110]); time.sleep(1)
        for x in sparql('SELECT ?f ?n ?d ?pl ?tm ?yt ?w WHERE{' + V + '?f rdfs:label ?n FILTER(LANG(?n)="en") ?f p:P577 ?s. ?s ps:P577 ?d; a wikibase:BestRank. OPTIONAL{?s pq:P291 ?pl} OPTIONAL{?f wdt:P4947 ?tm} OPTIONAL{?f wdt:P1651 ?yt} OPTIONAL{?w schema:about ?f; schema:isPartOf <https://en.wikipedia.org/>}}'):
            i = x['f']['value'].split('/')[-1]; m = M.setdefault(i, {'id': i, 't': clean(x['n']['value'], 120), 'r': '9999', 'p': pop[i]}); d = x['d']['value'][:10]
            m['r'] = min(m['r'], d)
            if x.get('pl', {}).get('value', '').endswith('/Q334'): m['sg'] = min(m.get('sg', '9999'), d)
            if 'tm' in x and x['tm']['value'].isdigit(): m['tm'] = int(x['tm']['value'])
            if 'yt' in x and re.fullmatch(r'[\w-]{11}', x['yt']['value']): m.setdefault('y', x['yt']['value'])
            if 'w' in x: m['w'] = urllib.parse.unquote(x['w']['value'].split('/wiki/')[-1])
        time.sleep(1)
        for x in sparql('SELECT ?f ?k ?n WHERE{' + V + 'VALUES (?p ?k) {(wdt:P136 "g") (wdt:P272 "c") (wdt:P750 "cd") (wdt:P179 "f") (wdt:P8345 "f") (wdt:P57 "di") (wdt:P161 "a") (wdt:P674 "ch")} ?f ?p ?v. ?v rdfs:label ?n FILTER(LANG(?n)="en")}'):
            m = M.get(x['f']['value'].split('/')[-1])
            if not m: continue
            l = m.setdefault(x['k']['value'], []); n = clean(x['n']['value'], 60)
            if n not in l and len(l) < {'g': 5, 'c': 6, 'cd': 12, 'f': 3, 'di': 3, 'a': 9, 'ch': 12}[x['k']['value']]: l.append(n)
    for m in M.values():
        m['c'] = (m.get('c', []) + [q for q in m.pop('cd', []) if BIG.search(q) and q not in m.get('c', [])])[:6]
    # Only films whose first release is in the window. Old films that come back to cinemas have an earlier date
    F = [m for m in M.values() if m['r'] >= DAY(-75) and not re.match(r'(?i)untitled|Q\d+$', m['t'])]
    # Descriptions are remembered, so Wikipedia gets few requests
    P = {m['id']: m['x'] for m in MO.get('m') or [] if m.get('x') and not m.get('s')}
    for m in F:
        if m['id'] in P: m['x'] = P[m['id']]
    W = {m['w'].replace('_', ' '): m for m in F if m.get('w') and not m.get('x')}; K = list(W)[:120]
    for a in range(0, len(K), 20):
        try:
            j = json.loads(get('https://en.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&exsentences=3&exlimit=20&redirects=1&format=json&formatversion=2&titles=' + urllib.parse.quote('|'.join(K[a:a + 20]))))
            R = {x['to']: x['from'] for x in j['query'].get('redirects', [])}
            for p in j['query']['pages']:
                m = W.get(p.get('title')) or W.get(R.get(p.get('title')))
                if m and p.get('extract'): m['x'] = clean(p['extract'], 460)
        except Exception as e: print('wiki', repr(e)[:80]); time.sleep(20)
        time.sleep(4)
    return sorted(F, key=lambda m: -m['p'])

def tmdb(p): time.sleep(.05); return json.loads(get('https://api.themoviedb.org/3/' + p + ('&' if '?' in p else '?') + ('api_key=' + KEY if re.fullmatch('[0-9a-f]{32}', KEY) else ''), h={} if re.fullmatch('[0-9a-f]{32}', KEY) else {'Authorization': 'Bearer ' + KEY}))
def extra(F):
    """Posters and Singapore dates from TMDB, only when there is a key. Errors never show the key"""
    B = {m['tm']: m for m in F if m.get('tm')}; now = []
    for w in ('now_playing', 'upcoming'):
        for n in (1, 2, 3):
            j = tmdb('movie/%s?region=SG&page=%d' % (w, n))
            for x in j.get('results', []):
                m = B.get(x['id'])
                if not m: m = B[x['id']] = {'id': 'T%d' % x['id'], 't': clean(x['title'], 120), 'r': x.get('release_date') or DAY(0), 'tm': x['id'], 'p': 3}; F.append(m)
                if w == 'now_playing': m['now'] = 1
            if n >= j.get('total_pages', 1): break
    for m in F:
        if not m.get('tm'): continue
        try: x = tmdb('movie/%d?append_to_response=videos,release_dates,credits' % m['tm'])
        except Exception as e: continue
        img = lambda k: x.get(k) if re.fullmatch(r'/[\w.-]+\.(jpg|png)', str(x.get(k))) else None
        if img('poster_path'): m['i'] = img('poster_path')
        if img('backdrop_path'): m['b'] = img('backdrop_path')
        m['x'] = clean(x.get('overview'), 460) or m.get('x', ''); m['s'] = 1; m['p'] = max(m['p'], round(x.get('popularity') or 0))
        if not m.get('g'): m['g'] = [g['name'] for g in x.get('genres', [])]
        if not m.get('c'): m['c'] = [c['name'] for c in x.get('production_companies', [])][:6]
        if not m.get('a'): m['a'] = [c['name'] for c in x.get('credits', {}).get('cast', [])][:8]
        if x.get('belongs_to_collection') and not m.get('f'): m['f'] = [x['belongs_to_collection']['name']]
        for r in x.get('release_dates', {}).get('results', []):
            if r['iso_3166_1'] == 'SG':
                d = [q for q in r['release_dates'] if q['type'] in (2, 3)] or r['release_dates']; m['sg'] = min(q['release_date'][:10] for q in d); c = [q['certification'] for q in d if q.get('certification')]
                if c: m['ce'] = clean(c[0], 8)
        v = [q for q in x.get('videos', {}).get('results', []) if q.get('site') == 'YouTube' and q.get('type') == 'Trailer']; v.sort(key=lambda q: not q.get('official'))
        if v and re.fullmatch(r'[\w-]{11}', v[0]['key']): m['y'] = v[0]['key']
    return F

NS = '{http://search.yahoo.com/mrss/}'
def feed(u, src, n, keep=None):
    o = []
    for i in list(ET.fromstring(get(u, h={'User-Agent': 'Mozilla/5.0 (compatible; JedTemPad/1.0; +https://github.com/N30nova/jed-tempad)'}).strip()).iter('item'))[:n]:
        t = clean(i.findtext('title'), 200); l = web((i.findtext('link') or '').strip()); c = ' '.join(clean(q.text, 40) for q in i.findall('category'))
        if not t or not l or keep and not keep.search(t + ' ' + c): continue
        try: d = int(parsedate_to_datetime(i.findtext('pubDate')).timestamp() * 1000)
        except Exception: d = T
        im = next((q.get('url') for q in list(i.iter(NS + 'thumbnail')) + list(i.iter(NS + 'content')) + list(i.iter('enclosure')) if q.get('url') and not re.search(r'\.(mp3|mp4)', q.get('url'))), '')
        if not im: m = re.search(r'<img[^>]+src="(https://[^"]+)"', html.unescape(''.join(i.itertext()))); im = m[1] if m else ''
        o.append({'t': t, 'u': l, 'd': min(d, T), 's': src, **({'i': web(html.unescape(im))} if web(html.unescape(im)) else {})})
    return o
def feeds(L, last, days, top):
    o = []
    for a in L:
        try: x = feed(*a); print(' ', a[1], len(x)); o += x
        except Exception as e: print(' ', a[1], repr(e)[:90]); o += [q for q in last if q.get('s') == a[1]]
    S, r = set(), []
    for x in sorted(o, key=lambda x: -x['d']):
        if x['u'] in S or T - x['d'] > days * 864e5: continue
        S.add(x['u']); r.append(x)
    return r[:top]
FILM = re.compile(r'(?i)\b(films?|movies?|cinemas?|trailers?|box office|sequel|prequel|marvel|dc studios|pixar|disney|star wars|avengers|imax|ghibli|screenings?)\b')
def news():
    return feeds([('https://www.slashfilm.com/feed/', 'SlashFilm', 40), ('https://www.comingsoon.net/feed', 'ComingSoon', 40, FILM), ('https://geekculture.co/feed/', 'Geek Culture (Singapore)', 40, FILM), ('https://www.moviefone.com/feeds/movie-news.rss', 'Moviefone', 30), ('https://editorial.rottentomatoes.com/feed/', 'Rotten Tomatoes', 20)], MO.get('n') or [], 21, 90)

EVT = re.compile(r'(?i)\b(films?|movies?|cinemas?|screenings?|premieres?|imax|popcorn|golden village|shaw theatres|cathay cineplex|marvel|pixar|disney|star wars|ghibli|harry potter|jurassic|toy story|avengers|spider-?man|minions?)\b')
def other(b, f):
    try: return json.loads(get('https://raw.githubusercontent.com/%s/%s/%s' % (os.environ.get('GITHUB_REPOSITORY', 'N30nova/jed-tempad'), b, f)))
    except Exception as e: print(' ', b, f, repr(e)[:80]); return {}
def events():
    """Film events and deals from the lists that this project already keeps, plus none of its own scraping"""
    o = []; a = other('anime', 'anime.json')
    L = a.get('e') if isinstance(a.get('e'), list) else (a.get('e') or a.get('ev') or {}).get('l', [])
    for x in L or []:
        if x.get('c') == 'SG' and x.get('e', '') >= DAY(0) and EVT.search(x.get('t', '') + ' ' + x.get('p', '')): o.append({'k': 'event', 't': x['t'], 'b': x['b'], 'e': x['e'], 'p': x.get('p', ''), 'u': x['u'], 'i': x.get('i', ''), 'x': x.get('x', '')[:300], 's': x.get('s', ''), **({'g': x['g']} if x.get('g') else {})})
    v = other('data', 'events.json'); v = v.get('l') or v.get('e') or v.get('events', {})
    for x in (v if isinstance(v, list) else v.get('l', []) if isinstance(v, dict) else []):
        if isinstance(x, dict) and EVT.search(x.get('t', '')) and x.get('u') and x.get('s'): o.append({'k': 'event', 't': clean(x['t'], 160), 'b': x['s'][:10], 'e': (x.get('e') or x['s'])[:10], 'p': clean(x.get('p'), 120), 'u': web(x['u']), 'i': web(x.get('i', '')), 's': clean(x.get('o'), 40)})
    d = other('data', 'deals.json'); d = d.get('deals', {}); H = re.compile(r'(?i)\b(movies?|cinemas?|popcorn|film|golden village|\bGV\b|shaw|cathay cineplex|imax)\b')
    for x in d.get('l', []) if isinstance(d, dict) else []:
        if H.search(x.get('t', '')): o.append({'k': 'deal', 't': clean(x['t'], 200), 'd': when(x.get('d') or x.get('at')), 'u': web(x.get('u', '')), 'i': web(x.get('i', '')), 's': clean(x.get('s') or x.get('o'), 40)})
    M = re.compile(r'(?i)\b(merch\w*|collectibles?|figures?|figurines?|lego|funko|hot toys|popcorn bucket|pop-?up|exhibition|toys?|plush\w*|collection)\b')
    for x in NEWS:
        if M.search(x['t']): o.append({**x, 'k': 'merch'})
    print(' ', {k: sum(1 for x in o if x['k'] == k) for k in ('event', 'deal', 'merch')}); return [x for x in o if x.get('u')]
def cinemas():
    c = MO.get('h') or []
    if len(c) > 9 and T - MO.get('ha', 0) < 20 * 864e5: raise RuntimeError('kept, still fresh')
    o = []
    for x in json.loads(get('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': '[out:json][timeout:50];nwr["amenity"="cinema"](1.2,103.6,1.48,104.1);out center tags;'}).encode()))['elements']:
        g = x.get('center', x); t = x['tags']; n = clean(t.get('name') or t.get('operator'), 60)
        if n and 1.23 < g['lat'] < 1.475: o.append({'n': n, 'g': [round(g['lon'], 5), round(g['lat'], 5)], 'a': clean(t.get('addr:street'), 50)})
    global HA; HA = T; return o
HA = MO.get('ha', 0)

os.makedirs(OUT, exist_ok=True)
F = part('films', films, MO.get('m'), 40)
if KEY and F:
    try: F = extra(F)
    except Exception as e: print('TMDB did not work:', type(e).__name__, getattr(e, 'code', ''))
NEWS = part('news', news, MO.get('n'), 5); E = part('events', events, [], 0); C = part('cinemas', cinemas, MO.get('h'), 10)
F = [m for m in F if (m.get('sg') or m['r']) >= DAY(-75)][:320]
json.dump({'at': T, 'm': F, 'n': NEWS, 'e': E, 'h': C, 'ha': HA, 'pic': int(any(m.get('i') for m in F))}, open(OUT + '/movies.json', 'w'), ensure_ascii=False, separators=(',', ':'))
SKY = re.compile(r'(?i)\b(eclipse|meteors?|shower|perseids?|geminids?|quadrantids?|leonids?|lyrids?|aurora|comet|supermoon|full moon|night sky|skywatch\w*|stargaz\w*|planets?|moon|asteroid|artemis|conjunction|saturn|jupiter|venus|mars)\b')
S = part('space', lambda: feeds([('https://www.nasa.gov/feed/', 'NASA', 40, SKY), ('https://www.esa.int/rssfeed/Our_Activities/Space_Science', 'ESA', 30, SKY)], SO.get('n') or [], 45, 50), SO.get('n'), 1)
json.dump({'at': T, 'n': S}, open(OUT + '/space.json', 'w'), ensure_ascii=False, separators=(',', ':'))
