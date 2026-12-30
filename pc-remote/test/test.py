"""Starts PC Remote and the watching window, then checks every order end to end. Usage: test.py PROGRAM"""
import subprocess, sys, time, json, os, tempfile, re, urllib.request, base64, hashlib, socket, threading
from client import Phone
exe = sys.argv[1:]; D = tempfile.mkdtemp(); port = 47915; bad = 0
def ok(n, c, x=''):
    global bad; print('PASS' if c else 'FAIL', n, '' if c else x, flush=True); bad += not c
ev = os.path.join(D, 'ev.txt'); W = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'watch.py'), ev]); time.sleep(4)
def start(): 
    p = subprocess.Popen(exe + ['-port', str(port), '-folder', D if os.name == 'nt' or 'wine' not in exe[0] else 'Z:' + D.replace('/', '\\'), '-no-page', '-print'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace'); L = []
    threading.Thread(target=lambda: [L.append(l) for l in p.stdout], daemon=True).start()
    for _ in range(100):
        if any('LINK' in l for l in L): break
        time.sleep(.2)
    return p, L
P, L = start(); out = ''.join(L); mg, mk = re.search(r'(http://127\.0\.0\.1:\d+)/#(\w+)', out).groups()
def state(key=mk, host=None):
    q = urllib.request.Request(mg + '/state', headers={'X-Key': key, **({'Host': host} if host else {})}); return json.load(urllib.request.urlopen(q, timeout=5))
def do(**a): urllib.request.urlopen(urllib.request.Request(mg + '/do', data=json.dumps(a).encode(), headers={'X-Key': mk}), timeout=5).read()
def events(a=0): 
    time.sleep(.5); return [json.loads(l) for l in open(ev, encoding='utf-8') if l.endswith('\n')][a:]
def cnt(): return len(events())
code = lambda: state()['code'].replace('-', '')
ok('input works', not state()['warn'], state()['warn'])
for n, k in (('control page needs its key', dict(key='x' * 32)), ('control page refuses another host name', dict(host='evil.example'))):
    try: state(**k); ok(n, False)
    except urllib.error.HTTPError as e: ok(n, e.code == 403)
p = Phone(port=port); m = p.pair('AAAAAAAA'); ok('wrong code refused', m['t'] == 'no', m); p.end()
p = Phone(port=port, fp='0' * 64); m = p.pair(code()); ok('a stranger in the middle is refused', m['t'] == 'no', m); p.end()
p = Phone(port=port); p.put(t='m', x=5, y=5, c='x' * 12); ok('no orders before pairing', p.get(2) is None); p.end()
c = code(); p = Phone(port=port); m = p.pair(c, 'Jed\u202e phone\n'); ok('pairs with the right code', m['t'] == 'ok', m); idk = (p.id, p.key); ok('name is cleaned', state()['devices'][0]['name'] == 'Jed phone', state()['devices'])
q = Phone(port=port); ok('a code works only once', q.pair(c)['t'] == 'no'); q.end()
p.put(t='a', x=.2, y=.3); time.sleep(.3); a = [e for e in events() if e['k'] == 'text'][-1]
for i in range(40): p.put(t='m', x=2.5, y=1.25)
b = [e for e in events() if e['k'] == 'text'][-1]; print('  moved', b['px'] - a['px'], b['py'] - a['py']); ok('pointer moves', b['px'] - a['px'] > 40 and b['py'] - a['py'] > 20)
n = cnt(); p.put(t='c', b='l', n=1); e = events(n); ok('left click', [x['k'] for x in e if x['k'] in ('down', 'up')] == ['down', 'up'] and e and any(x.get('b') == 1 for x in e), e)
time.sleep(.6); n = cnt(); p.put(t='c', b='l', n=2); ok('double click', any(x['k'] == 'double' for x in events(n)))
n = cnt(); p.put(t='c', b='r', n=1); ok('right click', any(x['k'] == 'down' and x['b'] in (2, 3) for x in events(n))); p.put(t='k', k='esc')
n = cnt(); [(p.put(t='w', x=0, y=v), time.sleep(.3)) for v in (120, 60, 60, -120, -120)]; e = [x['d'] for x in events(n) if x['k'] == 'wheel']; ok('scrolls both ways', any(d > 0 for d in e) and any(d < 0 for d in e), e)
p.put(t='c', b='l', n=1); time.sleep(.3); p.put(t='k', k='a', m=['ctrl']); p.put(t='k', k='del'); time.sleep(.2)
T = 'Hello Jed! 1+1=2 @#%&* é ñ 你好 தமிழ் “ok”\nLine 2'; p.put(t='x', s=T); time.sleep(2.5); v = [e for e in events() if e['k'] == 'text'][-1]['v']; ok('types text in any language', v == T, v)
p.put(t='k', k='a' if os.name == 'nt' or 'wine' in exe[0] else '/', m=['ctrl']); p.put(t='x', s='x'); time.sleep(.6); v = [e for e in events() if e['k'] == 'text'][-1]['v']; ok('select all shortcut', v == 'x', v)
n = cnt(); [p.put(t='k', k=k) for k in ('f5', 'left', 'home', 'esc')]; e = [x['s'] for x in events(n) if x['k'] == 'key']; ok('special keys', e == ['F5', 'Left', 'Home', 'Escape'], e)
n = cnt(); p.put(t='b', b='l', d=1); [(p.put(t='m', x=6, y=3), time.sleep(.02)) for _ in range(20)]; p.put(t='b', b='l', d=0); e = [x['k'] for x in events(n) if x['k'] != 'text']; ok('drag holds and lets go', e and e[0] == 'down' and 'drag' in e and e[-1] == 'up', e[:4])
n = cnt(); p.put(t='b', b='l', d=1); time.sleep(3.4); e = [x['k'] for x in events(n) if x['k'] in ('down', 'up')]; ok('silent phone: button released by itself', e == ['down', 'up'], e); ok('and the phone is told', p.get(2, 'rel'))
n = cnt(); p.put(t='b', b='l', d=1); time.sleep(.4); p.k.close(); e = [x['k'] for x in events(n) if x['k'] in ('down', 'up')]; ok('lost connection: button released', e == ['down', 'up'], e)
p = Phone(port=port); m = p.enter(*idk); ok('known device comes back without a code', m['t'] == 'ok', m)
q = Phone(port=port); ok('wrong key refused', q.enter(idk[0], '0' * 64)['t'] == 'no'); q.end()
p.put(t='cs', s='From phone é 你'); m = p.get(5, 'cd'); p.put(t='cg'); m = p.get(5, 'cl'); ok('clipboard there and back', m.get('s') == 'From phone é 你', m)
p.put(t='ca', on=True); time.sleep(1.5); q = Phone(port=port); q.enter(*idk); q.put(t='cs', s='changed'); m = p.get(5, 'cl'); ok('clipboard follows by itself', m and m.get('s') == 'changed', m); q.end(); p.put(t='ca', on=False)
data = os.urandom(150000); p.put(t='fs', n='..\\..\\ho/li:day.txt', z=len(data)); p.get(5, 'fg')
for i in range(0, len(data), 60000): p.put(t='fd', s=base64.b64encode(data[i:i + 60000]).decode()); p.get(5, 'fg')
p.put(t='fe'); m = p.get(5, 'fk'); ok('file arrives with a safe name', m and m['t'] == 'fk' and '/' not in m['n'] and '\\' not in m['n'] and ':' not in m['n'], m)
p.put(t='pw', a='lock'); m = p.get(3); ok('power is off until allowed on the PC', m == {'t': 'no', 'e': 'power'}, m)
do(A='right', K='input', On=False); p.get(3, 'rt'); n = cnt(); p.put(t='c', b='l', n=1); m = p.get(3); ok('right taken away: no more clicks', m == {'t': 'no', 'e': 'input'} and not [x for x in events(n) if x['k'] == 'down'], m); do(A='right', K='input', On=True)
t = []; p.get(.3)
for i in range(60): a = time.perf_counter(); p.put(t='p', i=i); p.get(3, 'q'); t.append((time.perf_counter() - a) * 1000)
t.sort(); print('  round trip on this machine: middle %.2f ms, slowest of 60 %.2f ms' % (t[30], t[-1]))
do(A='right', K='ask', On=True); r = []; q = Phone(port=port); th = threading.Thread(target=lambda: r.append(q.enter(*idk))); th.start(); time.sleep(1); do(A='answer', ID=idk[0], On=False); th.join(8); ok('asked on the PC: refuse', r and r[0]['t'] == 'no', r); do(A='right', K='ask', On=False)
do(A='remove', ID=idk[0]); time.sleep(.3); m = p.get(3)
while m and m['t'] == 'rt': m = p.get(3)
ok('removed device is cut off', m is None or m['t'] == 'no', m); q = Phone(port=port); ok('and cannot return', q.enter(*idk)['t'] == 'no'); q.end()
for i in range(5): q = Phone(port=port); q.pair('BBBBBBBB'); q.end()
q = Phone(port=port); ok('five wrong codes: pause', q.pair(code())['t'] == 'no'); q.end()
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3); s.sendto(b'JTPR?1', ('127.0.0.1', port))
try: j = json.loads(s.recv(900)); ok('found on the Wi-Fi', j['p'] == port and len(j['f']) == 64)
except Exception as e: ok('found on the Wi-Fi', False, e)
for junk in (b'GET / HTTP/1.1\r\n\r\n', b'\x00' * 5000, b'\x16\x03\x01' + os.urandom(300)):
    k = socket.create_connection(('127.0.0.1', port)); k.sendall(junk); k.close()
q = Phone(port=port); q.k.sendall(b'{' * 400000 + b'\n'); q.end(); q = Phone(port=port); ok('junk does not stop it', q.hi['t'] == 'hi'); q.end()
do(A='quit'); time.sleep(1.5); ok('Stop on the control page ends it', P.poll() is not None); P.poll() is None and P.kill()
W.kill(); print('fails', bad); sys.exit(bad > 0)
