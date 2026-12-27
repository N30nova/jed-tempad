"""Collects a few market prices and upcoming events for Jed TemPad. Run by GitHub every hour, no keys needed.
Each source may fail by itself: its last good part is then kept, with its own time, so that the page can show how old it is."""
import json, os, re, sys, time, html, urllib.error, urllib.parse, urllib.request
from email.utils import parsedate_to_datetime
from datetime import datetime, timedelta, timezone

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
NOW = datetime.now(timezone.utc)
UA = {'User-Agent': 'Mozilla/5.0 (JedTemPad hobby project; github.com)', 'Accept': 'application/json'}
MARKETS = [('SG', '^STI', 'Straits Times Index'), ('SG', 'D05.SI', 'DBS'), ('SG', 'O39.SI', 'OCBC'), ('SG', 'U11.SI', 'UOB'), ('SG', 'Z74.SI', 'Singtel'), ('SG', 'C6L.SI', 'Singapore Airlines'), ('SG', 'ES3.SI', 'STI ETF'),
           ('W', '^GSPC', 'S&P 500'), ('W', '^IXIC', 'Nasdaq'), ('W', '^DJI', 'Dow Jones'), ('W', '^N225', 'Nikkei 225'), ('W', '^HSI', 'Hang Seng'),
           ('T', 'NVDA', 'NVIDIA'), ('T', 'AAPL', 'Apple'), ('T', 'MSFT', 'Microsoft'), ('T', 'GOOGL', 'Alphabet'), ('T', 'TSLA', 'Tesla'),
           ('O', 'SGD=X', 'US dollar in SGD'), ('O', 'GC=F', 'Gold'), ('O', 'BZ=F', 'Oil (Brent)'), ('O', 'BTC-USD', 'Bitcoin')]

def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r:
        return json.loads(r.read(8_000_000))

def clean(s, n): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', '', str(s or '')))).strip()[:n]
def web(u): return u if isinstance(u, str) and re.fullmatch(r'https://[A-Za-z0-9.-]+(/[^\s"<>]*)?', u) and len(u) < 300 else ''
def iso(d): return d.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')

