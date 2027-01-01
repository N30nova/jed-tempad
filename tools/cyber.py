"""Cybersecurity centre of Jed TemPad: writes cyber.json. Only headlines, numbers and links; the articles stay with their sources.
python3 tools/cyber.py OUTDIR OLDDIR"""
import sys,os,re,json,time,html,urllib.request,urllib.parse,email.utils,datetime as D,concurrent.futures as F
import xml.etree.ElementTree as X
out,old=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True); NOW=time.time(); UA='Mozilla/5.0 (compatible; JedTemPad/1.0; +https://github.com/N30nova/jed-tempad)'
try: O=json.load(open(old+'/cyber.json'))
except Exception: O={}
ST={}
def get(u,t=40,n=2):
    for k in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept':'*/*'}),timeout=t).read()
        except Exception as e: er=e; time.sleep(3+4*k)
    raise er
def J(u,**k): return json.loads(get(u,**k))
def ok(n,good,c=0): ST[n]=[1 if good else 0,int(NOW) if good else (O.get('st',{}).get(n) or [0,0])[1],c]
def txt(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',html.unescape(s or '')))).strip()
def cut(s,n): return s if len(s)<=n else s[:n].rsplit(' ',1)[0]+'…'
def when(s):
    s=(s or '').strip()
    try: return int(email.utils.parsedate_to_datetime(s).timestamp())
    except Exception: pass
    try:
        d=D.datetime.fromisoformat(s.replace('Z','+00:00')); return int((d if d.tzinfo else d.replace(tzinfo=D.timezone.utc)).timestamp())
    except Exception: pass
    m=re.match(r'([A-Z][a-z]{2}) (\d+), (\d{4}) (\d\d):(\d\d)',s)
    try: return int(D.datetime.strptime(' '.join(m.groups()),'%b %d %Y %H %M').replace(tzinfo=D.timezone.utc).timestamp())
    except Exception: return 0
# ---- Countries: code, place of the mark, then the words for the country and its people
CC={}
for l in '''US 39 -98 United States|U.S.|USA|American|Americans|Pentagon|White House|Texas|California|Florida|Ohio|Michigan|Illinois|Pennsylvania|Nevada|Minnesota|Massachusetts|Virginia|New York|New Jersey|North Carolina|Arizona|Colorado|Oregon|Washington state|Louisiana|Tennessee|Maryland|Wisconsin|Missouri|Connecticut|Oklahoma|Alabama|Kentucky|Utah
GB 53 -1.5 United Kingdom|U.K.|UK|Britain|British|England|Scotland|Scottish|Welsh|NHS|Downing Street|London
CA 56 -106 Canada|Canadian|Canadians|Ontario|Quebec
AU -25 134 Australia|Australian|Australians
NZ -41.5 173 New Zealand
IE 53.2 -8 Ireland|Irish
FR 46.6 2.4 France|French
DE 51.1 10.4 Germany|German|Bundestag
ES 40.2 -3.6 Spain|Spanish
PT 39.6 -8 Portugal|Portuguese
IT 42.8 12.6 Italy|Italian
NL 52.2 5.5 Netherlands|Dutch
BE 50.6 4.6 Belgium|Belgian
LU 49.8 6.1 Luxembourg
CH 46.8 8.2 Switzerland|Swiss
AT 47.6 14.1 Austria|Austrian
DK 56 9.5 Denmark|Danish
NO 61 9 Norway|Norwegian
SE 62 15 Sweden|Swedish
FI 64 26 Finland|Finnish
IS 65 -18.5 Iceland|Icelandic
PL 52 19.3 Poland|Polish
CZ 49.8 15.4 Czech|Czechia
SK 48.7 19.6 Slovakia|Slovak
HU 47.1 19.4 Hungary|Hungarian
RO 45.9 25 Romania|Romanian
BG 42.7 25.3 Bulgaria|Bulgarian
GR 39 22.3 Greece|Greek
HR 45.3 16 Croatia|Croatian
SI 46.1 14.9 Slovenia|Slovenian
RS 44 20.9 Serbia|Serbian
AL 41.1 20.1 Albania|Albanian
LT 55.3 23.9 Lithuania|Lithuanian
LV 56.9 24.9 Latvia|Latvian
EE 58.7 25.5 Estonia|Estonian
UA 48.9 31.4 Ukraine|Ukrainian|Ukrainians|Kyiv
MD 47.2 28.5 Moldova|Moldovan
BY 53.6 28 Belarus|Belarusian
RU 58 60 Russia|Russian|Russians|Kremlin|GRU|FSB
TR 39 35 Turkey|Turkish|Türkiye
GE 42.1 43.6 Tbilisi
AM 40.2 45 Armenia|Armenian
AZ 40.3 47.7 Azerbaijan|Azerbaijani
KZ 48 67 Kazakhstan|Kazakh
UZ 41.5 64 Uzbekistan|Uzbek
IR 32.5 54.3 Iran|Iranian|Iranians|IRGC|Tehran
IQ 33 43.7 Iraq|Iraqi
IL 31.4 35 Israel|Israeli|Israelis
PS 31.9 35.2 Palestinian|Gaza
LB 33.9 35.9 Lebanon|Lebanese
SY 35 38.5 Syria|Syrian
JO 31.2 36.5 Jordanian
SA 24 45 Saudi Arabia|Saudi
AE 23.9 54.3 UAE|United Arab Emirates|Emirati|Dubai
QA 25.3 51.2 Qatar|Qatari
KW 29.3 47.6 Kuwait|Kuwaiti
YE 15.6 47.6 Yemen|Yemeni|Houthi
EG 26.5 29.8 Egypt|Egyptian
LY 27 18 Libya|Libyan
MA 31.8 -6.3 Morocco|Moroccan
DZ 28.2 2.6 Algeria|Algerian
TN 34.1 9.6 Tunisia|Tunisian
NG 9.6 8.1 Nigeria|Nigerian
GH 7.9 -1.2 Ghana|Ghanaian
KE .5 37.9 Kenya|Kenyan
ET 8.6 39.6 Ethiopia|Ethiopian
ZA -29 25 South Africa|South African
CN 35 103 China|Chinese|Beijing
HK 22.35 114.15 Hong Kong
TW 23.7 121 Taiwan|Taiwanese
JP 36.5 138 Japan|Japanese
KR 36.4 127.8 South Korea|South Korean|S. Korea|S. Korean|Seoul
KP 40.2 127.2 North Korea|North Korean|N. Korea|N. Korean|DPRK|Pyongyang
MN 46.8 103 Mongolia|Mongolian
IN 22.9 79.6 India|Indian
PK 30 69.4 Pakistan|Pakistani
BD 23.8 90.3 Bangladesh|Bangladeshi
LK 7.7 80.7 Sri Lanka|Sri Lankan
NP 28.3 84 Nepal|Nepalese|Nepali
AF 33.8 66 Afghanistan|Afghan
MM 21 96.5 Myanmar
TH 15.1 101 Thailand|Thai
VN 16.6 106.3 Vietnam|Vietnamese
KH 12.7 104.9 Cambodia|Cambodian
LA 18.5 103.8 Laos
MY 4.2 102 Malaysia|Malaysian
SG 1.35 103.82 Singapore|Singaporean|Singaporeans
ID -2 117 Indonesia|Indonesian
PH 12.5 122.9 Philippines|Philippine|Filipino
BN 4.5 114.7 Brunei
MX 23.9 -102.5 Mexico|Mexican
BR -10.8 -53 Brazil|Brazilian
AR -35 -65 Argentina|Argentine
CL -33 -71 Chile|Chilean
CO 4 -73 Colombia|Colombian
PE -9.2 -74.4 Peru|Peruvian
EC -1.4 -78.8 Ecuador|Ecuadorian
VE 7.1 -66 Venezuela|Venezuelan
UY -32.8 -56 Uruguay
PY -23.2 -58.4 Paraguay
BO -16.7 -64.7 Bolivia|Bolivian
CR 9.9 -84.2 Costa Rica|Costa Rican
PA 8.5 -80.1 Panama|Panamanian
GT 15.7 -90.4 Guatemala
DO 18.9 -70.5 Dominican Republic
CU 21.6 -79 Cuba|Cuban
JM 18.1 -77.3 Jamaica'''.split('\n'):
    c,a,o,w=l.split(' ',3); CC[c]=(float(a),float(o),w.split('|'))
W2C={w:c for c,v in CC.items() for w in v[2]}; WR='|'.join(re.escape(w) for w in sorted(W2C,key=len,reverse=True)); WRE=re.compile(r"(?<![\w.])("+WR+r"|US)(?![\w])"); W2C['US']='US'
# ---- Kinds of news
KR=[('law',r'sentenc|arrest|charg(ed|es) |pleads?|plead(ed)? guilty|guilty|sanction|extradit|indict|jail|prison|seiz|takedown|dismantl|disrupts? .*(gang|botnet|operation)|police|lawsuit|sues|fined|settle|court'),
('ransom',r'ransom|extort|lockbit|akira|qilin|play gang|clop|black basta'),('breach',r'breach|data (leak|theft|expos)|leak(s|ed)|stolen data|stole|steal(s|ing)? .*data|expos(es|ed) .*(data|records|customers|users)|personal (data|information)|records'),
('apt',r'\bapt\b|apt\d|state-(sponsored|backed|linked|aligned)|nation-state|espionage|cyberspies|spies|(china|russia|iran|north korea|dprk|pakistan|india|belarus|vietnam)[- ](nexus|linked|aligned|backed)|(chinese|russian|iranian|north korean) (state|hack|threat|spies|apt|actor)'),
('scam',r'phish|scam|social engineer|smish|vish|fraud|impersonat|clickfix|deepfake|lure|fake '),('ddos',r'ddos|denial[- ]of[- ]service'),
('vuln',r'vulnerab|cve-|zero-day|0-day|flaw|\bbug(s)?\b|exploit|\brce\b|bypass|patch|injection|overflow'),('patch',r'updates?\b|fix(es|ed)|security release|advisory|mitigat|hotfix'),
('malware',r'malware|trojan|backdoor|botnet|infostealer|stealer|worm|spyware|rootkit|loader|wiper|cryptominer|\brat\b|supply[- ]chain|npm|pypi|malicious'),('attack',r'attack|hack(ed|ers|s)?\b|intrusion|compromis|incident|outage|disrupt')]
KR=[(a,re.compile(b,re.I)) for a,b in KR]
def kind(t,d):
    for s in (t,d[:300]):
        for k,r in KR:
            if r.search(s): return k
    return 'research'
EXP=re.compile(r'actively exploit|exploited in (the wild|attacks)|under (active )?(attack|exploitation)|in-the-wild|zero-day|0-day|now exploit|being exploited|exploit(ing|ed) (by|a|new|critical)|mass exploitation',re.I)
UNV=re.compile(r'\b(alleg\w+|claims?|claimed|claiming|purported\w*|reportedly|rumou?r\w*|unconfirmed|so-called leak)\b',re.I)
# The app's own priority for a headline: 4 critical, 3 high, 2 medium, 1 low, 0 information
def prio(t,d,k,kev,cv):
    s=t+' '+d[:300]
    if any(c in kev for c in cv) or EXP.search(t) or EXP.search(d[:300]) and k in('vuln','patch','apt','malware'): return 4
    if k=='law' or k=='research': return 0
    if re.search(r'\bcritical\b|emergency|cvss.{0,12}(9|10)\.|unauthenticated|remote code execution|infrastructure|hospital|million',s,re.I): return 3
    if k in('ransom','breach','apt','ddos','attack'): return 3 if k in('ransom','apt') else 2
    return 2 if k in('vuln','malware','scam') else 1 if k=='patch' else 0
ORG=r'(hospital|health\w*|ministr\w+|government\w*|agenc\w+|compan\w+|firm\w*|bank\w*|telecom\w*|airline\w*|airport\w*|universit\w+|retail\w*|giant|utilit\w+|power|energy|military|defen[cs]e|parliament|cit(y|ies)|school\w*|users|customers|organi[sz]ations?|orgs|entities|businesses|officials|diplomat\w*|embass\w+|telco\w*|manufacturer\w*|maker|carmaker|insurer|railway|port|water|state|county|council|court|police|citizens|taxpayers|journalists|networks|systems|infrastructure|targets|victims|sector|industr\w+|media|broadcaster|operator\w*|provider\w*|targets)'
SEC=[('Health',r'hospital|health|medical|clinic|pharma|patient'),('Government',r'government|ministr|agenc(y|ies)|parliament|embass|diplomat|state department|council|county|municipal|city of|court|tax'),('Banking and money',r'\bbank|financ|crypto|exchange|insur|payment|fintech'),('Telecoms',r'telecom|telco|carrier|mobile operator|broadband'),('Energy and water',r'energy|power grid|utilit|oil|gas|water|nuclear|electric'),('Transport',r'airline|airport|railway|\bport\b|shipping|logistic|transport|aviation'),('Education',r'universit|school|college|student'),('Defence',r'military|defen[cs]e|army|navy|weapon'),('Technology',r'software|cloud|tech|saas|developer|it provider|msp|hosting|github|npm'),('Shops and food',r'retail|store|supermarket|food|restaurant|hotel|casino'),('Factories',r'manufactur|carmaker|industrial|factory|automotive'),('Media',r'media|news|broadcast|journalist')]
def sector(s):
    for n,r in SEC:
        if re.search(r,s,re.I): return n
    return ''
# ---- Threat groups, as MITRE ATT&CK describes them
GR=O.get('gr') or {}
def groups():
    global GR
    if GR.get('l') and NOW-GR.get('at',0)<6*86400: return
    try:
        o=J('https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack.json',t=240)['objects']; L=[]
        for g in o:
            if g.get('type')!='intrusion-set' or g.get('revoked') or g.get('x_mitre_deprecated'): continue
            d=txt(re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',re.sub(r'\(Citation:[^)]*\)','',g.get('description','')))); s=' '.join(re.split(r'(?<=[a-z\)])\. ',d)[:3]); q=next((e['external_id'] for e in g['external_references'] if e['source_name']=='mitre-attack'),'')
            m=re.search(r"(attributed to|linked to|associated with|based in|operat\w+ (out of|from)|sponsored by|on behalf of|is an? |suspected|likely|affiliated with|believed to)[^.]{0,70}?(?<![\w])("+WR+r")(?!\w)(?![- ](victims|targets|organi|entit|govern\w+ (and|agenc)|compan|speak))",s)
            c=W2C.get(m.group(3)) if m else ''
            if m and re.search(r'target|against|victim|attack(s|ed|ing)? ',s[m.start():m.start(3)]): c=''
            L.append([q,g['name'],[a for a in g.get('aliases',[]) if a!=g['name']][:14],c,cut(d,240)])
        GR={'at':int(NOW),'l':L}; ok('MITRE ATT&CK',1,len(L))
    except Exception as e: print('groups',e); ok('MITRE ATT&CK',0,len(GR.get('l',[])))
groups()
if 'MITRE ATT&CK' not in ST: ST['MITRE ATT&CK']=[1,GR.get('at',0),len(GR.get('l',[]))]
GN={}
for g in GR.get('l',[]):
    for a in [g[1]]+g[2]:
        if len(a)>=5 and not a.isalpha() or len(a)>=8: GN[a.lower()]=g
GNR=re.compile(r'(?<!\w)('+'|'.join(re.escape(a) for a in sorted(GN,key=len,reverse=True))+r')(?!\w)',re.I) if GN else None
ACT=r"(hackers?|hacking|apts?|threat (actors?|groups?|clusters?)|spies|cyberspies|spy|espionage|actors?|groups?|operatives|cyber\w*|crew|gang|intelligence|military|state|nation|government|IT workers?|campaign|malware|botnet)"
OR1=re.compile(r"(?<![\w.])("+WR+r")[- ](linked|nexus|aligned|backed|based|sponsored|affiliated|speaking|state[- ]\w+|government[- ]\w+)?[- ]?(\w+ ){0,2}?"+ACT,0)
OR2=re.compile(r"(hackers?|actors?|group|attack|campaign|activity)[^.]{0,40}(attributed|linked|tied|traced) to (the )?("+WR+r")(?!\w)",0)
BADT=re.compile(r"^('s)?\s*(-| )?(sanctions?|charges?|arrests?|warns?|seizes?|indicts?|extradites?|offers?|says?|bans?|cisa|police|court|judge|jury|authorities|lawmakers|senat\w+|sues|fines|orders|imposes|blames?|accuses?|official|national|man|woman|citizen|nationals|agencies warn|linked|nexus|aligned|backed|based|sponsored|speaking|state[- ]sponsored|hackers?|threat|apt|spies|cyberspies|espionage)",re.I)
PRE=re.compile(r"(target\w*|hit\w*|against|attack\w*( on| in| at)?|breach\w*|compromis\w*|hack\w*|across|spy\w* on|infiltrat\w*|strik\w+|disrupt\w*|victims in|\bin|\bat|affect\w*|leak\w*|expos\w*|and|,|including)\s+(the |several |multiple |major |\w+ )?$",re.I)
PR2=re.compile(r"(target(s|ed|ing)?|against|attack(s|ed|ing)? (on|in|against)|hit|hitting|breach(ed|ing)|compromis(ed|ing)|hack(ed|ing)|spy(ing)? on|infiltrat(ed|ing)|victims in)\s+(the |several |multiple |major |\w+ )?$",re.I)
ADJ={w for v in CC.values() for w in v[2][1:] if re.search(r'(an|ish|ese|ch|i|ic|man|se|ss|ian)$',w)}|{'US','U.S.','UK','Dutch','Thai','Greek','Czech'}
def places(t,d):
    s=t+'. '+d[:260]; org='';why='';act='';sp=[]
    if GNR:
        for m in GNR.finditer(s):
            g=GN[m.group(1).lower()]; act=g[1]
            if g[3]: org=g[3]; why='mitre'; break
    for r,i in((OR1,1),(OR2,4)):
        for m in r.finditer(s):
            c=W2C[m.group(i)]; tail=s[m.end(i):m.end(i)+30]
            if i==1 and not m.group(2) and not re.match(r"\s(\w+ )?(hack|threat|apt|spies|cyberspies|spy|espionage|IT worker|state[- ]|APT)",tail): continue
            sp.append(m.span(i))
            if not org or why=='mitre' and org==c: org=c; why='report'
    if not org:
        m=re.search(r"(?<![\w.])(Russian|Chinese|Iranian|North Korean|Belarusian) (cyber ?-?attack|cyberattacks|cyber operation|cyber campaign|hack|wiper|disinformation)",s)
        if m: org=W2C[m.group(1)]; why='report'; sp.append(m.span(1))
    T=[]; HIT=re.search(r'hit|breach|attack|hack|theft|ransom|stole|steal|leak|target|spy|spies|infect|compromis|outage|disrupt|data',t,re.I)
    for m in WRE.finditer(s):
        c=W2C[m.group(1)]
        if any(a<=m.start()<b for a,b in sp) or c==org or c in T: continue
        a=s[m.end():m.end()+40]; b=s[max(0,m.start()-40):m.start()]
        if BADT.match(a): continue
        if m.start()<len(t):
            if HIT and(PRE.search(b) or re.match(r"('s)?\s(?!industrial cyber|cyber)(\w+ ){0,2}"+ORG+r"\b",a,re.I) or re.match(r"[ ][a-z]",a) and m.group(1) in ADJ): T.append(c)
        # In the first lines only a plain "attacks on", "targeting" or "against" counts
        elif PR2.search(b): T.append(c)
    return org,why,act,T[:5]
# ---- Headlines. The last mark: o = official, v = the maker or its research team, p = press
FE=[('CISA','https://www.cisa.gov/cybersecurity-advisories/all.xml','o'),('CSA Singapore','https://www.csa.gov.sg/alerts-and-advisories/rss.xml','o'),('NCSC UK','https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml','o'),('CERT-EU','https://cert.europa.eu/publications/security-advisories-rss','o'),
('Microsoft MSRC','https://api.msrc.microsoft.com/update-guide/rss','v'),('Google Threat Intelligence','https://cloudblog.withgoogle.com/topics/threat-intelligence/rss/','v'),('Cisco Talos','https://blog.talosintelligence.com/rss/','v'),('CrowdStrike','https://www.crowdstrike.com/en-us/blog/feed','v'),('Unit 42','https://unit42.paloaltonetworks.com/feed/','v'),
('The Hacker News','https://feeds.feedburner.com/TheHackersNews','p'),('BleepingComputer','https://www.bleepingcomputer.com/feed/','p'),('Krebs on Security','https://krebsonsecurity.com/feed/','p'),('SecurityWeek','https://www.securityweek.com/feed/','p'),('Dark Reading','https://www.darkreading.com/rss.xml','p'),('The Register','https://www.theregister.com/security/headlines.atom','p'),('The Record','https://therecord.media/feed/','p'),('CyberScoop','https://cyberscoop.com/feed/','p'),('Help Net Security','https://www.helpnetsecurity.com/feed/','p'),('Infosecurity Magazine','https://www.infosecurity-magazine.com/rss/news/','p')]
def feed(f):
    n,u,k=f; b=get(u); L=[]
    try: r=X.fromstring(b)
    except X.ParseError:
        q=re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',b.decode('utf-8','replace')); r=X.fromstring(re.sub(r'&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)','&amp;',q).encode())
    for i in list(r.iter('item'))+list(r.iter('{http://www.w3.org/2005/Atom}entry')):
        def g(*a):
            for t in a:
                e=i.find(t) if ':' not in t else None
                if e is None: e=i.find('{http://www.w3.org/2005/Atom}'+t)
                if e is not None and (e.text or e.get('href')): return e.text if (e.text or '').strip() else e.get('href')
            return ''
        t=txt(g('title')); l=(g('link') or '').strip(); w=when(g('pubDate','published','updated')); up=when(g('updated'))
        if t and l.startswith('http') and w and w<NOW+7200 and NOW-w<21*86400 and not re.search(r'webinar|podcast|sponsored|product showcase|week in review|\[PDF',t,re.I): L.append([n,k,cut(t,220),l.split('?utm')[0],w,txt(g('description','summary','content'))[:700],up if up>w else 0])
    return sorted(L,key=lambda x:-x[4])[:12 if n=='Microsoft MSRC' else 40]
KEV=[]
try:
    for u in('https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json','https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json'):
        try: q=J(u); break
        except Exception as e: q=None
    KEV=q['vulnerabilities']; ok('CISA KEV',1,len(KEV))
except Exception as e: print('kev',e); ok('CISA KEV',0)
kev={v['cveID']:v for v in KEV}; kold={r[0] for r in O.get('v',[]) if r[8]}; kset=set(kev) or kold
N=[]
with F.ThreadPoolExecutor(8) as P:
    for f,r in [(f,P.submit(feed,f)) for f in FE]:
        try: l=r.result(); N+=l; ok(f[0],1,len(l))
        except Exception as e: print(f[0],str(e)[:90]); ok(f[0],0)
seen={}; NW=[]
bad=[f[0] for f in FE if not ST[f[0]][0]]
for n,k,t,u,w,d,up in N:
    if u in seen: continue
    seen[u]=1; kd=kind(t,d); cv=list(dict.fromkeys(c.upper() for c in re.findall(r'CVE-\d{4}-\d{4,7}',t+' '+d,re.I)))[:6]
    NW.append([t,u,n,k,w,up,kd,prio(t,d,kd,kset,cv),'e' if UNV.search(t) else 'o' if k=='o' else 'v' if k=='v' else 'p',cv]+[places(t,d),sector(t+' '+d[:200])])
for x in O.get('n',[]):
    if x[1] not in seen and NOW-x[4]<(21 if x[2] in bad else 14)*86400: seen[x[1]]=1; NW.append(x+[None,''])
NW.sort(key=lambda x:-x[4])
# ---- Reported attacks with a country: read from the headline and the first lines. Kept for 120 days
I={x[0]:x for x in O.get('i',[]) if NOW-x[3]<120*86400}
for x in NW:
    p=x[10]
    if not p or x[6] in('law','research','patch') or x[6]=='vuln' and not p[0] or re.search(r'flags|urges?|orders|adds|warns? of|roundup|other news|threatsday',x[0],re.I) and not p[0]: continue
    org,why,act,T=p
    if not T: continue
    I[x[1]]=[x[1],x[0],x[2],x[4],x[6],x[7],org,why,act,T,x[11],x[8]]
I=sorted(I.values(),key=lambda x:-x[3])[:700]
NW=[x[:10] for x in NW][:420]
# ---- Vulnerabilities: NIST NVD, CISA KEV, EPSS
OS=[('w',r'\bwindows\b|microsoft (office|exchange|sharepoint|edge|defender)|\bwin32\b'),('l',r'\blinux\b|kernel|ubuntu|debian|red hat|suse|fedora'),('m',r'\bmacos\b|mac os|\bapple\b'),('a',r'\bandroid\b'),('i',r'\bios\b|ipados|iphone')]
def osof(s,ven):
    s=s.lower(); r=''.join(k for k,p in OS if re.search(p,s))
    if 'i' in r and 'cisco' in s: r=r.replace('i','')
    return r
def impact(d,vec):
    d=d.lower()
    for n,r in [('Runs the attacker’s code',r'remote code execution|arbitrary code|execute (arbitrary )?(code|commands)|command injection|code injection|deseriali'),('Gets past the sign-in',r'authentication bypass|bypass (of )?authentication|improper authentication|missing authentication|without authentication'),('Gets higher rights',r'privilege|elevat'),('Reads or changes the database',r'sql injection'),('Runs a script in the browser',r'cross-site scripting|\bxss\b'),('Reads private files or data',r'information disclosure|path traversal|directory traversal|read arbitrary|sensitive information|disclos'),('Crashes or stops the service',r'denial[- ]of[- ]service|crash|resource exhaustion')]:
        if re.search(r,d): return n
    return ''
def row(c):
    i=c['id']; M=c.get('metrics',{}); m=None
    for k in('cvssMetricV40','cvssMetricV31','cvssMetricV30','cvssMetricV2'):
        if M.get(k): m=sorted(M[k],key=lambda q:q.get('type')!='Primary')[0]; break
    cd=m['cvssData'] if m else {}; sc=cd.get('baseScore'); d=next((q['value'] for q in c.get('descriptions',[]) if q['lang']=='en'),'')
    if c.get('vulnStatus')=='Rejected' or d.startswith('Rejected'): return None
    A=[a for q in c.get('affected',[]) for a in q.get('affectedData',[])]; vp=''
    if A: vp=(A[0].get('vendor') or '')+' '+(A[0].get('product') or ''); vp=re.sub(r'\bn/a\b','',vp).strip()
    if not vp:
        m2=re.search(r'cpe:2\.3:[aoh]:([^:]+):([^:]+)',json.dumps(c.get('configurations','')));  vp=(m2.group(1)+' '+m2.group(2)).replace('_',' ').replace('\\','') if m2 else ''
    R=c.get('references',[]); pt=next((q['url'] for q in R if 'Patch' in q.get('tags',[])),'') or next((q['url'] for q in R if 'Vendor Advisory' in q.get('tags',[])),'') or next((q['url'] for q in R if re.search(r'advisor|security|/releases/|/commit/|bulletin',q['url'])),'')
    pf=next(({'Patch':2}.get('Patch',1) for q in R if 'Patch' in q.get('tags',[]) or '/commit/' in q['url'] or '/releases/' in q['url']),0)
    k=kev.get(i); fx=re.search(r'(before|prior to|up to|through|fixed in|patched in)( version| and including)? v?([\w.\-]*\d[\w.\-]*)',d)
    return [i,sc,cd.get('version',''),int(when(c['published'])),int(when(c.get('lastModified'))),cut(txt(d),300),cut(vp,70),osof(d+' '+vp,vp),k['dateAdded'] if k else '',1 if k and k.get('knownRansomwareCampaignUse')=='Known' else 0,None,impact(d,cd.get('vectorString','')),pt[:200] if pt.startswith('http') else '',pf,cut(k['requiredAction'],220) if k else (fx.group(0)[:60] if fx else ''),cd.get('vectorString','')]
V={r[0]:r for r in O.get('v',[])}; days=dict(O.get('d') or {}); fresh=[]
def iso(t): return D.datetime.fromtimestamp(t,D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000')
try:
    a=0
    for z in range(4):
        q=J(f'https://services.nvd.nist.gov/rest/json/cves/2.0?resultsPerPage=2000&startIndex={a}&pubStartDate={iso(NOW-5*86400)}&pubEndDate={iso(NOW)}',t=90,n=3); fresh+=[v['cve'] for v in q['vulnerabilities']]; a+=2000
        if a>=q['totalResults']: break
        time.sleep(7)
    c={}
    for v in fresh:
        r=row(v)
        if not r: continue
        V[r[0]]=r; b=c.setdefault(iso(r[3])[:10],[0]*5); s=r[1]; b[4 if s is None else 0 if s>=9 else 1 if s>=7 else 2 if s>=4 else 3]+=1
    f=iso(NOW-5*86400)[:10]
    for k,b in c.items():
        if k>f or k not in days: days[k]=b
    ok('NIST NVD',1,len(fresh))
except Exception as e: print('nvd',e); ok('NIST NVD',0,len(fresh))
days={k:b for k,b in days.items() if k>iso(NOW-60*86400)[:10]}
RK=[v['cveID'] for v in sorted(KEV,key=lambda v:v['dateAdded'],reverse=True) if v['dateAdded']>iso(NOW-120*86400)[:10]]; ask=0
for c in RK:
    o=V.get(c); k=kev[c]
    if o and o[1] is not None and o[8] and NOW-o[3]>86400: continue
    if ask<45 and ST['NIST NVD'][0]:
        ask+=1; time.sleep(6.5)
        try:
            r=J('https://services.nvd.nist.gov/rest/json/cves/2.0?cveId='+c,t=40,n=1)['vulnerabilities']
            if r and row(r[0]['cve']): V[c]=row(r[0]['cve']); continue
        except Exception as e: print(c,str(e)[:60])
    if c not in V: V[c]=[c,None,'',when(k['dateAdded']),when(k['dateAdded']),cut(k['shortDescription'],300),cut(k['vendorProject']+' '+k['product'],70),osof(k['shortDescription']+' '+k['vendorProject']+' '+k['product'],''),k['dateAdded'],int(k.get('knownRansomwareCampaignUse')=='Known'),None,impact(k['shortDescription'],''),'',0,cut(k['requiredAction'],220),'']
for c,r in V.items():
    if c in kev and not r[8]: k=kev[c]; r[8]=k['dateAdded']; r[9]=int(k.get('knownRansomwareCampaignUse')=='Known'); r[14]=cut(k['requiredAction'],220)
V={c:r for c,r in V.items() if r[8]>iso(NOW-120*86400)[:10] or not r[8] and NOW-r[3]<9*86400}
try:
    L=[c for c,r in V.items() if r[8] or (r[1] or 0)>=7]; n=0
    for a in range(0,len(L),90):
        for e in J('https://api.first.org/data/v1/epss?limit=100&cve='+','.join(L[a:a+90]))['data']: V[e['cve']][10]=round(float(e['epss'])*100,1); n+=1
    ok('FIRST EPSS',1,n)
except Exception as e: print('epss',e); ok('FIRST EPSS',0)
# The app's own priority: 4 critical = known to be used in attacks, or a CVSS score from 9 that is likely to be used soon
def vp(r):
    s=r[1]
    return 4 if r[8] or (s or 0)>=9 and (r[10] or 0)>=10 else 3 if (s or 0)>=7 else 2 if (s or 0)>=4 else 1 if s else 0
A=sorted(V.values(),key=lambda r:(-vp(r),-(r[1] or 0) if not r[8] else 0,-r[3])); cnt={}; keep=[]
for r in A:
    p=vp(r); cnt[p]=cnt.get(p,0)+1
    if cnt[p]<={4:260,3:330,2:70,1:30,0:20}[p]: keep.append(r+[p])
V=sorted(keep,key=lambda r:-max(r[3],when(r[8]) if r[8] else 0))
# ---- Data leaks: Have I Been Pwned (CC BY 4.0)
B=O.get('b',[]); bm=O.get('bm',{})
try:
    L=J('https://haveibeenpwned.com/api/v3/breaches'); bm={}
    for x in L:
        if not x.get('IsSpamList'): bm[x['AddedDate'][:7]]=bm.get(x['AddedDate'][:7],0)+1
    bm=dict(sorted(bm.items())[-13:]); B=[[x['Title'],x['Domain'],x['BreachDate'],when(x['AddedDate']),x['PwnCount'],x['DataClasses'][:7],int(x['IsVerified'])] for x in sorted(L,key=lambda x:x['AddedDate'],reverse=True) if not x.get('IsSpamList') and not x.get('IsSensitive')][:40]; ok('Have I Been Pwned',1,len(L))
except Exception as e: print('hibp',e); ok('Have I Been Pwned',0)
# ---- Ransomware: only counts per day, country and group. The list itself stays with Ransomware.live, as its rules ask
R=O.get('r') or {'w':0,'d':{}}
try:
    L=J('https://api.ransomware.live/v2/recentvictims'); w=R['w']; m=w
    for x in L:
        t=when(x.get('discovered'))
        if t<=w: continue
        m=max(m,t); b=R['d'].setdefault(iso(t)[:10],[0,{},{}]); b[0]+=1
        for i,k in((1,'country'),(2,'group')):
            q=(x.get(k) or '')[:30]
            if q: b[i][q]=b[i].get(q,0)+1
    R['w']=m; R['f']=R.get('f') or min(R['d']); R['d']={k:b for k,b in R['d'].items() if k>iso(NOW-60*86400)[:10]}; ok('Ransomware.live',1,len(L))
except Exception as e: print('ransom',e); ok('Ransomware.live',0)
km={}
for v in KEV: km[v['dateAdded'][:7]]=km.get(v['dateAdded'][:7],0)+1
km=dict(sorted(km.items())[-13:]) or O.get('km',{})
# ---- People: the open networks Mastodon and Bluesky. X asks money for reading by program, so the page only links there
S=[]
MA=[('Kevin Beaumont','cyberplace.social','GossiTheDog','Researcher'),('Brian Krebs','infosec.exchange','briankrebs','Reporter'),('Catalin Cimpanu','mastodon.social','campuscodi','Reporter'),('BSI CERT-Bund','social.bund.de','certbund','National agency'),('Shadowserver','infosec.exchange','shadowserver','Threat research'),('Taggart','infosec.exchange','mttaggart','Researcher'),('SANS ISC','infosec.exchange','sans_isc','Threat research')]
def masto(m):
    i=J(f'https://{m[1]}/api/v1/accounts/lookup?acct={m[2]}')['id']; return [[m[0],m[3],'Mastodon',p['url'],when(p['created_at']),cut(txt(p['content']),260),when(p.get('edited_at') or '')] for p in J(f'https://{m[1]}/api/v1/accounts/{i}/statuses?limit=12&exclude_replies=true&exclude_reblogs=true') if p.get('url') and txt(p['content'])]
BS=[('Cisco Talos','talosintelligence.com','Vendor'),('NCSC UK','ncsc.gov.uk','National agency'),('Malwarebytes','malwarebytes.com','Vendor'),('Kevin Beaumont','doublepulsar.com','Researcher')]
def sky(m):
    return [[m[0],m[2],'Bluesky','https://bsky.app/profile/'+m[1]+'/post/'+p['post']['uri'].split('/')[-1],when(re.sub(r'\.\d+','',p['post']['record']['createdAt'])),cut(txt(p['post']['record'].get('text','')),260),0] for p in J('https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?limit=15&filter=posts_no_replies&actor='+m[1]).get('feed',[]) if not p.get('reason') and p['post']['record'].get('text')]
SR=re.compile(r'cve-|vulnerab|exploit|ransom|malware|phish|breach|hack|patch|zero-?day|attack|threat|botnet|security|backdoor|leak|scam|apt|cyber',re.I)
with F.ThreadPoolExecutor(6) as P:
    for m,r in [(m,P.submit(masto,m)) for m in MA]+[(m,P.submit(sky,m)) for m in BS]:
        try: S+=r.result()
        except Exception as e: print(m[0],str(e)[:80])
S=[s for s in S if SR.search(s[5]) and NOW-s[4]<14*86400]; ok('Mastodon, Bluesky',bool(S),len(S)); S=sorted(S,key=lambda s:-s[4])[:90] or O.get('s',[])
# ---- Newest versions of the open tools
T=O.get('t') or {}
if (NOW-T.get('at',0)>20*3600 or not T.get('x')) and os.environ.get('GH_TOKEN'):
    for r in 'wireshark/wireshark nmap/nmap zaproxy/zaproxy CISOfy/lynis rapid7/metasploit-framework objective-see/LuLu objective-see/KnockKnock emanuele-f/PCAPdroid celzero/rethink-app termux/termux-app MaintainTeam/Hypatia Kunzisoft/KeePassDX keepassxreboot/keepassxc bitwarden/clients VirusTotal/yara OISF/suricata snort3/snort3 zeek/zeek volatilityfoundation/volatility3 sleuthkit/autopsy NationalSecurityAgency/ghidra greenbone/openvas-scanner MISP/MISP OpenCTI-Platform/opencti beemdevelopment/Aegis mvt-project/mvt M66B/NetGuard safing/portmaster wazuh/wazuh fail2ban/fail2ban veracrypt/VeraCrypt aquasecurity/trivy sqlmapproject/sqlmap'.split():
        try:
            q=urllib.request.Request(f'https://api.github.com/repos/{r}/releases/latest',headers={'User-Agent':UA,'Authorization':'Bearer '+os.environ['GH_TOKEN']})
            j=json.load(urllib.request.urlopen(q,timeout=20)); v,d=j['tag_name'],j['published_at'][:10]
            m=re.search(r'\d+([._]\d+)+',v); T[r.split('/')[1]]=[(m.group(0) if m else v).replace('_','.'),d]
        except Exception as e: print(r,str(e)[:60])
    T['at']=int(NOW); T['x']=1
    for k in('wireshark','nmap','metasploit-framework','sqlmap'):
        if k in T and not T[k][1]: del T[k]
assert NW and V, 'nothing read'
json.dump({'at':int(NOW),'n':NW,'i':I,'v':V,'b':B,'bm':bm,'km':km,'r':R,'d':days,'s':S,'t':T,'gr':GR,'c':{c:[v[0],v[1]] for c,v in CC.items()},'st':ST},open(out+'/cyber.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(NW),'news',len(I),'attacks',len(V),'cves',len(S),'posts',os.path.getsize(out+'/cyber.json'),{k:v for k,v in ST.items() if not v[0]})
