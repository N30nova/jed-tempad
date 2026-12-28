"""Copies TOTO and 4D results from the public result pages of Singapore Pools into draws.json. Run by GitHub after each draw, no keys needed.
Only new draws are read, one page a second. Results are facts for looking back: past draws say nothing about the next one."""
import base64, datetime, json, re, sys, time, urllib.request
BASE = 'https://www.singaporepools.com.sg/'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'draws.json'
MOST = int(sys.argv[2]) if len(sys.argv) > 2 else 25

def get(u):
    with urllib.request.urlopen(urllib.request.Request(BASE + u, headers={'User-Agent': 'JedTemPad (personal project, github.com/n30nova/jed-tempad)'}), timeout=40) as r:
        return r.read(3_000_000).decode('utf-8', 'replace')

def day(h):
    m = re.search(r"drawDate'>\s*\w{3}, (\d{1,2} \w{3} \d{4})", h)
    return datetime.datetime.strptime(m[1], '%d %b %Y').strftime('%Y%m%d') if m else None

def toto(h):
    w = [int(re.search(r"class='win%d'>\s*(\d+)" % i, h)[1]) for i in range(1, 7)] + [int(re.search(r"class='additional'>\s*(\d+)", h)[1])]
    assert len(set(w)) == 7 and all(0 < x < 50 for x in w), w
    return w

def fourd(h):
    top = [re.search(r"class='td%sPrize'>\s*(\d{4})\b" % k, h)[1] for k in ('First', 'Second', 'Third')]
    rest = [re.findall(r'<td>\s*(\d{4})\s*</td>', re.search(r"tbody%sPrizes'>(.*?)</tbody>" % k, h, re.S)[1]) for k in ('Starter', 'Consolation')]
    assert len(rest[0]) == 10 and len(rest[1]) == 10, rest
    return ''.join(top + rest[0] + rest[1])

try: D = json.load(open(OUT))
except Exception: D = {}
new = 0; left = MOST
for k, name, page, read in (('t', 'toto', 'sr/Pages/toto_results', toto), ('f', 'fourd', 'Pages/4d_results', fourd)):
    have = {x[0]: x for x in D.get(k, [])}
    ids = [int(x) for x in re.findall(r"<option[^>]*\bvalue='(\d+)'", get('DataFileArchive/Lottery/Output/%s_result_draw_list_en.html' % name))]
    assert ids, 'no list'
    miss = 0
    for n in sorted(set(ids) - set(have), reverse=True):
        if left <= 0 or miss > 3: break
        left -= 1; time.sleep(1)
        try:
            h = get('en/product/%s.aspx?sppl=%s' % (page, base64.b64encode(b'DrawNumber=%d' % n).decode()))
            i = [m.start() for m in re.finditer(r"class='drawDate'", h)]; j = [q for q in i if re.search(r'Draw No\. %d\b' % n, h[q:q + 700])]
            assert j, 'draw %d not on its page' % n
            h = h[j[0] - 5:][:14000]; have[n] = [n, int(day(h)), read(h)]; new += 1; miss = 0
        except Exception as e: miss += 1; print(name, n, repr(e)[:120])
        if new % 50 == 0 and new: json.dump({**D, k: sorted(have.values(), reverse=True)}, open(OUT, 'w'), separators=(',', ':'))
    D[k] = sorted(have.values(), reverse=True)[:520]
if new:
    D['at'] = int(time.time() * 1000); D['source'] = 'Singapore Pools, singaporepools.com.sg'
    json.dump(D, open(OUT, 'w'), separators=(',', ':'))
print(new, 'new draws', len(D['t']), len(D['f']))
