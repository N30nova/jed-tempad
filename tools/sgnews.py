"""Collects Singapore headlines for Jed TemPad: The Straits Times, Mothership, Stomp and The Independent, which a web page cannot read directly,
and a second copy of CNA and Business Times. Only the headline, the short summary that the site itself gives,
the picture address and the link. Never the article. A source that fails keeps its last good part."""
import json, os, re, sys, time, html, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime

OUT = sys.argv[1]; T = int(time.time() * 1000); HOUR = 36e5
UA = {'User-Agent': 'Mozilla/5.0 (compatible; JedTemPad/1.0; +https://github.com/N30nova/jed-tempad)'}
try: OLD = [x for x in json.load(open('old/sg.json'))['l'] if isinstance(x, dict) and x.get('u') and x.get('t')]
except Exception: OLD = []
def get(u, n=3_000_000):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r: return r.read(n).decode('utf-8', 'replace')
def clean(s, n): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', html.unescape(str(s or ''))))).strip()[:n]
def web(u): u = html.unescape(str(u or '')).strip(); return u if re.fullmatch(r'https://[A-Za-z0-9.-]+(/[^\s"<>]*)?', u) and len(u) < 600 else ''
def when(s):
    try: return int(datetime.fromisoformat(s.strip().replace('Z', '+00:00')).timestamp() * 1000)
    except Exception: pass
    try: return int(parsedate_to_datetime(s).timestamp() * 1000)
    except Exception: return 0
def rss(u, s, n):
    o = []
    for i in ET.fromstring(get(u)).iter('item'):
        im = next((c.get('url') for c in i if c.tag.endswith(('thumbnail', '}content', 'enclosure')) and c.get('url')), '')
        x = {'s': s, 't': clean(i.findtext('title'), 220), 'p': clean(i.findtext('description'), 500), 'u': web(i.findtext('link')), 'i': web(im), 'd': when(i.findtext('pubDate') or '')}
        if x['t'] and x['u'] and x['d']: o.append(x)
    return sorted(o, key=lambda x: -x['d'])[:n]
def stomp(): return [x for x in rss('https://www.stomp.sg/rss.xml', 'stomp', 100) if re.search(r'/(singapore-seen|community-voices|in-a-nutshell)/', x['u'])][:30]
def mothership():
    # The front page has every new story with its headline, picture and time. The feed of the site lists only ten and runs a day behind
    N = {}; fb = {x['u']: x for x in OLD if x['s'] == 'ms'}; new = 0
    for a in re.findall(r'<article.*?</article>', get('https://mothership.sg/'), re.S):
        u = re.search(r'href="(https://mothership\.sg/20\d\d/\d\d/[a-z0-9-]+/)"', a); t = re.search(r'<h2.*?<a[^>]*>(.*?)</a>', a, re.S)
        d = re.search(r'meta-time[^>]*>\s*([A-Z][a-z]+ \d\d?, 20\d\d, \d\d?:\d\d [AP]M)', a); im = re.search(r'<img[^>]+src="([^"]+)"', a)
        if not (u and t and d): continue
        at = int(datetime.strptime(d[1] + ' +0800', '%B %d, %Y, %I:%M %p %z').timestamp() * 1000)
        N[u[1]] = {'s': 'ms', 't': clean(t[1], 220), 'p': fb.get(u[1], {}).get('p', ''), 'u': u[1], 'i': web(im[1] if im else ''), 'd': at}
    if not N: raise RuntimeError('no list')
    # The one-line summary stands only on the page of the story. Each is opened once, a few at a time, and then remembered
    for x in sorted(N.values(), key=lambda x: -x['d']):
        if x['p'] or x['u'] in fb or new >= 10: continue
        new += 1; time.sleep(1)
        try: q = re.search(r'property="og:description" content="([^"]*)"', get(x['u'], 200_000)); x['p'] = clean(q[1], 400) if q else ''
        except Exception as e: print('mothership page', repr(e)[:60])
    for u, x in fb.items(): N.setdefault(u, x)
    return sorted(N.values(), key=lambda x: -x['d'])[:45]
L = []
for k, f in (('st', lambda: rss('https://www.straitstimes.com/news/singapore/rss.xml', 'st', 40)), ('cna', lambda: rss('https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=10416', 'cna', 30)),
             ('bt', lambda: rss('https://www.businesstimes.com.sg/rss/singapore', 'bt', 25)), ('stomp', stomp), ('ms', mothership),
             ('ind', lambda: rss('https://theindependent.sg/feed/', 'ind', 20))):
    try: l = f(); print(k, len(l))
    except Exception as e: l = []; print(k, 'kept', repr(e)[:100])
    L += l or [x for x in OLD if x['s'] == k]
L = sorted((x for x in L if T - x['d'] < 96 * HOUR and x['d'] < T + HOUR), key=lambda x: -x['d'])
if L: os.makedirs(OUT, exist_ok=True); json.dump({'at': T, 'l': L}, open(os.path.join(OUT, 'sg.json'), 'w'), ensure_ascii=False, separators=(',', ':')); print('headlines', len(L))
