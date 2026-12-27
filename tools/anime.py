"""Collects anime events, shops, news and official videos for Jed TemPad. Run by GitHub every few hours, no keys needed.
Every page is read once and remembered, so the sources get very few requests. A source that fails keeps its last good part."""
import json, os, re, sys, time, html, unicodedata, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
NOW = datetime.now(timezone.utc); T = int(NOW.timestamp() * 1000); TODAY = (NOW + timedelta(hours=8)).strftime('%Y-%m-%d')
UA = {'User-Agent': 'Mozilla/5.0 (compatible; JedTemPad/1.0; +https://github.com/N30nova/jed-tempad)'}
try: OLD = json.load(open('old/anime.json'))
except Exception: OLD = {}
try: CACHE = json.load(open('old/cache.json'))
except Exception: CACHE = {}
PG, GEO = CACHE.setdefault('pages', {}), CACHE.setdefault('geo', {})

ME = {'User-Agent': 'JedTemPad/1.0 (https://github.com/N30nova/jed-tempad)', 'Accept': 'application/json, */*'}
def get(u, data=None, t=30):
    with urllib.request.urlopen(urllib.request.Request(u, data=data, headers=ME if 'openstreetmap' in u or 'overpass' in u else UA), timeout=t) as r: return r.read(12_000_000).decode('utf-8', 'replace')
def clean(s, n): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', html.unescape(str(s or ''))))).strip()[:n]
def web(u): return u if isinstance(u, str) and re.fullmatch(r'https://[A-Za-z0-9.-]+(/[^\s"<>]*)?', u) and len(u) < 500 else ''
def og(s):
    m = re.search(r'<meta[^>]+og:image"[^>]+content="([^"]+)', s) or re.search(r'<meta[^>]+content="([^"]+)"[^>]+og:image"', s); return web(html.unescape(m[1])) if m else ''
def ld(s):
    for m in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', s, re.S):
        try: j = json.loads(m)
        except Exception: continue
        for x in (j if isinstance(j, list) else j.get('@graph', [j]) if isinstance(j, dict) else []):
            if isinstance(x, dict) and x.get('@type') == 'Event': return x
def day(s, z):
    """A date in the place's own time zone"""
    s = str(s or '')
    if re.fullmatch(r'\d{4}-\d\d-\d\d', s): return s
    m = re.match(r'(\d{4}-\d\d-\d\d)[T ](\d\d):(\d\d)(?::\d\d)?(?:\.\d+)?\s*(Z|[+-]\d\d:?\d\d)?', s)
    if not m: return ''
    d = datetime.strptime(m[1] + m[2] + m[3], '%Y-%m-%d%H%M'); o = m[4] or 'Z'
    if o != 'Z': d -= timedelta(hours=int(o[0] + o[1:3]), minutes=int(o[0] + o[-2:]))
    return (d + timedelta(hours=z)).strftime('%Y-%m-%d')
def kind(t):
    t = t.lower()
    if re.search(r'caf[eé]|restaurant|sweets|menu|crepe|suipara|diner', t): return 'cafe'
    if re.search(r'pop.?up|store|\bshop|\bfair\b|sale|merch|goods|limited|kuji|market|bazaar|trade ?show|flea', t): return 'shop'
    if re.search(r'exhibit|museum|gallery|theme park|park', t): return 'expo'
    if re.search(r'concert|live|tour|budokan|orchestra|screening|stage|musical', t): return 'show'
    if re.search(r'fest|con\b|comic|cosplay|expo|convention|doujin|matsuri|party|cosset|fair', t): return 'con'
    return 'other'

