"""Missing animals in Singapore, for Jed TemPad. Run by GitHub, no key needed.
People post from the app to a public mailbox (ntfy.sh). This script collects the posts and keeps them in a waiting list.
Nothing is shown in the app until the owner of the project adds the label "show" to the issue that this script opens.
Posts go away after 30 days, when the owner closes the issue, or when the person who posted takes them down."""
import base64, hashlib, html, json, os, re, shutil, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

OLD, OUT = sys.argv[1], sys.argv[2]; T = int(time.time() * 1000); DAY = 864e5
BOX = os.environ.get('PETS_BOX', 'https://ntfy.sh/jedtempad-pets-sg-1'); REPO = os.environ.get('GITHUB_REPOSITORY', 'N30nova/jed-tempad'); OWNER = REPO.split('/')[0]
API = os.environ.get('PETS_API', 'https://api.github.com') + '/repos/' + REPO; SITE = 'https://%s.github.io/%s/' % (OWNER.lower(), REPO.split('/')[1]); TOK = os.environ.get('GH_TOKEN', '')
UA = {'User-Agent': 'Mozilla/5.0 (compatible; JedTemPad/1.0; +https://github.com/N30nova/jed-tempad)'}
def get(u, t=30, n=20_000_000):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r: return r.read(n)
def gh(m, p, d=None):
    r = urllib.request.Request(API + p, method=m, data=json.dumps(d).encode() if d is not None else None, headers={**UA, 'Authorization': 'Bearer ' + TOK, 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(r, timeout=30) as q: return json.loads(q.read() or b'null')
try: B = json.load(open(OLD + '/pets.json'))
except Exception: B = {}
show, wait, gone, news = B.get('show') or [], B.get('wait') or [], B.get('gone') or [], B.get('n') or []
os.makedirs(OUT + '/p', exist_ok=True)
photo = lambda i: os.path.join(OLD, 'p', i + '.jpg')
P = {}                                                   # new photos of this run

KIND = {'dog', 'cat', 'bird', 'rabbit', 'small', 'turtle', 'other'}; STATE = {'lost', 'found', 'seen'}
def text(s, n):
    """Plain text only: no tags, no links, no invisible characters"""
    s = re.sub(r'[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff<>`]', ' ', str(s if isinstance(s, (str, int)) else ''))
    return re.sub(r'\s+', ' ', re.sub(r'(?i)\b(?:https?://|www\.)\S+', '', s)).strip()[:n]
def tidy(j):
    d = j.get('d') if isinstance(j, dict) else None
    if not isinstance(d, dict) or d.get('st') not in STATE or d.get('k') not in KIND: return None
    if not re.fullmatch(r'[0-9a-f]{64}', str(j.get('h'))): return None
    x = {'st': d['st'], 'k': d['k'], 'n': text(d.get('n'), 30), 'l': text(d.get('l'), 240), 'w': text(d.get('w'), 60), 'd': str(d.get('d') or '')[:10], 'h': j['h']}
    if not re.fullmatch(r'20\d\d-[01]\d-[0-3]\d', x['d']): return None
    c = str(d.get('c') or '').strip()
    if re.fullmatch(r'[3689]\d{7}', re.sub(r'[ +-]|^\+?65(?=\d{8}$)', '', c)): x['c'] = re.sub(r'\D', '', c)[-8:]
    elif re.fullmatch(r'[\w.+-]{1,40}@[\w-]{1,40}(\.[\w-]{2,20}){1,3}', c): x['c'] = c
    elif c or x['st'] == 'lost': return None
    return x if x['w'] and len(x['l']) > 3 else None
def picture(s):
    try: b = base64.b64decode(s, validate=True)
    except Exception: return None
    return b if 500 < len(b) <= 40000 and b[:3] == b'\xff\xd8\xff' and b[-2:] == b'\xff\xd9' and b'Exif' not in b[:400] else None

# 1. New posts. A post comes in up to 16 pieces, because one message holds 4 KB
parts, ends = {}, []
try:
    for l in get(BOX + '/json?poll=1&since=12h').decode('utf-8', 'replace').splitlines():
        try: m = json.loads(l)
        except Exception: continue
        q = re.fullmatch(r'JTP1\|([a-z0-9]{10})\|(\d{1,2})\|(\d{1,2})\|(.{1,3800})', str(m.get('message', '')), re.S) if m.get('event') == 'message' else None
        if not q: continue
        if q[2] == '99': ends.append((q[1], q[4].strip())); continue
        i, n = int(q[2]), int(q[3])
        if 0 <= i < n <= 16: parts.setdefault((q[1], n), {}).setdefault(i, q[4])
except Exception as e: print('mailbox', repr(e)[:120])
known = {x['id'] for x in show + wait} | set(gone); new = 0
for (i, n), k in parts.items():
    if i in known or len(k) < n: continue
    if new >= 10 or len(wait) >= 40: print('too many posts at once, the rest waits'); break
    try: j = json.loads(''.join(k[a] for a in range(n)))
    except Exception: continue
    x = tidy(j)
    if not x: gone.append(i); continue
    f = picture(j.get('ph')) if j.get('ph') else None
    x.update({'id': i, 'at': T}); known.add(i); new += 1
    if f: P[i] = f; x['p'] = 1
    wait.append(x)

# 2. The owner decides. The issue holds no personal data: only the number of the post
def close(x, why):
    gone.append(x['id'])
    if x.get('is') and TOK:
        try: gh('PATCH', '/issues/%d' % x['is'], {'state': 'closed'}); print('closed', x['is'], why)
        except Exception as e: print('close', repr(e)[:80])
if TOK:
    for x in wait:
        if x.get('is'): continue
        try:
            if not B.get('lab'):
                try: gh('POST', '/labels', {'name': 'show', 'color': '1f9d63', 'description': 'Show this missing animal in the app'})
                except Exception: pass
                B['lab'] = 1
            x['is'] = gh('POST', '/issues', {'title': 'Missing animal to check: ' + x['id'], 'assignees': [OWNER], 'body': 'Somebody posted a missing animal in Jed TemPad. It is not shown yet.\n\n1. **Look at it:** %s#pet-%s\n2. **To show it,** add the label `show` to this issue.\n3. **To refuse it,** close this issue.\n\nCheck that the photo shows an animal and that the text is about a missing or found animal. Close this issue later to take the post down. It also goes away after 30 days.' % (SITE, x['id'])})['number']
        except Exception as e: print('issue', repr(e)[:120]); break
    for x in list(wait) + list(show):
        if not x.get('is'): continue
        try: q = gh('GET', '/issues/%d' % x['is'])
        except Exception as e: print('read', x['is'], repr(e)[:80]); continue
        L = wait if x in wait else show
        if q.get('state') == 'closed': L.remove(x); gone.append(x['id'])
        elif x in wait and any(l.get('name') == 'show' for l in q.get('labels', [])): wait.remove(x); x['ok'] = T; show.append(x)

# 3. Taken down by the person who posted, who alone has the key, or too old
for i, k in ends:
    for L in (show, wait):
        for x in [x for x in L if x['id'] == i and hashlib.sha256(k.encode()).hexdigest() == x['h']]: L.remove(x); close(x, 'by the poster')
for L, a in ((show, 'ok'), (wait, 'at')):
    for x in [x for x in L if T - x[a] > (30 if a == 'ok' else 10) * DAY]: L.remove(x); close(x, 'too old')

# 4. News: headlines about missing animals in Singapore, at most every three hours
PET = r'(?:cats?|dogs?|kittens?|pupp(?:y|ies)|pets?|parrots?|cockatoos?|birds?|rabbits?|hamsters?|tortoises?|corgi|poodle|shih tzu|husky|golden retriever|bengal)'
HEAD = re.compile(r'(?i)\b%s\b.{0,70}\b(?:missing|lost|escape[sd]?|stolen|ran away|reunited|disappear\w*)\b|\b(?:missing|lost|escaped|stolen|search for|looking for)\b.{0,50}\b%s\b' % (PET, PET))
clean = lambda s, n: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', '', html.unescape(str(s or ''))))).strip()[:n]
web = lambda u: u if re.fullmatch(r'https://[A-Za-z0-9.-]+/[^\s"<>]*', str(u)) and len(u) < 400 else ''
at = B.get('na', 0)
if T - at > 3 * 36e5:
    N = {x['u']: x for x in news if 'google.com' not in x['u']}; ok = 0
    if not N:
        # The first stories, found by hand on 30 December 2026. Later ones come from the sources below
        for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pets-first.json'))): N[x['u']] = x
    try:
        for u, d in re.findall(r'<loc>(https://mothership\.sg/20\d\d/\d\d/[a-z0-9-]+)/?</loc>\s*<lastmod>([^<]*)', get('https://mothership.sg/feed/').decode('utf-8', 'replace')):
            if u in N or not HEAD.search(u.split('/')[-1].replace('-', ' ')): continue
            time.sleep(1); m = re.search(r'<meta[^>]+og:title"[^>]+content="([^"]+)', get(u, n=400_000).decode('utf-8', 'replace'))
            if m: N[u] = {'t': clean(m[1], 200), 'u': u, 'd': int(datetime.fromisoformat(d.replace('Z', '+00:00')).timestamp() * 1000), 's': 'Mothership'}
        ok = 1
    except Exception as e: print('news Mothership', repr(e)[:80])
    for u, s in (('https://www.stomp.sg/googlenews.xml', 'Stomp'), ('https://www.channelnewsasia.com/api/v1/sitemap-news-feed', 'CNA')):
        try:
            for m in re.findall(r'<url>(.*?)</url>', get(u).decode('utf-8', 'replace'), re.S):
                a, t, d = re.search(r'<loc>([^<]+)', m), re.search(r'<news:title>(.*?)</news:title>', m, re.S), re.search(r'<news:publication_date>([^<]+)', m)
                t = clean(re.sub(r'^<!\[CDATA\[|\]\]>$', '', t[1].strip()), 200) if t else ''
                if a and d and HEAD.search(t) and web(a[1].strip()): N[a[1].strip()] = {'t': t, 'u': a[1].strip(), 'd': int(datetime.fromisoformat(d[1].strip().replace('Z', '+00:00')).timestamp() * 1000), 's': s}
            ok = 1
        except Exception as e: print('news', s, repr(e)[:80])
    news = sorted((x for x in N.values() if T - x['d'] < 300 * DAY), key=lambda x: -x['d'])[:9]
    news.append({'t': 'Search for more news about missing pets in Singapore', 'u': 'https://www.google.com/search?tbm=nws&q=missing+cat+OR+dog+OR+pet+Singapore', 's': 'Google News'})
    if ok: at = T

for x in show + wait:
    if x.get('p'):
        if x['id'] in P: open(OUT + '/p/%s.jpg' % x['id'], 'wb').write(P[x['id']])
        elif os.path.exists(photo(x['id'])): shutil.copy(photo(x['id']), OUT + '/p/%s.jpg' % x['id'])
        else: x.pop('p')
json.dump({'at': T, 'n': news, 'na': at, 'show': sorted(show, key=lambda x: -x['ok']), 'wait': wait, 'gone': gone[-400:], 'lab': B.get('lab', 0)}, open(OUT + '/pets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('news', len(news), 'shown', len(show), 'waiting', len(wait), 'new', new)
