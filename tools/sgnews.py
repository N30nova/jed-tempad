"""Collects Singapore headlines for Jed TemPad: The Straits Times, Mothership and Stomp, which a web page cannot read directly,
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
def stomp():
    o = []
    for m in re.findall(r'<url>(.*?)</url>', get('https://www.stomp.sg/googlenews.xml'), re.S):
        g = lambda k: (re.search(r'<%s>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</%s>' % (k, k), m, re.S) or [0, ''])[1]
        x = {'s': 'stomp', 't': clean(g('news:title'), 220), 'p': clean(g('image:caption'), 400), 'u': web(g('loc')), 'i': web(g('image:loc')), 'd': when(g('news:publication_date'))}
        if x['t'] and x['d'] and '/singapore-seen/' in x['u']: o.append(x)
    return sorted(o, key=lambda x: -x['d'])[:10]
def mothership():
    # Its list has only addresses, so each new story is opened once for its headline and then remembered
    N = {x['u']: x for x in OLD if x['s'] == 'ms'}; seen = 0
    for m in re.findall(r'<url>(.*?)</url>', get('https://mothership.sg/feed/'), re.S):
        u = re.search(r'<loc>\s*(https://mothership\.sg/20\d\d/\d\d/[a-z0-9-]+)/?\s*</loc>', m); d = re.search(r'<lastmod>([^<]+)', m); im = re.search(r'<image:loc>([^<]+)', m)
        if not u or not d: continue
        seen += 1; u = u[1] + '/'
        if u in N: continue
        time.sleep(1)
        try: s = get(u, 400_000)
        except Exception as e: print('mothership page', repr(e)[:60]); continue
        def og(k): q = re.search(r'<meta[^>]+(?:property|name)="og:%s"[^>]+content="([^"]*)"' % k, s) or re.search(r'<meta[^>]+content="([^"]*)"[^>]+(?:property|name)="og:%s"' % k, s); return q[1] if q else ''
        t = re.sub(r'\s*[-|]\s*Mothership(\.SG)?\b.*$', '', clean(og('title'), 220))
        if t: N[u] = {'s': 'ms', 't': t, 'p': clean(og('description'), 400), 'u': u, 'i': web(im[1] if im else og('image')), 'd': when(d[1]) or T}
    if not seen: raise RuntimeError('no list')
    return sorted(N.values(), key=lambda x: -x['d'])[:20]
L = []
for k, f in (('st', lambda: rss('https://www.straitstimes.com/news/singapore/rss.xml', 'st', 16)), ('cna', lambda: rss('https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=10416', 'cna', 12)),
             ('bt', lambda: rss('https://www.businesstimes.com.sg/rss/singapore', 'bt', 12)), ('stomp', stomp), ('ms', mothership)):
    try: l = f(); print(k, len(l))
    except Exception as e: l = []; print(k, 'kept', repr(e)[:100])
    L += l or [x for x in OLD if x['s'] == k]
L = sorted((x for x in L if T - x['d'] < 96 * HOUR and x['d'] < T + HOUR), key=lambda x: -x['d'])
if L: os.makedirs(OUT, exist_ok=True); json.dump({'at': T, 'l': L}, open(os.path.join(OUT, 'sg.json'), 'w'), ensure_ascii=False, separators=(',', ':')); print('headlines', len(L))