LAST = [0.0]
def where(q):
    """Finds the position of a venue once, then remembers it (Nominatim, one request a second)"""
    q = re.sub(r'\s+', ' ', q).strip(' ,')
    if not q: return None
    if q in GEO: return GEO[q]
    if where.left <= 0: return None
    where.left -= 1; time.sleep(max(0, 1.2 - (time.time() - LAST[0])))
    try:
        j = json.loads(get('https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + urllib.parse.quote(q))); LAST[0] = time.time()
        GEO[q] = [round(float(j[0]['lon']), 5), round(float(j[0]['lat']), 5)] if j else None
        return GEO[q]
    except Exception as e: LAST[0] = time.time(); print('geo', q[:40], repr(e)[:60]); return None
where.left = 110

START = time.time()
def page(u, z, mod=None):
    """One event page: name, dates, place, picture"""
    c = PG.get(u)
    if c and (c['at'] > mod if mod else c.get('no') or c.get('e', '') < TODAY or T - c['at'] < 3 * 864e5): return c
    if page.left <= 0 or time.time() - START > page.till: return c
    page.left -= 1; time.sleep(.7)
    try: s = get(u)
    except Exception as e: print('page', u[-50:], repr(e)[:60]); return c
    x = ld(s)
    if not x: PG[u] = {'at': T, 'no': 1}; return PG[u]
    L = x.get('location') or {}; L = L[0] if isinstance(L, list) and L else L; L = L if isinstance(L, dict) else {}
    A = L.get('address') or {}; A = A if isinstance(A, dict) else {'streetAddress': str(A)}
    im = x.get('image'); im = im[0] if isinstance(im, list) and im else im; im = im.get('url') if isinstance(im, dict) else im
    b, e = day(x.get('startDate'), z), day(x.get('endDate') or x.get('startDate'), z)
    g = x.get('geo') or L.get('geo') or {}
    o = {'at': T, 't': clean(x.get('name'), 160), 'b': b, 'e': max(e, b), 'p': clean(L.get('name'), 160), 'c': clean(A.get('addressCountry') if isinstance(A.get('addressCountry'), str) else '', 40),
         'l': clean(A.get('addressLocality'), 60), 'r': clean(A.get('addressRegion'), 60), 'i': web(im) or og(s), 'x': clean(x.get('description'), 400), 'z': 'cancel' in str(x.get('eventStatus')).lower()}
    try: o['g'] = [round(float(g['longitude']), 5), round(float(g['latitude']), 5)]
    except Exception: pass
    if not b: PG[u] = {'at': T, 'no': 1}
    else: PG[u] = o
    return PG[u]
page.left, page.till = 200, 0

def ev(o, u, k, src, cc, at, off=''):
    r = {'t': o['t'], 'b': o['b'], 'e': o['e'], 'p': o['p'], 'c': cc, 'k': k, 'u': u, 'i': o.get('i', ''), 'x': o.get('x', ''), 's': src}
    if off: r['o'] = off
    if at: r['g'] = at
    return r

def singapore():
    # The site is slow, so a page is read again only after its own list says that it changed. Events on the front page come first
    M = {}
    for u, d in re.findall(r'<loc>(https://acgevents\.sg/events/[a-z0-9-]+)</loc>\s*<lastmod>([^<]+)', get('https://acgevents.sg/sitemap.xml')):
        try: M[u] = int(datetime.fromisoformat(d.replace('Z', '+00:00')).timestamp() * 1000)
        except Exception: pass
    if len(M) < 5: raise RuntimeError('no list')
    F = set(re.findall(r'/events/([a-z0-9-]+)', get('https://acgevents.sg/'))); page.till = time.time() - START + 420
    o = []
    for u in sorted(M, key=lambda u: (u.split('/')[-1] not in F, -M[u])):
        c = page(u, 8, M[u])
        if not c or c.get('no') or c['z'] or c['e'] < TODAY: continue
        m = re.search(r'\b(\d{6})\b', c['p']); at = where(('Singapore ' + m[1]) if m else c['p'].split(',')[0] + ', Singapore') or where(re.sub(r',.*', '', c['p']) + ', Singapore')
        if at and not (103.55 < at[0] < 104.15 and 1.13 < at[1] < 1.49): at = None
        if re.match(r'Join .* on acgevents', c['x']): c['x'] = ''
        k = kind(c['t']); o.append(ev(c, u, 'con' if k in ('other', 'expo') else k, 'acgevents.sg', 'SG', at))
    return o

def region():
    s = get('https://nijimap.com/'); o = []; page.till = time.time() - START + 120
    for u in sorted(set(re.findall(r'"url":"(https://nijimap\.com/[a-z0-9]{15})"', s))):
        c = page(u, 0)                      # this list writes local time as if it were UTC
        if not c or c.get('no') or c['z'] or c['e'] < TODAY: continue
        cc = c['c'] if re.fullmatch('[A-Z]{2}', c['c']) else {'Malaysia': 'MY', 'Singapore': 'SG', 'Indonesia': 'ID'}.get(c['c'], '')
        d = dict(c); d['i'] = '' if c['i'].endswith('/banner.png') else c['i']; k = kind(c['t']); o.append(ev(d, u, 'con' if k == 'other' else k, 'nijimap.com', cc, c.get('g')))
    return o

def japan():
    U, o = {}, []; page.till = time.time() - START + 360
    for n in range(1, 4 if sum(k.startswith('https://collabo') for k in PG) > 150 else 10):
        try: F = list(ET.fromstring(get('https://collabo-cafe.com/en/feed/' + ('' if n == 1 else '?paged=%d' % n)).strip()).iter('item'))
        except Exception as e:
            print('feed page', n, repr(e)[:60])
            if n == 1: raise
            break
        for i in F:
            u = web((i.findtext('link') or '').strip())
            if '/en/events/' in u: U[u] = clean(i.findtext('title'), 180)
        time.sleep(1)
    if len(U) < 5: raise RuntimeError('no feed')
    for u in list(U) + [u for u in PG if u.startswith('https://collabo-cafe.com/') and u not in U]:
        c = page(u, 9)
        if not c or c.get('no') or c['z'] or c['e'] < TODAY: continue
        if u in U: c['h'] = U[u]
        t = c.get('h') or c['t']; at = None; near = 0
        cc = 'JP' if c['c'] in ('JP', 'Japan', '') else c['c'] if re.fullmatch('[A-Z]{2}', c['c']) else ''
        if not re.search(r'nationwide|online|locations|stores|animate\b|convenience', c['p'].lower()):
            J = 'Japan' if cc == 'JP' else c['c']; R = re.sub(r' (Metropolis|Prefecture)$', '', c['r']); q = re.sub(r'\s*\(.*?\)|,.*$|\b(Lot|\d+(st|nd|rd|th)? Floor|\d+F|B\d+F?)\b.*$', '', c['p']).strip(' ,-')
            if len(q) > 3: at = where(', '.join(x for x in (q, R, J) if x)) or where(q + ', ' + J)
            # A venue found far from its own prefecture is somewhere else with the same name
            if at and R:
                h = where(R + ', ' + J)
                if h and (abs(h[0] - at[0]) > 1.3 or abs(h[1] - at[1]) > 1.1): at = None
        if not at and (c['l'] or c['r']): at = where(', '.join(x for x in (c['l'], c['r'], 'Japan' if cc == 'JP' else c['c']) if x)); near = 1
        d = dict(c); d['t'] = t; d['p'] = ', '.join(dict.fromkeys(x for x in (c['p'], c['l'], c['r']) if x))
        r = ev(d, u, kind(t + ' ' + c['p']), 'collabo-cafe.com', cc, at)
        if near and at: r['a'] = 1
        o.append(r)
    return o

# The largest shows. Each date was read on the organiser's own page, and is checked again on every run: if the page no longer shows it, the entry is marked
BIG = [('Comic Market 109 (Comiket)', '2026-12-29', '2026-12-31', 'Tokyo Big Sight, Tokyo', 'JP', [139.7966, 35.6300], 'https://www.comiket.co.jp/info-a/TAFO/C109TAFO/index.html', r'December 29-31, 2026'),
       ('Comic Market 110 (Comiket)', '2027-08-14', '2027-08-15', 'Tokyo Big Sight, Tokyo', 'JP', [139.7966, 35.6300], 'https://www.comiket.co.jp/info-a/TAFO/C109TAFO/index.html', r'August 14-15, 2027'),
       ('AnimeJapan 2027', '2027-03-27', '2027-03-28', 'INTEX Osaka, Osaka', 'JP', [135.4157, 34.6380], 'https://anime-japan.jp/en/about/', r'March 27 \[Sat\] - March 28 \[Sun\] 2027'),
       ('AFA Thailand 2027', '2027-05-29', '2027-05-30', 'Queen Sirikit National Convention Center, Bangkok', 'TH', [100.5595, 13.7237], 'https://animefestival.asia/', r'29-30 May 2027'),
       ('Creators Super Fest 2027', '2027-07-31', '2027-08-01', 'Suntec Singapore, Halls 403-405', 'SG', [103.8572, 1.2935], 'https://animefestival.asia/', r'31 Jul . 1 Aug 2027'),
       ('Anime Expo 2027', '2027-07-02', '2027-07-05', 'Los Angeles Convention Center, Los Angeles', 'US', [-118.2690, 34.0403], 'https://www.anime-expo.org/', r'July 2-5, 2027'),
       ('Anime NYC 2027', '2027-08-26', '2027-08-29', 'Javits Center, New York', 'US', [-74.0021, 40.7573], 'https://animenyc.com/', r'(?i)Aug\. 26 ?. ?29, 2027'),
       ('Japan Expo Paris 2027', '2027-07-08', '2027-07-11', 'Paris-Nord Villepinte, Paris', 'FR', [2.5165, 48.9702], 'https://www.japan-expo-paris.com/en/', r'(?i)July 8-11 2027|8.11 July 2027'),
       ('DoKomi 2027', '2027-07-09', '2027-07-11', 'Messe Düsseldorf, Düsseldorf', 'DE', [6.7424, 51.2610], 'https://dokomi.de/en/event/when-and-where', r'09\.-11\. July 2027'),
       ('MCM London Comic Con, May 2027', '2027-05-28', '2027-05-30', 'ExCeL London, London', 'GB', [0.0295, 51.5082], 'https://www.mcmcomiccon.com/london/en-us/help.html', r'28 - 30 May 2027')]
def world():
    o, S = [], {}
    for t, b, e, p, cc, g, u, rx in BIG:
        if e < TODAY: continue
        r = {'t': t, 'b': b, 'e': e, 'p': p, 'c': cc, 'k': 'con', 'u': u, 'i': '', 'x': '', 's': urllib.parse.urlparse(u).netloc.replace('www.', ''), 'g': g, 'o': 1}
        was = next((x for x in OLD.get('ev', {}).get('world', {}).get('l', []) if x['t'] == t), {})
        try:
            if u not in S: S[u] = get(u); time.sleep(.5)
            im = og(S[u]); r['i'] = im if re.search(r'japan-expo|animefestival', im) else ''
            if not re.search(rx, clean(S[u], 10**7)): r['q'] = 1; print('date not seen on the official page:', t)
        except Exception as x: print('big', t, repr(x)[:60]); r['i'] = was.get('i', ''); r.update({'q': 1} if was.get('q') else {})
        o.append(r)
    return o

def news():
    o = []
    for i in ET.fromstring(get('https://cr-news-api-service.prd.crunchyrollsvc.com/v1/en-US/rss')).iter('item'):
        u = web((i.findtext('link') or '').strip()); im = next((c.get('url') for c in i if c.tag.endswith(('thumbnail', '}content')) and c.get('url')), '')
        try: d = int(parsedate_to_datetime(i.findtext('pubDate')).timestamp() * 1000)
        except Exception: continue
        if u and clean(i.findtext('title'), 5): o.append({'t': clean(i.findtext('title'), 200), 'x': clean(i.findtext('description'), 500), 'u': u, 'd': d, 'i': web(im), 's': 'Crunchyroll News'})
    if len(o) < 5: raise RuntimeError('no news')
    return sorted(o, key=lambda x: -x['d'])[:50]

CH = [('Crunchyroll', 'UC6pGDc4bFGD1_36IKv3FnYg'), ('Muse Asia', 'UCGbshtvS9t-8CW11W7TooQg'), ('Ani-One Asia', 'UC0wNSTMWIL3qaorLx0jie6A'), ('Aniplex', 'UC14QT5j2nQI8lKBCGtrrBQA'), ('TOHO animation', 'UC14Yc2Qv92DMuyNRlHvpo2Q'),
      ('KADOKAWAanime', 'UCY5fcqgSrQItPAX_Z5Frmwg'), ('Netflix Anime', 'UCBSs9x2KzSLhyyA9IKyt4YA'), ('MAPPA', 'UCjfAEJZdfbIjVHdo5yODfyQ'), ('Pony Canyon', 'UCk0IUODXaAFr5gEFlZDbzmw'), ('Warner Bros. Anime', 'UCx2p2cynnsq7al_2qVTesOg'),
      ('Anime Festival Asia', 'UCxkwqXzdFKFzQZVnF4UQQhA'), ('Sunrise', 'UCDjnTA3BKJPReDtTMFosSFQ'), ('Gundam', 'UCejtUitnpnf8Be-v5NuDSLw')]
def videos():
    o, N = [], {'a': '{http://www.w3.org/2005/Atom}', 'y': '{http://www.youtube.com/xml/schemas/2015}'}
    for n, c in CH:
        got = []
        try:
            for e in ET.fromstring(get('https://www.youtube.com/feeds/videos.xml?channel_id=' + c)).iter(N['a'] + 'entry'):
                v = e.findtext(N['y'] + 'videoId') or ''; l = e.find(N['a'] + 'link').get('href')
                if '/shorts/' in l or not re.fullmatch(r'[\w-]{11}', v): continue
                got.append({'v': v, 't': clean(e.findtext(N['a'] + 'title'), 200), 'n': n, 'd': int(datetime.fromisoformat(e.findtext(N['a'] + 'published')).timestamp() * 1000)})
        except Exception as x: print('video', n, repr(x)[:60]); got = [x for x in OLD.get('vi', {}).get('l', []) if x['n'] == n]
        o += [x for x in got if T - x['d'] < 120 * 864e5][:6]; time.sleep(.4)
    if len(o) < 5: raise RuntimeError('no videos')
    return sorted(o, key=lambda x: -x['d'])

SHOP = 'Animate|Mandarake|Jump Shop|Pok[eé]mon Center|Lashinbang|Suruga-?ya|Melonbooks|Toranoana|K-BOOKS|Kotobukiya|Volks|Donguri|Gundam Base|AmiAmi|Gamers|Animega|アニメイト|まんだらけ|ジャンプショップ|ポケモンセンター|らしんばん|駿河屋|メロンブックス|とらのあな|コトブキヤ|ボークス|どんぐり共和国|ガンダムベース|アニメガ|あみあみ|ゲーマーズ'
KINDS = {'anime', 'toys', 'books', 'games', 'game', 'video_games', 'collector', 'second_hand', 'hobby', 'model', 'gift', 'comics', 'music', 'trading_cards', 'art', 'video', 'yes', 'figures', 'doll', 'variety_store'}
def shops():
    w = OLD.get('sh') or {}
    if len(w.get('l', [])) >= 40 and T - w.get('at', 0) < 7 * 864e5: return [x for x in w['l'] if not re.match(r'(?i)mangal', x[0])]
    Q = ['nwr["shop"="anime"];', 'nwr["shop"](24,122,46,146)["name"~"^(%s)"];' % SHOP, 'nwr["shop"](24,122,46,146)["name:en"~"^(%s)",i];' % SHOP.split('|アニ')[0],
         'nwr["shop"](1.15,103.6,1.48,104.1)["name"~"anime|animate|hobby|gundam|figure|otaku|manga|kinokuniya|pok[eé]mon|gacha|gashapon|trading card|comics",i];',
         'nwr["shop"](3,99,24,122)["name"~"animate|アニメイト|安利美特|gundam base|jump shop|mandarake|toranoana|melonbooks",i];']
    o, seen = [], set()
    for n, q in enumerate(Q):
        for h in ('overpass-api.de', 'overpass.private.coffee', 'overpass-api.de'):
            try:
                E = json.loads(get('https://%s/api/interpreter' % h, urllib.parse.urlencode({'data': '[out:json][timeout:120];(%s);out center tags;' % q}).encode(), 150))['elements']; print('shops', n, h, len(E)); break
            except Exception as x: print('shops', n, h, repr(x)[:70]); E = []; time.sleep(6)
        for x in E:
            t = x.get('tags', {}); c = x.get('center') or x; nm = clean(t.get('name:en') or t.get('name'), 70); ln = clean(t.get('name'), 70)
            if not nm or 'lat' not in c or t.get('disused:shop') or n in (1, 2, 4) and (t.get('shop') not in KINDS or re.match(r'(?i)volkswagen|フォルクス', nm)): continue
            k = (nm, round(c['lat'], 3), round(c['lon'], 3))
            if k in seen: continue
            seen.add(k); a = ', '.join(y for y in (clean(((t.get('addr:housenumber', '') + ' ') if t.get('addr:street') else '') + t.get('addr:street', ''), 60), clean(t.get('addr:city'), 40)) if y)
            br = clean(t.get('branch:en') or t.get('branch'), 40)
            r = [nm + (' ' + br if br and br not in nm else ''), ln if ln != nm else '', a, round(c['lon'], 5), round(c['lat'], 5), clean(t.get('opening_hours'), 60), web(t.get('website') or t.get('contact:website') or '')]
            o.append(r)
        time.sleep(5)
    if len(o) < 60:
        # Second way: the map's own place search, one brand at a time
        for q, cc in [(b, 'jp') for b in 'Animate,アニメイト,Mandarake,まんだらけ,Jump Shop,ジャンプショップ,Pokemon Center,ポケモンセンター,らしんばん,駿河屋,メロンブックス,とらのあな,K-BOOKS,コトブキヤ,ボークス,どんぐり共和国,ガンダムベース,アニメガ,あみあみ,ゲーマーズ'.split(',')] + [(b, 'sg') for b in 'anime,Animate,Gundam,hobby shop,Kinokuniya,Pokemon Center,gashapon,figure shop,card game shop,comics'.split(',')] + [(b, 'tw,hk,kr,th,my,cn,us,gb,fr') for b in ('animate', 'Gundam Base', 'Jump Shop', 'Mandarake')]:
            time.sleep(1.3)
            try: E = json.loads(get('https://nominatim.openstreetmap.org/search?format=jsonv2&accept-language=en&limit=40&namedetails=1&addressdetails=1&extratags=1&layer=poi&countrycodes=' + cc + '&q=' + urllib.parse.quote(q)))
            except Exception as x: print('shops place search', q, repr(x)[:60]); continue
            for x in E:
                if x.get('category') != 'shop' or cc == 'sg' and x.get('type') not in ('anime', 'toys', 'books', 'games', 'collector', 'model', 'hobby', 'gift', 'comics', 'video_games', 'trading_cards'): continue
                N, A, X = x.get('namedetails') or {}, x.get('address') or {}, x.get('extratags') or {}
                nm, ln = clean(N.get('name:en') or N.get('name') or x.get('name'), 70), clean(N.get('name') or x.get('name'), 70); k = (nm, round(float(x['lat']), 3), round(float(x['lon']), 3))
                if not nm or k in seen: continue
                seen.add(k); a = ', '.join(y for y in (clean((A.get('house_number', '') + ' ' if A.get('road') else '') + (A.get('road') or ''), 60), clean(A.get('city') or A.get('town') or A.get('province'), 40)) if y)
                o.append([nm, ln if ln != nm else '', a, round(float(x['lon']), 5), round(float(x['lat']), 5), clean(X.get('opening_hours'), 60), web(X.get('website') or '')])
        print('shops by place search', len(o))
    if len(o) < 40: raise RuntimeError('too few shops: %d' % len(o))
    return o

os.makedirs(OUT, exist_ok=True); R = {'at': T, 'ev': {}}
def part(n, f, old):
    t = time.time()
    try: l = f(); print(n, len(l), '%.0f s' % (time.time() - t)); return {'at': old.get('at', T) if n == 'shops' and T - old.get('at', 0) < 7 * 864e5 else T, 'l': l}
    except Exception as e: print('KEPT', n, repr(e)[:120]); return old or {'at': 0, 'l': []}
for n, f in (('world', world), ('singapore', singapore), ('region', region), ('japan', japan)): R['ev'][n] = part(n, f, OLD.get('ev', {}).get(n, {}))
R['ne'] = part('news', news, OLD.get('ne', {})); R['vi'] = part('videos', videos, OLD.get('vi', {})); R['sh'] = part('shops', shops, OLD.get('sh', {}))
# The same show from two lists is kept once, the organiser's own page first
seen = []
for n in R['ev']:
    keep = []
    for x in R['ev'][n]['l']:
        if x['e'] < TODAY: continue
        w = set(re.findall(r'\w{3,}', unicodedata.normalize('NFKD', x['t']).lower())) - {'2026', '2027', '2028', 'the', 'singapore', 'pop', 'store', 'shop'}
        if any(b == x['b'] and c == x['c'] and len(w & v) >= max(1, .6 * min(len(w), len(v))) for b, c, v in seen): continue
        seen.append((x['b'], x['c'], w)); keep.append(x)
    R['ev'][n]['l'] = keep
for k in [k for k, v in PG.items() if not v.get('no') and v.get('e', '') < TODAY and k.startswith('https://collabo')]: PG[k] = {'at': v and PG[k]['at'], 'no': 1}
json.dump(R, open(OUT + '/anime.json', 'w'), ensure_ascii=False, separators=(',', ':')); json.dump(CACHE, open(OUT + '/cache.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('total events', sum(len(v['l']) for v in R['ev'].values()), 'bytes', os.path.getsize(OUT + '/anime.json'))
