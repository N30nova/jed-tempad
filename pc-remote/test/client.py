"""A pretend phone for testing PC Remote. It speaks the same language as the Android app."""
import socket, ssl, json, hashlib, hmac, os, time
def mac(k, t): return hmac.new(k if isinstance(k, bytes) else k.encode(), t.encode(), hashlib.sha256).hexdigest()
class Phone:
    def __init__(s, host='127.0.0.1', port=47815, fp=None):
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); c.check_hostname = False; c.verify_mode = ssl.CERT_NONE
        k = socket.create_connection((host, port), 5); k.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        s.k = c.wrap_socket(k); s.fp = fp or hashlib.sha256(s.k.getpeercert(True)).hexdigest(); s.k.sendall(b'JTPR1\n'); s.b = b''; s.hi = s.get()
    def get(s, wait=5, t=None):
        end = time.time() + wait
        while True:
            while b'\n' not in s.b:
                s.k.settimeout(max(.01, end - time.time()))
                try: d = s.k.recv(65536)
                except (TimeoutError, socket.timeout): return None
                if not d: return None
                s.b += d
            l, s.b = s.b.split(b'\n', 1); m = json.loads(l)
            if t is None or m['t'] in (t, 'no'): return m
    def put(self, **m): self.k.sendall(json.dumps(m).encode() + b'\n')
    def pair(s, code, name='Test phone'):
        cn = os.urandom(12).hex(); k = hashlib.pbkdf2_hmac('sha256', code.encode(), s.hi['c'].encode(), 60000)
        s.put(t='pair', n=name, c=cn, p=mac(k, 'pair|%s|%s|%s' % (s.hi['c'], cn, s.fp))); m = s.get()
        if m and m['t'] == 'ask': m = s.get(70)
        if m and m['t'] == 'ok': assert m['s'] == mac(k, 'srv|%s|%s|%s' % (cn, s.hi['c'], s.fp)); s.id, s.key = m['id'], m['k']
        return m
    def enter(s, id, key):
        cn = os.urandom(12).hex(); s.put(t='in', id=id, c=cn, p=mac(key, 'in|%s|%s|%s' % (s.hi['c'], cn, s.fp))); m = s.get()
        if m and m['t'] == 'ask': m = s.get(70)
        if m and m['t'] == 'ok': assert m['s'] == mac(key, 'srv|%s|%s|%s' % (cn, s.hi['c'], s.fp))
        return m
    def end(s): s.k.close()
