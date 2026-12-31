#!/usr/bin/env python3
"""Aircraft library for Jed TemPad. Runs on GitHub, once a day, without anybody.
Reads Wikipedia (CC BY-SA 4.0) and the open aircraft register of tar1090-db / Mictronics, and writes small files for the app.
Nothing is made up: a value that the source does not give stays empty. If a source fails, the last good copy stays."""
import collections, copy, gzip, html as H, json, os, re, sys, time, urllib.parse as P, urllib.request as U, xml.etree.ElementTree as ET, email.utils, datetime as D
import mwparserfromhell as M
from lxml import html as LX
OUT, OLD = sys.argv[1], sys.argv[2]
UA = {'User-Agent': 'JedTemPad/1.0 (hobby project; https://github.com/N30nova/jed-tempad)', 'Accept-Encoding': 'gzip'}
T0 = time.time(); NOW = D.datetime.now(D.timezone.utc); TODAY = NOW.strftime('%Y-%m-%d')
API = 'https://en.wikipedia.org/w/api.php'
def old(f, d=None):
    try: return json.load(open(f'{OLD}/{f}.json', encoding='utf-8'))
    except Exception: return d
def put(f, o):
    os.makedirs(OUT, exist_ok=True); json.dump(o, open(f'{OUT}/{f}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
def get(u, t=90, n=4):
    for i in range(n):
        try:
            r = U.urlopen(U.Request(u, headers=UA), timeout=t); b = r.read(); return gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b
        except Exception as e:
            if i == n - 1: raise
            time.sleep(5 * (i + 1) * (4 if '429' in str(e) else 1))
def wiki(**k):
    k = {'format': 'json', 'formatversion': 2, 'maxlag': 5, **k}; r = json.loads(get(API + '?' + P.urlencode(k))); time.sleep(.25); return r
sp = lambda s: re.sub(r'\s+', ' ', H.unescape(s or '')).strip()

# ---- Tables of a page
def cells(tb):
    G = {}; R = 0
    for tr in tb.xpath('./tbody/tr|./thead/tr|./tr'):
        c = 0
        for td in tr.xpath('./td|./th'):
            while (R, c) in G: c += 1
            n = lambda a, m: max(1, min(int(re.sub(r'\D', '', td.get(a) or '1') or 1), m)); rs, cs = n('rowspan', 200), n('colspan', 30)
            for i in range(rs):
                for j in range(cs): G[(R + i, c + j)] = (td, j > 0, i > 0)
            c += cs
        R += 1
    return G, R
def txt(td):
    td = copy.deepcopy(td)
    for x in td.xpath('.//sup|.//style|.//script|.//*[contains(@class,"reference")]|.//*[contains(@style,"display:none")]'):
        x.tail, t = None, x.tail; p = x.getparent()
        if p is None: continue
        q = x.getprevious(); p.remove(x)
        if t:
            if q is not None: q.tail = (q.tail or '') + t
            else: p.text = (p.text or '') + t
    for x in td.xpath('.//br|.//li|.//hr|.//p|.//div'): x.tail = ' ' + (x.tail or '')
    return sp(td.text_content())
def links(e):
    o = []
    for a in e.xpath('.//a[starts-with(@href,"/wiki/")]'):
        t = P.unquote(a.get('href')[6:]).split('#')[0].replace('_', ' ')
        if ':' not in t or re.match(r'^(HAL|IAI|TAI|CASC)', t): o.append(t)
    return o
NOTAIR = re.compile(r'missile|munition|\bbombs?\b|\bradars?\b|weapon|gun\b|\bsam\b|manpads|(?<!aerial )(?<!air )vehicle|warship|\bships?\b|vessel|submarine|insignia|rank|squadron|commander|chief|base\b|\btanks?\b|artillery|engine|rifle|satellite|small arms', re.I)
OLDH = re.compile(r'retired|former|histor|previous|past|decommission|withdrawn|no longer', re.I)
def num(t):
    """How many: active, on order, and whether the source itself is unsure."""
    t = t.replace(',', ''); est = bool(re.search(r'~|≈|\best|approx|circa|\bc\.|\?|about|\+$', t, re.I)); od = 0
    t = re.sub(r'\(\s*\+\s*(\d+)\s*\)', r'(\1 on order)', t)
    for m in re.finditer(r'\+? ?(\d+)[^\d()]{0,18}(?:on order|ordered|to be delivered|planned|pending)', t, re.I): od += int(m.group(1))
    u = re.sub(r'\([^)]*(?:order|planned|deliver|pending)[^)]*\)|\+? ?\d+[^\d()]{0,18}(?:on order|ordered|to be delivered|planned|pending)', ' ', t, flags=re.I)
    u = re.sub(r'\([^)]*\)', ' ', u); v = [int(x) for x in re.findall(r'\d+', u)]
    # A cell with one number for each version, and nothing else, is added up. A year is not a number of aircraft
    a = sum(v) if v and re.fullmatch(r'[\d\s~+≈]+', u) else v[0] if v else None
    return (None if a is None or a > 9000 or 1935 <= a <= 2045 else a), od, est
def said(t):
    """Numbers that only stand in the remarks, such as: 70 MiG-29A and 15 MiG-29SMT in service as of 2022."""
    m = re.search(r'([^.]{2,200}?) in service', t)
    if not m: return None
    v = [int(x) for x in re.findall(r'(?<![\w.-])(\d{1,4})(?= [A-Z][\w/-]*)', m.group(1)) if int(x) < 1900]; return sum(v) if v else None
def tables(src, page=''):
    """Rows [link, name, variant, active, order, unsure, role, origin, note, section, retired]"""
    doc = LX.fromstring(src); rows = []; head = ['', '', '']
    for e in doc.iter():
        if e.tag in ('h2', 'h3', 'h4'):
            i = int(e.tag[1]) - 2; head[i] = sp(e.text_content()); head[i + 1:] = [''] * (2 - i); continue
        if e.tag == 'li' and OLDH.search(' '.join(head)) and re.search(r'aircraft|helicopter|fleet|inventory|equipment|retired', ' '.join(head), re.I) and not NOTAIR.search(' '.join(head)):
            l = links(e)
            if l and len(txt(e)) < 300: rows.append([l[0], txt(e)[:90], '', None, 0, 0, '', '', '', head[1] or head[0], 1])
            continue
        if e.tag != 'table' or 'wikitable' not in (e.get('class') or ''): continue
        G, R = cells(e)
        if not G: continue
        C = max(c for _, c in G) + 1; hd = None
        for r in range(min(3, R)):
            t = [txt(G[(r, c)][0]).lower() if (r, c) in G else '' for c in range(C)]
            if sum(1 for x in t if re.search(r'origin|variant|version|in service|role|inventory|quantity|active|notes|type|manufacturer', x)) >= 2: hd = (r, t); break
        cap = ' '.join(head) + ' ' + ' '.join(txt(c) for c in e.xpath('./caption'))
        if not hd or C < 3: continue
        f = lambda rx, no=None: next((i for i, x in enumerate(hd[1]) if re.search(rx, x) and not (no and re.search(no, x))), -1)
        a = f(r'^(aircraft|model|name|designation|helicopter|uav|type of aircraft|system|platform|equipment)', r'model year'); a = a if a >= 0 else f(r'aircraft|type'); a = max(a, 0)
        n = f(r'^total(?! built)'); n = n if n >= 0 else f(r'in service|in-service|active|inventory|quantity|number|total|amount|qty|operational|in use|strength', r'introduc|year|date|produced'); v = f(r'variant|version|subtype'); o = f(r'origin|country|manufacturer'); k = f(r'role|type|class|purpose|mission', r'^type of aircraft'); k = -1 if k == a else k; z = f(r'note|comment|remark|detail|status')
        gone = bool(OLDH.search(cap)); sec = ''
        for r in range(hd[0] + 1, R):
            if (r, a) not in G: continue
            row = [G.get((r, c)) for c in range(C)]; first = row[0] and row[0][0]
            if first is not None and all(x and x[0] is first for x in row): sec = txt(first)[:60]; continue
            c0 = row[a][0]; nm = txt(c0)[:80]
            if not nm: continue
            g = lambda i, q=70: txt(row[i][0])[:q] if i >= 0 and row[i] is not None else ''
            if NOTAIR.search(sec) or (NOTAIR.search(' '.join(head[1:])) and not re.search(r'aircraft|helicopter|aviation', ' '.join(head[1:]), re.I)): continue
            q = g(n, 120); act, od, est = num(q); nt = g(z, 260); nt = '' if nt.lower() == 'active' else nt
            if n < 0:
                act, est = said(nt), True
                if act is None and not re.search(r'current|active|inventory|in service|present', cap + ' ' + page + ' ' + ' '.join(hd[1]), re.I) and not gone: continue
            if n >= 0 and row[n] is not None and row[n][2]:
                # One number for several rows: it counts once, in the first of them
                act, od, nt = None, 0, 'Included in the number above. ' + nt
            elif not od:
                m = re.search(r'(\d+)(?: more| additional| further)?(?: [A-Z][\w-]+){0,2} (?:are |were |is )?(?:on order|ordered)\b', nt); od = int(m.group(1)) if m and int(m.group(1)) < 900 and re.search('on order', m.group()) else 0
            if re.match(r'(all )?on order\b', nt, re.I) and act: od, act = od or act, 0
            if re.search(r'develop|future|planned|prototype|proposed', sec or head[1], re.I): od, act, nt = od or act or 0, 0, 'In development or planned. ' + nt
            l = links(c0) or ([] if v < 0 or row[v] is None else links(row[v][0]))
            rows.append([l[0] if l else '', nm, g(v), act, od, 1 if est else 0, g(k), re.sub(r' ?/ ?', ' / ', g(o, 50)), nt[:200], sec or head[1] or head[0], 1 if gone or OLDH.search(sec) else 0])
    return rows

# ---- One aircraft article
def clean(x, n=600):
    x = re.sub(r'<!--.*?-->', '', x, flags=re.S); x = re.sub(r'<ref[^>/]*/>|<ref.*?</ref>', '', x, flags=re.S | re.I)
    x = re.sub(r'\{\{(?:nowrap|nobr|lang\|[a-z-]+|small|avoid wrap|plainlist|ubl|unbulleted list|hlist|flatlist)\|', '{{X|', x, flags=re.I)
    x = re.sub(r'\{\{(?:start date and age|start date|end date|dts|date)\|([^{}]*)\}\}', lambda m: '-'.join(p for p in m.group(1).split('|') if re.fullmatch(r'\d+', p))[:10], x, flags=re.I)
    x = re.sub(r'\{\{(?:convert|cvt)\|([^{}|]*)\|(?:(to|-|–|and|by|x)\|([^{}|]*)\|)?([^{}|]*)[^{}]*\}\}', lambda m: (m.group(1) + (f' {m.group(2)} {m.group(3)}' if m.group(2) else '') + ' ' + m.group(4)).replace('kn', 'knots' if m.group(4) == 'kn' else 'kn'), x, flags=re.I)
    x = re.sub(r'\{\{X\|((?:[^{}]|\{\{[^{}]*\}\})*)\}\}', lambda m: '; '.join(q for q in re.split(r'\|(?![^\[]*\]\])', m.group(1)) if '=' not in q), x)
    x = re.sub(r"\[\[(?:File|Image):(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", '', x, flags=re.I); x = re.sub(r'<br ?/?>|\n\*+', '; ', x)
    try: x = M.parse(x).strip_code(keep_template_params=False)
    except Exception: x = re.sub(r'\{\{.*?\}\}|\[\[|\]\]', '', x)
    x = re.sub(r"'{2,}|<[^>]+>|\(\s*[;,]?\s*\)", '', x); x = re.sub(r'\s+([,.;])', r'\1', sp(x)).strip(' ;,')
    if len(x) <= n: return x
    x = x[:n]; i = x.rfind('. '); return x[:i + 1] if i > n * .4 else x.rsplit(' ', 1)[0] + '…'
def temp(w, names):
    """The first of these templates. Only the template itself is parsed, because whole articles take long."""
    for m in re.finditer(r'\{\{\s*([^|{}\n<]+?)\s*(?:<!--.*?-->\s*)?(?=[|\n}])', w):
        if m.group(1).lower().replace('_', ' ') not in names: continue
        d, i = 0, m.start()
        while i < len(w):
            if w.startswith('{{', i): d += 1; i += 2
            elif w.startswith('}}', i):
                d -= 1; i += 2
                if not d: break
            else: i += 1
        x = re.sub(r'<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->', '', w[m.start():i], flags=re.S | re.I)
        t = M.parse(x).filter_templates(recursive=False)
        if t: return {sp(str(p.name)).lower(): str(p.value) for p in t[0].params}
    return {}
F = lambda s: (lambda m: float(m.group().replace(',', '')) if m else None)(re.search(r'\d[\d,]*(?:\.\d+)?', re.sub(r'<ref.*', '', s or '', flags=re.S)))
UN = {'m': 1, 'ft': .3048, 'in': .0254, 'cm': .01, 'km': 1, 'mi': 1.609344, 'nmi': 1.852, 'kg': 1, 'lb': .45359237, 'kmh': 1, 'mph': 1.609344, 'kts': 1.852, 'sqm': 1, 'sqft': .092903, 'ms': 1, 'ftmin': .00508, 'kn': 1, 'lbf': .00444822, 'kgf': .00980665, 'kw': 1, 'hp': .745699872, 'shp': .745699872, 'ps': .73549875, 'l': 1, 'usgal': 3.785}
def val(s, base, units, dig=1):
    for u in units:
        v = F(s.get(f'{base} {u}'))
        if v is not None:
            v *= UN[u]
            if u == 'ft': v += (F(s.get(f'{base} in')) or 0) * .0254
            return round(v, dig) if dig else round(v)
def load(h):
    """The heaviest load that the text names, in kg."""
    v = [float(a.replace(',', '')) * (.45359237 if u.startswith('l') else 1) for a, u in re.findall(r'(\d[\d,]{2,}(?:\.\d+)?)\s*(?:\|\s*)?(kg|lb)', re.sub(r'<ref.*?(?:/>|</ref>)', '', h, flags=re.S))]
    return round(max(v)) if v else None
CAT = [('uav', r'unmanned|\buav\b|\bucav\b|drone|loitering|remotely piloted|\buas\b'), ('heli', r'helicopter|rotorcraft|tiltrotor|gyrocopter|compound'), ('aew', r'early.warning|aew|awacs|airborne radar'), ('ew', r'electronic.warfare|electronic.attack|jamming|\becm\b|signals intelligence|\bsigint\b|\belint\b'), ('mpa', r'maritime patrol|anti-submarine|maritime surveillance|patrol aircraft'), ('tanker', r'tanker|refuel'), ('bomber', r'bomber(?!.*fighter)|strategic bomb'), ('attack', r'ground.attack|attack aircraft|close.air|counter.insurgency|light attack|gunship|strike aircraft|ground-attack'), ('intercept', r'interceptor'), ('multi', r'multi-?role|strike fighter|fighter-bomber|swing-?role|omnirole'), ('fighter', r'fighter|air superiority|pursuit'), ('recon', r'reconnaissance|surveillance|spy|observation|\bisr\b|\bistar\b'), ('trainer', r'trainer|training'), ('biz', r'business|corporate|private jet'), ('water', r'amphib|flying boat|seaplane|firefight|water bomber|air tanker'), ('cargo', r'freighter|cargo|airlift|transport|utility'), ('pax', r'airliner|passenger|commuter|regional jet'), ('light', r'light aircraft|general aviation|homebuilt|kit|cabin monoplane|sport|aerobatic|glider|sailplane|agricultural|touring')]
def category(s, ty):
    s = (s + '  ').lower(); a = [c for c, r in CAT if re.search(r, s)]
    if 'airliner' in s and not re.search('military|convert', s): a = ['pax'] + [x for x in a if x != 'pax']
    return a
def paras(tx, rx, n, no=None):
    o = []
    for p in re.split(r'\n\s*\n|\n', tx):
        if p[:1] in '=|{!*;:[<#' or len(p) < 60 or not re.search(rx, p, re.I): continue
        for s in re.split(r'(?<=[a-z\d)”"]\.) (?=[A-Z"“])', clean(p, 4000)):
            if re.search(rx, s, re.I) and 40 < len(s) < 420 and not (no and re.search(no, s, re.I)) and s not in o: o.append(s)
            if len(o) >= n: return o
    return o
SECT = lambda t, rx: (lambda m: t[m.end():(re.search(r'\n==[^=]', t[m.end():]) or re.search(r'$', t[m.end():])).start() + m.end()] if m else '')(re.search(r'\n==\s*(?:' + rx + r')[^=\n]*==\s*\n', t, re.I))
def article(title, t):
    if not re.search(r'\{\{\s*(?:infobox aircraft(?: begin| type)?|aircraft specs)\s*(?:<!--|[|\n}])', t, re.I) or re.search(r'Flight \d+$|accident|crash|hijack|shootdown', title) or title in SEEDS: return None
    w = t; b = temp(w, {'infobox aircraft', 'infobox aircraft type'})
    if not b: b = {**temp(w, {'infobox aircraft begin'}), **temp(w, {'infobox aircraft type'})}
    b = {k: v for k, v in b.items()}; s = temp(w, {'aircraft specs', 'aircraft specifications'}); g = lambda *k: next((clean(b[x], 160) for x in k if b.get(x) and clean(b[x], 160)), '')
    lead = re.split(r'\n==[^=]', t)[0]; lead = re.sub(r'^.*?(?=\n[^\n{|}<!\[]*\'\'\')', '', lead, flags=re.S); lead = '\n'.join(l for l in lead.split('\n') if l[:1] not in '{|}[<!*:' or l[:3] in ("'''", '[[T')); ty = g('aircraft_type', 'type', 'role')
    short = re.search(r'\{\{short description\|([^}|]*)', t, re.I); short = sp(short.group(1)) if short else ''
    c = category(ty, short) or category(short, '') or category(clean(lead, 300), ''); y = lambda x: (lambda m: int(m.group()) if m else None)(re.search(r'\b(19\d\d|20\d\d)\b', x or ''))
    r = {'t': title, 'n': g('name') or title, 'ty': ty or short, 'c': c[:3], 'mk': g('manufacturer'), 'og': g('national_origin', 'origin'), 'ds': g('designer'), 'ff': g('first_flight'), 'in': g('introduction', 'introduced'), 're': g('retired'), 'st': g('status'), 'pu': g('primary_user'), 'mu': g('more_users'), 'pr': g('produced', 'production'), 'nb': g('number_built'), 'df': g('developed_from'), 'uc': g('unit cost', 'unit_cost', 'program_cost'), 'x': clean(lead, 700)}
    r['iy'] = y(r['in']); r['fy'] = y(r['ff']); im = re.sub(r'^\s*(?:\[\[)?(?:File|Image):', '', re.sub(r'<!--.*?-->', '', b.get('image', '')), flags=re.I).strip().split('|')[0].split('\n')[0].strip(' []'); r['im'] = im if re.search(r'\.(jpe?g|png|svg|webp|tiff?|gif)$', im, re.I) else ''
    q = {'cr': clean(s.get('crew', ''), 60), 'cp': clean(s.get('capacity', ''), 90), 'le': val(s, 'length', ['m', 'ft']), 'sp': val(s, 'span', ['m', 'ft']) or val(s, 'upper span', ['m', 'ft']) or None, 'ro': val(s, 'rot dia', ['m', 'ft']), 'he': val(s, 'height', ['m', 'ft']), 'wa': val(s, 'wing area', ['sqm', 'sqft']), 'ew': val(s, 'empty weight', ['kg', 'lb'], 0), 'gw': val(s, 'gross weight', ['kg', 'lb'], 0), 'mw': val(s, 'max takeoff weight', ['kg', 'lb'], 0), 'vm': val(s, 'max speed', ['kmh', 'mph', 'kts'], 0), 'ma': F(s.get('max speed mach')), 'vc': val(s, 'cruise speed', ['kmh', 'mph', 'kts'], 0), 'ra': val(s, 'range', ['km', 'mi', 'nmi'], 0), 'cb': val(s, 'combat range', ['km', 'mi', 'nmi'], 0), 'fe': val(s, 'ferry range', ['km', 'mi', 'nmi'], 0), 'ce': val(s, 'ceiling', ['m', 'ft'], 0), 'cl': val(s, 'climb rate', ['ms', 'ftmin']), 'en': clean(s.get('endurance', ''), 60), 'e1n': F(s.get('eng1 number')), 'e1': clean(s.get('eng1 name', ''), 80), 'e1t': clean(s.get('eng1 type', ''), 70), 'e1k': val(s, 'eng1', ['kn', 'lbf', 'kgf']), 'e1p': val(s, 'eng1', ['kw', 'hp', 'shp', 'ps'], 0), 'ab': val(s, 'eng1', ['kn-ab', 'lbf-ab']) if False else None, 'tw': F(s.get('thrust/weight')), 'hp': clean(s.get('hardpoints', ''), 90), 'pl': load(s.get('hardpoint capacity', '')), 'av': clean(s.get('avionics', ''), 260), 'vr': clean(s.get('ref', ''), 90)}
    if q['vm'] is None and q['ma']: q['vm'] = round(q['ma'] * 1062)
    r['s'] = {k: v for k, v in q.items() if v not in (None, '')}
    va = SECT(t, 'variants|versions'); L = []
    for m in re.finditer(r'^(?:;|={3,4}|\*\s*\'\'\')\s*([^\n]+)', va, re.M):
        z = clean(re.sub(r"=+\s*$", '', m.group(1)).split(" : ")[0], 60).strip("=':* ")
        if 1 < len(z) < 48 and z not in L: L.append(z)
    r['va'] = L[:30]
    ops = SECT(t, 'operators|current operators|military operators|users'); O = []; J = []
    for m in re.finditer(r'\{\{(?:flag|flagu|flagicon|flagcountry|flagdeco|air force|navy|army|fbicon)?\|?([A-Z][A-Za-z .\'()-]{1,40})(?:\|[^{}]*)?\}\}', ops):
        z = sp(m.group(1)); z not in O and len(z) > 3 and not re.match(r'(Reflist|Cite|As of|Convert|Dead|Main|See|Further|Citation|Div|Col|Refn|Sfn|Clear|Multiple|Flag|Legend|Webarchive|Efn|Update|Better|Unreferenced|Portal|Commons|Harv|Failed|When|By whom|ISBN|Cvt|Nowrap|Small|End|Circa|Columns|Dubious|Clarify|Expand|Image|Location|Unbulleted|Who|Pn|Cn)', z) and O.append(z)
    r['op'] = O[:60]
    fl = re.findall(r'(?:File|Image):([^|\]\n]+\.(?:jpe?g|png|svg|webp|gif))\s*(?:\|([^\n]*))?', t, re.I); D3, CK, EN, HI = [], [], [], []
    for f_, cap_ in fl:
        k = (f_ + ' ' + cap_).lower(); f_ = f_.strip()
        if re.search(r'3-?view|three[- ]view|3-side|line drawing|orthographic|silhouette|drawing|schematic|cutaway|diagram|blueprint', k): D3.append(f_)
        elif re.search(r'cockpit|flight deck|instrument panel', k): CK.append(f_)
        elif re.search(r'\bengine|turbofan|nozzle|radar|landing gear|intake|cabin|interior|pod\b|sensor|cannon', k): EN.append(f_)
        elif not re.search(r'logo|insignia|flag of|roundel|\bmap\b|operators', k): HI.append(f_)
    m = re.search(r'3 ?view|3-?view', '|'.join(s.get('_', '')), re.I); r['dr'], r['ck'], r['pt'], r['ph'] = D3[:4], CK[:4], EN[:5], HI[:8]
    body = re.sub(r'\n==\s*(?:references|notes|see also|bibliography|external links|further reading)\s*==.*', '', t, flags=re.S | re.I)
    r['nm'] = paras(body, r'(?:was|is|were|been|being) (?:officially |formally |originally |also )?(?:named|christened|dubbed|nicknamed|given the name)|reporting name|the name [A-Z"“\']|name(?:d)? after|designation (?:was|system|of)|was (?:re)?designated|nickname', 4)
    r['md'] = paras(body, r'\bupgrad|moderni[sz]|mid-?life|service life extension|retrofit', 3); r['dv'] = paras(SECT(body, 'development|design and development|history'), r'.', 3)
    al = (short + ' ' + ty + ' ' + clean(lead, 1600)).lower()
    m = re.search(r'\[\[Category:\s*(first|second|third|fourth|fifth|sixth|4\.5)[- ]gen', t, re.I) or re.search(r'(first|second|third|fourth|fifth|sixth|4\.5|4\+|4\+\+)[- ]generation (?:[a-z-]+ ){0,3}(?:fighter|jet|combat|aircraft)', al)
    if not m:
        k = collections.Counter(q.lower() for q in re.findall(r'(first|second|third|fourth|fifth|sixth)[- ]generation (?:[a-z-]+ ){0,3}(?:fighter|jet|combat|aircraft)', body, re.I)).most_common(2)
        if k and k[0][1] >= 3 and (len(k) < 2 or k[0][1] >= 2 * k[1][1]): m = re.match(r'(\w+)', k[0][0])
    if not any(z in ('fighter', 'multi', 'intercept') for z in c[:3]): m = None
    r['ge'] = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, '4.5': 4.5, '4+': 4.5, '4++': 4.5}[m.group(1).lower()] if m else None
    r['f'] = [k for k, z in (('stealth', r'stealth|low[- ]observable'), ('carrier', r'carrier-based|carrier-capable|aircraft carrier|carrier variant'), ('sar', r'search and rescue|search-and-rescue|\bsar\b'), ('fire', r'firefight|water bomber|aerial fire'), ('mil', r'military|air force|navy|fighter|bomber|attack|combat|army')) if (k == 'carrier' and len(re.findall(r'aircraft carrier|carrier-based|carrier landing|carrier variant|carrier operations|naval variant', body.lower())) >= 9 and c and c[0] in ('fighter', 'multi', 'attack', 'aew', 'ew', 'trainer', 'uav', 'mpa', 'cargo')) or re.search(z, al + (' ' + ' '.join(q[k] for k in ('hp',) if q[k])).lower())]
    return {k: v for k, v in r.items() if v not in (None, '', [], {})}

# ---- Civil aircraft on each country's register
CIV = [('pax', r'AIRBUS A[- ]?(2[12]0|3[0-8]\d)|BOEING 7[0-8]7|EMBRAER (ERJ|E|EMB)[- ]?(1[1-9]\d|1[23]\d|2?9\d|120)|BOMBARDIER (CRJ|CS|DASH|BD-500)|CANADAIR.*(CRJ|RJ|REGIONAL)|DASH 8|DHC-8|\bATR|FOKKER|SAAB (340|2000)|SUPERJET|SUKHOI SSJ|TUPOLEV TU-(134|154|204|214)|ILYUSHIN IL-(62|86|96)|YAKOVLEV YAK-4|COMAC|ARJ21|C919|MCDONNELL DOUGLAS|BAE (146|AVRO)|AVRO RJ|JETSTREAM|TWIN OTTER|DHC-6'), ('cargo', r'FREIGHTER|ANTONOV AN-(12|2[2-8]|32|74|124|22)|ILYUSHIN IL-76|HERCULES'), ('biz', r'GULFSTREAM|CITATION|FALCON|LEARJET|CHALLENGER|GLOBAL (5|6|7|8|EX)|PHENOM|PRAETOR|LEGACY|HAWKER|HONDAJET|BEECHJET|PILATUS PC-(12|24)|KING AIR|ECLIPSE|PREMIER|ASTRA|GALAXY|CESSNA (5[012]\d|5[56]\d|6[58]\d|7[05]0)'), ('fire', r'CL-?(215|415)|AT-?802|FIRE BOSS'), ('heli', r'HELI|ROBINSON|EUROCOPTER|\bBELL [2-4]\d\d|SIKORSKY|AGUSTA|LEONARDO AW|MD HELI|HUGHES|MIL MI|KAMOV|ENSTROM|SCHWEIZER|GUIMBAL|EC-?1\d\d|AS-?3[356]\d|\bH1[2-7]\d')]
def civil(types):
    raw = gzip.decompress(U.urlopen(U.Request('https://raw.githubusercontent.com/wiedehopf/tar1090-db/csv/aircraft.csv.gz', headers={'User-Agent': UA['User-Agent']}), timeout=180).read()).decode('utf-8', 'replace').split('\n')
    fl = get('https://raw.githubusercontent.com/wiedehopf/tar1090/master/html/flags.js').decode('utf-8', 'replace'); RG = []
    for m in re.finditer(r'start:\s*0x([0-9A-Fa-f]+),\s*end:\s*0x([0-9A-Fa-f]+),\s*country:\s*"([^"]*)",\s*country_code:\s*"(\w\w)"', fl): RG.append((int(m[1], 16), int(m[2], 16), m[4].upper()))
    RG.sort(key=lambda x: x[1] - x[0])
    if len(RG) < 100: raise ValueError('country ranges')
    N = collections.defaultdict(collections.Counter); names = collections.defaultdict(collections.Counter); tot = collections.Counter(); cache = {}
    for l in raw:
        p = l.split(';')
        if len(p) < 5 or not p[1] or not p[2] or p[2] in ('GND', 'TWR', 'GRND', 'SERV', 'EMER', 'ZZZZ', 'BALL', 'GLID', 'CAR', 'VEH'): continue
        try: h = int(p[0], 16)
        except ValueError: continue
        names[p[2]][re.sub(r'\s+', ' ', p[4])] += 1
        if p[3][:1] == '1': continue
        k = h >> 6
        if k not in cache: cache[k] = next((c for a, b, c in RG if a <= h <= b), '')
        c = cache[k]
        if c: N[c][p[2]] += 1; tot[c] += 1
    code = {}
    for t, c in names.items():
        c.pop('', None); code[t] = c.most_common(1)[0][0] if c else t
    # Which article describes each type code
    LK = {}; toks = [(x['t'], x['t'].lower(), x.get('v', 0)) for x in types]
    HAND = {'E170': 'Embraer E-Jet family', 'E190': 'Embraer E-Jet family', 'E195': 'Embraer E-Jet family', 'E75L': 'Embraer E-Jet family', 'E75S': 'Embraer E-Jet family', 'E290': 'Embraer E-Jet E2 family', 'E295': 'Embraer E-Jet E2 family', 'E135': 'Embraer ERJ family', 'E145': 'Embraer ERJ family', 'B733': 'Boeing 737 Classic', 'B734': 'Boeing 737 Classic', 'B735': 'Boeing 737 Classic', 'A310': 'Airbus A310', 'A342': 'Airbus A340', 'A343': 'Airbus A340', 'A345': 'Airbus A340', 'A346': 'Airbus A340', 'C17': 'Boeing C-17 Globemaster III', 'B762': 'Boeing 767', 'B763': 'Boeing 767', 'E6': 'Boeing E-6 Mercury', 'EC45': 'Eurocopter EC145', 'A20N': 'Airbus A320neo family', 'A21N': 'Airbus A320neo family', 'A19N': 'Airbus A320neo family', 'A319': 'Airbus A320 family', 'A320': 'Airbus A320 family', 'A321': 'Airbus A320 family', 'A332': 'Airbus A330', 'A333': 'Airbus A330', 'A339': 'Airbus A330neo', 'A338': 'Airbus A330neo', 'A359': 'Airbus A350', 'A35K': 'Airbus A350', 'A388': 'Airbus A380', 'BCS1': 'Airbus A220', 'BCS3': 'Airbus A220', 'B738': 'Boeing 737 Next Generation', 'B737': 'Boeing 737 Next Generation', 'B739': 'Boeing 737 Next Generation', 'B38M': 'Boeing 737 MAX', 'B39M': 'Boeing 737 MAX', 'B37M': 'Boeing 737 MAX', 'B744': 'Boeing 747-400', 'B748': 'Boeing 747-8', 'B788': 'Boeing 787 Dreamliner', 'B789': 'Boeing 787 Dreamliner', 'B78X': 'Boeing 787 Dreamliner', 'B77W': 'Boeing 777', 'B772': 'Boeing 777', 'B77L': 'Boeing 777', 'AT76': 'ATR 72', 'AT75': 'ATR 72', 'DH8D': 'De Havilland Canada Dash 8', 'F16': 'General Dynamics F-16 Fighting Falcon', 'F15': 'McDonnell Douglas F-15 Eagle', 'K35R': 'Boeing KC-135 Stratotanker', 'C30J': 'Lockheed Martin C-130J Super Hercules', 'C130': 'Lockheed C-130 Hercules', 'H60': 'Sikorsky UH-60 Black Hawk', 'EUFI': 'Eurofighter Typhoon', 'A400': 'Airbus A400M Atlas', 'P8': 'Boeing P-8 Poseidon', 'E3TF': 'Boeing E-3 Sentry', 'E3CF': 'Boeing E-3 Sentry', 'H47': 'Boeing CH-47 Chinook', 'H64': 'Boeing AH-64 Apache', 'K46A': 'Boeing KC-46 Pegasus', 'KC46': 'Boeing KC-46 Pegasus', 'Q4': 'Northrop Grumman RQ-4 Global Hawk', 'R135': 'Boeing RC-135', 'V22': 'Bell Boeing V-22 Osprey', 'A332M': 'Airbus A330 MRTT', 'PC21': 'Pilatus PC-21', 'TEX2': 'Beechcraft T-6 Texan II', 'HAWK': 'BAE Systems Hawk', 'C5M': 'Lockheed C-5 Galaxy', 'B52': 'Boeing B-52 Stratofortress', 'U2': 'Lockheed U-2'}
    have = {x['t'] for x in types}
    for c, d in code.items():
        if HAND.get(c) in have: LK[c] = HAND[c]; continue
        w = [x for x in re.findall(r'[a-z]+-?\d+[a-z]?|\d{3,}|[a-z]{4,}', d.lower())]; mod = [x for x in w if re.search(r'\d', x) and x not in ('100', '200', '300', '400', '500', '600', '700', '800', '900', '1000')]; best = (0, None)
        if not mod: continue
        for t, l, v in toks:
            z = 0
            for x in mod:
                y = re.match(r'([a-z]*-?\d+)', x).group(1) if re.match(r'[a-z]*-?\d+', x) else x
                if re.search(r'(?<![\w-])' + re.escape(y) + r'(?!\d)', l) or re.search(r'(?<![\w-])' + re.escape(y.replace('-', ' ')) + r'(?!\d)', l): z += 3
            if z: z += sum(1 for x in w if x not in mod and x in l); z += min(v, 9e5) / 1e6
            if z > best[0]: best = (z, t)
        if best[0] >= 4: LK[c] = best[1]
    inv = {}
    for c, n in N.items():
        L = []
        for t, k in n.most_common(60):
            d = code[t]; cat = next((a for a, r in CIV if re.search(r, d, re.I)), 'light')
            if k > 0: L.append([t, d, k, cat])
        inv[c] = {'n': tot[c], 'l': L}
    return inv, LK, {t: code[t] for t in code if sum(names[t].values()) > 1}

# ---- News about orders, deliveries and retirements
FEEDS = [('Defense News', 'https://www.defensenews.com/arc/outboundfeeds/rss/category/air/?outputType=xml', 0), ('The Aviationist', 'https://theaviationist.com/feed/', 0), ('Breaking Defense', 'https://breakingdefense.com/category/air/feed/', 0), ('AeroTime', 'https://www.aerotime.aero/feed', 0), ('Airforce Technology', 'https://www.airforce-technology.com/feed/', 0), ('US Air Force', 'https://www.af.mil/DesktopModules/ArticleCS/RSS.ashx?ContentType=1&Site=1&max=20', 1), ('US DSCA', 'https://www.dsca.mil/DesktopModules/ArticleCS/RSS.ashx?ContentType=700&Site=1509&max=20', 1), ('UK Ministry of Defence', 'https://www.gov.uk/search/news-and-communications.atom?organisations%5B%5D=ministry-of-defence', 1), ('Boeing', 'https://boeing.mediaroom.com/news-releases-statements?pagetemplate=rss', 2), ('Lockheed Martin', 'https://news.lockheedmartin.com/news-releases?pagetemplate=rss', 2)]
KIND = [('retire', r'retir|farewell|final flight|phase[sd]? out|decommission|last flight|withdraw'), ('deliver', r'deliver|receiv|arriv|hand(s|ed) over|handover|accepts'), ('service', r'enter(s|ed)? service|operational capability|\bIOC\b|inducts?|first squadron|commission'), ('order', r'order|contract|buy|purchas|procure|acqui|deal|sale|select|agree|awarded|approves'), ('upgrade', r'upgrad|moderni[sz]|retrofit|overhaul'), ('develop', r'prototype|first flight|maiden|unveil|develop|test|rollout|roll-out|next-gen|sixth-gen|program')]
AIRW = r'aircraft|jet|fighter|helicopter|bomber|drone|\buav\b|airlift|tanker|airliner|\b[A-Z]{1,3}-?\d{1,3}[A-Z]{0,2}\b|typhoon|rafale|gripen|dreamliner|chinook|apache|black hawk|hercules|poseidon|737|747|767|777|787|a3[2-8]0|a220'
def news(types, was):
    seen = {x['u']: x for x in was if x.get('d', '') > (NOW - D.timedelta(days=120)).isoformat()}; ok = {}
    nm = []
    for x in sorted(types, key=lambda x: -x.get('v', 0))[:900]:
        for k in re.findall(r'\b[A-Z]{1,4}-?\d{1,4}[A-Z]{0,2}\b|\b7[0-8]7\b', x['t']): nm.append((k, x['t']))
        l = x['t'].split()[-1]
        if len(l) > 5 and l.isalpha() and l not in ('family', 'Family', 'Trainer', 'Transport', 'aircraft', 'International', 'Galaxy', 'Phantom', 'Liberator', 'Fighter', 'Defender', 'Sentry', 'Warrior', 'Hunter', 'Mirage', 'Global', 'Eagle', 'Falcon', 'Tucano', 'Caravan'): nm.append((l, x['t']))
    done = set(); NM = [(k, t) for k, t in nm if not (k in done or done.add(k))]
    CN = {'Singapore': 'SG', 'Malaysia': 'MY', 'Indonesia': 'ID', 'Thailand': 'TH', 'Philippines': 'PH', 'Philippine': 'PH', 'Vietnam': 'VN', 'Japan': 'JP', 'Korea': 'KR', 'China': 'CN', 'Chinese': 'CN', 'India': 'IN', 'Pakistan': 'PK', 'Australia': 'AU', 'U.S.': 'US', 'US': 'US', 'USAF': 'US', 'Pentagon': 'US', 'American': 'US', 'UK': 'GB', 'Royal Air Force': 'GB', 'RAF': 'GB', 'British': 'GB', 'France': 'FR', 'French': 'FR', 'Germany': 'DE', 'German': 'DE', 'Luftwaffe': 'DE', 'Italy': 'IT', 'Italian': 'IT', 'Spain': 'ES', 'Spanish': 'ES', 'Poland': 'PL', 'Polish': 'PL', 'Ukraine': 'UA', 'Ukrainian': 'UA', 'Russia': 'RU', 'Russian': 'RU', 'Israel': 'IL', 'Israeli': 'IL', 'Turkey': 'TR', 'Türkiye': 'TR', 'Turkish': 'TR', 'Sweden': 'SE', 'Swedish': 'SE', 'Norway': 'NO', 'Finland': 'FI', 'Finnish': 'FI', 'Denmark': 'DK', 'Danish': 'DK', 'Netherlands': 'NL', 'Dutch': 'NL', 'Belgium': 'BE', 'Belgian': 'BE', 'Greece': 'GR', 'Greek': 'GR', 'Portugal': 'PT', 'Romania': 'RO', 'Czech': 'CZ', 'Hungary': 'HU', 'Switzerland': 'CH', 'Swiss': 'CH', 'Canada': 'CA', 'Canadian': 'CA', 'Brazil': 'BR', 'Brazilian': 'BR', 'Argentina': 'AR', 'Peru': 'PE', 'Colombia': 'CO', 'Chile': 'CL', 'Saudi': 'SA', 'Emirates': 'AE', 'UAE': 'AE', 'Qatar': 'QA', 'Egypt': 'EG', 'Taiwan': 'TW', 'Iran': 'IR', 'Iraq': 'IQ', 'Morocco': 'MA', 'Kazakhstan': 'KZ', 'Bulgaria': 'BG', 'Slovakia': 'SK', 'Croatia': 'HR', 'Serbia': 'RS', 'New Zealand': 'NZ', 'Bangladesh': 'BD', 'Nigeria': 'NG', 'South Africa': 'ZA', 'Ireland': 'IE', 'Austria': 'AT'}
    for name, u, off in FEEDS:
        try:
            r = ET.fromstring(get(u, 40, 2).lstrip()); its = r.findall('.//item') or r.findall('.//{http://www.w3.org/2005/Atom}entry'); k = 0
            for i in its[:60]:
                f = lambda t: next((sp(''.join(e.itertext())) for e in i if e.tag.split('}')[-1] == t), ''); t = sp(re.sub('<[^>]+>', '', f('title'))); l = f('link') or next((e.get('href') for e in i if e.tag.endswith('link')), ''); dt = f('pubDate') or f('updated') or f('published')
                try: d = email.utils.parsedate_to_datetime(dt)
                except Exception:
                    try: d = D.datetime.fromisoformat(dt.replace('Z', '+00:00'))
                    except Exception: continue
                d = d if d.tzinfo else d.replace(tzinfo=D.timezone.utc)
                if not t or not l.startswith('https://') or not re.search(AIRW, t, re.I) or l in seen or d < NOW - D.timedelta(days=120): continue
                kd = next((k2 for k2, rx in KIND if re.search(rx, t, re.I)), '')
                if not kd: continue
                lv = 'report' if not off else 'official'
                if not off and re.search(r'\b(may|could|might|reportedly|rumou?r|considering|mulls|eyes|potential|possible|wants|seeks|plans)\b|\?$', t, re.I): lv = 'open'
                seen[l] = {'d': d.astimezone(D.timezone.utc).isoformat()[:16], 't': t[:200], 'u': l, 's': name, 'k': kd, 'l': lv, 'a': list(dict.fromkeys(a for n2, a in NM if re.search(r'(?<![\w-])' + re.escape(n2) + r'(?![\d])', t)))[:3], 'c': list(dict.fromkeys(c for n2, c in CN.items() if re.search(r'(?<!\w)' + re.escape(n2) + r'(?!\w)', t)))[:3]}; k += 1
            ok[name] = len(its)
        except Exception as e: ok[name] = 0; print('feed', name, repr(e)[:120])
    return sorted(seen.values(), key=lambda x: x['d'], reverse=True)[:400], ok

SEEDS = ['List of most-produced aircraft', 'Fifth-generation fighter', 'Sixth-generation fighter', 'Fourth-generation fighter', 'Stealth aircraft', 'List of stealth aircraft', 'List of regional airliners', 'List of jet airliners', 'Airliner', 'Wide-body aircraft', 'Narrow-body aircraft', 'Business jet', 'Cargo aircraft', 'List of cargo aircraft', 'Aerial firefighting', 'Interceptor aircraft', 'Strategic bomber', 'List of bomber aircraft', 'Attack aircraft', 'Attack helicopter', 'Airborne early warning and control', 'Maritime patrol aircraft', 'Electronic-warfare aircraft', 'Reconnaissance aircraft', 'Carrier-based aircraft', 'List of carrier-based aircraft', 'Unmanned combat aerial vehicle', 'Trainer aircraft', 'Aerial refueling', 'List of tanker aircraft', 'Multirole combat aircraft', 'Air superiority fighter', '1962 United States Tri-Service aircraft designation system', 'Military helicopter', 'Utility helicopter', 'Supersonic aircraft', 'Military transport aircraft', 'NATO reporting name', 'List of fighter aircraft', 'Amphibious aircraft', 'Search and rescue', 'Light aircraft']
def pages(titles):
    """Wikitext of many pages: {asked title: (real title, text)}"""
    out = {}; titles = list(dict.fromkeys(titles))
    for i in range(0, len(titles), 25):
        try: j = wiki(action='query', prop='revisions', rvprop='content', rvslots='main', redirects=1, titles='|'.join(titles[i:i + 25]))['query']
        except Exception as e: print('pages', repr(e)[:120]); continue
        mp = {}; [mp.__setitem__(x['from'], x['to']) for x in j.get('normalized', []) + j.get('redirects', [])]
        T = {p['title']: p['revisions'][0]['slots']['main'].get('content', '') for p in j.get('pages', []) if p.get('revisions')}
        for t in titles[i:i + 25]:
            z = t
            for _ in range(4): z = mp.get(z, z)
            if z in T: out[t] = (z, T[z])
    return out
def main():
    FL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fleets.json'))); src = {}; raw = {}; prev = old('fleet', {}) or {}; hist = old('past', {}) or {}
    for c, ts in FL.items():
        for t in ts:
            try:
                j = wiki(action='parse', page=t, prop='text|revid', redirects=1)['parse']; r = tables(j['text'], j['title']); raw.setdefault(c, []).append((j['title'], j['revid'], r))
                if t == ts[-1] and sum(1 for _, _, q in raw[c] for x in q if x[3] and not x[10]) < 5:
                    more = [a.get('title') for a in LX.fromstring(j['text']).xpath('//div[contains(@class,"hatnote")]//a[@title]')]
                    for z in [z for z in dict.fromkeys(more) if re.search(r'^List of .*(aircraft|equipment)', z) and not re.search(r'squadron|base|accident|shootdown|unit|weapon|World War', z)][:2]:
                        j = wiki(action='parse', page=z, prop='text|revid', redirects=1)['parse']; raw[c].append((j['title'], j['revid'], tables(j['text'], j['title']))); print('followed', c, z)
            except Exception as e: print('page', c, t, repr(e)[:100])
    print(NOW, time.time() - T0, 'countries', len(raw), 'rows', sum(len(r) for v in raw.values() for _, _, r in v))
    # What the same tables said in earlier years. Each year is read once and then kept
    YRS = [y for y in (2010, 2014, 2018, 2022) if y < NOW.year]; budget = time.time() + 1500
    for c, v in raw.items():
        for y in YRS:
            h = hist.setdefault(c, {})
            if str(y) in h or time.time() > budget: continue
            rows = []; bad = False
            for t, _, now_ in v:
                if not any(not x[10] for x in now_): continue
                try:
                    p = wiki(action='query', prop='revisions', titles=t, rvlimit=1, rvstart=f'{y}-12-31T23:59:59Z', rvdir='older', rvprop='ids|timestamp')['query']['pages'][0].get('revisions')
                    if not p: continue
                    j = wiki(action='parse', oldid=p[0]['revid'], prop='text')['parse']; rows += [[x[0], x[1][:50], x[3], x[4]] for x in tables(j['text'], t) if not x[10] and (x[3] or x[4])]
                except Exception as e: bad = True; print('past', c, y, repr(e)[:80])
            if not bad: h[str(y)] = rows
    want = [x[0] for v in raw.values() for _, _, r in v for x in r if x[0]] + [x[0] for c in hist.values() for r in c.values() for x in r if x[0]]
    for s in SEEDS:
        try: want += [l['title'] for l in wiki(action='parse', page=s, prop='links', redirects=1)['parse']['links'] if l['ns'] == 0 and l.get('exists', True)]
        except Exception as e: print('seed', s, repr(e)[:80])
    keep = [x['t'] for x in (old('types') or {}).get('l', [])]; want = [w for w in dict.fromkeys(want + keep) if w and not re.match(r'(List|History|Outline|Timeline) of', w)]
    print(time.time() - T0, 'candidates', len(want)); pg = pages(want); real = {}; A = {}
    for q, (t, x) in pg.items():
        if t not in A:
            try: A[t] = article(t, x)
            except Exception as e: A[t] = None; print('article', t, repr(e)[:120])
        if A[t]: real[q] = t
    A = {t: a for t, a in A.items() if a}; print(time.time() - T0, 'aircraft', len(A)); T = list(A)
    if len(A) < 400: raise SystemExit('too few aircraft: the last copy stays')
    for i in range(0, len(T), 50):
        cont = {}; 
        for _ in range(12):
            try: j = wiki(action='query', prop='pageviews', pvipdays=60, titles='|'.join(T[i:i + 50]), **cont)
            except Exception as e: print('views', repr(e)[:80]); break
            for p in j['query']['pages']:
                v = p.get('pageviews')
                if v and p['title'] in A:
                    z = [v[k] or 0 for k in sorted(v)]; A[p['title']]['v'] = sum(z[-30:]); A[p['title']]['w'] = sum(z[:-30][-30:])
            if 'continue' not in j: break
            cont = j['continue']
    was = {x['t']: x for x in (old('types') or {}).get('l', [])}; index = []; det = collections.defaultdict(dict)
    for t in sorted(A):
        a = A[t]; k = sum(map(ord, t)) % 24; a['a'] = was.get(t, {}).get('a') or TODAY; index.append({k2: a[k2] for k2 in ('t', 'n', 'c', 'mk', 'og', 'iy', 'fy', 'ge', 'f', 'im', 'v', 'w', 'a') if k2 in a} | {'s': {z: a.get('s', {})[z] for z in ('vm', 'ra', 'cb', 'fe', 'ce', 'mw', 'pl', 'cl', 'le', 'tw') if z in a.get('s', {})}, 'st': a.get('st', '')[:40], 'k': k}); det[k][t] = a
    put('types', {'at': NOW.isoformat()[:16], 'l': index}); [put(f'd{k}', v) for k, v in det.items()]
    fleet = {}; log = (old('log') or {}).get('l', [])
    for c, v in raw.items():
        L = []; seen = set()
        for t, rev, rows in v:
            good = sum(1 for x in rows if x[0] in real)
            if not good: continue
            for x in rows:
                ty = real.get(x[0], '')
                if not ty and (x[10] or x[3] is None and not x[4]): continue
                if not ty and (NOTAIR.search(x[1] + ' ' + x[6]) or not re.search(r'\d', x[1]) or not x[3] and not x[4]): continue
                k = (ty or x[1].lower(), x[2].lower(), x[10], x[3])
                if k in seen or x[10] and any(y[0] == ty and not y[10] for y in L): continue
                seen.add(k); L.append([ty] + x[1:] + [t])
            src.setdefault(c, []).append([t, rev])
        # The same aircraft from a second page of the same service does not count twice
        by = collections.defaultdict(lambda: collections.defaultdict(list))
        for x in L:
            if not x[10]: by[x[0] or x[1].lower()][x[11]].append(x)
        drop = set()
        for k, p in by.items():
            mains = [q for q in p if not q.startswith('List of')]; lst = [q for q in p if q.startswith('List of')]
            if lst and mains:
                for q in mains:
                    for x in p[q]: drop.add(id(x))
        L = [x for x in L if id(x) not in drop]
        if len(L): fleet[c] = L
    if len(fleet) < 60: raise SystemExit('too few countries: the last copy stays')
    total = lambda L: {k: sum(x[3] or 0 for x in L if not x[10] and (x[0] or x[1]) == k) for k in {x[0] or x[1] for x in L if not x[10]}}
    P0 = (prev or {}).get('c', {})
    for c, L in fleet.items():
        if c not in P0: continue
        a, b = total(P0[c]), total(L)
        for k in set(a) | set(b):
            if a.get(k, 0) != b.get(k, 0) and (k in A or k in a): log.append([TODAY, c, k, a.get(k, 0), b.get(k, 0)])
    for c in P0: fleet.setdefault(c, P0[c])
    put('fleet', {'at': NOW.isoformat()[:16], 'c': fleet, 's': {**(prev or {}).get('s', {}), **src}}); put('log', {'l': log[-1500:]})
    put('past', {c: {y: [[real.get(x[0], ''), x[1], x[2], x[3]] for x in r] if any(len(x) == 4 and x[0] and x[0] in real for x in r) or not r else r for y, r in v.items()} for c, v in hist.items()})
    print(time.time() - T0, 'civil')
    try: inv, LK, code = civil(index); put('civil', {'at': NOW.isoformat()[:16], 'c': inv}); put('codes', {'l': LK, 'n': code})
    except Exception as e:
        print('civil', repr(e)[:200])
        for f in ('civil', 'codes'):
            if old(f): put(f, old(f))
    n, ok = news(index, (old('news') or {}).get('l', [])); put('news', {'at': NOW.isoformat()[:16], 'l': n, 'ok': ok})
    print('fleets', len(fleet), 'types', len(index), 'news', len(n), 'changes', len(log)); print({c: len(x) for c, x in fleet.items()}); print({c: sum(total(x).values()) for c, x in fleet.items()}); print('no fleet', [c for c in FL if c not in fleet])
def just_news():
    """The short run in between: only the headlines."""
    ix = (old('types') or {}).get('l', [])
    for f in os.listdir(OLD):
        if f.endswith('.json'): open(f'{OUT}/{f}', 'wb').write(open(f'{OLD}/{f}', 'rb').read())
    n, ok = news(ix, (old('news') or {}).get('l', [])); put('news', {'at': NOW.isoformat()[:16], 'l': n, 'ok': ok}); print('news', len(n), ok)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 3 and sys.argv[3] == 'news' and old('types'): just_news()
    else: main()
