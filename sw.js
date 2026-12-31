// Lets the website open without the internet: the newest page is kept after every visit. Live things such as buses still need the internet.
var KEEP = 'tempad-1', LIBS = /^https:\/\/cdn\.jsdelivr\.net\/npm\/(leaflet@1\.9\.4|satellite\.js@5\.0\.0|world-atlas@2\.0\.2)\//;
self.addEventListener('install', function (e) { e.waitUntil(caches.open(KEEP).then(function (c) { return c.add(new Request('./', { cache: 'reload' })); }).then(function () { return self.skipWaiting(); })); });
self.addEventListener('activate', function (e) { e.waitUntil(caches.keys().then(function (k) { return Promise.all(k.filter(function (x) { return x !== KEEP && x !== 'jt-kept' && x.indexOf('hub-') !== 0; }).map(function (x) { return caches.delete(x); })); }).then(function () { return self.clients.claim(); })); });
self.addEventListener('fetch', function (e) {
  var q = e.request;
  if (q.method !== 'GET') return;
  if (q.mode === 'navigate' && new URL(q.url).origin === location.origin) {
    e.respondWith(caches.open(KEEP).then(function (c) {
      var net = fetch(q).then(function (r) { if (r.ok) c.put('./', r.clone()); return r; });
      net.catch(function () {});
      // A slow network gets five seconds, then the kept page is shown
      return Promise.race([net, new Promise(function (ok, no) { setTimeout(no, 5000); })]).catch(function () { return c.match('./').then(function (r) { return r || net; }); });
    }));
  } else if (LIBS.test(q.url)) {
    e.respondWith(caches.open(KEEP).then(function (c) { return c.match(q.url).then(function (r) { return r || fetch(q).then(function (n) { if (n.ok && n.type !== 'opaque') c.put(q.url, n.clone()); return n; }); }); }));
  }
});
// A tapped task notification brings the open page to the front
self.addEventListener('notificationclick',function(e){e.notification.close();e.waitUntil(self.clients.matchAll({type:'window'}).then(function(l){return l.length?l[0].focus():self.clients.openWindow('./')}))});