def market():
    o = []
    for g, k, n in MARKETS:
        try:
            r = get('https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1mo&interval=1d' % urllib.parse.quote(k))['chart']['result'][0]
            m, days, c = r['meta'], r['timestamp'], r['indicators']['quote'][0]['close']
            z = int(m.get('gmtoffset') or 0); last = int(m['regularMarketTime'])
            pts = [(int((t + z) // 86400), float(v)) for t, v in zip(days, c) if v]
            old = [v for d, v in pts if d < (last + z) // 86400]          # closes before the day of the last price
            p = float(m['regularMarketPrice'])
            v = old[-1]
            # Gold, oil and currencies trade almost all day. Their official last close is given separately
            try:
                time.sleep(.3); q = get('https://query2.finance.yahoo.com/v8/finance/chart/%s?range=1d&interval=1d' % urllib.parse.quote(k))['chart']['result'][0]['meta']
                c1 = float(q.get('previousClose') or q.get('chartPreviousClose') or 0)
                if c1 > 0 and abs(c1 / p - 1) < .3: v = c1; p = float(q['regularMarketPrice']); last = int(q['regularMarketTime'])
            except Exception as e: print('close', k, repr(e)[:60])
            o.append({'g': g, 'k': k, 'n': n, 'p': round(p, 4), 'v': round(v, 4), 'c': clean(m.get('currency'), 5), 't': last * 1000, 'h': [round(v, 4) for v in old[-22:]] + [round(p, 4)]})
        except Exception as e: print('market', k, repr(e)[:80])
        time.sleep(.4)
    if len(o) < 8: raise RuntimeError('too few prices')
    return o

MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
def dates(s):
    """'Feb 09 - 13, 2027', 'Jan 05 - Feb 02, 2027', 'Dec 28, 2026 - Jan 03, 2027'"""
    m = re.fullmatch(r'(\w{3}) (\d+)(?:, (\d{4}))?(?: - (?:(\w{3}) )?(\d+))?, (\d{4})', s.strip())
    if not m: return None
    a, b, c, d, e, y = m.groups(); y = int(y); m2 = MON[d or a]; y1 = int(c) if c else y - (1 if MON[a] > m2 else 0)
    return datetime(y1, MON[a], int(b), tzinfo=timezone.utc), datetime(y, m2, int(e or b), 23, 59, tzinfo=timezone.utc)

def devpost():
    o, seen = [], set()
    for q in ('search=singapore&status[]=open&status[]=upcoming', 'challenge_type[]=online&status[]=open&status[]=upcoming&order_by=prize-amount', 'challenge_type[]=online&status[]=open&themes[]=Beginner%20Friendly'):
        for h in get('https://devpost.com/api/hackathons?' + q.replace('[', '%5B').replace(']', '%5D'))['hackathons'][:14]:
            d = dates(h.get('submission_period_dates') or ''); u = web(h.get('url'))
            if h['id'] in seen or not d or not u or d[1] < NOW or h.get('invite_only'): continue
            seen.add(h['id']); place = clean((h.get('displayed_location') or {}).get('location'), 60); on = place.lower() == 'online'
            if not on and 'singapore' not in place.lower(): continue
            z = clean(h.get('prize_amount'), 24)
            o.append({'k': 'hack', 't': clean(h['title'], 110), 's': iso(d[0]), 'e': iso(d[1]), 'day': 1, 'p': '' if on else place, 'on': int(on), 'o': clean(h.get('organization_name'), 60), 'z': '' if re.fullmatch(r'\D*0*\D*', z) else z, 'u': u, 'f': 'Devpost', **({'sg': 1} if q.startswith('search=singapore') else {})})
        time.sleep(1)
    return o

def ctf():
    a = int(NOW.timestamp()); o = []
    for c in get('https://ctftime.org/api/v1/events/?limit=60&start=%d&finish=%d' % (a, a + 60 * 86400)):
        if c.get('restrictions') not in ('Open', None, '') or not c.get('title'): continue
        here = 'singapore' in str(c.get('location') or '').lower()
        if c.get('onsite') and not here: continue
        o.append({'k': 'ctf', 't': clean(c['title'], 110), 's': iso(datetime.fromisoformat(c['start'])), 'e': iso(datetime.fromisoformat(c['finish'])), 'p': 'Singapore' if here else '', 'on': int(not c.get('onsite')), 'o': clean((c.get('organizers') or [{}])[0].get('name'), 60), 'z': '', 'u': web(c.get('ctftime_url')), 'f': 'CTFtime', 'w': float(c.get('weight') or 0)})
    o.sort(key=lambda x: (not x['p'], -x['w'])); o = o[:14]
    for x in o: del x['w']
    return o

def code():
    o = []
    for c in get('https://codeforces.com/api/contest.list?gym=false')['result']:
        if c['phase'] != 'BEFORE': continue
        s = datetime.fromtimestamp(c['startTimeSeconds'], timezone.utc)
        o.append({'k': 'code', 't': clean(c['name'], 110), 's': iso(s), 'e': iso(s + timedelta(seconds=c['durationSeconds'])), 'p': '', 'on': 1, 'o': 'Codeforces', 'z': '', 'u': 'https://codeforces.com/contests/%d' % int(c['id']), 'f': 'Codeforces'})
    return sorted(o, key=lambda x: x['s'])[:6]

WANT = re.compile(r'hackathon|competition|contest|challenge|tournament|olympiad|robot|\bAI\b|\bML\b|coding|developer|\bdev\b|engineer|hardware|arduino|3d print|maker|start-?up|founder|\btech|cyber|security|data|cloud|gaming|\bgames?\b|e-?sports|valorant|anime|cosplay|gundam|gunpla|comic|workshop|career|intern|student|design|invest', re.I)
RACE = re.compile(r'hackathon|competition|contest|tournament|olympiad|\bcup\b|championship', re.I)
def luma():
    o, cur = [], ''
    for _ in range(6):
        j = get('https://api.lu.ma/discover/get-paginated-events?discover_place_api_id=discplace-mUbtdfNjfWaLQ72&pagination_limit=50' + ('&pagination_cursor=' + urllib.parse.quote(cur) if cur else ''))
        for x in j.get('entries', []):
            e = x['event']; t = clean(e.get('name'), 110)
            if e.get('location_type') != 'offline' or not WANT.search(t) or not re.fullmatch(r'[A-Za-z0-9_-]{2,80}', e.get('url') or ''): continue
            a = e.get('geo_address_info') or {}; tk = x.get('ticket_info') or {}
            o.append({'k': 'race' if RACE.search(t) else 'meet', 't': t, 's': iso(datetime.fromisoformat(e['start_at'].replace('Z', '+00:00'))), 'e': iso(datetime.fromisoformat((e.get('end_at') or e['start_at']).replace('Z', '+00:00'))), 'p': clean(a.get('address') or a.get('sublocality') or 'Singapore', 60), 'on': 0, 'o': clean((x.get('calendar') or {}).get('name'), 60), 'z': 'Free' if tk.get('is_free') else '', 'u': 'https://lu.ma/' + e['url'], 'f': 'Luma'})
        cur = j.get('next_cursor') or ''
        if not j.get('has_more') or not cur: break
        time.sleep(1)
    return sorted(o, key=lambda x: (x['k'] != 'race', x['s']))[:45]

from html.parser import HTMLParser
VOID = {'br', 'img', 'hr', 'wbr', 'input', 'link', 'meta', 'col', 'source', 'area'}
class Tree(HTMLParser):
    def __init__(self):
        super().__init__(); self.top = self.now = ('root', {}, [], None)
    def handle_starttag(self, t, a):
        # A new row, cell or list item closes the one that was left open
        for shut, stop in ((('td', 'th'), 'tr'), (('tr',), 'table'), (('li',), 'ul')):
            if t in shut:
                n = self.now
                while n[3] and n[0] not in shut + (stop, 'table', 'ol'): n = n[3]
                if n[0] in shut: self.now = n[3]
        e = (t, dict(a), [], self.now); self.now[2].append(e)
        if t not in VOID: self.now = e
    def handle_endtag(self, t):
        n = self.now
        while n[3] and n[0] != t: n = n[3]
        if n[3]: self.now = n[3]
    def handle_data(self, d): self.now[2].append(d)
def walk(n, t):
    for c in n[2]:
        if not isinstance(c, str):
            if c[0] == t: yield c
            yield from walk(c, t)
def words(n, skip=()): return ''.join(c if isinstance(c, str) else '' if c[0] in skip else words(c, skip) for c in n[2])

def wars():
    u = 'https://en.wikipedia.org/w/api.php?action=parse&page=List_of_ongoing_armed_conflicts&prop=text&format=json&formatversion=2'
    r = urllib.request.Request(u, headers={'User-Agent': 'JedTemPad/1.0 (https://github.com/N30nova/jed-tempad) python-urllib'})
    with urllib.request.urlopen(r, timeout=40) as f: h = json.loads(f.read(9_000_000))['parse']['text']
    t = Tree(); t.feed(h); o = []
    for b in walk(t.top, 'table'):
        lv = {'conflicts10000': 3, 'conflicts1000': 2, 'conflicts100': 1}.get(b[1].get('id'))
        if not lv: continue
        for tr in walk(b, 'tr'):
            c = [x for x in tr[2] if not isinstance(x, str) and x[0] == 'td']
            if len(c) < 4: continue
            li = next(walk(c[1], 'li'), c[1]); y = re.search(r'\d{4}', words(c[0]))
            n = clean(re.sub(r'\[[^\]]*\]', '', words(li, ('ul', 'sup', 'style'))), 140); w = clean(words(c[3], ('sup', 'style')), 600)
            if n and w: o.append([lv, y.group(0) if y else '', n, w])
    if len(o) < 8: raise RuntimeError('too few conflicts: %d' % len(o))
    return o
def who():
    q = urllib.parse.urlencode({'$orderby': 'PublicationDate desc', '$top': 30, '$select': 'Title,OverrideTitle,PublicationDate,Summary,ItemDefaultUrl'}, quote_via=urllib.parse.quote, safe='$,')
    o = [{**{k: clean(x.get(k), 200) for k in ('Title', 'OverrideTitle', 'PublicationDate', 'ItemDefaultUrl')}, 'Summary': clean(x.get('Summary'), 420)} for x in get('https://www.who.int/api/news/diseaseoutbreaknews?' + q)['value']]
    if len(o) < 5: raise RuntimeError('too few outbreaks')
    return o

def last(name):
    for p in (name, os.path.join('old', name)):
        try: return json.load(open(p))
        except Exception: pass
    return {}

os.makedirs(OUT, exist_ok=True)
old = last('market.json'); ms = int(time.time() * 1000)
try: new = {'at': ms, 'from': 'Yahoo Finance', 'l': market()}
except Exception as e: print('market kept', e); new = old
if new: json.dump(new, open(os.path.join(OUT, 'market.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
old = last('events.json').get('s', {}); S = {}
for n, f in (('devpost', devpost), ('ctf', ctf), ('code', code), ('luma', luma)):
    try: S[n] = {'at': ms, 'l': f()}; print(n, len(S[n]['l']))
    except Exception as e:
        print(n, 'kept', repr(e)[:120])
        if n in old and ms - old[n].get('at', 0) < 7 * 864e5: S[n] = old[n]
if S: json.dump({'at': min(v['at'] for v in S.values()), 's': S}, open(os.path.join(OUT, 'events.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
# ---- Certificates, vouchers and deals. The list in learn.json is written by hand. Here every link is tried, so a dead one is marked in the app
import xml.etree.ElementTree as ET
SALE = re.compile(r"1-for-1|buy \d|\d% ?off|\bfree\b|\bsale\b|\bdeals?\b|promo|discount|voucher|cashback|clearance|warehouse|from \$|\$\d", re.I)
def deals():
    o = []
    for f, n in (('https://www.greatdeals.com.sg/feed', 'Great Deals Singapore'), ('https://www.sgcheapo.com/feed/', 'SGCheapo')):
        try:
            r = urllib.request.Request(f, headers={'User-Agent': 'Mozilla/5.0 (JedTemPad hobby project; github.com)'})
            with urllib.request.urlopen(r, timeout=30) as h: x = ET.fromstring(h.read(4_000_000))
        except Exception as e: print(n, repr(e)[:80]); continue
        for i in x.iter('item'):
            t = clean(i.findtext('title'), 140); d = parsedate_to_datetime(i.findtext('pubDate')); u = web(i.findtext('link'))
            if t and u and SALE.search(t) and (NOW - d).days < 14: o.append({'t': t, 'd': iso(d), 'u': u, 'f': n, 'i': pic(i)})
    if not o: raise RuntimeError('no deals')
    return sorted(o, key=lambda z: z['d'], reverse=True)[:20]
def learn():
    j = json.load(open('learn.json')); bad = []
    for u in sorted({x['u'] for k in ('certs', 'vouchers') for x in j[k]}):
        for i in range(2):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'}), timeout=25): break
            except urllib.error.HTTPError as e:
                if e.code in (404, 410) and i: bad.append(u)
            except Exception: pass   # a slow site is not a dead one
            time.sleep(1)
    print('dead links', bad); j['bad'] = bad; return j

# The picture that the feed itself offers with a story, for a small preview next to the link
def pic(i):
    for t in ('{http://search.yahoo.com/mrss/}thumbnail', '{http://search.yahoo.com/mrss/}content', 'enclosure'):
        for e in i.iter(t):
            u = e.get('url') or ''
            if u.startswith('https://') and not u.lower().split('?')[0].endswith(('.mp3', '.mp4', '.gif')): return u[:600]
    for h in (i.findtext('description') or '', i.findtext('{http://purl.org/rss/1.0/modules/content/}encoded') or ''):
        for u in re.findall(r'<img[^>]+src="(https://[^"]+)"', h):
            u = u.replace('&#038;', '&').replace('&amp;', '&')
            if not re.search(r's\.w\.org|emoji|pixel|gravatar|\.gif|\.svg|feedburner', u): return u[:600]
    return ''

# ---- Robotics news: titles, a short first part, and the link to the full story
BOT = re.compile(r'robot|humanoid|exoskeleton|prosthe|teleoperat|drone|quadruped|cobot|autonomous vehicle|self-driving|actuator|gripper|haptic', re.I)
def robots():
    o, seen = [], set()
    for f, n, all_ in (('https://spectrum.ieee.org/feeds/topic/robotics.rss', 'IEEE Spectrum', 1), ('https://news.mit.edu/topic/mitrobotics-rss.xml', 'MIT News', 1), ('https://robohub.org/feed/', 'Robohub', 1), ('https://www.sciencedaily.com/rss/computers_math/robotics.xml', 'ScienceDaily', 0), ('https://blogs.nvidia.com/blog/category/robotics/feed/', 'NVIDIA', 1), ('https://techxplore.com/rss-feed/robotics-news/', 'Tech Xplore', 1)):
        try:
            with urllib.request.urlopen(urllib.request.Request(f, headers={'User-Agent': 'Mozilla/5.0 (JedTemPad hobby project; github.com)'}), timeout=30) as h: x = ET.fromstring(h.read(8_000_000))
        except Exception as e: print(n, repr(e)[:80]); continue
        k = 0
        for i in x.iter('item'):
            t = clean(i.findtext('title'), 160); u = web(i.findtext('link')); b = clean(i.findtext('description'), 2000)
            try: d = parsedate_to_datetime(i.findtext('pubDate'))
            except Exception: continue
            if not t or not u or t.lower() in seen or (NOW - d).days > 45 or k >= 14 or not all_ and not BOT.search(t + ' ' + b[:400]): continue
            seen.add(t.lower()); k += 1; b = b if len(b) <= 260 else b[:260].rsplit(' ', 1)[0] + '…'
            o.append({'t': t, 'd': iso(d), 'u': u, 'f': n, 'x': b, 'i': pic(i)})
        print(n, k)
    if len(o) < 5: raise RuntimeError('too few robot stories')
    return sorted(o, key=lambda z: z['d'], reverse=True)[:45]

old = last('robots.json')
try: B = {'at': ms, 'l': robots()}
except Exception as e: print('robots kept', repr(e)[:120]); B = old
if B: json.dump(B, open(os.path.join(OUT, 'robots.json'), 'w'), ensure_ascii=False, separators=(',', ':'))

old = last('deals.json'); H = {}
for n, f in (('deals', deals), ('learn', learn)):
    try: H[n] = {'at': ms, 'l': f()}
    except Exception as e:
        print(n, 'kept', repr(e)[:120])
        if n in old: H[n] = old[n]
if H: json.dump(H, open(os.path.join(OUT, 'deals.json'), 'w'), ensure_ascii=False, separators=(',', ':'))

old = last('world.json'); G = {}
for n, f in (('who', who), ('war', wars)):
    try: G[n] = {'at': ms, 'l': f()}; print(n, len(G[n]['l']))
    except Exception as e:
        print(n, 'kept', repr(e)[:120])
        if n in old: G[n] = old[n]
if G: json.dump(G, open(os.path.join(OUT, 'world.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
