"""Status of websites, services and game servers for Jed TemPad: writes status.json.
Official status pages come first. Besides, this computer (a GitHub runner) opens each website once: that is one look from one place, not proof for the world.
python3 tools/status.py OUTDIR OLDDIR [airports.json]"""
import sys,os,re,json,time,ssl,socket,urllib.request,urllib.error,urllib.parse,html,datetime as D,concurrent.futures as F
import xml.etree.ElementTree as X
out,old=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True); NOW=time.time(); UA='Mozilla/5.0 (compatible; JedTemPad/1.0; +https://github.com/N30nova/jed-tempad)'
try: O=json.load(open(old+'/status.json'))
except Exception: O={}
OS={s['id']:s for s in O.get('s',[])}; DAY=time.strftime('%Y-%m-%d',time.gmtime(NOW))
def get(u,t=25,n=2):
    for k in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept':'*/*','Accept-Language':'en'}),timeout=t).read()
        except Exception as e: er=e; time.sleep(2)
    raise er
def J(u): return json.loads(get(u))
def ts(s):
    if s in(None,''): return 0
    if isinstance(s,(int,float)): return int(s/1000 if s>2e10 else s)
    try:
        d=D.datetime.fromisoformat(re.sub(r'\.\d+','',str(s)).replace('Z','+00:00')); return int((d if d.tzinfo else d.replace(tzinfo=D.timezone.utc)).timestamp())
    except Exception: return 0
def cut(s,n=260): s=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip().replace('**',''); return s if len(s)<=n else s[:n].rsplit(' ',1)[0]+'…'
# 0 works, 1 partly, 2 major trouble, 3 off, 4 planned work, 5 not known
CS={'operational':0,'degraded_performance':1,'partial_outage':1,'major_outage':2,'full_outage':3,'under_maintenance':4}; IM={'none':1,'minor':1,'major':2,'critical':2,'maintenance':4}
def res(c,comp=(),inc=(),mt=(),last=None,up=0,note=''): return {'c':c,'p':list(comp)[:14],'i':list(inc)[:6],'m':sorted(mt,key=lambda m:m[1])[:5],'l':last,'u':up or int(NOW),'n':note}
def inc(t,a,b,u,x='',g=''): return [cut(t,150),a,b,u,cut(x),g]
# ---- The usual kind of status page (Atlassian Statuspage and those that answer in the same way). pick = only parts with these words
def page(base,pick=None,hist=True):
    j=J(base+'/api/v2/summary.json'); C=j.get('components') or []; G={c['id']:c['name'] for c in C if c.get('group')}
    P=[c for c in C if not c.get('group')]
    if pick: P=[c for c in P if re.search(pick,G.get(c.get('group_id'),'')+' '+c['name'],re.I)]
    bad=[[(G[c['group_id']]+': ' if c.get('group_id') in G and not pick else '')+c['name'],CS.get(c['status'],5)] for c in P if c['status']!='operational']
    I=[inc(i['name'],ts(i.get('started_at') or i['created_at']),0,i.get('shortlink') or base,(i.get('incident_updates') or [{}])[0].get('body','')) for i in j.get('incidents') or [] if not pick or re.search(pick,json.dumps(i),re.I)]
    M=[[cut(m['name'],150),ts(m.get('scheduled_for')),ts(m.get('scheduled_until')),m.get('shortlink') or base] for m in j.get('scheduled_maintenances') or [] if not pick or re.search(pick,json.dumps(m),re.I)]; M=[m for m in M if m[1]<NOW+14*86400]
    s=[b[1] for b in bad if b[1]!=5]; n=max(1,len(P)); c=0
    if s:
        # One broken part of many is a partial problem. Only when most parts are down is the service itself down
        hard=sum(x in(2,3) for x in s); c=3 if hard>=n*.8 else 2 if hard>=max(1,n*.3) else 4 if all(x==4 for x in s) else 1
    if c in(0,4) and I: c=1; 
    im=(j.get('status') or {}).get('indicator')
    if not pick and im in('major','critical') and c<2: c=2
    if any(m[1]<=NOW<=m[2] for m in M) and c==0: c=4
    L=None
    if hist:
        try:
            q=[i for i in J(base+'/api/v2/incidents.json').get('incidents',[]) if (i.get('impact') or 'none')!='maintenance' and (not pick or re.search(pick,json.dumps(i),re.I))]
            if q: i=q[0]; L=inc(i['name'],ts(i.get('started_at') or i['created_at']),ts(i.get('resolved_at')),i.get('shortlink') or base,(i.get('incident_updates') or [{}])[0].get('body',''))
        except Exception as e: print(base,'history',str(e)[:60])
    return res(c,bad,I,M,L,0)
def google(base):
    L=J(base+'/incidents.json'); op=[i for i in L if not i.get('end')]; f=lambda i:inc(re.sub(r'^.*?Title\W+|\*\*Description.*','',(i.get('external_desc') or '').replace('\n',' ')),ts(i['begin']),ts(i.get('end')),base+'/'+(i.get('uri') or ''),(i.get('most_recent_update') or {}).get('text',''),', '.join(x.get('title','') for x in (i.get('currently_affected_locations') or [])[:6]))
    c=0 if not op else 2 if any(i.get('severity')=='high' and i.get('status_impact')=='SERVICE_OUTAGE' for i in op) else 1
    return res(c,[[p['title'],1] for i in op for p in i.get('affected_products',[])],[f(i) for i in op],(),f(L[0]) if L else None)
def apple():
    S=json.loads(re.sub(r'^\w+\(|\);?\s*$','',get('https://www.apple.com/support/systemstatus/data/system_status_en_US.js').decode()))['services']; P=[];I=[];M=[];L=[]
    for s in S:
        for e in s['events']:
            a,b=ts(e.get('epochStartDate')),ts(e.get('epochEndDate')); r=inc(s['serviceName']+': '+(e.get('usersAffected') or ''),a,b,'https://www.apple.com/support/systemstatus/',e.get('message',''))
            if e.get('statusType')=='Maintenance': M.append([s['serviceName'],a,b,r[3]]) if b>NOW or not b else None
            elif e.get('eventStatus') in('resolved','completed'): L.append(r)
            else: P.append([s['serviceName'],2 if e.get('statusType')=='Outage' else 1]); I.append(r)
    return res(0 if not P else 2 if len(P)>len(S)*.3 else 1,P,I,M,max(L,key=lambda x:x[1]) if L else None)
PSR=[]
def psn():
    P={};I={};n=0
    for r in('SCEA','SCEE','SCEJA'):
        j=J('https://status.playstation.com/data/statuses/region/'+r+'.json')
        for c in j['countries']:
            n+=1; B=c['status']+[x for s in c['services'] for x in s['status']]; B=[x for x in B if x.get('statusType')!='Maintenance' or True]
            if B:
                k=4 if all(x.get('statusType')=='Maintenance' for x in B) else 1; PSR.append([c['countryCode'],k,[s['serviceName'] for s in c['services'] if s['status']] or ['All']])
                for s in c['services']:
                    for x in s['status']: P[s['serviceName']]=k; I[x['statusId']]=inc(s['serviceName']+': '+x.get('statusType',''),ts(x.get('startDate')),0,'https://status.playstation.com/','','')
                for x in c['status']: I[x['statusId']]=inc(x.get('statusType',''),ts(x.get('startDate')),0,'https://status.playstation.com/')
    for k in I: I[k][5]=', '.join(sorted(r[0] for r in PSR))[:120]
    # Trouble in a few countries is trouble in a few countries
    return res(0 if not PSR else 4 if all(r[1]==4 for r in PSR) else 2 if len(PSR)>n*.6 else 1 if len(PSR)>2 else 0,P.items() and [[a,b] for a,b in P.items()],list(I.values()))
def xbox():
    r=X.fromstring(get('https://xnotify.xboxlive.com/servicestatusv6/US/en-US')); P=[];I=[];n=0
    for c in list(r.iter('Category')):
        for s in c.iter('Scenario'):
            n+=1; k=s.find('Status/Id'); nm=s.findtext('Name') or ''
            if k is not None and k.text not in('1',None):
                P.append([(c.findtext('Name') or '')+': '+nm,2 if (s.findtext('Status/Name') or '').lower()=='major' or k.text=='3' else 1])
                for i in s.iter('Incident'): I.append(inc(nm,ts(i.findtext('Begin')),0,'https://support.xbox.com/en-US/xbox-live-status',(i.findtext('Stage/Message') or i.findtext('Description') or '')))
    return res(0 if not P else 2 if sum(p[1]==2 for p in P)>n*.4 else 1,P,I,(),None,ts(r.findtext('Status/Overall/LastUpdated')))
def nin():
    j=json.loads(get('https://www.nintendo.co.jp/netinfo/en_US/status.json').decode('utf-8-sig')); A=[];M=[]; u='https://www.nintendo.co.jp/netinfo/en_US/index.html'
    def t(s):
        m=re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})[ ,]+(\d{1,2}) ?:(\d\d)\s*(am|pm)?',s or '',re.I) 
        if m: mo,d,y,h,mi,ap=m.groups()
        else:
            m=re.search(r'([A-Z][a-z]+) (\d+), (\d{4})[ ,]+(\d{1,2}) ?:(\d\d)\s*(am|pm)?',s or '',re.I)
            if not m: return 0
            mo=D.datetime.strptime(m[1][:3],'%b').month; d,y,h,mi,ap=m.groups()[1:]
        h=int(h)%12+(12 if (ap or '').lower()=='pm' else 0) if ap else int(h)
        from zoneinfo import ZoneInfo
        return int(D.datetime(int(y),int(mo),int(d),h,int(mi),tzinfo=ZoneInfo('America/Los_Angeles')).timestamp())
    sw=lambda x:'switch' in json.dumps(x.get('platform_image') or x.get('platform') or 'switch').lower()
    for s in j.get('operational_statuses') or []:
        if sw(s): A.append(inc(s.get('software_title') or s.get('title') or 'Nintendo Switch Online',t(s.get('begin') or s.get('utc_del_time') and ''),t(s.get('end')),u,s.get('message','')+' '+str(s.get('event_status') or ''),))
    for s in j.get('temporary_maintenances') or []:
        if sw(s) and str(s.get('event_status'))!='3': M.append([cut(s.get('software_title') or 'Nintendo Switch Online',120),t(s.get('begin')),t(s.get('end')),u])
    M=[m for m in M if not m[2] or m[2]>NOW]; A=[a for a in A if not a[2] or a[2]>NOW]
    return res(1 if A else 4 if any(m[1] and m[1]<=NOW for m in M) else 0,(),A,M)
def riot(pre,R,url):
    P=[];I=[];M=[];b=[]
    for k,n in R:
        j=J(f'https://{pre}.secure.dyn.riotcdn.net/channels/public/x/status/{k}.json'); en=lambda l:next((x['content'] for x in l if x['locale'] in('en_SG','en_US','en_GB')),l[0]['content'] if l else '')
        # An incident without an end that is weeks old is a notice, not an outage
        for i in j.get('incidents') or []:
            if NOW-ts(i['created_at'])>21*86400: continue
            lv={'critical':2,'warning':1}.get(i.get('incident_severity'),1); 
            pt=i.get('platforms') or []; I.append(inc(en(i['titles']),ts(i['created_at']),0,url,en(i['updates'][0]['translations']) if i.get('updates') else '',n)); P.append([n+': '+en(i['titles']),lv]); b.append([k,1,[en(i['titles'])]])
        for m in j.get('maintenances') or []:
            on=m.get('maintenance_status')=='in_progress'; w=re.search(r'(\d\d)/(\d\d)/(\d{4}) (\d\d):(\d\d) GMT(\+\d\d)?',next((x['content'] for x in m['titles'] if x['locale']=='en_GB'),'')); z=0
            if w: z=int(D.datetime(int(w[3]),int(w[2]),int(w[1]),int(w[4]),int(w[5]),tzinfo=D.timezone.utc).timestamp()-int(w[6] or 0)*3600)
            if not on and z and z<NOW-7200: continue
            M.append([n+': '+cut(en(m['titles']),110),z or ts(m['created_at']),0,url]); b.append([k,4,[]]) if on else None
    u={}; I=[i for i in I if not (i[0] in u or u.update({i[0]:1}))] if False else I
    c=0 if not b else 4 if all(x[1]==4 for x in b) else 1
    RIO.extend([pre]+x for x in b); return res(c,P,I,M)
RIO=[]
def roblox():
    j=J('http://hostedstatus.com/1.0/status/59db90dbcdeb2f04dadcf16d')['result']; k=lambda n:0 if n<=100 else 4 if n==200 else 1 if n in(300,400) else 2 if n==500 else 1
    P=[[g['name']+': '+c['name'],k(c['status_code'])] for g in j['status'] for c in g.get('containers') or [g] if c['status_code']>100]; I=[inc(i['name'],ts(i.get('datetime_open')),0,'https://status.roblox.com/',(i.get('messages') or [{}])[-1].get('details','')) for i in j.get('incidents') or []]; m=j.get('maintenance') or {}
    M=[[i['name'],ts(i.get('datetime_planned_start')),ts(i.get('datetime_planned_end')),'https://status.roblox.com/'] for i in (m.get('active') or [])+(m.get('upcoming') or [])]
    return res(k(j['status_overall']['status_code']) or (1 if I else 0),P,I,M)
def msft():
    L=J('https://status.cloud.microsoft/api/posts/m365Consumer'); P=[];I=[]
    for s in L:
        if (s.get('Status') or 'Operational').lower()!='operational': P.append([s['ServiceDisplayName'],1]); I.append(inc(s['ServiceDisplayName']+': '+(s.get('Title') or s['Status']),ts(s.get('AuthoredDateTime')) if not str(s.get('AuthoredDateTime')).startswith('0001') else 0,0,'https://status.cloud.microsoft/',s.get('Message') or ''))
    return res(0 if not P else 2 if len(P)>len(L)*.5 else 1,P,I,(),None,ts(L[0].get('LastUpdatedTime')) if L else 0)
def azure():
    r=X.fromstring(get('https://azure.status.microsoft/en-us/status/feed/')); I=[inc(i.findtext('title'),int(NOW),0,i.findtext('link') or 'https://azure.status.microsoft/',i.findtext('description')) for i in r.iter('item')]; return res(1 if I else 0,(),I)
AWR=[]
def aws():
    L=json.loads(get('https://health.aws.amazon.com/public/currentevents').decode('utf-16')); I=[];P=[]
    for e in L:
        rg=e['arn'].split(':')[3]; a=ts(int(e['date'])); q=e.get('event_log') or [{}]; I.append(inc((e.get('region_name') or 'Global')+': '+e['service_name']+', '+e['summary'],a,0,'https://health.aws.amazon.com/health/status',q[-1].get('message',''),e.get('region_name') or '')); k={'1':1,'2':1,'3':2}.get(str(e.get('status')),1); P.append([(e.get('region_name') or 'Global')+': '+e['service_name'],k]); AWR.append([rg,k,e['service_name'],e.get('region_name') or ''])
    return res(1 if L else 0,P,sorted(I,key=lambda i:-i[1]))
def meta():
    L=J('https://metastatus.com/data/orgs.json'); P=[[o['name']+': '+s['name'],1] for o in L for s in o.get('services',[]) if s.get('status') and not re.search('no known',s['status'],re.I)]
    return res(5,P,[],(),None,0,'biz')
CFR=[]
def cf():
    j=J('https://www.cloudflarestatus.com/api/v2/summary.json'); r=page('https://www.cloudflarestatus.com'); city=re.compile(r'^(.*) - \(([A-Z]{3})\)$')
    for c in j['components']:
        m=city.match(c['name'])
        if m and c['status']!='operational': CFR.append([m[2],CS.get(c['status'],5),m[1]])
    g=[c for c in j['components'] if not city.match(c['name']) and not c.get('group')]; b=[[c['name'],CS.get(c['status'],5)] for c in g if c['status']!='operational']
    r['p']=b[:12]; r['c']=1 if b or r['i'] else 0; r['m']=[]; return r
# ---- id, name, kind (w website, g game), page to open, official status page, reader, words for the search at Downdetector
S=[('google','Google','w','https://www.google.com/','https://www.google.com/appsstatus/dashboard/',lambda:google('https://www.google.com/appsstatus/dashboard')),('youtube','YouTube','w','https://www.youtube.com/','',None),('facebook','Facebook','w','https://www.facebook.com/','https://metastatus.com/',meta),('instagram','Instagram','w','https://www.instagram.com/','https://metastatus.com/',meta),('whatsapp','WhatsApp','w','https://web.whatsapp.com/','https://metastatus.com/',meta),('telegram','Telegram','w','https://web.telegram.org/','',None),('discord','Discord','w','https://discord.com/','https://discordstatus.com/',lambda:page('https://discordstatus.com')),('x','X','w','https://x.com/','https://docs.x.com/status',None),('tiktok','TikTok','w','https://www.tiktok.com/','',None),('reddit','Reddit','w','https://www.reddit.com/','https://www.redditstatus.com/',lambda:page('https://www.redditstatus.com')),
('microsoft','Microsoft','w','https://www.microsoft.com/','https://status.cloud.microsoft/',msft),('apple','Apple','w','https://www.apple.com/','https://www.apple.com/support/systemstatus/',apple),('github','GitHub','w','https://github.com/','https://www.githubstatus.com/',lambda:page('https://www.githubstatus.com')),('cloudflare','Cloudflare','w','https://www.cloudflare.com/','https://www.cloudflarestatus.com/',cf),('aws','Amazon Web Services','w','https://aws.amazon.com/','https://health.aws.amazon.com/health/status',aws),('gcp','Google Cloud','w','https://cloud.google.com/','https://status.cloud.google.com/',lambda:google('https://status.cloud.google.com')),('azure','Microsoft Azure','w','https://azure.microsoft.com/','https://azure.status.microsoft/',azure),('chatgpt','ChatGPT','w','https://chatgpt.com/','https://status.openai.com/',lambda:page('https://status.openai.com')),('claude','Claude','w','https://claude.ai/','https://status.claude.com/',lambda:page('https://status.claude.com')),('zoom','Zoom','w','https://zoom.us/','https://www.zoomstatus.com/',lambda:page('https://status.zoom.us')),
('twitch','Twitch','w','https://www.twitch.tv/','https://status.twitch.com/',lambda:page('https://status.twitch.com')),('netflix','Netflix','w','https://www.netflix.com/','https://help.netflix.com/en/is-netflix-down',None),('spotify','Spotify','w','https://open.spotify.com/','',None),('dropbox','Dropbox','w','https://www.dropbox.com/','https://status.dropbox.com/',lambda:page('https://status.dropbox.com')),('singpass','Singpass','w','https://www.singpass.gov.sg/','',None),
('steam','Steam','g','https://store.steampowered.com/','',None),('psn','PlayStation Network','g','https://www.playstation.com/','https://status.playstation.com/',psn),('xbox','Xbox','g','https://www.xbox.com/','https://support.xbox.com/en-US/xbox-live-status',xbox),('nintendo','Nintendo Switch Online','g','https://www.nintendo.com/','https://www.nintendo.co.jp/netinfo/en_US/index.html',nin),('epic','Epic Games Store','g','https://store.epicgames.com/','https://status.epicgames.com/',lambda:page('https://status.epicgames.com','Epic Games Store|Epic Online Services|Account')),('fortnite','Fortnite','g','https://www.fortnite.com/','https://status.epicgames.com/',lambda:page('https://status.epicgames.com','Fortnite')),('rocket','Rocket League','g','https://www.rocketleague.com/','https://status.epicgames.com/',lambda:page('https://status.epicgames.com','Rocket League')),
('valorant','VALORANT','g','https://playvalorant.com/','https://status.riotgames.com/valorant',lambda:riot('valorant',[('ap','Asia Pacific'),('na','North America'),('eu','Europe'),('kr','Korea'),('br','Brazil'),('latam','Latin America')],'https://status.riotgames.com/valorant')),('lol','League of Legends','g','https://www.leagueoflegends.com/','https://status.riotgames.com/lol',lambda:riot('lol',[('sg2','Singapore'),('na1','North America'),('euw1','Europe West'),('eun1','Europe East'),('jp1','Japan'),('br1','Brazil')],'https://status.riotgames.com/lol')),('roblox','Roblox','g','https://www.roblox.com/','https://status.roblox.com/',roblox),('minecraft','Minecraft','g','https://www.minecraft.net/','',None),('pogo','Pokémon GO','g','https://pokemongolive.com/','',None),('cod','Call of Duty','g','https://www.callofduty.com/','https://support.activision.com/onlineservices',None),('ow','Overwatch 2','g','https://overwatch.blizzard.com/','',None),('genshin','Genshin Impact','g','https://genshin.hoyoverse.com/','',None),('faceit','EA (Apex, FC)','g','https://www.ea.com/','',None)]
S=[s if s[0]!='faceit' else ('ea',)+s[1:] for s in S]
S.append(('helldivers','Helldivers 2','g','https://www.playstation.com/games/helldivers-2/','',None))
PL={'steam':730}
# No official page a program can read: here the game server itself is asked, and Steam for the number of players
GS={'helldivers':('https://api.live.prod.thehelldiversgame.com/api/WarSeason/current/WarID',553850)}
# ---- Our own look at the website: address lookup, certificate, answer and time
def look(u):
    h=urllib.parse.urlparse(u).hostname; r={'t':int(NOW),'e':'','h':0,'ms':0,'x':0}; ip=None
    try: ip=socket.getaddrinfo(h,443)[0][4][0]
    except Exception: r['e']='dns'; return r
    if not os.environ.get('HTTPS_PROXY'):
        try:
            with socket.create_connection((h,443),timeout=10) as s:
                with ssl.create_default_context().wrap_socket(s,server_hostname=h) as w: r['x']=int(ssl.cert_time_to_seconds(w.getpeercert()['notAfter']))
        except ssl.SSLCertVerificationError as e: r['e']='tls'; return r
        except Exception as e: r['e']='time' if 'timed out' in str(e) else 'conn'
    a=time.time()
    try: q=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko; JedTemPad status check) Chrome/142.0 Safari/537.36','Accept-Language':'en'}),timeout=20); r['h']=q.status; q.read(2000); r['e']=''
    except urllib.error.HTTPError as e: r['h']=e.code; r['e']='5xx' if e.code>=500 else ''
    except Exception as e: r['e']='time' if 'timed out' in str(e) else r['e'] or 'conn'
    r['ms']=int((time.time()-a)*1000); return r
def one(s):
    i,n,k,u,pg,f=s; home=u; u=GS[i][0] if i in GS else u; o=OS.get(i,{}); w=look(u)
    if w['e']: time.sleep(4); w=look(u)
    r=None; er=0
    if f:
        try: r=f()
        except Exception as e: print(i,str(e)[:100]); er=1
    biz=bool(r and r['n']=='biz')
    if r is None or biz:
        # Without an official page only this one look remains. No answer here does not mean that it is down everywhere
        c=5 if w['e'] in('dns','time','conn','tls') else 1 if w['e']=='5xx' else 0; b=r; r=res(c)
        if biz: r['p']=b['p']
    z=dict(r,id=i,name=n,k=k,url=home,pg=pg,off=1 if f and not er and not biz else 0,er=er,biz=int(biz),w=w); d=o.get('d') or {}; q=d.get(DAY,[0,0,0]); ok=0 if w['e'] else 1; q=[q[0]+1,q[1]+ok,q[2]+(1 if r['c'] in(2,3) else 0)]; d[DAY]=q; z['d']={a:b for a,b in sorted(d.items())[-90:]}
    # The last trouble, kept from run to run
    L=r.get('l') or o.get('l')
    if r['i']: L=r['i'][0]
    z['l']=L; z['sc']=o.get('sc',int(NOW)) if o.get('c')==r['c'] else int(NOW); z['pc']=o.get('c') if o.get('c')!=r['c'] else o.get('pc')
    if i in GS:
        z['gs']=1; z['lu']=GS[i][0]
        try: z['pp']=J(f'https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={GS[i][1]}')['response'].get('player_count')
        except Exception: pass
    if i in PL:
        try: z['pl']=J(f'https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={PL[i]}')['response'].get('player_count')
        except Exception: pass
    return z
with F.ThreadPoolExecutor(8) as P: R=list(P.map(one,S))
# ---- Places on the Earth: only what an official page names itself
M=[]; AW={'us-east-1':(38.9,-77.4),'us-east-2':(40.1,-82.9),'us-west-1':(37.4,-121.9),'us-west-2':(45.8,-119.7),'ca-central-1':(45.5,-73.6),'ca-west-1':(51,-114),'sa-east-1':(-23.5,-46.6),'eu-west-1':(53.3,-6.3),'eu-west-2':(51.5,-.1),'eu-west-3':(48.9,2.4),'eu-central-1':(50.1,8.7),'eu-central-2':(47.4,8.5),'eu-north-1':(59.3,17.9),'eu-south-1':(45.5,9.2),'eu-south-2':(41.6,-.9),'af-south-1':(-33.9,18.4),'me-south-1':(26.1,50.5),'me-central-1':(24.4,54.5),'il-central-1':(32.1,34.8),'ap-south-1':(19.1,72.9),'ap-south-2':(17.4,78.5),'ap-southeast-1':(1.35,103.8),'ap-southeast-2':(-33.9,151.2),'ap-southeast-3':(-6.2,106.8),'ap-southeast-4':(-37.8,145),'ap-southeast-5':(3.1,101.7),'ap-southeast-7':(13.8,100.5),'ap-northeast-1':(35.6,139.7),'ap-northeast-2':(37.5,127),'ap-northeast-3':(34.7,135.5),'ap-east-1':(22.3,114.2),'ap-east-2':(25,121.5),'mx-central-1':(20.6,-100.4)}
for rg,k,sv,nm in AWR:
    if rg in AW: M.append(['aws',nm or rg,AW[rg][0],AW[rg][1],k,sv])
try: AP={a[3]:(a[1],a[2],a[5]) for a in json.load(open(sys.argv[3]))['l'] if a[3]}
except Exception as e: print('airports',e); AP={}
for c,k,nm in CFR:
    if c in AP: M.append(['cloudflare',nm,round(AP[c][0],2),round(AP[c][1],2),k,''])
RG={'ap':(1.3,103.8),'na':(39,-98),'eu':(50,10),'kr':(37.5,127),'br':(-15,-50),'latam':(0,-75),'sg2':(1.3,103.8),'na1':(39,-98),'euw1':(50,5),'eun1':(54,20),'jp1':(36,138),'br1':(-15,-50)}; NM={'ap':'Asia Pacific','na':'North America','eu':'Europe','kr':'Korea','br':'Brazil','latam':'Latin America','sg2':'Singapore','na1':'North America','euw1':'Europe West','eun1':'Europe East','jp1':'Japan','br1':'Brazil'}
for pre,k,c,t in RIO: M.append(['valorant' if pre=='valorant' else 'lol',NM[k],RG[k][0],RG[k][1],c,(t or [''])[0]])
CN=[[c,k,'psn',', '.join(v)[:90]] for c,k,v in PSR]
assert sum(1 for r in R if r['off'])>8,'too few pages answered'
json.dump({'at':int(NOW),'since':O.get('since') or DAY,'s':R,'m':M,'cn':CN},open(out+'/status.json','w'),ensure_ascii=False,separators=(',',':'))
for r in R: print(r['c'],r['id'],'official' if r['off'] else '-',r['w']['h'],r['w']['e'],r['w']['ms'],r['w']['x'] and time.strftime('%F',time.gmtime(r['w']['x'])),[p for p in r['p']][:3],[i[0][:60] for i in r['i']][:2],[m[0][:40] for m in r['m']][:1],(r['l'] or [''])[0][:50])
print(len(M),M[:3],CN[:4],os.path.getsize(out+'/status.json'))
